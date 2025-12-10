import os  # 导入标准库 os，用于路径拼接和文件系统操作
from datetime import datetime  # 导入 datetime，用于时间戳（UTC）


# 项目根目录（min 项目），取当前文件所在目录的上一级绝对路径
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# 服务器监听配置（FastAPI 启动时使用）
SERVER_HOST = "127.0.0.1"  # 服务监听地址（本地）
SERVER_PORT = 5100          # 服务监听端口

# 数据与产物目录路径（所有运行期数据放在 data/ 下）
DATA_DIR = os.path.join(BASE_DIR, "data")             # 数据目录
ARTIFACTS_DIR = os.path.join(DATA_DIR, "artifacts")   # 扫描产物存放目录
DB_PATH = os.path.join(DATA_DIR, "app.db")            # SQLite 数据库文件路径

# 扫描默认参数（前端未指定时由后端填充默认值）
DEFAULT_SCANNER_HOST = "HP30138B532153.local"  # 扫描设备主机名默认值
DEFAULT_DPI = 300                               # 默认分辨率 DPI
DEFAULT_MODE = "Color"                          # 颜色模式默认值：Color | Grayscale | Binary
DEFAULT_FMT = "pdf"                             # 输出格式默认值：pdf | jpg | png

# Agent 长轮询默认等待时间（秒），用于 /api/agents/pull 接口的最大等待窗口
AGENT_POLL_WAIT_SEC = 20

# 在模块导入时确保基础目录存在（幂等创建，不会抛错）
os.makedirs(DATA_DIR, exist_ok=True)       # 如果不存在则创建 data 目录
os.makedirs(ARTIFACTS_DIR, exist_ok=True)  # 创建 artifacts 目录（按年/月分层）


def now_ts() -> datetime:
    """返回当前 UTC 时间，用作创建/更新时间戳（SQLAlchemy default/onupdate 使用）。"""
    return datetime.utcnow()