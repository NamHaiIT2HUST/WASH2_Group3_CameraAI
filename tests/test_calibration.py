import numpy as np
import pytest

from src.safesight.calibration import binary_conf, ece, ece_ci, fit_temperature, reliability, scale


def test_ece_perfect_and_overconfident():
    rng = np.random.default_rng(0)
    conf = rng.uniform(0, 1, 20000)
    correct = (rng.uniform(0, 1, 20000) < conf).astype(float)  # hiệu chỉnh hoàn hảo
    assert ece(conf, correct) < 0.02
    assert ece(np.full(100, 0.9), np.r_[np.ones(60), np.zeros(40)]) == pytest.approx(0.3)


def test_temperature_recovers_overconfidence():
    rng = np.random.default_rng(1)
    true_p = rng.uniform(0.05, 0.95, 20000)
    y = (rng.uniform(0, 1, 20000) < true_p).astype(float)
    over = scale(true_p, 1 / 2.5)  # mô hình quá tự tin: logit × 2.5
    t = fit_temperature(over, y)
    assert t == pytest.approx(2.5, rel=0.1)
    c0, k0 = binary_conf(over, y)
    c1, k1 = binary_conf(scale(over, t), y)
    assert ece(c1, k1) < ece(c0, k0)


def test_reliability_and_ci():
    conf = np.array([0.55, 0.6, 0.95, 0.97])
    correct = np.array([1, 0, 1, 1.0])
    pts = reliability(conf, correct, lo=0.5)
    assert sum(n for *_, n in pts) == 4
    v, lo, hi = ece_ci(conf, correct, np.array([0, 0, 1, 1]), lo=0.5, n_boot=50)
    assert lo <= v <= hi or np.isclose(lo, hi)
