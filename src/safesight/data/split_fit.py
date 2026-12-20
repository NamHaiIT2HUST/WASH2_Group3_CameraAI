"""Tách SH17-train (đã chuyển đổi) thành fit / val THEO NHIẾP ẢNH GIA để chọn mô hình v0.2 đúng miền.

Vì sao: lần huấn luyện v0.2 đầu tiên chọn mô hình trên val Construction-PPE (công trường) → early stopping giữ
epoch 1, tức là chọn mô hình ít thích nghi với nhà máy nhất. Val phải chứa cả ảnh nhà máy, và không được
dùng SH17-test (tập kiểm tra cuối) để chọn.

Không chép ảnh: ghi hai file danh sách (đường dẫn `./images/train/...` tính từ thư mục SH17 đã chuyển đổi),
Ultralytics đọc trực tiếp và tự tìm nhãn ở `labels/train`.

    python -m src.safesight.data.split_fit --sh17-raw data/raw/sh17 --sh17 data/raw/sh17-cppe --val-frac 0.12
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .convert_sh17 import load_groups, photographer_split
from .dataset_stats import list_images


def split_fit(sh17_raw: Path, sh17: Path, val_frac: float = 0.12, seed: int = 0) -> dict:
    images = {p.stem: p for p in list_images(sh17 / "images" / "train")}
    groups = load_groups(sh17_raw, sorted(images))
    fit, val = photographer_split(groups, test_frac=val_frac, seed=seed)
    for name, stems in (("fit", fit), ("val", val)):
        lines = [f"./images/train/{images[s].name}" for s in stems]
        (sh17 / f"train_{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    val_groups = {k for k, v in groups.items() if v[0] in set(val)}
    report = {"images": len(images), "photographers": len(groups), "fit": len(fit), "val": len(val),
              "val_photographers": len(val_groups), "val_frac": val_frac, "seed": seed}
    (sh17 / "train_fit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Tách SH17-train thành fit / val theo nhiếp ảnh gia")
    ap.add_argument("--sh17-raw", default="data/raw/sh17", help="SH17 gốc (cần meta-data/ để biết nhiếp ảnh gia)")
    ap.add_argument("--sh17", default="data/raw/sh17-cppe", help="SH17 đã chuyển đổi")
    ap.add_argument("--val-frac", type=float, default=0.12)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    print(json.dumps(split_fit(Path(args.sh17_raw), Path(args.sh17), args.val_frac, args.seed), indent=2))


if __name__ == "__main__":
    main()
