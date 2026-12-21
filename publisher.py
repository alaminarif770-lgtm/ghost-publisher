"""YouTube -> Facebook Page auto publisher (MONER BHOY)."""
import datetime as dt
import json
import os
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
import yt_dlp

CHANNEL_ID = os.environ["YT_CHANNEL_ID"]
PAGE_ID = os.environ["FB_PAGE_ID"]
PAGE_TOKEN = os.environ["FB_PAGE_TOKEN"]
GRAPH_VERSION = os.environ.get("FB_GRAPH_VERSION", "v21.0")
MAX_AGE_HOURS = int(os.environ.get("MAX_AGE_HOURS", "72"))

STATE = Path("posted.json")
WORK = Path("work")
CHUNK = 20 * 1024 * 1024
GRAPH = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{PAGE_ID}/videos"

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}


def fetch_feed():
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    videos = []
    for e in root.findall("a:entry", NS):
        videos.append({
            "id": e.find("yt:videoId", NS).text,
            "published": dt.datetime.fromisoformat(e.find("a:published", NS).text),
        })
    videos.sort(key=lambda v: v["published"])  # oldest first
    return videos


def load_state():
    return json.loads(STATE.read_text())["ids"] if STATE.exists() else None


def save_state(ids):
    STATE.write_text(json.dumps({"ids": ids[-200:]}, indent=2))


def download(video_id):
    WORK.mkdir(exist_ok=True)
    opts = {
        "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "merge_output_format": "mp4",
        "outtmpl": str(WORK / f"{video_id}.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }
    if Path("cookies.txt").exists():
        opts["cookiefile"] = "cookies.txt"
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=True)
    return WORK / f"{video_id}.mp4", info["title"], info.get("description") or ""


def get_thumbnail(video_id):
    for name in ("maxresdefault", "hqdefault"):
        r = requests.get(f"https://i.ytimg.com/vi/{video_id}/{name}.jpg", timeout=30)
        if r.status_code == 200 and len(r.content) > 2000:
            p = WORK / f"{video_id}.jpg"
            p.write_bytes(r.content)
            return p
    return None


def fb_post(data=None, files=None, tries=3):
    for i in range(tries):
        try:
            r = requests.post(GRAPH, data=data, files=files, timeout=600)
            if r.status_code == 200:
                return r.json()
            err = r.text
        except requests.RequestException as ex:
            err = str(ex)
        print(f"  facebook request failed (try {i + 1}): {err[:300]}")
        time.sleep(5 * (i + 1))
    raise RuntimeError("Facebook request failed")


def upload_to_facebook(path, title, description, thumb):
    size = path.stat().st_size
    start = fb_post({"upload_phase": "start", "file_size": size, "access_token": PAGE_TOKEN})
    session = start["upload_session_id"]
    s, e = int(start["start_offset"]), int(start["end_offset"])

    with open(path, "rb") as f:
        while s != e:
            f.seek(s)
            chunk = f.read(e - s)
            res = fb_post(
                {"upload_phase": "transfer", "upload_session_id": session,
                 "start_offset": s, "access_token": PAGE_TOKEN},
                files={"video_file_chunk": ("chunk", chunk)},
            )
            s, e = int(res["start_offset"]), int(res["end_offset"])
            print(f"  uploaded {s * 100 // size}%")

    data = {
        "upload_phase": "finish",
        "upload_session_id": session,
        "title": title[:255],
        "description": description,
        "access_token": PAGE_TOKEN,
    }
    files = {"thumb": ("thumb.jpg", thumb.read_bytes(), "image/jpeg")} if thumb else None
    res = fb_post(data, files=files)
    if not res.get("success"):
        raise RuntimeError(f"finish failed: {res}")


def main():
    feed = fetch_feed()
    ids = load_state()

    if ids is None:  # first run: don't upload old videos
        save_state([v["id"] for v in feed])
        print("First run: marked existing videos as seen. Nothing uploaded.")
        return

    now = dt.datetime.now(dt.timezone.utc)
    failed = False
    for v in feed:
        if v["id"] in ids:
            continue
        age_h = (now - v["published"]).total_seconds() / 3600
        if age_h > MAX_AGE_HOURS:
            ids.append(v["id"])
            save_state(ids)
            continue
        print(f"New video: {v['id']}")
        try:
            path, title, desc = download(v["id"])
            thumb = get_thumbnail(v["id"])
            upload_to_facebook(path, title, desc, thumb)
            ids.append(v["id"])
            save_state(ids)
            print(f"  done: {title}")
        except Exception as ex:
            failed = True
            print(f"  FAILED: {ex}")
        finally:
            for p in WORK.glob(f"{v['id']}.*"):
                p.unlink(missing_ok=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
