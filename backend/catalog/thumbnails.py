"""
Download a video's thumbnail once and keep it with our own files, like an uploaded picture.
(The video lists never send the video link, so the app must not build thumbnail addresses from it.)
"""
import io
import logging
import urllib.error
import urllib.request
from urllib.parse import parse_qs, urlparse

from django.core.files.base import ContentFile
from PIL import Image

log = logging.getLogger(__name__)


def youtube_id(link):
    """The 11-character YouTube id from a normal watch, short, embed or shorts link, else None."""
    parts = urlparse(link)
    host = (parts.hostname or "").lower()
    path = [p for p in parts.path.split("/") if p]
    candidate = None
    if host == "youtu.be" and path:
        candidate = path[0]
    elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"):
        if path and path[0] == "watch":
            candidate = (parse_qs(parts.query).get("v") or [None])[0]
        elif len(path) > 1 and path[0] in ("embed", "shorts", "live", "v"):
            candidate = path[1]
    if candidate and len(candidate) == 11 and all(c.isalnum() or c in "-_" for c in candidate):
        return candidate
    return None


def _download(vid, name):
    request = urllib.request.Request(f"https://i.ytimg.com/vi/{vid}/{name}.jpg", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return response.read()


def fetch_youtube_thumbnail(video):
    """Save a clean 16:9 thumbnail for a YouTube video that has none. Returns True if one was saved."""
    if video.thumbnail or video.provider != "youtube":
        return False
    vid = youtube_id(video.video_url)
    if not vid:
        return False
    for name in ("maxresdefault", "hqdefault"):
        try:
            raw = _download(vid, name)
            image = Image.open(io.BytesIO(raw)).convert("RGB")
        except (urllib.error.URLError, OSError, ValueError):
            continue
        if image.width < 320:
            continue
        width, height = image.size
        wanted = round(width * 9 / 16)
        if height > wanted:  # hqdefault is 4:3 with black bars above and below; cut them off
            top = (height - wanted) // 2
            image = image.crop((0, top, width, top + wanted))
        if image.width > 1280:
            image = image.resize((1280, round(image.height * 1280 / image.width)))
        out = io.BytesIO()
        image.save(out, "JPEG", quality=85, optimize=True)
        video.thumbnail.save(f"yt-{vid}.jpg", ContentFile(out.getvalue()), save=True)
        return True
    log.warning("No thumbnail could be downloaded for video %s", video.pk)
    return False
