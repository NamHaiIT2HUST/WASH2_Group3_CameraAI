"""Ghi thí nghiệm vào MLflow (cùng file `mlflow.db` mà Ultralytics dùng khi huấn luyện).

Xem: `mlflow ui --backend-store-uri sqlite:///mlflow.db` rồi mở http://127.0.0.1:5000
MLflow là phụ thuộc tùy chọn (requirements-ml.txt); nếu chưa cài thì hàm chỉ in cảnh báo và bỏ qua.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

TRACKING_URI = "sqlite:///mlflow.db"


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def log_run(experiment: str, run_name: str, params: dict, metrics: dict, artifacts: list[str | Path] = (),
            tags: dict | None = None, tracking_uri: str = TRACKING_URI) -> str | None:
    """Tạo một run MLflow; trả về run_id (None nếu không có MLflow)."""
    try:
        import mlflow
    except ImportError:
        print("Chưa cài mlflow → bỏ qua ghi thí nghiệm (pip install -r requirements-ml.txt)")
        return None
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(experiment)
    with mlflow.start_run(run_name=run_name) as run:
        mlflow.set_tags({"git_commit": git_commit(), **(tags or {})})
        mlflow.log_params({k: str(v) for k, v in params.items()})
        mlflow.log_metrics({k: float(v) for k, v in metrics.items() if v == v})  # bỏ NaN
        for a in artifacts:
            if Path(a).exists():
                mlflow.log_artifact(str(a))
        return run.info.run_id
