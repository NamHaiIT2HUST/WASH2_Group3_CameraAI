"""Công cụ thử nghiệm người dùng (A6, docs/ROADMAP.md mục 4.5; hướng dẫn: docs/user-test/README.md).

Người tham gia đóng vai cán bộ an toàn, CHỈ thao tác dashboard trên một nhật ký demo dựng từ video Pexels –
không quay / lưu hình ảnh người tham gia.

    python -m src.safesight.user_test seed --device 0      # 1 lần: dựng nhật ký mẫu + đáp án từ video Pexels
    python -m src.safesight.user_test reset                 # TRƯỚC mỗi buổi: khôi phục nhật ký về trạng thái chưa duyệt
    python -m src.safesight.dashboard --events runs/user-test/events.db
    python -m src.safesight.user_test collect --participant P1   # SAU mỗi buổi: lưu quyết định của P1
    python -m src.safesight.user_test report                # tổng hợp: thời gian duyệt, quyết định sai, SUS, tin tưởng

Đáp án (`answer_key.csv`) suy ra từ nội dung video đã kiểm tra bằng mắt (A6 mục 4.3):
  - video người đội mũ + mặc áo phản quang  → mọi cảnh báo là BÁO NHẦM
  - video có người không mặc áo phản quang  → "thiếu áo" là ĐÚNG, "thiếu mũ" là BÁO NHẦM
  - video người đầu trần rồi đội mũ          → cảnh báo "thiếu mũ" ĐẦU TIÊN là ĐÚNG (lúc còn đầu trần), còn lại bỏ
  - máy được đặt ở trạng thái CHẠY → "vào vùng cấm khi máy chạy" là ĐÚNG (người thật đứng trong vùng)
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sqlite3
import statistics
from contextlib import closing
from pathlib import Path

OUT = Path("runs/user-test")
VIDEOS = Path("data/raw/demo-videos/compliant")
VEST_OK = ["pexels-13569683", "pexels-32244797", "pexels-5434217", "pexels-5434220", "pexels-8487073"]
NO_VEST = ["pexels-8964293", "pexels-8964296", "pexels-8964792"]
HELMET_ON = ["pexels-5100046", "pexels-8964294"]   # đầu trần lúc đầu
N_TRUE, N_FALSE = 7, 3

# SUS (Brooke 1996), bản tiếng Việt; câu lẻ là ý tích cực, câu chẵn là ý tiêu cực. Thang 1 (rất không đồng ý) – 5.
SUS_ITEMS = [
    "Tôi nghĩ tôi sẽ muốn dùng hệ thống này thường xuyên.",
    "Tôi thấy hệ thống phức tạp không cần thiết.",
    "Tôi thấy hệ thống dễ sử dụng.",
    "Tôi nghĩ tôi cần người kỹ thuật hỗ trợ mới dùng được hệ thống này.",
    "Tôi thấy các chức năng của hệ thống được kết nối tốt với nhau.",
    "Tôi thấy hệ thống có quá nhiều điểm không nhất quán.",
    "Tôi nghĩ hầu hết mọi người sẽ học dùng hệ thống này rất nhanh.",
    "Tôi thấy hệ thống rất khó dùng.",
    "Tôi cảm thấy tự tin khi dùng hệ thống.",
    "Tôi cần học nhiều thứ trước khi dùng được hệ thống này.",
]


def sus_score(answers: list[int]) -> float:
    """Điểm SUS 0–100 từ 10 câu trả lời 1–5."""
    if len(answers) != 10 or not all(1 <= a <= 5 for a in answers):
        raise ValueError("SUS cần đúng 10 câu trả lời trong khoảng 1–5")
    return 2.5 * sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(answers))


def truth_for(video: str, kind: str, first_helmet_alert: bool) -> str | None:
    """'đúng' / 'nhầm' / None (không dùng) cho một cảnh báo."""
    if kind == "intrusion":
        return "đúng"
    if video in VEST_OK:
        return "nhầm"
    if video in NO_VEST:
        return "đúng" if kind == "missing:vest" else "nhầm"
    if video in HELMET_ON:
        return "đúng" if kind == "missing:helmet" and first_helmet_alert else None
    return None


def cmd_seed(args) -> None:
    from .config import load_class_map
    from .detect import run
    from .detector import Detector
    from .events import EventStore
    from .head_check import HeadCheck, HeadClassifier

    OUT.mkdir(parents=True, exist_ok=True)
    raw = OUT / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    cm = load_class_map("configs/classes.yaml", "construction-ppe")
    candidates = []
    for video in VEST_OK + NO_VEST + HELMET_ON:
        store = EventStore(raw / video / "events.db")
        det = Detector(args.weights, cm, device=args.device)
        hc = HeadCheck(HeadClassifier(args.head_check, device=args.device), threshold=0.30, mode="override")
        run(str(VIDEOS / f"{video}.mp4"), det, args.zones, show=False, head_check=hc, events=store,
            machine_running=True)
        events = sorted(store.list(), key=lambda e: (e["time"], e["id"]))
        first_helmet = next((e["id"] for e in events if e["kind"] == "missing:helmet"), None)
        for e in events:
            truth = truth_for(video, e["kind"], e["id"] == first_helmet)
            if truth:
                candidates.append({**e, "video": video, "truth": truth, "db": str(raw / video / "events.db")})
        print(f"{video}: {len(store.list())} cảnh báo", flush=True)

    # Chọn 7 đúng + 3 nhầm, trộn đều LOẠI vi phạm (thiếu áo / thiếu mũ / vùng cấm) và video – để người tham gia
    # không đoán được đáp án qua loại cảnh báo; chỉ lấy cảnh báo có ảnh bằng chứng
    chosen = []
    for truth, n in (("đúng", N_TRUE), ("nhầm", N_FALSE)):
        groups = {}
        for c in candidates:
            if c["truth"] == truth and c["snapshot"]:
                groups.setdefault(c["kind"], {}).setdefault(c["video"], []).append(c)
        picked = []
        while len(picked) < n and any(any(v.values()) for v in groups.values()):
            for kind in sorted(groups):  # luân phiên theo loại, trong mỗi loại luân phiên theo video
                vids = [v for v in groups[kind] if groups[kind][v]]
                if vids and len(picked) < n:
                    v = min(vids, key=lambda x: sum(p["video"] == x for p in picked))
                    picked.append(groups[kind][v].pop(0))
        chosen += picked
    if sum(c["truth"] == "đúng" for c in chosen) < N_TRUE or sum(c["truth"] == "nhầm" for c in chosen) < N_FALSE:
        raise RuntimeError(f"Không đủ cảnh báo mẫu: {len(chosen)}")

    template = OUT / "template"
    shutil.rmtree(template, ignore_errors=True)
    store = EventStore(template / "events.db", snapshot_dir=template / "snapshots")
    # Trộn thứ tự, đặt thời gian giả lập một ca làm việc (cách nhau 7–25 phút) – không lộ đáp án qua thứ tự
    import random

    rng = random.Random(args.seed)
    rng.shuffle(chosen)
    base = 0.0  # thời gian tương đối; `reset` dời cả ca về trước thời điểm buổi thử (nhật ký tự xóa sự kiện > 30 ngày)
    key = []
    with closing(sqlite3.connect(template / "events.db")) as con, con:
        t = base
        for c in chosen:
            t += rng.randint(7, 25) * 60
            snap = (template / "snapshots" / f"{len(key) + 1}.jpg")
            snap.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(c["snapshot"], snap)
            cur = con.execute(
                "INSERT INTO events (time, camera, zone, track_id, kind, severity, confidence, needs_review, snapshot)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (t, "cam-01", c["zone"], c["track_id"], c["kind"], c["severity"], c["confidence"], c["needs_review"],
                 str((OUT / "snapshots" / snap.name))))
            key.append({"event_id": cur.lastrowid, "truth": c["truth"], "video": c["video"], "kind": c["kind"]})
    with open(OUT / "answer_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=key[0].keys())
        w.writeheader()
        w.writerows(key)
    cmd_reset(args)
    print(f"Đã dựng {len(key)} cảnh báo ({N_TRUE} đúng, {N_FALSE} nhầm) → {OUT / 'events.db'}; đáp án: answer_key.csv "
          "(KHÔNG cho người tham gia xem)")


def cmd_reset(args) -> None:
    """Khôi phục nhật ký + ảnh về bản mẫu chưa duyệt (chạy trước mỗi buổi)."""
    template = OUT / "template"
    if not (template / "events.db").exists():
        raise SystemExit("Chưa có bản mẫu – chạy `user_test seed` trước")
    shutil.copy(template / "events.db", OUT / "events.db")
    # Dời thời gian: cảnh báo cuối cùng cách lúc reset 10 phút – ca làm việc "vừa diễn ra", không bị xóa vì quá cũ
    import time

    with closing(sqlite3.connect(OUT / "events.db")) as con, con:
        last = con.execute("SELECT MAX(time) FROM events").fetchone()[0] or 0
        con.execute("UPDATE events SET time = time - ? + ?", (last, time.time() - 600))
    shutil.rmtree(OUT / "snapshots", ignore_errors=True)
    shutil.copytree(template / "snapshots", OUT / "snapshots")
    print(f"Đã khôi phục {OUT / 'events.db'} – sẵn sàng cho buổi tiếp theo")


def cmd_collect(args) -> None:
    """Lưu quyết định của một người tham gia (trạng thái, thời điểm duyệt) và so với đáp án."""
    with closing(sqlite3.connect(OUT / "events.db")) as con:
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute("SELECT id, status, reviewed_at, note FROM events ORDER BY id")]
    key = {int(r["event_id"]): r["truth"] for r in csv.DictReader(open(OUT / "answer_key.csv", encoding="utf-8"))}
    expected = {"đúng": "xác nhận", "nhầm": "bác bỏ"}
    decisions = []
    for r in rows:
        decisions.append({"event_id": r["id"], "truth": key.get(r["id"]), "status": r["status"],
                          "correct": r["status"] == expected.get(key.get(r["id"])), "reviewed_at": r["reviewed_at"],
                          "note": r["note"]})
    out = OUT / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.participant}.json").write_text(json.dumps(decisions, ensure_ascii=False, indent=2), encoding="utf-8")
    done = [d for d in decisions if d["status"] != "mới"]
    print(f"{args.participant}: duyệt {len(done)}/{len(decisions)} cảnh báo, đúng {sum(d['correct'] for d in done)}")


def review_times(decisions: list[dict]) -> list[float]:
    """Giây giữa hai lần duyệt liên tiếp (bỏ lần đầu – có thời gian làm quen)."""
    ts = sorted(d["reviewed_at"] for d in decisions if d["reviewed_at"])
    return [b - a for a, b in zip(ts, ts[1:])]


def cmd_report(args) -> None:
    res = sorted((OUT / "results").glob("P*.json"))
    sus_file = Path(args.sus)
    sus = {r["participant"]: r for r in csv.DictReader(open(sus_file, encoding="utf-8"))} if sus_file.exists() else {}
    lines = ["| Người | Đã duyệt | Quyết định sai | Xác nhận nhầm cảnh báo sai | Bác bỏ nhầm vi phạm thật | "
             "Thời gian / cảnh báo (trung vị, giây) | SUS | Tin tưởng (1–5) |", "|---|---|---|---|---|---|---|---|"]
    all_t, all_sus, all_trust, wrong_total, n_total = [], [], [], 0, 0
    for f in res:
        p = f.stem
        d = json.loads(f.read_text(encoding="utf-8"))
        done = [x for x in d if x["status"] != "mới"]
        wrong = [x for x in done if not x["correct"]]
        fa_confirmed = sum(x["truth"] == "nhầm" and x["status"] == "xác nhận" for x in done)
        missed = sum(x["truth"] == "đúng" and x["status"] == "bác bỏ" for x in done)
        times = review_times(d)
        all_t += times
        wrong_total, n_total = wrong_total + len(wrong), n_total + len(done)
        s = sus.get(p)
        sus_v = sus_score([int(s[f"q{i}"]) for i in range(1, 11)]) if s else None
        trust = int(s["trust"]) if s and s.get("trust") else None
        if sus_v is not None:
            all_sus.append(sus_v)
        if trust is not None:
            all_trust.append(trust)
        lines.append(f"| {p} | {len(done)}/{len(d)} | {len(wrong)} | {fa_confirmed} | {missed} | "
                     f"{statistics.median(times):.0f} | {sus_v if sus_v is not None else '–'} | {trust or '–'} |"
                     if times else f"| {p} | {len(done)}/{len(d)} | {len(wrong)} | {fa_confirmed} | {missed} | – | "
                     f"{sus_v if sus_v is not None else '–'} | {trust or '–'} |")
    summary = [f"Người tham gia: {len(res)} · tổng quyết định sai: {wrong_total}/{n_total}"]
    if all_t:
        summary.append(f"thời gian duyệt trung vị {statistics.median(all_t):.0f} giây / cảnh báo")
    if all_sus:
        summary.append(f"SUS trung bình {statistics.mean(all_sus):.1f} (ngưỡng \"chấp nhận được\" ≈ 68)")
    if all_trust:
        summary.append(f"tin tưởng trung bình {statistics.mean(all_trust):.1f} / 5")
    md = " · ".join(summary) + "\n\n" + "\n".join(lines) + "\n"
    (OUT / "report.md").write_text(md, encoding="utf-8")
    print(md)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Công cụ thử nghiệm người dùng dashboard SafeSight")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("seed")
    s.add_argument("--weights", default="models/v0.2-s.pt")
    s.add_argument("--head-check", default="models/head-check.pt")
    s.add_argument("--zones", default="configs/zones.example.yaml")
    s.add_argument("--device", default=None)
    s.add_argument("--seed", type=int, default=0)
    sub.add_parser("reset")
    c = sub.add_parser("collect")
    c.add_argument("--participant", required=True, help="Mã ẩn danh: P1, P2, …")
    r = sub.add_parser("report")
    r.add_argument("--sus", default="runs/user-test/sus.csv", help="CSV: participant,q1..q10,trust")
    args = ap.parse_args(argv)
    {"seed": cmd_seed, "reset": cmd_reset, "collect": cmd_collect, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
