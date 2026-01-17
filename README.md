# Clipik – YouTube Video Downloader

O **Clipik** é uma aplicação desktop moderna e intuitiva para download de vídeos e áudios do YouTube.  
Foi desenvolvida em **Python**, com foco em **velocidade**, **simplicidade** e, principalmente, **compatibilidade nativa com Windows**, garantindo que os ficheiros descarregados funcionem corretamente em qualquer reprodutor, sem erros de codec.


## Funcionalidades Principais

- **Download de Vídeo**  
  Escolha entre várias qualidades disponíveis (1080p, 720p, 480p, etc.).

- **Conversão para MP3**  
  Extração de áudio em alta qualidade (**192 kbps**).

- **Compatibilidade Total**  
  Força os formatos **MP4 (AAC)** e **MP3**, garantindo reprodução no Windows Media Player, Smart TVs e dispositivos móveis.

- **Gestão de Downloads**  
  Criação automática de uma pasta dedicada para organização dos ficheiros.

- **Feedback em Tempo Real**  
  Barra de progresso detalhada durante o download e a conversão.


## Pré-requisitos

Para executar o projeto a partir do código-fonte, é necessário:

- **Python 3.10 ou superior**
- **FFmpeg**  
  Essencial para fusão de vídeo e áudio.  
  O executável `ffmpeg.exe` deve estar na pasta raiz do projeto.

### Bibliotecas Necessárias

```bash
pip install customtkinter yt-dlp pillow requests
```

## Como Utilizar

1. Copia o link do vídeo do YouTube.
2. Cola o link na barra de busca do **Clipik**.
3. Clica em **BUSCAR** para carregar as informações e a miniatura.
4. Seleciona a qualidade desejada.
5. Clica em **BAIXAR VÍDEO** ou **BAIXAR MP3**.


## Compilação para Executável (.exe)

Para gerar um ficheiro `.exe` único para distribuição, utiliza o **PyInstaller**:

```bash
pyinstaller --noconfirm --onefile --windowed \
--icon "clipik.ico" \
--add-data "clipik.png;." \
--add-data "ffmpeg.exe;." \
--name "Clipik" main.py
```

## Estrutura do Repositório

```text
├── main.py                # Código principal da aplicação
├── clipik.png             # Imagem do logótipo
├── clipik.ico             # Ícone da aplicação
├── ffmpeg.exe             # Motor de processamento de media (Windows)
└── Clipik - Downloads/    # Pasta gerada automaticamente para os downloads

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

- **Video Download**  
  Choose from multiple available qualities (1080p, 720p, 480p, etc.).

- **MP3 Conversion**  
  High-quality audio extraction (**192 kbps**).

- **Full Compatibility**  
  Forces **MP4 (AAC)** and **MP3** formats, ensuring playback on Windows Media Player, Smart TVs, and mobile devices.

- **Download Management**  
  Automatic creation of a dedicated folder for file organization.

- **Real-Time Feedback**  
  Detailed progress bar during download and conversion.


## Prerequisites

To run the project from the source code, the following is required:

- **Python 3.10 or higher**
- **FFmpeg**  
  Essential for video and audio merging.  
  The `ffmpeg.exe` executable must be in the project root folder.

### Required Libraries

```bash
pip install customtkinter yt-dlp pillow requests
```

## How to Use

1. Copy the YouTube video link.
2. Paste the link into the **Clipik** search bar.
3. Click **BUSCAR** to load the information and thumbnail.
4. Select the desired quality.
5. Click **BAIXAR VÍDEO** or **BAIXAR MP3**.


## Compiling to Executable (.exe)

To generate a single .exe file for distribution, use **PyInstaller**:

```bash
pyinstaller --noconfirm --onefile --windowed \
--icon "clipik.ico" \
--add-data "clipik.png;." \
--add-data "ffmpeg.exe;." \
--name "Clipik" main.py
```

## Repository Structure

```text
├── main.py                # Main application code
├── clipik.png             # Logo image
├── clipik.ico             # Application icon
├── ffmpeg.exe             # Media processing engine (Windows)
└── Clipik - Downloads/    # Folder automatically generated for downloads
```

## License and Credits

This project is **open-source** and was developed by **oscargrs**.

> **Note:**
> This software is intended for educational purposes and personal backup.
> Always respect the terms of service of content platforms.