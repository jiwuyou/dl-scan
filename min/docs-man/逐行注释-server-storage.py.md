# 逐行注释：`server/storage.py`

文件职责：与文件系统交互，按年月分桶生成产物路径，保存上传文件到磁盘。

1. `import os`
   - 导入路径与文件操作工具。
2. `from datetime import datetime`
   - 导入时间工具，用于分桶（年/月）。
3. `from typing import Tuple`
   - 导入类型注解：返回 `(rel_path, abs_path)` 元组类型。
4. `from fastapi import UploadFile`
   - 导入 FastAPI 的文件上传类型，内含流式读取接口。
5. `from .settings import BASE_DIR, ARTIFACTS_DIR`
   - 导入项目根目录与产物目录常量。

6. `def ensure_artifact_dir_for_now() -> str:`
   - 计算当前年月对应的产物相对目录，并确保存在，返回相对路径（`artifacts/YYYY/MM`）。
7. `now = datetime.utcnow()`
   - 获取当前 UTC 时间。
8. `y = f"{now.year:04d}"; m = f"{now.month:02d}"`
   - 将年/月格式化为四位年和两位月字符串。
9. `rel = os.path.join("artifacts", y, m)`
   - 构造相对路径（不含 `data/` 前缀）。
10. `abs_dir = os.path.join(BASE_DIR, "data", rel)`
    - 组合出绝对路径（项目根/data/相对目录）。
11. `os.makedirs(abs_dir, exist_ok=True)`
    - 若目录不存在则创建（多线程/多进程安全）。
12. `return rel`
    - 返回相对路径供后续拼接文件名。

13. `def compute_artifact_rel_path(job_id: str, fmt: str) -> Tuple[str, str]:`
    - 根据任务 ID 与格式计算产物相对与绝对路径，并返回两者。
14. `rel_dir = ensure_artifact_dir_for_now()`
    - 获取当前分桶目录。
15. `filename = f"scan-{job_id}.{fmt}"`
    - 按约定命名产物文件（可避免重名冲突）。
16. `rel_path = os.path.join(rel_dir, filename)`
    - 相对路径（相对于 `data/`）。
17. `abs_path = os.path.join(BASE_DIR, "data", rel_path)`
    - 绝对路径（真实文件保存位置）。
18. `return rel_path, abs_path`
    - 返回相对与绝对路径（便于存表与保存文件）。

19. `async def save_upload_file(upload_file: UploadFile, destination_abs: str) -> int:`
    - 异步保存上传文件到指定绝对路径，返回写入字节数。
20. `size = 0`
    - 初始化计数器。
21. `with open(destination_abs, "wb") as f:`
    - 打开目标文件以二进制写入。
22. `while True: chunk = await upload_file.read(1024 * 1024)`
    - 异步分块读取上传内容（每次 1MB），适用于大文件。
23. `if not chunk: break`
    - 读完则退出循环。
24. `f.write(chunk); size += len(chunk)`
    - 写入磁盘并累计字节数。
25. `return size`
    - 返回写入大小，以判断是否为空文件等。

常见使用：
- 在路由中：计算路径后保存 `UploadFile`，并将相对路径写入数据库。
- 分桶策略：按年/月分目录，便于清理与管理（可扩展到日/用户维度）。