"""Demo thời gian thực: camera / video → phát hiện PPE → luật an toàn → cảnh báo trên màn hình.

    python -m src.safesight.detect --source 0            # cấu hình v1.0: v0.3-s + head-check v3, ngưỡng 0,50
    python -m src.safesight.detect --source 0 --weights models/v0.3-s_int8_openvino_model --head-check models/head-check-v3_int8_openvino_model
    python -m src.safesight.detect --source video.mp4 --save runs/demo/out.mp4

Mỗi đợt vi phạm được ghi vào nhật ký `runs/events/events.db` kèm ảnh bằng chứng đã làm mờ đầu
(xem trên dashboard: `python -m src.safesight.dashboard`). Tắt bằng `--no-events`.

Phím: `m` bật/tắt trạng thái máy (mô phỏng), `q` / Esc / nút đóng cửa sổ để thoát; Ctrl+C trong terminal cũng dừng êm.
Quyền riêng tư: mặc định làm mờ vùng đầu của mọi người trước khi hiển thị và trước khi ghi video.
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import cv2

from .config import load_class_map, load_zones
from .draw import alert_lines, draw_notice, draw_overlay
from .events import violation_confidence
from .quality import QualityMonitor
from .sources import FrameSource, is_live
from .privacy import pixelate_regions, privacy_boxes
from .rules import AlarmDebouncer, Violation, check_frame

WINDOW = "SafeSight Edge"


class ResourceLogger:
    """Ghi RAM / CPU của tiến trình mỗi `every` giây ra CSV – kiểm tra rò rỉ bộ nhớ khi chạy liên tục."""

    def __init__(self, path: str | Path, every: float = 10.0):
        import psutil

        self.proc, self.every, self.path = psutil.Process(), every, Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("seconds,rss_mb,cpu_percent,frames,alerts\n", encoding="utf-8")
        self.t0 = self.next = time.perf_counter()
        self.proc.cpu_percent(None)

    def maybe_log(self, frames: int, alerts: int) -> None:
        now = time.perf_counter()
        if now < self.next:
            return
        self.next = now + self.every
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"{now - self.t0:.0f},{self.proc.memory_info().rss / 1e6:.1f},{self.proc.cpu_percent(None):.1f},"
                    f"{frames},{alerts}\n")


@dataclass
class RunStats:
    frames: int = 0
    alerts: list[tuple[float, Violation]] = field(default_factory=list)  # (giây kể từ lúc bắt đầu, vi phạm)
    fps: float = 0.0
    seconds: float = 0.0
    stopped_by_user: bool = False
    lost_events: int = 0        # số lần mất tín hiệu camera
    reconnects: int = 0
    bad_frames: int = 0
    quality_warnings: int = 0   # số lần bật cảnh báo chất lượng hình ảnh
    event_errors: int = 0       # số sự kiện không ghi được (ổ đĩa đầy, CSDL bị khóa…)


def check_display() -> None:
    """Báo lỗi rõ ràng nếu OpenCV đang cài là bản không có giao diện (opencv-python-headless)."""
    try:
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    except cv2.error as e:
        raise RuntimeError(
            "OpenCV hiện tại không mở được cửa sổ (đang cài bản headless). Sửa bằng:\n"
            "  pip uninstall -y opencv-python-headless opencv-python && pip install opencv-python\n"
            "hoặc chạy với --no-show --save <file.mp4>"
        ) from e


def log(message: str) -> None:
    print(f"{time.strftime('%H:%M:%S')}  {message}", flush=True)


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
    machine_schedule: float | None = None,
    head_check=None,
    release_seconds: float = 2.0,
    events=None,
    quality: QualityMonitor | None = None,
    opener=None,
    loop: bool = False,
    resource_log: str | Path | None = None,
    max_seconds: float | None = None,
    min_person_px: float = 0.0,
) -> RunStats:
    """`min_person_px`: chiều cao tối thiểu của người (pixel ở thang ảnh đầu vào mô hình, cạnh dài 640) để kiểm tra
    đồ bảo hộ – người nhỏ hơn ở quá xa, chỉ áp dụng luật vùng cấm.
    `events`: EventStore (hoặc None) – mỗi đợt vi phạm mới được ghi kèm ảnh bằng chứng đã làm mờ.
    `quality`: QualityMonitor (hoặc None) – báo "chất lượng hình ảnh thấp" thay vì im lặng thất bại.
    Camera mất tín hiệu → hiện "MẤT TÍN HIỆU", tự kết nối lại (sources.FrameSource), không dừng chương trình."""
    cam = load_zones(zones_path)
    if show:
        check_display()
    src = FrameSource(source, opener=opener, loop=loop) if opener else FrameSource(source, loop=loop)
    src_fps = src.fps
    res = ResourceLogger(resource_log) if resource_log else None

    zones, machine = None, {}
    debouncer = AlarmDebouncer(n=debounce[0], m=debounce[1], release=max(1, int(src_fps * release_seconds)))
    writer, stats = None, RunStats()
    live, written = is_live(source), 0  # camera trực tiếp: ghi theo đồng hồ thật để video không bị tua nhanh
    t0 = last = time.perf_counter()
    fps_ema = None
    try:
        was_lost = False
        while max_frames is None or stats.frames < max_frames:
            if max_seconds is not None and time.perf_counter() - t0 >= max_seconds:
                break
            if res is not None:
                res.maybe_log(stats.frames, len(stats.alerts))
            status, frame = src.read()
            if status == "ended":
                break
            if status == "skip":
                continue
            if status == "lost":
                if not was_lost:
                    stats.lost_events += 1
                    log("MẤT TÍN HIỆU CAMERA – đang thử kết nối lại")
                    was_lost = True
                if show:
                    cv2.imshow(WINDOW, src.placeholder())
                    key = cv2.waitKey(200) & 0xFF
                    if key in (ord("q"), 27) or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                        stats.stopped_by_user = True
                        break
                else:
                    time.sleep(0.2)
                continue
            if was_lost:
                log("Đã kết nối lại camera")
                was_lost = False
            if zones is None:
                h, w = frame.shape[:2]
                zones = cam.scaled(w, h)
                machine = {z.name: machine_running for z in zones}
                min_h = min_person_px * max(w, h) / 640  # đổi từ thang 640 sang pixel của khung hình
                if save:
                    Path(save).parent.mkdir(parents=True, exist_ok=True)
                    writer = cv2.VideoWriter(str(save), cv2.VideoWriter_fourcc(*"mp4v"), src_fps, (w, h))

            if machine_schedule:
                # Mô phỏng chu kỳ máy: dừng `machine_schedule` giây rồi chạy `machine_schedule` giây, lặp lại
                state = int(stats.frames / src_fps // machine_schedule) % 2 == 1
                if state != any(machine.values()):
                    machine = {name: state for name in machine}
                    log(f"Máy: {'ĐANG CHẠY' if state else 'DỪNG'} (theo lịch)")
            detections = detector.predict(frame, track=track)
            if head_check is not None:
                detections = head_check(frame, detections)
            new = debouncer.update(check_frame(detections, zones, machine, min_person_height=min_h))
            confidences = {v: violation_confidence(v, detections) for v in debouncer.active}
            if new:
                stats.alerts += [(time.perf_counter() - t0, v) for v in new]
                for line in alert_lines(new, confidences):
                    log(f"CẢNH BÁO  {line}")
                if events is not None:
                    for v in new:
                        try:
                            events.add(v, cam.camera, detections, frame)  # tự làm mờ đầu trước khi ghi
                        except (OSError, sqlite3.Error) as err:  # ổ đĩa đầy, CSDL bị khóa… → không dừng giám sát
                            stats.event_errors += 1
                            log(f"LỖI: không ghi được sự kiện ({err}) – cảnh báo vẫn hiển thị")
            if quality is not None and quality.update(frame):
                if quality.active:
                    stats.quality_warnings += 1
                    log(f"CẢNH BÁO HỆ THỐNG  {quality.message}")
                else:
                    log("Chất lượng hình ảnh đã trở lại bình thường")

            if blur:
                frame = pixelate_regions(frame, privacy_boxes(detections, frame.shape[0]))
            now = time.perf_counter()
            inst = 1.0 / max(now - last, 1e-6)
            fps_ema = inst if fps_ema is None else 0.9 * fps_ema + 0.1 * inst
            last = now
            vis = draw_overlay(frame, detections, zones, machine, debouncer.active, fps_ema, confidences)
            if quality is not None and quality.active:
                vis = draw_notice(vis, quality.message)

            if writer is not None:
                # File video: mỗi khung ghi một lần. Camera: xử lý chậm hơn FPS camera → lặp khung cho khớp thời gian thật
                copies = max(0, int((now - t0) * src_fps) + 1 - written) if live else 1
                for _ in range(copies):
                    writer.write(vis)
                written += copies
            stats.frames += 1
            if show:
                cv2.imshow(WINDOW, vis)
                key = cv2.waitKey(1) & 0xFF
                closed = cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1
                if key in (ord("q"), 27) or closed:
                    stats.stopped_by_user = True
                    break
                if key == ord("m"):
                    state = not any(machine.values())
                    machine = {name: state for name in machine}
                    log(f"Máy: {'ĐANG CHẠY' if state else 'DỪNG'}")
    except KeyboardInterrupt:
        stats.stopped_by_user = True
    finally:
        stats.reconnects, stats.bad_frames = src.reconnects, src.bad_frames
        src.release()
        if writer is not None:
            writer.release()
        if show:
            try:
                cv2.destroyAllWindows()
            except cv2.error:
                pass
    stats.fps = fps_ema or 0.0
    stats.seconds = time.perf_counter() - t0
    return stats


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="SafeSight Edge – demo phát hiện PPE thời gian thực")
    ap.add_argument("--source", default="0", help="0 = webcam, hoặc đường dẫn video / URL camera IP")
    ap.add_argument("--weights", default="models/v0.3-s.pt",
                    help="File trọng số YOLO (.pt / OpenVINO), mặc định v0.3-s (docs/experiments/p5-v03.md)")
    ap.add_argument("--classes", default="configs/classes.yaml")
    ap.add_argument("--dataset", default="construction-ppe", help="Nguồn dữ liệu mô hình được huấn luyện (khóa trong classes.yaml)")
    ap.add_argument("--zones", default="configs/zones.example.yaml")
    ap.add_argument("--conf", type=float, default=0.35)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default=None, help="0 = GPU, cpu = CPU (mặc định: tự chọn)")
    ap.add_argument("--no-track", action="store_true", help="Tắt ByteTrack (mọi người dùng chung một ID)")
    ap.add_argument("--machine-on", action="store_true", help="Bắt đầu với trạng thái máy đang chạy")
    ap.add_argument("--machine-schedule", type=float, default=None, metavar="GIÂY",
                    help="Tự đổi trạng thái máy mỗi GIÂY giây theo thời gian video (dừng → chạy → dừng ...), dùng cho demo")
    ap.add_argument("--no-blur", action="store_true", help="Không làm mờ vùng đầu (chỉ dùng khi gỡ lỗi)")
    ap.add_argument("--head-check", default="models/head-check-v3.pt", metavar="WEIGHTS",
                    help="Bộ phân loại kiểm tra lại vùng đầu (.pt / OpenVINO); 'none' = tắt, chỉ dùng detector")
    # Mặc định = cấu hình v1.0 chọn trên val theo tiêu chí định trước ở A5 (tối đa specificity với sensitivity ≥ 0,95):
    # v0.3-s + head-check v3, ngưỡng 0,50 (docs/experiments/p5-issues.md mục 5; v2 + 0,70 ở p5-v03.md). A5: v0.2-s + v1, 0,30.
    ap.add_argument("--head-threshold", type=float, default=0.50, help="Xác suất có mũ tối thiểu để coi là đội mũ bảo hộ")
    ap.add_argument("--head-mode", choices=["and", "or", "override"], default="override",
                    help="Kết hợp với detector: and = cả hai đồng ý mới là có mũ (ưu tiên an toàn), "
                         "or = một bên nói có là đủ (ít báo nhầm), override = chỉ dùng head-check")
    ap.add_argument("--events", default="runs/events/events.db", help="Nhật ký vi phạm SQLite")
    ap.add_argument("--no-events", action="store_true", help="Không ghi nhật ký vi phạm")
    ap.add_argument("--no-quality", action="store_true", help="Tắt giám sát chất lượng hình ảnh")
    ap.add_argument("--loop", action="store_true", help="File video: phát lặp lại (test chạy liên tục)")
    # 80 px ở thang 640 ≈ đầu 12 px: dưới mức này head-check / detector không tin cậy (A6 mục 4.2); bỏ 4,7% vi phạm
    # SH17-test ở rất xa, giảm ~40% báo nhầm trên video tuân thủ (A6 mục 4.3). Luật vùng cấm vẫn áp dụng mọi khoảng cách.
    ap.add_argument("--min-person", type=float, default=80.0,
                    help="Chiều cao tối thiểu của người (pixel ở thang 640) để kiểm tra đồ bảo hộ; 0 = luôn kiểm tra")
    ap.add_argument("--minutes", type=float, default=None, help="Dừng sau N phút")
    ap.add_argument("--resource-log", default=None, help="Ghi RAM / CPU mỗi 10 giây ra file CSV")
    ap.add_argument("--save", default=None, help="Ghi video kết quả (.mp4)")
    ap.add_argument("--no-show", action="store_true", help="Không mở cửa sổ hiển thị")
    args = ap.parse_args(argv)

    from .detector import Detector

    try:
        class_map = load_class_map(args.classes, args.dataset)
        detector = Detector(args.weights, class_map, conf=args.conf, imgsz=args.imgsz, device=args.device)
        head_check = None
        if args.head_check.lower() == "none":
            args.head_check = None
        if args.head_check:
            from .head_check import HeadCheck, HeadClassifier

            head_check = HeadCheck(HeadClassifier(args.head_check, device=args.device), threshold=args.head_threshold,
                                   mode=args.head_mode)
    except (FileNotFoundError, ValueError) as err:  # thiếu / sai file mô hình hoặc cấu hình → báo rõ, không traceback
        print(f"LỖI: {err}\nKiểm tra đường dẫn --weights / --head-check / --classes (mô hình nằm trong models/).",
              file=sys.stderr)
        sys.exit(2)
    events = None
    if not args.no_events:
        from .events import EventStore

        events = EventStore(args.events)
    print("SafeSight Edge – demo phát hiện PPE")
    print(f"  Mô hình : {args.weights}  (ngưỡng {args.conf}, imgsz {args.imgsz})")
    print(f"  Head-check: {args.head_check + f' (ngưỡng {args.head_threshold}, kết hợp {args.head_mode})' if args.head_check else 'tắt'}")
    print(f"  Nhật ký : {'tắt' if events is None else args.events}")
    print(f"  Nguồn   : {'webcam ' + args.source if args.source.isdigit() else args.source}")
    print(f"  Vùng    : {args.zones}  ·  máy {'đang chạy' if args.machine_on else 'dừng'} lúc bắt đầu")
    print(f"  Riêng tư: {'TẮT làm mờ (gỡ lỗi)' if args.no_blur else 'làm mờ vùng đầu'}"
          + (f"  ·  ghi video: {args.save}" if args.save else ""))
    if not args.no_show:
        print("  Phím    : [m] bật/tắt máy · [q] / Esc / đóng cửa sổ để thoát")
    print()

    stats = run(args.source, detector, args.zones, track=not args.no_track, machine_running=args.machine_on,
                machine_schedule=args.machine_schedule, head_check=head_check, events=events,
                quality=None if args.no_quality else QualityMonitor(), loop=args.loop, min_person_px=args.min_person,
                resource_log=args.resource_log, max_seconds=args.minutes * 60 if args.minutes else None,
                blur=not args.no_blur, save=args.save, show=not args.no_show)
    print()
    log(f"{'Đã dừng' if stats.stopped_by_user else 'Hết video'}: {stats.frames} khung trong {stats.seconds:.0f} giây, "
        f"~{stats.fps:.1f} FPS, {len(stats.alerts)} cảnh báo")
    if stats.lost_events or stats.bad_frames or stats.quality_warnings or stats.event_errors:
        log(f"Sự cố: mất tín hiệu {stats.lost_events} lần (kết nối lại {stats.reconnects}), khung hỏng {stats.bad_frames}, "
            f"cảnh báo chất lượng hình ảnh {stats.quality_warnings} lần, sự kiện không ghi được {stats.event_errors}")
    if args.save:
        log(f"Video đã lưu (đã làm mờ vùng đầu): {args.save}")


if __name__ == "__main__":
    main()
