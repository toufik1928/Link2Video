"""
Link2Video — Production Backend
Flask + yt-dlp video downloader

Supports 1000+ platforms: YouTube, Instagram, TikTok, Twitter/X,
Facebook, Vimeo, Reddit, Pinterest, Dailymotion, Twitch and more.
"""

import os
import re
import time
import json
import logging
import threading
import traceback
from pathlib import Path
from urllib.parse import urlparse

from flask import (
    Flask, request, jsonify, send_from_directory,
    render_template, Response, stream_with_context
)

try:
    import yt_dlp
except ImportError:
    raise SystemExit("\n❌  yt-dlp not installed.\n    Run: pip install yt-dlp\n")

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("link2video")

# ── App ───────────────────────────────────────────────────────────────────────
app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB

PORT        = int(os.environ.get("PORT", 5000))
DOWNLOAD_DIR = Path(__file__).parent / "downloads"
DOWNLOAD_DIR.mkdir(exist_ok=True)

# ── CORS ─────────────────────────────────────────────────────────────────────
@app.after_request
def cors(r):
    r.headers["Access-Control-Allow-Origin"]  = "*"
    r.headers["Access-Control-Allow-Headers"] = "Content-Type"
    r.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return r

@app.route("/", defaults={"p": ""}, methods=["OPTIONS"])
@app.route("/<path:p>", methods=["OPTIONS"])
def options(p): return "", 204

# ── Helpers ───────────────────────────────────────────────────────────────────
PLATFORMS = {
    "youtube.com": "YouTube",    "youtu.be":      "YouTube",
    "instagram.com": "Instagram","tiktok.com":    "TikTok",
    "twitter.com": "Twitter/X",  "x.com":         "Twitter/X",
    "facebook.com": "Facebook",  "fb.watch":      "Facebook",
    "vimeo.com": "Vimeo",        "reddit.com":    "Reddit",
    "pinterest.com": "Pinterest","dailymotion.com":"Dailymotion",
    "twitch.tv": "Twitch",       "soundcloud.com":"SoundCloud",
    "rumble.com": "Rumble",      "bilibili.com":  "Bilibili",
}

def detect_platform(url: str) -> str:
    try:
        host = urlparse(url).netloc.lower().removeprefix("www.")
        for domain, name in PLATFORMS.items():
            if domain in host:
                return name
    except Exception:
        pass
    return "Web Video"

def hms(secs) -> str:
    try:
        s = int(secs)
        h, m, sec = s // 3600, (s % 3600) // 60, s % 60
        return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"
    except Exception:
        return "N/A"

def fmt_views(n) -> str:
    try:
        n = int(n or 0)
        if n >= 1_000_000_000: return f"{n/1e9:.1f}B"
        if n >= 1_000_000:     return f"{n/1e6:.1f}M"
        if n >= 1_000:         return f"{n/1e3:.0f}K"
        return str(n) if n else "N/A"
    except Exception:
        return "N/A"

def safe_filename(s: str, maxlen: int = 60) -> str:
    s = re.sub(r'[^\w\s\-]', '', str(s or "video")).strip()
    return re.sub(r'\s+', '_', s)[:maxlen] or "video"

def clean_downloads():
    """Remove temp files older than 20 minutes."""
    cutoff = time.time() - 1200
    for f in DOWNLOAD_DIR.glob("*"):
        try:
            if f.stat().st_mtime < cutoff:
                f.unlink()
        except Exception:
            pass

# ── Routes ────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "link2video"})

# ── API: Info ─────────────────────────────────────────────────────────────────
@app.route("/api/info", methods=["POST"])
def api_info():
    data = request.get_json(silent=True) or {}
    url  = (data.get("url") or "").strip()

    if not url:
        return jsonify({"error": "No URL provided"}), 400
    if not re.match(r"^https?://", url, re.I):
        return jsonify({"error": "URL must start with https:// or http://"}), 400

    ydl_opts = {
        "quiet": True, "no_warnings": True,
        "skip_download": True, "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as e:
        msg = str(e)
        if "Private"    in msg: return jsonify({"error": "This video is private."}), 422
        if "not available" in msg.lower(): return jsonify({"error": "Video unavailable or removed."}), 422
        return jsonify({"error": f"Cannot fetch video: {msg[:180]}"}), 422
    except Exception:
        log.error(traceback.format_exc())
        return jsonify({"error": "Unexpected server error. Please try again."}), 500

    raw   = info.get("formats") or []
    seen  = set()
    vfmts = []
    afmts = []

    for f in raw:
        fid    = f.get("format_id", "")
        ext    = (f.get("ext") or "mp4").lower()
        vcodec = f.get("vcodec", "none")
        acodec = f.get("acodec", "none")
        height = f.get("height") or 0
        abr    = f.get("abr")    or 0
        fsize  = f.get("filesize") or f.get("filesize_approx") or 0
        note   = f.get("format_note") or ""

        if ext in ("mhtml", "none"): continue

        if vcodec != "none" and height > 0:
            key = f"v{height}"
            if key not in seen:
                seen.add(key)
                vfmts.append({
                    "format_id": fid, "label": f"{height}p",
                    "ext": "mp4",     "type": "video",
                    "height": height, "filesize": fsize, "note": note or f"{height}p",
                })
        elif vcodec == "none" and acodec != "none" and abr > 0:
            key = f"a{int(abr)}"
            if key not in seen:
                seen.add(key)
                afmts.append({
                    "format_id": fid, "label": f"{int(abr)} kbps",
                    "ext": "mp3",     "type": "audio",
                    "abr": abr,       "filesize": fsize, "note": "Audio only",
                })

    vfmts.sort(key=lambda x: -x["height"])
    afmts.sort(key=lambda x: -x["abr"])
    vfmts = vfmts[:6]
    afmts = afmts[:4]

    if not vfmts:
        vfmts = [{"format_id": "bestvideo+bestaudio/best", "label": "Best",
                  "ext": "mp4", "type": "video", "height": 0, "filesize": 0, "note": "Auto"}]

    return jsonify({
        "title":     info.get("title") or "Untitled",
        "channel":   info.get("uploader") or info.get("channel") or "Unknown",
        "thumbnail": info.get("thumbnail") or "",
        "duration":  hms(info.get("duration")),
        "views":     fmt_views(info.get("view_count")),
        "platform":  detect_platform(url),
        "url":       url,
        "formats":   {"video": vfmts, "audio": afmts},
    })

# ── API: Download ─────────────────────────────────────────────────────────────
@app.route("/api/download", methods=["POST"])
def api_download():
    clean_downloads()

    data      = request.get_json(silent=True) or {}
    url       = (data.get("url")       or "").strip()
    format_id = (data.get("format_id") or "bestvideo+bestaudio/best").strip()
    ext       = (data.get("ext")       or "mp4").strip().lower()
    label     = (data.get("label")     or "video").strip()

    if not url:
        return jsonify({"error": "No URL provided"}), 400

    tmp_id   = f"{int(time.time()*1000)}_{threading.get_ident()}"
    out_tmpl = str(DOWNLOAD_DIR / f"{tmp_id}.%(ext)s")
    is_audio = (ext == "mp3")

    if is_audio:
        opts = {
            "format":    "bestaudio/best",
            "outtmpl":   out_tmpl,
            "quiet":     True,
            "no_warnings": True,
            "noplaylist": True,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
    else:
        fmt = format_id if "+" in format_id else f"{format_id}+bestaudio/best"
        opts = {
            "format":              fmt,
            "outtmpl":             out_tmpl,
            "quiet":               True,
            "no_warnings":         True,
            "noplaylist":          True,
            "merge_output_format": "mp4",
            "postprocessors": [{
                "key": "FFmpegVideoConvertor",
                "preferedformat": "mp4",
            }],
        }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as e:
        return jsonify({"error": f"Download failed: {str(e)[:200]}"}), 422
    except Exception:
        log.error(traceback.format_exc())
        return jsonify({"error": "Server error during download."}), 500

    candidates = list(DOWNLOAD_DIR.glob(f"{tmp_id}.*"))
    if not candidates:
        return jsonify({"error": "Output file not found on server."}), 500

    out_file  = candidates[0]
    out_ext   = "mp3" if is_audio else "mp4"
    fname     = f"{safe_filename(info.get('title','video'))}_{label}.{out_ext}"
    mime      = "audio/mpeg" if is_audio else "video/mp4"
    file_size = out_file.stat().st_size

    def stream_and_delete():
        try:
            with open(out_file, "rb") as f:
                while chunk := f.read(65536):
                    yield chunk
        finally:
            try: out_file.unlink()
            except Exception: pass

    headers = {
        "Content-Disposition": f'attachment; filename="{fname}"',
        "Content-Type":        mime,
        "Content-Length":      str(file_size),
        "X-Filename":          fname,
    }
    return Response(stream_with_context(stream_and_delete()), headers=headers, mimetype=mime)

# ── Run ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n{'='*52}")
    print(f"  🎬  Link2Video server starting…")
    print(f"  👉  Open: http://localhost:{PORT}")
    print(f"{'='*52}\n")
    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)
