package com.oscargrs.clipik

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.core.content.ContextCompat
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update

enum class Mode { VIDEO, AUDIO, GIF }

/** O que baixar. O [id] fixa a pasta de trabalho, para o "Continuar" retomar de onde parou. */
data class DownloadJob(
    val info: MediaInfo,
    val mode: Mode,
    val height: Int? = null,
    val kbps: Int = 192,
    val gifWidth: Int = 480,
    val gifStart: Int = 0,
    val gifLength: Int = 5,
    /** GIF do vídeo inteiro (ignora início e duração) */
    val gifFull: Boolean = false,
    val id: Long = System.currentTimeMillis(),
)

/** Estado do download atual, compartilhado entre o serviço e a tela. */
data class DownloadState(
    val job: DownloadJob? = null,
    val running: Boolean = false,
    val paused: Boolean = false,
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

    @Volatile private var pending: DownloadJob? = null
    @Volatile var pauseRequested = false
        private set

    fun start(context: Context, job: DownloadJob) {
        if (_state.value.running) return
        _state.value = DownloadState(job = job, running = true, text = "Preparando…")
        launch(context, job)
    }

    /** Interrompe o download guardando o que já foi baixado. */
    fun pause() {
        if (!_state.value.running) return
        pauseRequested = true
        Engine.cancel()
    }

    fun resume(context: Context) {
        val s = _state.value
        val job = s.job ?: return
        if (!s.paused) return
        _state.update { it.copy(running = true, paused = false, text = "Continuando…", error = null) }
        launch(context, job)
    }

    /** Cancela (rodando ou pausado) e apaga os arquivos parciais. */
    fun cancel(context: Context) {
        val s = _state.value
        if (s.running) {
            pauseRequested = false
            Engine.cancel()
        } else if (s.paused) {
            s.job?.let { Engine.discard(context, it) }
            DownloadService.clearNotification(context)
            _state.value = DownloadState(job = s.job, error = Engine.CANCELED)
        }
    }

    private fun launch(context: Context, job: DownloadJob) {
        pauseRequested = false
        pending = job
        ContextCompat.startForegroundService(context, Intent(context, DownloadService::class.java))
    }

    internal fun takePending(): DownloadJob? = pending.also { pending = null }

    internal fun progress(p: Float, text: String) = _state.update { it.copy(progress = p, text = text) }

    internal fun paused() {
        pauseRequested = false
        _state.update {
            it.copy(running = false, paused = true, text = "Pausado em ${(it.progress * 100).toInt()}%")
        }
    }

    internal fun done(uris: List<Uri>, text: String) =
        _state.update { it.copy(running = false, paused = false, progress = 1f, saved = uris, text = text, error = null) }

    internal fun failed(message: String) =
        _state.update { it.copy(running = false, paused = false, progress = 0f, text = "", error = message) }

    /** A tela já mostrou o resultado/erro: limpa para o próximo download. */
    fun clearResult() = _state.update { if (it.running || it.paused) it else DownloadState() }
}
