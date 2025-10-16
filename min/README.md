# dl-scan-min (MVP)

最小可运行系统：网页发起扫描 → Server 创建任务 → Agent 领取执行 → 上传结果 → 网页下载。

## 运行

1) 创建虚拟环境并安装依赖：

```
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r min/requirements.txt
```

2) 启动 Server（监听 5100）：

```
uvicorn min.server.main:app --host 127.0.0.1 --port 5100 --reload
```

3) 启动 Agent（可加 `--fake` 使用假扫描）：

```
python min/agent/agent.py --agent-id agent-001 --fake
```

4) 打开前端：

- 浏览器访问 `http://127.0.0.1:5100/`，点击“开始扫描”，任务完成后显示下载链接。

## 说明

- 数据与文件保存于 `min/data/` 下。
- Agent 的假扫描通过 Pillow 生成 PDF/PNG/JPG，用于无设备时验证链路。
- 有设备时去掉 `--fake` 即可使用 eSCL 真机扫描。