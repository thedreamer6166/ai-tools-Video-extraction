# Contributing

感谢你关注这个项目。

## 开发约定

- 前端目录：`vue_frontend/`
- 后端目录：`fastapi_backend/`
- 根目录文档优先维护 [README.md](/d:/学习/ai-tools/Video-extraction/README.md)
- 功能变更记录统一维护在 [更改功能文档.md](/d:/学习/ai-tools/Video-extraction/更改功能文档.md)

## 提交前建议

- 不要提交真实 `.env`
- 不要提交日志、下载结果、构建产物和虚拟环境
- 前端变更后至少执行一次可用性验证
- 后端接口变更后至少确认 `/health` 和主流程接口可用

## 提交信息建议

- `feat: add ...`
- `fix: resolve ...`
- `docs: update ...`
- `refactor: improve ...`

## Pull Request 建议

- 说明改动目标
- 说明影响范围
- 说明测试方式
- 如涉及 UI，附截图
