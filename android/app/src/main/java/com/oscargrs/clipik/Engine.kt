package com.oscargrs.clipik

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Environment
import android.provider.MediaStore
import android.util.Log
import android.webkit.MimeTypeMap
import com.yausername.ffmpeg.FFmpeg
import com.yausername.youtubedl_android.YoutubeDL
import com.yausername.youtubedl_android.YoutubeDLRequest
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File

/** Informações de um vídeo/post, já no formato que a tela usa. */
data class MediaInfo(
    val url: String,
    val title: String,
    val uploader: String?,
    val thumbnail: String?,
    val durationSec: Int?,
    val views: Long?,
    val platform: Platform,
    val heights: List<Int>,
    val hasAudio: Boolean,
    val count: Int,
)

enum class Platform(val label: String, val color: Long) {
    YOUTUBE("YouTube", 0xFFE0322C),
    X("X", 0xFF3B4658),
    TWITCH("Twitch", 0xFF8A4DF0),
    INSTAGRAM("Instagram", 0xFFD6347A),
    OTHER("Site", 0xFF5A6476);

    companion object {
        fun of(extractorKey: String?): Platform {
            val k = extractorKey.orEmpty().lowercase()
            return when {
                k.startsWith("youtube") -> YOUTUBE
                k.startsWith("twitter") -> X
                k.startsWith("twitch") -> TWITCH
                k.startsWith("instagram") -> INSTAGRAM
                else -> OTHER
            }
        }
    }
}

class ClipikException(message: String) : Exception(message)
class PausedException : Exception("Pausado")

/**
 * Motor de download: yt-dlp + Python + ffmpeg empacotados pelo youtubedl-android.
 * Na primeira abertura o Python é extraído (alguns segundos); depois o yt-dlp é
 * atualizado uma vez por dia, para acompanhar as mudanças dos sites sem precisar de APK novo.
 */
object Engine {
    private const val TAG = "ClipikEngine"
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val ready = CompletableDeferred<Unit>()

    fun start(context: Context) {
        val app = context.applicationContext
        scope.launch {
            try {
                YoutubeDL.getInstance().init(app)
                FFmpeg.getInstance().init(app)
                ready.complete(Unit)
            } catch (e: Throwable) {
                Log.e(TAG, "init", e)
                ready.completeExceptionally(e)
                return@launch
            }
            updateIfStale(app)
        }
    }

    private fun updateIfStale(context: Context) {
        val prefs = context.getSharedPreferences("engine", Context.MODE_PRIVATE)
        val last = prefs.getLong("last_update", 0)
        if (System.currentTimeMillis() - last < 24 * 60 * 60 * 1000L) return
        try {
            Log.i(TAG, "yt-dlp antes: ${version(context)}")
            val status = YoutubeDL.getInstance().updateYoutubeDL(context, YoutubeDL.UpdateChannel.STABLE)
            Log.i(TAG, "update: $status -> ${version(context)}")
            prefs.edit().putLong("last_update", System.currentTimeMillis()).apply()
        } catch (e: Throwable) {
            Log.w(TAG, "update failed", e)
        }
    }

    suspend fun awaitReady() = ready.await()

    fun version(context: Context): String? =
        runCatching { YoutubeDL.getInstance().versionName(context) }.getOrNull()

    // ------------------------------------------------------------------ info
    suspend fun fetchInfo(context: Context, url: String): MediaInfo = withContext(Dispatchers.IO) {
        awaitReady()
        // Links do X terminados em /video/1 falham quando a mídia é um GIF (o yt-dlp só aceita
        // vídeo nesse formato de link); nesse caso tentamos de novo com o link do post.
        var mediaUrl = url
        val json = try {
            try {
                dumpJson(context, url)
            } catch (e: Exception) {
                val post = X_MEDIA_RE.find(url)?.groupValues?.get(1)
                if (post == null || "is not a video" !in e.message.orEmpty()) throw e
                mediaUrl = post
                dumpJson(context, post)
            }
        } catch (e: Exception) {
            throw ClipikException(friendlyError(e.message.orEmpty()))
        }
        val root = JSONObject(json)

        var info = root
        var count = 1
        if (root.optString("_type") == "playlist") {
            // post com vários vídeos (carrossel do Instagram, thread do X...)
            val entries = root.optJSONArray("entries")
            val list = (0 until (entries?.length() ?: 0)).mapNotNull { entries?.optJSONObject(it) }
            if (list.isEmpty()) throw ClipikException("Não há vídeo nesse post.")
            count = list.size
            info = list.first()
            if (root.optString("title").isNotBlank()) info.put("title", root.optString("title"))
        }
        if (info.optBoolean("is_live")) {
            throw ClipikException(
                "Essa transmissão está ao vivo. Quando ela terminar, baixe o vídeo salvo (VOD) ou um clipe."
            )
        }

        val formats = info.optJSONArray("formats")
        val heights = sortedSetOf<Int>(compareByDescending { it })
        var hasAudio = formats == null || formats.length() == 0
        for (i in 0 until (formats?.length() ?: 0)) {
            val f = formats!!.optJSONObject(i) ?: continue
            if (f.optString("vcodec") != "none" && f.optInt("height") > 0) heights += f.optInt("height")
            if (f.optString("acodec") != "none") hasAudio = true
        }

        MediaInfo(
            url = mediaUrl,
            title = info.optString("title").ifBlank { "Sem título" }.replace('\n', ' '),
            uploader = info.optString("uploader").ifBlank { info.optString("channel") }.ifBlank { null },
            thumbnail = info.optString("thumbnail").ifBlank { null },
            durationSec = info.optDouble("duration").takeIf { !it.isNaN() }?.toInt(),
            views = info.optLong("view_count").takeIf { it > 0 },
            platform = Platform.of(info.optString("extractor_key")),
            heights = heights.toList(),
            hasAudio = hasAudio,
            count = count,
        )
    }

    private val X_MEDIA_RE = Regex(
        """^(https?://(?:[\w-]+\.)?(?:x|twitter)\.com/[^?#]+/status/\d+)/(?:video|photo)/\d+""",
        RegexOption.IGNORE_CASE,
    )

    private fun dumpJson(context: Context, url: String): String {
        val request = YoutubeDLRequest(url).apply {
            addOption("--dump-single-json")
            addOption("--no-playlist")
            addOption("--no-warnings")
            Accounts.cookiesFile(context)?.let { addOption("--cookies", it.absolutePath) }
        }
        return YoutubeDL.getInstance().execute(request, "info").out
    }

    // -------------------------------------------------------------- download
    /** Pasta de trabalho do download: fixa por download, para o "Continuar" retomar os arquivos .part. */
    fun workDir(context: Context, job: DownloadJob) = File(context.cacheDir, "dl/${job.id}")

    fun discard(context: Context, job: DownloadJob) {
        workDir(context, job).deleteRecursively()
    }

    /**
     * Baixa para uma pasta de trabalho e depois publica na Galeria (vídeo), em Imagens (GIF)
     * ou em Música (MP3). Retorna os arquivos publicados.
     * Se [isPaused] for true quando o processo for interrompido, os arquivos parciais ficam
     * guardados e [PausedException] é lançada.
     */
    suspend fun download(
        context: Context,
        job: DownloadJob,
        isPaused: () -> Boolean,
        onProgress: (Float, String) -> Unit,
    ): List<Uri> = withContext(Dispatchers.IO) {
        awaitReady()
        val info = job.info
        val work = workDir(context, job).apply { mkdirs() }
        val suffix = when (job.mode) {
            Mode.AUDIO -> " [${job.kbps}kbps]"
            Mode.GIF -> if (job.gifFull) " [GIF]" else " [GIF ${job.gifStart}s]"
            Mode.VIDEO -> job.height?.let { " [${it}p]" } ?: ""
        }
        val name = if (info.platform == Platform.YOUTUBE) "%(title).120B$suffix.%(ext)s"
        else "%(title).80B [%(id)s]$suffix.%(ext)s"

        val request = YoutubeDLRequest(info.url).apply {
            addOption("--no-playlist")
            addOption("--no-mtime")
            addOption("--newline")
            addOption("--continue")
            addOption("--retries", 10)
            addOption("--fragment-retries", 10)
            addOption("-o", File(work, name).absolutePath)
            Accounts.cookiesFile(context)?.let { addOption("--cookies", it.absolutePath) }
            when (job.mode) {
                Mode.AUDIO -> {
                    addOption("-f", "bestaudio/best")
                    addOption("-x")
                    addOption("--audio-format", "mp3")
                    addOption("--audio-quality", "${job.kbps}K")
                }
                Mode.GIF -> {
                    // o trecho escolhido (ou o vídeo todo), convertido com paleta própria
                    addOption("-f", "bv*[height<=720]/b[height<=720]/bv*/b")
                    if (!job.gifFull) addOption("--download-sections", "*${job.gifStart}-${job.gifStart + job.gifLength}")
                    addOption("--recode-video", "gif")
                    addOption("--postprocessor-args", "VideoConvertor:-an -vf ${gifFilter(job.gifWidth)} -loop 0")
                }
                Mode.VIDEO -> {
                    val h = job.height?.let { "[height<=$it]" } ?: ""
                    addOption("-f", "bv*$h[ext=mp4]+ba[ext=m4a]/bv*$h+ba/b$h/b")
                    addOption("--merge-output-format", "mp4")
                }
            }
        }

        try {
            YoutubeDL.getInstance().execute(request, PROCESS_ID) { progress, eta, line ->
                val text = when {
                    line.contains("[Merger]") -> "Juntando áudio e vídeo…"
                    line.contains("[ExtractAudio]") -> "Convertendo para MP3…"
                    line.contains("[VideoConvertor]") -> "Criando o GIF…"
                    progress > 0 -> buildString {
                        append("Baixando… ${progress.toInt()}%")
                        if (eta > 0) append("  ·  ${eta / 60}:${"%02d".format(eta % 60)} restantes")
                    }
                    else -> "Preparando…"
                }
                onProgress((progress / 100f).coerceIn(0f, 1f), text)
            }
        } catch (e: Exception) {
            if (isPaused()) throw PausedException()          // mantém os .part para continuar
            work.deleteRecursively()
            if (e is YoutubeDL.CanceledException) throw ClipikException(CANCELED)
            throw ClipikException(friendlyError(e.message.orEmpty()))
        }

        onProgress(1f, "Salvando…")
        val files = work.listFiles()?.filter {
            it.isFile && !it.name.endsWith(".part") && !it.name.endsWith(".ytdl") && !it.name.contains(".part-Frag")
        }.orEmpty()
        if (files.isEmpty()) throw ClipikException("O download terminou, mas nenhum arquivo foi gerado.")
        val uris = files.map { publish(context, it) }
        work.deleteRecursively()
        uris
    }

    fun cancel() {
        YoutubeDL.getInstance().destroyProcessById(PROCESS_ID)
    }

    const val CANCELED = "Download cancelado."
    private const val PROCESS_ID = "clipik-download"

    private fun gifFilter(width: Int) =
        "fps=15,scale=$width:-2:flags=lanczos,split[a][b];" +
            "[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5"

    /** Copia o arquivo para Movies/, Pictures/ ou Music/Clipik (aparece na Galeria / no app de música). */
    private fun publish(context: Context, file: File): Uri {
        val ext = file.extension.lowercase()
        val mime = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: "application/octet-stream"
        val (collection, dir) = when {
            mime.startsWith("audio") ->
                MediaStore.Audio.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY) to Environment.DIRECTORY_MUSIC
            mime.startsWith("image") ->
                MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY) to Environment.DIRECTORY_PICTURES
            else ->
                MediaStore.Video.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY) to Environment.DIRECTORY_MOVIES
        }
        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DISPLAY_NAME, file.name)
            put(MediaStore.MediaColumns.MIME_TYPE, mime)
            put(MediaStore.MediaColumns.RELATIVE_PATH, "$dir/Clipik")
            put(MediaStore.MediaColumns.IS_PENDING, 1)
        }
        val resolver = context.contentResolver
        val uri = resolver.insert(collection, values) ?: throw ClipikException("Não foi possível salvar o arquivo.")
        resolver.openOutputStream(uri)!!.use { out -> file.inputStream().use { it.copyTo(out) } }
        values.clear()
        values.put(MediaStore.MediaColumns.IS_PENDING, 0)
        resolver.update(uri, values, null, null)
        return uri
    }

    /** Traduz os erros mais comuns do yt-dlp. */
    fun friendlyError(raw: String): String {
        Log.w(TAG, "yt-dlp: $raw")
        val msg = raw.lines().lastOrNull { it.contains("ERROR") }?.substringAfter("ERROR:")?.trim()
            ?: raw.trim()
        val low = msg.lowercase()
        return when {
            "not a bot" in low ->
                "O YouTube pediu uma verificação anti-robô para a sua conexão. Tente pelo Wi-Fi " +
                    "ou pelos dados móveis (a outra rede), ou espere alguns minutos."
            listOf("login required", "log in", "sign in", "rate-limit", "rate limit",
                "requested content is not available", "cookies").any { it in low } ->
                "Esse conteúdo pede login. Toque no ícone de conta (canto superior direito) e entre no site."
            "audio codec" in low && "ffprobe" in low -> "Esse vídeo não tem áudio para virar MP3."
            "no video could be found" in low -> "Não há vídeo nesse post."
            "unsupported url" in low -> "Esse site ou link não é suportado."
            "unable to download" in low || "network" in low || "timed out" in low ->
                "Sem conexão com o site. Confira sua internet e tente de novo."
            msg.isBlank() -> "Erro desconhecido."
            else -> msg.take(300)
        }
    }
}
