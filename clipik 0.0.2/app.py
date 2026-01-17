import os
import threading
import customtkinter as ctk
from tkinter import messagebox
import yt_dlp
from PIL import Image
import requests
from io import BytesIO
import sys
import webbrowser # Necessário para abrir o link do GitHub

# --- FUNÇÃO DE CAMINHO PARA RECURSOS ---
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

COLOR_BG = "#0f172a"
COLOR_CARD = "#1e293b"
COLOR_ACCENT = "#3b82f6"
COLOR_SUCCESS = "#10b981"
COLOR_TEXT_MAIN = "#ffffff"

ctk.set_appearance_mode("Dark")

class ClipikPro(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Clipik - Pro Downloader")
        self.geometry("850x760") # Aumentado um pouco para acomodar os créditos
        self.configure(fg_color=COLOR_BG)
        
        # Variável para controlar a mensagem do primeiro download
        self.is_first_download = True

        # --- CORREÇÃO: Criar a pasta imediatamente ao abrir o app ---
        self.out_folder = "Clipik - Downloads"
        if not os.path.exists(self.out_folder):
            try: os.makedirs(self.out_folder)
            except: pass

        try:
            icon_file = resource_path("clipik.ico")
            if os.path.exists(icon_file):
                self.iconbitmap(icon_file)
                self.after(200, lambda: self.iconbitmap(icon_file))
        except: pass

        # --- UI LAYOUT ---
        self.setup_header()
        
        self.subtitle = ctk.CTkLabel(self, text="Clipik - O jeito mais rápido de baixar vídeos e áudios", font=("Inter", 14), text_color="#ffffff")
        self.subtitle.pack(pady=(5, 20))

        # Barra de busca
        self.search_container = ctk.CTkFrame(self, fg_color="transparent")
        self.search_container.pack(pady=10, padx=50, fill="x")

        self.url_entry = ctk.CTkEntry(
            self.search_container, 
            placeholder_text="Cole o link do YouTube aqui...", 
            height=50, 
            fg_color="#020617", 
            border_color="#334155",
            text_color=COLOR_TEXT_MAIN,
            font=("Inter", 14)
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.search_btn = ctk.CTkButton(
            self.search_container, 
            text="BUSCAR", 
            width=140, 
            height=50, 
            font=("Inter", 14, "bold"),
            fg_color=COLOR_ACCENT,
            hover_color="#2563eb",
            text_color_disabled="#ffffff",
            command=self.fetch_info_thread
        )
        self.search_btn.pack(side="right")

        # --- COMPONENTE DE LOADING (Geral) ---
        self.loading_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.loading_text = ctk.CTkLabel(self.loading_frame, text="Analisando vídeo, aguarde...", font=("Inter", 14, "italic"), text_color=COLOR_ACCENT)
        self.loading_text.pack()
        self.loading_bar = ctk.CTkProgressBar(self.loading_frame, width=300, height=8, indeterminate_speed=1.5, progress_color=COLOR_ACCENT)
        self.loading_bar.pack(pady=10)

        # Card de Informações
        self.info_card = ctk.CTkFrame(self, fg_color=COLOR_CARD, corner_radius=20, border_width=1, border_color="#334155")
        
        self.thumb_label = ctk.CTkLabel(self.info_card, text="")
        self.thumb_label.grid(row=0, column=0, padx=25, pady=25, rowspan=4)

        self.video_title = ctk.CTkLabel(
            self.info_card, text="", 
            font=("Inter", 18, "bold"), 
            text_color=COLOR_TEXT_MAIN,
            wraplength=400, justify="left"
        )
        self.video_title.grid(row=0, column=1, sticky="nw", pady=(25, 0), padx=(0, 20))

        self.quality_menu = ctk.CTkOptionMenu(
            self.info_card, 
            values=[], 
            width=220, 
            height=35,
            fg_color="#0f172a",
            button_color=COLOR_ACCENT,
            button_hover_color="#2563eb"
        )
        self.quality_menu.grid(row=1, column=1, sticky="w", pady=10)

        self.progress_label = ctk.CTkLabel(self.info_card, text="Progresso: 0%", font=("Inter", 12), text_color="#94a3b8")
        self.progress_label.grid(row=2, column=1, sticky="w", pady=(10, 0))
        
        self.p_bar = ctk.CTkProgressBar(self.info_card, width=350, height=10, progress_color=COLOR_ACCENT, fg_color="#020617")
        self.p_bar.grid(row=3, column=1, sticky="w", pady=(0, 25))
        self.p_bar.set(0)

        # Botões de Download
        self.dl_container = ctk.CTkFrame(self, fg_color="transparent")
        
        self.btn_video = ctk.CTkButton(
            self.dl_container, text="BAIXAR VÍDEO", 
            fg_color=COLOR_ACCENT, height=45, width=180, 
            font=("Inter", 13, "bold"),
            text_color_disabled="#ffffff",
            command=lambda: self.start_dl_thread("video")
        )
        self.btn_video.pack(side="left", padx=10)
        
        self.btn_audio = ctk.CTkButton(
            self.dl_container, text="BAIXAR MP3", 
            fg_color=COLOR_SUCCESS, height=45, width=180, 
            font=("Inter", 13, "bold"),
            text_color_disabled="#ffffff",
            command=lambda: self.start_dl_thread("audio")
        )
        self.btn_audio.pack(side="left", padx=10)

        # Créditos GitHub no final
        self.github_label = ctk.CTkLabel(
            self, text="github.com/oscargrs", 
            font=("Inter", 12, "underline"), 
            text_color="#64748b", 
            cursor="hand2"
        )
        self.github_label.pack(side="bottom", pady=15)
        self.github_label.bind("<Button-1>", lambda e: webbrowser.open("https://github.com/oscargrs"))

    def setup_header(self):
        try:
            img_path = resource_path("clipik.png")
            if os.path.exists(img_path):
                logo_img = Image.open(img_path)
                self.ctk_logo = ctk.CTkImage(light_image=logo_img, dark_image=logo_img, size=(180, 180))
                self.header = ctk.CTkLabel(self, image=self.ctk_logo, text="")
            else: raise Exception
        except:
            self.header = ctk.CTkLabel(self, text="CLIPIK", font=("Inter", 48, "bold"), text_color=COLOR_ACCENT)
        self.header.pack(pady=(30, 0))

    def fetch_info_thread(self):
        url = self.url_entry.get()
        if not url: return
        self.info_card.pack_forget()
        self.dl_container.pack_forget()
        self.search_btn.configure(state="disabled", text="BUSCANDO...")
        self.loading_text.configure(text="Analisando vídeo, aguarde...")
        self.loading_frame.pack(pady=40)
        self.loading_bar.start()
        threading.Thread(target=self.fetch_info, args=(url,), daemon=True).start()

    def fetch_info(self, url):
        try:
            with yt_dlp.YoutubeDL({'quiet': True, 'nocheckcertificate': True}) as ydl:
                info = ydl.extract_info(url, download=False)
                formats = []
                seen_res = set()
                for f in info.get('formats', []):
                    if f.get('vcodec') != 'none' and f.get('height'):
                        res = f"{f['height']}p"
                        if res not in seen_res:
                            formats.append(f"{res} ({f['ext']})")
                            seen_res.add(res)
                formats = sorted(formats, key=lambda x: int(x.split('p')[0]), reverse=True)
                resp = requests.get(info['thumbnail'], timeout=10)
                img = Image.open(BytesIO(resp.content))
                ctk_img = ctk.CTkImage(img, size=(280, 158))
                self.after(0, lambda: self.display_video_info(info['title'], formats, ctk_img))
        except:
            self.after(0, self.stop_loading)
            self.after(0, lambda: messagebox.showerror("Erro", "Link inválido ou erro de conexão."))

    def stop_loading(self):
        self.loading_bar.stop()
        self.loading_frame.pack_forget()
        self.search_btn.configure(state="normal", text="BUSCAR")
        self.btn_video.configure(state="normal", text="BAIXAR VÍDEO")
        self.btn_audio.configure(state="normal", text="BAIXAR MP3")

    def display_video_info(self, title, formats, img):
        self.stop_loading()
        self.info_card.pack(pady=30, padx=50, fill="x")
        self.dl_container.pack(pady=10)
        self.video_title.configure(text=title)
        self.quality_menu.configure(values=formats)
        self.quality_menu.set(formats[0])
        self.thumb_label.configure(image=img)
        self.p_bar.set(0)
        self.progress_label.configure(text="Pronto para baixar")

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            p = d.get('_percent_str', '0%').replace('%','')
            try:
                float_p = float(p) / 100
                self.after(0, lambda: self.update_progress_ui(float_p, f"Baixando: {p.strip()}%"))
            except: pass
        elif d['status'] == 'finished':
            self.after(0, lambda: self.update_progress_ui(1, "Convertendo arquivo..."))

    def update_progress_ui(self, val, text):
        self.p_bar.set(val)
        self.progress_label.configure(text=text)

    def start_dl_thread(self, mode):
        if mode == "video":
            self.btn_video.configure(state="disabled", text="BAIXANDO...")
        else:
            self.btn_audio.configure(state="disabled", text="BAIXANDO...")
        
        # Define a mensagem de download baseada se é a primeira vez
        if self.is_first_download:
            msg = "O primeiro download demora um pouco mais (iniciando codecs)..."
        else:
            msg = "Iniciando download..."

        self.loading_text.configure(text=msg)
        self.loading_frame.pack(pady=10)
        self.loading_bar.start()

        url = self.url_entry.get()
        quality = self.quality_menu.get().split('p')[0]
        threading.Thread(target=self.download, args=(url, mode, quality), daemon=True).start()

    def download(self, url, mode, quality):
        if not os.path.exists(self.out_folder): os.makedirs(self.out_folder)
        
        ffmpeg_exe = resource_path("ffmpeg.exe")
        ffmpeg_dir = os.path.dirname(ffmpeg_exe)
        suffix = f" [{quality}p]" if mode == "video" else " [192kbps]"

        ydl_opts = {
            'outtmpl': f'{self.out_folder}/%(title)s{suffix}.%(ext)s',
            'progress_hooks': [self.progress_hook],
            'nocheckcertificate': True,
            'ffmpeg_location': ffmpeg_dir if os.path.exists(ffmpeg_exe) else None,
            'overwrites': False,
            'retries': 10,
            'fragment_retries': 10,
            'continuedl': True,
            'quiet': True,           # Adicionado para evitar alertas do Windows
            'no_warnings': True      # Adicionado para compatibilidade limpa
        }

        if mode == "audio":
            ydl_opts.update({
                'format': 'bestaudio/best',
                'postprocessors': [{'key': 'FFmpegExtractAudio','preferredcodec': 'mp3','preferredquality': '192'}],
            })
        else:
            # --- CORREÇÃO DE COMPATIBILIDADE: Força áudio AAC (m4a) e vídeo MP4 ---
            # Isso evita o codec Opus que o reprodutor do Windows não suporta nativamente
            ydl_opts.update({
                'format': f'bestvideo[height<={quality}][ext=mp4]+bestaudio[ext=m4a]/best[height<={quality}][ext=mp4]/best',
                'merge_output_format': 'mp4'
            })

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            # Se completou com sucesso, desativa a flag de primeiro download
            self.is_first_download = False
            self.after(0, lambda: messagebox.showinfo("Sucesso", f"Download concluído!\nSalvo em: {self.out_folder}"))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Erro", f"Erro: {e}"))
        
        self.after(0, self.stop_loading)
        self.after(0, lambda: self.progress_label.configure(text="Download concluído!"))

if __name__ == "__main__":
    app = ClipikPro()
    app.mainloop()