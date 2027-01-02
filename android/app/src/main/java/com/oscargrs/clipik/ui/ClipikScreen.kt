package com.oscargrs.clipik.ui

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawing
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.ContentPaste
import androidx.compose.material.icons.rounded.ExpandMore
import androidx.compose.material.icons.rounded.AccountCircle
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.Pause
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.Share
import androidx.compose.material3.Button
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.TextButton
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.compose.foundation.clickable
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.heightIn
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.rounded.PhotoCamera
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.SportsEsports
import androidx.compose.material3.HorizontalDivider
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import coil3.compose.AsyncImage
import com.oscargrs.clipik.ClipikViewModel
import com.oscargrs.clipik.LoginActivity
import com.oscargrs.clipik.MediaInfo
import com.oscargrs.clipik.Mode
import com.oscargrs.clipik.Site
import com.oscargrs.clipik.Phase
import com.oscargrs.clipik.Platform
import com.oscargrs.clipik.UiState
import com.oscargrs.clipik.UpdateInfo
import com.oscargrs.clipik.Updater

private val Card = RoundedCornerShape(20.dp)
private val Painel = RoundedCornerShape(24.dp)
private val Field = RoundedCornerShape(12.dp)

@Composable
fun ClipikScreen(vm: ClipikViewModel) {
    val s by vm.state.collectAsStateWithLifecycle()
    val brilho = LocalCores.current.heroTop
    Box(
        Modifier
            .fillMaxSize()
            .background(Bg)
            // o brilho da marca no topo, como nas telas do Pulso e da Vitrine
            .background(Brush.verticalGradient(0f to brilho.copy(alpha = .22f), .42f to brilho.copy(alpha = 0f)))
            .windowInsetsPadding(WindowInsets.safeDrawing)
    ) {
        Column(
            Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            Header(s, vm)
            InputPanel(s, vm)
            s.error?.let { ErrorCard(it, vm::dismissError) }
            AnimatedVisibility(visible = s.info != null) {
                s.info?.let { ResultCard(s, it, vm) }
            }
            if (s.info == null) Platforms()
            About(s, vm)
        }
    }
    if (s.update != null) UpdateDialog(s, s.update!!, vm)
}

/** Título grande em Nunito, como os da família */
@Composable
private fun Titulo(text: String, size: Int, modifier: Modifier = Modifier, color: Color = TextMain) = Text(
    text, modifier, color = color, fontFamily = Nunito, fontWeight = FontWeight.ExtraBold,
    fontSize = size.sp, lineHeight = (size * 1.2f).sp, letterSpacing = (-0.3).sp,
)

/** Lista agrupada: superfície branca com linhas separadas por um fio */
@Composable
private fun Grupo(titulo: String? = null, linhas: List<@Composable () -> Unit>) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        titulo?.let { Titulo(it, 20, Modifier.padding(start = 4.dp)) }
        Column(Modifier.fillMaxWidth().clip(Card).background(Surface)) {
            linhas.forEachIndexed { i, linha ->
                if (i > 0) HorizontalDivider(Modifier.padding(start = 62.dp), color = Border)
                linha()
            }
        }
    }
}

/** Linha de lista: selo colorido, título e detalhe */
@Composable
private fun Linha(icon: ImageVector, cor: Color, titulo: String, detalhe: String, onClick: (() -> Unit)? = null) {
    Row(
        Modifier.fillMaxWidth().then(if (onClick != null) Modifier.clickable(onClick = onClick) else Modifier)
            .heightIn(min = 60.dp).padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(Modifier.size(30.dp).clip(RoundedCornerShape(8.dp)).background(cor), Alignment.Center) {
            Icon(icon, null, tint = Color.White, modifier = Modifier.size(18.dp))
        }
        Column(Modifier.padding(start = 16.dp).weight(1f)) {
            Text(titulo, color = TextMain, fontSize = 16.sp, lineHeight = 21.sp)
            Text(detalhe, color = Muted, fontSize = 13.sp, lineHeight = 18.sp)
        }
        if (onClick != null) Icon(Icons.AutoMirrored.Rounded.KeyboardArrowRight, null, tint = Muted)
    }
}

@Composable
private fun Platforms() {
    @Composable
    fun linha(icon: ImageVector, p: Platform, detalhe: String) = Linha(icon, Color(p.color), p.label, detalhe)
    Grupo("Funciona com", listOf(
        { linha(Icons.Rounded.PlayArrow, Platform.YOUTUBE, "Vídeos, Shorts e músicas") },
        { linha(Icons.Rounded.Close, Platform.X, "Vídeos e GIFs") },
        { linha(Icons.Rounded.SportsEsports, Platform.TWITCH, "Clipes e vídeos salvos") },
        { linha(Icons.Rounded.PhotoCamera, Platform.INSTAGRAM, "Reels e posts, inclusive carrosséis") },
    ))
}

@Composable
private fun About(s: UiState, vm: ClipikViewModel) {
    val context = LocalContext.current
    val version = remember { Updater.currentVersion(context) }
    Grupo(linhas = listOf {
        Linha(Icons.Rounded.Refresh, LocalCores.current.heroBase, "Procurar atualizações",
            s.updateNote ?: "Clipik v$version") { vm.checkUpdate(manual = true) }
    })
}

@Composable
private fun UpdateDialog(s: UiState, info: UpdateInfo, vm: ClipikViewModel) {
    val context = LocalContext.current
    val downloading = s.updateProgress != null
    val openPage = {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(info.page)))
        vm.dismissUpdate()
    }
    AlertDialog(
        onDismissRequest = { vm.dismissUpdate() },
        shape = Painel,
        containerColor = Surface,
        title = {
            Column {
                Titulo("Nova versão disponível!", 22)
                Text("Clipik ${info.version} · você tem a ${Updater.currentVersion(context)}",
                    color = Muted, fontSize = 13.sp)
            }
        },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(
                    info.notes.ifBlank { "Melhorias e correções." },
                    color = TextMain, fontSize = 13.sp,
                    modifier = Modifier.fillMaxWidth().height(200.dp).clip(Field).background(Surface2)
                        .verticalScroll(rememberScrollState()).padding(12.dp),
                )
                if (downloading) {
                    Text("Baixando a nova versão… ${((s.updateProgress ?: 0f) * 100).toInt()}%",
                        color = Muted, fontSize = 12.sp)
                    LinearProgressIndicator(
                        progress = { s.updateProgress ?: 0f },
                        modifier = Modifier.fillMaxWidth().height(6.dp).clip(CircleShape),
                        color = Accent, trackColor = Surface2,
                    )
                }
                s.updateError?.let { Text(it, color = Danger, fontSize = 12.sp) }
            }
        },
        confirmButton = {
            Button(
                onClick = { if (!vm.startUpdate()) openPage() },
                enabled = !downloading,
                colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = OnAccent),
            ) { Text(if (s.updateError != null) "Tentar de novo" else "Atualizar", fontWeight = FontWeight.Bold) }
        },
        dismissButton = {
            if (!downloading) Row {
                TextButton(onClick = { vm.skipUpdate() }) { Text("Pular", color = Muted) }
                TextButton(onClick = { vm.dismissUpdate() }) { Text("Depois", color = TextMain) }
            }
        },
    )
}

@Composable
private fun Header(s: UiState, vm: ClipikViewModel) {
    var showAccounts by remember { mutableStateOf(false) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Titulo("Clipik", 34)
            Text("YouTube, X, Twitch e Instagram", color = Muted, fontSize = 15.sp)
        }
        IconButton(onClick = { showAccounts = true }) {
            Box {
                Icon(Icons.Rounded.AccountCircle, "Contas", tint = TextMain,
                    modifier = Modifier.size(28.dp))
                if (s.accounts.isNotEmpty()) Box(
                    Modifier.size(10.dp).clip(CircleShape).background(Success).align(Alignment.BottomEnd)
                )
            }
        }
    }
    if (showAccounts) AccountsDialog(s, vm) { showAccounts = false }
}

@Composable
private fun AccountsDialog(s: UiState, vm: ClipikViewModel, onClose: () -> Unit) {
    val context = LocalContext.current
    val loginLauncher = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        vm.refreshAccounts()
    }
    AlertDialog(
        onDismissRequest = onClose,
        shape = Painel,
        containerColor = Surface,
        title = { Titulo("Contas", 24) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Text(
                    "Entre para baixar posts que só abrem com conta (comum no Instagram). " +
                        "O login fica só neste celular.",
                    color = Muted, fontSize = 13.sp,
                )
                Site.entries.forEach { site ->
                    val logged = site in s.accounts
                    Row(
                        Modifier.fillMaxWidth().clip(Field).background(Surface2).padding(start = 14.dp, end = 6.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Column(Modifier.weight(1f).padding(vertical = 10.dp)) {
                            Text(site.label, color = TextMain, fontWeight = FontWeight.Bold)
                            Row(verticalAlignment = Alignment.CenterVertically) {
                                if (logged) Icon(Icons.Rounded.CheckCircle, null, tint = Success,
                                    modifier = Modifier.size(14.dp).padding(end = 2.dp))
                                Text(if (logged) "Conectado" else "Não conectado",
                                    color = if (logged) Success else Muted, fontSize = 12.sp)
                            }
                        }
                        TextButton(onClick = {
                            if (logged) vm.logout(site)
                            else loginLauncher.launch(
                                Intent(context, LoginActivity::class.java).putExtra(LoginActivity.EXTRA_SITE, site.name)
                            )
                        }) { Text(if (logged) "Sair" else "Entrar", color = if (logged) Danger else Accent) }
                    }
                }
                Text(
                    "YouTube: o Google não permite login dentro de outros apps. Se o YouTube pedir " +
                        "verificação, troque de rede (Wi-Fi ↔ dados móveis).",
                    color = Muted, fontSize = 12.sp,
                )
            }
        },
        confirmButton = { TextButton(onClick = onClose) { Text("Fechar", color = Accent) } },
    )
}

/** Painel colorido do topo, com os círculos de luz do Pulso e da Vitrine */
@Composable
private fun Hero(content: @Composable ColumnScope.() -> Unit) {
    val c = LocalCores.current
    Column(
        Modifier.fillMaxWidth().clip(Painel).drawBehind {
            drawRect(Brush.linearGradient(listOf(c.heroTop, c.heroBase),
                start = Offset(size.width * .25f, 0f), end = Offset(size.width * .75f, size.height)))
            drawCircle(Color.White.copy(alpha = .10f), 150.dp.toPx(), Offset(size.width - 50.dp.toPx(), 10.dp.toPx()))
            drawCircle(Color.White.copy(alpha = .07f), 90.dp.toPx(), Offset(20.dp.toPx(), size.height - 10.dp.toPx()))
        }.padding(24.dp),
        content = content,
    )
}

/** Botão do painel: branco (principal) ou translúcido (secundário) */
@Composable
private fun HeroButton(text: String, modifier: Modifier, icon: ImageVector? = null, primary: Boolean = false,
                       enabled: Boolean = true, onClick: () -> Unit) {
    val content = if (primary) LocalCores.current.heroBase else Color.White
    val container = if (primary) Color.White else Color.White.copy(alpha = .18f)
    Button(
        onClick = onClick, enabled = enabled, modifier = modifier.height(48.dp), shape = Field,
        colors = ButtonDefaults.buttonColors(
            containerColor = container, contentColor = content,
            disabledContainerColor = container.copy(alpha = container.alpha * .6f),
            disabledContentColor = content.copy(alpha = .7f)),
    ) {
        icon?.let { Icon(it, null, Modifier.size(18.dp)); Spacer(Modifier.width(8.dp)) }
        Text(text, fontSize = 16.sp, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun InputPanel(s: UiState, vm: ClipikViewModel) {
    @Suppress("DEPRECATION")
    val clipboard = LocalClipboardManager.current
    val focus = LocalFocusManager.current
    val suave = Color.White.copy(alpha = .86f)
    val azul = LocalCores.current.heroBase

    Hero {
        if (s.info == null) {
            Row(Modifier.fillMaxWidth()) {
                Text("Baixar", color = suave, fontSize = 15.sp, fontWeight = FontWeight.Medium, modifier = Modifier.weight(1f))
                Text("MP4 · MP3 · GIF", color = suave, fontSize = 15.sp, fontWeight = FontWeight.Medium)
            }
            Titulo("Cole um link", 38, Modifier.padding(top = 8.dp), color = Color.White)
            Text("Ou, no app do vídeo, toque em Compartilhar e escolha o Clipik", color = suave, fontSize = 15.sp,
                lineHeight = 20.sp, modifier = Modifier.padding(top = 2.dp, bottom = 18.dp))
        } else {
            Text("Baixar outro", color = suave, fontSize = 15.sp, fontWeight = FontWeight.Medium,
                modifier = Modifier.padding(bottom = 12.dp))
        }

        OutlinedTextField(
            value = s.url,
            onValueChange = vm::setUrl,
            modifier = Modifier.fillMaxWidth(),
            singleLine = true,
            shape = Field,
            placeholder = { Text("Link do vídeo") },
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri, imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { focus.clearFocus(); vm.fetch() }),
            // o campo é branco também no tema escuro, como no Pulso
            colors = OutlinedTextFieldDefaults.colors(
                focusedContainerColor = Color.White, unfocusedContainerColor = Color.White,
                focusedBorderColor = Color.Transparent, unfocusedBorderColor = Color.Transparent,
                focusedTextColor = azul, unfocusedTextColor = azul, cursorColor = azul,
                focusedPlaceholderColor = Color(0xFF6B7587), unfocusedPlaceholderColor = Color(0xFF6B7587),
            ),
        )
        Spacer(Modifier.height(10.dp))
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            HeroButton("Colar", Modifier.weight(1f), Icons.Rounded.ContentPaste) {
                val text = clipboard.getText()?.text
                if (!text.isNullOrBlank()) {
                    vm.setUrl(ClipikViewModel.extractUrl(text) ?: text.trim()); focus.clearFocus(); vm.fetch()
                }
            }
            HeroButton("Buscar", Modifier.weight(1f), primary = true,
                enabled = s.phase != Phase.FETCHING && s.phase != Phase.DOWNLOADING) { focus.clearFocus(); vm.fetch() }
        }

        if (!s.engineReady || s.phase == Phase.FETCHING) {
            Spacer(Modifier.height(16.dp))
            LinearProgressIndicator(Modifier.fillMaxWidth().height(6.dp).clip(CircleShape),
                color = Color.White, trackColor = Color.White.copy(alpha = .25f))
            Text(
                if (!s.engineReady) "Preparando o motor de download (só demora na primeira vez)…"
                else "Analisando o vídeo…",
                color = suave, fontSize = 13.sp, modifier = Modifier.padding(top = 8.dp)
            )
        }
    }
}

@Composable
private fun ErrorCard(msg: String, onClose: () -> Unit) {
    Surface(color = LocalCores.current.dangerSoft, shape = Card) {
        Row(Modifier.fillMaxWidth().padding(start = 16.dp, top = 6.dp, bottom = 6.dp, end = 4.dp),
            verticalAlignment = Alignment.CenterVertically) {
            Text(msg, color = Danger, fontSize = 14.sp, modifier = Modifier.weight(1f).padding(vertical = 8.dp))
            IconButton(onClick = onClose) { Icon(Icons.Rounded.Close, "Fechar", tint = Danger) }
        }
    }
}

@Composable
private fun ResultCard(s: UiState, info: MediaInfo, vm: ClipikViewModel) {
    val context = LocalContext.current
    val busy = s.phase == Phase.DOWNLOADING || s.phase == Phase.PAUSED

    // Android 13+: pede (uma vez) para mostrar o progresso na notificação.
    // Se a pessoa negar, o download funciona igual — só não aparece a notificação.
    val notifLauncher = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {}
    val askNotifications = {
        if (Build.VERSION.SDK_INT >= 33 && ContextCompat.checkSelfPermission(
                context, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) notifLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
    }

    Surface(color = Surface, shape = Card) {
        Column(Modifier.fillMaxWidth().padding(16.dp)) {
            AsyncImage(
                model = info.thumbnail, contentDescription = null, contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f).clip(Field)
                    .background(Surface2)
            )
            Spacer(Modifier.height(14.dp))
            Text(
                info.platform.label, color = Color.White, fontSize = 12.sp,
                fontWeight = FontWeight.Bold,
                modifier = Modifier.clip(RoundedCornerShape(8.dp)).background(Color(info.platform.color))
                    .padding(horizontal = 8.dp, vertical = 3.dp)
            )
            Text(info.title, color = TextMain, fontSize = 20.sp, lineHeight = 25.sp, fontFamily = Nunito,
                fontWeight = FontWeight.ExtraBold,
                maxLines = 3, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 8.dp))
            val meta = listOfNotNull(
                info.uploader, info.durationSec?.let(::fmtDuration), info.views?.let(::fmtViews),
                if (info.count > 1) "${info.count} vídeos neste post (todos serão baixados)" else null,
            ).joinToString("  •  ")
            if (meta.isNotEmpty()) Text(meta, color = Muted, fontSize = 13.sp, modifier = Modifier.padding(top = 4.dp))

            Spacer(Modifier.height(16.dp))
            Segments(listOf(Mode.VIDEO to "Vídeo", Mode.AUDIO to "MP3", Mode.GIF to "GIF"), s.mode, !busy, vm::setMode)
            Spacer(Modifier.height(10.dp))
            when (s.mode) {
                Mode.AUDIO -> Picker(
                    label = "${s.kbps} kbps", enabled = !busy,
                    options = listOf(320, 192, 128).map { "$it kbps" to { vm.setKbps(it) } },
                )
                Mode.VIDEO -> Picker(
                    label = s.height?.let { "${it}p" } ?: "Melhor disponível", enabled = !busy,
                    options = info.heights.map { h -> "${h}p" to { vm.setHeight(h) } }
                        .ifEmpty { listOf("Melhor disponível" to { vm.setHeight(null) }) },
                )
                Mode.GIF -> GifOptions(s, vm, enabled = !busy)
            }

            if (s.phase == Phase.DOWNLOADING || s.phase == Phase.PAUSED || s.phase == Phase.DONE) {
                Spacer(Modifier.height(16.dp))
                LinearProgressIndicator(
                    progress = { s.progress },
                    modifier = Modifier.fillMaxWidth().height(8.dp).clip(CircleShape),
                    color = if (s.phase == Phase.DONE) Success else Accent, trackColor = Surface2,
                    drawStopIndicator = {},
                )
                Text(s.progressText, color = if (s.phase == Phase.DONE) Success else Muted, fontSize = 13.sp,
                    modifier = Modifier.padding(top = 6.dp))
            }

            Spacer(Modifier.height(16.dp))
            when (s.phase) {
                Phase.DOWNLOADING, Phase.PAUSED -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    val paused = s.phase == Phase.PAUSED
                    // GIF baixa um trecho curto de uma vez: não tem pausa
                    if (s.mode != Mode.GIF || paused) Button(
                        onClick = if (paused) vm::resume else vm::pause,
                        modifier = Modifier.weight(1f).height(52.dp), shape = Field,
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (paused) Accent else Surface2,
                            contentColor = if (paused) OnAccent else TextMain),
                    ) {
                        Icon(if (paused) Icons.Rounded.PlayArrow else Icons.Rounded.Pause, null, Modifier.size(20.dp))
                        Spacer(Modifier.width(6.dp))
                        Text(if (paused) "Continuar" else "Pausar", fontWeight = FontWeight.Bold)
                    }
                    OutlinedButton(
                        onClick = vm::cancel, modifier = Modifier.weight(1f).height(52.dp), shape = Field,
                        border = null,
                        colors = ButtonDefaults.outlinedButtonColors(containerColor = Surface2, contentColor = TextMain),
                    ) { Text("Cancelar") }
                }

                Phase.DONE -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = { s.saved.firstOrNull()?.let { open(context, it) } },
                        modifier = Modifier.weight(1f).height(52.dp), shape = Field,
                        colors = ButtonDefaults.buttonColors(containerColor = Success, contentColor = OnAccent),
                    ) { Icon(Icons.Rounded.PlayArrow, null); Spacer(Modifier.width(6.dp)); Text("Abrir", fontWeight = FontWeight.Bold) }
                    OutlinedButton(
                        onClick = { share(context, s.saved) },
                        modifier = Modifier.weight(1f).height(52.dp), shape = Field,
                        border = null,
                        colors = ButtonDefaults.outlinedButtonColors(containerColor = Surface2, contentColor = TextMain),
                    ) { Icon(Icons.Rounded.Share, null, Modifier.size(18.dp)); Spacer(Modifier.width(6.dp)); Text("Enviar") }
                }

                else -> Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    // No GIF, além do trecho escolhido, dá para transformar o vídeo inteiro
                    if (s.mode == Mode.GIF) OutlinedButton(
                        onClick = { askNotifications(); vm.download(fullGif = true) }, enabled = s.engineReady,
                        modifier = Modifier.weight(1f).height(52.dp), shape = Field, border = null,
                        colors = ButtonDefaults.outlinedButtonColors(containerColor = Surface2, contentColor = TextMain),
                    ) { Text("GIF completo", fontWeight = FontWeight.Bold, fontSize = 16.sp) }
                    Button(
                        onClick = { askNotifications(); vm.download() }, enabled = s.engineReady,
                        modifier = Modifier.weight(1f).height(52.dp), shape = Field,
                        colors = ButtonDefaults.buttonColors(containerColor = Accent, contentColor = OnAccent),
                    ) { Text("Baixar", fontWeight = FontWeight.Bold, fontSize = 16.sp) }
                }
            }
        }
    }
}

/** Seletor da família: trilho cinza com a opção escolhida em destaque */
@Composable
private fun <T> Segments(options: List<Pair<T, String>>, selected: T, enabled: Boolean, onSelect: (T) -> Unit) {
    Row(Modifier.fillMaxWidth().clip(Field).background(Surface2).padding(3.dp).alpha(if (enabled) 1f else .6f)) {
        options.forEach { (value, label) ->
            val on = value == selected
            Box(
                Modifier.weight(1f).height(42.dp).clip(RoundedCornerShape(10.dp))
                    .background(if (on) LocalCores.current.segment else Color.Transparent)
                    .selectable(on, enabled, Role.Tab) { onSelect(value) },
                Alignment.Center,
            ) {
                Text(label, color = TextMain, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
            }
        }
    }
}

@Composable
private fun GifOptions(s: UiState, vm: ClipikViewModel, enabled: Boolean) {
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(
                value = s.gifStart,
                onValueChange = vm::setGifStart,
                enabled = enabled,
                modifier = Modifier.weight(1f),
                singleLine = true,
                shape = Field,
                label = { Text("Início") },
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                colors = OutlinedTextFieldDefaults.colors(
                    focusedContainerColor = Bg, unfocusedContainerColor = Bg,
                    focusedBorderColor = Accent, unfocusedBorderColor = Border,
                    focusedTextColor = TextMain, unfocusedTextColor = TextMain,
                    focusedLabelColor = Accent, unfocusedLabelColor = Muted,
                ),
            )
            Box(Modifier.weight(1f).padding(top = 8.dp)) {
                Picker(
                    label = "${s.gifLength} s", enabled = enabled,
                    options = ClipikViewModel.GIF_LENGTHS.map { "$it segundos" to { vm.setGifLength(it) } },
                )
            }
        }
        Picker(
            label = "Largura ${s.gifWidth} px", enabled = enabled,
            options = ClipikViewModel.GIF_WIDTHS.map { "$it px" to { vm.setGifWidth(it) } },
        )
        Text("Baixar pega só esse trecho; GIF completo pega o vídeo todo (sem som).", color = Muted, fontSize = 12.sp)
    }
}

@Composable
private fun Picker(label: String, enabled: Boolean, options: List<Pair<String, () -> Unit>>) {
    var open by remember { mutableStateOf(false) }
    Box {
        OutlinedButton(
            onClick = { open = true }, enabled = enabled,
            modifier = Modifier.fillMaxWidth().height(48.dp), shape = Field,
            border = null,
            colors = ButtonDefaults.outlinedButtonColors(containerColor = Surface2, contentColor = TextMain),
        ) {
            Text(label, modifier = Modifier.weight(1f))
            Icon(Icons.Rounded.ExpandMore, null)
        }
        DropdownMenu(expanded = open, onDismissRequest = { open = false }, containerColor = Surface) {
            options.forEach { (text, action) ->
                DropdownMenuItem(text = { Text(text, color = TextMain) }, onClick = { action(); open = false })
            }
        }
    }
}

private fun open(context: android.content.Context, uri: Uri) {
    val type = context.contentResolver.getType(uri)
    val intent = Intent(Intent.ACTION_VIEW).setDataAndType(uri, type)
        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
    runCatching { context.startActivity(intent) }
}

private fun share(context: android.content.Context, uris: List<Uri>) {
    if (uris.isEmpty()) return
    val type = context.contentResolver.getType(uris.first()) ?: "*/*"
    val intent = if (uris.size == 1) {
        Intent(Intent.ACTION_SEND).setType(type).putExtra(Intent.EXTRA_STREAM, uris.first())
    } else {
        Intent(Intent.ACTION_SEND_MULTIPLE).setType(type).putParcelableArrayListExtra(Intent.EXTRA_STREAM, ArrayList(uris))
    }.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    context.startActivity(Intent.createChooser(intent, "Enviar").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
}

private fun fmtDuration(sec: Int): String {
    val h = sec / 3600; val m = sec % 3600 / 60; val s = sec % 60
    return if (h > 0) "%d:%02d:%02d".format(h, m, s) else "%d:%02d".format(m, s)
}

private fun fmtViews(n: Long): String {
    fun f(v: Double) = "%.1f".format(v).trimEnd('0').trimEnd(',', '.')
    return when {
        n >= 1_000_000_000 -> "${f(n / 1e9)} bi visualizações"
        n >= 1_000_000 -> "${f(n / 1e6)} mi visualizações"
        n >= 1_000 -> "${f(n / 1e3)} mil visualizações"
        else -> "$n visualizações"
    }
}
