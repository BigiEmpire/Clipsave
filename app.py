import tempfile, shutil
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, render_template, request, send_file
import yt_dlp

app = Flask(__name__, template_folder=".")

def is_tiktok(url):
    p = urlparse(url)
    host = (p.hostname or "").lower()
    return p.scheme == "https" and (host == "tiktok.com" or host.endswith(".tiktok.com"))

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/download")
def download():
    url = request.form.get("url", "").strip()
    if not is_tiktok(url):
        return render_template("index.html", error="Paste a link that starts with https:// and points to tiktok.com.", url=url), 400
    folder = Path(tempfile.mkdtemp())
    opts = {"outtmpl": str(folder / "%(id)s.%(ext)s"), "format": "best[ext=mp4]/best",
            "noplaylist": True, "quiet": True, "max_filesize": 200 * 1024 * 1024}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        video = next(folder.iterdir())
        response = send_file(video, as_attachment=True)
    except Exception:
        app.logger.exception("Download failed")
        shutil.rmtree(folder, ignore_errors=True)
        return render_template("index.html", error="That video couldn't be downloaded. Check that it's public, then try again.", url=url), 502
    response.call_on_close(lambda: shutil.rmtree(folder, ignore_errors=True))
    return response

if __name__ == "__main__":
    app.run()
