"""Pipeline ẩn danh dữ liệu nội soi cho EndoLens Edge.

Xử lý ba nguồn định danh trong dữ liệu nội soi:

1. Header DICOM: theo DICOM PS3.15 Annex E – Basic Application Level
   Confidentiality Profile (bảng E.1-1). Mỗi tag mang một mã hành động:
   X = xóa, Z = để trống, D = thay giá trị giả, U = thay UID mới (nhất quán).
   Áp dụng cả trong sequence lồng nhau; xóa toàn bộ private tag.
2. Chữ in đè trên khung hình: máy nội soi in tên, mã bệnh nhân, ngày giờ ở
   viền đen ngoài vùng ống soi. Pipeline tìm vùng ống soi (FOV) và tô đen
   mọi thứ bên ngoài.
3. Metadata ảnh JPG/PNG: EXIF (GPS, số serial máy, thời gian), chunk chữ PNG.

Mã giả (PatientID) và UID mới được sinh tất định bằng HMAC-SHA256 với salt bí
mật lấy từ biến môi trường ``ANON_SALT`` – salt không bao giờ nằm trong repo.

Cách chạy::

    ANON_SALT=<bí mật> python -m src.anonymize data/raw/<bộ> data/anon/<bộ>
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import hmac
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pydicom
from PIL import Image
from pydicom.dataset import Dataset
from pydicom.sequence import Sequence
from pydicom.uid import generate_uid

SALT_ENV = "ANON_SALT"
DICOM_EXTS = {".dcm", ".dicom"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}

# DICOM PS3.15 Annex E, bảng E.1-1 (Basic Profile). Với mã ghép như X/Z/D,
# chọn hành động mạnh nhất (X) trừ khi IOD bắt buộc phải có tag.
ANNEX_E_ACTIONS: dict[str, str] = {
    # Bệnh nhân
    "PatientName": "Z",
    "PatientID": "D",
    "PatientBirthDate": "Z",
    "PatientSex": "Z",
    "PatientBirthTime": "X",
    "PatientAge": "X",
    "PatientSize": "X",
    "PatientWeight": "X",
    "PatientAddress": "X",
    "PatientTelephoneNumbers": "X",
    "PatientMotherBirthName": "X",
    "PatientBirthName": "X",
    "OtherPatientIDs": "X",
    "OtherPatientIDsSequence": "X",
    "OtherPatientNames": "X",
    "PatientComments": "X",
    "AdditionalPatientHistory": "X",
    "EthnicGroup": "X",
    "Occupation": "X",
    "MilitaryRank": "X",
    "MedicalRecordLocator": "X",
    "PatientInsurancePlanCodeSequence": "X",
    # Cơ sở, người thực hiện
    "InstitutionName": "X",
    "InstitutionAddress": "X",
    "InstitutionalDepartmentName": "X",
    "StationName": "X",
    "DeviceSerialNumber": "X",
    "ReferringPhysicianName": "Z",
    "ReferringPhysicianAddress": "X",
    "ReferringPhysicianTelephoneNumbers": "X",
    "PerformingPhysicianName": "X",
    "PhysiciansOfRecord": "X",
    "NameOfPhysiciansReadingStudy": "X",
    "OperatorsName": "X",
    "RequestingPhysician": "X",
    "RequestAttributesSequence": "X",
    # Ca chụp, ngày giờ
    "AccessionNumber": "Z",
    "StudyID": "Z",
    "StudyDate": "Z",
    "StudyTime": "Z",
    "SeriesDate": "X",
    "SeriesTime": "X",
    "AcquisitionDate": "X",
    "AcquisitionTime": "X",
    "AcquisitionDateTime": "X",
    "ContentDate": "Z",
    "ContentTime": "Z",
    "StudyDescription": "X",
    "SeriesDescription": "X",
    "ImageComments": "X",
    # UID: thay mới, nhất quán giữa các file
    "StudyInstanceUID": "U",
    "SeriesInstanceUID": "U",
    "SOPInstanceUID": "U",
    "FrameOfReferenceUID": "U",
    "ReferencedSOPInstanceUID": "U",
    "MediaStorageSOPInstanceUID": "U",
    "IrradiationEventUID": "U",
    "SynchronizationFrameOfReferenceUID": "U",
}

DUMMY_BY_VR = {
    "DA": "19000101",
    "TM": "000000",
    "DT": "19000101000000",
    "PN": "ANONYMOUS",
    "AS": "000Y",
}

DEID_METHOD = "EndoLens anonymize.py - DICOM PS3.15 Annex E Basic Profile"
CODE_BASIC_PROFILE = ("113100", "Basic Application Confidentiality Profile")
CODE_CLEAN_PIXELS = ("113101", "Clean Pixel Data Option")


class BurnedInAnnotationError(ValueError):
    """File DICOM khai báo có chữ in đè trên ảnh: cần người kiểm tra thủ công."""


def get_salt() -> bytes:
    salt = os.environ.get(SALT_ENV, "")
    if not salt:
        raise RuntimeError(f"Thiếu biến môi trường {SALT_ENV}: không thể sinh mã giả an toàn.")
    return salt.encode()


def pseudonym(value: str, salt: bytes) -> str:
    digest = hmac.new(salt, value.encode(), hashlib.sha256).hexdigest()
    return f"ANON-{digest[:16]}"


def new_uid(old_uid: str, salt: bytes) -> str:
    return generate_uid(entropy_srcs=[salt.decode(), str(old_uid)])


# ---------------------------------------------------------------- DICOM


def _apply_action(ds: Dataset, elem, salt: bytes) -> None:
    action = ANNEX_E_ACTIONS.get(elem.keyword)
    if action is None:
        return
    if action == "X":
        del ds[elem.tag]
    elif action == "Z":
        elem.value = Sequence() if elem.VR == "SQ" else ""
    elif action == "D":
        if elem.keyword == "PatientID":
            elem.value = pseudonym(str(elem.value), salt)
        else:
            elem.value = DUMMY_BY_VR.get(elem.VR, "ANONYMIZED")
    elif action == "U":
        if elem.VM > 1:
            elem.value = [new_uid(v, salt) for v in elem.value]
        elif elem.value:
            elem.value = new_uid(elem.value, salt)


def anonymize_dataset(ds: Dataset, salt: bytes, clean_pixels: bool = False) -> Dataset:
    """Ẩn danh một Dataset DICOM tại chỗ và trả về chính nó."""
    if str(ds.get("BurnedInAnnotation", "")).upper() == "YES":
        raise BurnedInAnnotationError("BurnedInAnnotation=YES: cần kiểm tra thủ công, không tự động xử lý.")

    ds.remove_private_tags()
    ds.walk(lambda d, e: _apply_action(d, e, salt), recursive=True)

    meta = getattr(ds, "file_meta", None)
    if meta is not None and "MediaStorageSOPInstanceUID" in meta:
        meta.MediaStorageSOPInstanceUID = new_uid(meta.MediaStorageSOPInstanceUID, salt)

    codes = [CODE_BASIC_PROFILE]
    if clean_pixels and "PixelData" in ds:
        arr = ds.pixel_array
        ds.PixelData = mask_outside_fov(arr).tobytes()
        codes.append(CODE_CLEAN_PIXELS)

    ds.PatientIdentityRemoved = "YES"
    ds.DeidentificationMethod = DEID_METHOD
    items = []
    for value, meaning in codes:
        item = Dataset()
        item.CodeValue = value
        item.CodingSchemeDesignator = "DCM"
        item.CodeMeaning = meaning
        items.append(item)
    ds.DeidentificationMethodCodeSequence = Sequence(items)
    return ds


def anonymize_dicom_file(src: Path, dst: Path, salt: bytes, clean_pixels: bool = False) -> None:
    ds = pydicom.dcmread(src)
    anonymize_dataset(ds, salt, clean_pixels=clean_pixels)
    dst.parent.mkdir(parents=True, exist_ok=True)
    ds.save_as(dst, enforce_file_format=True)


# ---------------------------------------------------------- khung hình


def find_fov_mask(img: np.ndarray, threshold: int = 40, text_kernel: int = 15) -> np.ndarray:
    """Trả về mask bool của vùng ống soi (vùng sáng lớn nhất, đã lấp kín).

    Chữ in đè là nét mảnh trên viền đen: phép mở hình thái học với kernel lớn
    hơn độ dày nét chữ sẽ loại chúng, chỉ giữ khối sáng lớn của vùng ống soi.
    Ngưỡng 40 (không phải 20) vì nhiều máy nội soi có thanh trạng thái màu xám
    tối (độ sáng ~30–40) dính liền vùng ống soi; ngưỡng thấp khiến thanh này và
    chữ trên đó bị giữ lại (phát hiện trên 100 ảnh PolypDB-Việt Nam, 05/12/2026).
    """
    gray = img.max(axis=2) if img.ndim == 3 else img
    gray = cv2.GaussianBlur(gray.astype(np.uint8), (5, 5), 0)
    binary = (gray > threshold).astype(np.uint8)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (text_kernel, text_kernel))
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
    if count <= 1:
        return np.zeros(gray.shape, dtype=bool)
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    component = (labels == largest).astype(np.uint8)
    contours, _ = cv2.findContours(component, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hull = cv2.convexHull(np.vstack(contours))
    mask = np.zeros(gray.shape, dtype=np.uint8)
    cv2.fillConvexPoly(mask, hull, 1)
    return mask.astype(bool)


def mask_outside_fov(img: np.ndarray) -> np.ndarray:
    """Tô đen mọi điểm ảnh ngoài vùng ống soi (nơi máy nội soi in chữ)."""
    out = img.copy()
    out[~find_fov_mask(img)] = 0
    return out


def anonymize_image_file(src: Path, dst: Path) -> None:
    """Xóa chữ ngoài vùng ống soi và toàn bộ metadata (EXIF, chunk chữ PNG)."""
    with Image.open(src) as im:
        pixels = np.asarray(im.convert("RGB"))
    clean = Image.fromarray(mask_outside_fov(pixels))
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.suffix.lower() in {".jpg", ".jpeg"}:
        clean.save(dst, quality=95)
    else:
        clean.save(dst)


# ------------------------------------------------------------------ CLI


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def anonymize_tree(src_dir: Path, dst_dir: Path, salt: bytes, clean_pixels: bool = False) -> list[dict]:
    """Ẩn danh toàn bộ thư mục, giữ cấu trúc, ghi log kiểm toán ``anonymize_log.csv``."""
    rows = []
    for src in sorted(p for p in src_dir.rglob("*") if p.is_file()):
        ext = src.suffix.lower()
        dst = dst_dir / src.relative_to(src_dir)
        row = {"file": str(src.relative_to(src_dir)), "type": "", "status": "", "sha256_out": ""}
        try:
            if ext in DICOM_EXTS:
                row["type"] = "dicom"
                anonymize_dicom_file(src, dst, salt, clean_pixels=clean_pixels)
            elif ext in IMAGE_EXTS:
                row["type"] = "image"
                anonymize_image_file(src, dst)
            else:
                continue
            row["status"] = "ok"
            row["sha256_out"] = _sha256(dst)
        except BurnedInAnnotationError as exc:
            row["status"] = f"refused: {exc}"
        rows.append(row)

    dst_dir.mkdir(parents=True, exist_ok=True)
    with open(dst_dir / "anonymize_log.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "type", "status", "sha256_out"])
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ẩn danh dữ liệu nội soi (DICOM, JPG, PNG).")
    parser.add_argument("src", type=Path, help="Thư mục dữ liệu gốc")
    parser.add_argument("dst", type=Path, help="Thư mục đầu ra")
    parser.add_argument("--clean-pixels", action="store_true", help="Tô đen vùng ngoài ống soi cả trong ảnh DICOM")
    args = parser.parse_args(argv)

    rows = anonymize_tree(args.src, args.dst, get_salt(), clean_pixels=args.clean_pixels)
    ok = sum(r["status"] == "ok" for r in rows)
    print(f"Đã xử lý {len(rows)} file: {ok} ok, {len(rows) - ok} từ chối. Log: {args.dst / 'anonymize_log.csv'}")
    return 0 if ok == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
