# FastAPI Backend

该目录是项目的后端服务，负责把“视频链接”处理成“转写全文 + AI 摘要”。

## 职责概览

- 提供 HTTP 接口创建和查询任务
- 提供 WebSocket 通道推送实时进度
- 调用 `yt-dlp` 和 `ffmpeg` 下载并提取音频
- 调用 DashScope ASR 做语音识别
- 调用大模型生成结构化摘要
- 将结果缓存到内存并写入本地 Markdown 文件

## 目录结构

```text
fastapi_backend/
├─ services/
│  ├─ downloader.py     # 下载和音频提取
│  ├─ asr_service.py    # OSS 上传 + DashScope ASR
│  ├─ llm_service.py    # LLM 摘要生成
│  └─ __init__.py
├─ downloads/           # 任务临时音频目录
├─ results/             # 结果输出目录，按 task_id 保存 md 文件
├─ main.py              # FastAPI 应用入口
├─ orchestrator.py      # 主流程编排
├─ config.py            # 环境变量配置
├─ run_server.py        # 包装启动入口
├─ requirements.txt
├─ .env
└─ .env.example
```

## 接口说明

### `GET /health`

用途：

- 检查服务是否在线

典型返回：

```json
{
  "status": "ok",
  "version": "2.0.0",
  "comm": "websocket"
}
```

### `POST /api/tasks`

用途：

- 创建视频处理任务

请求体：

```json
{
  "url": "https://example.com/video",
  "language": "zh",
  "summary_language": "中文"
}
```

返回：

```json
{
  "task_id": "uuid",
  "message": "任务已接受，请通过 WebSocket 跟踪进度"
}
```

### `GET /api/tasks/{task_id}`

用途：

- 获取任务当前状态
- WebSocket 断开时可作为兜底轮询接口

### `DELETE /api/tasks/{task_id}`

用途：

- 从内存中删除任务记录

注意：

- 当前不会真正中止已经启动的后台处理逻辑，只是删除内存态记录

### `WS /ws/tasks/{task_id}`

用途：

- 按任务维度推送实时进度和最终结果

消息中常见字段：

- `status`
- `progress`
- `message`
- `transcript`
- `summary`
- `model_used`

## 后端主流程

编排入口在 [orchestrator.py](/d:/学习/ai-tools/Video-extraction/fastapi_backend/orchestrator.py)。

整体执行顺序：

1. 校验 URL
2. 下载视频并提取音频
3. 调用 ASR 服务转写
4. 调用 LLM 生成摘要
5. 保存结果到内存和本地文件
6. 通过 WebSocket 推送完成状态

## 关键模块说明

### `main.py`

负责：

- 初始化 FastAPI
- 管理 WebSocket 连接
- 维护内存任务状态 `task_store`
- 对外暴露 HTTP 和 WebSocket 路由

### `orchestrator.py`

负责：

- 串联下载、ASR、LLM 三段主流程
- 统一推送阶段状态
- 保存结果到 `results/`
- 清理临时音频文件

### `services/downloader.py`

负责：

- 本地校验 URL 格式
- 组装 `yt-dlp` 命令
- 调用 `ffmpeg` 提取音频
- 对超时、无效 URL、平台错误做分类处理

### `services/asr_service.py`

负责：

- 上传本地音频到阿里云 OSS
- 调用 DashScope 异步转写接口
- 轮询任务状态并拼接转写结果
- 清理 OSS 临时文件

### `services/llm_service.py`

负责：

- 组织系统提示词与用户提示词
- 调用兼容 OpenAI SDK 的模型接口
- 主模型失败时自动切换备用模型
- 对超长转写文本做截断

## 环境变量

后端配置读取自 [config.py](/d:/学习/ai-tools/Video-extraction/fastapi_backend/config.py)，主要包括：

- `LLM_API_KEY`
- `LLM_BASE_URL`
- `LLM_PRIMARY_MODEL`
- `LLM_FALLBACK_MODEL`
- `ASR_API_KEY`
- `ASR_MODEL`
- `OSS_ACCESS_KEY_ID`
- `OSS_ACCESS_KEY_SECRET`
- `OSS_BUCKET`
- `OSS_ENDPOINT`
- `YTDLP_PATH`
- `FFMPEG_PATH`
- `YTDLP_PROXY`
- `YTDLP_TIMEOUT`
- `AUDIO_OUTPUT_DIR`
- `BACKEND_HOST`
- `BACKEND_PORT`
- `ALLOWED_ORIGINS`

建议以 `.env.example` 为模板创建 `.env`，但当前仓库里的模板本身含有敏感信息，使用前请先清理。

## 本地运行

### 方式一：直接启动

```powershell
cd fastapi_backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8081
```

### 方式二：使用批处理脚本

根目录已有 [start_backend.bat](/d:/学习/ai-tools/Video-extraction/start_backend.bat)。

注意：

- 脚本里默认启动端口写的是 `8000`
- 当前前端配置默认连接的是 `8081`

如果使用该脚本，建议先统一端口配置后再启动。

## 输出文件

### 临时文件

- `downloads/{task_id}/`

用途：

- 保存下载阶段的临时音频文件

### 结果文件

- `results/{task_id}.md`

用途：

- 保存转写和摘要的最终结果

文件结构大致为：

```md
# Task ID: ...
Model: ...

## Summary
...

## Transcript
...
```

## 初步功能分析

### 已经具备的后端能力

- 异步任务编排
- 阶段性进度推送
- 下载失败分类处理
- ASR 异步轮询
- LLM 模型降级
- 本地结果留存

### 当前的局限

- 任务状态仅存在内存中
- 没有数据库
- 没有鉴权
- 没有任务取消的完整后端实现
- 没有并发调度和资源隔离策略
- 缺少结构化监控与告警

## 已知问题

### 1. 端口配置不统一

后端配置、启动脚本、前端环境变量目前并不完全一致，需要统一。

### 2. 明文密钥风险

以下文件应尽快处理：

- [fastapi_backend/.env](/d:/学习/ai-tools/Video-extraction/fastapi_backend/.env)
- [fastapi_backend/.env.example](/d:/学习/ai-tools/Video-extraction/fastapi_backend/.env.example)
- [fastapi_backend/test_asr.py](/d:/学习/ai-tools/Video-extraction/fastapi_backend/test_asr.py)

### 3. `requirements.txt` 与实际依赖可能不完全一致

代码里使用了 `dashscope`、`oss2`，但当前 [requirements.txt](/d:/学习/ai-tools/Video-extraction/fastapi_backend/requirements.txt) 中没有明确列出这两个依赖，后续部署时可能出现缺包问题。

### 4. Windows 兼容性做了处理，但运行依赖仍较多

后端虽然为 Windows 做了事件循环适配，但仍依赖：

- Python 虚拟环境
- `yt-dlp`
- `ffmpeg`
- 云端 API 配置
- OSS 权限

这意味着运行环境准备比普通 FastAPI 项目更复杂。

## 建议的下一步优化

- 引入 Redis 或数据库持久化任务状态
- 增加真实任务取消能力
- 增加任务历史记录查询
- 补充结构化日志
- 抽离配置校验，启动时提前检查密钥和依赖
- 补齐依赖声明和自动化测试
