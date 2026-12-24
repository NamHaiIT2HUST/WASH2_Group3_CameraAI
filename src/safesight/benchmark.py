"""Đo độ trễ end-to-end của pipeline SafeSight theo định dạng × thiết bị (A5, docs/ROADMAP.md mục 3.3).

Phương pháp:
  - Bộ khung cố định: `n_warmup + n_measure` ảnh đầu tiên (theo tên file) của một thư mục ảnh hoặc khung đầu
    của một video, nạp sẵn vào RAM → không đo thời gian đọc đĩa (khác nhau giữa máy, không thuộc pipeline).
  - `n_warmup` khung khởi động (mặc định 20) không tính, rồi `n_measure` khung đo (mặc định 200), batch 1, cùng imgsz.
  - Mỗi khung đo **end-to-end** bằng đồng hồ thật: detector (tiền xử lý + mô hình + hậu xử lý) → head-check →
    luật vùng + lọc báo động → làm mờ + vẽ khung hình. Ghi thêm thời gian từng giai đoạn.
  - Báo cáo p50 / p95 / trung bình (ms), FPS = 1000 / trung bình, CPU % và RAM của tiến trình, kích thước mô hình.
  - Mỗi cấu hình chạy trong MỘT TIẾN TRÌNH MỚI: không thừa hưởng nhóm luồng / CUDA / bộ nhớ của cấu hình trước
    (lần đo đầu chạy chung một tiến trình → ONNX Runtime 4 nhân chậm bất thường, RAM bị cộng thư viện CUDA).
  - "CPU 4 nhân": giới hạn tiến trình vào 4 nhân vật lý bằng CPU affinity NGAY KHI tiến trình bắt đầu, và đặt số
    luồng của PyTorch / ONNX Runtime = 4 (OpenVINO tự đọc affinity). Thay cho Raspberry Pi 5 (4 nhân) khi chưa có
    thiết bị thật – đây là PROXY, không phải số đo trên Pi.

    python -m src.safesight.benchmark --config configs/benchmark.yaml
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
import yaml

from .config import load_class_map, load_zones
from .draw import draw_overlay
from .export import size_mb
from .privacy import pixelate_regions, privacy_boxes
from .rules import AlarmDebouncer, check_frame

STAGES = ("detector", "head_check", "rules", "render")


def load_frames(source: str | Path, n: int) -> list[np.ndarray]:
    """n khung đầu tiên (theo thứ tự tên file) của thư mục ảnh, hoặc của một video."""
    src = Path(source)
    frames = []
    if src.is_dir():
        from .data.dataset_stats import list_images

        for p in sorted(list_images(src))[: n * 2]:
            img = cv2.imread(str(p))
            if img is not None:
                frames.append(img)
            if len(frames) == n:
                break
    else:
        cap = cv2.VideoCapture(str(src))
        while len(frames) < n:
            ok, f = cap.read()
            if not ok:
                break
            frames.append(f)
        cap.release()
    if len(frames) < n:
        raise ValueError(f"{source}: chỉ có {len(frames)} khung, cần {n}")
    return frames


def physical_cores(n: int) -> list[int]:
    """n CPU logic thuộc n nhân vật lý khác nhau (Windows/Linux Intel: luồng HT của một nhân đánh số liền nhau)."""
    import psutil

    logical, physical = psutil.cpu_count(), psutil.cpu_count(logical=False) or psutil.cpu_count()
    step = max(1, logical // physical)
    cores = list(range(0, logical, step))[:n]
    if len(cores) < n:
        raise ValueError(f"Máy chỉ có {physical} nhân vật lý, không giới hạn được {n} nhân")
    return cores


def summarize_ms(samples: list[float]) -> dict:
    a = np.asarray(samples)
    return {"p50": float(np.percentile(a, 50)), "p95": float(np.percentile(a, 95)), "mean": float(a.mean()),
            "fps": float(1000 / a.mean()) if a.mean() > 0 else 0.0}


def machine_info() -> dict:
    import psutil

    info = {"os": platform.platform(), "cpu": platform.processor(), "logical_cpus": psutil.cpu_count(),
            "physical_cores": psutil.cpu_count(logical=False), "ram_gb": round(psutil.virtual_memory().total / 1e9, 1)}
    try:
        import torch

        info["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except ImportError:
        info["gpu"] = None
    return info


def run_one(run: dict, frames: list[np.ndarray], n_warmup: int, zones_path: str, class_map) -> dict:
    """Một cấu hình: {name, weights, head_check?, device, cores?, imgsz?}."""
    import psutil

    from .detector import Detector
    from .head_check import HeadCheck, HeadClassifier

    proc = psutil.Process()
    rss_base = proc.memory_info().rss / 1e6  # đã có bộ đệm khung, chưa có mô hình
    cores = run.get("cores")
    device = run.get("device", "cpu")
    detector = Detector(run["weights"], class_map, imgsz=run.get("imgsz", 640), device=device)
    hc = None
    if run.get("head_check"):
        hc = HeadCheck(HeadClassifier(run["head_check"], device=device), mode=run.get("head_mode", "and"),
                     threshold=run.get("head_threshold", 0.5))
    h, w = frames[0].shape[:2]
    zones = load_zones(zones_path).scaled(w, h)
    machine = {z.name: True for z in zones}
    debouncer = AlarmDebouncer()

    times = {s: [] for s in (*STAGES, "total")}
    speeds = {"preprocess": [], "inference": [], "postprocess": []}
    rss = []
    proc.cpu_percent(None)
    t_start = None
    for i, frame in enumerate(frames):
        if i == n_warmup:
            proc.cpu_percent(None)
            t_start = time.perf_counter()
        t0 = time.perf_counter()
        dets = detector.predict(frame)
        t1 = time.perf_counter()
        if hc is not None:
            dets = hc(frame, dets)
        t2 = time.perf_counter()
        debouncer.update(check_frame(dets, zones, machine))
        t3 = time.perf_counter()
        vis = pixelate_regions(frame, privacy_boxes(dets, h))
        draw_overlay(vis, dets, zones, machine, debouncer.active)
        t4 = time.perf_counter()
        if i >= n_warmup:
            for s, dt in zip((*STAGES, "total"), (t1 - t0, t2 - t1, t3 - t2, t4 - t3, t4 - t0)):
                times[s].append(dt * 1000)
            for k in speeds:
                if k in detector.last_speed:
                    speeds[k].append(detector.last_speed[k])
            if i % 20 == 0:
                rss.append(proc.memory_info().rss / 1e6)
    cpu = proc.cpu_percent(None) / psutil.cpu_count()  # % của toàn bộ CPU máy
    wall = time.perf_counter() - t_start
    return {
        "name": run["name"], "weights": run["weights"], "head_check": run.get("head_check"),
        "device": str(device), "cores": cores or "tất cả", "imgsz": run.get("imgsz", 640),
        "format": run.get("format", ""), "model_mb": round(size_mb(run["weights"]), 2),
        "n_frames": len(times["total"]), "wall_s": round(wall, 1),
        "total": summarize_ms(times["total"]),
        "stages_p50": {s: float(np.percentile(times[s], 50)) for s in STAGES},
        "detector_split_p50": {k: float(np.median(v)) for k, v in speeds.items() if v},
        "cpu_percent": round(cpu, 1), "rss_mb_max": round(max(rss), 1) if rss else None,
        # RAM do mô hình + runtime + pipeline (không tính bộ đệm khung nạp sẵn để đo)
        "ram_model_mb": round(max(rss) - rss_base, 1) if rss else None,
    }


def limit_cores(cores: int | None) -> None:
    """Gọi đầu tiến trình con, TRƯỚC khi nạp mô hình: affinity + số luồng của PyTorch / ONNX Runtime."""
    if not cores:
        return
    import psutil

    psutil.Process().cpu_affinity(physical_cores(cores))
    os.environ["OMP_NUM_THREADS"] = str(cores)
    import torch

    torch.set_num_threads(cores)
    import ultralytics.nn.backends.onnx as ort_backend  # Ultralytics chỉ tự đọc affinity trên Linux

    ort_backend.cpu_threads = lambda n: cores


def run_child(cfg_path: str, name: str) -> dict:
    """Chạy một cấu hình trong tiến trình Python mới, trả về kết quả."""
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "r.json"
        cmd = [sys.executable, "-m", "src.safesight.benchmark", "--config", cfg_path, "--child", name, "--child-out", str(out)]
        subprocess.run(cmd, check=True)
        return json.loads(out.read_text(encoding="utf-8"))


def to_markdown(results: list[dict], meta: dict) -> str:
    lines = [f"Máy: {meta['machine']['cpu']} · {meta['machine']['physical_cores']} nhân / "
             f"{meta['machine']['logical_cpus']} luồng · RAM {meta['machine']['ram_gb']} GB · GPU {meta['machine']['gpu']}",
             f"Khung: `{meta['source']}` · {meta['n_warmup']} warm-up + {meta['n_measure']} đo · batch 1", "",
             "| Cấu hình | Định dạng | Thiết bị | Nhân | MB | p50 (ms) | p95 (ms) | FPS | Detector p50 | Head-check p50 | Luật p50 | Vẽ p50 | CPU % | RAM mô hình MB |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        t, s = r["total"], r["stages_p50"]
        lines.append(f"| {r['name']} | {r['format']} | {r['device']} | {r['cores']} | {r['model_mb']} | {t['p50']:.1f} | "
                     f"{t['p95']:.1f} | {t['fps']:.1f} | {s['detector']:.1f} | {s['head_check']:.1f} | {s['rules']:.2f} | "
                     f"{s['render']:.1f} | {r['cpu_percent']} | {r.get('ram_model_mb', r['rss_mb_max'])} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Benchmark độ trễ end-to-end theo định dạng × thiết bị")
    ap.add_argument("--config", default="configs/benchmark.yaml")
    ap.add_argument("--only", nargs="*", help="Chỉ chạy các cấu hình có tên này")
    ap.add_argument("--out", default=None, help="Thư mục kết quả (mặc định: `out` trong file cấu hình)")
    ap.add_argument("--mlflow", action="store_true")
    ap.add_argument("--child", help=argparse.SUPPRESS)       # nội bộ: chạy một cấu hình trong tiến trình con
    ap.add_argument("--child-out", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    n_warmup, n_measure = int(cfg.get("n_warmup", 20)), int(cfg.get("n_measure", 200))
    if args.child:
        run = next(r for r in cfg["runs"] if r["name"] == args.child)
        limit_cores(run.get("cores"))
        frames = load_frames(cfg["source"], n_warmup + n_measure)
        class_map = load_class_map(cfg.get("classes", "configs/classes.yaml"), cfg.get("dataset", "construction-ppe"))
        r = run_one(run, frames, n_warmup, cfg.get("zones", "configs/zones.example.yaml"), class_map)
        Path(args.child_out).write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
        return

    out = Path(args.out or cfg.get("out", "runs/benchmark"))
    out.mkdir(parents=True, exist_ok=True)
    meta = {"machine": machine_info(), "source": cfg["source"], "n_warmup": n_warmup, "n_measure": n_measure,
            "config": args.config, "time": time.strftime("%Y-%m-%d %H:%M")}

    results = []
    for run in cfg["runs"]:
        if args.only and run["name"] not in args.only:
            continue
        missing = [p for p in (run["weights"], run.get("head_check")) if p and not Path(p).exists()]
        if missing:
            print(f"Bỏ qua {run['name']}: thiếu {missing}")
            continue
        print(f"Đo {run['name']} (tiến trình riêng) ...", flush=True)
        r = run_child(args.config, run["name"])
        results.append(r)
        print(f"  p50 {r['total']['p50']:.1f} ms · p95 {r['total']['p95']:.1f} ms · {r['total']['fps']:.1f} FPS")
    (out / "benchmark.json").write_text(json.dumps({"meta": meta, "results": results}, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    md = to_markdown(results, meta)
    (out / "benchmark.md").write_text(md, encoding="utf-8")
    print("\n" + md + f"Đã ghi {out / 'benchmark.md'}")

    if args.mlflow:
        from .tracking import log_run

        for r in results:
            params = {k: r[k] for k in ("weights", "head_check", "device", "cores", "imgsz", "format", "model_mb")}
            params.update({"source": cfg["source"], "n_warmup": n_warmup, "n_measure": n_measure,
                           "cpu": meta["machine"]["cpu"]})
            metrics = {"latency_p50_ms": r["total"]["p50"], "latency_p95_ms": r["total"]["p95"],
                       "fps": r["total"]["fps"], "cpu_percent": r["cpu_percent"], "rss_mb_max": r["rss_mb_max"] or 0}
            metrics.update({f"{s}_p50_ms": v for s, v in r["stages_p50"].items()})
            log_run(cfg.get("experiment", "safesight-a5"), f"lat-{r['name']}", params, metrics, [out / "benchmark.md"])


if __name__ == "__main__":
    os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
    main()
