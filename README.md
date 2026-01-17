# Clipik-YoutubeVideoDownloader



\# 🎬 Clipik – YouTube Downloader



O \*\*Clipik Pro\*\* é uma aplicação desktop moderna e intuitiva para download de vídeos e áudios do YouTube.  

Foi desenvolvida em \*\*Python\*\*, com foco em \*\*velocidade\*\*, \*\*simplicidade\*\* e, principalmente, \*\*compatibilidade nativa com Windows\*\*, garantindo que os ficheiros descarregados funcionem corretamente em qualquer reprodutor, sem erros de codec.



---



\## ✨ Funcionalidades Principais



\- 🎥 \*\*Download de Vídeo\*\*  

&nbsp; Escolha entre várias qualidades disponíveis (1080p, 720p, 480p, etc.).



\- 🎧 \*\*Conversão para MP3\*\*  

&nbsp; Extração de áudio em alta qualidade (\*\*192 kbps\*\*).



\- 🧩 \*\*Compatibilidade Total\*\*  

&nbsp; Força os formatos \*\*MP4 (AAC)\*\* e \*\*MP3\*\*, garantindo reprodução no Windows Media Player, Smart TVs e dispositivos móveis.



\- 🌙 \*\*Interface Moderna\*\*  

&nbsp; UI elegante com suporte a \*\*Modo Escuro (Dark Mode)\*\*.



\- 📁 \*\*Gestão de Downloads\*\*  

&nbsp; Criação automática de uma pasta dedicada para organização dos ficheiros.



\- 📊 \*\*Feedback em Tempo Real\*\*  

&nbsp; Barra de progresso detalhada durante o download e a conversão.



---



\## 🛠️ Pré-requisitos



Para executar o projeto a partir do código-fonte, é necessário:



\- \*\*Python 3.10 ou superior\*\*

\- \*\*FFmpeg\*\*  

&nbsp; Essencial para fusão de vídeo e áudio.  

&nbsp; O executável `ffmpeg.exe` deve estar na pasta raiz do projeto.



\### 📦 Bibliotecas Necessárias



```bash

pip install customtkinter yt-dlp pillow requests



\## 🚀 Como Utilizar



1\. Copia o link do vídeo do YouTube.

2\. Cola o link na barra de busca do \*\*Clipik Pro\*\*.

3\. Clica em \*\*BUSCAR\*\* para carregar as informações e a miniatura.

4\. Seleciona a qualidade desejada.

5\. Clica em \*\*BAIXAR VÍDEO\*\* ou \*\*BAIXAR MP3\*\*.



---



\## 📦 Compilação para Executável (.exe)



Para gerar um ficheiro `.exe` único para distribuição, utiliza o \*\*PyInstaller\*\*:



```bash

pyinstaller --noconfirm --onefile --windowed \\

--icon "clipik.ico" \\

--add-data "clipik.png;." \\

--add-data "ffmpeg.exe;." \\

--name "ClipikPro" main.py



\## 📂 Estrutura do Repositório



```text

├── main.py                # Código principal da aplicação

├── clipik.png             # Imagem do logótipo

├── clipik.ico             # Ícone da aplicação

├── ffmpeg.exe             # Motor de processamento de media (Windows)

└── Clipik - Downloads/    # Pasta gerada automaticamente para os downloads



\## ⚖️ Licença e Créditos



Este projeto é \*\*open-source\*\* e foi desenvolvido por \*\*oscargrs\*\*.



> \*\*Nota:\*\*  

> Este software destina-se a fins educativos e de backup pessoal.  

> Respeita sempre os termos de serviço das plataformas de conteúdo.

