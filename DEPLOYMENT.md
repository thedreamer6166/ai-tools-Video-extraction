# 公网部署说明

本文档对应公网部署版 `v0.2`。

推荐方案：

- Frontend: Vercel
- Backend: Render

## 部署架构

```text
GitHub
├─ vue_frontend -> Vercel
└─ fastapi_backend -> Render
```

## 1. 部署前端到 Vercel

步骤：

1. 在 Vercel 导入本 GitHub 仓库
2. Root Directory 设为 `vue_frontend`
3. Framework 选择 `Vite`
4. Build Command 使用 `npm run build`
5. Output Directory 使用 `dist`

环境变量：

```env
VITE_API_BASE_URL=https://YOUR-RENDER-BACKEND.onrender.com
VITE_WS_BASE_URL=wss://YOUR-RENDER-BACKEND.onrender.com
```

## 2. 部署后端到 Render

步骤：

1. 在 Render 创建新的 Web Service
2. 选择本 GitHub 仓库
3. Runtime 使用 `Docker`
4. Root Directory 设为 `fastapi_backend`
5. Dockerfile Path 设为 `./Dockerfile`
6. Health Check Path 设为 `/health`

环境变量：

```env
LLM_API_KEY=your_llm_api_key_here
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_PRIMARY_MODEL=qwen-max-latest
LLM_FALLBACK_MODEL=qwen3-235b-a22b

ASR_PROVIDER=dashscope
ASR_API_KEY=your_asr_api_key_here
ASR_MODEL=paraformer-v1

OSS_ACCESS_KEY_ID=your_oss_access_key_id_here
OSS_ACCESS_KEY_SECRET=your_oss_access_key_secret_here
OSS_BUCKET=your_oss_bucket_here
OSS_ENDPOINT=oss-cn-beijing.aliyuncs.com

ALLOWED_ORIGINS=https://YOUR-VERCEL-DOMAIN.vercel.app
```

说明：

- Render 会自动注入 `PORT`
- 当前后端代码已兼容 Render 端口和冷启动场景
- 下载器已兼容 Render 环境下 `ffmpeg` 通过 PATH 调用的方式

## 3. 联通前后端

当 Render 给出公网地址后：

1. 回到 Vercel
2. 更新：

```env
VITE_API_BASE_URL=https://YOUR-RENDER-BACKEND.onrender.com
VITE_WS_BASE_URL=wss://YOUR-RENDER-BACKEND.onrender.com
```

3. 重新部署前端
4. 在 Render 中确认：

```env
ALLOWED_ORIGINS=https://YOUR-VERCEL-DOMAIN.vercel.app
```

5. 必要时重新部署后端

## 4. 验证清单

- 前端首页能打开
- 后端 `/health` 返回 `200`
- 可以创建任务
- WebSocket 能收到实时进度
- 前端能显示转写和摘要

## 5. v0.2 已知限制

- Render 免费实例会冷启动
- 任务状态仍保存在进程内存中
- 结果不会跨服务重启持久化
- 某些平台在云端下载更容易触发风控
