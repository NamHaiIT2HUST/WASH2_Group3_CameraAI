import numpy as np
from PIL import Image

from src.safesight.privacy import head_box, pixelate_regions, strip_metadata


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
