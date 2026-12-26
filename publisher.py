"""YouTube -> Facebook Page auto publisher (MONER BHOY + Ungrow Gamer).

Each channel has its own page, token and state file, so videos never cross over.
"""
import datetime as dt
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
import yt_dlp

# (name, secret prefix, state file)
CHANNELS = [
    ("MONER BHOY", "", "json/posted.json"),
    ("Ungrow Gamer", "GAME_", "json/posted_game.json"),
]
GRAPH_VERSION = os.environ.get("FB_GRAPH_VERSION", "v21.0")
MAX_AGE_HOURS = int(os.environ.get("MAX_AGE_HOURS", "72"))
# YouTube makes the small copies first. Wait for the 1080p copy, but never longer than this.
HD_WAIT_HOURS = float(os.environ.get("HD_WAIT_HOURS", "2"))

WORK = Path("work")
CHUNK = 20 * 1024 * 1024

NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}


def fetch_from_api(channel_id, key):
    """Latest uploads through the official YouTube Data API."""
    r = requests.get(
        "https://www.googleapis.com/youtube/v3/playlistItems",
        params={"part": "contentDetails", "maxResults": 15,
                "playlistId": "UU" + channel_id[2:]},  # the channel's uploads list
        headers={"X-goog-api-key": key}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"YouTube API {r.status_code}: {r.text[:300]}")
    videos = [
        {"id": i["contentDetails"]["videoId"],
         "published": dt.datetime.fromisoformat(i["contentDetails"]["videoPublishedAt"])}
        for i in r.json()["items"]
        if "videoPublishedAt" in i["contentDetails"]  # not set for private videos
    ]
    videos.sort(key=lambda v: v["published"])  # oldest first
    return videos


def fetch_feed(channel_id):
    key = os.environ.get("YT_API_KEY", "").strip()
    if key:
        return fetch_from_api(channel_id, key)
    url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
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


def load_state(state):
    return json.loads(state.read_text())["ids"] if state.exists() else None


def save_state(state, ids):
    state.parent.mkdir(exist_ok=True)
    state.write_text(json.dumps({"ids": ids[-200:]}, indent=2))


def git(*args):
    who = ["-c", "user.name=ghost-publisher[bot]", "-c", "user.email=actions@users.noreply.github.com"]
    subprocess.run(["git", *who, *args], check=True, timeout=120)


def commit_and_push(state, message):
    git("add", str(state))
    git("commit", "-q", "-m", message)
    try:
        git("push", "-q")
    except Exception:
        git("reset", "-q", "HEAD~1")
        raise


def claim(state, video_id):
    """Write the ID to GitHub BEFORE uploading, so no other run can upload it too.

    Returns False if it is already listed. Raises if it cannot be saved (then nothing is uploaded).
    """
    git("pull", "-q", "--rebase", "--autostash")
    ids = load_state(state)
    if video_id in ids:
        return False
    save_state(state, ids + [video_id])
    try:
        commit_and_push(state, f"claim {video_id}")
    except Exception:
        save_state(state, ids)
        raise
    return True


def release(state, video_id):
    """The upload surely did not happen: remove the ID so a later run tries again."""
    git("pull", "-q", "--rebase", "--autostash")
    save_state(state, [i for i in load_state(state) if i != video_id])
    commit_and_push(state, f"release {video_id}")


class MaybePublished(RuntimeError):
    """The last step failed, so Facebook may or may not have the video."""


def best_quality(info):
    """Short side of the sharpest copy YouTube has now (1080 = full HD, also for upright videos)."""
    sides = [min(f["width"], f["height"]) for f in info.get("formats") or []
             if f.get("width") and f.get("height") and f.get("vcodec") not in (None, "none")]
    return max(sides, default=0)


def download(video_id, age_h):
    """Returns (path, title, description), or a text that says why it must wait."""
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
    url = f"https://www.youtube.com/watch?v={video_id}"
    with yt_dlp.YoutubeDL({**opts, "ignore_no_formats_error": True}) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("live_status") in ("is_live", "is_upcoming", "post_live"):
        return "live or upcoming"  # try again after the stream has finished
    quality = best_quality(info)
    if quality < 1080 and age_h < HD_WAIT_HOURS:
        return f"HD copy not ready yet (best is {quality}p)"
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
    print(f"  quality: {info.get('width')}x{info.get('height')} {info.get('vcodec')}")
    return WORK / f"{video_id}.mp4", info["title"], info.get("description") or ""


def get_thumbnail(video_id):
    for name in ("maxresdefault", "hqdefault"):
        r = requests.get(f"https://i.ytimg.com/vi/{video_id}/{name}.jpg", timeout=30)
        if r.status_code == 200 and len(r.content) > 2000:
            p = WORK / f"{video_id}.jpg"
            p.write_bytes(r.content)
            return p
    return None


def check_token(page_id, token):
    """Stop unless the token really belongs to this page."""
    r = requests.get(f"https://graph.facebook.com/{GRAPH_VERSION}/me",
                     params={"fields": "id,name"},
                     headers={"Authorization": f"Bearer {token}"}, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"page token rejected: {r.text[:300]}")
    if r.json().get("id") != page_id:
        raise RuntimeError("page token does not match the page ID, nothing uploaded")


def fb_post(url, data=None, files=None, tries=3):
    for i in range(tries):
        try:
            r = requests.post(url, data=data, files=files, timeout=600)
            if r.status_code == 200:
                return r.json()
            err = r.text
        except requests.RequestException as ex:
            err = str(ex)
        print(f"  facebook request failed (try {i + 1}): {err[:300]}")
        time.sleep(5 * (i + 1))
    raise RuntimeError("Facebook request failed")


def upload_to_facebook(page_id, token, path, title, description, thumb):
    url = f"https://graph-video.facebook.com/{GRAPH_VERSION}/{page_id}/videos"
    size = path.stat().st_size
    start = fb_post(url, {"upload_phase": "start", "file_size": size, "access_token": token})
    session = start["upload_session_id"]
    s, e = int(start["start_offset"]), int(start["end_offset"])

    with open(path, "rb") as f:
        while s != e:
            f.seek(s)
            chunk = f.read(e - s)
            res = fb_post(
                url,
                {"upload_phase": "transfer", "upload_session_id": session,
                 "start_offset": s, "access_token": token},
                files={"video_file_chunk": ("chunk", chunk)},
            )
            s, e = int(res["start_offset"]), int(res["end_offset"])
            print(f"  uploaded {s * 100 // size}%")

    data = {
        "upload_phase": "finish",
        "upload_session_id": session,
        "title": title[:255],
        "description": description,
        "access_token": token,
    }
    files = {"thumb": ("thumb.jpg", thumb.read_bytes(), "image/jpeg")} if thumb else None
    # this step publishes the video: send it once, never retry
    try:
        res = fb_post(url, data, files=files, tries=1)
    except Exception as ex:
        raise MaybePublished(str(ex)) from ex
    if not res.get("success"):
        raise MaybePublished(f"finish failed: {res}")


def run_channel(channel_id, page_id, token, state):
    """Check one channel and upload its new videos to its own page."""
    check_token(page_id, token)
    feed = fetch_feed(channel_id)
    ids = load_state(state)

    if ids is None:  # first run: don't upload old videos
        save_state(state, [v["id"] for v in feed])
        print("First run: marked existing videos as seen. Nothing uploaded.")
        return True

    now = dt.datetime.now(dt.timezone.utc)
    ok = True
    for v in feed:
        if v["id"] in ids:
            continue
        age_h = (now - v["published"]).total_seconds() / 3600
        if age_h > MAX_AGE_HOURS:
            ids.append(v["id"])
            save_state(state, ids)
            continue
        print(f"New video: {v['id']}")
        claimed = False
        try:
            result = download(v["id"], age_h)
            if isinstance(result, str):
                print(f"  {result}, will check again later")
                continue
            path, title, desc = result
            thumb = get_thumbnail(v["id"])
            claimed = claim(state, v["id"])
            ids = load_state(state)
            if not claimed:
                print("  already handled by another run, skipped")
                continue
            upload_to_facebook(page_id, token, path, title, desc, thumb)
            print(f"  done: {title}")
        except MaybePublished as ex:
            ok = False
            print(f"  FAILED at the last step: {ex}")
            print("  Will NOT upload again. Check the Facebook page for this video.")
        except Exception as ex:
            ok = False
            print(f"  FAILED: {ex}")
            if claimed:
                release(state, v["id"])
                ids = load_state(state)
        finally:
            for p in WORK.glob(f"{v['id']}.*"):
                p.unlink(missing_ok=True)
    return ok


def main():
    failed = False
    for name, prefix, state in CHANNELS:
        print(f"== {name} ==")
        keys = [prefix + k for k in ("YT_CHANNEL_ID", "FB_PAGE_ID", "FB_PAGE_TOKEN")]
        values = [os.environ.get(k, "").strip() for k in keys]
        missing = [k for k, val in zip(keys, values) if not val]
        if missing:
            print(f"  skipped, missing secrets: {', '.join(missing)}")
            # the main channel must always be configured
            failed = failed or not prefix
            continue
        try:
            if not run_channel(*values, Path(state)):
                failed = True
        except Exception as ex:  # one channel must not block the other
            failed = True
            print(f"  FAILED: {ex}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
