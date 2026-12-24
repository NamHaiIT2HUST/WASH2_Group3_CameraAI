import io
import json
import zipfile

import pytest

from src.safesight import release, selfcheck

NAMES = ("a.pt", "b_int8_openvino_model")


def make_models(root):
    m = root / "models"
    (m / "b_int8_openvino_model").mkdir(parents=True)
    (m / "a.pt").write_bytes(b"weights-a")
    (m / "b_int8_openvino_model" / "model.xml").write_text("<xml/>")
    (m / "b_int8_openvino_model" / "model.bin").write_bytes(b"\x00\x01")
    return m


def test_pack_verify_fetch_roundtrip(tmp_path):
    m = make_models(tmp_path)
    lock = tmp_path / "lock.json"
    z = release.pack(m, tmp_path / "dist", lock, "v9", NAMES)
    info = json.loads(lock.read_text())
    assert set(info["files"]) == {"a.pt", "b_int8_openvino_model/model.xml", "b_int8_openvino_model/model.bin"}
    assert info["sha256"] == release.sha256(z) and info["url"].endswith("/v9/safesight-models-v9.zip")
    assert release.verify(m, lock) == []

    (m / "a.pt").write_bytes(b"tampered")
    assert release.verify(m, lock) == ["sai SHA-256: a.pt"]

    fresh = tmp_path / "fresh"
    data = z.read_bytes()
    release.fetch(fresh, lock, tmp_path / "cache", opener=lambda url: io.BytesIO(data))
    assert release.verify(fresh, lock) == []


def test_fetch_rejects_bad_download(tmp_path):
    m = make_models(tmp_path)
    lock = tmp_path / "lock.json"
    release.pack(m, tmp_path / "dist", lock, "v9", NAMES)
    with pytest.raises(ValueError, match="SHA-256"):
        release.fetch(tmp_path / "fresh", lock, tmp_path / "cache", opener=lambda url: io.BytesIO(b"evil"))
    assert not (tmp_path / "cache" / "safesight-models-v9.zip").exists()


def test_pack_reports_missing(tmp_path):
    with pytest.raises(FileNotFoundError, match="a.pt"):
        release.pack(tmp_path, tmp_path / "dist", tmp_path / "l.json", "v9", ("a.pt",))


def test_safe_extract_blocks_traversal(tmp_path):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("../evil.txt", "x")
    with zipfile.ZipFile(buf) as z, pytest.raises(ValueError):
        release.safe_extract(z, tmp_path / "out")


def test_selfcheck_python_and_packages():
    assert selfcheck.check_python((3, 13, 0)).status == selfcheck.OK
    assert selfcheck.check_python((3, 8, 1)).status == selfcheck.FAIL

    def importer(name):
        if name in ("openvino", "ultralytics"):
            raise ImportError(name)
        return type("M", (), {"__version__": "1"})

    by = {c.name: c.status for c in selfcheck.check_packages(importer)}
    assert by["Thư viện ultralytics"] == selfcheck.FAIL and by["Thư viện openvino"] == selfcheck.WARN
    assert by["Thư viện numpy"] == selfcheck.OK


def test_selfcheck_files_and_camera(tmp_path):
    by = {c.name: c for c in selfcheck.check_files(tmp_path)}
    assert by["Trọng số detector v0.3-s"].status == selfcheck.FAIL and "release fetch" in by["Trọng số detector v0.3-s"].fix

    class Cap:
        def __init__(self, i): pass
        def isOpened(self): return False
        def release(self): pass

    assert selfcheck.check_camera(0, opener=Cap).status == selfcheck.WARN


def test_selfcheck_report_exit_code():
    lines = []
    ok = [selfcheck.Check("a", selfcheck.OK), selfcheck.Check("b", selfcheck.WARN, "x", "sửa")]
    assert selfcheck.report(ok, lines.append) == 0 and any("→ sửa" in l for l in lines)
    assert selfcheck.report(ok + [selfcheck.Check("c", selfcheck.FAIL)], lines.append) == 1


def test_synthetic_video(tmp_path):
    import cv2

    cap = cv2.VideoCapture(str(selfcheck.synthetic_video(tmp_path / "v.mp4", frames=5)))
    ok, frame = cap.read()
    cap.release()
    assert ok and frame.shape[:2] == (360, 640)
