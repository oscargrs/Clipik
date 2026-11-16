package com.oscargrs.clipik

import android.app.Application
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class Phase { IDLE, FETCHING, READY, DOWNLOADING, DONE }

data class UiState(
    val engineReady: Boolean = false,
    val url: String = "",
    val phase: Phase = Phase.IDLE,
    val info: MediaInfo? = null,
    val audio: Boolean = false,
    val height: Int? = null,
    val kbps: Int = 192,
    val progress: Float = 0f,
    val progressText: String = "",
    val error: String? = null,
    val saved: List<Uri> = emptyList(),
)

class ClipikViewModel(app: Application) : AndroidViewModel(app) {
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state

    init {
        viewModelScope.launch {
            runCatching { Engine.awaitReady() }
                .onSuccess { _state.update { it.copy(engineReady = true) } }
                .onFailure { e ->
                    _state.update { it.copy(error = "Não foi possível preparar o motor de download: ${e.message}") }
                }
        }
        // O download roda no DownloadService; a tela só acompanha (inclusive ao reabrir o app)
        viewModelScope.launch {
            Downloads.state.collect { d ->
                val job = d.job
                when {
                    d.running -> _state.update {
                        it.restore(job).copy(phase = Phase.DOWNLOADING, progress = d.progress, progressText = d.text)
                    }
                    d.error != null -> {
                        _state.update {
                            it.copy(phase = if (it.info != null) Phase.READY else Phase.IDLE,
                                progress = 0f, progressText = "", error = d.error)
                        }
                        Downloads.clearResult()
                    }
                    d.saved.isNotEmpty() -> _state.update {
                        it.restore(job).copy(phase = Phase.DONE, progress = 1f, progressText = d.text, saved = d.saved)
                    }
                }
            }
        }
    }

    /** Ao reabrir o app durante/depois de um download, mostra o vídeo e as escolhas daquele download. */
    private fun UiState.restore(job: DownloadJob?): UiState {
        if (job == null || (info != null && info.url != job.info.url)) return this
        return copy(info = job.info, url = url.ifBlank { job.info.url }, audio = job.audio,
            height = job.height, kbps = job.kbps)
    }

    fun setUrl(url: String) = _state.update { it.copy(url = url, error = null) }

    fun fetch(url: String = _state.value.url) {
        val clean = extractUrl(url) ?: url.trim()
        if (clean.isBlank() || _state.value.phase == Phase.FETCHING || _state.value.phase == Phase.DOWNLOADING) return
        Downloads.clearResult()
        _state.update { it.copy(url = clean, phase = Phase.FETCHING, error = null) }
        viewModelScope.launch {
            try {
                val info = Engine.fetchInfo(clean)
                _state.update {
                    it.copy(phase = Phase.READY, info = info, height = info.heights.firstOrNull(),
                        progress = 0f, progressText = "", saved = emptyList())
                }
            } catch (e: Exception) {
                _state.update {
                    it.copy(phase = if (it.info != null) Phase.READY else Phase.IDLE,
                        error = e.message ?: "Erro desconhecido.")
                }
            }
        }
    }

    fun setAudio(audio: Boolean) = _state.update { it.copy(audio = audio, phase = resetDone(it), error = null) }
    fun setHeight(h: Int?) = _state.update { it.copy(height = h, phase = resetDone(it)) }
    fun setKbps(k: Int) = _state.update { it.copy(kbps = k, phase = resetDone(it)) }

    private fun resetDone(s: UiState): Phase {
        if (s.phase != Phase.DONE) return s.phase
        Downloads.clearResult()
        return Phase.READY
    }

    fun download() {
        val s = _state.value
        val info = s.info ?: return
        if (s.phase == Phase.DOWNLOADING) return
        if (s.audio && !info.hasAudio) {
            _state.update { it.copy(error = "Esse vídeo não tem áudio para virar MP3.") }
            return
        }
        _state.update { it.copy(error = null) }
        Downloads.start(getApplication(), DownloadJob(info, s.audio, s.height, s.kbps))
    }

    fun cancel() = Downloads.cancel()

    fun dismissError() = _state.update { it.copy(error = null) }

    companion object {
        private val URL_RE = Regex("""https?://[^\s<>"'{}]+""")
        fun extractUrl(text: String?): String? = text?.let { URL_RE.find(it)?.value }
    }
}
