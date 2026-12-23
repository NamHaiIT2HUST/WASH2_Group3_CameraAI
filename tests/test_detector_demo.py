from pathlib import Path

import cv2
import numpy as np
import pytest

from src.safesight.config import load_class_map
from src.safesight.detect import run
from src.safesight.detector import Detector
from src.safesight.draw import alert_lines, draw_overlay, strip_accents
from src.safesight.rules import Detection, Violation, Zone

CONFIGS = Path(__file__).resolve().parents[1] / "configs"
CLASS_MAP = load_class_map(CONFIGS / "classes.yaml", "construction-ppe")
# Thứ tự lớp như Construction-PPE
NAMES = {0: "helmet", 1: "gloves", 2: "vest", 3: "boots", 4: "goggles", 5: "Person", 6: "no_helmet",
         7: "no_goggle", 8: "no_gloves", 9: "no_boots", 10: "forklift", 11: "no_vest"}


class FakeBoxes:
    def __init__(self, rows, with_ids):
        arr = np.array(rows, dtype=np.float32).reshape(-1, 6)  # x1 y1 x2 y2 conf cls
        self.xyxy, self.conf, self.cls = arr[:, :4], arr[:, 4], arr[:, 5]
        self.id = np.arange(1, len(arr) + 1) if with_ids and len(arr) else None


class FakeResult:
    def __init__(self, boxes):
        self.boxes = boxes


class FakeModel:
    """Giả lập YOLO: luôn trả về cùng một danh sách hộp, ghi lại cách được gọi."""

    names = NAMES

    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def predict(self, frame, **kw):
        self.calls.append(("predict", kw))
        return [FakeResult(FakeBoxes(self.rows, with_ids=False))]

    def track(self, frame, **kw):
        self.calls.append(("track", kw))
        return [FakeResult(FakeBoxes(self.rows, with_ids=True))]


# Người đứng ở nửa dưới khung 640x360, không đội mũ (có lớp no_helmet), có áo; kèm 1 ủng và 1 hộp tin cậy thấp
ROWS = [
    [300, 150, 340, 350, 0.90, 5],   # Person
    [305, 150, 335, 170, 0.80, 6],   # no_helmet
    [302, 200, 338, 280, 0.85, 2],   # vest
    [305, 330, 335, 350, 0.70, 3],   # boots -> bỏ qua
    [10, 10, 20, 20, 0.10, 0],       # helmet tin cậy thấp -> lọc
]


def test_detector_maps_filters_and_tracks():
    model = FakeModel(ROWS)
    det = Detector(None, CLASS_MAP, conf=0.35, model=model)
    out = det.predict(np.zeros((360, 640, 3), np.uint8))
    assert [d.name for d in out] == ["person", "no_helmet", "vest"]
    assert all(d.track_id is None for d in out)
    tracked = det.predict(np.zeros((360, 640, 3), np.uint8), track=True)
    assert [d.track_id for d in tracked] == [1, 2, 3]
    assert model.calls[1][0] == "track" and model.calls[1][1]["persist"] is True


def test_detector_empty_and_errors():
    assert Detector(None, CLASS_MAP, model=FakeModel([])).predict(np.zeros((8, 8, 3), np.uint8)) == []
    with pytest.raises(ValueError, match="weights"):
        Detector(None, CLASS_MAP)
    with pytest.raises(FileNotFoundError):
        Detector("missing.pt", CLASS_MAP)

    class OtherModel(FakeModel):
        names = {0: "cat"}

    with pytest.raises(ValueError, match="chưa có trong classes.yaml"):
        Detector(None, CLASS_MAP, model=OtherModel([]))


def test_draw_overlay_and_texts():
    frame = np.zeros((360, 640, 3), np.uint8)
    zone = Zone("khu-may", ((0, 180), (640, 180), (640, 360), (0, 360)), frozenset({"helmet"}), True)
    dets = [Detection("person", 0.9, (300, 150, 340, 350), 7), Detection("no_helmet", 0.8, (305, 150, 335, 170))]
    alert = Violation(7, "missing:helmet", "khu-may")
    out = draw_overlay(frame, dets, [zone], {"khu-may": True}, [alert], fps=12.3)
    assert out.shape == frame.shape and out.any()
    assert draw_overlay(np.zeros((100, 100, 3), np.uint8), [], [], {}, []).shape == (100, 100, 3)
    assert alert_lines([alert, Violation(7, "intrusion", "khu-may"), Violation(7, "missing:vest", "khu-may")]) == [
        "Người #7 · khu-may · thiếu mũ bảo hộ, áo phản quang · vào vùng cấm khi máy chạy"]
    assert alert_lines([alert], {alert: 0.42}) == ["Người #7 · khu-may · thiếu mũ bảo hộ · tin cậy 0.42 (cần người xem)"]
    assert strip_accents("Đi vào vùng cấm") == "Di vao vung cam"


def _make_video(path, frames=12, fps=10):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), fps, (640, 360))
    for _ in range(frames):
        writer.write(np.full((360, 640, 3), 120, np.uint8))
    writer.release()


def test_run_raises_alerts_and_saves_video(tmp_path):
    video = tmp_path / "in.avi"
    _make_video(video)
    det = Detector(None, CLASS_MAP, model=FakeModel(ROWS))
    out = tmp_path / "out.mp4"
    stats = run(str(video), det, CONFIGS / "zones.example.yaml", machine_running=True,
                save=out, show=False, debounce=(3, 5))
    assert stats.frames == 12
    kinds = sorted(v.kind for _, v in stats.alerts)
    assert kinds == ["intrusion", "missing:helmet"]  # vi phạm kéo dài cả video → mỗi loại báo đúng 1 lần
    cap = cv2.VideoCapture(str(out))
    assert cap.isOpened() and int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) == 12
    cap.release()


def test_run_logs_events_with_blurred_snapshots(tmp_path):
    from src.safesight.events import EventStore

    video = tmp_path / "in.avi"
    _make_video(video)
    store = EventStore(tmp_path / "events.db")
    det = Detector(None, CLASS_MAP, model=FakeModel(ROWS))
    run(str(video), det, CONFIGS / "zones.example.yaml", machine_running=True, show=False, debounce=(3, 5),
        events=store)
    evs = {e["kind"]: e for e in store.list()}
    assert set(evs) == {"intrusion", "missing:helmet"}
    from src.safesight.calibration import display_conf

    assert evs["missing:helmet"]["confidence"] == pytest.approx(display_conf(0.80))  # hộp no_helmet, đã hiệu chỉnh
    assert evs["intrusion"]["severity"] == "nghiêm trọng" and evs["intrusion"]["camera"] == "cam-01"
    assert all(Path(e["snapshot"]).exists() for e in evs.values())


def test_run_machine_off_only_missing_ppe(tmp_path):
    video = tmp_path / "in.avi"
    _make_video(video, frames=6)
    det = Detector(None, CLASS_MAP, model=FakeModel(ROWS))
    stats = run(str(video), det, CONFIGS / "zones.example.yaml", machine_running=False, show=False, debounce=(3, 5))
    assert [v.kind for _, v in stats.alerts] == ["missing:helmet"]


def test_run_bad_source():
    with pytest.raises(RuntimeError, match="Không mở được"):
        run("does-not-exist.mp4", None, CONFIGS / "zones.example.yaml", show=False)


def test_run_machine_schedule_toggles_by_video_time(tmp_path):
    video = tmp_path / "in.avi"
    _make_video(video, frames=20, fps=10)  # 2 giây
    det = Detector(None, CLASS_MAP, model=FakeModel(ROWS))
    stats = run(str(video), det, CONFIGS / "zones.example.yaml", show=False, debounce=(3, 5), machine_schedule=1.0)
    first = {v.kind: t for t, v in stats.alerts}
    assert set(first) == {"missing:helmet", "intrusion"}  # máy chỉ chạy từ giây thứ 1 → có cảnh báo xâm nhập


def test_is_live():
    from src.safesight.sources import is_live

    assert is_live("0") and is_live("rtsp://cam/1") and not is_live("video.mp4")


def test_run_survives_camera_loss_and_event_write_errors(tmp_path):
    from tests.test_sources_quality import FakeCap

    frame = np.full((360, 640, 3), 120, np.uint8)
    caps = [FakeCap([frame] * 6 + [False]), FakeCap([frame] * 6)]  # camera rơi rồi cắm lại

    class BrokenStore:
        def add(self, *a, **k):
            raise OSError("No space left on device")

    det = Detector(None, CLASS_MAP, model=FakeModel(ROWS))
    stats = run("0", det, CONFIGS / "zones.example.yaml", machine_running=True, show=False, debounce=(3, 5),
                events=BrokenStore(), opener=lambda s: caps.pop(0) if caps else FakeCap([], opened=False),
                max_frames=12)
    assert stats.frames == 12 and stats.lost_events == 1 and stats.reconnects == 1
    assert stats.event_errors == 2 and {v.kind for _, v in stats.alerts} == {"intrusion", "missing:helmet"}


def test_run_shows_quality_warning():
    from src.safesight.quality import QualityMonitor
    from tests.test_sources_quality import FakeCap

    dark = np.zeros((360, 640, 3), np.uint8)
    det = Detector(None, CLASS_MAP, model=FakeModel([]))
    q = QualityMonitor(every=1, window=3, need=2)
    stats = run("v.mp4", det, CONFIGS / "zones.example.yaml", show=False, quality=q,
                opener=lambda s: FakeCap([dark] * 5))
    assert stats.quality_warnings == 1 and q.active and "quá tối" in q.message


def test_main_reports_missing_model_cleanly(capsys):
    from src.safesight.detect import main

    with pytest.raises(SystemExit) as e:
        main(["--weights", "models/does-not-exist.pt", "--no-show"])
    assert e.value.code == 2 and "LỖI" in capsys.readouterr().err
