package com.oscargrs.clipik

import android.content.Context
import android.webkit.CookieManager
import java.io.File

/** Sites em que dá para entrar pelo app (o login fica só no celular, nos cookies do app). */
enum class Site(
    val label: String,
    val loginUrl: String,
    val cookieUrls: List<String>,
    val cookieDomains: List<String>,
    /** cookie que só existe com a conta conectada */
    val sessionCookie: String,
) {
    INSTAGRAM(
        "Instagram", "https://www.instagram.com/accounts/login/",
        listOf("https://www.instagram.com"), listOf(".instagram.com"), "sessionid",
    ),
    X(
        "X", "https://x.com/i/flow/login",
        listOf("https://x.com", "https://twitter.com"), listOf(".x.com", ".twitter.com"), "auth_token",
    );

    fun isLoggedIn(): Boolean = cookieUrls.any { url ->
        CookieManager.getInstance().getCookie(url).orEmpty()
            .split(';').any { it.trim().startsWith("$sessionCookie=") }
    }
}

/**
 * Login no celular: a pessoa entra no site numa tela do próprio app (WebView); depois os
 * cookies são exportados num arquivo que o yt-dlp lê com --cookies. Nada sai do aparelho.
 */
object Accounts {
    private fun file(context: Context) = File(context.filesDir, "cookies.txt")

    /** Arquivo de cookies para o yt-dlp, ou null se nenhuma conta estiver conectada. */
    fun cookiesFile(context: Context): File? = file(context).takeIf { it.exists() && it.length() > 60 }

    /** Regrava o cookies.txt (formato Netscape) a partir dos cookies do WebView. */
    fun export(context: Context) {
        val cm = CookieManager.getInstance()
        cm.flush()
        val expiry = System.currentTimeMillis() / 1000 + 365L * 24 * 3600
        val lines = mutableListOf("# Netscape HTTP Cookie File")
        for (site in Site.entries) {
            site.cookieUrls.zip(site.cookieDomains).forEach { (url, domain) ->
                cm.getCookie(url).orEmpty().split(';').map { it.trim() }.filter { '=' in it }.forEach { c ->
                    val name = c.substringBefore('=')
                    val value = c.substringAfter('=')
                    lines += listOf(domain, "TRUE", "/", "TRUE", expiry.toString(), name, value).joinToString("\t")
                }
            }
        }
        val f = file(context)
        if (lines.size == 1) f.delete() else f.writeText(lines.joinToString("\n", postfix = "\n"))
    }

    /** Sai da conta: apaga os cookies daquele site e regrava o arquivo. */
    fun logout(context: Context, site: Site) {
        val cm = CookieManager.getInstance()
        site.cookieUrls.zip(site.cookieDomains).forEach { (url, domain) ->
            cm.getCookie(url).orEmpty().split(';').map { it.trim().substringBefore('=') }
                .filter { it.isNotBlank() }.forEach { name ->
                    cm.setCookie(url, "$name=; Max-Age=0; Path=/")
                    cm.setCookie(url, "$name=; Max-Age=0; Path=/; Domain=$domain")
                }
        }
        cm.flush()
        export(context)
    }
}
