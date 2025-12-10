# 逐行注释：`server/db.py`

文件职责：配置 SQLAlchemy 引擎和会话工厂，提供 FastAPI 依赖 `get_db()` 管理会话生命周期。

1. `from sqlalchemy import create_engine`
   - 导入创建数据库引擎的函数。
2. `from sqlalchemy.orm import sessionmaker, declarative_base`
   - 导入会话工厂与声明式基类（用于定义 ORM 模型）。
3. `from .settings import DB_PATH`
   - 导入数据库文件路径常量。
4. `SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"`
   - 构建 SQLite 连接字符串，指向项目数据目录中的 `app.db`。
5. `engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})`
   - 创建数据库引擎；SQLite 在多线程环境下需设置 `check_same_thread=False` 以允许跨线程使用同一连接（FastAPI 默认线程池）。
6. `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)`
   - 创建会话工厂：禁用自动提交与自动刷新，绑定到上述引擎。
7. `Base = declarative_base()`
   - 声明式基类，后续所有 ORM 模型都要继承它以注册到元数据。
8. `def get_db():`
   - 定义 FastAPI 依赖函数，按请求（或函数调用）提供一个数据库会话。
9. `db = SessionLocal()`
   - 实例化一个会话对象（连接/事务上下文）。
10. `try: yield db`
    - 将会话“产生”给路由或服务使用；`yield` 允许在函数退出时执行 `finally`。
11. `finally: db.close()`
    - 保证会话在使用完成后关闭（释放连接、结束事务上下文）。

常见使用：
- 在路由函数签名中：`db: Session = Depends(get_db)` 获取会话。
- 事务与提交：使用 `db.add()`, `db.commit()`, `db.refresh()` 管理持久化与刷新。
- 测试时可用临时数据库路径替换 `DB_PATH` 或使用内存数据库（`sqlite://`）。