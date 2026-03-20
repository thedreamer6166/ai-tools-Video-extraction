# 本地部署说明

本文档对应本地部署版 `v0.1`。

## 适用场景

- 在本机开发和调试
- 本地联调前后端
- 使用本地 Conda / Python 环境运行后端

## 推荐环境

- Windows
- Conda 虚拟环境
- Python 3.11
- Node.js 20+

你当前使用的后端环境示例：

```text
D:\miniconda3\envs\Antigravity_fastapi
```

## 1. 启动后端

进入后端目录：

```powershell
cd fastapi_backend
```

激活虚拟环境后安装依赖：

```powershell
conda activate Antigravity_fastapi
pip install -r requirements.txt
```

启动 FastAPI：

```powershell
uvicorn main:app --host 0.0.0.0 --port 8081
```

健康检查地址：

```text
http://127.0.0.1:8081/health
```

## 2. 启动前端

进入前端目录：

```powershell
cd vue_frontend
npm install
npm run dev
```

默认访问地址：

```text
http://127.0.0.1:5174
```

## 3. 本地环境变量

后端建议参考：

- [fastapi_backend/.env.example](/d:/学习/ai-tools/Video-extraction/fastapi_backend/.env.example)

前端建议参考：

- [vue_frontend/.env.example](/d:/学习/ai-tools/Video-extraction/vue_frontend/.env.example)

本地前端常见配置：

```env
VITE_API_BASE_URL=http://127.0.0.1:8081
VITE_WS_BASE_URL=ws://127.0.0.1:8081
```

## 4. 本地版特点

- 更适合定位 `yt-dlp`、`ffmpeg`、ASR、LLM 环境问题
- 更适合看日志和逐步调试
- 不受 Render 冷启动影响

## 5. 本地版已知注意事项

- `yt-dlp` 与 `ffmpeg` 路径要和本机环境匹配
- 本地 `.env` 不要提交到 GitHub
- 如果前后端端口不一致，要同步更新前端环境变量
