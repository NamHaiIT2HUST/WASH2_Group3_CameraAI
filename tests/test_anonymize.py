"""Test chứng minh pipeline ẩn danh hoạt động.

Dữ liệu test được sinh trong code với thông tin bệnh nhân GIẢ – repo không chứa
dữ liệu thật nào.
"""

import csv
import hashlib

import cv2
import numpy as np
import pydicom
import pytest
from PIL import Image, PngImagePlugin
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.sequence import Sequence
from pydicom.uid import ExplicitVRLittleEndian

from src import anonymize as an

SALT = b"test-salt-not-secret"
VL_ENDOSCOPIC = "1.2.840.10008.5.1.4.1.1.77.1.1"
STUDY_UID = "1.2.826.0.1.3680043.8.498.1111"
SERIES_UID = "1.2.826.0.1.3680043.8.498.2222"
REF_UID = "1.2.826.0.1.3680043.8.498.4444"

PHI = {
    "PatientName": "NGUYEN^VAN AN",
    "PatientID": "BN-2026-0001",
    "PatientBirthDate": "19700315",
    "PatientAddress": "12 Giai Phong, Ha Noi",
    "PatientTelephoneNumbers": "0912345678",
    "InstitutionName": "Benh vien Da khoa Tinh X",
    "ReferringPhysicianName": "TRAN^THI BINH",
    "OperatorsName": "LE^VAN CUONG",
    "AccessionNumber": "ACC-998877",
    "StudyID": "NS-20261205",
    "DeviceSerialNumber": "SN-OLY-556677",
}
SECRET_IN_SEQUENCE = "CCCD-001090012345"
SECRET_PRIVATE = "noi bo: so phong 305"


def make_endoscopy_frame(h=240, w=320, text=True):
    """Khung nội soi giả: vùng ống soi tròn có vân màu, viền đen có chữ in đè."""
    rng = np.random.default_rng(0)
    img = np.zeros((h, w, 3), dtype=np.uint8)
    texture = rng.integers(60, 230, size=(h, w, 3), dtype=np.uint8)
    fov = np.zeros((h, w), dtype=np.uint8)
    cv2.circle(fov, (w // 2 + 30, h // 2), 100, 1, -1)
    img[fov.astype(bool)] = texture[fov.astype(bool)]
    if text:
        cv2.putText(img, "NGUYEN VAN AN", (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.putText(img, "ID:BN-2026-0001", (4, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.putText(img, "05/12/2026 09:41", (4, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    return img, fov.astype(bool)


def make_dicom(sop_uid="1.2.826.0.1.3680043.8.498.3333", burned_in="NO"):
    frame, _ = make_endoscopy_frame()
    ds = Dataset()
    for key, value in PHI.items():
        setattr(ds, key, value)
    ds.PatientSex = "M"
    ds.StudyDate = "20261205"
    ds.StudyTime = "094100"
    ds.ContentDate = "20261205"
    ds.SOPClassUID = VL_ENDOSCOPIC
    ds.SOPInstanceUID = sop_uid
    ds.StudyInstanceUID = STUDY_UID
    ds.SeriesInstanceUID = SERIES_UID
    ds.Modality = "ES"
    ds.BurnedInAnnotation = burned_in

    other = Dataset()
    other.PatientID = SECRET_IN_SEQUENCE
    other.IssuerOfPatientID = "Bo Cong an"
    ds.OtherPatientIDsSequence = Sequence([other])

    ref = Dataset()
    ref.ReferencedSOPClassUID = VL_ENDOSCOPIC
    ref.ReferencedSOPInstanceUID = REF_UID
    ds.ReferencedImageSequence = Sequence([ref])

    ds.add_new(0x00090010, "LO", "ACME ENDO")
    ds.add_new(0x00091001, "LO", SECRET_PRIVATE)

    ds.Rows, ds.Columns = frame.shape[:2]
    ds.SamplesPerPixel = 3
    ds.PhotometricInterpretation = "RGB"
    ds.PlanarConfiguration = 0
    ds.BitsAllocated = ds.BitsStored = 8
    ds.HighBit = 7
    ds.PixelRepresentation = 0
    ds.PixelData = frame.tobytes()

    ds.file_meta = FileMetaDataset()
    ds.file_meta.MediaStorageSOPClassUID = VL_ENDOSCOPIC
    ds.file_meta.MediaStorageSOPInstanceUID = sop_uid
    ds.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    return ds


def all_string_values(ds):
    values = [str(e.value) for e in ds.iterall()]
    values += [str(e.value) for e in ds.file_meta.iterall()]
    return "\n".join(values)


@pytest.fixture
def anon():
    return an.anonymize_dataset(make_dicom(), SALT)


# ------------------------------------------------------------- DICOM


@pytest.mark.parametrize("keyword", [k for k, a in an.ANNEX_E_ACTIONS.items() if a == "X"])
def test_x_tags_removed(anon, keyword):
    assert keyword not in anon


@pytest.mark.parametrize("keyword", [k for k, a in an.ANNEX_E_ACTIONS.items() if a == "Z"])
def test_z_tags_empty(anon, keyword):
    if keyword in anon:
        assert not anon[keyword].value


def test_no_original_identifier_left_anywhere(anon):
    """Quét mọi giá trị (kể cả trong sequence và file meta): không còn chuỗi gốc nào."""
    dump = all_string_values(anon)
    originals = list(PHI.values()) + [SECRET_IN_SEQUENCE, SECRET_PRIVATE, STUDY_UID, SERIES_UID, REF_UID]
    originals += ["1.2.826.0.1.3680043.8.498.3333", "19700315", "20261205"]
    leaked = [o for o in originals if o in dump]
    assert leaked == []


def test_private_tags_removed(anon):
    assert not any(e.tag.is_private for e in anon.iterall())


def test_identity_removed_flags(anon):
    assert anon.PatientIdentityRemoved == "YES"
    codes = [item.CodeValue for item in anon.DeidentificationMethodCodeSequence]
    assert "113100" in codes


def test_pixels_unchanged_by_default():
    original = make_dicom()
    before = hashlib.sha256(original.PixelData).hexdigest()
    out = an.anonymize_dataset(original, SALT)
    assert hashlib.sha256(out.PixelData).hexdigest() == before


def test_pseudonym_is_deterministic_and_salted():
    a = an.anonymize_dataset(make_dicom(), SALT)
    b = an.anonymize_dataset(make_dicom(), SALT)
    c = an.anonymize_dataset(make_dicom(), b"another-salt")
    assert a.PatientID == b.PatientID and a.PatientID.startswith("ANON-")
    assert a.StudyInstanceUID == b.StudyInstanceUID
    assert a.PatientID != c.PatientID
    assert a.StudyInstanceUID != c.StudyInstanceUID


def test_uids_consistent_across_files():
    """Hai ảnh cùng ca giữ được liên kết: cùng Study UID mới, khác SOP UID mới."""
    a = an.anonymize_dataset(make_dicom(sop_uid="1.2.826.0.1.3680043.8.498.10"), SALT)
    b = an.anonymize_dataset(make_dicom(sop_uid="1.2.826.0.1.3680043.8.498.11"), SALT)
    assert a.StudyInstanceUID == b.StudyInstanceUID
    assert a.SOPInstanceUID != b.SOPInstanceUID
    assert a.SOPInstanceUID == a.file_meta.MediaStorageSOPInstanceUID
    assert a.ReferencedImageSequence[0].ReferencedSOPInstanceUID == an.new_uid(REF_UID, SALT)


def test_burned_in_annotation_refused():
    with pytest.raises(an.BurnedInAnnotationError):
        an.anonymize_dataset(make_dicom(burned_in="YES"), SALT)


def test_clean_pixels_option_masks_text():
    out = an.anonymize_dataset(make_dicom(), SALT, clean_pixels=True)
    arr = out.pixel_array
    _, fov = make_endoscopy_frame()
    assert arr[~an.find_fov_mask(arr)].max() == 0
    assert "113101" in [i.CodeValue for i in out.DeidentificationMethodCodeSequence]
    assert arr[fov].any()


def test_dicom_file_roundtrip(tmp_path):
    src, dst = tmp_path / "in.dcm", tmp_path / "out" / "out.dcm"
    make_dicom().save_as(src, enforce_file_format=True)
    an.anonymize_dicom_file(src, dst, SALT)
    reread = pydicom.dcmread(dst)
    assert reread.PatientIdentityRemoved == "YES"
    assert PHI["PatientName"] not in dst.read_bytes().decode("latin-1")


def test_missing_salt_raises(monkeypatch):
    monkeypatch.delenv(an.SALT_ENV, raising=False)
    with pytest.raises(RuntimeError):
        an.get_salt()


# --------------------------------------------------------- khung hình


def test_burned_in_text_removed_and_fov_preserved():
    frame, fov = make_endoscopy_frame()
    out = an.mask_outside_fov(frame)
    detected = an.find_fov_mask(frame)
    text_pixels = (frame.max(axis=2) > 200) & ~fov
    assert text_pixels.sum() > 50
    assert out[text_pixels].max() == 0
    inner = cv2.erode(fov.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    assert np.array_equal(out[inner], frame[inner])
    assert (detected & fov).sum() / fov.sum() > 0.98


def test_text_on_dim_status_bar_touching_fov_removed():
    """Hồi quy: thanh trạng thái xám tối dính vào vùng ống soi không được giữ lại."""
    frame, fov = make_endoscopy_frame(h=240, w=320, text=False)
    frame[205:, :] = 35  # thanh trạng thái xám tối chạm mép dưới vùng ống soi
    cv2.putText(frame, "BN-2026-0001  05/12/2026", (6, 228), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    out = an.mask_outside_fov(frame)
    bar = np.zeros(fov.shape, bool)
    bar[205:, :] = True
    text = bar & ~fov & (frame.max(axis=2) > 200)
    assert text.sum() > 50
    assert out[text].max() == 0
    inner = cv2.erode(fov.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    assert np.array_equal(out[inner & ~bar], frame[inner & ~bar])


def test_exif_and_gps_removed(tmp_path):
    frame, _ = make_endoscopy_frame()
    exif = Image.Exif()
    exif[0x010F] = "Olympus"
    exif[0x0132] = "2026:12:05 09:41:00"
    exif.get_ifd(0x8825)[2] = (21.0, 0.0, 0.0)
    src, dst = tmp_path / "frame.jpg", tmp_path / "out" / "frame.jpg"
    Image.fromarray(frame).save(src, exif=exif)
    assert Image.open(src).getexif()

    an.anonymize_image_file(src, dst)
    with Image.open(dst) as im:
        assert dict(im.getexif()) == {}
        assert "exif" not in im.info


def test_png_text_chunks_removed(tmp_path):
    frame, _ = make_endoscopy_frame()
    info = PngImagePlugin.PngInfo()
    info.add_text("Patient", "NGUYEN VAN AN")
    src, dst = tmp_path / "frame.png", tmp_path / "out" / "frame.png"
    Image.fromarray(frame).save(src, pnginfo=info)
    assert Image.open(src).text

    an.anonymize_image_file(src, dst)
    with Image.open(dst) as im:
        assert getattr(im, "text", {}) == {}


# ---------------------------------------------------------------- CLI


def test_cli_processes_tree_and_writes_audit_log(tmp_path, monkeypatch):
    monkeypatch.setenv(an.SALT_ENV, SALT.decode())
    src = tmp_path / "raw"
    (src / "ca1").mkdir(parents=True)
    make_dicom().save_as(src / "ca1" / "img.dcm", enforce_file_format=True)
    make_dicom(burned_in="YES").save_as(src / "ca1" / "burned.dcm", enforce_file_format=True)
    Image.fromarray(make_endoscopy_frame()[0]).save(src / "ca1" / "frame.png")

    code = an.main([str(src), str(tmp_path / "anon")])

    with open(tmp_path / "anon" / "anonymize_log.csv", encoding="utf-8") as f:
        log = {r["file"].replace("\\", "/"): r for r in csv.DictReader(f)}
    assert log["ca1/img.dcm"]["status"] == "ok"
    assert log["ca1/frame.png"]["status"] == "ok"
    assert log["ca1/burned.dcm"]["status"].startswith("refused")
    assert not (tmp_path / "anon" / "ca1" / "burned.dcm").exists()
    assert code == 1
