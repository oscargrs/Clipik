package com.oscargrs.clipik

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.core.content.ContextCompat
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update

/** O que baixar. */
data class DownloadJob(val info: MediaInfo, val audio: Boolean, val height: Int?, val kbps: Int)

/** Estado do download atual, compartilhado entre o serviço e a tela. */
data class DownloadState(
    val job: DownloadJob? = null,
    val running: Boolean = false,
    val progress: Float = 0f,
    val text: String = "",
    val saved: List<Uri> = emptyList(),
    val error: String? = null,
)

/**
 * Fonte única do download em andamento. O download em si roda no [DownloadService]
 * (serviço em primeiro plano), então continua com o app minimizado ou fechado.
 */
object Downloads {
    private val _state = MutableStateFlow(DownloadState())
    val state: StateFlow<DownloadState> = _state

    @Volatile
    private var pending: DownloadJob? = null

    fun start(context: Context, job: DownloadJob) {
        if (_state.value.running) return
        pending = job
        _state.value = DownloadState(job = job, running = true, text = "Preparando…")
        ContextCompat.startForegroundService(context, Intent(context, DownloadService::class.java))
    }

    fun cancel() = Engine.cancel()

    internal fun takePending(): DownloadJob? = pending.also { pending = null }

    internal fun progress(p: Float, text: String) = _state.update { it.copy(progress = p, text = text) }

    internal fun done(uris: List<Uri>, text: String) =
        _state.update { it.copy(running = false, progress = 1f, saved = uris, text = text, error = null) }

    internal fun failed(message: String) =
        _state.update { it.copy(running = false, progress = 0f, text = "", error = message) }

    /** A tela já mostrou o resultado/erro: limpa para o próximo download. */
    fun clearResult() = _state.update { if (it.running) it else DownloadState() }
}
