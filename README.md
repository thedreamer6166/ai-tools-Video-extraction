# Video Extraction

一个前后端分离的 AI 视频内容提取与总结项目。

项目目标是把在线视频链接转换为两类结果：

- 语音转写全文
- AI 结构化摘要

当前整体链路为：

`视频链接 -> 音频下载 -> ASR 转写 -> LLM 总结 -> 前端展示`

## 目录结构

```text
Video-extraction/
├─ fastapi_backend/    # FastAPI 后端，负责任务编排、下载、转写、总结
├─ vue_frontend/       # Vue 3 前端，负责任务提交、进度展示、结果查看
├─ export/             # 预留导出目录
├─ start_backend.bat   # Windows 下启动后端的辅助脚本
└─ README.md
```

## 项目概览

### 前端

- 技术栈：Vue 3 + Vite + Element Plus
- 主要职责：输入视频 URL、选择语言、发起任务、通过 WebSocket 接收进度、展示转写和摘要
- 页面风格：单页工具型界面，强调处理进度和结果阅读

详细说明见 [vue_frontend/README.md](/d:/学习/ai-tools/Video-extraction/vue_frontend/README.md)

### 后端

- 技术栈：FastAPI + WebSocket + yt-dlp + DashScope ASR + OpenAI SDK 兼容调用
- 主要职责：接收任务、异步串联下载/ASR/总结流程、保存结果、向前端推送状态
- 当前存储方式：以内存任务表和本地 `results/` Markdown 文件为主

详细说明见 [fastapi_backend/README.md](/d:/学习/ai-tools/Video-extraction/fastapi_backend/README.md)

## 核心业务流程

1. 用户在前端输入视频 URL，并选择识别语言与摘要输出语言。
2. 前端调用 `POST /api/tasks` 创建任务。
3. 后端生成 `task_id`，将任务加入后台流水线。
4. 前端连接 `ws://.../ws/tasks/{task_id}` 接收实时进度。
5. 后端使用 `yt-dlp` 和 `ffmpeg` 提取音频。
6. 后端上传音频到阿里云 OSS，并调用 DashScope ASR 获取转写文本。
7. 后端调用大模型生成 Markdown 摘要，主模型失败时自动切换备用模型。
8. 后端将结果写入本地 `results/{task_id}.md`，同时把结果推送给前端。

## 初步功能分析

### 已实现能力

- 支持通过 URL 发起在线视频内容处理任务
- 支持任务级实时进度推送
- 支持音频下载与格式统一
- 支持云端语音识别
- 支持大模型摘要生成
- 支持前端展示转写全文和 Markdown 摘要
- 支持复制结果文本
- 支持处理完成后重新发起新任务

### 当前更像“单任务演示工具”

从代码实现看，这个项目已经具备完整的端到端主链路，但现阶段更适合：

- 本地开发验证
- 内部演示
- 个人使用

还不太适合直接作为稳定生产服务，主要因为：

- 任务状态存在内存里，服务重启后丢失
- 缺少任务队列、并发控制和持久化数据库
- 缺少用户体系、权限控制和访问限流
- 异常处理已覆盖主流程，但观测和告警能力还不完整

### 前端功能拆解

- 输入层：URL 输入、高级参数折叠、语言选择
- 交互层：健康检查、创建任务、WebSocket 重连
- 展示层：进度步骤条、转写全文面板、摘要卡片
- 结果操作：复制转写、复制摘要、重置界面

### 后端功能拆解

- 接口层：健康检查、任务创建、任务查询、任务删除、WebSocket 进度推送
- 编排层：统一调度下载、ASR、LLM 三段流程
- 服务层：
  - `downloader.py` 负责 URL 校验与音频提取
  - `asr_service.py` 负责 OSS 上传和 DashScope 转写
  - `llm_service.py` 负责摘要生成与模型降级
- 存储层：内存结果缓存 + 本地 Markdown 文件落盘

## 当前实现中的重点问题

### 1. 配置端口存在不一致

代码里同时出现了两套端口：

- 后端默认配置常见为 `8000`
- 前端 `.env` 与 `vite.config.js` 使用的是 `8081`
- 前端开发端口是 `5174`
- 后端 `.env` 中允许来源也是 `5174`

这说明项目曾经做过端口迁移，但文档和配置没有完全统一。整理后的文档会按“当前实际代码”说明，同时建议后续统一为一套默认端口。

### 2. 存在敏感信息泄露风险

仓库中的以下文件包含真实凭据或疑似真实凭据：

- [fastapi_backend/.env](/d:/学习/ai-tools/Video-extraction/fastapi_backend/.env)
- [fastapi_backend/.env.example](/d:/学习/ai-tools/Video-extraction/fastapi_backend/.env.example)
- [fastapi_backend/test_asr.py](/d:/学习/ai-tools/Video-extraction/fastapi_backend/test_asr.py)

这部分建议尽快处理：

1. 立即轮换已暴露的 API Key 和 OSS 凭据。
2. 把 `.env.example` 改成纯占位模板。
3. 不要在测试脚本里写死密钥。
4. 确认 `.env` 已加入忽略列表并避免继续分发。

### 3. 结果与任务状态是“轻量实现”

- `task_store` 与 `_results_store` 都是进程内存变量
- 服务重启后任务状态不可恢复
- 当前没有取消任务、重试队列、失败补偿机制

### 4. 文本编码状态不稳定

源码中的中文注释和部分界面文本在当前环境下出现乱码，说明项目很可能混用了不同编码或历史编辑器配置。文档中我会按实际功能解释，但后续建议统一文件编码为 UTF-8。

## 建议的后续演进方向

- 统一端口、环境变量命名和启动方式
- 增加根目录一键启动说明或脚本
- 引入数据库或 Redis 持久化任务状态
- 为长任务增加取消、重试、超时回收机制
- 为摘要结果增加导出、下载、历史记录能力
- 清理敏感配置并补充部署安全说明
- 增加自动化测试，至少覆盖下载、转写、接口和前端联调路径

## 快速启动

### 后端

参考 [fastapi_backend/README.md](/d:/学习/ai-tools/Video-extraction/fastapi_backend/README.md)

### 前端

参考 [vue_frontend/README.md](/d:/学习/ai-tools/Video-extraction/vue_frontend/README.md)

## 适合补充的下一步文档

如果后续继续完善，建议再增加以下文档：

- 部署文档
- 环境变量说明表
- API 文档快照
- 故障排查手册
- 版本迭代记录
