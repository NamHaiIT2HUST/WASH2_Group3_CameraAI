"""Đóng gói / tải trọng số v1.0 qua GitHub Release, kiểm tra SHA-256 (ROADMAP mục 5.2).

Trọng số không commit (dữ liệu huấn luyện có licence riêng, file lớn). Thay vào đó:

    python -m src.safesight.release pack     # người phát hành: models/ → dist/safesight-models-v1.0.0.zip
                                             #   + ghi configs/models.lock.json (SHA-256 từng file + của file zip) → commit
    python -m src.safesight.release fetch    # người dùng (scripts/setup.sh gọi): tải zip từ Release, so SHA-256 với
                                             #   configs/models.lock.json trong repo, giải nén vào models/
    python -m src.safesight.release verify   # so các file trong models/ với lock

Mã băm nằm trong repo (không tải kèm từ cùng nơi với file zip), nên file bị thay trên đường truyền sẽ bị phát hiện.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import urllib.request
import zipfile
from pathlib import Path

VERSION = "v1.0.0"
REPO = "NamHaiIT2HUST/WASH2_Group3_CameraAI"
LOCK = Path("configs/models.lock.json")
# Cấu hình v1.0 (docs/experiments/p5-v03.md): PyTorch cho GPU / máy phát triển, OpenVINO INT8 cho CPU / thiết bị biên
FILES = (
    "v0.3-s.pt",
    "head-check-v2.pt",
    "v0.3-s_int8_openvino_model",
    "head-check-v2_int8_openvino_model",
)


def sha256(path: str | Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def expand(models: Path, names=FILES) -> list[Path]:
    """Tên trong FILES → danh sách file (thư mục OpenVINO được mở ra từng file), báo lỗi nếu thiếu."""
    missing = [n for n in names if not (models / n).exists()]
    if missing:
        raise FileNotFoundError(f"Thiếu trong {models}/: {', '.join(missing)}")
    out = []
    for n in names:
        p = models / n
        out += sorted(f for f in p.rglob("*") if f.is_file()) if p.is_dir() else [p]
    return out


def file_hashes(models: Path, names=FILES) -> dict[str, str]:
    return {f.relative_to(models).as_posix(): sha256(f) for f in expand(models, names)}


def asset_name(version: str = VERSION) -> str:
    return f"safesight-models-{version}.zip"


def asset_url(version: str = VERSION, repo: str = REPO) -> str:
    return f"https://github.com/{repo}/releases/download/{version}/{asset_name(version)}"


def pack(models: Path, dist: Path, lock: Path = LOCK, version: str = VERSION, names=FILES) -> Path:
    hashes = file_hashes(models, names)
    dist.mkdir(parents=True, exist_ok=True)
    out = dist / asset_name(version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in hashes:
            z.write(models / rel, rel)
    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.write_text(json.dumps({"version": version, "asset": out.name, "url": asset_url(version),
                                "sha256": sha256(out), "files": hashes}, indent=2) + "\n", encoding="utf-8")
    (dist / "SHA256SUMS.txt").write_text(f"{sha256(out)}  {out.name}\n", encoding="utf-8")
    return out


def verify(models: Path, lock: Path = LOCK) -> list[str]:
    """Trả về danh sách vấn đề (rỗng = khớp hết)."""
    want = json.loads(lock.read_text(encoding="utf-8"))["files"]
    problems = []
    for rel, h in want.items():
        p = models / rel
        if not p.exists():
            problems.append(f"thiếu {rel}")
        elif sha256(p) != h:
            problems.append(f"sai SHA-256: {rel}")
    return problems


def safe_extract(z: zipfile.ZipFile, dest: Path) -> None:
    root = dest.resolve()
    for name in z.namelist():
        if not (root / name).resolve().is_relative_to(root):  # chặn "../" trong file zip
            raise ValueError(f"Đường dẫn không hợp lệ trong file zip: {name}")
    z.extractall(dest)


def fetch(models: Path, lock: Path = LOCK, cache: Path = Path("dist"), opener=urllib.request.urlopen) -> None:
    info = json.loads(lock.read_text(encoding="utf-8"))
    if not verify(models, lock):
        print(f"Trọng số {info['version']} đã có và khớp SHA-256 – bỏ qua tải.")
        return
    cache.mkdir(parents=True, exist_ok=True)
    zpath = cache / info["asset"]
    if not zpath.exists() or sha256(zpath) != info["sha256"]:
        print(f"Đang tải {info['url']} …", flush=True)
        tmp = zpath.with_suffix(".part")
        with opener(info["url"]) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        tmp.replace(zpath)
    if sha256(zpath) != info["sha256"]:
        zpath.unlink()
        raise ValueError(f"SHA-256 của {info['asset']} không khớp configs/models.lock.json – file hỏng hoặc bị thay. "
                         "Đã xóa, hãy chạy lại.")
    models.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        safe_extract(z, models)
    problems = verify(models, lock)
    if problems:
        raise ValueError("Sau khi giải nén vẫn lỗi: " + "; ".join(problems))
    print(f"Đã cài trọng số {info['version']} vào {models}/ (SHA-256 khớp).")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Đóng gói / tải / kiểm tra trọng số SafeSight v1.0")
    ap.add_argument("command", choices=("pack", "fetch", "verify"))
    ap.add_argument("--models", default="models")
    ap.add_argument("--dist", default="dist")
    ap.add_argument("--lock", default=str(LOCK))
    ap.add_argument("--version", default=VERSION)
    args = ap.parse_args(argv)
    models, lock = Path(args.models), Path(args.lock)
    try:
        if args.command == "pack":
            out = pack(models, Path(args.dist), lock, args.version)
            print(f"{out}  ({out.stat().st_size / 1e6:.1f} MB)\nSHA-256 đã ghi vào {lock} – commit file này, "
                  f"rồi đính kèm {out.name} vào GitHub Release {args.version}.")
        elif args.command == "fetch":
            fetch(models, lock, Path(args.dist))
        else:
            problems = verify(models, lock)
            print("Khớp SHA-256." if not problems else "\n".join(problems))
            sys.exit(1 if problems else 0)
    except (FileNotFoundError, ValueError, OSError) as err:
        print(f"LỖI: {err}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
