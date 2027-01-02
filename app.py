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
from PIL import Image, ImageDraw, ImageOps, ImageTk
import yt_dlp
from yt_dlp.utils import download_range_func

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


def use_ffmpeg(folder):
    """Põe o ffmpeg no PATH do processo. O yt-dlp só procura no PATH para baixar trechos
    (usado no GIF) e guarda em cache o resultado da primeira procura, então limpamos o cache."""
    if folder and folder not in os.environ.get("PATH", "").split(os.pathsep):
        os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")
    try:
        from yt_dlp.postprocessor.ffmpeg import FFmpegPostProcessor
        for name in ("ffmpeg", "ffprobe"):
            FFmpegPostProcessor._version_cache.pop(name, None)
            FFmpegPostProcessor._features_cache.pop(name, None)
    except Exception:
        pass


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
# Atualizações: compara com a última release do GitHub e troca o próprio exe
# ----------------------------------------------------------------------------

APP_VERSION = "2.5.0"
REPO = "oscargrs/Clipik"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
# CLIPIK_UPDATE_URL permite testar com um JSON local no lugar da API do GitHub
UPDATE_API = os.environ.get("CLIPIK_UPDATE_URL") or f"https://api.github.com/repos/{REPO}/releases/latest"


def parse_version(text):
    nums = [int(n) for n in re.findall(r"\d+", text or "")[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


def fetch_latest_release():
    req = urllib.request.Request(UPDATE_API, headers={"User-Agent": "Clipik",
                                                      "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.load(resp)
    exe = next((a for a in data.get("assets", []) if a.get("name", "").lower() == "clipik.exe"), None)
    return {
        "version": (data.get("tag_name") or "").lstrip("vV"),
        "notes": data.get("body") or "",
        "page": data.get("html_url") or RELEASES_PAGE,
        "exe_url": exe and exe.get("browser_download_url"),
        "exe_size": (exe and exe.get("size")) or 0,
    }


def plain_notes(markdown, max_lines=14):
    """Notas da release em texto simples para mostrar na janela de atualização."""
    lines = []
    for line in markdown.splitlines():
        line = line.strip()
        if line.startswith("|") or (line and set(line) <= set("-|: ")):
            continue  # tabelas e linhas separadoras
        line = re.sub(r"^#+\s*", "", line)
        line = re.sub(r"^>\s*", "", line)
        line = re.sub(r"^[-*]\s+", "• ", line)
        line = re.sub(r"\*\*|__|`", "", line)
        line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
        if line or (lines and lines[-1]):
            lines.append(line)
    text = "\n".join(lines).strip()
    cut = text.splitlines()
    return "\n".join(cut[:max_lines]) + ("\n…" if len(cut) > max_lines else "")


def can_self_update():
    """Só o Clipik.exe se substitui sozinho; rodando pelo código-fonte, abrimos a página."""
    return getattr(sys, "frozen", False) and os.access(os.path.dirname(sys.executable), os.W_OK)


def download_update(url, expected_size, on_progress):
    new_path = sys.executable + ".new"
    req = urllib.request.Request(url, headers={"User-Agent": "Clipik"})
    with urllib.request.urlopen(req, timeout=30) as resp, open(new_path, "wb") as out:
        total = int(resp.headers.get("Content-Length") or expected_size or 0)
        done = 0
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            on_progress(done, total)
    with open(new_path, "rb") as f:
        ok = f.read(2) == b"MZ"
    size = os.path.getsize(new_path)
    if not ok or size < 1_000_000 or (expected_size and size != expected_size):
        os.remove(new_path)
        raise RuntimeError("O arquivo baixado está incompleto. Tente de novo.")
    return new_path


def install_update(new_path):
    """O Windows deixa renomear um exe em uso: o atual vira .old, o novo assume o lugar
    e é aberto. O .old é apagado na próxima vez que o Clipik abrir."""
    exe = sys.executable
    old = exe + ".old"
    if os.path.exists(old):
        os.remove(old)
    os.replace(exe, old)
    try:
        os.replace(new_path, exe)
    except Exception:
        os.replace(old, exe)
        raise
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    subprocess.Popen([exe], env=env, cwd=os.path.dirname(exe), close_fds=True,
                     creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))


def cleanup_old_update():
    if getattr(sys, "frozen", False):
        for suffix in (".old", ".new"):
            try:
                os.remove(sys.executable + suffix)
            except OSError:
                pass


# ----------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------

URL_RE = re.compile(r"https?://[^\s<>\"'{}]+")
SUPPORTED_RE = re.compile(r"(youtube\.com|youtu\.be|twitter\.com|x\.com|twitch\.tv|instagram\.com)/",
                          re.I)

# Plataformas destacadas na interface: (nome, cor do selo)
PLATFORMS = {
    "youtube": ("YouTube", "#e0322c"),
    "twitter": ("X", "#3b4658"),
    "twitch": ("Twitch", "#8a4df0"),
    "instagram": ("Instagram", "#d6347a"),
}

# Navegadores de onde o yt-dlp pode ler o login (cookies)
GIF_WIDTHS = ["480 px", "320 px", "640 px"]
GIF_LENGTHS = ["3 s", "5 s", "10 s", "15 s", "30 s"]


def gif_filter(width):
    """15 fps + paleta própria do trecho: GIF com cores boas e tamanho razoável."""
    return (f"fps=15,scale={width}:-2:flags=lanczos,split[a][b];"
            "[a]palettegen=max_colors=128:stats_mode=diff[p];"
            "[b][p]paletteuse=dither=bayer:bayer_scale=5")


def parse_time(text):
    """'1:05', '65' ou '0:01:05' -> segundos. None se inválido."""
    parts = (text or "").strip().split(":")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return None
    if not nums or len(nums) > 3 or any(n < 0 for n in nums):
        return None
    total = 0
    for n in nums:
        total = total * 60 + n
    return total


class PauseRequested(Exception):
    """Levantada no progress hook para interromper o yt-dlp quando o usuário pausa."""


BROWSERS = {"Sem login": None, "Firefox": "firefox", "Edge": "edge", "Chrome": "chrome",
            "Brave": "brave", "Opera": "opera"}


def platform_of(info):
    key = (info.get("extractor_key") or info.get("ie_key") or "").lower()
    for k, v in PLATFORMS.items():
        if key.startswith(k):
            return v
    return (info.get("extractor_key") or "Site", "#5a6476")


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


X_MEDIA_RE = re.compile(r"(https?://(?:[\w-]+\.)?(?:x|twitter)\.com/[^?#]+/status/\d+)/(?:video|photo)/\d+", re.I)


def extract_media_info(ydl, url):
    """Busca as informações do link e devolve (info, link que funcionou).
    Links do X terminados em /video/1 falham quando a mídia é um GIF (o yt-dlp só aceita
    vídeo nesse formato de link); nesse caso tentamos de novo com o link do post."""
    try:
        return ydl.extract_info(url, download=False), url
    except yt_dlp.utils.DownloadError as e:
        m = X_MEDIA_RE.match(url)
        if not m or "is not a video" not in str(e):
            raise
        return ydl.extract_info(m.group(1), download=False), m.group(1)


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


def style_title_bar(window, color):
    """Barra de título na cor do fundo, clara ou escura (Windows 10/11)."""
    try:
        bg_hex = pick(color)
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        dark = ctypes.c_int(int(is_dark()))
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), 4)
        r, g, b = hex_rgb(bg_hex)
        color = ctypes.c_int(b << 16 | g << 8 | r)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), 4)
    except Exception:
        pass


def is_dark():
    return ctk.get_appearance_mode() == "Dark"


def pick(color):
    """Cor do tema atual: as cores abaixo são pares (claro, escuro)."""
    return color[1 if is_dark() else 0] if isinstance(color, tuple) else color


def hex_rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    """Mistura b sobre a (t = opacidade de b). O Tk não tem transparência."""
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def rgb_hex(c):
    return "#%02x%02x%02x" % tuple(c[:3])


# ----------------------------------------------------------------------------
# Interface
# ----------------------------------------------------------------------------

# Cores da família Pulso / Vitrine / Clipik, em pares (claro, escuro): fundo cinza levemente
# azulado com superfícies brancas por cima. O painel do ciano ao azul é só do Clipik.
BG = ("#f2f4f8", "#0a0d12")
SURFACE = ("#ffffff", "#161a22")
SURFACE_2 = ("#e7ebf2", "#252b36")
BORDER = ("#dbe1ea", "#303744")
LINE = ("#e2e7ef", "#262c37")
TEXT = ("#0e1726", "#eef2f8")
MUTED = ("#5a6476", "#9ca6b5")
ACCENT = ("#1570dc", "#5aa9ff")
ACCENT_HOVER = ("#0f5fbf", "#7dbbff")
ON_ACCENT = ("#ffffff", "#06121f")
ON_ACCENT_OFF = ("#cfe0ff", "#2c4a6b")
SUCCESS = ("#16803c", "#4ade80")
SUCCESS_HOVER = ("#116630", "#74e69c")
DANGER = ("#d42a2a", "#f87171")
HERO_TOP = ("#0c93ce", "#0b82b8")
HERO_BASE = ("#1450c4", "#1244a6")
FONT = "Segoe UI"
FONT_TITLE = "Nunito ExtraBold"      # a fonte de títulos do Pulso e da Vitrine (pasta fonts)
FONT_ICON = "Segoe MDL2 Assets"      # ícones que já vêm no Windows

ctk.set_appearance_mode("system")
if not ctk.FontManager.load_font(resource_path(os.path.join("fonts", "Nunito_800ExtraBold.ttf"))):
    FONT_TITLE = FONT

_Base = (ctk.CTk, TkinterDnD.DnDWrapper) if HAS_DND else (ctk.CTk,)


class Hero(ctk.CTkCanvas):
    """Topo da janela: o brilho da marca, o título e o painel em degradê com círculos de luz.

    O Tk não tem degradê nem transparência, então o fundo é uma imagem e os textos são
    desenhados sobre ela. Os botões e o campo são widgets normais, com os cantos pintados
    na cor do degradê naquele ponto."""

    PAD, TOP, RADIUS = 32, 90, 24

    def __init__(self, app):
        super().__init__(app, highlightthickness=0, bd=0)
        self.app = app
        self.compact = False
        self.hot = False
        self.hint = ""
        self.scale_f = 1.0
        self._size = None
        big = dict(height=44, corner_radius=12)
        self.folder_btn = ctk.CTkButton(self, text="Abrir pasta", width=110, height=36, corner_radius=12,
                                        font=app.f_btn, fg_color=("#ffffff", "#252b36"), hover_color=BORDER,
                                        text_color=TEXT, command=app.open_folder)
        self.entry = ctk.CTkEntry(self, placeholder_text="Link do YouTube, X, Twitch ou Instagram",
                                  border_width=0, fg_color="#ffffff", text_color=HERO_BASE,
                                  placeholder_text_color="#6b7587", font=app.f_body, **big)
        self.search = ctk.CTkButton(self, text="Buscar", width=112, font=app.f_btn, fg_color="#ffffff",
                                    hover_color="#e3edfb", text_color=HERO_BASE,
                                    text_color_disabled="#8fa9d6", command=app.fetch, **big)
        self.paste = ctk.CTkButton(self, text="Colar", width=84, font=app.f_btn, text_color="#ffffff",
                                   command=app.paste, **big)
        self.bind("<Configure>", lambda e: self.redraw())
        ctk.AppearanceModeTracker.add(lambda _mode: self.redraw(force=True), self)

    def set_state(self, compact=None, hot=None, hint=None):
        if compact is not None:
            self.compact = compact
        if hot is not None:
            self.hot = hot
        if hint is not None:
            self.hint = hint
        self.redraw(force=True)

    def panel_height(self):
        return 108 if self.compact else 212

    def redraw(self, force=False):
        f = ctk.ScalingTracker.get_window_scaling(self.app)
        height = round((self.TOP + self.panel_height() + 4) * f)
        if int(float(self.cget("height"))) != height:
            self.configure(height=height)
        w = self.winfo_width()
        if w < 50 or (not force and self._size == (w, f)):
            return
        self._size, self.scale_f = (w, f), f
        px = lambda v: round(v * f)
        left, top = px(self.PAD), px(self.TOP)
        right, bottom = w - left, top + px(self.panel_height())
        img = self._background(w, height, (left, top, right, bottom), px)
        self.photo = ImageTk.PhotoImage(img)
        self.delete("all")
        self.create_image(0, 0, image=self.photo, anchor="nw")

        def text(x, y, s, font, size, color, anchor="nw", weight="normal"):
            self.create_text(x, y, text=s, font=(font, -px(size), weight), fill=color, anchor=anchor)

        text(left, px(16), "Clipik", FONT_TITLE, 32, pick(TEXT))
        text(left + 1, px(58), "Baixe vídeos, músicas e GIFs", FONT, 13, pick(MUTED))
        self._place(self.folder_btn, right, px(26), img, "ne")

        inner = px(24)
        soft = rgb_hex(mix(img.getpixel((left + inner, top + inner)), (255, 255, 255), .88))
        if self.compact:
            text(left + inner, top + px(14), self.hint, FONT, 13, "#ffffff" if self.hot else soft, weight="bold")
        else:
            text(left + inner, top + px(20), "Baixar", FONT, 13, soft)
            text(right - inner, top + px(20), "YouTube  ·  X  ·  Twitch  ·  Instagram", FONT, 13,
                 rgb_hex(mix(img.getpixel((right - inner, top + inner)), (255, 255, 255), .9)), "ne")
            text(left + inner, top + px(44), self.hint, FONT_TITLE, 36, "#ffffff")
            text(left + inner + 1, top + px(94), "Vídeo em MP4, só a música em MP3 ou um trecho em GIF",
                 FONT, 13, soft)

        row = bottom - px((18 if self.compact else 24) + 44)
        self._place(self.search, right - inner, row, img, "ne")
        self._place(self.paste, right - inner - px(112 + 10), row, img, "ne", glass=True)
        x0 = left + inner
        width = (right - inner - px(112 + 10 + 84 + 10) - x0) / f
        self.entry.configure(width=max(120, width))
        self._place(self.entry, x0, row, img, "nw")

    def _place(self, widget, x, y, img, anchor, glass=False):
        """Põe o widget no canvas e pinta os cantos com a cor do fundo embaixo dele."""
        f = self.scale_f
        w, h = widget.cget("width") * f, widget.cget("height") * f
        cx = min(img.width - 1, max(0, int(x - w / 2 if anchor == "ne" else x + w / 2)))
        base = img.getpixel((cx, min(img.height - 1, int(y + h / 2))))
        widget.configure(bg_color=rgb_hex(base))
        if glass:
            widget.configure(fg_color=rgb_hex(mix(base, (255, 255, 255), .2)),
                             hover_color=rgb_hex(mix(base, (255, 255, 255), .32)))
        self.create_window(x, y, window=widget, anchor=anchor)

    def _background(self, w, h, panel, px):
        bg, top, base = (hex_rgb(pick(c)) for c in (BG, HERO_TOP, HERO_BASE))
        # brilho da marca no alto, sumindo até a cor do fundo
        glow = Image.new("RGB", (1, h))
        for y in range(h):
            glow.putpixel((0, y), mix(bg, top, .22 * max(0, 1 - y / (h * .8))))
        img = glow.resize((w, h))
        x0, y0, x1, y1 = panel
        pw, ph = x1 - x0, y1 - y0
        n = 48
        grad = Image.new("RGB", (n, n))
        for y in range(n):
            for x in range(n):
                grad.putpixel((x, y), mix(top, base, (x * .55 + y) / (n * 1.55)))
        card = grad.resize((pw, ph), Image.BICUBIC).convert("RGBA")
        k = 2                              # suaviza as bordas dos círculos e dos cantos
        light = Image.new("L", (pw * k, ph * k), 0)
        d = ImageDraw.Draw(light)
        for cx, cy, r, alpha in ((pw - px(60), px(-10), px(150), .10), (px(10), ph + px(10), px(90), .07)):
            d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=round(255 * alpha))
        light = light.resize((pw, ph), Image.LANCZOS)
        if self.hot:
            light = light.point(lambda v: min(255, v + 34))
        card.paste((255, 255, 255, 255), (0, 0), light)
        mask = Image.new("L", (pw * k, ph * k), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw * k - 1, ph * k - 1), px(self.RADIUS) * k, fill=255)
        img.paste(card.convert("RGB"), (x0, y0), mask.resize((pw, ph), Image.LANCZOS))
        return img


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
        self.pause_requested = False
        self.paused_args = None
        use_ffmpeg(find_ffmpeg())
        self.info = None
        self.busy = False
        self.last_file = None
        self.current_url = None
        self.media_url = None      # link usado no download (pode diferir do colado)

        self.title("Clipik")
        self.geometry("780x680")
        self.minsize(700, 660)
        self.configure(fg_color=BG)
        try:
            self.iconbitmap(resource_path("clipik.ico"))
        except Exception:
            pass
        self.after(10, lambda: style_title_bar(self, BG))
        ctk.AppearanceModeTracker.add(lambda _mode: style_title_bar(self, BG), self)

        self.f_h2 = ctk.CTkFont(FONT_TITLE, 20)
        self.f_body = ctk.CTkFont(FONT, 13)
        self.f_small = ctk.CTkFont(FONT, 12)
        self.f_btn = ctk.CTkFont(FONT, 13, "bold")

        self.build_hero()
        self.build_platforms()
        self.build_result_card()
        self.build_footer()

        cleanup_old_update()
        # Procura atualizações sozinho no exe (ou ao testar com CLIPIK_UPDATE_URL)
        if getattr(sys, "frozen", False) or os.environ.get("CLIPIK_UPDATE_URL"):
            self.after(1500, self.check_updates)

        if self.dnd_ok:
            self.drop_target_register(DND_TEXT, DND_FILES)
            self.dnd_bind("<<DropEnter>>", self.on_drag_enter)
            self.dnd_bind("<<DropLeave>>", self.on_drag_leave)
            self.dnd_bind("<<Drop>>", self.on_drop)

        self.bind("<FocusIn>", self.maybe_prefill_from_clipboard)

    # ---------------------------------------------------------------- layout
    def build_hero(self):
        self.hero = Hero(self)
        self.hero.pack(fill="x")
        self.url_entry, self.search_btn = self.hero.entry, self.hero.search
        self.url_entry.bind("<Return>", lambda e: self.fetch())
        self.reset_drop_style()

        self.status = ctk.CTkLabel(self, text="", font=self.f_small, text_color=MUTED)
        self.loading = ctk.CTkProgressBar(self, mode="indeterminate", height=4, width=220,
                                          progress_color=ACCENT, fg_color=SURFACE_2)

    def build_platforms(self):
        """Tela inicial: os sites suportados. Some quando um vídeo é carregado."""
        self.platforms = ctk.CTkFrame(self, fg_color="transparent")
        self.platforms.pack(fill="x", padx=32, pady=(18, 0))
        ctk.CTkLabel(self.platforms, text="Funciona com", font=self.f_h2, text_color=TEXT).pack(
            anchor="w", padx=4, pady=(0, 6))
        card = ctk.CTkFrame(self.platforms, fg_color=SURFACE, corner_radius=20)
        card.pack(fill="x")
        icons = {"youtube": ("\ue768", "Vídeos e Shorts"), "twitter": ("X", "Vídeos e GIFs"),
                 "twitch": ("\ue7fc", "Clipes e VODs"), "instagram": ("\ue722", "Reels e posts")}
        for i, (key, (name, color)) in enumerate(PLATFORMS.items()):
            icon, detail = icons[key]
            card.grid_columnconfigure(i, weight=1, uniform="p")
            cell = ctk.CTkFrame(card, fg_color="transparent")
            cell.grid(row=0, column=i, sticky="w", padx=(16, 0), pady=16)
            font = ctk.CTkFont(FONT_TITLE, 16) if icon == "X" else ctk.CTkFont(FONT_ICON, 15)
            ctk.CTkLabel(cell, text=icon, font=font, text_color="#ffffff", fg_color=color,
                         width=30, height=30, corner_radius=8).pack(side="left")
            texts = ctk.CTkFrame(cell, fg_color="transparent")
            texts.pack(side="left", padx=(10, 0))
            ctk.CTkLabel(texts, text=name, font=self.f_body, text_color=TEXT, height=18).pack(anchor="w")
            ctk.CTkLabel(texts, text=detail, font=self.f_small, text_color=MUTED, height=17).pack(anchor="w")

    def fit_height(self):
        """Aumenta a janela se o conteúdo (ex.: uma mensagem longa) não couber."""
        self.update_idletasks()
        need, now = self.winfo_reqheight(), self.winfo_height()
        if need > now and self.state() == "normal":
            f = ctk.ScalingTracker.get_window_scaling(self)
            self.geometry(f"{round(self.winfo_width() / f)}x{round(need / f)}")

    def build_result_card(self):
        self.card = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=20)

        top = ctk.CTkFrame(self.card, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(18, 0))

        self.thumb = ctk.CTkLabel(top, text="", width=240, height=135,
                                  fg_color=SURFACE_2, corner_radius=12)
        self.thumb.pack(side="left", anchor="n")

        meta = ctk.CTkFrame(top, fg_color="transparent")
        meta.pack(side="left", fill="both", expand=True, padx=(18, 0))

        self.badge = ctk.CTkLabel(meta, text="", font=ctk.CTkFont(FONT, 11, "bold"),
                                  fg_color=SURFACE_2, text_color="#ffffff", corner_radius=8, height=22)
        self.badge.pack(anchor="w", pady=(0, 6))

        self.v_title = ctk.CTkLabel(meta, text="", font=ctk.CTkFont(FONT_TITLE, 18),
                                    text_color=TEXT, justify="left", anchor="w", wraplength=360)
        self.v_title.pack(fill="x", anchor="w")
        self.v_meta = ctk.CTkLabel(meta, text="", font=self.f_small, text_color=MUTED,
                                   justify="left", anchor="w", wraplength=360)
        self.v_meta.pack(fill="x", anchor="w", pady=(4, 14))

        self.mode = ctk.CTkSegmentedButton(meta, values=["Vídeo", "Áudio MP3", "GIF"], height=34,
                                           font=self.f_small, corner_radius=10,
                                           fg_color=SURFACE_2, unselected_color=SURFACE_2,
                                           unselected_hover_color=BORDER,
                                           selected_color=("#ffffff", "#465062"),
                                           selected_hover_color=("#ffffff", "#465062"),
                                           text_color=TEXT, command=self.on_mode_change)
        self.mode.set("Vídeo")
        self.mode.pack(anchor="w")

        opts_row = ctk.CTkFrame(meta, fg_color="transparent")
        opts_row.pack(anchor="w", pady=(10, 0))
        menu_style = dict(height=34, corner_radius=10, font=self.f_small, dropdown_font=self.f_small,
                          fg_color=SURFACE_2, button_color=SURFACE_2, button_hover_color=BORDER,
                          text_color=TEXT, dropdown_fg_color=SURFACE, dropdown_hover_color=SURFACE_2,
                          dropdown_text_color=TEXT)
        self.quality = ctk.CTkOptionMenu(opts_row, values=["-"], width=200, **menu_style)
        self.quality.pack(side="left")

        # Opções do GIF: de onde começar e quantos segundos (GIF longo fica enorme)
        self.gif_opts = ctk.CTkFrame(opts_row, fg_color="transparent")
        ctk.CTkLabel(self.gif_opts, text="Início", font=self.f_small, text_color=MUTED).pack(
            side="left", padx=(12, 6))
        self.gif_start = ctk.CTkEntry(self.gif_opts, width=62, height=34, corner_radius=10,
                                      border_width=1, fg_color=BG, border_color=BORDER,
                                      text_color=TEXT, font=self.f_small, justify="center")
        self.gif_start.insert(0, "0:00")
        self.gif_start.pack(side="left")
        self.gif_len = ctk.CTkOptionMenu(self.gif_opts, values=GIF_LENGTHS, width=78, **menu_style)
        self.gif_len.set("5 s")
        self.gif_len.pack(side="left", padx=(8, 0))

        bottom = ctk.CTkFrame(self.card, fg_color="transparent")
        bottom.pack(fill="x", padx=20, pady=(16, 18))

        self.dl_btn = ctk.CTkButton(bottom, text="Baixar", width=150, height=46, corner_radius=12,
                                    font=ctk.CTkFont(FONT, 14, "bold"), fg_color=ACCENT,
                                    hover_color=ACCENT_HOVER, text_color=ON_ACCENT,
                                    text_color_disabled=ON_ACCENT_OFF, command=self.start_download)
        self.dl_btn.pack(side="right")
        self.pause_btn = ctk.CTkButton(bottom, text="Pausar", width=96, height=46, corner_radius=12,
                                       font=self.f_btn, fg_color=SURFACE_2, hover_color=BORDER,
                                       text_color=TEXT, command=self.pause_download)
        # Só no modo GIF: transforma o vídeo inteiro em GIF, sem escolher início e duração
        self.full_gif_btn = ctk.CTkButton(bottom, text="GIF completo", width=128, height=46,
                                          corner_radius=12, font=self.f_btn, fg_color=SURFACE_2,
                                          hover_color=BORDER, text_color=TEXT,
                                          command=lambda: self.start_download(full_gif=True))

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
        foot.pack(side="bottom", fill="x", padx=36, pady=(8, 14))
        gh = ctk.CTkLabel(foot, text="github.com/oscargrs", font=self.f_small,
                          text_color=MUTED, cursor="hand2", height=20)
        gh.pack(side="left")
        gh.bind("<Button-1>", lambda e: webbrowser.open("https://github.com/oscargrs"))
        self.version_label = ctk.CTkLabel(foot, text=f"v{APP_VERSION}", font=self.f_small,
                                          text_color=MUTED, cursor="hand2", height=20)
        self.version_label.pack(side="right")
        self.version_label.bind("<Button-1>", lambda e: self.check_updates(manual=True))

        # Ajustes numa lista agrupada, como no Pulso: selo colorido, título e ação à direita
        group = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=20)
        group.pack(side="bottom", fill="x", padx=32, pady=(12, 0))
        row, self.folder_label = self.list_row(group, "\ued25", "#1570dc", "Salvar em")
        ctk.CTkButton(row, text="Alterar", width=112, height=32, corner_radius=10,
                      font=self.f_small, fg_color=SURFACE_2, hover_color=BORDER,
                      text_color=TEXT, command=self.choose_folder).pack(side="right")
        ctk.CTkFrame(group, fg_color=LINE, height=2, corner_radius=0).pack(fill="x", padx=(62, 0))
        row, _ = self.list_row(group, "\ue77b", "#7a5cf5", "Login",
                               "Usa a conta aberta no navegador, para posts que pedem login")
        self.browser_menu = ctk.CTkOptionMenu(row, values=list(BROWSERS), width=112, height=32,
                                              corner_radius=10, font=self.f_small,
                                              dropdown_font=self.f_small, fg_color=SURFACE_2,
                                              button_color=SURFACE_2, button_hover_color=BORDER,
                                              text_color=TEXT, dropdown_fg_color=SURFACE,
                                              dropdown_hover_color=SURFACE_2, dropdown_text_color=TEXT,
                                              command=self.on_browser_change)
        self.browser_menu.set(self.browser_name)
        self.browser_menu.pack(side="right")
        self.update_folder_label()

    def list_row(self, parent, icon, color, title, detail=""):
        """Linha de lista agrupada. Devolve a linha e o texto de detalhe."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=7)
        ctk.CTkLabel(row, text=icon, font=ctk.CTkFont(FONT_ICON, 15), text_color="#ffffff",
                     fg_color=color, width=30, height=30, corner_radius=8).pack(side="left")
        texts = ctk.CTkFrame(row, fg_color="transparent")
        texts.pack(side="left", padx=(16, 0))
        ctk.CTkLabel(texts, text=title, font=self.f_body, text_color=TEXT, height=18).pack(anchor="w")
        sub = ctk.CTkLabel(texts, text=detail, font=self.f_small, text_color=MUTED, height=17)
        sub.pack(anchor="w")
        return row, sub

    # ------------------------------------------------------------ helpers UI
    def ui(self, fn, *args):
        self.after(0, lambda: fn(*args))

    def set_status(self, text, color=MUTED, loading=False):
        self.status.configure(text=text, text_color=color, wraplength=640)
        if text:
            self.status.pack(pady=(12, 0), after=self.hero)
        else:
            self.status.pack_forget()
        if loading:
            self.loading.pack(pady=(6, 0), after=self.status)
            self.loading.start()
        else:
            self.loading.stop()
            self.loading.pack_forget()
        if text:
            self.fit_height()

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
        self.folder_label.configure(text=path if len(path) <= 70 else "…" + path[-68:])

    def set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.search_btn.configure(state=state)
        self.dl_btn.configure(state=state)
        self.full_gif_btn.configure(state=state)
        self.mode.configure(state=state)
        self.quality.configure(state=state)
        self.gif_start.configure(state=state)
        self.gif_len.configure(state=state)

    # ------------------------------------------------------- drag and drop
    def on_drag_enter(self, event):
        self.hero.set_state(hot=True, hint="Solte para buscar")
        return event.action

    def on_drag_leave(self, event):
        self.reset_drop_style()
        return event.action

    def reset_drop_style(self):
        """Com um vídeo carregado, o painel encolhe para dar espaço ao cartão."""
        if self.info:
            hint = "Arraste outro link ou cole abaixo" if self.dnd_ok else "Cole outro link"
        else:
            hint = "Arraste um link" if self.dnd_ok else "Cole um link"
        self.hero.set_state(compact=bool(self.info), hot=False, hint=hint)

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
            self.quality.configure(values=self.video_qualities, width=200)
            self.quality.set(self.video_qualities[0])
            self.gif_opts.pack_forget()
        elif value == "GIF":
            self.quality.configure(values=GIF_WIDTHS, width=104)
            self.quality.set(GIF_WIDTHS[0])
            self.gif_opts.pack(side="left")
            # vídeo curto: o GIF pega ele inteiro
            dur = self.info.get("duration")
            if dur and dur <= 30:
                self.gif_start.delete(0, "end"); self.gif_start.insert(0, "0:00")
                self.gif_len.set(next((v for v in GIF_LENGTHS if int(v.split()[0]) >= dur), GIF_LENGTHS[-1]))
        else:
            options = ["320 kbps", "192 kbps", "128 kbps"]
            self.quality.configure(values=options, width=200)
            self.quality.set("192 kbps")
            self.gif_opts.pack_forget()
        self.reset_download_button()

    def reset_download_button(self):
        self.paused_args = None
        self.pause_btn.pack_forget()
        self.show_full_gif_button(self.mode.get() == "GIF")
        self.dl_btn.configure(text="Baixar", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                              command=self.start_download)
        self.p_bar.configure(progress_color=ACCENT)
        self.p_bar.set(0)
        self.p_label.configure(text="Pronto para baixar", text_color=MUTED)

    def show_full_gif_button(self, show):
        if show:
            self.full_gif_btn.pack(side="right", padx=(0, 8), after=self.dl_btn)
        else:
            self.full_gif_btn.pack_forget()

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
                info, media_url = extract_media_info(ydl, url)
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
            self.ui(self.show_info, info, thumb, count, media_url)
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

    def show_info(self, info, thumb, count, media_url):
        self.info = info
        self.media_url = media_url
        self.entry_count = count
        self.set_busy(False)
        self.set_status("")

        name, color = platform_of(info)
        self.badge.configure(text=f"  {name}  ", fg_color=color)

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
        self.reset_drop_style()
        self.card.pack(fill="x", padx=32, pady=(12, 0), after=self.hero)
        self.platforms.pack_forget()
        self.fit_height()

    # --------------------------------------------------------------- download
    def start_download(self, full_gif=False):
        if not self.info or self.busy:
            return
        mode = {"Vídeo": "video", "Áudio MP3": "audio", "GIF": "gif"}[self.mode.get()]
        if mode == "audio" and not self.has_audio:
            self.p_label.configure(text="Esse vídeo não tem áudio para virar MP3.", text_color=DANGER)
            return
        gif = None
        if mode == "gif" and full_gif:
            gif = "full"
        elif mode == "gif":
            start = parse_time(self.gif_start.get())
            if start is None:
                self.p_label.configure(text="Início inválido. Use minutos:segundos, ex.: 1:05",
                                       text_color=DANGER)
                return
            dur = self.info.get("duration")
            if dur and start >= dur:
                self.p_label.configure(text=f"O vídeo só tem {fmt_duration(dur)}.", text_color=DANGER)
                return
            gif = (start, int(self.gif_len.get().split()[0]))
        self.launch_download((self.media_url, mode, self.quality.get(), gif))

    def launch_download(self, args):
        self.set_busy(True)
        self.pause_requested = False
        self.paused_args = None
        resuming = self.dl_btn.cget("text") == "Continuar"
        if not resuming:
            self.p_bar.set(0)
        self.p_label.configure(text="Continuando…" if resuming else "Preparando…", text_color=MUTED)
        # Pausar só vale para vídeo/MP3 (o GIF baixa um trecho curto de uma vez)
        if args[1] != "gif":
            self.pause_btn.configure(state="normal", text="Pausar")
            self.pause_btn.pack(side="right", padx=(0, 8), after=self.dl_btn)
        self.dl_btn.configure(text="Baixar", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                              command=self.start_download)
        if args[3] == "full":
            dur = self.info.get("duration")
            if dur and dur > 60:
                self.p_label.configure(text=f"Preparando… um GIF de {fmt_duration(dur)} pode ficar pesado")
        threading.Thread(target=self._download_worker, args=args, daemon=True).start()

    def pause_download(self):
        self.pause_requested = True
        self.pause_btn.configure(state="disabled", text="Pausando…")

    def download_paused(self, args):
        self.set_busy(False)
        self.paused_args = args
        self.pause_btn.pack_forget()
        self.p_label.configure(text=self.p_label.cget("text").split("·")[0].replace("Baixando", "Pausado:")
                               .strip(), text_color=MUTED)
        self.dl_btn.configure(text="Continuar", fg_color=ACCENT, hover_color=ACCENT_HOVER,
                              command=lambda: self.launch_download(self.paused_args))
        # enquanto pausado, trocar o modo/qualidade descarta a pausa
        self.mode.configure(state="normal")

    def _ffmpeg_progress(self, done, total):
        if total:
            self.ui(self._set_progress, done / total,
                    f"Baixando componentes (só na primeira vez)… {fmt_bytes(done)} de {fmt_bytes(total)}")

    def _download_worker(self, url, mode, choice, gif=None):
        args = (url, mode, choice, gif)
        try:
            ffmpeg = find_ffmpeg()
            if not ffmpeg:
                ffmpeg = download_ffmpeg(self._ffmpeg_progress)
            use_ffmpeg(ffmpeg)

            os.makedirs(self.out_folder, exist_ok=True)
            height = None
            if mode == "audio":
                kbps = choice.split()[0]
                suffix = f" [{kbps}kbps]"
            elif mode == "gif":
                width = int(choice.split()[0])
                suffix = " [GIF]" if gif == "full" else f" [GIF {gif[0]}s]"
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
            if mode == "audio":
                opts.update({
                    "format": "bestaudio/best",
                    "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                                        "preferredquality": kbps}],
                })
            elif mode == "gif":
                # baixa o trecho escolhido (ou o vídeo todo) e converte com paleta otimizada
                opts.update({
                    "format": "bv*[height<=720]/b[height<=720]/bv*/b",
                    "postprocessors": [{"key": "FFmpegVideoConvertor", "preferedformat": "gif"}],
                    "postprocessor_args": {"videoconvertor": ["-an", "-vf", gif_filter(width),
                                                              "-loop", "0"]},
                })
                if gif != "full":
                    start, length = gif
                    opts["download_ranges"] = download_range_func(None, [(start, start + length)])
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
            if self.pause_requested:
                self.ui(self.download_paused, args)
                return
            msg = re.sub(r"^ERROR:\s*", "", str(e)).strip() or "Erro desconhecido"
            self.ui(self.download_failed, friendly_error(msg, BROWSERS.get(self.browser_name)))

    def _progress_hook(self, d):
        if self.pause_requested and d["status"] == "downloading":
            # interrompe o yt-dlp; o arquivo .part fica e o "Continuar" retoma de onde parou
            raise PauseRequested()
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            frac = done / total if total else 0
            info = d.get("info_dict") or {}
            what = "áudio" if info.get("vcodec") == "none" else "vídeo"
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
            text = {"Merger": "Juntando áudio e vídeo…", "ExtractAudio": "Convertendo para MP3…",
                    "VideoConvertor": "Criando o GIF…"}.get(name, "Finalizando…")
            self.ui(self._set_progress, 1, text)
            self.ui(self.pause_btn.pack_forget)   # na conversão não dá mais para pausar
        elif d["status"] == "finished":
            path = (d.get("info_dict") or {}).get("filepath")
            if path:
                self.last_file = path

    def _set_progress(self, frac, text):
        self.p_bar.set(max(0, min(1, frac)))
        self.p_label.configure(text=text, text_color=MUTED)

    def download_done(self):
        self.set_busy(False)
        self.pause_btn.pack_forget()
        self.show_full_gif_button(False)
        self.p_bar.configure(progress_color=SUCCESS)
        self.p_bar.set(1)
        self.p_label.configure(text="Download concluído!", text_color=SUCCESS)
        self.dl_btn.configure(text="Mostrar arquivo", fg_color=SUCCESS, hover_color=SUCCESS_HOVER,
                              command=self.show_file)

    def download_failed(self, msg):
        self.set_busy(False)
        self.pause_btn.pack_forget()
        self.p_bar.set(0)
        self.p_label.configure(text="O download falhou", text_color=DANGER)
        messagebox.showerror("Clipik", f"Não foi possível baixar:\n\n{msg[:600]}")

    # ------------------------------------------------------------ atualizações
    def check_updates(self, manual=False):
        if getattr(self, "_checking_update", False):
            return
        self._checking_update = True
        if manual:
            self.version_label.configure(text="Procurando…")

        def worker():
            try:
                rel = fetch_latest_release()
                err = None
            except Exception as e:
                rel, err = None, str(e)
            self.ui(self._update_checked, rel, err, manual)

        threading.Thread(target=worker, daemon=True).start()

    def _update_checked(self, rel, err, manual):
        self._checking_update = False
        self.version_label.configure(text=f"v{APP_VERSION}")
        if rel is None or not rel["version"]:
            if manual:
                messagebox.showwarning("Clipik", "Não foi possível procurar atualizações agora.\n"
                                                 "Verifique a internet e tente de novo.")
            return
        newer = parse_version(rel["version"]) > parse_version(APP_VERSION)
        if not newer:
            if manual:
                messagebox.showinfo("Clipik", f"Você já tem a versão mais recente (v{APP_VERSION}).")
            return
        if not manual and self.cfg.get("skip_version") == rel["version"]:
            return
        UpdateDialog(self, rel)

    def skip_version(self, version):
        self.cfg["skip_version"] = version
        save_config(self.cfg)


class UpdateDialog(ctk.CTkToplevel):
    """Pergunta se o usuário quer atualizar e, se sim, baixa e troca o Clipik.exe."""

    def __init__(self, app, rel):
        super().__init__(app)
        self.app, self.rel = app, rel
        self.title("Atualização do Clipik")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        self.transient(app)
        try:
            self.after(250, lambda: self.iconbitmap(resource_path("clipik.ico")))
        except Exception:
            pass
        self.after(10, lambda: style_title_bar(self, BG))

        box = ctk.CTkFrame(self, fg_color="transparent")
        box.pack(fill="both", expand=True, padx=26, pady=22)

        ctk.CTkLabel(box, text="Nova versão disponível!", font=app.f_h2, text_color=TEXT,
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(box, text=f"Clipik {rel['version']}  ·  você tem a {APP_VERSION}",
                     font=app.f_small, text_color=MUTED, anchor="w").pack(fill="x", pady=(2, 12))

        notes = plain_notes(rel["notes"]) or "Melhorias e correções."
        tb = ctk.CTkTextbox(box, width=440, height=190, corner_radius=16, fg_color=SURFACE,
                            text_color=TEXT, font=app.f_body,
                            wrap="word")
        tb.insert("1.0", notes)
        tb.configure(state="disabled")
        tb.pack(fill="x")

        self.status = ctk.CTkLabel(box, text="", font=app.f_small, text_color=MUTED, anchor="w")
        self.bar = ctk.CTkProgressBar(box, height=8, corner_radius=4, progress_color=ACCENT,
                                      fg_color=SURFACE_2)
        self.bar.set(0)

        self.btns = ctk.CTkFrame(box, fg_color="transparent")
        self.btns.pack(fill="x", pady=(18, 0))
        self.update_btn = ctk.CTkButton(self.btns, text="Atualizar agora", width=150, height=40,
                                        corner_radius=10, font=app.f_btn, fg_color=ACCENT,
                                        hover_color=ACCENT_HOVER, text_color=ON_ACCENT,
                                        command=self.start)
        self.update_btn.pack(side="right")
        self.later_btn = ctk.CTkButton(self.btns, text="Depois", width=90, height=40,
                                       corner_radius=10, font=app.f_btn, fg_color=SURFACE_2,
                                       hover_color=BORDER, text_color=TEXT, command=self.destroy)
        self.later_btn.pack(side="right", padx=(0, 8))
        self.skip_btn = ctk.CTkButton(self.btns, text="Pular esta versão", width=120, height=40,
                                      corner_radius=10, font=app.f_small, fg_color="transparent",
                                      hover_color=SURFACE_2, text_color=MUTED, command=self.skip)
        self.skip_btn.pack(side="left")

        self.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - self.winfo_reqwidth()) // 2
        y = app.winfo_rooty() + (app.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(0, x)}+{max(0, y)}")
        self.after(50, self.focus_force)
        self.grab_set()

    def skip(self):
        self.app.skip_version(self.rel["version"])
        self.destroy()

    def start(self):
        if not (can_self_update() and self.rel["exe_url"]):
            webbrowser.open(self.rel["page"])
            self.destroy()
            return
        if self.app.busy:
            messagebox.showinfo("Clipik", "Espere o download atual terminar para atualizar.",
                                parent=self)
            return
        for b in (self.update_btn, self.later_btn, self.skip_btn):
            b.configure(state="disabled")
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        self.status.configure(text="Baixando a nova versão…")
        self.status.pack(fill="x", pady=(14, 6), before=self.btns)
        self.bar.pack(fill="x", before=self.btns)

        def progress(done, total):
            frac = done / total if total else 0
            self.app.ui(self._progress, frac, done, total)

        def worker():
            try:
                path = download_update(self.rel["exe_url"], self.rel["exe_size"], progress)
                self.app.ui(self._install, path)
            except Exception as e:
                self.app.ui(self._failed, str(e))

        threading.Thread(target=worker, daemon=True).start()

    def _progress(self, frac, done, total):
        self.bar.set(frac)
        self.status.configure(text=f"Baixando a nova versão… {fmt_bytes(done)}"
                                   + (f" de {fmt_bytes(total)}" if total else ""))

    def _install(self, path):
        self.status.configure(text="Instalando e reabrindo o Clipik…")
        self.bar.set(1)
        self.update_idletasks()
        try:
            install_update(path)
        except Exception as e:
            self._failed(f"Não foi possível substituir o Clipik.exe: {e}")
            return
        self.app.after(300, self.app.destroy)

    def _failed(self, msg):
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        for b in (self.update_btn, self.later_btn, self.skip_btn):
            b.configure(state="normal")
        self.bar.pack_forget()
        self.status.configure(text="A atualização falhou.", text_color=DANGER)
        if messagebox.askyesno("Clipik", f"{msg[:300]}\n\nAbrir a página de download?", parent=self):
            webbrowser.open(self.rel["page"])


if __name__ == "__main__":
    Clipik().mainloop()
