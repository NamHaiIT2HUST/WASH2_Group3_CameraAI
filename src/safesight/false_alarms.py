"""Báo động giả / giờ trên video người lao động TUÂN THỦ (đội mũ, mặc áo) – A6, docs/ROADMAP.md mục 4.3.

Mọi cảnh báo "thiếu PPE" trên video tuân thủ là báo động giả. Chạy đúng pipeline của demo (`detect.run`: detector,
head-check, luật, lọc theo đợt, giám sát chất lượng), máy ở trạng thái dừng (không tính xâm nhập vùng cấm), đếm
số đợt cảnh báo. Tỷ lệ / giờ kèm CI 95% Poisson chính xác (Garwood). Với 0 báo động trong T giờ, cận trên ≈ 3,7 / T.

Vùng mẫu bắt buộc mũ + áo phản quang. Video có người KHÔNG mặc áo phản quang (`--no-vest`) chỉ dùng để đếm báo
nhầm "thiếu mũ" (cảnh báo thiếu áo ở đó là cảnh báo đúng).

Video "kiểm tra chiều ngược" (`--check`): người bỏ mũ → đội mũ; cảnh báo phải bật lúc đầu và tắt sau khi đội mũ.

    python -m src.safesight.false_alarms --videos data/raw/demo-videos/compliant \
        --exclude pexels-5100046 pexels-8964294 --check pexels-5100046 pexels-8964294 --device 0
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2


def poisson_ci(k: int, alpha: float = 0.05) -> tuple[float, float]:
    """CI chính xác (Garwood) cho số đếm Poisson k."""
    if k == 0:
        return 0.0, -math.log(alpha / 2)
    from scipy.stats import chi2

    return chi2.ppf(alpha / 2, 2 * k) / 2, chi2.ppf(1 - alpha / 2, 2 * k + 2) / 2


def rate_per_hour(k: int, seconds: float) -> tuple[float, float, float]:
    hours = seconds / 3600
    lo, hi = poisson_ci(k)
    return k / hours, lo / hours, hi / hours


def video_seconds(path: Path) -> float:
    c = cv2.VideoCapture(str(path))
    n, fps = c.get(cv2.CAP_PROP_FRAME_COUNT), c.get(cv2.CAP_PROP_FPS) or 25
    c.release()
    return n / fps


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Báo động giả / giờ trên video tuân thủ")
    ap.add_argument("--videos", default="data/raw/demo-videos/compliant")
    ap.add_argument("--exclude", nargs="*", default=[], help="Tên (không đuôi) video có vi phạm thật – không tính")
    ap.add_argument("--check", nargs="*", default=[], help="Video bỏ mũ → đội mũ, kiểm tra cảnh báo bật rồi tắt")
    ap.add_argument("--no-vest", nargs="*", default=[], help="Video có người không mặc áo phản quang")
    ap.add_argument("--weights", default="models/v0.2-s.pt")
    ap.add_argument("--head-check", default="models/head-check.pt")
    ap.add_argument("--zones", default="configs/zones.example.yaml")
    ap.add_argument("--device", default=None)
    ap.add_argument("--min-person", type=float, default=0.0, help="Như detect --min-person")
    ap.add_argument("--head-threshold", type=float, default=0.30, help="Ngưỡng head-check (override)")
    ap.add_argument("--debounce", nargs=2, type=int, default=[5, 8], metavar=("N", "M"),
                    help="Lọc theo đợt: cảnh báo khi vi phạm ở N trong M khung liên tiếp (issue #46: thử 8 12)")
    ap.add_argument("--out", default="runs/eval/a6-false-alarms")
    args = ap.parse_args(argv)

    from .config import load_class_map
    from .detect import run
    from .detector import Detector
    from .head_check import HeadCheck, HeadClassifier
    from .quality import QualityMonitor

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    class_map = load_class_map("configs/classes.yaml", "construction-ppe")
    videos = sorted(Path(args.videos).glob("*.mp4"))
    rows = []
    tot = {"helmet": [0, 0.0], "vest": [0, 0.0]}  # [số báo nhầm, số giây video dùng để đếm]
    for v in videos:
        # Mỗi video một detector / tracker / head-check mới: track_id và bỏ phiếu không lan sang video khác
        det = Detector(args.weights, class_map, device=args.device)
        hc = HeadCheck(HeadClassifier(args.head_check, device=args.device), threshold=args.head_threshold,
                       mode="override")
        q = QualityMonitor()
        stats = run(str(v), det, args.zones, machine_running=False, show=False, head_check=hc, quality=q,
                    min_person_px=args.min_person, debounce=tuple(args.debounce))
        secs = video_seconds(v)
        n_helmet = sum(a.kind == "missing:helmet" for _, a in stats.alerts)
        n_vest = sum(a.kind == "missing:vest" for _, a in stats.alerts)
        role = "check" if v.stem in args.check else ("excluded" if v.stem in args.exclude else "compliant")
        vest_ok = v.stem not in args.no_vest
        rows.append({"video": v.stem, "seconds": round(secs, 1), "frames": stats.frames, "role": role,
                     "vest_ok": vest_ok, "helmet_alarms": n_helmet, "vest_alarms": n_vest,
                     "tracks": sorted({a.track_id for _, a in stats.alerts if a.track_id is not None}),
                     "alerts": [(round(t, 1), a.kind, a.track_id) for t, a in stats.alerts],
                     "quality_warnings": stats.quality_warnings,
                     "fps": round(stats.frames / secs, 1) if secs else None})
        if role == "compliant":
            tot["helmet"][0] += n_helmet
            tot["helmet"][1] += secs
            if vest_ok:
                tot["vest"][0] += n_vest
                tot["vest"][1] += secs
        print(f"{v.stem:20s} {role:9s} {secs:5.1f}s  thiếu mũ {n_helmet} · thiếu áo {n_vest}"
              f"{'' if vest_ok else ' (có người không mặc áo – thiếu áo là cảnh báo đúng)'}", flush=True)

    n_comp = sum(x["role"] == "compliant" for x in rows)
    lines = [f"{n_comp} clip người đội mũ bảo hộ · detector `{Path(args.weights).name}` + head-check "
             f"`{Path(args.head_check).name}` (ngưỡng {args.head_threshold:.2f}), lọc theo đợt "
             f"{args.debounce[0]}/{args.debounce[1]} khung, máy dừng · "
             f"chiều cao người tối thiểu {args.min_person:.0f} px (thang 640)", ""]
    for kind, text in (("helmet", "Báo nhầm \"thiếu mũ\""), ("vest", "Báo nhầm \"thiếu áo phản quang\"")):
        k, secs = tot[kind]
        r, lo, hi = rate_per_hour(k, secs)
        lines.append(f"- **{text}: {k} đợt trong {secs:.0f} giây → {r:.0f} / giờ [CI 95% Poisson: {lo:.0f}; {hi:.0f}]**")
    checks = [x for x in rows if x["role"] == "check"]
    if checks:  # bộ lọc chặt hơn vẫn phải bắt được vi phạm thật
        lines.append("- Video kiểm tra (bỏ mũ → đội mũ): " + ", ".join(
            f"{x['video']}: {'có báo thiếu mũ' if x['helmet_alarms'] else 'KHÔNG báo'}" for x in checks))
    n, fps = args.debounce[0], 25.0
    lines.append(f"- Độ trễ do bộ lọc: cảnh báo bật sớm nhất sau {n} khung ≈ {n / fps:.2f} giây ở {fps:.0f} FPS "
                 f"(5/8: {5 / fps:.2f} giây; KPI ≤ 1 giây)")
    lines += ["", "| Video | Vai trò | Giây | Mọi người mặc áo PQ | Báo thiếu mũ | Báo thiếu áo | Số track bị báo | Cảnh báo chất lượng |",
              "|---|---|---|---|---|---|---|---|"]
    for x in rows:
        lines.append(f"| {x['video']} | {x['role']} | {x['seconds']} | {'có' if x['vest_ok'] else 'không'} | "
                     f"{x['helmet_alarms']} | {x['vest_alarms']} | {len(x['tracks'])} | {x['quality_warnings']} |")
    md = "\n".join(lines) + "\n"
    (out / "false_alarms.md").write_text(md, encoding="utf-8")
    (out / "false_alarms.json").write_text(json.dumps({"totals": tot, "videos": rows}, ensure_ascii=False, indent=2),
                                           encoding="utf-8")
    print("\n" + md)


if __name__ == "__main__":
    main()
