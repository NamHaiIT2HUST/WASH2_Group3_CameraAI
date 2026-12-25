"""Đo camera IP thật (issue #54): độ trễ nhận / giải mã khung và thời gian tự kết nối lại khi rớt mạng.

Dùng điện thoại làm camera IP (Android: ứng dụng "IP Webcam" → http://<ip-điện-thoại>:8080/video; hoặc ứng dụng
RTSP bất kỳ → rtsp://…), máy tính và điện thoại chung một mạng wifi.

    python -m src.safesight.camera_check --source http://192.168.1.23:8080/video --seconds 120

Trong lúc chạy, tắt wifi của ĐIỆN THOẠI khoảng 10–20 giây rồi bật lại (làm 2–3 lần). Kết quả:
  1. Độ trễ: thời gian `grab` (nhận + tách gói từ mạng) và `retrieve` (giải mã) mỗi khung, p50 / p95, ở độ phân giải
     gốc của luồng → cộng vào độ trễ end-to-end của benchmark (A5 đo trên khung đã nạp sẵn trong RAM).
  2. Mỗi lần mất tín hiệu: bao lâu sau khung tốt cuối cùng thì phát hiện mất (lần đọc bị treo lâu nhất), và bao lâu
     thì có lại khung tốt (FrameSource tự mở lại sau 1, 2, 4 … giây).
Không lưu khung hình nào (chỉ số đo thời gian) → không có dữ liệu cá nhân.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np


def latency(source: str, frames: int = 200, timeout_ms: int = 5000) -> dict:
    """Độ trễ grab / retrieve trên `frames` khung liên tiếp (bỏ 10 khung đầu)."""
    import cv2

    t0 = time.perf_counter()
    cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG, [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, timeout_ms,
                                                    cv2.CAP_PROP_READ_TIMEOUT_MSEC, timeout_ms])
    if not cap.isOpened():
        raise RuntimeError(f"Không mở được {source} – kiểm tra địa chỉ, cùng mạng wifi, ứng dụng camera đang chạy")
    open_s = time.perf_counter() - t0
    grab, retrieve, size = [], [], None
    for i in range(frames + 10):
        a = time.perf_counter()
        if not cap.grab():
            break
        b = time.perf_counter()
        ok, frame = cap.retrieve()
        c = time.perf_counter()
        if ok and i >= 10:
            grab.append((b - a) * 1000)
            retrieve.append((c - b) * 1000)
            size = (frame.shape[1], frame.shape[0])
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    q = lambda xs, p: round(float(np.percentile(xs, p)), 1) if xs else None
    return {"open_s": round(open_s, 2), "size": size, "stream_fps": round(fps, 1) if fps else None, "n": len(grab),
            "grab_p50_ms": q(grab, 50), "grab_p95_ms": q(grab, 95),
            "decode_p50_ms": q(retrieve, 50), "decode_p95_ms": q(retrieve, 95)}


def outages(events: list[tuple[float, str, float]]) -> list[dict]:
    """Từ chuỗi (thời điểm, trạng thái, thời gian đọc giây) → các đợt mất tín hiệu.

    `detect_s`: từ khung tốt cuối cùng đến lần đầu báo `lost` (gồm cả lần đọc bị treo);
    `recover_s`: từ khung tốt cuối cùng đến khung tốt đầu tiên sau đó.
    """
    out, last_ok, cur = [], None, None
    for t, status, dur in events:
        if status == "ok":
            if cur is not None:
                cur["recover_s"] = round(t - cur["last_ok"], 2)
                out.append(cur)
                cur = None
            last_ok = t
        elif status == "lost" and cur is None and last_ok is not None:
            cur = {"last_ok": last_ok, "detect_s": round(t - last_ok, 2), "longest_read_s": round(dur, 2)}
        elif cur is not None:
            cur["longest_read_s"] = round(max(cur["longest_read_s"], dur), 2)
    if cur is not None:
        cur["recover_s"] = None  # chưa có lại tín hiệu khi kết thúc
        out.append(cur)
    for o in out:
        o.pop("last_ok")
    return out


def watch(source: str, seconds: float, timeout_ms: int = 5000) -> tuple[list[dict], int]:
    from .sources import FrameSource

    src = FrameSource(source, timeout_ms=timeout_ms)
    events, t_end = [], time.monotonic() + seconds
    try:
        while time.monotonic() < t_end:
            a = time.monotonic()
            status, _ = src.read()
            b = time.monotonic()
            events.append((b, status, b - a))
            if status == "lost":
                time.sleep(0.05)  # đang chờ lần thử lại tiếp theo – không quay vòng 100% CPU
    finally:
        src.release()
    return outages(events), src.reconnects


def to_markdown(lat: dict, outs: list[dict], source: str) -> str:
    lines = [f"Nguồn: `{source}` · {lat['size'][0]}×{lat['size'][1]} · {lat['stream_fps']} FPS (luồng báo) · "
             f"mở luồng {lat['open_s']} giây", "",
             "| Giai đoạn | p50 (ms) | p95 (ms) |", "|---|---|---|",
             f"| Nhận khung (grab) | {lat['grab_p50_ms']} | {lat['grab_p95_ms']} |",
             f"| Giải mã (retrieve) | {lat['decode_p50_ms']} | {lat['decode_p95_ms']} |", "",
             "| Lần mất tín hiệu | Phát hiện mất sau (giây) | Lần đọc treo lâu nhất (giây) | Có lại khung sau (giây) |",
             "|---|---|---|---|"]
    lines += [f"| {i} | {o['detect_s']} | {o['longest_read_s']} | {o['recover_s'] if o['recover_s'] is not None else 'chưa có lại'} |"
              for i, o in enumerate(outs, 1)]
    if not outs:
        lines.append("| – | không có lần mất tín hiệu nào | | |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Đo độ trễ và tự kết nối lại với camera IP thật (#54)")
    ap.add_argument("--source", required=True, help="URL luồng camera, ví dụ http://<ip>:8080/video hoặc rtsp://…")
    ap.add_argument("--frames", type=int, default=200, help="Số khung đo độ trễ")
    ap.add_argument("--seconds", type=float, default=120, help="Thời gian theo dõi mất / có lại tín hiệu")
    ap.add_argument("--timeout-ms", type=int, default=5000)
    ap.add_argument("--out", default="runs/eval/p5-ipcam")
    args = ap.parse_args(argv)

    print("1/2 Đo độ trễ nhận / giải mã …", flush=True)
    lat = latency(args.source, args.frames, args.timeout_ms)
    print(f"2/2 Theo dõi {args.seconds:.0f} giây – tắt wifi điện thoại 10–20 giây rồi bật lại (2–3 lần) …", flush=True)
    outs, reconnects = watch(args.source, args.seconds, args.timeout_ms)
    md = to_markdown(lat, outs, args.source)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "ipcam.md").write_text(md, encoding="utf-8")
    (out / "ipcam.json").write_text(json.dumps({"latency": lat, "outages": outs, "reconnects": reconnects},
                                               ensure_ascii=False, indent=2), encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
