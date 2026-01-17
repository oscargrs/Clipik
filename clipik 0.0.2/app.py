import os
import threading
import customtkinter as ctk
from tkinter import messagebox
import yt_dlp
from PIL import Image
import requests
from io import BytesIO

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class EnokStreamPro(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("EnokStream Pro")
        self.geometry("800x600")
        
        # Variáveis de controle
        self.video_info = None
        self.selected_format_id = None
        
        # --- UI LAYOUT ---
        self.grid_columnconfigure(0, weight=1)

        # Header
        self.header = ctk.CTkLabel(self, text="ENOKSTREAM", font=("Orbitron", 36, "bold"), text_color="#3b82f6")
        self.header.pack(pady=(20, 0))
        
        # Container de Busca
        self.search_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.search_frame.pack(pady=20, padx=40, fill="x")
        
        self.url_entry = ctk.CTkEntry(self.search_frame, placeholder_text="Cole o link do YouTube aqui...", height=45)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.search_btn = ctk.CTkButton(self.search_frame, text="ANALISAR", width=120, height=45, command=self.fetch_info_thread)
        self.search_btn.pack(side="right")

        # --- ÁREA DE INFORMAÇÕES DO VÍDEO (Escondida inicialmente) ---
        self.info_card = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=15)
        # O card só aparece após a busca

        self.thumb_label = ctk.CTkLabel(self.info_card, text="")
        self.thumb_label.grid(row=0, column=0, padx=20, pady=20, rowspan=3)

        self.video_title = ctk.CTkLabel(self.info_card, text="", font=("Roboto", 18, "bold"), wraplength=400, justify="left")
        self.video_title.grid(row=0, column=1, sticky="nw", pady=(20, 0))

        # Seletor de Qualidade
        self.quality_label = ctk.CTkLabel(self.info_card, text="Qualidade disponível:")
        self.quality_label.grid(row=1, column=1, sticky="sw", pady=(0, 45))
        
        self.quality_menu = ctk.CTkOptionMenu(self.info_card, values=["Buscando..."], width=200)
        self.quality_menu.grid(row=1, column=1, sticky="sw")

        # Botões de Ação
        self.btn_frame = ctk.CTkFrame(self.info_card, fg_color="transparent")
        self.btn_frame.grid(row=2, column=1, sticky="se", padx=20, pady=20)

        self.dl_video_btn = ctk.CTkButton(self.btn_frame, text="BAIXAR VÍDEO", fg_color="#2563eb", command=lambda: self.start_dl_thread("video"))
        self.dl_video_btn.pack(side="left", padx=5)

        self.dl_audio_btn = ctk.CTkButton(self.btn_frame, text="BAIXAR MP3", fg_color="#059669", command=lambda: self.start_dl_thread("audio"))
        self.dl_audio_btn.pack(side="left", padx=5)

        # Barra de Status/Progresso
        self.status_label = ctk.CTkLabel(self, text="", text_color="#94a3b8")
        self.status_label.pack(side="bottom", pady=10)

    # --- LÓGICA DE BUSCA ---
    def fetch_info_thread(self):
        url = self.url_entry.get()
        if not url: return
        self.search_btn.configure(state="disabled", text="AGUARDE...")
        threading.Thread(target=self.fetch_info, args=(url,), daemon=True).start()

    def fetch_info(self, url):
        try:
            with yt_dlp.YoutubeDL({'quiet': True, 'nocheckcertificate': True}) as ydl:
                info = ydl.extract_info(url, download=False)
                self.video_info = info
                
                # Filtrar resoluções únicas
                formats = []
                seen_res = set()
                for f in info.get('formats', []):
                    if f.get('vcodec') != 'none' and f.get('height'):
                        res = f"{f['height']}p"
                        if res not in seen_res:
                            formats.append(f"{res} ({f['ext']})")
                            seen_res.add(res)
                
                formats = sorted(formats, key=lambda x: int(x.split('p')[0]), reverse=True)

                # Baixar Thumbnail
                response = requests.get(info['thumbnail'])
                img_data = Image.open(BytesIO(response.content))
                ctk_img = ctk.CTkImage(light_image=img_data, dark_image=img_data, size=(240, 135))

                # Atualizar UI na thread principal
                self.after(0, lambda: self.show_video_card(info['title'], formats, ctk_img))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Erro", f"Não foi possível obter informações: {e}"))
            self.after(0, lambda: self.search_btn.configure(state="normal", text="ANALISAR"))

    def show_video_card(self, title, formats, img):
        self.info_card.pack(pady=20, padx=40, fill="x")
        self.video_title.configure(text=title)
        self.quality_menu.configure(values=formats)
        self.quality_menu.set(formats[0])
        self.thumb_label.configure(image=img)
        self.search_btn.configure(state="normal", text="ANALISAR")

    # --- LÓGICA DE DOWNLOAD ---
    def start_dl_thread(self, mode):
        url = self.url_entry.get()
        quality = self.quality_menu.get().split('p')[0] # Pega só o número (ex: 1080)
        self.toggle_buttons("disabled")
        threading.Thread(target=self.download, args=(url, mode, quality), daemon=True).start()

    def download(self, url, mode, quality):
        folder = "downloads"
        if not os.path.exists(folder): os.makedirs(folder)

        ydl_opts = {
            'outtmpl': f'{folder}/%(title)s.%(ext)s',
            'nocheckcertificate': True,
            'ffmpeg_location': os.getcwd() if os.path.exists("ffmpeg.exe") else None
        }

        if mode == "audio":
            self.after(0, lambda: self.status_label.configure(text="Convertendo para MP3..."))
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}],
            })
        else:
            self.after(0, lambda: self.status_label.configure(text=f"Baixando em {quality}p..."))
            ydl_opts.update({
                'format': f'bestvideo[height<={quality}]+bestaudio/best[ext=m4a]/best[height<={quality}]',
                'merge_output_format': 'mp4'
            })

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            self.after(0, lambda: messagebox.showinfo("Sucesso", "Download Finalizado!"))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Erro", str(e)))
        
        self.after(0, lambda: self.toggle_buttons("normal"))
        self.after(0, lambda: self.status_label.configure(text=""))

    def toggle_buttons(self, state):
        self.dl_video_btn.configure(state=state)
        self.dl_audio_btn.configure(state=state)

if __name__ == "__main__":
    app = EnokStreamPro()
    app.mainloop()