import numpy as np

from src.safesight.thresholds import choose, evaluate, per_image_counts, says_helmet, sweep

# 4 đầu trong 2 ảnh: đầu 0, 1 không mũ; đầu 2, 3 có mũ
REC = {"img": np.array([0, 0, 1, 1]), "no_helmet": np.array([True, True, False, False]),
       "det_helmet": np.array([0.0, 0.40, 0.90, 0.30]), "det_no_helmet": np.array([0.8, 0.0, 0.0, 0.0]),
       "p_pt": np.array([0.1, 0.2, 0.9, 0.7])}


def test_says_helmet_modes_and_thresholds():
    assert says_helmet(REC, "detector", 0.35, 0.5).tolist() == [False, True, True, False]  # 0.30 < 0.35 bị bỏ
    assert says_helmet(REC, "detector", 0.25, 0.5).tolist() == [False, True, True, True]
    assert says_helmet(REC, "override", 0.35, 0.5).tolist() == [False, False, True, True]
    assert says_helmet(REC, "and", 0.35, 0.5).tolist() == [False, False, True, False]
    assert says_helmet(REC, "or", 0.35, 0.5).tolist() == [False, True, True, True]


def test_counts_sweep_choose():
    c = per_image_counts(REC, says_helmet(REC, "override", 0.35, 0.5))
    assert c.tolist() == [[2, 0, 0, 0], [0, 0, 2, 0]]  # ảnh 0: 2 TP; ảnh 1: 2 TN
    rows = sweep(REC)
    best = choose(rows, target_sens=0.95)
    assert best["sensitivity"] == 1.0 and best["specificity"] == 1.0
    assert best["mode"] in ("override", "and")  # đơn giản hơn được ưu tiên khi hòa → override đứng trước and
    assert choose([{"mode": "or", "sensitivity": 0.5, "specificity": 1.0}], 0.95)["mode"] == "or"  # không đạt → sens cao nhất
    r = evaluate(REC, best)
    assert r["TP"] == 2 and r["FP"] == 0
