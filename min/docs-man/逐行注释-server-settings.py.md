# 逐行注释：`server/settings.py`

文件职责：集中项目配置与路径常量，确保数据目录存在，提供时间戳工具。

1. `import os`
   - 导入路径与文件操作的标准库。
2. `from datetime import datetime`
   - 导入时间类型与工具函数。
3. `# Base directory of the min project`
   - 说明：项目根目录常量的注释。
4. `BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))`
   - 取当前文件（settings.py）所在目录的上一级，并转为绝对路径，作为项目根目录。
5. `# Server config`
   - 说明：服务器监听地址与端口段落注释。
6. `SERVER_HOST = "127.0.0.1"`
   - 默认监听地址（本地）。
7. `SERVER_PORT = 5100`
   - 默认监听端口（与前端脚本同源）。
8. `# Paths`
   - 说明：数据相关路径常量段落注释。
9. `DATA_DIR = os.path.join(BASE_DIR, "data")`
   - 数据根目录路径（存放数据库与产物）。
10. `ARTIFACTS_DIR = os.path.join(DATA_DIR, "artifacts")`
    - 产物目录根（保存扫描结果分桶）。
11. `DB_PATH = os.path.join(DATA_DIR, "app.db")`
    - SQLite 数据库文件路径。
12. `# Defaults`
    - 说明：扫描参数默认值段落注释。
13. `DEFAULT_SCANNER_HOST = "HP30138B532153.local"`
    - 默认扫描设备主机名（示例，可被请求覆盖）。
14. `DEFAULT_DPI = 300`
    - 默认分辨率（每英寸点数）。
15. `DEFAULT_MODE = "Color"  # Color | Grayscale | Binary`
    - 默认颜色模式（彩色/灰度/二值）。注释列出了可选值。
16. `DEFAULT_FMT = "pdf"      # pdf | jpg | png`
    - 默认输出格式，注释列出常用格式。
17. `# Agent polling`
    - 说明：Agent 轮询等待时间的段落注释。
18. `AGENT_POLL_WAIT_SEC = 20`
    - Agent 长轮询最大等待秒数（服务器端建议值）。
19. `# Ensure base folders exist when imported`
    - 说明：在导入时确保必要目录存在。
20. `os.makedirs(DATA_DIR, exist_ok=True)`
    - 若数据目录不存在则创建；`exist_ok=True` 不会报错。
21. `os.makedirs(ARTIFACTS_DIR, exist_ok=True)`
    - 若产物目录不存在则创建。
22. `def now_ts() -> datetime:`
    - 定义辅助函数，返回当前 UTC 时间，供 ORM 默认值与更新时间使用。
23. `return datetime.utcnow()`
    - 返回 UTC 时间戳（不含时区信息）。

常见使用：
- 在路由或服务中读取默认值：如 `DEFAULT_DPI`、`DEFAULT_FMT`。
- 统一路径：使用 `DATA_DIR` 与 `ARTIFACTS_DIR` 进行文件读写。
- 调整端口与主机：变更 `SERVER_PORT/host` 以适配部署环境。