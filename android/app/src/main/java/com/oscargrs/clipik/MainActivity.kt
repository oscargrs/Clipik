package com.oscargrs.clipik

import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import com.oscargrs.clipik.ui.ClipikScreen
import com.oscargrs.clipik.ui.ClipikTheme

class MainActivity : ComponentActivity() {
    private val vm: ClipikViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
        )
        setContent { ClipikTheme { ClipikScreen(vm) } }
        if (savedInstanceState == null) handleShare(intent)
    }

    override fun onResume() {
        super.onResume()
        vm.refreshAccounts()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        handleShare(intent)
    }

    /** "Compartilhar → Clipik": o link chega aqui e a busca começa sozinha. */
    private fun handleShare(intent: Intent?) {
        if (intent?.action != Intent.ACTION_SEND) return
        val url = ClipikViewModel.extractUrl(intent.getStringExtra(Intent.EXTRA_TEXT)) ?: return
        vm.setUrl(url)
        vm.fetch(url)
    }
}
