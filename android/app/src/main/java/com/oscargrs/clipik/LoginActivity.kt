package com.oscargrs.clipik

import android.annotation.SuppressLint
import android.graphics.Color
import android.os.Bundle
import android.view.View
import android.view.ViewGroup
import android.webkit.CookieManager
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import com.oscargrs.clipik.ui.Accent
import com.oscargrs.clipik.ui.Bg
import com.oscargrs.clipik.ui.ClipikTheme
import com.oscargrs.clipik.ui.Muted
import com.oscargrs.clipik.ui.Surface2
import com.oscargrs.clipik.ui.TextMain

/** Tela de login: abre o site num WebView e fecha sozinha quando a conta conecta. */
class LoginActivity : ComponentActivity() {
    private var webView: WebView? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(SystemBarStyle.dark(Color.TRANSPARENT), SystemBarStyle.dark(Color.TRANSPARENT))
        val site = Site.valueOf(intent.getStringExtra(EXTRA_SITE) ?: Site.INSTAGRAM.name)

        setContent {
            ClipikTheme {
                var loading by remember { mutableStateOf(true) }
                BackHandler { if (webView?.canGoBack() == true) webView?.goBack() else finish() }
                Column(Modifier.fillMaxSize().background(Bg).windowInsetsPadding(WindowInsets.safeDrawing)) {
                    Row(
                        Modifier.fillMaxWidth().background(Surface2).padding(horizontal = 4.dp, vertical = 2.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        IconButton(onClick = { finish() }) { Icon(Icons.Rounded.Close, "Fechar", tint = TextMain) }
                        Column(Modifier.weight(1f)) {
                            Text("Entrar no ${site.label}", color = TextMain, fontSize = 16.sp, fontWeight = FontWeight.Bold)
                            Text("O login fica só neste celular", color = Muted, fontSize = 12.sp)
                        }
                        TextButton(onClick = { complete(site, manual = true) }) {
                            Text("Concluir", color = Accent, fontWeight = FontWeight.Bold)
                        }
                    }
                    if (loading) LinearProgressIndicator(Modifier.fillMaxWidth(), color = Accent)
                    AndroidView(
                        modifier = Modifier.fillMaxSize(),
                        factory = { ctx ->
                            WebView(ctx).apply {
                                webView = this
                                layoutParams = ViewGroup.LayoutParams(
                                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
                                // Renderização por software: em alguns aparelhos/emuladores o WebView
                                // com aceleração aparece em branco. A página de login é leve.
                                setLayerType(View.LAYER_TYPE_SOFTWARE, null)
                                settings.javaScriptEnabled = true
                                settings.domStorageEnabled = true
                                CookieManager.getInstance().setAcceptCookie(true)
                                CookieManager.getInstance().setAcceptThirdPartyCookies(this, true)
                                webViewClient = object : WebViewClient() {
                                    override fun onPageFinished(view: WebView?, url: String?) {
                                        loading = false
                                        if (site.isLoggedIn()) complete(site, manual = false)
                                    }
                                }
                                loadUrl(site.loginUrl)
                            }
                        },
                    )
                }
            }
        }
    }

    private var completed = false

    private fun complete(site: Site, manual: Boolean) {
        if (completed) return
        Accounts.export(this)
        val ok = site.isLoggedIn()
        if (!ok && manual) {
            Toast.makeText(this, "Ainda não deu para confirmar o login no ${site.label}.", Toast.LENGTH_SHORT).show()
            return
        }
        completed = true
        if (ok) Toast.makeText(this, "Conectado ao ${site.label}", Toast.LENGTH_SHORT).show()
        setResult(RESULT_OK)
        finish()
    }

    override fun onDestroy() {
        webView?.destroy()
        webView = null
        super.onDestroy()
    }

    companion object {
        const val EXTRA_SITE = "site"
    }
}
