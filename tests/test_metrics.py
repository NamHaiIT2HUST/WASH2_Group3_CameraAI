import numpy as np
import pytest

from src.safesight.metrics import Predictions, ap50_per_class, average_precision, bootstrap_map, box_iou, match_image


def test_box_iou_and_greedy_match():
    gt = np.array([[0, 0, 10, 10], [20, 20, 30, 30]], float)
    assert box_iou(gt, gt).diagonal() == pytest.approx([1, 1], abs=1e-6)
    pred = np.array([[0, 0, 10, 10], [1, 1, 10, 10], [20, 20, 30, 30], [20, 20, 30, 30]], float)
    tp = match_image(np.array([0, 0]), gt, np.array([0, 0, 0, 1]), np.array([0.9, 0.8, 0.7, 0.95]), pred)
    assert tp.tolist() == [True, False, True, False]  # nhãn đã ghép không ghép lại; sai lớp không tính


def test_average_precision_hand_computed():
    # 2 nhãn; dự đoán theo độ tin cậy giảm dần: đúng, sai, đúng → precision bao [1, 2/3, 2/3] tại recall [0.5, 0.5, 1]
    # 101 điểm recall: 51 điểm (0..0.5) precision 1, 50 điểm (0.51..1) precision 2/3
    assert average_precision(np.array([1, 0, 1]), 2) == pytest.approx((51 * 1 + 50 * 2 / 3) / 101)


def test_average_precision_matches_ultralytics():
    compute_ap = pytest.importorskip("ultralytics.utils.metrics").compute_ap  # chỉ có ở môi trường ML, không có trên CI

    rng = np.random.default_rng(1)
    tp = rng.random(50) < 0.6
    n_gt = 40
    tpc, fpc = np.cumsum(tp), np.cumsum(~tp)
    ref, _, _ = compute_ap(tpc / n_gt, tpc / (tpc + fpc))
    assert average_precision(tp, n_gt) == pytest.approx(ref, abs=1e-9)
    assert average_precision(np.ones(3), 3) == pytest.approx(1.0)
    assert np.isnan(average_precision(np.ones(3), 0))


def _toy(n_img=40, seed=0):
    rng = np.random.default_rng(seed)
    img, cls, conf, tp = [], [], [], []
    gt = np.zeros((n_img, 2), int)
    for i in range(n_img):
        gt[i] = [1, 1 if i % 2 else 0]
        for c in range(2):
            for _ in range(2):
                img.append(i), cls.append(c), conf.append(rng.random()), tp.append(rng.random() < 0.5)
    return Predictions(np.array(img), np.array(cls), np.array(conf), np.array(tp), gt, ["a", "b"])


def test_weights_equal_duplicated_images_and_bootstrap(tmp_path):
    p = _toy()
    w = np.ones(p.n_images)
    w[:5] = 2
    w[5:10] = 0
    # Nhân đôi 5 ảnh đầu, bỏ 5 ảnh tiếp → phải trùng với AP tính trên tập đã nhân bản thật
    keep = [i for i in range(p.n_images) for _ in range(int(w[i]))]
    remap = {}
    img, cls, conf, tp = [], [], [], []
    for new, old in enumerate(keep):
        sel = p.img == old
        img += [new] * sel.sum()
        cls += list(p.cls[sel]); conf += list(p.conf[sel]); tp += list(p.tp[sel])
    dup = Predictions(np.array(img), np.array(cls), np.array(conf), np.array(tp), p.gt_counts[keep], p.names)
    assert ap50_per_class(p, w) == pytest.approx(ap50_per_class(dup), abs=1e-9)

    r = bootstrap_map(p, n_boot=200)
    v, lo, hi = r["mAP50"]
    assert lo <= v <= hi and set(r["per_class"]) == {"a", "b"}
    p.save(tmp_path / "p.npz")
    q = Predictions.load(tmp_path / "p.npz")
    assert q.names == ["a", "b"] and np.array_equal(q.tp, p.tp)


def test_export_kwargs_and_size(tmp_path):
    from src.safesight.export import export_kwargs, size_mb

    assert export_kwargs("onnx", 640, None, 0.3)["format"] == "onnx"
    kw = export_kwargs("openvino-int8", 640, "d.yaml", 0.3)
    assert kw["int8"] and kw["data"] == "d.yaml" and kw["fraction"] == 0.3
    with pytest.raises(ValueError):
        export_kwargs("openvino-int8", 640, None, 0.3)
    with pytest.raises(ValueError):
        export_kwargs("tflite", 640, None, 0.3)
    (tmp_path / "m").mkdir()
    (tmp_path / "m" / "a.bin").write_bytes(b"x" * 2_000_000)
    assert size_mb(tmp_path / "m") == pytest.approx(2.0)


def test_paired_difference():
    from src.safesight.metrics import paired_difference

    p = _toy()
    same = paired_difference(p, p, n_boot=100)
    assert same["delta"] == 0 and same["ci"] == (0.0, 0.0)
    better = Predictions(p.img, p.cls, p.conf, np.ones_like(p.tp), p.gt_counts, p.names)  # mọi dự đoán đều đúng
    d = paired_difference(p, better, n_boot=200)
    assert d["delta"] > 0 and d["ci"][0] > 0
    with pytest.raises(ValueError):
        paired_difference(p, _toy(n_img=10))
