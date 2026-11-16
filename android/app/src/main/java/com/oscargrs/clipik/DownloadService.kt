package com.oscargrs.clipik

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
 * (com "Cancelar") e continua rodando com o app minimizado ou fechado pelos recentes.
 */
class DownloadService : Service() {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private var working = false
    private var lastNotify = 0L

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_CANCEL) {
            Engine.cancel()
            return START_NOT_STICKY
        }
        ensureChannels(this)
        val job = Downloads.takePending()
        // startForeground precisa ser chamado logo, mesmo se não houver trabalho
        ServiceCompat.startForeground(
            this, NOTIF_PROGRESS, progressNotification(job?.info?.title ?: "Clipik", "Preparando…", 0f),
            if (Build.VERSION.SDK_INT >= 29) ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC else 0,
        )
        if (job == null || working) {
            if (!working) stopSelf()
            return START_NOT_STICKY
        }
        working = true
        scope.launch { run(job) }
        return START_NOT_STICKY
    }

    private suspend fun run(job: DownloadJob) {
        val title = job.info.title
        try {
            val uris = Engine.download(this, job.info, job.audio, job.height, job.kbps) { p, text ->
                Downloads.progress(p, text)
                val now = SystemClock.elapsedRealtime()
                if (now - lastNotify > 700) {   // não inundar o sistema de notificações
                    lastNotify = now
                    notify(NOTIF_PROGRESS, progressNotification(title, text, p))
                }
            }
            val where = if (job.audio) "Música › Clipik" else "Galeria › Clipik"
            Downloads.done(uris, "Salvo em $where")
            finish()
            notify(NOTIF_DONE, doneNotification(title, "Salvo em $where", uris.firstOrNull()))
        } catch (e: Exception) {
            val msg = e.message ?: "O download falhou."
            Downloads.failed(msg)
            finish()
            if (msg != "Download cancelado.") notify(NOTIF_DONE, failedNotification(title, msg))
        }
    }

    private fun finish() {
        working = false
        ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    // Android 15+: serviços "dataSync" têm limite de tempo; se estourar, cancela com aviso
    override fun onTimeout(startId: Int, fgsType: Int) {
        Engine.cancel()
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
            .addAction(
                0, "Cancelar",
                PendingIntent.getService(
                    this, 1, Intent(this, DownloadService::class.java).setAction(ACTION_CANCEL),
                    PendingIntent.FLAG_IMMUTABLE,
                ),
            )
            .build()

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
                        this, 2,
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

    private fun notify(id: Int, n: android.app.Notification) {
        try {
            NotificationManagerCompat.from(this).notify(id, n)
        } catch (_: SecurityException) {
            // sem permissão de notificação: o download continua, só não aparece
        }
    }

    companion object {
        private const val ACTION_CANCEL = "com.oscargrs.clipik.CANCEL"
        private const val CHANNEL_PROGRESS = "progress"
        private const val CHANNEL_DONE = "done"
        private const val NOTIF_PROGRESS = 1
        private const val NOTIF_DONE = 2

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
