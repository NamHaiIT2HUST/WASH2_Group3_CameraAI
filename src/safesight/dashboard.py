"""Dashboard nhật ký vi phạm (Gradio), 2 vai trò:

- **Cán bộ an toàn:** danh sách cảnh báo mới nhất (tự làm mới), ảnh bằng chứng đã làm mờ, độ tin cậy,
  xác nhận / bác bỏ từng cảnh báo (human-in-the-loop).
- **Quản lý:** số vi phạm theo vùng, loại, ca; tỷ lệ cảnh báo bị bác bỏ (đo chất lượng hệ thống).

Chạy song song với demo (`python -m src.safesight.detect ...`), cùng file `runs/events/events.db`:

    python -m src.safesight.dashboard            # http://127.0.0.1:7860

Dashboard chỉ nghe trên máy này (127.0.0.1): ảnh bằng chứng là dữ liệu cá nhân, không mở ra mạng.
"""

import argparse
import time
from collections import Counter

from .draw import DISCLAIMER, PPE_TEXT
from .events import STATUSES, EventStore

ALL = "Tất cả"
COLUMNS = ["ID", "Thời gian", "Camera", "Vùng", "Người", "Vi phạm", "Mức độ", "Tin cậy", "Trạng thái", "Người xem"]
SHIFTS = (("Ca 1 (06–14h)", 6, 14), ("Ca 2 (14–22h)", 14, 22), ("Ca 3 (22–06h)", 22, 30))
BANNER = (f"### ⚠️ {DISCLAIMER}\n"
          "Cảnh báo do AI tạo ra có thể sai: cán bộ an toàn xác nhận trước khi xử lý. "
          "Không dùng để chấm công, xếp hạng hay xử phạt cá nhân. Ảnh bằng chứng đã làm mờ đầu/mặt.")


def kind_text(kind: str) -> str:
    if kind == "intrusion":
        return "vào vùng cấm khi máy chạy"
    if kind.startswith("missing:"):
        ppe = kind.split(":", 1)[1]
        return "thiếu " + PPE_TEXT.get(ppe, ppe)
    return kind


def fmt_time(t: float) -> str:
    return time.strftime("%d/%m %H:%M:%S", time.localtime(t))


def shift_of(t: float) -> str:
    h = time.localtime(t).tm_hour
    for name, start, end in SHIFTS:
        if start <= h < end or start <= h + 24 < end:
            return name
    return SHIFTS[-1][0]


def event_rows(events: list[dict]) -> list[list]:
    rows = []
    for e in events:
        conf = f"{e['confidence']:.2f}" + (" ⚠ cần xem" if e["needs_review"] else "")
        rows.append([e["id"], fmt_time(e["time"]), e["camera"], e["zone"],
                     f"#{e['track_id']}" if e["track_id"] is not None else "–", kind_text(e["kind"]),
                     e["severity"], conf, e["status"], e["reviewer"] or ""])
    return rows


def summary(events: list[dict]) -> dict:
    """Số liệu cho vai trò quản lý."""
    status = Counter(e["status"] for e in events)
    reviewed = status["xác nhận"] + status["bác bỏ"]
    by_zone = Counter((e["camera"], e["zone"], kind_text(e["kind"])) for e in events)
    by_shift = Counter(shift_of(e["time"]) for e in events)
    by_day = Counter(time.strftime("%Y-%m-%d", time.localtime(e["time"])) for e in events)
    return {
        "total": len(events),
        "new": status["mới"],
        "confirmed": status["xác nhận"],
        "rejected": status["bác bỏ"],
        "rejection_rate": status["bác bỏ"] / reviewed if reviewed else None,
        "critical": sum(e["severity"] == "nghiêm trọng" for e in events),
        "needs_review": sum(bool(e["needs_review"]) for e in events),
        "by_zone": [[c, z, k, n] for (c, z, k), n in by_zone.most_common()],
        "by_shift": [[name, by_shift.get(name, 0)] for name, _, _ in SHIFTS],
        "by_day": sorted([[d, n] for d, n in by_day.items()], reverse=True)[:14],
    }


def summary_markdown(s: dict) -> str:
    rate = "chưa có" if s["rejection_rate"] is None else f"{s['rejection_rate']:.0%}"
    return (f"| Tổng cảnh báo | Chưa xem | Xác nhận | Bác bỏ | **Tỷ lệ bị bác bỏ** | Nghiêm trọng | Tin cậy thấp |\n"
            f"|---|---|---|---|---|---|---|\n"
            f"| {s['total']} | {s['new']} | {s['confirmed']} | {s['rejected']} | **{rate}** | {s['critical']} | "
            f"{s['needs_review']} |\n\n"
            "*Tỷ lệ bị bác bỏ = bác bỏ / (xác nhận + bác bỏ): ước lượng tỷ lệ báo nhầm của hệ thống "
            "(KPI precision ≥ 0,85 ⇔ bị bác bỏ ≤ 15%).*")


def detail_markdown(e: dict) -> str:
    return (f"**#{e['id']} · {kind_text(e['kind'])}** · {e['severity']}  \n"
            f"{fmt_time(e['time'])} · {e['camera']} / {e['zone']} · người #{e['track_id']}  \n"
            f"Độ tin cậy **{e['confidence']:.2f}**" + (" – *cần người xem*" if e["needs_review"] else "")
            + f"  \nTrạng thái: **{e['status']}**" + (f" bởi {e['reviewer']}" if e["reviewer"] else "")
            + (f" – {e['note']}" if e["note"] else ""))


def build(store: EventStore, refresh_seconds: float = 5.0):
    import gradio as gr

    def load_table(status):
        return event_rows(store.list(status=None if status == ALL else status))

    def show_event(evt: gr.SelectData, table):
        row = evt.index[0] if isinstance(evt.index, (list, tuple)) else evt.index
        values = table.values.tolist() if hasattr(table, "values") else table
        if row is None or row >= len(values):
            return None, None, ""
        e = store.get(int(values[row][0]))
        if e is None:
            return None, None, "Sự kiện đã bị xóa."
        detail = (f"**#{e['id']} · {kind_text(e['kind'])}** · {e['severity']}  \n"
                  f"{fmt_time(e['time'])} · {e['camera']} / {e['zone']} · người #{e['track_id']}  \n"
                  f"Độ tin cậy **{e['confidence']:.2f}**" + (" – *cần người xem*" if e["needs_review"] else "")
                  + f"  \nTrạng thái: **{e['status']}**" + (f" bởi {e['reviewer']}" if e["reviewer"] else "")
                  + (f" – {e['note']}" if e["note"] else ""))
        return e["snapshot"], e["id"], detail

    def review(event_id, status_value, reviewer, note, status_filter):
        if not event_id:
            return "Chọn một cảnh báo trong bảng trước.", load_table(status_filter), ""
        try:
            store.review(int(event_id), status_value, reviewer or "", note or "")
            msg = f"Đã {status_value} cảnh báo #{int(event_id)}."
        except (ValueError, KeyError) as err:
            msg = f"Không lưu được: {err}"
        e = store.get(int(event_id))
        return msg, load_table(status_filter), detail_markdown(e) if e else ""

    def load_summary():
        s = summary(store.list(limit=100000))
        return summary_markdown(s), s["by_zone"], s["by_shift"], s["by_day"]

    with gr.Blocks(title="SafeSight Edge – Nhật ký an toàn") as demo:
        gr.Markdown("# SafeSight Edge – Nhật ký an toàn")
        gr.Markdown(BANNER)
        with gr.Tab("Cán bộ an toàn"):
            with gr.Row():
                status_filter = gr.Dropdown([ALL, *STATUSES], value=ALL, label="Lọc theo trạng thái")
                refresh_btn = gr.Button("Làm mới", scale=0)
            table = gr.Dataframe(headers=COLUMNS, value=load_table(ALL), interactive=False, wrap=True,
                                 label="Cảnh báo (mới nhất trước) – bấm vào một dòng để xem")
            with gr.Row():
                snapshot = gr.Image(label="Ảnh bằng chứng (đã làm mờ đầu/mặt)", type="filepath", height=360)
                with gr.Column():
                    detail = gr.Markdown()
                    event_id = gr.Number(label="Cảnh báo đang chọn", precision=0, interactive=False)
                    reviewer = gr.Textbox(label="Người xem xét", placeholder="Tên cán bộ an toàn")
                    note = gr.Textbox(label="Ghi chú", placeholder="Ví dụ: mũ thật, nhận nhầm")
                    with gr.Row():
                        confirm_btn = gr.Button("✔ Xác nhận vi phạm", variant="primary")
                        reject_btn = gr.Button("✖ Bác bỏ (báo nhầm)", variant="stop")
                    message = gr.Markdown()
        with gr.Tab("Quản lý"):
            kpi = gr.Markdown()
            with gr.Row():
                by_zone = gr.Dataframe(headers=["Camera", "Vùng", "Vi phạm", "Số lần"], label="Theo vùng & loại")
                by_shift = gr.Dataframe(headers=["Ca", "Số cảnh báo"], label="Theo ca")
                by_day = gr.Dataframe(headers=["Ngày", "Số cảnh báo"], label="Theo ngày (14 ngày gần nhất)")
            summary_btn = gr.Button("Làm mới", scale=0)

        status_filter.change(load_table, status_filter, table)
        refresh_btn.click(load_table, status_filter, table)
        table.select(show_event, table, [snapshot, event_id, detail])
        confirm_btn.click(lambda *a: review(a[0], "xác nhận", *a[1:]), [event_id, reviewer, note, status_filter],
                          [message, table, detail])
        reject_btn.click(lambda *a: review(a[0], "bác bỏ", *a[1:]), [event_id, reviewer, note, status_filter],
                         [message, table, detail])
        summary_btn.click(load_summary, None, [kpi, by_zone, by_shift, by_day])
        demo.load(load_summary, None, [kpi, by_zone, by_shift, by_day])
        timer = gr.Timer(refresh_seconds)
        timer.tick(load_table, status_filter, table)
        timer.tick(load_summary, None, [kpi, by_zone, by_shift, by_day])
    return demo


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Dashboard nhật ký vi phạm SafeSight Edge")
    ap.add_argument("--events", default="runs/events/events.db")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--refresh", type=float, default=5.0, help="Tự làm mới mỗi N giây")
    args = ap.parse_args(argv)
    store = EventStore(args.events)
    build(store, args.refresh).launch(server_name="127.0.0.1", server_port=args.port,
                                      allowed_paths=[str(store.snapshot_dir.resolve())])


if __name__ == "__main__":
    main()
