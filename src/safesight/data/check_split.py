"""Kiểm tra rò rỉ dữ liệu giữa các tập (train / val / test).

Báo lỗi khi giữa hai thư mục ảnh bất kỳ có:
  1. ảnh trùng y hệt (cùng nội dung file),
  2. ảnh gần trùng (average hash 8×8 lệch ≤ `--max-distance` bit), ví dụ hai khung liền nhau của một video,
  3. khung trích từ cùng một video (theo tên `<video_id>_<mili giây>.jpg`).

Thoát với mã 1 nếu phát hiện rò rỉ, để dùng được trong script/CI.

    python -m src.safesight.data.check_split data/raw/construction-ppe/images/train \
        data/raw/construction-ppe/images/val data/own-test/images
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image

from .dataset_stats import list_images
from .extract_frames import video_id_of


@dataclass(frozen=True)
class ImageInfo:
    path: Path
    sha1: str
    ahash: int
    video_id: str | None


def average_hash(path: Path, size: int = 8) -> int:
    with Image.open(path) as im:
        px = np.asarray(im.convert("L").resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32)
    bits = (px > px.mean()).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def scan(folder: str | Path) -> list[ImageInfo]:
    infos = []
    for p in list_images(Path(folder)):
        infos.append(ImageInfo(p, hashlib.sha1(p.read_bytes()).hexdigest(), average_hash(p), video_id_of(p)))
    return infos


def find_leaks(a: list[ImageInfo], b: list[ImageInfo], max_distance: int = 2) -> dict[str, list]:
    by_sha = {i.sha1: i for i in a}
    exact = [(by_sha[j.sha1].path, j.path) for j in b if j.sha1 in by_sha]
    exact_pairs = set(exact)

    near = []
    if a and b:
        ha = np.array([i.ahash for i in a], dtype=np.uint64)
        for j in b:
            dist = np.array([bin(int(x)).count("1") for x in np.bitwise_xor(ha, np.uint64(j.ahash))])
            for k in np.nonzero(dist <= max_distance)[0]:
                pair = (a[k].path, j.path)
                if pair not in exact_pairs:
                    near.append(pair)

    vids = sorted({i.video_id for i in a if i.video_id} & {j.video_id for j in b if j.video_id})
    return {"exact": exact, "near": near, "video": vids}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm tra rò rỉ giữa các tập ảnh")
    ap.add_argument("folders", nargs="+", help="Ít nhất hai thư mục ảnh (mỗi thư mục là một tập)")
    ap.add_argument("--max-distance", type=int, default=2, help="Ngưỡng lệch bit của average hash để coi là gần trùng")
    args = ap.parse_args(argv)
    if len(args.folders) < 2:
        ap.error("cần ít nhất hai thư mục")

    scanned = {f: scan(f) for f in args.folders}
    for f, infos in scanned.items():
        print(f"{f}: {len(infos)} ảnh")

    leaked = False
    for fa, fb in combinations(args.folders, 2):
        leaks = find_leaks(scanned[fa], scanned[fb], args.max_distance)
        n = sum(len(v) for v in leaks.values())
        status = "OK" if n == 0 else f"PHÁT HIỆN {n} vấn đề"
        print(f"\n[{fa}] ↔ [{fb}]: {status}")
        for pa, pb in leaks["exact"][:10]:
            print(f"  trùng y hệt : {pa}  ==  {pb}")
        for pa, pb in leaks["near"][:10]:
            print(f"  gần trùng   : {pa}  ~  {pb}")
        if leaks["video"]:
            print(f"  cùng video  : {', '.join(leaks['video'])}")
        leaked |= n > 0
    return 1 if leaked else 0


if __name__ == "__main__":
    sys.exit(main())
