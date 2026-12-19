"""Demo thời gian thực: camera / video → phát hiện PPE → luật an toàn → cảnh báo trên màn hình.

    python -m src.safesight.detect --source 0 --weights models/v0.1-n.pt --zones configs/zones.example.yaml
    python -m src.safesight.detect --source video.mp4 --weights models/v0.1-n.pt --save runs/demo/out.mp4

Phím: `m` bật/tắt trạng thái máy (mô phỏng), `q` hoặc Esc để thoát.
Quyền riêng tư: mặc định làm mờ vùng đầu của mọi người trước khi hiển thị và trước khi ghi video.
"""

from __future__ import annotations

import argparse
import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2

from .config import load_class_map, load_zones
from .draw import draw_overlay, violation_text
from .privacy import head_box, pixelate_regions
from .rules import AlarmDebouncer, Violation, check_frame


@dataclass
class RunStats:
    frames: int = 0
    alerts: list[tuple[float, Violation]] = field(default_factory=list)  # (giây kể từ lúc bắt đầu, vi phạm)
    fps: float = 0.0


def open_source(source: str) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(int(source) if source.isdigit() else source)
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được nguồn video: {source}")
    return cap


def check_display() -> None:
    """Báo lỗi rõ ràng nếu OpenCV đang cài là bản không có giao diện (opencv-python-headless)."""
    try:
        cv2.namedWindow("SafeSight Edge", cv2.WINDOW_NORMAL)
    except cv2.error as e:
        raise RuntimeError(
            "OpenCV hiện tại không mở được cửa sổ (đang cài bản headless). Sửa bằng:\n"
            "  pip uninstall -y opencv-python-headless opencv-python && pip install opencv-python\n"
            "hoặc chạy với --no-show --save <file.mp4>"
        ) from e


def run(
    source: str,
    detector,
    zones_path: str | Path,
    track: bool = True,
    machine_running: bool = False,
    blur: bool = True,
    save: str | Path | None = None,
    show: bool = True,
    max_frames: int | None = None,
    debounce: tuple[int, int] = (5, 8),
    alert_seconds: float = 3.0,
) -> RunStats:
    cam = load_zones(zones_path)
    if show:
        check_display()
    cap = open_source(source)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 0
    src_fps = src_fps if 1 <= src_fps <= 120 else 25.0

    zones, machine = None, {}
    debouncer = AlarmDebouncer(n=debounce[0], m=debounce[1], cooldown=int(src_fps * 10))
    shown_until: dict[Violation, int] = {}
    writer, stats = None, RunStats()
    t0 = last = time.perf_counter()
    fps_ema = None
    try:
        while max_frames is None or stats.frames < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            if zones is None:
                h, w = frame.shape[:2]
                zones = cam.scaled(w, h)
                machine = {z.name: machine_running for z in zones}
                if save:
                    Path(save).parent.mkdir(parents=True, exist_ok=True)
                    writer = cv2.VideoWriter(str(save), cv2.VideoWriter_fourcc(*"mp4v"), src_fps, (w, h))

            detections = detector.predict(frame, track=track)
            violations = check_frame(detections, zones, machine)
            for v in debouncer.update(violations):
                stats.alerts.append((time.perf_counter() - t0, v))
                shown_until[v] = stats.frames + int(src_fps * alert_seconds)
                print(f"[{time.strftime('%H:%M:%S')}] CẢNH BÁO: {violation_text(v)}")
            active = [v for v, until in shown_until.items() if until >= stats.frames]

            if blur:
                frame = pixelate_regions(frame, [head_box(d.box) for d in detections if d.name == "person"])
            now = time.perf_counter()
            inst = 1.0 / max(now - last, 1e-6)
            fps_ema = inst if fps_ema is None else 0.9 * fps_ema + 0.1 * inst
            last = now
            vis = draw_overlay(frame, detections, zones, machine, active, fps_ema)

            if writer is not None:
                writer.write(vis)
            stats.frames += 1
            if show:
                cv2.imshow("SafeSight Edge", vis)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), 27):
                    break
                if key == ord("m"):
                    state = not any(machine.values())
                    machine = {name: state for name in machine}
                    print(f"Trạng thái máy: {'CHẠY' if state else 'DỪNG'}")
    finally:
        cap.release()
        if writer is not None:
            writer.release()
        if show:
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass
    stats.fps = fps_ema or 0.0
    return stats


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="SafeSight Edge – demo phát hiện PPE thời gian thực")
    ap.add_argument("--source", default="0", help="0 = webcam, hoặc đường dẫn video / URL camera IP")
    ap.add_argument("--weights", required=True, help="File trọng số YOLO (.pt)")
    ap.add_argument("--classes", default="configs/classes.yaml")
    ap.add_argument("--dataset", default="construction-ppe", help="Nguồn dữ liệu mô hình được huấn luyện (khóa trong classes.yaml)")
    ap.add_argument("--zones", default="configs/zones.example.yaml")
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default=None, help="0 = GPU, cpu = CPU (mặc định: tự chọn)")
    ap.add_argument("--no-track", action="store_true", help="Tắt ByteTrack (mọi người dùng chung một ID)")
    ap.add_argument("--machine-on", action="store_true", help="Bắt đầu với trạng thái máy đang chạy")
    ap.add_argument("--no-blur", action="store_true", help="Không làm mờ vùng đầu (chỉ dùng khi gỡ lỗi)")
    ap.add_argument("--save", default=None, help="Ghi video kết quả (.mp4)")
    ap.add_argument("--no-show", action="store_true", help="Không mở cửa sổ hiển thị")
    args = ap.parse_args(argv)

    from .detector import Detector

    class_map = load_class_map(args.classes, args.dataset)
    detector = Detector(args.weights, class_map, conf=args.conf, imgsz=args.imgsz, device=args.device)
    stats = run(args.source, detector, args.zones, track=not args.no_track, machine_running=args.machine_on,
                blur=not args.no_blur, save=args.save, show=not args.no_show)
    print(f"\nĐã xử lý {stats.frames} khung, {len(stats.alerts)} cảnh báo, ~{stats.fps:.1f} FPS")
    if args.save:
        print(f"Video đã lưu (đã làm mờ vùng đầu): {args.save}")


if __name__ == "__main__":
    main()
