import os
import sys
import threading
import customtkinter as ctk
from tkinter import filedialog, messagebox
import yt_dlp

# --- CONFIGURAÇÃO INICIAL ---
ctk.set_appearance_mode("Dark")  # Modo escuro
ctk.set_default_color_theme("blue")  # Tema azul (parecido com seu CSS)

class EnokStreamApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Configuração da Janela
        self.title("EnokStream | Pro Downloader")
        self.geometry("700x500")
        self.resizable(False, False)

        # Título
        self.title_label = ctk.CTkLabel(self, text="EnokStream", font=("Roboto", 32, "bold"), text_color="#3b82f6")
        self.title_label.pack(pady=(30, 5))
        
        self.subtitle = ctk.CTkLabel(self, text="Baixe vídeos e áudios de forma fácil e rápida", text_color="gray")
        self.subtitle.pack(pady=(0, 20))

        # Área de Input
        self.input_frame = ctk.CTkFrame(self)
        self.input_frame.pack(pady=10, padx=40, fill="x")

        self.url_entry = ctk.CTkEntry(self.input_frame, placeholder_text="Cole o URL do YouTube aqui...", height=40)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(10, 10), pady=10)

        # Opções de Formato (Radio Buttons)
        self.format_var = ctk.StringVar(value="video")
        
        self.radio_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.radio_frame.pack(pady=10)

        self.radio_video = ctk.CTkRadioButton(self.radio_frame, text="Vídeo (MP4)", variable=self.format_var, value="video")
        self.radio_video.pack(side="left", padx=20)
        
        self.radio_audio = ctk.CTkRadioButton(self.radio_frame, text="Áudio (MP3)", variable=self.format_var, value="audio")
        self.radio_audio.pack(side="left", padx=20)

        # Botão de Download
        self.download_btn = ctk.CTkButton(self, text="BAIXAR AGORA", command=self.start_download_thread, height=50, font=("Roboto", 16, "bold"), fg_color="#059669", hover_color="#047857")
        self.download_btn.pack(pady=30, padx=40, fill="x")

        # Barra de Progresso e Status
        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.pack()
        
        self.progress_bar = ctk.CTkProgressBar(self, width=400)
        self.progress_bar.set(0)
        self.progress_bar.pack(pady=10)
        self.progress_bar.pack_forget() # Esconde a barra no início

    def start_download_thread(self):
        url = self.url_entry.get()
        if not url:
            messagebox.showwarning("Atenção", "Por favor, insira uma URL.")
            return

        # Desabilita botão para evitar cliques duplos
        self.download_btn.configure(state="disabled", text="PROCESSANDO...")
        self.progress_bar.pack(pady=10) # Mostra barra
        self.progress_bar.start()
        
        # Roda o download em uma thread separada para não travar a janela
        threading.Thread(target=self.run_download, args=(url,)).start()

    def run_download(self, url):
        mode = self.format_var.get()
        
        # Define onde salvar
        save_dir = "downloads"
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)

        # Opções do yt-dlp
        ydl_opts = {
            'outtmpl': os.path.join(save_dir, '%(title)s.%(ext)s'),
            'quiet': True,
            'nocheckcertificate': True,
        }

        if mode == 'audio':
            self.update_status("Extraindo áudio...")
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            })
        else:
            self.update_status("Baixando melhor vídeo...")
            ydl_opts.update({
                'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            })

        try:
            # Importante: Garantir que ffmpeg.exe esteja na pasta ou no PATH
            # Se você tiver o ffmpeg.exe na mesma pasta do script:
            ffmpeg_local = os.path.join(os.getcwd(), 'ffmpeg.exe')
            if os.path.exists(ffmpeg_local):
                ydl_opts['ffmpeg_location'] = os.getcwd()

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                self.update_status("Baixando...")
                ydl.download([url])
            
            self.finish_download(True)
        except Exception as e:
            print(e)
            self.finish_download(False, str(e))

    def update_status(self, text):
        # Atualiza o texto na thread principal
        self.status_label.configure(text=text)

    def finish_download(self, success, error_msg=""):
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.download_btn.configure(state="normal", text="BAIXAR AGORA")
        self.status_label.configure(text="")

        if success:
            messagebox.showinfo("Sucesso", "Download concluído! Verifique a pasta 'downloads'.")
        else:
            messagebox.showerror("Erro", f"Falha no download:\n{error_msg}")

if __name__ == "__main__":
    # Garante suporte a DPI alto no Windows (texto nítido)
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    app = EnokStreamApp()
    app.mainloop()