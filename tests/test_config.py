from pathlib import Path

import pytest

from src.safesight.config import ConfigError, load_class_map, load_zones
from src.safesight.rules import Detection, check_frame

CONFIGS = Path(__file__).resolve().parents[1] / "configs"


def write(tmp_path, text, name="cfg.yaml"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_construction_ppe_class_map():
    cm = load_class_map(CONFIGS / "classes.yaml", "construction-ppe")
    assert cm.to_project("Person") == "person"
    assert cm.to_project("no_goggle") == "no_goggles"
    assert cm.to_project("boots") is None  # bị bỏ qua
    assert cm.to_project("unknown") is None
    assert "forklift" in cm.project_classes


def test_every_construction_ppe_class_is_mapped_or_ignored():
    from src.safesight.data.dataset_stats import load_names

    cm = load_class_map(CONFIGS / "classes.yaml", "construction-ppe")
    for name in load_names(CONFIGS / "data" / "construction-ppe.yaml"):
        assert name in cm.mapping or name in cm.ignored, name


def test_unknown_source_and_bad_mapping(tmp_path):
    with pytest.raises(ConfigError, match="không có nguồn"):
        load_class_map(CONFIGS / "classes.yaml", "sh17")
    bad = write(tmp_path, "project_classes: [person]\nsources:\n  x:\n    map: {Person: human}\n")
    with pytest.raises(ConfigError, match="không có trong project_classes"):
        load_class_map(bad, "x")


def test_example_zones_load_and_scale():
    cm = load_class_map(CONFIGS / "classes.yaml", "construction-ppe")
    cam = load_zones(CONFIGS / "zones.example.yaml", cm.project_classes)
    assert cam.frame_size == (1280, 720)
    zone = cam.zones[0]
    assert zone.required_ppe == frozenset({"helmet", "vest"}) and zone.no_entry_when_running
    half = cam.scaled(640, 360)[0]
    assert half.polygon[0] == (0.0, 180.0) and half.polygon[2] == (640.0, 360.0)


def test_scaled_zone_works_with_rules():
    cam = load_zones(CONFIGS / "zones.example.yaml")
    zones = cam.scaled(640, 360)
    worker = Detection("person", 0.9, (300, 150, 340, 350), track_id=1)  # chân ở nửa dưới khung
    kinds = {v.kind for v in check_frame([worker], zones, {"khu-may-dap": True})}
    assert kinds == {"intrusion", "missing:helmet", "missing:vest"}


@pytest.mark.parametrize("zones_yaml, message", [
    ("frame_size: [640]\nzones: []", "frame_size"),
    ("frame_size: [640, 480]\nzones: []", "ít nhất một vùng"),
    ("frame_size: [640, 480]\nzones:\n  - name: a\n    polygon: [[0,0],[1,1]]", "ít nhất 3 điểm"),
    ("frame_size: [640, 480]\nzones:\n  - name: a\n    polygon: [[0,0],[1,1],[x,1]]", "điểm không hợp lệ"),
    ("frame_size: [640, 480]\nzones:\n  - name: a\n    polygon: [[0,0],[1,0],[1,1]]\n    required_ppe: [cape]", "PPE không hỗ trợ"),
    ("frame_size: [640, 480]\nzones:\n  - {name: a, polygon: [[0,0],[1,0],[1,1]]}\n  - {name: a, polygon: [[0,0],[1,0],[1,1]]}", "trùng tên"),
])
def test_invalid_zone_files(tmp_path, zones_yaml, message):
    with pytest.raises(ConfigError, match=message):
        load_zones(write(tmp_path, zones_yaml))


def test_missing_file():
    with pytest.raises(ConfigError, match="Không tìm thấy"):
        load_zones("does/not/exist.yaml")
