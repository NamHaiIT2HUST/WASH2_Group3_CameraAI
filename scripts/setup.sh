#!/usr/bin/env bash
# Cài SafeSight Edge bằng 1 lệnh (Git Bash trên Windows, hoặc Linux / Raspberry Pi):
#
#   bash scripts/setup.sh              # tạo .venv, cài thư viện, tải trọng số v1.0 (kiểm tra SHA-256), tự kiểm tra
#   bash scripts/setup.sh --no-camera  # máy không có webcam (tham số được chuyển cho selfcheck)
#
# Chạy từ thư mục gốc của repo. Không cần quyền quản trị; mọi thứ nằm trong .venv/ và models/.
set -euo pipefail
cd "$(dirname "$0")/.."

say() { printf '\n==> %s\n' "$1"; }

PY=""
for c in python3 python py; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  echo "LỖI: cần Python ≥ 3.10 (https://www.python.org/downloads/ – Windows: tích 'Add python.exe to PATH')." >&2
  exit 1
fi

if [ ! -d .venv ]; then
  say "Tạo môi trường ảo .venv ($("$PY" --version))"
  "$PY" -m venv .venv
fi
if [ -f .venv/Scripts/activate ]; then . .venv/Scripts/activate; else . .venv/bin/activate; fi

say "Cài thư viện (requirements-ml.txt) – lần đầu mất vài phút"
python -m pip install --upgrade pip -q
python -m pip install -r requirements-ml.txt -q

say "Tải trọng số v1.0 từ GitHub Release"
python -m src.safesight.release fetch

say "Tự kiểm tra"
python -m src.safesight.selfcheck "$@"

cat <<'MSG'

Xong. Chạy demo:
  source .venv/Scripts/activate        # Linux / Pi: source .venv/bin/activate
  python -m src.safesight.detect --source 0
  python -m src.safesight.dashboard    # xem và duyệt cảnh báo
MSG
