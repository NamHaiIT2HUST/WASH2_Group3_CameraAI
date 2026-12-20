"""Khoảng tin cậy bằng bootstrap theo ảnh (lấy mẫu lại các ảnh có hoàn lại).

Lấy mẫu theo ảnh (không theo từng đối tượng) vì các đối tượng trong cùng một ảnh không độc lập.
"""

from __future__ import annotations

from typing import Callable

import numpy as np


def ratio(num: float, den: float) -> float:
    return float(num / den) if den else float("nan")


def bootstrap_ci(per_image: np.ndarray, stat: Callable[[np.ndarray], float], n_boot: int = 1000,
                 alpha: float = 0.05, seed: int = 0) -> tuple[float, float, float]:
    """`per_image`: mảng (số ảnh × k) các đếm theo ảnh; `stat` nhận tổng theo cột (độ dài k) và trả về chỉ số.

    Trả về (giá trị trên toàn bộ dữ liệu, cận dưới, cận trên) của khoảng tin cậy (1 − alpha).
    """
    per_image = np.asarray(per_image, dtype=float)
    value = stat(per_image.sum(axis=0))
    if len(per_image) == 0:
        return value, float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(per_image), size=(n_boot, len(per_image)))
    sums = per_image[idx].sum(axis=1)  # (n_boot × k)
    vals = np.array([stat(s) for s in sums], dtype=float)
    vals = vals[~np.isnan(vals)]
    if len(vals) == 0:
        return value, float("nan"), float("nan")
    lo, hi = np.quantile(vals, [alpha / 2, 1 - alpha / 2])
    return value, float(lo), float(hi)


def fmt_ci(value: float, lo: float, hi: float, digits: int = 3) -> str:
    return f"{value:.{digits}f} [{lo:.{digits}f}; {hi:.{digits}f}]"
