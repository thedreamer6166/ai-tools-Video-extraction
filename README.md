# Video Extraction

AI 视频内容提取与总结工具，支持：

- 视频链接提交
- 音频下载与提取
- 语音识别
- AI 摘要生成
- 前端实时进度展示

## 版本说明

当前仓库维护两个明确版本：

| 版本 | 场景 | 状态 | 说明 |
| --- | --- | --- | --- |
| `v0.1` | 本地部署版 | 已保留 | 适合在 Windows / Conda / 本地 FastAPI + Vue 环境运行 |
| `v0.2` | 公网部署版 | 当前主线 | 适合 `Render + Vercel` 联合部署 |

说明：

- Git 标签 `v0.1` 对应本地部署阶段版本
- Git 标签 `v0.2` 对应公网部署阶段版本
- 当前 `main` 分支按 `v0.2` 维护

## 文档导航

- 版本矩阵说明：[VERSIONS.md](/d:/学习/ai-tools/Video-extraction/VERSIONS.md)
- 本地部署说明：[LOCAL_DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/LOCAL_DEPLOYMENT.md)
- 公网部署说明：[DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/DEPLOYMENT.md)
- 后端文档：[fastapi_backend/README.md](/d:/学习/ai-tools/Video-extraction/fastapi_backend/README.md)
- 前端文档：[vue_frontend/README.md](/d:/学习/ai-tools/Video-extraction/vue_frontend/README.md)
- 变更记录：[更改功能文档.md](/d:/学习/ai-tools/Video-extraction/更改功能文档.md)

## 目录结构

```text
Video-extraction/
├─ fastapi_backend/       # FastAPI 后端
├─ vue_frontend/          # Vue 3 前端
├─ export/                # 导出目录
├─ LOCAL_DEPLOYMENT.md    # v0.1 本地部署说明
├─ DEPLOYMENT.md          # v0.2 公网部署说明
├─ VERSIONS.md            # 版本矩阵说明
├─ CONTRIBUTING.md
└─ README.md
```

## 功能链路

```text
视频链接 -> 下载音频 -> 语音识别 -> AI 摘要 -> 前端展示
```

## 初步功能分析

### 已实现能力

- 前端可提交视频链接并实时展示进度
- 后端可通过 `yt-dlp` 与 `ffmpeg` 下载并提取音频
- 后端可调用 ASR 服务生成转写
- 后端可调用 LLM 生成摘要
- 前端可展示转写和摘要双栏结果
- 公网部署已适配 `Render + Vercel`

### 当前限制

- 免费版 Render 存在冷启动
- 任务状态仍以进程内存保存，服务重启后不会保留
- 某些平台在云端环境下对抓取和下载更敏感
- 云端部署仍需要手动配置模型和 OSS 环境变量

## 推荐使用方式

如果你是第一次接手这个项目，建议按下面顺序看：

1. 先看 [VERSIONS.md](/d:/学习/ai-tools/Video-extraction/VERSIONS.md)
2. 想本地运行就看 [LOCAL_DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/LOCAL_DEPLOYMENT.md)
3. 想上线公网就看 [DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/DEPLOYMENT.md)
4. 需要看接口和后端模块说明时，再看 [fastapi_backend/README.md](/d:/学习/ai-tools/Video-extraction/fastapi_backend/README.md)
