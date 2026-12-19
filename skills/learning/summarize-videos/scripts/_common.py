"""Shared helpers for the summarize-videos scripts."""
import re
import shutil
import subprocess
import sys

BLOCK_SECONDS = 30  # transcript lines are grouped into ~30s blocks so timestamps stay useful but the file stays short


def setup_stdio():
    """Titles and captions are Unicode; the Windows console is not UTF-8 by default."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def ffmpeg_path():
    """ffmpeg on PATH, else the binary bundled with the imageio-ffmpeg package."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg not found. Run: pip install imageio-ffmpeg")


def run(cmd, check=True):
    """Run a command, capture text output, and exit with the last stderr line on failure."""
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and proc.returncode != 0:
        tail = (proc.stderr.strip().splitlines() or ["unknown error"])[-1]
        sys.exit(f"Command failed ({cmd[0]}): {tail}")
    return proc


def fmt_time(seconds):
    """83 -> '1:23'; 3725 -> '1:02:05'."""
    seconds = int(round(seconds))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def parse_time(text):
    """'12:34' or '1:02:05' or '754' -> seconds."""
    parts = [float(p) for p in text.split(":")]
    total = 0.0
    for p in parts:
        total = total * 60 + p
    return total


def write_blocks(entries, path):
    """Write [(seconds, text)] as '[m:ss] text ...' lines, one per ~30s block."""
    blocks, start, words = [], None, []
    for t, text in entries:
        if start is None:
            start = t
        elif t - start >= BLOCK_SECONDS:
            blocks.append((start, words))
            start, words = t, []
        words.append(text)
    if words:
        blocks.append((start, words))
    with open(path, "w", encoding="utf-8") as f:
        for start, words in blocks:
            text = re.sub(r"\s+", " ", " ".join(words)).strip()
            f.write(f"[{fmt_time(start)}] {text}\n")
    return len(blocks)
