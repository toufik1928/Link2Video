# 🎬 Link2Video — Free Social Media Video Downloader

Download videos from YouTube, Instagram, TikTok, Twitter/X, Facebook,
Pinterest, Vimeo, Reddit and 1000+ other platforms.

**Stack:** Flask · yt-dlp · Gunicorn · FFmpeg · HTML/CSS/JS

---

## 📁 Project Structure

```
link2video/
├── app.py              ← Flask backend (API + server)
├── requirements.txt    ← Python dependencies
├── Procfile            ← For Railway / Render / Heroku
├── railway.json        ← Railway deployment config
├── nixpacks.toml       ← Railway build config (installs ffmpeg)
├── render.yaml         ← Render deployment config
├── .gitignore
├── downloads/          ← Temp folder (auto-created, auto-cleaned)
└── templates/
    └── index.html      ← Full responsive frontend
```

---

## ⚡ Run Locally (3 steps)

### 1. Install Python packages
```bash
pip install flask yt-dlp gunicorn
```

### 2. Install FFmpeg
| OS      | Command                             |
|---------|-------------------------------------|
| Windows | `winget install ffmpeg`             |
| macOS   | `brew install ffmpeg`               |
| Ubuntu  | `sudo apt install ffmpeg`           |
| Fedora  | `sudo dnf install ffmpeg`           |

### 3. Start the server
```bash
python app.py
```
Open **http://localhost:5000** ✅

---

## 🚀 Deploy Free on Railway (Recommended)

Railway auto-installs Python + FFmpeg via `nixpacks.toml`. No extra config needed.

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/link2video.git
   git push -u origin main
   ```

2. **Deploy on Railway**
   - Go to [railway.app](https://railway.app) → Sign up free
   - Click **New Project** → **Deploy from GitHub repo**
   - Select your `link2video` repo
   - Railway auto-detects everything and deploys
   - Your live URL: `https://link2video-xxxx.up.railway.app`

3. **Done!** No env variables needed — it just works.

**Free tier:** 500 hours/month — plenty for personal/small public use.

---

## 🌐 Deploy Free on Render

1. Push to GitHub (same as above)
2. Go to [render.com](https://render.com) → New → **Web Service**
3. Connect your GitHub repo
4. Render reads `render.yaml` automatically
5. Click **Deploy** → Live URL in ~3 minutes

**Note:** Free tier sleeps after 15 min of inactivity (wakes in ~30 seconds on first request).

---

## 💸 Deploy on VPS ($5/month — Best for Public Use)

DigitalOcean / Hetzner / Linode — best for real traffic.

```bash
# On your VPS (Ubuntu 22.04)
sudo apt update && sudo apt install -y python3-pip ffmpeg nginx

git clone https://github.com/YOUR_USERNAME/link2video.git
cd link2video
pip install -r requirements.txt

# Run with gunicorn (background)
gunicorn app:app --bind 0.0.0.0:5000 --workers 4 --timeout 120 --daemon

# Optional: Nginx reverse proxy
sudo nano /etc/nginx/sites-available/link2video
```

Nginx config:
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    client_max_body_size 0;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
}
```

---

## 💰 Adding Real Google AdSense Ads

1. Sign up at [adsense.google.com](https://adsense.google.com)
2. Add your site and get approved (~1–3 days)
3. In `templates/index.html`, find the two comments that say:
   ```
   REPLACE THIS COMMENT WITH YOUR GOOGLE ADSENSE CODE
   ```
4. Replace each comment block with your AdSense `<ins>` tag

The **bottom banner ad** shows automatically when a user pastes a link,
with a 5-second countdown before they can skip — this maximizes ad views.

---

## 🌐 API Reference

### `POST /api/info`
```json
// Request
{ "url": "https://youtube.com/watch?v=..." }

// Response
{
  "title": "Video Title",
  "channel": "Channel Name",
  "thumbnail": "https://...",
  "duration": "3:32",
  "views": "1.2B",
  "platform": "YouTube",
  "url": "https://...",
  "formats": {
    "video": [{ "format_id": "137", "label": "1080p", "ext": "mp4", ... }],
    "audio": [{ "format_id": "140", "label": "128 kbps", "ext": "mp3", ... }]
  }
}
```

### `POST /api/download`
```json
// Request
{ "url": "...", "format_id": "137", "ext": "mp4", "label": "1080p" }
// Response: binary file stream
```

### `GET /health`
```json
{ "status": "ok", "service": "link2video" }
```

---

## 🛠 Troubleshooting

| Problem | Fix |
|---------|-----|
| `yt-dlp not found` | `pip install yt-dlp` |
| `ffmpeg not found` | Install ffmpeg (see step 2 above) |
| Video won't download | Update yt-dlp: `pip install -U yt-dlp` |
| Instagram fails | May need cookies: see [yt-dlp cookie docs](https://github.com/yt-dlp/yt-dlp#cookies) |
| Port 5000 in use | Set `PORT=8080` env variable |
| Railway deploy fails | Check build logs; ensure `nixpacks.toml` is committed |

---

## ⚠️ Legal

For personal use only. Respect copyright and each platform's ToS.
