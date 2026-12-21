import cv2
import numpy as np
import pytest

from src.safesight.benchmark import load_frames, physical_cores, summarize_ms, to_markdown


def test_summarize_ms():
    s = summarize_ms([10.0] * 95 + [50.0] * 5)
    assert s["p50"] == 10.0 and 10.0 <= s["p95"] <= 50.0 and s["fps"] == pytest.approx(1000 / 12)


def test_load_frames_dir_and_video(tmp_path):
    for i in range(5):
        cv2.imwrite(str(tmp_path / f"{i}.jpg"), np.full((20, 30, 3), i * 40, np.uint8))
    frames = load_frames(tmp_path, 3)
    assert len(frames) == 3 and frames[0].shape == (20, 30, 3)
    video = tmp_path / "v.avi"
    w = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 10, (32, 24))
    for _ in range(4):
        w.write(np.zeros((24, 32, 3), np.uint8))
    w.release()
    assert len(load_frames(video, 4)) == 4
    with pytest.raises(ValueError):
        load_frames(video, 10)


def test_physical_cores_distinct():
    psutil = pytest.importorskip("psutil")  # cài kèm Ultralytics (requirements-ml.txt), không có trên CI

    n = min(2, psutil.cpu_count(logical=False) or 1)
    cores = physical_cores(n)
    assert len(cores) == n and len(set(cores)) == n


def test_markdown_row():
    meta = {"machine": {"cpu": "x", "physical_cores": 6, "logical_cpus": 12, "ram_gb": 32, "gpu": None},
            "source": "v.mp4", "n_warmup": 20, "n_measure": 200}
    r = {"name": "n-int8-4c", "format": "OpenVINO INT8", "device": "cpu", "cores": 4, "model_mb": 3.3,
         "total": {"p50": 52.1, "p95": 61.4, "fps": 18.7, "mean": 53.5},
         "stages_p50": {"detector": 22.1, "head_check": 3.5, "rules": 0.03, "render": 26.5},
         "cpu_percent": 22.9, "rss_mb_max": 2200, "ram_model_mb": 800}
    assert "| n-int8-4c | OpenVINO INT8 | cpu | 4 | 3.3 | 52.1 | 61.4 | 18.7 |" in to_markdown([r], meta) and "| 22.9 | 800 |" in to_markdown([r], meta)
