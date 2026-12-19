"""Kiểm tra rò rỉ dữ liệu giữa các tập (train / val / test).

Báo lỗi khi giữa hai thư mục ảnh bất kỳ có:
  1. ảnh trùng y hệt (cùng nội dung file),
  2. ảnh gần trùng (difference hash 16×16 = 256 bit, lệch ≤ `--max-distance` bit), ví dụ hai khung liền nhau
     của một video. Hash dựa trên chênh lệch sáng giữa các điểm ảnh kề nhau nên không nhầm hai cảnh khác nhau
     chỉ vì cùng bố cục (trời xám phía trên, đất phía dưới),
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
    dhash: np.ndarray  # 32 byte = 256 bit
    video_id: str | None


def difference_hash(path: Path, size: int = 16) -> np.ndarray:
    """Bit = 1 khi điểm ảnh sáng hơn điểm bên phải nó, trên ảnh xám thu nhỏ (size+1)×size."""
    with Image.open(path) as im:
        px = np.asarray(im.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS), dtype=np.int16)
    return np.packbits((px[:, 1:] > px[:, :-1]).flatten())


def scan(folder: str | Path) -> list[ImageInfo]:
    infos = []
    for p in list_images(Path(folder)):
        infos.append(ImageInfo(p, hashlib.sha1(p.read_bytes()).hexdigest(), difference_hash(p), video_id_of(p)))
    return infos


def find_leaks(a: list[ImageInfo], b: list[ImageInfo], max_distance: int = 10) -> dict[str, list]:
    by_sha = {i.sha1: i for i in a}
    exact = [(by_sha[j.sha1].path, j.path) for j in b if j.sha1 in by_sha]
    exact_pairs = set(exact)

    near = []
    if a and b:
        ha = np.stack([i.dhash for i in a])
        for j in b:
            dist = np.unpackbits(np.bitwise_xor(ha, j.dhash), axis=1).sum(axis=1)
            for k in np.nonzero(dist <= max_distance)[0]:
                pair = (a[k].path, j.path)
                if pair not in exact_pairs:
                    near.append(pair)

    vids = sorted({i.video_id for i in a if i.video_id} & {j.video_id for j in b if j.video_id})
    return {"exact": exact, "near": near, "video": vids}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Kiểm tra rò rỉ giữa các tập ảnh")
    ap.add_argument("folders", nargs="+", help="Ít nhất hai thư mục ảnh (mỗi thư mục là một tập)")
    ap.add_argument("--max-distance", type=int, default=10, help="Số bit lệch tối đa (trên 256) để coi là gần trùng")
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
