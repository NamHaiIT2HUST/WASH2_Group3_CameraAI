"""Dữ liệu head-check v3 cho issue #50 (mũ bảo hộ tối màu bị coi là không mũ: nhận đúng 0,769 so với 0,961 ở mũ sáng).

head-crops-v3 = head-crops-v2 + ở split **train** (val / test giữ nguyên):
  - mỗi ảnh mũ TỐI có sẵn (độ sáng trung vị nửa trên vùng đầu < 110, cùng định nghĩa với subgroups.py) nhân thêm
    `--repeat` bản (bản chẵn lật ngang);
  - `--darken` ảnh chọn ngẫu nhiên (seed cố định) ở MỖI lớp `helmet` và `no_helmet` được làm tối toàn ảnh (gamma
    1,5–2,5, độ sáng × 0,35–0,7, độ bão hòa × 0,5–0,9) – mô phỏng góc tối / ngược sáng. Cùng số lượng ở hai lớp để mô
    hình không học tắt "ảnh tối = có mũ".

Đã thử và bỏ: làm tối RIÊNG vùng vỏ mũ (elip cố định, rồi mặt nạ theo màu vỏ). Không có phân vùng mũ thật nên mặt nạ
lúc trùm cả nền (quầng tối quanh đầu), lúc chỉ ăn một mảng vỏ → ảnh giả có dấu vết mà mô hình có thể học thuộc.

Rủi ro đã biết: mũ len / mũ lưỡi trai tối màu (lớp no_helmet) có thể bị coi là mũ bảo hộ nhiều hơn → khi đánh giá
phải xem cả nhóm mũ thường (#48), không chỉ nhóm mũ tối.

    python -m src.safesight.data.make_dark_helmets
    yolo classify train data=data/raw/head-crops-v3 model=yolo26n-cls.pt epochs=40 imgsz=128 ... name=head-check-v3
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import cv2
import numpy as np

DARK_V = 110
PREFIXES = ("dark-", "darkened-")


def top_brightness(img: np.ndarray, margin: float = 0.3) -> float:
    """Độ sáng trung vị (V) ở nửa trên vùng đầu của ảnh crop vuông đã nới `margin` mỗi phía (head_check.square_crop)."""
    h, w = img.shape[:2]
    m = margin / (1 + 2 * margin)
    top = img[int(h * m): int(h * 0.5), int(w * m): int(w * (1 - m))]
    return float(np.median(cv2.cvtColor(top, cv2.COLOR_BGR2HSV)[..., 2]))


def darken(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Làm tối toàn ảnh (chỉ gamma thì vùng trắng V = 255 không đổi → nhân thêm hệ số độ sáng)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    gamma, gain, sat = rng.uniform(1.5, 2.5), rng.uniform(0.35, 0.7), rng.uniform(0.5, 0.9)
    hsv[..., 2] = 255 * gain * (hsv[..., 2] / 255) ** gamma
    hsv[..., 1] *= sat
    return cv2.cvtColor(hsv.clip(0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)


def originals(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob("*.jpg") if not p.stem.startswith(PREFIXES))


def build(src: Path, dst: Path, repeat: int, n_darken: int, seed: int = 50) -> dict:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("*.cache"))
    rng = np.random.default_rng(seed)
    helmet = dst / "train" / "helmet"
    files = originals(helmet)
    dark = [p for p in files if top_brightness(cv2.imread(str(p))) < DARK_V]
    for p in dark:
        img = cv2.imread(str(p))
        for k in range(repeat):
            cv2.imwrite(str(helmet / f"dark-{p.stem}-{k}.jpg"), cv2.flip(img, 1) if k % 2 == 0 else img)
    darkened = {}
    for cls in ("helmet", "no_helmet"):
        folder = dst / "train" / cls
        pool = originals(folder)
        chosen = rng.choice(len(pool), min(n_darken, len(pool)), replace=False)
        for i in sorted(chosen):
            cv2.imwrite(str(folder / f"darkened-{pool[i].stem}.jpg"), darken(cv2.imread(str(pool[i])), rng))
        darkened[cls] = len(chosen)
    return {"helmet_train": len(files), "dark": len(dark), "dark_added": len(dark) * repeat, "darkened": darkened}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Tạo head-crops-v3 (thêm mũ tối) cho issue #50")
    ap.add_argument("--src", default="data/raw/head-crops-v2")
    ap.add_argument("--out", default="data/raw/head-crops-v3")
    ap.add_argument("--repeat", type=int, default=2, help="Số bản thêm cho mỗi ảnh mũ tối có sẵn")
    ap.add_argument("--darken", type=int, default=300, help="Số ảnh làm tối ở MỖI lớp")
    args = ap.parse_args(argv)
    r = build(Path(args.src), Path(args.out), args.repeat, args.darken)
    print(f"{args.out}: {r['helmet_train']} mũ (train), {r['dark']} mũ tối → +{r['dark_added']} bản; làm tối toàn ảnh "
          f"+{r['darkened']['helmet']} có mũ / +{r['darkened']['no_helmet']} không mũ")


if __name__ == "__main__":
    main()
