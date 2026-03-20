# 版本矩阵

## 总览

本仓库目前明确维护两个版本语义：

| 版本 | 标签 | 部署方式 | 适用场景 |
| --- | --- | --- | --- |
| 本地部署版 | `v0.1` | 本地 FastAPI + 本地 Vue | 本机开发、调试、离线联调 |
| 公网部署版 | `v0.2` | Render + Vercel | GitHub 自动部署、对外演示 |

## v0.1 本地部署版

定位：

- 以本地环境运行为主
- 适合 Windows + Conda + 本地 FastAPI
- 更适合开发与联调

核心特点：

- 后端运行在本地 Python 环境
- 前端运行在本地 Vite 开发服务器
- `yt-dlp` 和 `ffmpeg` 通常直接使用本地路径
- 更容易排查依赖、环境变量和下载阶段问题

对应文档：

- [LOCAL_DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/LOCAL_DEPLOYMENT.md)

## v0.2 公网部署版

定位：

- 以 GitHub + 云平台自动部署为主
- 前端部署到 Vercel
- 后端部署到 Render

核心特点：

- 支持公网访问
- 前后端分离部署
- 前端已兼容 Render 免费实例冷启动提示
- 后端已兼容 Render 环境下的 `ffmpeg` / `yt-dlp` 参数处理

对应文档：

- [DEPLOYMENT.md](/d:/学习/ai-tools/Video-extraction/DEPLOYMENT.md)

## 当前仓库约定

- `main` 分支当前按 `v0.2` 继续维护
- `v0.1` 标签用于标记本地部署阶段版本
- `v0.2` 标签用于标记 Render + Vercel 公网部署阶段版本

## 建议维护方式

后续如果继续演进，建议保持这个约定：

- `v0.1.x` 用于本地部署链路修正
- `v0.2.x` 用于公网部署链路修正
- 若后续引入数据库、持久化任务和正式生产能力，可开启 `v0.3`
