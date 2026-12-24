import numpy as np
import pytest

from src.safesight.robustness import CONDITIONS, EXTRA_CONDITIONS, corrupt, paired_ratio_diff, seed_for


@pytest.fixture
def img():
    # 960×720 (lớn hơn mọi mức thu nhỏ của low_res_jpeg), có cạnh sắc để mờ / nén làm mất chi tiết
    base = np.tile(np.linspace(40, 220, 960, dtype=np.uint8), (720, 1))
    checker = ((np.indices((720, 960)) // 12).sum(0) % 2 * 120).astype(np.uint8)
    return np.dstack([base, base[::-1], checker])


def test_every_condition_keeps_shape_is_deterministic_and_gets_worse(img):
    for c in CONDITIONS + EXTRA_CONDITIONS:
        outs = [corrupt(img, c, s, seed_for("a.jpg", c, s)) for s in (1, 2, 3)]
        assert all(o.shape == img.shape and o.dtype == np.uint8 for o in outs)
        assert np.array_equal(outs[1], corrupt(img, c, 2, seed_for("a.jpg", c, 2)))  # tái lập
        err = [np.abs(o.astype(int) - img).mean() for o in outs]
        assert err[0] < err[1] < err[2], c  # mức nặng hơn → lệch xa ảnh gốc hơn
    assert np.array_equal(corrupt(img, "noise", 0), img)
    assert corrupt(img, "low_light", 3).mean() < img.mean() * 0.5
    with pytest.raises(ValueError):
        corrupt(img, "rain", 1)


def test_paired_ratio_diff():
    a = np.array([[2, 0, 1, 0], [1, 1, 1, 1]] * 20, float)  # sens 0.75
    b = np.array([[1, 1, 1, 0], [0, 2, 1, 1]] * 20, float)  # sens 0.25
    d, lo, hi = paired_ratio_diff(a, b, 0, (0, 1), n_boot=300)
    assert d == pytest.approx(-0.5) and hi < 0
    d0, lo0, hi0 = paired_ratio_diff(a, a, 0, (0, 1), n_boot=50)
    assert d0 == 0 and lo0 == hi0 == 0


def test_paired_recall_diff():
    from src.safesight.metrics import Predictions
    from src.safesight.robustness import paired_recall_diff

    names = ["Person"]
    gt = np.ones((20, 1), int)
    a = Predictions(np.arange(20), np.zeros(20, int), np.full(20, 0.9), np.arange(20) < 10, gt, names)  # 50%
    b = Predictions(np.arange(20), np.zeros(20, int), np.full(20, 0.9), np.arange(20) < 18, gt, names)  # 90%
    d, lo, hi = paired_recall_diff(a, b, n_boot=200)
    assert d == pytest.approx(0.4) and lo > 0
