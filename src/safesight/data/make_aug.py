"""Tạo bản sao đã biến đổi của ảnh huấn luyện cho v0.3 (issue #47 – mô hình sụp ở ảnh độ phân giải thấp + nén).

Vì sao (docs/robustness.md mục 1): ở 480 px + JPEG 30, mAP giảm 26,5%; ở 320 px + JPEG 15, detector chỉ tìm thấy
17% số người. Ultralytics không có sẵn tăng cường kiểu nén JPEG / độ phân giải thấp, nên tạo bản sao ngoài:
  - chọn ổn định ~`--fraction` ảnh của tập TRAIN (theo hash tên file, không bao giờ lấy val / test);
  - mỗi ảnh một biến đổi ngẫu nhiên trong 4 họ của bộ test A6, mức LIÊN TỤC (không trùng 3 mức cố định của bộ test),
    seed riêng ("train-aug") nên không trùng ảnh / tham số với bộ test;
  - nhãn giữ nguyên (biến đổi không đổi hình học).
Lưu ý khi báo cáo: bộ test A6 cùng HỌ biến đổi → đo thêm một điều kiện chưa thấy khi huấn luyện (`robustness.py`
điều kiện `fog`) để kiểm tra tổng quát hóa.

    python -m src.safesight.data.make_aug --data configs/data/cppe-sh17.yaml --out data/raw/aug-v03 --fraction 0.5
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

FAMILIES = ("low_res_jpeg", "noise", "motion_blur", "low_light")


def _u(seed_key: str) -> float:
    return int(hashlib.md5(seed_key.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF


def corrupt_continuous(img: np.ndarray, family: str, level: float, rng: np.random.Generator) -> np.ndarray:
    """level ∈ [0, 1]: 0 ≈ nhẹ hơn mức 1 của bộ test, 1 ≈ mức 3. Tham số nội suy liên tục."""
    level = float(np.clip(level, 0, 1))
    lerp = lambda a, b: a + (b - a) * level
    if family == "low_res_jpeg":
        h, w = img.shape[:2]
        side = lerp(720, 240)
        f = min(1.0, side / max(h, w))
        small = cv2.resize(img, (max(1, round(w * f)), max(1, round(h * f))), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, int(round(lerp(60, 8)))])
        return cv2.resize(cv2.imdecode(buf, cv2.IMREAD_COLOR), (w, h), interpolation=cv2.INTER_LINEAR)
    if family == "noise":
        out = np.clip(img.astype(np.float32) + rng.normal(0, lerp(5, 35), img.shape), 0, 255).astype(np.uint8)
        if level > 0.8:
            m = rng.random(img.shape[:2])
            out[m < 0.005], out[m > 0.995] = 0, 255
        return out
    if family == "motion_blur":
        k = max(3, int(round(lerp(3, 25))) | 1)
        kernel = np.zeros((k, k), np.float32)
        kernel[k // 2, :] = 1.0
        rot = cv2.getRotationMatrix2D((k / 2 - 0.5, k / 2 - 0.5), float(rng.uniform(0, 180)), 1.0)
        kernel = cv2.warpAffine(kernel, rot, (k, k))
        return cv2.filter2D(img, -1, kernel / max(kernel.sum(), 1e-6))
    if family == "low_light":
        x = (img.astype(np.float32) / 255.0) ** lerp(1.2, 3.5) * lerp(1.0, 0.45)
        return np.clip(x * 255, 0, 255).astype(np.uint8)
    raise ValueError(f"Họ biến đổi phải là một trong {FAMILIES}, nhận: {family}")


def train_images(data_yaml: str) -> list[Path]:
    """Ảnh của split train trong data.yaml (thư mục hoặc file danh sách), đường dẫn tuyệt đối."""
    import yaml

    cfg = yaml.safe_load(Path(data_yaml).read_text(encoding="utf-8"))
    root = Path(cfg.get("path", "."))
    out = []
    for entry in cfg["train"] if isinstance(cfg["train"], list) else [cfg["train"]]:
        p = root / entry
        if p.is_dir():
            from .dataset_stats import list_images

            out += list_images(p)
        else:
            out += [(p.parent / line[2:] if line.startswith("./") else Path(line))
                    for line in p.read_text(encoding="utf-8").split()]
    return sorted(out)


def label_for(img: Path) -> Path:
    return img.parent.parent.parent / "labels" / img.parent.name / f"{img.stem}.txt"


def plan(images: list[Path], fraction: float, seed: str = "train-aug") -> list[tuple[Path, str, float]]:
    """[(ảnh, họ biến đổi, mức)] – chọn và gán ổn định theo tên file."""
    chosen = []
    for p in images:
        if _u(f"{seed}|pick|{p.name}") >= fraction:
            continue
        fam = FAMILIES[int(_u(f"{seed}|fam|{p.name}") * len(FAMILIES)) % len(FAMILIES)]
        chosen.append((p, fam, _u(f"{seed}|lvl|{p.name}")))
    return chosen


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Tạo ảnh huấn luyện đã biến đổi cho v0.3")
    ap.add_argument("--data", default="configs/data/cppe-sh17.yaml")
    ap.add_argument("--out", default="data/raw/aug-v03")
    ap.add_argument("--fraction", type=float, default=0.5)
    args = ap.parse_args(argv)

    out = Path(args.out)
    (out / "images" / "train").mkdir(parents=True, exist_ok=True)
    (out / "labels" / "train").mkdir(parents=True, exist_ok=True)
    todo = plan(train_images(args.data), args.fraction)
    counts, skipped = Counter(), 0
    for i, (img_path, fam, lvl) in enumerate(todo, 1):
        label = label_for(img_path)
        img = cv2.imread(str(img_path))
        if img is None or not label.exists():
            skipped += 1
            continue
        rng = np.random.default_rng(int(_u(f"train-aug|rng|{img_path.name}") * 2**31))
        stem = f"{img_path.parent.parent.parent.name}-{img_path.stem}-aug"
        cv2.imwrite(str(out / "images" / "train" / f"{stem}.jpg"), corrupt_continuous(img, fam, lvl, rng),
                    [cv2.IMWRITE_JPEG_QUALITY, 95])
        shutil.copy(label, out / "labels" / "train" / f"{stem}.txt")
        counts[fam] += 1
        if i % 500 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
    report = {"images": sum(counts.values()), "skipped": skipped, "by_family": dict(counts), "fraction": args.fraction}
    (out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
