#!/usr/bin/env python3
"""投稿前の動画チェック: 長さ・解像度・fps・音声の有無を ffprobe で確認する。

使い方:
    python check_video.py video.mp4 [video2.mp4 ...]
    python check_video.py --expect 1080x1920 video.mp4

ffprobe (FFmpeg 同梱) が必要。外部パッケージは不要。
"""
import argparse
import json
import subprocess
import sys


def probe(path: str) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_format", "-show_streams", path],
        capture_output=True, text=True, check=True,
    )
    return json.loads(out.stdout)


def fps_of(stream: dict) -> float:
    rate = stream.get("avg_frame_rate") or stream.get("r_frame_rate") or "0/1"
    num, _, den = rate.partition("/")
    try:
        return float(num) / float(den or 1)
    except (ValueError, ZeroDivisionError):
        return 0.0


def check(path: str, expect: str | None) -> bool:
    try:
        data = probe(path)
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        print(f"NG {path}: ffprobe で読めません ({e})")
        return False
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    duration = float(data.get("format", {}).get("duration") or 0)
    if video is None:
        print(f"NG {path}: 映像ストリームがありません")
        return False
    size = f"{video.get('width')}x{video.get('height')}"
    ok = True
    notes = []
    if expect and size != expect:
        ok = False
        notes.append(f"解像度が想定 {expect} と違います")
    if audio is None:
        ok = False
        notes.append("音声がありません")
    if duration <= 0:
        ok = False
        notes.append("長さが取得できません")
    mark = "OK" if ok else "NG"
    print(f"{mark} {path}: {duration:.1f}秒 {size} {fps_of(video):.2f}fps "
          f"映像={video.get('codec_name')} 音声={audio.get('codec_name') if audio else 'なし'}"
          + (f" / {'; '.join(notes)}" if notes else ""))
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description="投稿前の動画チェック")
    ap.add_argument("videos", nargs="+")
    ap.add_argument("--expect", help="想定解像度 例: 1080x1920")
    args = ap.parse_args()
    results = [check(v, args.expect) for v in args.videos]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
