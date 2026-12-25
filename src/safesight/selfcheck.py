"""Tự kiểm tra trước khi demo / sau khi cài: môi trường, trọng số, webcam, và chạy thử toàn bộ pipeline.

    python -m src.safesight.selfcheck                 # đầy đủ
    python -m src.safesight.selfcheck --no-camera     # máy không có webcam
    python -m src.safesight.selfcheck --video clip.mp4

Mỗi mục in OK / CẢNH BÁO / LỖI kèm cách sửa. Mã thoát 1 nếu có LỖI (dùng trong scripts/setup.sh).
Chạy thử pipeline dùng video tổng hợp (không có người, không có mặt) nếu không truyền --video.
"""

from __future__ import annotations

import argparse
import importlib
import platform
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

OK, WARN, FAIL = "OK", "CẢNH BÁO", "LỖI"
DETECTOR = "models/v0.3-s.pt"
HEAD = "models/head-check-v3.pt"
EDGE = ("models/v0.3-s_int8_openvino_model", "models/head-check-v3_int8_openvino_model")
FETCH = "chạy: python -m src.safesight.release fetch (hoặc bash scripts/setup.sh)"


@dataclass
class Check:
    name: str
    status: str
    detail: str = ""
    fix: str = ""


def check_python(version=sys.version_info) -> Check:
    v = f"{version[0]}.{version[1]}"
    if tuple(version[:2]) >= (3, 10):
        return Check("Python", OK, v)
    return Check("Python", FAIL, v, "cần Python ≥ 3.10")


def check_packages(importer=importlib.import_module) -> list[Check]:
    out = []
    for mod, pip, need in (("numpy", "numpy", True), ("cv2", "opencv-python", True), ("yaml", "pyyaml", True),
                           ("ultralytics", "ultralytics", True), ("lap", "lap", True),
                           ("openvino", "openvino", False)):
        try:
            m = importer(mod)
            out.append(Check(f"Thư viện {pip}", OK, str(getattr(m, "__version__", ""))))
        except Exception:  # noqa: BLE001 – lỗi import nào cũng báo như nhau
            out.append(Check(f"Thư viện {pip}", FAIL if need else WARN, "chưa cài",
                             "pip install -r requirements-ml.txt"
                             + ("" if need else " (chỉ cần khi chạy bản INT8 trên CPU)")))
    return out


def check_gui() -> Check:
    import cv2

    try:
        cv2.namedWindow("selfcheck", cv2.WINDOW_NORMAL)
        cv2.destroyWindow("selfcheck")
        return Check("OpenCV có cửa sổ", OK, cv2.__version__)
    except cv2.error:
        return Check("OpenCV có cửa sổ", WARN, "đang cài bản headless",
                     "pip uninstall -y opencv-python-headless opencv-python && pip install opencv-python "
                     "(hoặc chạy demo với --no-show --save out.mp4)")


def check_files(root: Path = Path(".")) -> list[Check]:
    out = []
    for p, what in ((DETECTOR, "Trọng số detector v0.3-s"), (HEAD, "Trọng số head-check v3")):
        f = root / p
        out.append(Check(what, OK, f"{p} ({f.stat().st_size / 1e6:.1f} MB)") if f.exists()
                   else Check(what, FAIL, f"không thấy {p}", FETCH))
    missing = [p for p in EDGE if not (root / p).exists()]
    out.append(Check("Bản OpenVINO INT8 (CPU / thiết bị biên)", WARN if missing else OK,
                     ("thiếu " + ", ".join(missing)) if missing else "đủ", FETCH if missing else ""))
    lock = root / "configs/models.lock.json"
    if lock.exists() and not missing and all(c.status == OK for c in out[:2]):
        from .release import verify

        problems = verify(root / "models", lock)
        out.append(Check("SHA-256 trọng số", WARN if problems else OK,
                         "; ".join(problems) if problems else "khớp configs/models.lock.json",
                         FETCH if problems else ""))
    for p in ("configs/classes.yaml", "configs/zones.example.yaml"):
        out.append(Check(f"Cấu hình {p}", OK if (root / p).exists() else FAIL, "",
                         "" if (root / p).exists() else "chạy từ thư mục gốc của repo (git clone đầy đủ)"))
    return out


def check_camera(index: int = 0, opener=None) -> Check:
    import cv2

    cap = (opener or cv2.VideoCapture)(index)
    try:
        ok, frame = cap.read() if cap.isOpened() else (False, None)
    finally:
        cap.release()
    if ok and frame is not None:
        return Check(f"Webcam {index}", OK, f"{frame.shape[1]}×{frame.shape[0]}")
    return Check(f"Webcam {index}", WARN, "không mở được",
                 "kiểm tra webcam / quyền truy cập camera, hoặc demo bằng file video: --source clip.mp4")


def synthetic_video(path: Path, frames: int = 30, size=(640, 360)) -> Path:
    """Video ngắn có vật thể chuyển động, không có người (không lưu mặt ai)."""
    import cv2
    import numpy as np

    w = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 15, size)
    for i in range(frames):
        img = np.full((size[1], size[0], 3), 90, np.uint8)
        cv2.rectangle(img, (40 + 12 * i, 120), (140 + 12 * i, 260), (40, 160, 230), -1)
        w.write(img)
    w.release()
    return path


def check_pipeline(video: str | None, device=None, frames: int = 30) -> Check:
    from .config import load_class_map
    from .detect import run
    from .detector import Detector
    from .events import EventStore
    from .head_check import HeadCheck, HeadClassifier
    from .quality import QualityMonitor

    with tempfile.TemporaryDirectory() as tmp:
        src = video or str(synthetic_video(Path(tmp) / "selfcheck.mp4", frames))
        try:
            det = Detector(DETECTOR, load_class_map("configs/classes.yaml", "construction-ppe"), device=device)
            head = HeadCheck(HeadClassifier(HEAD, device=device), threshold=0.50, mode="override")
            t = time.perf_counter()
            stats = run(src, det, "configs/zones.example.yaml", show=False, head_check=head, max_frames=frames,
                        events=EventStore(Path(tmp) / "events.db"), quality=QualityMonitor(), min_person_px=80)
            secs = time.perf_counter() - t
        except Exception as err:  # noqa: BLE001 – báo mọi lỗi pipeline thay vì traceback
            return Check("Chạy thử pipeline", FAIL, f"{type(err).__name__}: {err}",
                         "xem lỗi ở trên; kiểm tra trọng số và thư viện")
    if stats.frames == 0:
        return Check("Chạy thử pipeline", FAIL, f"không đọc được khung nào từ {src}", "kiểm tra file video")
    fps = stats.frames / secs if secs else 0
    return Check("Chạy thử pipeline", OK if fps >= 5 else WARN,
                 f"{stats.frames} khung, ~{fps:.1f} FPS (kể cả nạp mô hình), {len(stats.alerts)} cảnh báo",
                 "" if fps >= 5 else "máy chậm: thử bản INT8 --weights models/v0.3-s_int8_openvino_model")


def report(checks: list[Check], out=print) -> int:
    width = max(len(c.name) for c in checks)
    for c in checks:
        out(f"[{c.status:^8}] {c.name:<{width}}  {c.detail}")
        if c.fix and c.status != OK:
            out(f"{'':12}{'':<{width}}  → {c.fix}")
    fails = sum(c.status == FAIL for c in checks)
    warns = sum(c.status == WARN for c in checks)
    out("")
    out("Sẵn sàng chạy demo." if not fails else f"{fails} lỗi cần sửa trước khi chạy demo.")
    if warns:
        out(f"{warns} cảnh báo (vẫn chạy được, xem gợi ý ở trên).")
    return 1 if fails else 0


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="SafeSight Edge – tự kiểm tra cài đặt")
    ap.add_argument("--no-camera", action="store_true", help="Bỏ qua kiểm tra webcam")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--video", default=None, help="Chạy thử pipeline trên video này thay vì video tổng hợp")
    ap.add_argument("--device", default=None)
    args = ap.parse_args(argv)

    print(f"SafeSight Edge – tự kiểm tra ({platform.system()} {platform.release()}, {platform.machine()})\n")
    checks = [check_python(), *check_packages()]
    core_ok = all(c.status != FAIL for c in checks)
    if core_ok:
        checks.append(check_gui())
    checks += check_files()
    if core_ok and not args.no_camera:
        checks.append(check_camera(args.camera))
    if all(c.status != FAIL for c in checks):
        print("Đang chạy thử pipeline …", flush=True)
        checks.append(check_pipeline(args.video, args.device))
    else:
        checks.append(Check("Chạy thử pipeline", WARN, "bỏ qua vì còn lỗi ở trên"))
    sys.exit(report(checks))


if __name__ == "__main__":
    main()
