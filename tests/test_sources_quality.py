import cv2
import numpy as np
import pytest

from src.safesight.quality import QualityMonitor, features, issues
from src.safesight.sources import FrameSource, is_live, valid_frame

FRAME = np.full((48, 64, 3), 120, np.uint8)


class FakeCap:
    """Trả lần lượt các phần tử của `script`: mảng = khung tốt, None = khung hỏng, False = đọc thất bại."""

    def __init__(self, script, opened=True):
        self.script, self.opened, self.released = list(script), opened, False

    def isOpened(self):
        return self.opened

    def read(self):
        if not self.script:
            return False, None
        x = self.script.pop(0)
        return (False, None) if x is False else (True, x)

    def get(self, prop):
        return 30.0

    def release(self):
        self.released = True


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def test_live_source_reconnects_with_backoff():
    clock = Clock()
    caps = [FakeCap([FRAME, False]), FakeCap([], opened=False), FakeCap([FRAME])]
    src = FrameSource("0", opener=lambda s: caps.pop(0), clock=clock)
    assert src.read()[0] == "ok"
    assert src.read()[0] == "lost" and src.lost_since == 0.0          # camera rơi
    assert src.read()[0] == "lost"                                    # chưa đến lúc thử lại
    clock.t = 1.0
    assert src.read()[0] == "lost"                                    # thử lần 1 thất bại → chờ 2 giây
    clock.t = 2.5
    assert src.read()[0] == "lost"
    clock.t = 3.0
    status, frame = src.read()
    assert status == "ok" and frame is FRAME and src.reconnects == 1 and src.lost_since is None
    assert src.placeholder().shape[:2] == (48, 64)


def test_file_source_skips_bad_frames_and_ends():
    src = FrameSource("v.mp4", opener=lambda s: FakeCap([FRAME, None, np.zeros((5, 5), np.uint8), FRAME]))
    assert [src.read()[0] for _ in range(5)] == ["ok", "skip", "skip", "ok", "ended"]
    assert src.bad_frames == 2
    with pytest.raises(RuntimeError, match="Không mở được"):
        FrameSource("missing.mp4", opener=lambda s: FakeCap([], opened=False))


def test_too_many_bad_frames_on_camera_is_lost():
    src = FrameSource("0", opener=lambda s: FakeCap([None] * 5), clock=Clock(), max_bad_in_row=3)
    assert [src.read()[0] for _ in range(3)] == ["skip", "skip", "lost"]


def test_helpers():
    assert is_live("rtsp://x") and is_live("1") and not is_live("a.mp4")
    assert valid_frame(FRAME) and not valid_frame(None) and not valid_frame(np.zeros((0, 0, 3), np.uint8))


def _natural(seed=0):
    rng = np.random.default_rng(seed)
    img = cv2.resize(rng.integers(0, 255, (60, 80, 3), dtype=np.uint8), (1280, 960), interpolation=cv2.INTER_CUBIC)
    for _ in range(40):  # cạnh sắc như vật thể thật
        x, y = rng.integers(0, 1200), rng.integers(0, 900)
        cv2.rectangle(img, (int(x), int(y)), (int(x) + 60, int(y) + 40), tuple(int(c) for c in rng.integers(0, 255, 3)), -1)
    return img


def test_quality_flags_dark_blur_noise_lowres():
    img = _natural()
    # ảnh tổng hợp vốn được phóng từ 80×60 (upscale ≈ 4,3) → ngưỡng upscale nới cho ảnh test này
    thr = {"brightness_min": 35, "sharpness_min": 40, "upscale_max": 6.0, "noise_max": 9.0}
    assert issues(features(img), thr) == []
    assert "brightness_min" in issues(features((img * 0.1).astype(np.uint8)), thr)
    assert "sharpness_min" in issues(features(cv2.GaussianBlur(img, (31, 31), 10)), thr)
    noisy = np.clip(img + np.random.default_rng(1).normal(0, 25, img.shape), 0, 255).astype(np.uint8)
    assert "noise_max" in issues(features(noisy), thr)
    small = cv2.resize(cv2.resize(img, (160, 120), interpolation=cv2.INTER_AREA), (1280, 960))
    assert {"upscale_max", "sharpness_min"} & set(issues(features(small), thr))


def test_monitor_needs_repeated_bad_checks_and_recovers():
    m = QualityMonitor(thresholds={"brightness_min": 35, "sharpness_min": 0, "upscale_max": 99, "noise_max": 99},
                       every=1, window=4, need=3)
    dark, ok = np.zeros((60, 80, 3), np.uint8), np.full((60, 80, 3), 120, np.uint8)
    assert [m.update(dark) for _ in range(3)] == [False, False, True] and m.active
    assert "quá tối" in m.message
    for _ in range(3):
        m.update(ok)
    assert m.active                    # còn 1 lần tối trong cửa sổ
    assert m.update(ok) and not m.active and m.message == ""


def test_file_source_loops():
    src = FrameSource("v.mp4", opener=lambda s: FakeCap([FRAME, FRAME]), loop=True)
    assert [src.read()[0] for _ in range(5)] == ["ok"] * 5 and src.loops == 2


def test_poisson_rate_zero_and_nonzero():
    from src.safesight.false_alarms import poisson_ci, rate_per_hour

    lo, hi = poisson_ci(0)
    assert lo == 0 and hi == pytest.approx(3.689, abs=1e-3)
    r, lo, hi = rate_per_hour(0, 1800)
    assert r == 0 and hi == pytest.approx(7.378, abs=1e-2)
