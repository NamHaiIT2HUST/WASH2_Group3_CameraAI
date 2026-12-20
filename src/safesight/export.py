"""Xuất mô hình sang các định dạng chạy trên CPU / thiết bị biên và ghi bảng kích thước.

Định dạng (A5, docs/ROADMAP.md mục 3.1):
  - `onnx`          : ONNX FP32 (ONNX Runtime) – định dạng trung gian, chạy được ở mọi nơi
  - `openvino`      : OpenVINO FP32 – tối ưu cho CPU Intel
  - `openvino-int8` : OpenVINO INT8 (lượng tử hóa sau huấn luyện bằng NNCF). Dữ liệu hiệu chuẩn lấy từ split
                      **val** của `--data` (không bao giờ dùng test), `--fraction` phần ảnh.

Kết quả nằm cạnh trọng số gốc (quy ước Ultralytics): `models/v0.2-s.onnx`, `models/v0.2-s_openvino_model/`,
`models/v0.2-s_int8_openvino_model/`. Mọi file `models/` không commit.

    python -m src.safesight.export --weights models/v0.2-s.pt models/v0.2-n.pt
    python -m src.safesight.export --weights models/head-check.pt --data data/raw/head-crops --imgsz 128
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

FORMATS = ("onnx", "openvino", "openvino-int8")


def size_mb(path: str | Path) -> float:
    p = Path(path)
    files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file()]
    return sum(f.stat().st_size for f in files) / 1e6


def export_kwargs(fmt: str, imgsz: int, data: str | None, fraction: float) -> dict:
    """Tham số `YOLO.export` cho từng định dạng."""
    if fmt not in FORMATS:
        raise ValueError(f"Định dạng phải là một trong {FORMATS}, nhận: {fmt}")
    kw = {"imgsz": imgsz, "batch": 1, "dynamic": False}
    if fmt == "onnx":
        return {**kw, "format": "onnx", "simplify": True}
    if fmt == "openvino":
        return {**kw, "format": "openvino"}
    if not data:
        raise ValueError("openvino-int8 cần --data để lấy ảnh hiệu chuẩn (split val)")
    return {**kw, "format": "openvino", "int8": True, "data": data, "fraction": fraction}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Xuất mô hình sang ONNX / OpenVINO / OpenVINO INT8")
    ap.add_argument("--weights", nargs="+", required=True)
    ap.add_argument("--formats", nargs="+", default=list(FORMATS), choices=FORMATS)
    ap.add_argument("--data", default="configs/data/cppe-sh17.yaml",
                    help="Dữ liệu hiệu chuẩn INT8 (dùng split val): detector cppe-sh17.yaml, head-check data/raw/head-crops")
    ap.add_argument("--fraction", type=float, default=0.3, help="Phần ảnh val dùng để hiệu chuẩn INT8 (~300 ảnh)")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--report", default="models/export_report.json")
    args = ap.parse_args(argv)

    from ultralytics import YOLO

    report_path = Path(args.report)
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    for w in args.weights:
        entry = report.setdefault(Path(w).stem, {"pytorch": {"path": w, "size_mb": round(size_mb(w), 2)}})
        for fmt in args.formats:
            print(f"Xuất {w} → {fmt} ...")
            t0 = time.perf_counter()
            out = YOLO(w).export(**export_kwargs(fmt, args.imgsz, args.data, args.fraction))
            entry[fmt] = {"path": str(out), "size_mb": round(size_mb(out), 2),
                          "export_s": round(time.perf_counter() - t0, 1), "imgsz": args.imgsz}
            print(f"  → {out}  ({entry[fmt]['size_mb']} MB)")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n| Mô hình | " + " | ".join(("pytorch", *FORMATS)) + " |")
    print("|---" * (len(FORMATS) + 2) + "|")
    for name, e in report.items():
        print(f"| {name} | " + " | ".join(f"{e[f]['size_mb']} MB" if f in e else "–" for f in ("pytorch", *FORMATS)) + " |")
    print(f"\nĐã ghi {report_path}")


if __name__ == "__main__":
    main()
