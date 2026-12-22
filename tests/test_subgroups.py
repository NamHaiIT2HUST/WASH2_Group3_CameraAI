import numpy as np
import pytest

from src.safesight.subgroups import brightness, group_rates, headwear_miss_rates


def test_brightness_uses_top_half():
    img = np.zeros((100, 100, 3), np.uint8)
    img[10:30, 10:50] = 200  # nửa trên của hộp đầu (10..50) sáng
    assert brightness(img, (10, 10, 50, 50)) == pytest.approx(200)
    assert brightness(img, (60, 60, 90, 90)) == 0


def test_group_rates_masks_heads():
    rec = {"img": np.array([0, 0, 1, 1]), "no_helmet": np.array([True, True, False, True])}
    helmet = np.array([False, True, True, False])
    r = group_rates(rec, helmet, np.array([True, True, True, False]), n_boot=50)
    assert r["n_pos"] == 2 and r["n_neg"] == 1
    assert r["sensitivity"][0] == pytest.approx(0.5) and r["specificity"][0] == pytest.approx(1.0)


def test_headwear_miss_rates_weighted():
    # 2 đầu đội mũ thường bị bỏ sót (trọng số 1) + 1 đầu mẫu đội mũ thường được cảnh báo (trọng số 10)
    rows = [{"label": "cap", "missed_op": "1", "missed_det": "0", "weight": 1},
            {"label": "cap", "missed_op": "1", "missed_det": "1", "weight": 1},
            {"label": "cap", "missed_op": "0", "missed_det": "0", "weight": 10},
            {"label": "bare", "missed_op": "0", "missed_det": "0", "weight": 10}]
    r = headwear_miss_rates(rows, n_boot=50)
    assert r["cap"]["op"][0] == pytest.approx(2 / 12) and r["cap"]["det"][0] == pytest.approx(1 / 12)
    assert r["bare"]["op"][0] == 0 and r["cap"]["est_total"] == 12
