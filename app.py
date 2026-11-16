import os
import re
import sys
import json
import ctypes
import shutil
import zipfile
import threading
import subprocess
import webbrowser
import urllib.request
from io import BytesIO

import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image, ImageDraw, ImageOps
import yt_dlp

try:
    from tkinterdnd2 import TkinterDnD, DND_TEXT, DND_FILES
    HAS_DND = True
except Exception:
    HAS_DND = False


# ----------------------------------------------------------------------------
# Caminhos e configuração
# ----------------------------------------------------------------------------

def resource_path(relative_path):
    """Arquivos embutidos no exe (PyInstaller) ou ao lado do app.py."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative_path)


def app_dir():
    """Pasta onde o Clipik.exe (ou o app.py) está."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Clipik")
FFMPEG_DIR = os.path.join(DATA_DIR, "ffmpeg")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
DEFAULT_OUT = os.path.join(os.path.expanduser("~"), "Downloads", "Clipik - Downloads")
FFMPEG_URL = ("https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
              "ffmpeg-master-latest-win64-gpl-shared.zip")


def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(cfg):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ----------------------------------------------------------------------------
# FFmpeg: não vai mais embutido no exe (eram ~190 MB). Usa um já existente
# ou baixa uma vez para %LOCALAPPDATA%\Clipik\ffmpeg.
# ----------------------------------------------------------------------------

def find_ffmpeg():
    for d in (app_dir(), FFMPEG_DIR):
        if os.path.isfile(os.path.join(d, "ffmpeg.exe")):
            return d
    found = shutil.which("ffmpeg")
    return os.path.dirname(found) if found else None


def download_ffmpeg(on_progress):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp_zip = os.path.join(DATA_DIR, "ffmpeg-download.zip")
    staging = FFMPEG_DIR + ".tmp"
    req = urllib.request.Request(FFMPEG_URL, headers={"User-Agent": "Clipik"})
    with urllib.request.urlopen(req, timeout=30) as resp, open(tmp_zip, "wb") as out:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            on_progress(done, total)

    shutil.rmtree(staging, ignore_errors=True)
    os.makedirs(staging)
    with zipfile.ZipFile(tmp_zip) as z:
        for member in z.infolist():
            parts = member.filename.split("/")
            name = parts[-1]
            if (len(parts) >= 2 and parts[-2] == "bin" and name
                    and name.lower().endswith((".exe", ".dll")) and name.lower() != "ffplay.exe"):
                with z.open(member) as src, open(os.path.join(staging, name), "wb") as dst:
                    shutil.copyfileobj(src, dst)

    if not os.path.isfile(os.path.join(staging, "ffmpeg.exe")):
        raise RuntimeError("O pacote baixado não contém o ffmpeg.exe")
    shutil.rmtree(FFMPEG_DIR, ignore_errors=True)
    os.replace(staging, FFMPEG_DIR)
    os.remove(tmp_zip)
    return FFMPEG_DIR


def base_ydl_opts():
    """Opções comuns do yt-dlp. O YouTube exige um runtime JavaScript (deno ou node)
    para resolver os desafios dos formatos; usamos o que estiver instalado."""
    opts = {"quiet": True, "no_warnings": True, "noprogress": True}
    runtimes = {name: {} for name in ("deno", "node") if shutil.which(name)}
    if runtimes:
        opts["js_runtimes"] = runtimes
    return opts


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------

URL_RE = re.compile(r"https?://[^\s<>\"'{}]+")
SUPPORTED_RE = re.compile(r"(youtube\.com|youtu\.be|twitter\.com|x\.com|twitch\.tv|instagram\.com)/",
                          re.I)

# Plataformas destacadas na interface: (nome, cor do selo)
PLATFORMS = {
    "youtube": ("YouTube", "#ff4e45"),
    "twitter": ("X", "#e7e9ea"),
    "twitch": ("Twitch", "#a970ff"),
    "instagram": ("Instagram", "#f0569a"),
}

# Navegadores de onde o yt-dlp pode ler o login (cookies)
BROWSERS = {"Sem login": None, "Firefox": "firefox", "Edge": "edge", "Chrome": "chrome",
            "Brave": "brave", "Opera": "opera"}


def platform_of(info):
    key = (info.get("extractor_key") or info.get("ie_key") or "").lower()
    for k, v in PLATFORMS.items():
        if key.startswith(k):
            return v
    return (info.get("extractor_key") or "Site", MUTED)


def friendly_error(msg, browser):
    """Traduz os erros mais comuns do yt-dlp para algo que o usuário entende."""
    low = msg.lower()
    if "cookie" in low and ("decrypt" in low or "could not copy" in low or "database" in low):
        return ("Não consegui ler o login do navegador escolhido. Feche o navegador e tente de "
                "novo, ou escolha o Firefox (o Chrome bloqueia esse acesso).")
    if any(s in low for s in ("login required", "log in", "sign in", "rate-limit", "rate limit",
                              "requested content is not available", "cookies")):
        if browser:
            return ("Esse conteúdo pede login. Confira se você está logado nesse site no "
                    "navegador escolhido em \"Login\".")
        return ("Esse conteúdo pede login. Em \"Login\", no rodapé, escolha o navegador em que "
                "você está logado e tente de novo.")
    if "audio codec" in low and "ffprobe" in low:
        return "Esse vídeo não tem áudio para virar MP3."
    if "no video could be found" in low:
        return "Não há vídeo nesse post."
    if "unsupported url" in low:
        return "Esse site ou link não é suportado."
    return msg


def extract_url(text):
    """Acha um link num texto arrastado/colado. Aceita também atalhos .url."""
    text = (text or "").strip()
    paths = re.findall(r"\{([^}]*)\}|(\S+)", text)
    for a, b in paths:
        p = a or b
        if p.lower().endswith(".url") and os.path.isfile(p):
            try:
                with open(p, encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.lower().startswith("url="):
                            return line[4:].strip()
            except Exception:
                pass
    m = URL_RE.search(text)
    return m.group(0) if m else None


def fmt_views(n):
    if not n:
        return None
    for limit, suffix in ((1e9, "bi"), (1e6, "mi"), (1e3, "mil")):
        if n >= limit:
            v = f"{n / limit:.1f}".rstrip("0").rstrip(".").replace(".", ",")
            return f"{v} {suffix} visualizações"
    return f"{n} visualizações"


def fmt_duration(seconds):
    if not seconds:
        return None
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fmt_bytes(n):
    if not n:
        return ""
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def rounded_image(img, size, radius):
    img = ImageOps.fit(img.convert("RGB"), size, Image.LANCZOS)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius, fill=255)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def style_title_bar(window, bg_hex):
    """Barra de título escura no Windows 10/11."""
    try:
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        dark = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), 4)
        r, g, b = (int(bg_hex[i:i + 2], 16) for i in (1, 3, 5))
        color = ctypes.c_int(b << 16 | g << 8 | r)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), 4)
    except Exception:
        pass


# ----------------------------------------------------------------------------
# Interface
# ----------------------------------------------------------------------------

BG = "#0b0f17"
SURFACE = "#121826"
SURFACE_2 = "#1a2233"
BORDER = "#253045"
TEXT = "#e8ecf3"
MUTED = "#8a94a8"
ACCENT = "#2d84ff"
ACCENT_HOVER = "#1f6fe0"
ACCENT_SOFT = "#16294a"
SUCCESS = "#22c55e"
DANGER = "#f87171"
FONT = "Segoe UI"

ctk.set_appearance_mode("dark")

_Base = (ctk.CTk, TkinterDnD.DnDWrapper) if HAS_DND else (ctk.CTk,)


class Clipik(*_Base):
    def __init__(self):
        super().__init__()
        self.dnd_ok = False
        if HAS_DND:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self.dnd_ok = True
            except Exception:
                pass

        self.cfg = load_config()
        self.out_folder = self.cfg.get("out_folder") or DEFAULT_OUT
        self.browser_name = self.cfg.get("browser") if self.cfg.get("browser") in BROWSERS \
            else "Sem login"
        self.entry_count = 1
        self.has_audio = True
        self.info = None
        self.busy = False
        self.last_file = None
        self.current_url = None

        self.title("Clipik")
        self.geometry("780x660")
        self.minsize(700, 620)
        self.configure(fg_color=BG)
        try:
            self.iconbitmap(resource_path("clipik.ico"))
        except Exception:
            pass
        self.after(10, lambda: style_title_bar(self, BG))

        self.f_title = ctk.CTkFont(FONT, 22, "bold")
        self.f_h2 = ctk.CTkFont(FONT, 17, "bold")
        self.f_body = ctk.CTkFont(FONT, 13)
        self.f_small = ctk.CTkFont(FONT, 12)
        self.f_btn = ctk.CTkFont(FONT, 13, "bold")

        self.build_header()
        self.build_drop_zone()
        self.build_result_card()
        self.build_footer()

        if self.dnd_ok:
            self.drop_target_register(DND_TEXT, DND_FILES)
            self.dnd_bind("<<DropEnter>>", self.on_drag_enter)
            self.dnd_bind("<<DropLeave>>", self.on_drag_leave)
            self.dnd_bind("<<Drop>>", self.on_drop)

        self.bind("<FocusIn>", self.maybe_prefill_from_clipboard)

    # ---------------------------------------------------------------- layout
    def build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(26, 18))

        try:
            logo = Image.open(resource_path("clipik_logo.png"))
            self.logo_img = ctk.CTkImage(logo, logo, size=(44, 44))
            ctk.CTkLabel(header, image=self.logo_img, text="").pack(side="left")
        except Exception:
            pass

        titles = ctk.CTkFrame(header, fg_color="transparent")
        titles.pack(side="left", padx=14)
        ctk.CTkLabel(titles, text="Clipik", font=self.f_title, text_color=TEXT).pack(anchor="w")
        ctk.CTkLabel(titles, text="Baixe vídeos e músicas do YouTube, X, Twitch e Instagram",
                     font=self.f_small, text_color=MUTED).pack(anchor="w")

        ctk.CTkButton(header, text="Abrir pasta", width=110, height=34, corner_radius=10,
                      font=self.f_small, fg_color=SURFACE_2, hover_color=BORDER,
                      text_color=TEXT, command=self.open_folder).pack(side="right")

    def build_drop_zone(self):
        self.drop = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=18,
                                 border_width=2, border_color=BORDER)
        self.drop.pack(fill="x", padx=32)

        self.drop_icon = ctk.CTkLabel(self.drop, text="⤓", font=ctk.CTkFont(FONT, 34),
                                      text_color=ACCENT, width=64, height=64,
                                      fg_color=ACCENT_SOFT, corner_radius=32)
        self.drop_icon.pack(pady=(26, 10))
        hint = "Arraste um link para cá" if self.dnd_ok else "Cole um link abaixo"
        self.drop_title = ctk.CTkLabel(self.drop, text=hint, font=self.f_h2, text_color=TEXT)
        self.drop_title.pack()

        self.drop_sub = ctk.CTkFrame(self.drop, fg_color="transparent")
        self.drop_sub.pack(pady=(8, 16))
        for name, color in PLATFORMS.values():
            ctk.CTkLabel(self.drop_sub, text=name, font=self.f_small, text_color=color,
                         fg_color=SURFACE_2, corner_radius=8, height=24).pack(side="left", padx=3)

        row = ctk.CTkFrame(self.drop, fg_color="transparent")
        row.pack(fill="x", padx=22, pady=(0, 22))

        self.url_entry = ctk.CTkEntry(row, placeholder_text="Link do YouTube, X, Twitch ou Instagram",
                                      height=44, corner_radius=12, border_width=1,
                                      fg_color=BG, border_color=BORDER, text_color=TEXT,
                                      placeholder_text_color="#5b6578", font=self.f_body)
        self.url_entry.pack(side="left", fill="x", expand=True)
        self.url_entry.bind("<Return>", lambda e: self.fetch())

        self.search_btn = ctk.CTkButton(row, text="Buscar", width=104, height=44, corner_radius=12,
                                        font=self.f_btn, fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                        text_color_disabled="#cfe0ff", command=self.fetch)
        self.search_btn.pack(side="right", padx=(8, 0))
        ctk.CTkButton(row, text="Colar", width=76, height=44, corner_radius=12, font=self.f_small,
                      fg_color=SURFACE_2, hover_color=BORDER, text_color=TEXT,
                      command=self.paste).pack(side="right", padx=(8, 0))

        self.status = ctk.CTkLabel(self, text="", font=self.f_small, text_color=MUTED)
        self.loading = ctk.CTkProgressBar(self, mode="indeterminate", height=4, width=220,
                                          progress_color=ACCENT, fg_color=SURFACE_2)

    def build_result_card(self):
        self.card = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=18,
                                 border_width=1, border_color=BORDER)

        top = ctk.CTkFrame(self.card, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(20, 0))

        self.thumb = ctk.CTkLabel(top, text="", width=240, height=135,
                                  fg_color=SURFACE_2, corner_radius=12)
        self.thumb.pack(side="left", anchor="n")

        meta = ctk.CTkFrame(top, fg_color="transparent")
        meta.pack(side="left", fill="both", expand=True, padx=(18, 0))

        self.badge = ctk.CTkLabel(meta, text="", font=ctk.CTkFont(FONT, 11, "bold"),
                                  fg_color=SURFACE_2, corner_radius=8, height=22)
        self.badge.pack(anchor="w", pady=(0, 6))

        self.v_title = ctk.CTkLabel(meta, text="", font=ctk.CTkFont(FONT, 16, "bold"),
                                    text_color=TEXT, justify="left", anchor="w", wraplength=360)
        self.v_title.pack(fill="x", anchor="w")
        self.v_meta = ctk.CTkLabel(meta, text="", font=self.f_small, text_color=MUTED,
                                   justify="left", anchor="w", wraplength=360)
        self.v_meta.pack(fill="x", anchor="w", pady=(4, 14))

        self.mode = ctk.CTkSegmentedButton(meta, values=["Vídeo", "Áudio MP3"], height=34,
                                           font=self.f_small, corner_radius=10,
                                           fg_color=SURFACE_2, unselected_color=SURFACE_2,
                                           unselected_hover_color=BORDER,
                                           selected_color=ACCENT, selected_hover_color=ACCENT_HOVER,
                                           text_color=TEXT, command=self.on_mode_change)
        self.mode.set("Vídeo")
        self.mode.pack(anchor="w")

        self.quality = ctk.CTkOptionMenu(meta, values=["-"], width=200, height=34, corner_radius=10,
                                         font=self.f_small, dropdown_font=self.f_small,
                                         fg_color=SURFACE_2, button_color=SURFACE_2,
                                         button_hover_color=BORDER, text_color=TEXT,
                                         dropdown_fg_color=SURFACE_2, dropdown_hover_color=BORDER,
                                         dropdown_text_color=TEXT)
        self.quality.pack(anchor="w", pady=(10, 0))

        bottom = ctk.CTkFrame(self.card, fg_color="transparent")
        bottom.pack(fill="x", padx=20, pady=20)

        self.dl_btn = ctk.CTkButton(bottom, text="Baixar", width=150, height=46, corner_radius=12,
                                    font=ctk.CTkFont(FONT, 14, "bold"), fg_color=ACCENT,
                                    hover_color=ACCENT_HOVER, text_color_disabled="#cfe0ff",
                                    command=self.start_download)
        self.dl_btn.pack(side="right")

        prog = ctk.CTkFrame(bottom, fg_color="transparent")
        prog.pack(side="left", fill="x", expand=True, padx=(0, 18))
        self.p_label = ctk.CTkLabel(prog, text="Pronto para baixar", font=self.f_small,
                                    text_color=MUTED, anchor="w")
        self.p_label.pack(fill="x")
        self.p_bar = ctk.CTkProgressBar(prog, height=8, corner_radius=4,
                                        progress_color=ACCENT, fg_color=SURFACE_2)
        self.p_bar.set(0)
        self.p_bar.pack(fill="x", pady=(6, 0))

    def build_footer(self):
        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(side="bottom", fill="x", padx=32, pady=(0, 18))

        self.folder_label = ctk.CTkLabel(foot, text="", font=self.f_small, text_color=MUTED,
                                         anchor="w")
        self.folder_label.pack(side="left")
        ctk.CTkButton(foot, text="Alterar", width=60, height=24, corner_radius=8,
                      font=self.f_small, fg_color="transparent", hover_color=SURFACE_2,
                      text_color=ACCENT, command=self.choose_folder).pack(side="left", padx=6)

        ctk.CTkLabel(foot, text="Login", font=self.f_small, text_color=MUTED).pack(side="left",
                                                                                  padx=(14, 6))
        self.browser_menu = ctk.CTkOptionMenu(foot, values=list(BROWSERS), width=112, height=26,
                                              corner_radius=8, font=self.f_small,
                                              dropdown_font=self.f_small, fg_color=SURFACE_2,
                                              button_color=SURFACE_2, button_hover_color=BORDER,
                                              text_color=TEXT, dropdown_fg_color=SURFACE_2,
                                              dropdown_hover_color=BORDER, dropdown_text_color=TEXT,
                                              command=self.on_browser_change)
        self.browser_menu.set(self.browser_name)
        self.browser_menu.pack(side="left")

        gh = ctk.CTkLabel(foot, text="github.com/oscargrs", font=self.f_small,
                          text_color="#5b6578", cursor="hand2")
        gh.pack(side="right")
        gh.bind("<Button-1>", lambda e: webbrowser.open("https://github.com/oscargrs"))
        self.update_folder_label()

    # ------------------------------------------------------------ helpers UI
    def ui(self, fn, *args):
        self.after(0, lambda: fn(*args))

    def set_status(self, text, color=MUTED, loading=False):
        self.status.configure(text=text, text_color=color, wraplength=640)
        if text:
            self.status.pack(pady=(12, 0), after=self.drop)
        else:
            self.status.pack_forget()
        if loading:
            self.loading.pack(pady=(6, 0), after=self.status)
            self.loading.start()
        else:
            self.loading.stop()
            self.loading.pack_forget()

    def on_browser_change(self, value):
        self.browser_name = value
        self.cfg["browser"] = value
        save_config(self.cfg)

    def ydl_opts(self):
        """Opções base + login do navegador escolhido (para Instagram/X que pedem conta)."""
        opts = base_ydl_opts()
        browser = BROWSERS.get(self.browser_name)
        if browser:
            opts["cookiesfrombrowser"] = (browser,)
        return opts

    def update_folder_label(self):
        path = self.out_folder
        short = path if len(path) <= 44 else "…" + path[-42:]
        self.folder_label.configure(text=f"Salvando em  {short}")

    def set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.search_btn.configure(state=state)
        self.dl_btn.configure(state=state)
        self.mode.configure(state=state)
        self.quality.configure(state=state)

    # ------------------------------------------------------- drag and drop
    def on_drag_enter(self, event):
        self.drop.configure(border_color=ACCENT, fg_color="#132036")
        self.drop_title.configure(text="Solte para buscar")
        return event.action

    def on_drag_leave(self, event):
        self.reset_drop_style()
        return event.action

    def reset_drop_style(self):
        self.drop.configure(border_color=BORDER, fg_color=SURFACE)
        if self.info:
            self.drop_title.configure(text="Arraste outro link ou cole abaixo")
        else:
            self.drop_title.configure(text="Arraste um link para cá")

    def compact_drop_zone(self):
        """Com um vídeo carregado, a área de arrastar encolhe para dar espaço ao cartão."""
        self.drop_icon.pack_forget()
        self.drop_sub.pack_forget()
        self.drop_title.configure(text="Arraste outro link ou cole abaixo",
                                  font=ctk.CTkFont(FONT, 14, "bold"))
        self.drop_title.pack_configure(pady=(16, 10))

    def on_drop(self, event):
        self.reset_drop_style()
        url = extract_url(event.data)
        if url:
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, url)
            self.fetch()
        else:
            self.set_status("Isso não parece um link. Arraste o endereço do vídeo.", DANGER)
        return event.action

    # ------------------------------------------------------------- ações
    def paste(self):
        try:
            text = self.clipboard_get()
        except Exception:
            return
        url = extract_url(text) or text.strip()
        self.url_entry.delete(0, "end")
        self.url_entry.insert(0, url)
        self.fetch()

    def maybe_prefill_from_clipboard(self, _event=None):
        if self.busy or self.url_entry.get().strip():
            return
        try:
            url = extract_url(self.clipboard_get())
        except Exception:
            return
        if url and SUPPORTED_RE.search(url) and url != self.current_url:
            self.url_entry.insert(0, url)

    def open_folder(self):
        os.makedirs(self.out_folder, exist_ok=True)
        os.startfile(self.out_folder)

    def show_file(self):
        if self.last_file and os.path.exists(self.last_file):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(self.last_file)])
        else:
            self.open_folder()

    def choose_folder(self):
        path = filedialog.askdirectory(initialdir=self.out_folder, title="Escolha onde salvar")
        if path:
            self.out_folder = os.path.normpath(path)
            self.cfg["out_folder"] = self.out_folder
            save_config(self.cfg)
            self.update_folder_label()

    def on_mode_change(self, value):
        if not self.info:
            return
        if value == "Vídeo":
            self.quality.configure(values=self.video_qualities)
            self.quality.set(self.video_qualities[0])
        else:
            options = ["320 kbps", "192 kbps", "128 kbps"]
            self.quality.configure(values=options)
            self.quality.set("192 kbps")
        self.reset_download_button()

    def reset_download_button(self):
        self.dl_btn.configure(text="Baixar", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                              command=self.start_download)
        self.p_bar.configure(progress_color=ACCENT)
        self.p_bar.set(0)
        self.p_label.configure(text="Pronto para baixar", text_color=MUTED)

    # ----------------------------------------------------- buscar informações
    def fetch(self):
        url = self.url_entry.get().strip()
        if not url or self.busy:
            return
        self.current_url = url
        self.set_busy(True)
        self.set_status("Analisando o vídeo…", loading=True)
        threading.Thread(target=self._fetch_worker, args=(url,), daemon=True).start()

    def _fetch_worker(self, url):
        try:
            with yt_dlp.YoutubeDL({**self.ydl_opts(), "noplaylist": True}) as ydl:
                info = ydl.extract_info(url, download=False)
                count = 1
                if info.get("_type") == "playlist":
                    # post com vários vídeos (carrossel do Instagram, thread do X...)
                    entries = [e for e in (info.get("entries") or []) if e]
                    if not entries:
                        raise RuntimeError("No video could be found in this post")
                    count = len(entries)
                    info = {**entries[0], "title": info.get("title") or entries[0].get("title")}
                if info.get("is_live"):
                    raise RuntimeError("LIVE")
                thumb = None
                if info.get("thumbnail"):
                    try:
                        data = ydl.urlopen(info["thumbnail"]).read()
                        thumb = rounded_image(Image.open(BytesIO(data)), (480, 270), 24)
                    except Exception:
                        pass
            self.ui(self.show_info, info, thumb, count)
        except Exception as e:
            msg = re.sub(r"^ERROR:\s*", "", str(e)).strip() or "Erro desconhecido"
            if msg == "LIVE":
                msg = ("Essa transmissão está ao vivo. Quando ela terminar, baixe o vídeo salvo "
                       "(VOD) ou um clipe.")
            else:
                msg = friendly_error(msg, BROWSERS.get(self.browser_name))
            self.ui(self.fetch_failed, msg)

    def fetch_failed(self, msg):
        self.set_busy(False)
        self.set_status(f"Não foi possível abrir esse link: {msg[:220]}", DANGER)

    def show_info(self, info, thumb, count=1):
        self.info = info
        self.entry_count = count
        self.set_busy(False)
        self.set_status("")

        name, color = platform_of(info)
        self.badge.configure(text=f"  {name}  ", text_color=color)

        formats = info.get("formats") or []
        heights = sorted({f["height"] for f in formats
                          if f.get("vcodec") != "none" and f.get("height")}, reverse=True)
        self.has_audio = not formats or any(f.get("acodec") != "none" for f in formats)
        self.video_qualities = [f"{h}p" for h in heights] or ["Melhor disponível"]

        title = (info.get("title") or "Sem título").replace("\n", " ")
        self.v_title.configure(text=title if len(title) <= 120 else title[:118] + "…")
        parts = [info.get("uploader") or info.get("channel"),
                 fmt_duration(info.get("duration")), fmt_views(info.get("view_count")),
                 f"{count} vídeos neste post (todos serão baixados)" if count > 1 else None]
        self.v_meta.configure(text="  •  ".join(p for p in parts if p))

        if thumb:
            self.thumb_img = ctk.CTkImage(thumb, thumb, size=(240, 135))
            self.thumb.configure(image=self.thumb_img, fg_color="transparent")
        else:
            self.thumb.configure(image=None, fg_color=SURFACE_2)

        self.on_mode_change(self.mode.get())
        self.compact_drop_zone()
        self.card.pack(fill="x", padx=32, pady=(16, 0))

    # --------------------------------------------------------------- download
    def start_download(self):
        if not self.info or self.busy:
            return
        audio = self.mode.get() != "Vídeo"
        if audio and not self.has_audio:
            self.p_label.configure(text="Esse vídeo não tem áudio para virar MP3.", text_color=DANGER)
            return
        self.set_busy(True)
        choice = self.quality.get()
        self.p_bar.set(0)
        self.p_label.configure(text="Preparando…", text_color=MUTED)
        threading.Thread(target=self._download_worker, args=(self.current_url, audio, choice),
                         daemon=True).start()

    def _ffmpeg_progress(self, done, total):
        if total:
            self.ui(self._set_progress, done / total,
                    f"Baixando componentes (só na primeira vez)… {fmt_bytes(done)} de {fmt_bytes(total)}")

    def _download_worker(self, url, audio, choice):
        try:
            ffmpeg = find_ffmpeg()
            if not ffmpeg:
                ffmpeg = download_ffmpeg(self._ffmpeg_progress)

            os.makedirs(self.out_folder, exist_ok=True)
            if audio:
                kbps = choice.split()[0]
                suffix = f" [{kbps}kbps]"
            else:
                height = choice.rstrip("p") if choice[:-1].isdigit() else None
                suffix = f" [{choice}]" if height else ""

            # No YouTube o título basta; em X/Instagram/Twitch títulos se repetem
            # ("Video by fulano"), então o id do post entra no nome.
            if platform_of(self.info)[0] == "YouTube":
                name = f"%(title).150B{suffix}.%(ext)s"
            else:
                name = f"%(title).100B [%(id)s]{suffix}.%(ext)s"

            opts = self.ydl_opts()
            opts.update({
                "outtmpl": os.path.join(self.out_folder, name),
                "progress_hooks": [self._progress_hook],
                "postprocessor_hooks": [self._pp_hook],
                "ffmpeg_location": ffmpeg,
                "noplaylist": True,
                "overwrites": False,
                "retries": 10,
                "fragment_retries": 10,
                "continuedl": True,
            })
            if audio:
                opts.update({
                    "format": "bestaudio/best",
                    "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                                        "preferredquality": kbps}],
                })
            else:
                h = f"[height<={height}]" if height else ""
                opts.update({
                    "format": f"bv*{h}[ext=mp4]+ba[ext=m4a]/bv*{h}+ba/b{h}/b",
                    "merge_output_format": "mp4",
                })

            self.last_file = None
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            self.ui(self.download_done)
        except Exception as e:
            msg = re.sub(r"^ERROR:\s*", "", str(e)).strip() or "Erro desconhecido"
            self.ui(self.download_failed, friendly_error(msg, BROWSERS.get(self.browser_name)))

    def _progress_hook(self, d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            frac = done / total if total else 0
            info = d.get("info_dict") or {}
            what = "áudio" if info.get("vcodec") in (None, "none") else "vídeo"
            if self.entry_count > 1 and info.get("playlist_index"):
                what += f" {info['playlist_index']}/{self.entry_count}"
            text = f"Baixando {what}… {frac * 100:.0f}%"
            if d.get("speed"):
                text += f"  ·  {fmt_bytes(d['speed'])}/s"
            if d.get("eta") is not None:
                m, s = divmod(int(d["eta"]), 60)
                text += f"  ·  {m}:{s:02d} restantes"
            self.ui(self._set_progress, frac, text)
        elif d["status"] == "finished":
            self.last_file = d.get("filename") or self.last_file

    def _pp_hook(self, d):
        if d["status"] == "started":
            name = d.get("postprocessor")
            text = "Juntando áudio e vídeo…" if name == "Merger" else "Convertendo para MP3…" \
                if name == "ExtractAudio" else "Finalizando…"
            self.ui(self._set_progress, 1, text)
        elif d["status"] == "finished":
            path = (d.get("info_dict") or {}).get("filepath")
            if path:
                self.last_file = path

    def _set_progress(self, frac, text):
        self.p_bar.set(max(0, min(1, frac)))
        self.p_label.configure(text=text, text_color=MUTED)

    def download_done(self):
        self.set_busy(False)
        self.p_bar.configure(progress_color=SUCCESS)
        self.p_bar.set(1)
        self.p_label.configure(text="Download concluído!", text_color=SUCCESS)
        self.dl_btn.configure(text="Mostrar arquivo", fg_color=SUCCESS, hover_color="#16a34a",
                              command=self.show_file)

    def download_failed(self, msg):
        self.set_busy(False)
        self.p_bar.set(0)
        self.p_label.configure(text="O download falhou", text_color=DANGER)
        messagebox.showerror("Clipik", f"Não foi possível baixar:\n\n{msg[:600]}")


if __name__ == "__main__":
    Clipik().mainloop()
