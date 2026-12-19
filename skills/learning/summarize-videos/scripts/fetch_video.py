"""Download a YouTube video with its metadata and captions, and write a timestamped transcript.

  python fetch_video.py URL [--root video-summary] [--max-height 720] [--cookies-from-browser chrome]

Creates <root>/<slug>/ holding video.mp4, meta.json and (when captions exist) transcript.txt.
Prints OUT_DIR=<path> on success. Needs: pip install yt-dlp imageio-ffmpeg
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

from _common import ffmpeg_path, run, setup_stdio, write_blocks

LONG_VIDEO = 7200  # seconds; beyond this the token cost is high enough to confirm with the user first
CUE = re.compile(r"^(?:(\d+):)?(\d\d):(\d\d)\.(\d{3})\s+-->")


def slugify(title):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50].strip("-")
    return slug or "video"


def yt_dlp(*args):
    return [sys.executable, "-m", "yt_dlp", *args]


def parse_vtt(path):
    """Return [(seconds, text)] from a WebVTT file, dropping the repeated lines of rolling auto-captions."""
    entries, prev_lines, last = [], set(), None
    start = None
    cue_lines = []

    def flush():
        nonlocal prev_lines, last
        if start is None:
            return
        for line in cue_lines:
            if line not in prev_lines and line != last:
                entries.append((start, line))
                last = line
        prev_lines = set(cue_lines)

    for raw in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        m = CUE.match(raw.strip())
        if m:
            flush()
            h, mi, s, ms = (int(g) if g else 0 for g in m.groups())
            start, cue_lines = h * 3600 + mi * 60 + s + ms / 1000, []
        elif start is not None and raw.strip():
            text = html.unescape(re.sub(r"<[^>]+>", "", raw)).strip()
            if text:
                cue_lines.append(text)
    flush()
    return entries


def main():
    setup_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--root", default="video-summary")
    ap.add_argument("--max-height", type=int, default=720)  # 720p keeps slide text legible without huge files
    ap.add_argument("--cookies-from-browser", help="only when the user asks, for age-restricted or members-only videos")
    args = ap.parse_args()

    extra = ["--cookies-from-browser", args.cookies_from_browser] if args.cookies_from_browser else []
    probe = run(yt_dlp("--dump-single-json", "--no-playlist", "--skip-download", *extra, args.url), check=False)
    if probe.returncode != 0:
        reason = (probe.stderr.strip().splitlines() or ["unknown error"])[-1].replace("ERROR: ", "")
        sys.exit(f"Could not open this video: {reason}")
    info = json.loads(probe.stdout)
    if info.get("is_live") or info.get("live_status") in ("is_live", "is_upcoming"):
        sys.exit("This is a live or upcoming stream; there is no finished video to summarize yet.")

    out = Path(args.root) / slugify(info["title"])
    out.mkdir(parents=True, exist_ok=True)
    lang = (info.get("language") or "en").split("-")[0]

    run(yt_dlp(
        "--no-playlist", "--ffmpeg-location", ffmpeg_path(),
        "-f", f"bv*[height<={args.max_height}]+ba/b[height<={args.max_height}]/b",
        "--merge-output-format", "mp4",
        "-o", str(out / "video.%(ext)s"), *extra, args.url,
    ))

    # Captions are a separate request so a failure (YouTube rate-limits them often, or none exist) never loses the video.
    # Only the original language is requested: the auto-translated variants are what trigger most rate limits.
    for old in out.glob("video.*.vtt"):
        old.unlink()
    subs = run(yt_dlp(
        "--no-playlist", "--skip-download", "--write-subs", "--write-auto-subs",
        "--sub-langs", f"{lang},{lang}-orig", "--sub-format", "vtt",
        "-o", str(out / "video.%(ext)s"), *extra, args.url,
    ), check=False)

    video = next((p for p in out.glob("video.*") if p.suffix in (".mp4", ".mkv", ".webm")), None)
    if not video:
        sys.exit("Download finished but no video file was found.")

    transcript = out / "transcript.txt"
    transcript.unlink(missing_ok=True)
    vtts = sorted(out.glob("video.*.vtt"), key=lambda p: (".orig" in p.name, p.name))
    blocks = 0
    if vtts:
        blocks = write_blocks(parse_vtt(vtts[0]), transcript)

    meta = {
        "id": info["id"], "title": info["title"], "channel": info.get("channel") or info.get("uploader"),
        "url": info.get("webpage_url") or args.url, "duration": info.get("duration"),
        "upload_date": info.get("upload_date"), "description": (info.get("description") or "")[:2000],
        "chapters": [{"start": c["start_time"], "title": c["title"]} for c in info.get("chapters") or []],
        "video": video.name, "transcript": transcript.name if blocks else None,
    }
    (out / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"OUT_DIR={out.as_posix()}")
    print(f"title: {meta['title']}")
    print(f"channel: {meta['channel']}  duration: {meta['duration']}s  chapters: {len(meta['chapters'])}")
    print(f"video: {video.name} ({video.stat().st_size / 1e6:.0f} MB)")
    if blocks:
        print(f"transcript: {blocks} blocks")
    else:
        reason = "rate limited by YouTube" if "429" in subs.stderr else "no captions available"
        print(f"transcript: NONE ({reason}); run scripts/transcribe.py, or retry fetch_video.py in a few minutes")
    if (meta["duration"] or 0) > LONG_VIDEO:
        print("WARNING: video is over 2 hours; confirm the token cost with the user before going on.")


if __name__ == "__main__":
    main()
