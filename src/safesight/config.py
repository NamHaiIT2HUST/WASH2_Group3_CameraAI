"""Đọc và kiểm tra cấu hình: bộ lớp (`configs/classes.yaml`) và vùng giám sát (`configs/zones*.yaml`)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .rules import PERSON_CLASSES, PPE_BODY_REGION, Zone


class ConfigError(ValueError):
    """Cấu hình sai; thông báo nói rõ file và trường bị lỗi."""


def _read_yaml(path: str | Path) -> dict:
    path = Path(path)
    if not path.is_file():
        raise ConfigError(f"Không tìm thấy file cấu hình: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: nội dung phải là một bảng YAML (key: value)")
    return data


# ---------------------------------------------------------------- lớp

@dataclass(frozen=True)
class ClassMap:
    """Ánh xạ tên lớp của một dataset sang bộ lớp dự án."""

    project_classes: tuple[str, ...]
    mapping: dict[str, str]
    ignored: frozenset[str]

    def to_project(self, source_name: str) -> str | None:
        """Tên lớp dự án, hoặc None nếu lớp bị bỏ qua / không có trong bảng."""
        if source_name in self.ignored:
            return None
        return self.mapping.get(source_name)


def load_class_map(path: str | Path, source: str) -> ClassMap:
    data = _read_yaml(path)
    project = data.get("project_classes")
    if not isinstance(project, list) or not project:
        raise ConfigError(f"{path}: thiếu danh sách `project_classes`")
    project = tuple(str(c) for c in project)

    sources = data.get("sources") or {}
    if source not in sources or not isinstance(sources[source], dict):
        known = ", ".join(sorted(sources)) or "(trống)"
        raise ConfigError(f"{path}: không có nguồn dữ liệu `{source}`; các nguồn hiện có: {known}")

    spec = sources[source]
    mapping = {str(k): str(v) for k, v in (spec.get("map") or {}).items()}
    ignored = frozenset(str(c) for c in (spec.get("ignore") or []))
    unknown = sorted(set(mapping.values()) - set(project))
    if unknown:
        raise ConfigError(f"{path}: `{source}` ánh xạ sang lớp không có trong project_classes: {unknown}")
    overlap = sorted(set(mapping) & ignored)
    if overlap:
        raise ConfigError(f"{path}: `{source}` có lớp vừa được ánh xạ vừa bị bỏ qua: {overlap}")
    return ClassMap(project, mapping, ignored)


# ---------------------------------------------------------------- vùng

@dataclass(frozen=True)
class CameraConfig:
    camera: str
    frame_size: tuple[int, int]  # (rộng, cao) mà tọa độ đa giác đang dùng
    zones: tuple[Zone, ...]

    def scaled(self, width: int, height: int) -> list[Zone]:
        """Vùng có tọa độ co giãn theo kích thước khung hình thật."""
        sx, sy = width / self.frame_size[0], height / self.frame_size[1]
        return [
            Zone(z.name, tuple((x * sx, y * sy) for x, y in z.polygon), z.required_ppe, z.no_entry_when_running)
            for z in self.zones
        ]


def _parse_polygon(raw, where: str) -> tuple[tuple[float, float], ...]:
    if not isinstance(raw, list) or len(raw) < 3:
        raise ConfigError(f"{where}: `polygon` cần ít nhất 3 điểm [x, y]")
    points = []
    for p in raw:
        if not (isinstance(p, (list, tuple)) and len(p) == 2 and all(isinstance(v, (int, float)) for v in p)):
            raise ConfigError(f"{where}: điểm không hợp lệ {p!r}, cần dạng [x, y]")
        points.append((float(p[0]), float(p[1])))
    return tuple(points)


def load_zones(path: str | Path, project_classes: tuple[str, ...] | None = None) -> CameraConfig:
    """Đọc file vùng. Nếu truyền `project_classes`, kiểm tra PPE bắt buộc có trong bộ lớp."""
    data = _read_yaml(path)
    size = data.get("frame_size")
    if not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) and v > 0 for v in size)):
        raise ConfigError(f"{path}: `frame_size` phải là [rộng, cao] số nguyên dương")

    allowed_ppe = set(PPE_BODY_REGION)
    if project_classes is not None:
        allowed_ppe &= set(project_classes) - PERSON_CLASSES

    raw_zones = data.get("zones")
    if not isinstance(raw_zones, list) or not raw_zones:
        raise ConfigError(f"{path}: cần ít nhất một vùng trong `zones`")

    zones, names = [], set()
    for i, z in enumerate(raw_zones):
        where = f"{path}: zones[{i}]"
        if not isinstance(z, dict) or not z.get("name"):
            raise ConfigError(f"{where}: thiếu `name`")
        name = str(z["name"])
        if name in names:
            raise ConfigError(f"{where}: trùng tên vùng `{name}`")
        names.add(name)
        ppe = [str(p) for p in (z.get("required_ppe") or [])]
        bad = sorted(set(ppe) - allowed_ppe)
        if bad:
            raise ConfigError(f"{where}: PPE không hỗ trợ {bad}; hợp lệ: {sorted(allowed_ppe)}")
        zones.append(Zone(name, _parse_polygon(z.get("polygon"), where), frozenset(ppe),
                          bool(z.get("no_entry_when_running", False))))

    return CameraConfig(str(data.get("camera", "cam")), (size[0], size[1]), tuple(zones))
