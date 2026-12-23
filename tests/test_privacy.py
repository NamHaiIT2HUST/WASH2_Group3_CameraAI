import numpy as np
import pytest
from PIL import Image

from src.safesight.privacy import head_box, pixelate_regions, privacy_boxes, strip_metadata
from src.safesight.rules import Detection


def _noise_image(h=120, w=160, seed=0):
    return np.random.default_rng(seed).integers(0, 256, (h, w, 3), dtype=np.uint8)


def test_head_box_is_top_of_person():
    assert head_box((10, 0, 50, 100), ratio=0.3) == (10, 0, 50, 30)


def test_pixelate_destroys_detail_only_inside_box():
    img = _noise_image()
    out = pixelate_regions(img, [(40, 30, 100, 90)], blocks=4, pad=0)
    inside = out[30:90, 40:100]
    assert len(np.unique(inside.reshape(-1, 3), axis=0)) <= 16  # còn tối đa 4x4 khối màu
    assert np.array_equal(out[:, :30], img[:, :30])  # ngoài vùng giữ nguyên
    assert not np.array_equal(out, img)
    assert np.array_equal(img, _noise_image())  # không sửa ảnh gốc


def test_pixelate_clips_boxes_outside_image():
    img = _noise_image()
    out = pixelate_regions(img, [(-50, -50, 20, 20), (500, 500, 600, 600)])
    assert out.shape == img.shape


def test_strip_metadata_removes_exif(tmp_path):
    src, dst = tmp_path / "in.jpg", tmp_path / "out.jpg"
    exif = Image.Exif()
    exif[0x010F] = "CameraMaker"  # Make
    exif[0x0110] = "Model-X"  # Model
    Image.fromarray(_noise_image()).save(src, exif=exif)
    assert Image.open(src).getexif()

    strip_metadata(src, dst)
    with Image.open(dst) as clean:
        assert not clean.getexif()
        assert clean.size == (160, 120)


def test_privacy_boxes_cover_face_but_keep_helmet_visible():
    # Ngồi sát webcam 640x480: hộp người từ y=80 tới mép dưới, rộng 550 px → vùng đầu cao 0,6 × 550 = 330 (tới cằm)
    close = Detection("person", 0.9, (75, 80, 625, 480))
    (x1, y1, x2, y2), = privacy_boxes([close], 480)
    assert (x1, x2) == (75, 625) and y1 == pytest.approx(80 + 0.25 * 330) and y2 == pytest.approx(80 + 330)
    assert privacy_boxes([close], 480, keep_top=0) == [(75, 80, 625, pytest.approx(410))]  # che cả đầu
    # Người đứng xa, thấy cả người → vùng đầu = 30% trên (60 px), chừa 25% trên cùng (vỏ mũ)
    far = Detection("person", 0.9, (100, 40, 160, 240))
    assert privacy_boxes([far], 480) == [(100, 55, 160, 100)]
    # Hộp no_helmet (nới 30%) che từ dưới đỉnh đầu; hộp áo không che
    boxes = privacy_boxes([Detection("no_helmet", 0.9, (200, 100, 300, 200)), Detection("vest", 0.9, (0, 0, 9, 9))], 480)
    assert boxes == [(170, 140, 330, 230)]  # chừa 40% trên cùng của hộp đầu (100 → 140)
    # Hộp mũ: che vùng mặt ngay dưới mũ, để lộ phần lớn vỏ mũ
    (hx1, hy1, hx2, hy2), = privacy_boxes([Detection("helmet", 0.9, (200, 100, 300, 140))], 480)
    assert hy1 == pytest.approx(130) and hy2 == pytest.approx(188)
