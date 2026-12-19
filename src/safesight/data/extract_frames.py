"""Trích khung hình từ video tự quay để gán nhãn làm tập test.

- Lấy 1 khung mỗi `--every` giây; tên file `<video_id>_<mili giây>.jpg` để biết khung thuộc video nào
  (check_split.py dùng tên này để chống rò rỉ giữa các tập).
- Ảnh ghi bằng OpenCV chỉ chứa dữ liệu điểm ảnh: không mang EXIF/GPS của điện thoại.
- Ghi `manifest.csv` (video_id, timestamp_s, file) trong thư mục đầu ra.

    python -m src.safesight.data.extract_frames data/raw/own-videos --every 2 --out data/own-test/images
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

import cv2

VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}
FRAME_NAME = re.compile(r"^(?P<video>.+)_(?P<ms>\d{7,})$")


def video_id_of(path: str | Path) -> str | None:
    """`v01_0002000.jpg` → `v01`; None nếu tên file không theo quy ước khung trích từ video."""
    m = FRAME_NAME.match(Path(path).stem)
    return m.group("video") if m else None


def list_videos(src: Path) -> list[Path]:
    if src.is_file():
        return [src]
    return sorted(p for p in src.rglob("*") if p.suffix.lower() in VIDEO_EXTS)


def extract_video(video: Path, out_dir: Path, every: float, max_frames: int | None = None) -> list[tuple[str, float, str]]:
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được video: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, round(every * fps))
    vid = re.sub(r"[^\w-]", "-", video.stem)
    rows, index = [], 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if index % step == 0:
                t = index / fps
                name = f"{vid}_{round(t * 1000):07d}.jpg"
                cv2.imwrite(str(out_dir / name), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                rows.append((vid, round(t, 3), name))
                if max_frames and len(rows) >= max_frames:
                    break
            index += 1
    finally:
        cap.release()
    return rows


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Trích khung hình từ video")
    ap.add_argument("src", help="File video hoặc thư mục chứa video")
    ap.add_argument("--every", type=float, default=2.0, help="Khoảng cách giữa hai khung (giây)")
    ap.add_argument("--max-per-video", type=int, default=None)
    ap.add_argument("--out", required=True, help="Thư mục ghi ảnh")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    videos = list_videos(Path(args.src))
    if not videos:
        raise SystemExit(f"Không tìm thấy video trong {args.src}")

    rows = []
    for v in videos:
        got = extract_video(v, out, args.every, args.max_per_video)
        print(f"{v.name}: {len(got)} khung")
        rows += got
    with open(out / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video_id", "timestamp_s", "file"])
        w.writerows(rows)
    print(f"Tổng {len(rows)} khung từ {len(videos)} video → {out}")


if __name__ == "__main__":
    main()
