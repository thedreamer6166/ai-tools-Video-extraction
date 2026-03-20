# FastAPI Backend

后端负责完成整条处理链路：

```text
视频链接 -> 下载音频 -> 语音识别 -> AI 摘要 -> 返回结果
```

## 当前版本

- 本地部署版基线：`v0.1`
- 公网部署版当前主线：`v0.2`
- 当前后端运行版本号：`0.2.0`

## 主要能力

- 提供 HTTP 接口创建任务
- 提供 WebSocket 实时推送进度
- 调用 `yt-dlp` 和 `ffmpeg` 下载并提取音频
- 调用 DashScope ASR 生成转写
- 调用 LLM 生成摘要
- 将结果写入 `results/{task_id}.md`

## 核心文件

```text
fastapi_backend/
├─ services/
│  ├─ downloader.py
│  ├─ asr_service.py
│  └─ llm_service.py
├─ downloads/
├─ results/
├─ main.py
├─ orchestrator.py
├─ config.py
├─ Dockerfile
├─ requirements.txt
└─ .env.example
```

## 接口

### `GET /health`

返回示例：

```json
{
  "status": "ok",
  "version": "0.2.0",
  "comm": "websocket"
}
```

### `POST /api/tasks`

请求示例：

```json
{
  "url": "https://example.com/video",
  "language": "zh",
  "summary_language": "中文"
}
```

返回示例：

```json
{
  "task_id": "uuid",
  "message": "任务已接受，请通过 WebSocket 跟踪进度"
}
```

### `GET /api/tasks/{task_id}`

用于 HTTP 兜底轮询任务状态。

### `WS /ws/tasks/{task_id}`

用于实时接收：

- `status`
- `progress`
- `message`
- `transcript`
- `summary`
- `model_used`

## 部署说明

- 本地部署参考：[LOCAL_DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/LOCAL_DEPLOYMENT.md)
- 公网部署参考：[DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/DEPLOYMENT.md)
