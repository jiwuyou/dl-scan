import os
from datetime import datetime
from typing import Tuple
from fastapi import UploadFile
from .settings import BASE_DIR, ARTIFACTS_DIR


def ensure_artifact_dir_for_now() -> str:
    now = datetime.utcnow()
    y = f"{now.year:04d}"
    m = f"{now.month:02d}"
    rel = os.path.join("artifacts", y, m)
    abs_dir = os.path.join(BASE_DIR, "data", rel)
    os.makedirs(abs_dir, exist_ok=True)
    return rel


def compute_artifact_rel_path(job_id: str, fmt: str) -> Tuple[str, str]:
    rel_dir = ensure_artifact_dir_for_now()
    filename = f"scan-{job_id}.{fmt}"
    rel_path = os.path.join(rel_dir, filename)
    abs_path = os.path.join(BASE_DIR, "data", rel_path)
    return rel_path, abs_path


async def save_upload_file(upload_file: UploadFile, destination_abs: str) -> int:
    size = 0
    with open(destination_abs, "wb") as f:
        while True:
            chunk = await upload_file.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
            size += len(chunk)
    return size