package com.oscargrs.clipik

import android.content.Context
import android.content.Intent
import android.os.Build
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

data class UpdateInfo(
    val version: String,
    val notes: String,
    val page: String,
    val apkUrl: String?,
    val apkSize: Long,
)

/** Procura uma versão nova nas releases do GitHub, baixa o APK certo e abre o instalador. */
object Updater {
    private const val REPO = "oscargrs/Clipik"
    private const val API = "https://api.github.com/repos/$REPO/releases/latest"
    const val PAGE = "https://github.com/$REPO/releases/latest"
    private const val PREFS = "updates"
    private const val KEY_SKIP = "skip_version"

    fun currentVersion(context: Context): String =
        runCatching { context.packageManager.getPackageInfo(context.packageName, 0).versionName }
            .getOrNull() ?: "0"

    /** Para testes: um arquivo update_url.txt na pasta do app troca a API por outro endereço. */
    private fun apiUrl(context: Context): String =
        runCatching { File(context.getExternalFilesDir(null), "update_url.txt").readText().trim() }
            .getOrNull()?.takeIf { it.startsWith("http") } ?: API

    /** Nome do APK desta arquitetura nas releases. */
    fun apkName(): String = when (Build.SUPPORTED_ABIS.firstOrNull()) {
        "armeabi-v7a" -> "Clipik-android-armeabi-v7a.apk"
        "x86_64" -> "Clipik-android-x86_64.apk"
        else -> "Clipik-android-arm64.apk"
    }

    fun isNewer(remote: String, local: String): Boolean {
        fun parse(v: String) = Regex("""\d+""").findAll(v).take(3).map { it.value.toInt() }.toList()
            .let { it + List(3 - it.size) { 0 } }
        val r = parse(remote)
        val l = parse(local)
        for (i in 0 until 3) if (r[i] != l[i]) return r[i] > l[i]
        return false
    }

    fun skipped(context: Context): String? =
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString(KEY_SKIP, null)

    fun skip(context: Context, version: String) =
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY_SKIP, version).apply()

    /** Devolve a release mais nova, ou null se o app já está em dia. Lança erro se não conseguir verificar. */
    suspend fun check(context: Context): UpdateInfo? = withContext(Dispatchers.IO) {
        val conn = (URL(apiUrl(context)).openConnection() as HttpURLConnection).apply {
            connectTimeout = 10_000
            readTimeout = 10_000
            setRequestProperty("User-Agent", "Clipik-Android")
            setRequestProperty("Accept", "application/vnd.github+json")
        }
        val body = try {
            if (conn.responseCode != 200) error("HTTP ${conn.responseCode}")
            conn.inputStream.bufferedReader().use { it.readText() }
        } finally {
            conn.disconnect()
        }
        val json = JSONObject(body)
        val version = json.optString("tag_name").trimStart('v', 'V')
        if (version.isBlank() || !isNewer(version, currentVersion(context))) return@withContext null
        val assets = json.optJSONArray("assets")
        var apkUrl: String? = null
        var apkSize = 0L
        if (assets != null) for (i in 0 until assets.length()) {
            val a = assets.getJSONObject(i)
            if (a.optString("name").equals(apkName(), ignoreCase = true)) {
                apkUrl = a.optString("browser_download_url").ifBlank { null }
                apkSize = a.optLong("size")
            }
        }
        UpdateInfo(version, plainNotes(json.optString("body")), json.optString("html_url").ifBlank { PAGE },
            apkUrl, apkSize)
    }

    suspend fun download(context: Context, info: UpdateInfo, onProgress: (Float) -> Unit): File =
        withContext(Dispatchers.IO) {
            val dir = File(context.cacheDir, "update")
            val file = File(dir, "Clipik-${info.version}.apk")
            // Já baixado (ex.: a pessoa fechou o instalador antes de confirmar): não baixa de novo
            if (info.apkSize > 0 && file.length() == info.apkSize) return@withContext file
            dir.deleteRecursively()
            dir.mkdirs()
            val conn = (URL(info.apkUrl).openConnection() as HttpURLConnection).apply {
                connectTimeout = 15_000
                readTimeout = 30_000
                setRequestProperty("User-Agent", "Clipik-Android")
            }
            try {
                if (conn.responseCode != 200) error("HTTP ${conn.responseCode}")
                val total = conn.contentLengthLong.takeIf { it > 0 } ?: info.apkSize
                conn.inputStream.use { input ->
                    file.outputStream().use { out ->
                        val buf = ByteArray(64 * 1024)
                        var done = 0L
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            out.write(buf, 0, n)
                            done += n
                            if (total > 0) onProgress((done.toFloat() / total).coerceIn(0f, 1f))
                        }
                    }
                }
            } finally {
                conn.disconnect()
            }
            if (info.apkSize > 0 && file.length() != info.apkSize) {
                file.delete()
                error("O arquivo baixado está incompleto.")
            }
            file
        }

    /** Abre o instalador do Android. Na primeira vez ele pede para permitir instalar pelo Clipik. */
    fun install(context: Context, apk: File) {
        val uri = FileProvider.getUriForFile(context, "${context.packageName}.files", apk)
        val intent = Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, "application/vnd.android.package-archive")
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(intent)
    }

    /** Notas da release (Markdown) em texto simples, sem tabelas. */
    fun plainNotes(md: String, maxLines: Int = 14): String {
        val out = mutableListOf<String>()
        for (raw in md.lines()) {
            var line = raw.trim()
            if (line.startsWith("|") || line.all { it in "-|: " } && line.isNotEmpty()) continue
            line = line.replace(Regex("""^#+\s*"""), "")
                .replace(Regex("""^>\s*"""), "")
                .replace(Regex("""^[-*]\s+"""), "• ")
                .replace(Regex("""\*\*|__|`"""), "")
                .replace(Regex("""\[([^\]]+)]\([^)]+\)"""), "$1")
            if (line.isNotEmpty() || out.lastOrNull()?.isNotEmpty() == true) out += line
        }
        val lines = out.joinToString("\n").trim().lines()
        return lines.take(maxLines).joinToString("\n") + if (lines.size > maxLines) "\n…" else ""
    }
}
