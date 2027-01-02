<div align="center">

<img src="clipik_logo.png" width="96" alt="Logo do Clipik">

# Clipik

**Baixe vídeos, músicas e GIFs do YouTube, X, Twitch e Instagram — é só arrastar o link.**

Grátis, open-source e sem anúncios · Windows e Android

[![Última versão](https://img.shields.io/github/v/release/oscargrs/Clipik?label=vers%C3%A3o&color=2d84ff)](https://github.com/oscargrs/Clipik/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/oscargrs/Clipik/total?color=2d84ff)](https://github.com/oscargrs/Clipik/releases)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0b0f17)
![Android](https://img.shields.io/badge/Android-10%2B-0b0f17)
![Python](https://img.shields.io/badge/Python-3.10%2B-0b0f17)

### [⬇ Windows](https://github.com/oscargrs/Clipik/releases/latest/download/Clipik.exe) &nbsp;·&nbsp; [⬇ Android](https://github.com/oscargrs/Clipik/releases/latest/download/Clipik-android-arm64.apk)

<sub>Windows: um único arquivo de ~20 MB, não precisa instalar · Android: APK para Android 10 ou mais novo · <a href="#english">English below</a></sub>

<br>

<img src="docs/tela-inicial.png" width="45%" alt="Tela inicial do Clipik, no tema claro">&nbsp;&nbsp;
<img src="docs/baixando.png" width="45%" alt="Clipik baixando um vídeo, no tema escuro">

</div>

---

## ✨ Funcionalidades

| | |
|---|---|
| 🖱️ **Arrastar e soltar** | Arraste o link do navegador (ou um atalho `.url`) para a janela e o vídeo carrega na hora. Também dá para colar com um clique. |
| 🌐 **4 plataformas** | **YouTube**, **X/Twitter** (vídeos e GIFs), **Twitch** (clipes e VODs) e **Instagram** (reels e posts, inclusive carrosséis com vários vídeos). |
| 🎬 **Vídeo em MP4** | Escolha a qualidade — de 144p a 4K, conforme o que o vídeo oferece. Arquivos que tocam em qualquer lugar: Windows, TV, celular. |
| 🎵 **Música em MP3** | Extraia só o áudio em 128, 192 ou 320 kbps. |
| 🎞️ **GIF** | Escolha de onde começar e a duração (3 a 30 s) e transforme o trecho em GIF animado, com cores otimizadas — ou clique em **GIF completo** para transformar o vídeo inteiro. |
| ⏸️ **Pausar e continuar** | Pause um download e continue depois de onde parou. |
| 🔐 **Login pelo navegador** | Para posts que exigem conta (comum no Instagram), o Clipik usa o login que você já tem no navegador. |
| 📊 **Progresso em tempo real** | Porcentagem, velocidade e tempo restante; no fim, **Mostrar arquivo** abre a pasta com o arquivo selecionado. |
| 📁 **Pasta à sua escolha** | Por padrão salva em `Downloads\Clipik - Downloads`; mude quando quiser. |
| 🔄 **Atualização automática** | Quando sai uma versão nova, o Clipik avisa e se atualiza com um clique (ou clique na versão, no rodapé, para procurar). |
| 🌗 **Claro e escuro** | Acompanha o tema do Windows e do celular, com a mesma família visual do [Pulso](https://github.com/oscargrs/Pulso) e da [Vitrine](https://github.com/oscargrs/Vitrine). |
| 🪶 **Leve** | ~20 MB. O FFmpeg (usado para juntar áudio e vídeo e gerar MP3) é baixado automaticamente só na primeira vez que for necessário. |

## 🚀 Como usar

1. [Baixe o `Clipik.exe`](https://github.com/oscargrs/Clipik/releases/latest/download/Clipik.exe) e abra.
2. **Arraste** o link do vídeo para a janela — ou copie o link e clique em **Colar**.
3. Escolha **Vídeo**, **Áudio MP3** ou **GIF** e a qualidade.
4. Clique em **Baixar** (dá para **Pausar** e continuar depois). Quando terminar, clique em **Mostrar arquivo**.

> **Atualizações:** quando sai uma versão nova, o Clipik avisa ao abrir e se atualiza sozinho com um clique — ele baixa o exe novo, troca o antigo e reabre. Para procurar na hora, clique no número da versão no rodapé.

> **Primeiro download:** o Clipik baixa uma vez os componentes de conversão (FFmpeg, ~87 MB) para `%LOCALAPPDATA%\Clipik`. Os próximos downloads começam na hora.

### 🔐 Posts que pedem login

Alguns posts do **Instagram** (e alguns do **X**) só abrem para quem está logado. Nesse caso:

1. Faça login no site pelo seu navegador.
2. No rodapé do Clipik, em **Login**, escolha esse navegador.
3. Busque o link de novo.

O **Firefox** é o mais confiável. O **Chrome** bloqueia o acesso de outros programas ao login — se der erro, use o Firefox ou feche o navegador antes de tentar. Os cookies são lidos no seu computador e usados apenas nas requisições ao próprio site do vídeo; o Clipik não os guarda nem envia para nenhum outro lugar.

## ❓ Problemas comuns

<details>
<summary><b>O Windows mostrou "O Windows protegeu o computador"</b></summary>

O executável não é assinado digitalmente, então o SmartScreen pode avisar na primeira vez. Clique em **Mais informações → Executar assim mesmo**.
</details>

<details>
<summary><b>Parou de baixar do YouTube / "Não foi possível abrir esse link"</b></summary>

As plataformas mudam com frequência e o Clipik precisa acompanhar. Baixe a [versão mais recente](https://github.com/oscargrs/Clipik/releases/latest). Se ainda não tiver saído uma, quem compila pelo código-fonte resolve rodando o `build.ps1` (ele atualiza o yt-dlp).
</details>

<details>
<summary><b>Faltam qualidades altas no YouTube</b></summary>

Instale o [Node.js](https://nodejs.org) ou o [Deno](https://deno.com). O Clipik usa automaticamente um deles para acessar todos os formatos do YouTube.
</details>

<details>
<summary><b>"Essa transmissão está ao vivo"</b></summary>

Lives não são baixadas enquanto acontecem. Quando a live da Twitch terminar, baixe o vídeo salvo (VOD) ou um clipe.
</details>

## 📱 Clipik para Android

O Clipik também tem versão para celular (Android 10 ou mais novo), com o mesmo visual e as mesmas plataformas. Tudo roda no próprio celular — sem servidor.

- **Compartilhar → Clipik:** no app do YouTube, X, Instagram ou Twitch, toque em *Compartilhar* e escolha o Clipik. A busca começa sozinha.
- Vídeo, **MP3** ou **GIF**. Vídeos vão para a **Galeria** (`Movies/Clipik`), GIFs para **Imagens** (`Pictures/Clipik`) e MP3 para **Música** (`Music/Clipik`).
- Download em segundo plano, com **Pausar**, **Continuar** e **Cancelar** no app e na notificação.
- **Login no Instagram e no X** (ícone de conta, no canto superior direito) para posts que exigem conta. O login fica só no celular.
- O motor de download (yt-dlp) **se atualiza sozinho** uma vez por dia, então o app continua funcionando quando os sites mudam.
- Quando sai uma versão nova do Clipik, o app avisa, baixa o APK certo para o seu celular e abre o instalador.

**Instalação:** baixe o APK na [página de releases](https://github.com/oscargrs/Clipik/releases/latest) — `Clipik-android-arm64.apk` serve para quase todos os celulares (use o `armeabi-v7a` em aparelhos antigos de 32 bits) — e permita a instalação de apps desconhecidos quando o Android pedir.

> O Google não permite login dentro de outros apps, então no celular não há login no YouTube. Se o YouTube pedir verificação anti-robô, troque de rede (Wi-Fi ↔ dados móveis). No Windows, use a opção **Login** com o Firefox.

O código está em [`android/`](android) (Kotlin + Jetpack Compose + [youtubedl-android](https://github.com/JunkFood02/youtubedl-android)). Para compilar: `cd android` e `.\gradlew.bat assembleRelease` (precisa do JDK 17 e do Android SDK).

## 🛠️ Para desenvolvedores

Feito em **Python** com [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) (interface), [yt-dlp](https://github.com/yt-dlp/yt-dlp) (downloads), [tkinterdnd2](https://github.com/Eliav2/tkinterdnd2) (arrastar e soltar) e [PyInstaller](https://pyinstaller.org) (executável).

**Rodar pelo código-fonte**

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app.py
```

**Gerar o `Clipik.exe`** — cria/atualiza o `.venv` com o yt-dlp mais recente e compila para `dist\Clipik.exe`:

```bash
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

**Estrutura**

```text
├── app.py              # aplicativo (interface + downloads)
├── app.spec            # configuração do PyInstaller (build enxuto, sem FFmpeg embutido)
├── build.ps1           # script de build
├── requirements.txt    # dependências
├── clipik.ico          # ícone
├── clipik_logo.png     # logo do README
├── fonts/              # Nunito, a fonte dos títulos (licença OFL)
├── dist/Clipik.exe     # executável
├── android/            # app Android (Kotlin + Jetpack Compose)
└── docs/               # site do Clipik (GitHub Pages) e imagens do README
```

**Lançar uma versão nova:** atualize `APP_VERSION` no `app.py` e `versionCode`/`versionName` em `android/app/build.gradle.kts`, compile e publique uma release com a tag `vX.Y.Z` contendo `Clipik.exe` e os APKs (`Clipik-android-arm64.apk`, `Clipik-android-armeabi-v7a.apk`, `Clipik-android-x86_64.apk`). Os apps comparam a própria versão com a tag da última release e oferecem a atualização.

## ⚖️ Aviso

O Clipik é um projeto **open-source** de [oscargrs](https://github.com/oscargrs), feito para fins educativos e backup pessoal. Baixe apenas conteúdo que você tem direito de baixar e respeite os termos de uso de cada plataforma.

---

<a id="english"></a>

<details>
<summary><h2>🇬🇧 English</h2></summary>

**Clipik** downloads videos, music and GIFs from **YouTube, X, Twitch and Instagram** — just drag the link in. Free, open-source and ad-free, for Windows and Android.

**[⬇ Download for Windows](https://github.com/oscargrs/Clipik/releases/latest/download/Clipik.exe)** (single ~20 MB file, no install needed) · **[⬇ Download for Android](https://github.com/oscargrs/Clipik/releases/latest/download/Clipik-android-arm64.apk)** (Android 10+)

### Features

- **Drag and drop** links (or `.url` shortcuts) onto the window, or paste with one click.
- **4 platforms:** YouTube, X/Twitter (videos and GIFs), Twitch (clips and VODs) and Instagram (reels and posts, including multi-video carousels).
- **MP4 video** from 144p up to 4K, playable anywhere.
- **MP3 audio** at 128, 192 or 320 kbps.
- **GIF**: pick a start time and length (3–30 s) and turn that clip into an animated GIF, or hit **GIF completo** to convert the whole video.
- **Pause and resume** downloads.
- **Browser login** for posts that require an account (common on Instagram).
- **Automatic updates:** when a new version is out, Clipik asks and updates itself with one click.
- **Live progress** with speed and time remaining; **Mostrar arquivo** opens the folder with the file selected.
- **Lightweight:** ~20 MB. FFmpeg is downloaded automatically (~87 MB, once) to `%LOCALAPPDATA%\Clipik` the first time it is needed.

### How to use

1. Download `Clipik.exe` and open it.
2. Drag the video link onto the window, or copy it and click **Colar**.
3. Pick **Vídeo**, **Áudio MP3** or **GIF** and the quality.
4. Click **Baixar**; when done, click **Mostrar arquivo**.

**Posts that require login:** sign in to the site in your browser, then pick that browser under **Login** in Clipik's footer. Firefox is the most reliable; Chrome blocks other programs from reading its login. Cookies are read on your computer and only used for requests to the video's own site; Clipik doesn't store them or send them anywhere else.

**Troubleshooting:** if Windows SmartScreen warns you, click *More info → Run anyway* (the exe is not code-signed). If downloads stop working, grab the latest release — platforms change often. Installing [Node.js](https://nodejs.org) or [Deno](https://deno.com) unlocks every YouTube quality. Live streams can't be downloaded while live.

### Android

There is also an Android version (Android 10+) in [`android/`](android): share a link to Clipik from the YouTube/X/Instagram/Twitch app and it downloads on the phone itself (no server). Video, MP3 or GIF; background downloads with pause/resume; in-app login for Instagram and X; yt-dlp updates itself daily and the app offers new Clipik versions as they come out. Get the APK from the [releases page](https://github.com/oscargrs/Clipik/releases/latest) (`Clipik-android-arm64.apk` fits almost every phone).

### Developers

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app.py
```

Build `dist\Clipik.exe` (updates yt-dlp first): `powershell -ExecutionPolicy Bypass -File .\build.ps1`

Built with Python, CustomTkinter, yt-dlp, tkinterdnd2 and PyInstaller. For educational purposes and personal backup only — respect each platform's terms of service.

</details>
