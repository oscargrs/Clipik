package com.oscargrs.clipik

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.net.Uri
import android.os.Build
import android.os.IBinder
import android.os.SystemClock
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.app.ServiceCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch

/**
 * Serviço em primeiro plano que faz o download. Mostra o progresso numa notificação
 * (com "Pausar" e "Cancelar") e continua rodando com o app minimizado ou fechado pelos recentes.
 */
class DownloadService : Service() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    @Volatile private var working = false
    private var lastNotify = 0L

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        ensureChannels(this)
        // Sempre que o serviço é iniciado com startForegroundService, precisa chamar startForeground logo
        val title = Downloads.state.value.job?.info?.title ?: "Clipik"
        ServiceCompat.startForeground(
            this, NOTIF_PROGRESS, progressNotification(title, "Preparando…", 0f),
            if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC else 0,
        )

        when (intent?.action) {
            ACTION_PAUSE -> {
                Downloads.pause()
                if (!working) stopIfIdle(startId)
                return START_NOT_STICKY
            }
            ACTION_CANCEL -> {
                Downloads.cancel(this)
                if (!working) stopIfIdle(startId)
                return START_NOT_STICKY
            }
            ACTION_RESUME -> {
                // o Downloads.resume dispara outro comando (sem ação) que faz o download
                if (Downloads.state.value.paused) Downloads.resume(this) else stopIfIdle(startId)
                return START_NOT_STICKY
            }
        }

        val job = Downloads.takePending()
        if (job == null || working) {
            stopIfIdle(startId)
            return START_NOT_STICKY
        }
        working = true
        scope.launch { run(job) }
        return START_NOT_STICKY
    }

    private fun stopIfIdle(startId: Int) {
        if (working) return
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        if (Downloads.state.value.paused) notify(NOTIF_PROGRESS, pausedNotification())
        stopSelf(startId)
    }

    private suspend fun run(job: DownloadJob) {
        val title = job.info.title
        try {
            val uris = Engine.download(this, job, { Downloads.pauseRequested }) { p, text ->
                Downloads.progress(p, text)
                val now = SystemClock.elapsedRealtime()
                if (now - lastNotify > 700) {   // não inundar o sistema de notificações
                    lastNotify = now
                    notify(NOTIF_PROGRESS, progressNotification(title, text, p))
                }
            }
            val where = when (job.mode) {
                Mode.AUDIO -> "Música › Clipik"
                Mode.GIF -> "Imagens › Clipik"
                Mode.VIDEO -> "Galeria › Clipik"
            }
            Downloads.done(uris, "Salvo em $where")
            finish()
            notify(NOTIF_DONE, doneNotification(title, "Salvo em $where", uris.firstOrNull()))
        } catch (e: PausedException) {
            Downloads.paused()
            finish()
            notify(NOTIF_PROGRESS, pausedNotification())
        } catch (e: Exception) {
            val msg = e.message ?: "O download falhou."
            Downloads.failed(msg)
            finish()
            if (msg != Engine.CANCELED) notify(NOTIF_DONE, failedNotification(title, msg))
        }
    }

    private fun finish() {
        working = false
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    // Android 15+: serviços "dataSync" têm limite de tempo; se estourar, pausa (dá para continuar depois)
    override fun onTimeout(startId: Int, fgsType: Int) {
        Downloads.pause()
    }

    override fun onDestroy() {
        scope.cancel()
        super.onDestroy()
    }

    // ---------------------------------------------------------------- notificações
    private fun openAppIntent(): PendingIntent = PendingIntent.getActivity(
        this, 0,
        Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP),
        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
    )

    private fun action(action: String, code: Int): PendingIntent = PendingIntent.getForegroundService(
        this, code, Intent(this, DownloadService::class.java).setAction(action), PendingIntent.FLAG_IMMUTABLE,
    )

    private fun progressNotification(title: String, text: String, p: Float) =
        NotificationCompat.Builder(this, CHANNEL_PROGRESS)
            .setSmallIcon(R.drawable.ic_stat_download)
            .setContentTitle(title)
            .setContentText(text)
            .setProgress(100, (p * 100).toInt(), p <= 0f)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setSilent(true)
            .setForegroundServiceBehavior(NotificationCompat.FOREGROUND_SERVICE_IMMEDIATE)
            .setContentIntent(openAppIntent())
            .addAction(0, "Pausar", action(ACTION_PAUSE, 1))
            .addAction(0, "Cancelar", action(ACTION_CANCEL, 2))
            .build()

    private fun pausedNotification(): Notification {
        val s = Downloads.state.value
        return NotificationCompat.Builder(this, CHANNEL_PROGRESS)
            .setSmallIcon(R.drawable.ic_stat_download)
            .setContentTitle(s.job?.info?.title ?: "Clipik")
            .setContentText(s.text.ifBlank { "Pausado" })
            .setProgress(100, (s.progress * 100).toInt(), false)
            .setOnlyAlertOnce(true)
            .setSilent(true)
            .setContentIntent(openAppIntent())
            .addAction(0, "Continuar", action(ACTION_RESUME, 3))
            .addAction(0, "Cancelar", action(ACTION_CANCEL, 2))
            .build()
    }

    private fun doneNotification(title: String, text: String, uri: Uri?) =
        NotificationCompat.Builder(this, CHANNEL_DONE)
            .setSmallIcon(R.drawable.ic_stat_download)
            .setContentTitle("Download concluído")
            .setContentText(title)
            .setSubText(text)
            .setAutoCancel(true)
            .setContentIntent(
                uri?.let {
                    PendingIntent.getActivity(
                        this, 4,
                        Intent(Intent.ACTION_VIEW).setDataAndType(it, contentResolver.getType(it))
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION),
                        PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
                    )
                } ?: openAppIntent()
            )
            .build()

    private fun failedNotification(title: String, msg: String) =
        NotificationCompat.Builder(this, CHANNEL_DONE)
            .setSmallIcon(R.drawable.ic_stat_download)
            .setContentTitle("O download falhou")
            .setContentText(title)
            .setStyle(NotificationCompat.BigTextStyle().bigText("$title\n$msg"))
            .setAutoCancel(true)
            .setContentIntent(openAppIntent())
            .build()

    private fun notify(id: Int, n: Notification) {
        try {
            NotificationManagerCompat.from(this).notify(id, n)
        } catch (_: SecurityException) {
            // sem permissão de notificação: o download continua, só não aparece
        }
    }

    companion object {
        private const val ACTION_PAUSE = "com.oscargrs.clipik.PAUSE"
        private const val ACTION_RESUME = "com.oscargrs.clipik.RESUME"
        private const val ACTION_CANCEL = "com.oscargrs.clipik.CANCEL"
        private const val CHANNEL_PROGRESS = "progress"
        private const val CHANNEL_DONE = "done"
        private const val NOTIF_PROGRESS = 1
        private const val NOTIF_DONE = 2

        fun clearNotification(context: Context) =
            NotificationManagerCompat.from(context).cancel(NOTIF_PROGRESS)

        fun ensureChannels(context: Context) {
            val nm = context.getSystemService(NotificationManager::class.java)
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL_PROGRESS, "Downloads em andamento", NotificationManager.IMPORTANCE_LOW)
            )
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL_DONE, "Downloads concluídos", NotificationManager.IMPORTANCE_DEFAULT)
            )
        }
    }
}
