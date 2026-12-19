"""Transcribe a video's audio locally when it has no captions.

  python transcribe.py video-summary/<slug> [--model base]

Writes transcript.txt in the folder and updates meta.json. Needs: pip install faster-whisper imageio-ffmpeg
The first run downloads the model (base is about 150 MB); a 30-minute video takes a few minutes on a CPU.
"""
import argparse
import json
import sys
from pathlib import Path

from _common import ffmpeg_path, setup_stdio, write_blocks


def main():
    setup_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--model", default="base")  # base is the smallest model that stays accurate on clear speech
    args = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper is not installed. Run: pip install faster-whisper")

    folder = Path(args.folder)
    video = next((p for p in folder.glob("video.*") if p.suffix in (".mp4", ".mkv", ".webm")), None)
    if not video:
        sys.exit(f"No video file in {folder}. Run fetch_video.py first.")

    # faster-whisper decodes audio with PyAV, but pointing PATH at our ffmpeg keeps behavior the same everywhere.
    import os
    os.environ["PATH"] = str(Path(ffmpeg_path()).parent) + os.pathsep + os.environ["PATH"]

    model = WhisperModel(args.model, compute_type="int8")
    segments, info = model.transcribe(str(video), vad_filter=True)
    entries = [(seg.start, seg.text.strip()) for seg in segments if seg.text.strip()]

    transcript = folder / "transcript.txt"
    blocks = write_blocks(entries, transcript) if entries else 0
    meta_path = folder / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["transcript"] = transcript.name if blocks else None
        meta["transcript_source"] = f"whisper-{args.model} ({info.language})"
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"transcript: {blocks} blocks, language {info.language}" if blocks else "No speech detected.")


if __name__ == "__main__":
    main()
