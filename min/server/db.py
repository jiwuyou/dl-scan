from sqlalchemy import create_engine  # 导入 SQLAlchemy 创建数据库引擎的方法
from sqlalchemy.orm import sessionmaker, declarative_base  # 导入会话工厂与声明式基类
from .settings import DB_PATH  # 导入数据库文件路径（settings 中定义）


SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"  # 拼接 SQLite 连接 URL（本地文件）

# 创建 SQLite 引擎；在 FastAPI 默认的多线程服务器下，SQLite 需要关闭同线程检查
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)

# 创建会话工厂：
# - autocommit=False：不自动提交，需显式 db.commit()
# - autoflush=False：不在每次查询前自动刷新，手动控制刷新时机
# - bind=engine：绑定到上面创建的引擎
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 声明式基类：所有 ORM 模型都要继承此 Base
Base = declarative_base()


def get_db():
    """FastAPI 依赖项：为每个请求提供一个数据库会话，并在请求结束时关闭。
    用法：在路由函数参数中写 `db: Session = Depends(get_db)` 即可注入会话。
    """
    db = SessionLocal()  # 创建一个新的会话实例
    try:
        yield db          # 将会话提供给依赖使用（生成器，FastAPI 负责关闭时机）
    finally:
        db.close()        # 请求处理完成后关闭会话，释放资源