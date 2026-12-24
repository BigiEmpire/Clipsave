import tempfile, shutil
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, render_template, request, send_file
import yt_dlp
import imageio_ffmpeg

app = Flask(__name__, template_folder=".")

SITES = ("tiktok.com", "youtube.com", "youtu.be", "linkedin.com", "tumblr.com", "bsky.app",
         "likee.video", "twitch.tv", "vimeo.com", "dailymotion.com", "dai.ly", "bilibili.com", "b23.tv")

def is_supported(url):
    p = urlparse(url)
    host = (p.hostname or "").lower()
    return p.scheme == "https" and any(host == s or host.endswith("." + s) for s in SITES)

@app.get("/")
def home():
    return render_template("index.html")

@app.post("/download")
def download():
    url = request.form.get("url", "").strip()
    if not is_supported(url):
        return render_template("index.html", error="Paste a link that starts with https:// and comes from a supported site.", url=url), 400
    folder = Path(tempfile.mkdtemp())
    opts = {"outtmpl": str(folder / "%(id)s.%(ext)s"), "format": "bv*+ba/b", "format_sort": ["res:720"],
            "merge_output_format": "mp4", "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
            "playlist_items": "1", "match_filter": yt_dlp.utils.match_filter_func("!is_live"),
            "noplaylist": True, "quiet": True, "max_filesize": 200 * 1024 * 1024}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        video = max(folder.iterdir(), key=lambda f: f.stat().st_size)
        response = send_file(video, as_attachment=True)
    except Exception:
        app.logger.exception("Download failed")
        shutil.rmtree(folder, ignore_errors=True)
        return render_template("index.html", error="That video couldn't be downloaded. Check that it's public, then try again.", url=url), 502
    response.call_on_close(lambda: shutil.rmtree(folder, ignore_errors=True))
    return response

if __name__ == "__main__":
    app.run()
