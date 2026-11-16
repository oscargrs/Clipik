# Clipik – YouTube Video Downloader

O **Clipik** é uma aplicação desktop moderna e intuitiva para download de vídeos e áudios do YouTube.  
Foi desenvolvida em **Python**, com foco em **velocidade**, **simplicidade** e, principalmente, **compatibilidade nativa com Windows**, garantindo que os ficheiros descarregados funcionem corretamente em qualquer reprodutor, sem erros de codec.


## Funcionalidades Principais

- **Arrastar e soltar**  
  Arraste um link (da barra de endereço, de uma página ou um atalho `.url`) para a janela e o vídeo é carregado na hora.

- **Download de Vídeo**  
  Escolha entre várias qualidades disponíveis (4K, 1080p, 720p, 480p, etc.).

- **Conversão para MP3**  
  Extração de áudio em **128, 192 ou 320 kbps**.

- **Compatibilidade Total**  
  Gera **MP4** e **MP3**, garantindo reprodução no Windows Media Player, Smart TVs e dispositivos móveis.

- **Gestão de Downloads**  
  Pasta de destino configurável (padrão: `Downloads\Clipik - Downloads`) e botão para mostrar o arquivo baixado.

- **Feedback em Tempo Real**  
  Progresso com velocidade e tempo restante durante o download e a conversão.

- **Executável leve (~20 MB)**  
  O FFmpeg não vai mais dentro do `.exe`: na primeira vez que for necessário, o Clipik baixa-o automaticamente para `%LOCALAPPDATA%\Clipik\ffmpeg` (ou usa um `ffmpeg.exe` que esteja ao lado do `Clipik.exe` ou no `PATH`).


## Pré-requisitos

Para executar o projeto a partir do código-fonte, é necessário:

- **Python 3.10 ou superior**
- **Node.js** ou **Deno** (recomendado) – o yt-dlp usa um runtime JavaScript para obter todos os formatos do YouTube.

### Ambiente virtual e bibliotecas

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app.py
```

## Como Utilizar

1. Arraste o link do vídeo para a janela do **Clipik** (ou copie e clique em **Colar**).
2. Escolha **Vídeo** ou **Áudio MP3** e a qualidade desejada.
3. Clique em **Baixar**.
4. No fim, clique em **Mostrar arquivo** para abrir a pasta com o ficheiro selecionado.


## Compilação para Executável (.exe)

O script `build.ps1` cria/atualiza o `.venv` (com o yt-dlp mais recente) e gera `dist\Clipik.exe`:

```bash
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

> Quando o YouTube muda e os downloads param de funcionar, basta voltar a correr o `build.ps1`: ele atualiza o yt-dlp antes de compilar.

## Estrutura do Repositório

```text
clipik
├── app.py                     # Código principal da aplicação
├── app.spec                   # Configuração do PyInstaller (build enxuto)
├── build.ps1                  # Script de build (venv + PyInstaller)
├── requirements.txt           # Dependências
├── clipik.png                 # Logótipo original
├── clipik_logo.png            # Logótipo pequeno usado na interface
├── clipik.ico                 # Ícone da aplicação
└── dist
    └── Clipik.exe             # Executável do programa
```

## Licença e Créditos

Este projeto é **open-source** e foi desenvolvido por **oscargrs**.

> **Nota:**  
> Este software destina-se a fins educativos e de backup pessoal.  
> Respeita sempre os termos de serviço das plataformas de conteúdo.

---

# Clipik – YouTube Video Downloader

**Clipik** is a modern and intuitive desktop application for downloading YouTube videos and audio.  
It was developed in **Python**, with a focus on **speed**, **simplicity**, and, above all, **native Windows compatibility**, ensuring that downloaded files work correctly on any media player, without codec errors.


## Main Features

- **Drag and drop**  
  Drag a link (from the address bar, a web page or a `.url` shortcut) onto the window and the video loads instantly.

- **Video Download**  
  Choose from multiple available qualities (4K, 1080p, 720p, 480p, etc.).

- **MP3 Conversion**  
  Audio extraction at **128, 192 or 320 kbps**.

- **Full Compatibility**  
  Produces **MP4** and **MP3**, ensuring playback on Windows Media Player, Smart TVs, and mobile devices.

- **Download Management**  
  Configurable destination folder (default: `Downloads\Clipik - Downloads`) and a button to show the downloaded file.

- **Real-Time Feedback**  
  Progress with speed and time remaining during download and conversion.

- **Lightweight executable (~20 MB)**  
  FFmpeg is no longer bundled in the `.exe`: the first time it is needed, Clipik downloads it automatically to `%LOCALAPPDATA%\Clipik\ffmpeg` (or uses an `ffmpeg.exe` next to `Clipik.exe` or on the `PATH`).


## Prerequisites

To run the project from the source code, the following is required:

- **Python 3.10 or higher**
- **Node.js** or **Deno** (recommended) – yt-dlp uses a JavaScript runtime to get every YouTube format.

### Virtual environment and libraries

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app.py
```

## How to Use

1. Drag the video link onto the **Clipik** window (or copy it and click **Colar**).
2. Pick **Vídeo** or **Áudio MP3** and the desired quality.
3. Click **Baixar**.
4. When it finishes, click **Mostrar arquivo** to open the folder with the file selected.


## Compiling to Executable (.exe)

The `build.ps1` script creates/updates `.venv` (with the latest yt-dlp) and produces `dist\Clipik.exe`:

```bash
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

> When YouTube changes and downloads stop working, just run `build.ps1` again: it updates yt-dlp before building.

## Repository Structure

```text
clipik
├── app.py                     # Main application code
├── app.spec                   # PyInstaller configuration (lean build)
├── build.ps1                  # Build script (venv + PyInstaller)
├── requirements.txt           # Dependencies
├── clipik.png                 # Original logo
├── clipik_logo.png            # Small logo used in the UI
├── clipik.ico                 # Application icon
└── dist
    └── Clipik.exe             # Program executable
```

## License and Credits

This project is **open-source** and was developed by **oscargrs**.

> **Note:**
> This software is intended for educational purposes and personal backup.
> Always respect the terms of service of content platforms.
