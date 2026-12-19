import csv

import cv2
import numpy as np
from PIL import Image

from src.safesight.data import check_split, dataset_stats, extract_frames

NAMES = ["helmet", "Person", "no_helmet"]


def _img(path, seed, size=(64, 48)):
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.random.default_rng(seed).integers(0, 256, (size[1], size[0], 3), dtype=np.uint8)
    Image.fromarray(arr).save(path)
    return path


def _make_dataset(root):
    _img(root / "images/train/a.jpg", 1, size=(640, 480))
    _img(root / "images/train/b.jpg", 2, size=(640, 480))
    _img(root / "images/train/c.jpg", 3, size=(640, 480))
    _img(root / "images/val/d.jpg", 4, size=(640, 480))
    (root / "labels/train").mkdir(parents=True)
    (root / "labels/val").mkdir(parents=True)
    # a: người lớn + mũ nhỏ; 1 dòng lỗi (lớp ngoài phạm vi)
    (root / "labels/train/a.txt").write_text("1 0.5 0.5 0.5 0.9\n0 0.5 0.1 0.03 0.04\n7 0.5 0.5 0.1 0.1\n")
    (root / "labels/train/b.txt").write_text("")  # ảnh không có đối tượng
    # c: không có file nhãn
    (root / "labels/val/d.txt").write_text("2 0.5 0.2 0.1 0.1\n")


def test_parse_label_file_counts_bad_lines(tmp_path):
    p = tmp_path / "x.txt"
    p.write_text("0 0.5 0.5 0.2 0.2\n1 1.5 0.5 0.2 0.2\nabc\n0 0.5 0.5 0.2\n\n")
    boxes, bad = dataset_stats.parse_label_file(p, num_classes=3)
    assert boxes == [(0, 0.5, 0.5, 0.2, 0.2)] and bad == 3


def test_compute_stats_and_markdown(tmp_path):
    _make_dataset(tmp_path)
    stats = dataset_stats.compute_stats(tmp_path, NAMES)
    tr, va = stats["train"], stats["val"]
    assert (tr.images, tr.empty_images, tr.missing_label_files, tr.bad_lines) == (3, 2, 1, 1)
    assert tr.instances == {"Person": 1, "helmet": 1}
    assert tr.sizes == {"large": 1, "small": 1}  # 320x432 px lớn; 19x19 px nhỏ
    assert va.instances == {"no_helmet": 1} and va.sizes == {"medium": 1}  # 64x48 px
    md = dataset_stats.to_markdown(stats, NAMES)
    assert "| `no_helmet` | 0 / 0 | 1 / 1 |" in md


def test_stats_cli_writes_outputs(tmp_path):
    root, out = tmp_path / "ds", tmp_path / "out"
    _make_dataset(root)
    names = tmp_path / "data.yaml"
    names.write_text("names:\n  0: helmet\n  1: Person\n  2: no_helmet\n")
    dataset_stats.main([str(root), "--names", str(names), "--out", str(out)])
    assert (out / "stats.md").exists() and (out / "stats.json").exists()
    grid = cv2.imread(str(out / "samples.jpg"))
    assert grid is not None and grid.shape[1] == 4 * 320


def _make_video(path, frames=20, fps=10):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (64, 48))
    for i in range(frames):
        writer.write(np.full((48, 64, 3), i * 10, np.uint8))
    writer.release()


def test_extract_frames_names_and_manifest(tmp_path):
    vids = tmp_path / "videos"
    vids.mkdir()
    _make_video(vids / "v01.avi")
    out = tmp_path / "frames"
    extract_frames.main([str(vids), "--every", "0.5", "--out", str(out)])
    files = sorted(p.name for p in out.glob("*.jpg"))
    assert files == ["v01_0000000.jpg", "v01_0000500.jpg", "v01_0001000.jpg", "v01_0001500.jpg"]
    with open(out / "manifest.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert [r["video_id"] for r in rows] == ["v01"] * 4 and rows[1]["timestamp_s"] == "0.5"
    assert extract_frames.video_id_of("v01_0000500.jpg") == "v01"
    assert extract_frames.video_id_of("image_12.jpg") is None


def test_check_split_detects_exact_near_and_video_leaks(tmp_path):
    a, b = tmp_path / "train", tmp_path / "test"
    _img(a / "x.png", 1)
    _img(b / "x_copy.png", 1)  # trùng y hệt
    base = np.random.default_rng(5).integers(0, 256, (48, 64, 3), dtype=np.uint8)
    Image.fromarray(base).save(a / "near.png")
    Image.fromarray(np.clip(base.astype(int) + 3, 0, 255).astype(np.uint8)).save(b / "near2.png")  # gần trùng
    _img(a / "v07_0001000.png", 8)
    _img(b / "v07_0005000.png", 9)  # cùng video v07
    leaks = check_split.find_leaks(check_split.scan(a), check_split.scan(b))
    assert len(leaks["exact"]) == 1
    assert any(p[0].name == "near.png" for p in leaks["near"])
    assert leaks["video"] == ["v07"]
    assert check_split.main([str(a), str(b)]) == 1


def test_check_split_clean(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    _img(a / "v01_0000000.png", 1)
    _img(b / "v02_0000000.png", 2)
    assert check_split.main([str(a), str(b)]) == 0
