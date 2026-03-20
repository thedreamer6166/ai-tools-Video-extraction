# Vue Frontend

该目录是项目的前端界面，负责让用户提交视频链接、查看处理进度，并阅读最终的转写与摘要结果。

## 技术栈

- Vue 3
- Vite
- Element Plus
- Markdown-it

## 前端定位

这是一个单页工具型前端，核心关注点不是复杂路由，而是围绕一个处理任务完成以下交互：

- 提交 URL
- 选择处理参数
- 实时查看进度
- 查看转写结果
- 查看 AI 摘要

## 目录结构

```text
vue_frontend/
├─ src/
│  ├─ components/
│  │  ├─ UrlInputCard.vue
│  │  ├─ ProgressTracker.vue
│  │  ├─ TranscriptPanel.vue
│  │  └─ SummaryCard.vue
│  ├─ composables/
│  │  └─ useTaskProgress.js
│  ├─ services/
│  │  └─ api.js
│  ├─ App.vue
│  ├─ main.js
│  └─ style.css
├─ public/
├─ package.json
├─ vite.config.js
└─ .env
```

## 页面功能拆解

### 1. URL 输入卡片

组件： [UrlInputCard.vue](/d:/学习/ai-tools/Video-extraction/vue_frontend/src/components/UrlInputCard.vue)

负责：

- 输入视频 URL
- 选择 ASR 识别语言
- 选择摘要输出语言
- 发起提交事件

当前界面中已经提供了平台提示标签，例如：

- YouTube
- Bilibili
- Twitter/X
- TikTok

实际平台支持能力最终取决于后端 `yt-dlp`。

### 2. 任务进度跟踪

组件： [ProgressTracker.vue](/d:/学习/ai-tools/Video-extraction/vue_frontend/src/components/ProgressTracker.vue)

负责展示：

- 当前状态
- 百分比进度
- 流程步骤
- 当前阶段消息
- 错误提示

当前步骤设计为：

1. 下载音频
2. 语音识别
3. AI 摘要
4. 完成

### 3. 转写全文面板

组件： [TranscriptPanel.vue](/d:/学习/ai-tools/Video-extraction/vue_frontend/src/components/TranscriptPanel.vue)

支持：

- 展示转写全文
- 统计字符数
- 切换滚动/全文视图
- 一键复制文本

### 4. AI 摘要面板

组件： [SummaryCard.vue](/d:/学习/ai-tools/Video-extraction/vue_frontend/src/components/SummaryCard.vue)

支持：

- 渲染 Markdown 摘要
- 展示模型名称
- 标记是否走了降级模型
- 一键复制摘要

## 关键代码说明

### `App.vue`

应用主页面，负责：

- 页面整体布局
- 启动时健康检查
- 提交任务
- 连接 WebSocket
- 控制进度和结果面板显示

### `services/api.js`

负责 HTTP 请求封装，包括：

- 创建任务
- 查询任务状态
- 健康检查

### `composables/useTaskProgress.js`

负责 WebSocket 生命周期管理，包括：

- 建立连接
- 接收消息
- 自动重连
- 任务完成后断开
- 状态重置

## 环境变量

当前前端通过 [.env](/d:/学习/ai-tools/Video-extraction/vue_frontend/.env) 读取后端地址：

```env
VITE_API_BASE_URL=http://localhost:8081
VITE_WS_BASE_URL=ws://localhost:8081
```

这意味着前端默认直接请求 `8081` 的后端。

## 开发启动

```powershell
cd vue_frontend
npm install
npm run dev
```

默认开发端口见 [vite.config.js](/d:/学习/ai-tools/Video-extraction/vue_frontend/vite.config.js)，当前配置为：

- 前端端口：`5174`

## 与后端的联动关系

### HTTP

- `GET /health`
- `POST /api/tasks`
- `GET /api/tasks/{task_id}`

### WebSocket

- `WS /ws/tasks/{task_id}`

典型交互方式：

1. 先创建任务拿到 `task_id`
2. 再根据 `task_id` 建立 WebSocket
3. 在消息流中持续接收状态变化

## 初步功能分析

### 已有优点

- 用户主路径非常清晰
- 实时进度体验完整
- 结果展示区域划分明确
- 已经有一定“产品感”，不是简单表单页面

### 当前前端的边界

它目前更像一个“单任务处理台”，还不是完整业务系统前端，因为还缺少：

- 历史任务列表
- 多任务并发管理
- 用户登录与权限控制
- 结果导出按钮
- 失败重试入口
- 参数模板保存

## 已知问题

### 1. 端口配置历史不一致

[vite.config.js](/d:/学习/ai-tools/Video-extraction/vue_frontend/vite.config.js) 中代理目标是 `8081`，而部分后端脚本和默认配置仍出现 `8000`。如果后端没有按 `8081` 启动，前端会连接失败。

### 2. 组件中存在乱码文本

从当前源码看，部分中文文案和注释在现有环境下显示异常，说明文件编码可能不统一。它不影响我重写文档，但会影响后续维护体验。

### 3. 代理与环境变量是并行存在的

当前既有：

- `VITE_API_BASE_URL` / `VITE_WS_BASE_URL`
- `vite.config.js` 中 `/api` 和 `/ws` 代理

这两套方式都存在，但页面代码优先使用环境变量中的完整地址。后续建议统一策略，避免开发时混淆。

## 建议的下一步优化

- 增加任务历史记录页
- 增加导出 Markdown / 文本能力
- 补充失败重试和错误指引
- 统一端口和请求策略
- 统一中文编码为 UTF-8
- 删除模板残留文件，例如未使用的 `HelloWorld.vue`
