"""Pick representative frames from a video and tile them into labeled contact sheets.

  python extract_frames.py video-summary/<slug>              # frames + sheets (about 60 frames, 2x2 per sheet)
  python extract_frames.py video-summary/<slug> --detail     # denser sampling: up to 120 frames
  python extract_frames.py video-summary/<slug> --at 12:34 --at 1:02:05   # full-size frames to read small text

Writes frames/, sheets/ and frames.json into the folder. Needs: pip install pillow imageio-ffmpeg
"""
import argparse
import json
import re
import sys
from pathlib import Path

from _common import ffmpeg_path, fmt_time, parse_time, run, setup_stdio

SCENE_SCALE = 320      # scene detection runs on a 320px-wide copy; it is much faster and just as accurate for cuts
SCENE_OFFSET = 1.0     # sample 1s after a detected cut so fades and transitions have settled
FIRST_FRAME = 1.0      # frame 0 is usually black


def duration_of(folder, video):
    meta = folder / "meta.json"
    if meta.exists():
        d = json.loads(meta.read_text(encoding="utf-8")).get("duration")
        if d:
            return float(d)
    err = run([ffmpeg_path(), "-i", str(video)], check=False).stderr
    m = re.search(r"Duration:\s*(\d+):(\d\d):(\d\d\.\d+)", err)
    if not m:
        sys.exit("Could not read the video duration.")
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def scene_times(video, threshold):
    """Timestamps (seconds) where the picture changes sharply."""
    vf = f"scale={SCENE_SCALE}:-2,select='gt(scene,{threshold})',showinfo"
    err = run([ffmpeg_path(), "-i", str(video), "-an", "-vf", vf, "-f", "null", "-"], check=False).stderr
    return [float(t) for t in re.findall(r"pts_time:([\d.]+)", err)]


def choose_times(duration, scenes, chapters, min_gap, max_gap, max_frames):
    """Scene cuts and chapter starts, plus evenly spaced fillers wherever a gap exceeds max_gap."""
    last = max(duration - 1.0, 0.0)
    wanted = [FIRST_FRAME] + [t + SCENE_OFFSET for t in scenes] + [c + SCENE_OFFSET for c in chapters]
    times = sorted({round(min(t, last), 1) for t in wanted})

    kept = []
    for t in times:  # enforce the minimum gap, earliest first
        if not kept or t - kept[-1] >= min_gap:
            kept.append(t)

    filled = []
    for a, b in zip(kept, kept[1:] + [last]):
        filled.append(a)
        n = int((b - a) // max_gap)  # fillers needed so no gap stays longer than max_gap
        if n:
            step = (b - a) / (n + 1)
            filled += [round(a + step * i, 1) for i in range(1, n + 1)]
    if len(filled) > max_frames:  # too many: thin evenly, always keeping the first and last
        idx = {round(i * (len(filled) - 1) / (max_frames - 1)) for i in range(max_frames)}
        filled = [t for i, t in enumerate(filled) if i in idx]
    return filled


def grab(video, t, width, out):
    box = f"scale=w={width}:h={width * 9 // 16}:force_original_aspect_ratio=decrease"
    run([ffmpeg_path(), "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(video),
         "-frames:v", "1", "-vf", box, "-q:v", "3", "-y", str(out)])


def make_sheets(frames, folder, cols, rows, width):
    from PIL import Image, ImageDraw, ImageFont
    cell_w, cell_h = width, width * 9 // 16
    try:
        font = ImageFont.load_default(size=22)
    except TypeError:  # Pillow older than 10.1 has a fixed-size default font
        font = ImageFont.load_default()
    sheets_dir = folder / "sheets"
    sheets_dir.mkdir(exist_ok=True)
    per = cols * rows
    for s in range(0, len(frames), per):
        chunk = frames[s:s + per]
        sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "black")
        draw = ImageDraw.Draw(sheet)
        name = f"sheet_{s // per + 1:02d}.jpg"
        for i, fr in enumerate(chunk):
            img = Image.open(folder / fr["frame"])
            x, y = (i % cols) * cell_w, (i // cols) * cell_h
            sheet.paste(img, (x + (cell_w - img.width) // 2, y + (cell_h - img.height) // 2))
            label = fmt_time(fr["seconds"])
            draw.rectangle([x, y, x + 12 + 13 * len(label), y + 30], fill="black")
            draw.text((x + 6, y + 3), label, fill="yellow", font=font)
            fr["sheet"], fr["position"] = f"sheets/{name}", i + 1
        sheet.save(sheets_dir / name, quality=85)


def main():
    setup_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", help="the folder fetch_video.py created")
    ap.add_argument("--detail", action="store_true", help="denser sampling: up to 120 frames, at most 15s apart")
    ap.add_argument("--max-frames", type=int)
    ap.add_argument("--min-gap", type=float, default=10)   # seconds; closer cuts add little the next frame won't show
    ap.add_argument("--max-gap", type=float)               # seconds; longest stretch allowed without a frame
    ap.add_argument("--scene", type=float, default=0.3)    # ffmpeg scene score; 0.3 catches slide changes and cuts
    ap.add_argument("--width", type=int, default=768)      # 768px keeps a frame near 450 tokens
    ap.add_argument("--at", action="append", default=[], help="full-size frame at this time (m:ss); repeatable")
    args = ap.parse_args()

    folder = Path(args.folder)
    video = next((p for p in folder.glob("video.*") if p.suffix in (".mp4", ".mkv", ".webm")), None)
    if not video:
        sys.exit(f"No video file in {folder}. Run fetch_video.py first.")

    if args.at:  # zoom mode: read small on-screen text
        for ts in args.at:
            t = parse_time(ts)
            out = folder / f"zoom_{int(t):05d}.jpg"
            grab(video, t, 1280, out)
            print(out.as_posix())
        return

    max_frames = args.max_frames or (120 if args.detail else 60)
    max_gap = args.max_gap or (15 if args.detail else 60)
    duration = duration_of(folder, video)
    meta = folder / "meta.json"
    chapters = [c["start"] for c in json.loads(meta.read_text(encoding="utf-8")).get("chapters", [])] if meta.exists() else []

    times = choose_times(duration, scene_times(video, args.scene), chapters, args.min_gap, max_gap, max_frames)
    frames_dir = folder / "frames"
    frames_dir.mkdir(exist_ok=True)
    for old in frames_dir.glob("*.jpg"):
        old.unlink()
    frames = []
    for t in times:
        rel = f"frames/frame_{round(t):05d}.jpg"  # rounded like the sheet label, so a tile at 3:15 is frame_00195.jpg
        grab(video, t, args.width, folder / rel)
        frames.append({"seconds": t, "time": fmt_time(t), "frame": rel})
    make_sheets(frames, folder, 2, 2, args.width)
    (folder / "frames.json").write_text(json.dumps(frames, indent=2), encoding="utf-8")

    print(f"{len(frames)} frames over {fmt_time(duration)} (longest gap {max_gap:g}s)")
    sheets = {}
    for fr in frames:
        sheets.setdefault(fr["sheet"], []).append(fr["time"])
    for sheet, ts in sheets.items():
        print(f"{sheet}: {', '.join(ts)}  (left to right, top to bottom)")


if __name__ == "__main__":
    main()
