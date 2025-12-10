import os  # 标准库：路径拼接与目录操作
from datetime import datetime  # 用于生成当前 UTC 时间（分年/月目录）
from typing import Tuple  # 类型注解：返回 (rel_path, abs_path)
from fastapi import UploadFile  # FastAPI 的上传文件类型（异步读取）
from .settings import BASE_DIR, ARTIFACTS_DIR  # 项目根目录与产物根目录


def ensure_artifact_dir_for_now() -> str:
    """确保当前年月的产物目录存在并返回其相对路径（data 下的 artifacts/Y/M）。"""
    now = datetime.utcnow()                 # 取当前 UTC 时间
    y = f"{now.year:04d}"                   # 年份（四位）
    m = f"{now.month:02d}"                  # 月份（两位）
    rel = os.path.join("artifacts", y, m)   # 相对路径：artifacts/YYYY/MM
    abs_dir = os.path.join(BASE_DIR, "data", rel)  # 绝对路径：BASE_DIR/data/artifacts/YYYY/MM
    os.makedirs(abs_dir, exist_ok=True)     # 若不存在则创建目录（幂等）
    return rel                              # 返回相对路径（供拼接文件名）


def compute_artifact_rel_path(job_id: str, fmt: str) -> Tuple[str, str]:
    """根据任务 ID 与格式生成产物的相对和绝对路径。
    返回：(rel_path, abs_path)
    """
    rel_dir = ensure_artifact_dir_for_now()         # 当前年月目录
    filename = f"scan-{job_id}.{fmt}"              # 文件名：scan-<job_id>.<fmt>
    rel_path = os.path.join(rel_dir, filename)      # 相对路径：artifacts/YYYY/MM/scan-<id>.<fmt>
    abs_path = os.path.join(BASE_DIR, "data", rel_path)  # 绝对路径
    return rel_path, abs_path


async def save_upload_file(upload_file: UploadFile, destination_abs: str) -> int:
    """以异步方式流式写入上传文件到目的绝对路径，并返回写入的字节数。
    - `UploadFile.read(size)` 是异步方法，适合处理大文件分块。这里按 1MB 分块。
    - 该函数不做内容校验，仅保存原始字节流。
    """
    size = 0
    with open(destination_abs, "wb") as f:                  # 以二进制写方式打开目标文件
        while True:
            chunk = await upload_file.read(1024 * 1024)      # 异步读取 1MB 分块
            if not chunk:                                    # 读取为空表示结束
                break
            f.write(chunk)                                   # 写入分块
            size += len(chunk)                               # 累加字节数
    return size                                              # 返回总写入大小（字节）