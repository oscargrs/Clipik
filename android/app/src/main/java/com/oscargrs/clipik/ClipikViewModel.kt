package com.oscargrs.clipik

import android.app.Application
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

enum class Phase { IDLE, FETCHING, READY, DOWNLOADING, PAUSED, DONE }

data class UiState(
    val engineReady: Boolean = false,
    val url: String = "",
    val phase: Phase = Phase.IDLE,
    val info: MediaInfo? = null,
    val mode: Mode = Mode.VIDEO,
    val height: Int? = null,
    val kbps: Int = 192,
    val gifWidth: Int = 480,
    val gifStart: String = "0:00",
    val gifLength: Int = 5,
    val progress: Float = 0f,
    val progressText: String = "",
    val error: String? = null,
    val saved: List<Uri> = emptyList(),
    val accounts: Set<Site> = emptySet(),
    val update: UpdateInfo? = null,
    /** null = não está baixando a atualização */
    val updateProgress: Float? = null,
    val updateError: String? = null,
    /** Resposta da busca manual por atualização ("Procurando…", "Você já tem a mais recente") */
    val updateNote: String? = null,
)

class ClipikViewModel(app: Application) : AndroidViewModel(app) {
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state
    private var checkingUpdate = false

    init {
        refreshAccounts()
        checkUpdate(manual = false)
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
                    d.paused -> _state.update {
                        it.restore(job).copy(phase = Phase.PAUSED, progress = d.progress, progressText = d.text)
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
        return copy(info = job.info, url = url.ifBlank { job.info.url }, mode = job.mode, height = job.height,
            kbps = job.kbps, gifWidth = job.gifWidth, gifLength = job.gifLength)
    }

    fun refreshAccounts() = _state.update { s -> s.copy(accounts = Site.entries.filter { it.isLoggedIn() }.toSet()) }

    fun logout(site: Site) {
        Accounts.logout(getApplication(), site)
        refreshAccounts()
    }

    fun setUrl(url: String) = _state.update { it.copy(url = url, error = null) }

    fun fetch(url: String = _state.value.url) {
        val clean = extractUrl(url) ?: url.trim()
        val phase = _state.value.phase
        if (clean.isBlank() || phase == Phase.FETCHING || phase == Phase.DOWNLOADING || phase == Phase.PAUSED) return
        Downloads.clearResult()
        _state.update { it.copy(url = clean, phase = Phase.FETCHING, error = null) }
        viewModelScope.launch {
            try {
                val info = Engine.fetchInfo(getApplication(), clean)
                _state.update {
                    val shortVideo = info.durationSec?.let { d -> d <= 30 } == true
                    it.copy(phase = Phase.READY, info = info, height = info.heights.firstOrNull(),
                        gifStart = "0:00",
                        gifLength = if (shortVideo) GIF_LENGTHS.first { l -> l >= info.durationSec!! } else 5,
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

    fun setMode(mode: Mode) = _state.update { it.copy(mode = mode, phase = resetDone(it), error = null) }
    fun setHeight(h: Int?) = _state.update { it.copy(height = h, phase = resetDone(it)) }
    fun setKbps(k: Int) = _state.update { it.copy(kbps = k, phase = resetDone(it)) }
    fun setGifWidth(w: Int) = _state.update { it.copy(gifWidth = w, phase = resetDone(it)) }
    fun setGifStart(s: String) = _state.update { it.copy(gifStart = s, phase = resetDone(it)) }
    fun setGifLength(l: Int) = _state.update { it.copy(gifLength = l, phase = resetDone(it)) }

    private fun resetDone(s: UiState): Phase {
        if (s.phase != Phase.DONE) return s.phase
        Downloads.clearResult()
        return Phase.READY
    }

    fun download(fullGif: Boolean = false) {
        val s = _state.value
        val info = s.info ?: return
        if (s.phase == Phase.DOWNLOADING || s.phase == Phase.PAUSED) return
        if (s.mode == Mode.AUDIO && !info.hasAudio) {
            _state.update { it.copy(error = "Esse vídeo não tem áudio para virar MP3.") }
            return
        }
        var start = 0
        if (s.mode == Mode.GIF && !fullGif) {
            start = parseTime(s.gifStart) ?: run {
                _state.update { it.copy(error = "Início do GIF inválido. Use minutos:segundos, ex.: 1:05") }
                return
            }
            val dur = info.durationSec
            if (dur != null && start >= dur) {
                _state.update { it.copy(error = "O vídeo só tem ${dur / 60}:${"%02d".format(dur % 60)}.") }
                return
            }
        }
        _state.update { it.copy(error = null) }
        Downloads.start(getApplication(), DownloadJob(info, s.mode, s.height, s.kbps, s.gifWidth, start, s.gifLength,
            gifFull = s.mode == Mode.GIF && fullGif))
    }

    fun pause() = Downloads.pause()
    fun resume() = Downloads.resume(getApplication())
    fun cancel() = Downloads.cancel(getApplication())

    fun dismissError() = _state.update { it.copy(error = null) }

    // ------------------------------------------------------------ atualizações

    fun checkUpdate(manual: Boolean) {
        if (checkingUpdate) return
        checkingUpdate = true
        if (manual) _state.update { it.copy(updateNote = "Procurando atualizações…") }
        viewModelScope.launch {
            val app = getApplication<Application>()
            val result = runCatching { Updater.check(app) }
            checkingUpdate = false
            val info = result.getOrNull()
            when {
                info != null && (manual || Updater.skipped(app) != info.version) ->
                    _state.update { it.copy(update = info, updateNote = null, updateError = null) }
                !manual -> Unit
                result.isFailure -> _state.update { it.copy(updateNote = "Não foi possível procurar atualizações agora.") }
                else -> _state.update { it.copy(updateNote = "Você já tem a versão mais recente.") }
            }
        }
    }

    fun dismissUpdate() = _state.update { if (it.updateProgress != null) it else it.copy(update = null) }

    fun skipUpdate() {
        val info = _state.value.update ?: return
        Updater.skip(getApplication(), info.version)
        _state.update { it.copy(update = null) }
    }

    /** Baixa o APK e abre o instalador. Devolve false se não houver APK (a tela abre a página). */
    fun startUpdate(): Boolean {
        val info = _state.value.update ?: return false
        if (info.apkUrl == null) return false
        if (_state.value.updateProgress != null) return true
        _state.update { it.copy(updateProgress = 0f, updateError = null) }
        viewModelScope.launch {
            val app = getApplication<Application>()
            try {
                val apk = Updater.download(app, info) { p -> _state.update { it.copy(updateProgress = p) } }
                _state.update { it.copy(updateProgress = null, update = null) }
                Updater.install(app, apk)
            } catch (e: Exception) {
                _state.update { it.copy(updateProgress = null, updateError = "O download da atualização falhou. Tente de novo.") }
            }
        }
        return true
    }

    companion object {
        val GIF_LENGTHS = listOf(3, 5, 10, 15, 30)
        val GIF_WIDTHS = listOf(480, 320, 640)

        private val URL_RE = Regex("""https?://[^\s<>"'{}]+""")
        fun extractUrl(text: String?): String? = text?.let { URL_RE.find(it)?.value }

        /** "1:05", "65" ou "0:01:05" -> segundos */
        fun parseTime(text: String): Int? {
            val parts = text.trim().split(":")
            val nums = parts.map { it.toIntOrNull() ?: return null }
            if (nums.isEmpty() || nums.size > 3 || nums.any { it < 0 }) return null
            return nums.fold(0) { acc, n -> acc * 60 + n }
        }
    }
}
