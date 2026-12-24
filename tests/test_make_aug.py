import numpy as np
import pytest

from src.safesight.data.make_aug import FAMILIES, corrupt_continuous, plan


def test_corrupt_continuous_monotonic_and_shape():
    img = np.dstack([np.tile(np.linspace(30, 220, 960, dtype=np.uint8), (720, 1))] * 2
                    + [((np.indices((720, 960)) // 12).sum(0) % 2 * 120).astype(np.uint8)])
    for fam in FAMILIES:
        outs = [corrupt_continuous(img, fam, lv, np.random.default_rng(0)) for lv in (0.0, 0.5, 1.0)]
        assert all(o.shape == img.shape and o.dtype == np.uint8 for o in outs)
        err = [np.abs(o.astype(int) - img).mean() for o in outs]
        assert err[0] < err[1] < err[2], fam
    with pytest.raises(ValueError):
        corrupt_continuous(img, "fog", 0.5, np.random.default_rng(0))


def test_plan_is_stable_and_respects_fraction(tmp_path):
    from pathlib import Path

    imgs = [Path(f"/x/images/train/img{i}.jpg") for i in range(2000)]
    a, b = plan(imgs, 0.5), plan(imgs, 0.5)
    assert a == b and 900 < len(a) < 1100
    assert {f for _, f, _ in a} == set(FAMILIES) and all(0 <= lv <= 1 for *_, lv in a)
    assert {p for p, *_ in plan(imgs, 0.2)} <= {p for p, *_ in a}  # tăng tỷ lệ chỉ thêm ảnh, không đổi ảnh cũ
