"""Đánh giá nhiều mô hình trên nhiều tập dữ liệu, xuất bảng AP theo từng lớp.

    python -m src.safesight.evaluate --weights models/v0.1-n.pt models/v0.1-s.pt \
        --data configs/data/construction-ppe.yaml configs/data/sh17-cppe.yaml --out runs/eval/v0.1

Mỗi tập dùng split `test` nếu file data.yaml có khai báo, ngược lại dùng `val`.
Kết quả: `results.md` (bảng để dán vào báo cáo) và `results.json`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml

METRIC_KEYS = ("Box-P", "Box-R", "mAP50", "mAP50-95")


def pick_split(data_yaml: str | Path) -> str:
    data = yaml.safe_load(Path(data_yaml).read_text(encoding="utf-8"))
    return "test" if data.get("test") else "val"


def evaluate_one(weights: str, data_yaml: str, device=None, imgsz: int = 640, batch: int = 16) -> dict:
    from ultralytics import YOLO

    split = pick_split(data_yaml)
    model = YOLO(weights)
    res = model.val(data=data_yaml, split=split, imgsz=imgsz, batch=batch, device=device,
                    plots=False, verbose=False, save_json=False)
    return {
        "weights": weights,
        "data": data_yaml,
        "split": split,
        "overall": {"Box-P": float(res.box.mp), "Box-R": float(res.box.mr),
                    "mAP50": float(res.box.map50), "mAP50-95": float(res.box.map)},
        "classes": res.summary(),
        "speed_ms": {k: float(v) for k, v in res.speed.items()},
    }


def to_markdown(results: list[dict]) -> str:
    """Một bảng cho mỗi tập dữ liệu: hàng = lớp, cột = (mô hình × chỉ số)."""
    out = []
    for data in dict.fromkeys(r["data"] for r in results):
        runs = [r for r in results if r["data"] == data]
        models = [Path(r["weights"]).stem for r in runs]
        out.append(f"### {Path(data).stem} (split `{runs[0]['split']}`)\n")
        header = "| Lớp | Ảnh / đối tượng | " + " | ".join(f"{m}: P | {m}: R | {m}: mAP50 | {m}: mAP50-95" for m in models) + " |"
        out += [header, "|---|---|" + "---|" * (4 * len(models))]
        classes = list(dict.fromkeys(row["Class"] for r in runs for row in r["classes"]))
        for cls in classes:
            cells, counts = [], "–"
            for r in runs:
                row = next((x for x in r["classes"] if x["Class"] == cls), None)
                if row:
                    counts = f"{row['Images']} / {row['Instances']}"
                    cells += [f"{row[k]:.3f}" for k in METRIC_KEYS]
                else:
                    cells += ["–"] * 4
            out.append(f"| `{cls}` | {counts} | " + " | ".join(cells) + " |")
        cells = [f"**{r['overall'][k]:.3f}**" for r in runs for k in METRIC_KEYS]
        out.append("| **Tất cả** | | " + " | ".join(cells) + " |")
        speeds = ", ".join(f"{Path(r['weights']).stem}: {r['speed_ms'].get('inference', 0):.1f} ms suy luận" for r in runs)
        out.append(f"\nTốc độ mỗi ảnh: {speeds}\n")
    return "\n".join(out) + "\n"


def run_metrics(r: dict) -> dict:
    """Chỉ số tổng + mAP50 / recall theo lớp (tên metric MLflow không chứa ký tự lạ)."""
    m = {k.replace("-", "_").replace("Box_", "box_"): v for k, v in r["overall"].items()}
    for row in r["classes"]:
        cls = row["Class"].lower()
        m[f"{cls}_mAP50"], m[f"{cls}_R"] = row["mAP50"], row["Box-R"]
    m["inference_ms"] = r["speed_ms"].get("inference", 0.0)
    return m


def log_results(results: list[dict], experiment: str, imgsz: int, artifacts: list[Path]) -> None:
    from .tracking import log_run

    for r in results:
        name = f"eval-{Path(r['weights']).stem}-{Path(r['data']).stem}"
        params = {"weights": r["weights"], "data": r["data"], "split": r["split"], "imgsz": imgsz,
                  "system": "detector", "protocol": "ultralytics val (mAP)"}
        log_run(experiment, name, params, run_metrics(r), artifacts)
    print(f"Đã ghi {len(results)} run vào MLflow (experiment `{experiment}`)")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Đánh giá mô hình, xuất AP theo lớp")
    ap.add_argument("--weights", nargs="+", required=True)
    ap.add_argument("--data", nargs="+", required=True, help="Một hoặc nhiều file data.yaml")
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default=None)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--mlflow", action="store_true", help="Ghi mỗi cặp (mô hình, tập) thành một run MLflow")
    ap.add_argument("--experiment", default="safesight-a4")
    args = ap.parse_args(argv)

    results = []
    for data in args.data:
        for w in args.weights:
            print(f"Đánh giá {w} trên {data} ...")
            results.append(evaluate_one(w, data, args.device, args.imgsz, args.batch))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    md = to_markdown(results)
    (out / "results.md").write_text(md, encoding="utf-8")
    print("\n" + md + f"Đã ghi {out / 'results.md'}")


if __name__ == "__main__":
    main()
