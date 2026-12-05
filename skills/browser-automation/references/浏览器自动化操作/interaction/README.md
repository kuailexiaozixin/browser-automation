# 交互手法判据集（interaction）

本目录收录**页面级交互手法**判据：遇到某类页面交互时，为什么这么做、以及在七件套里怎么做。会话 / 身份 / 协作见上级 `session/`，安全见 `governance/`，Electron 见 `platform/`。

## 笔记结构（三段式）

1. **判据（why，工具无关）**：浏览器 / DOM / CDP 层面的原理与踩坑原因。
2. **做法（how）**：用 playwright-cli 等依赖工具的命令形态。
3. **来源标注**：判据性质 + 命令来源（以工具实时帮助为准）。

## 文档清单

| 文档 | 何时读 |
|---|---|
| [dialogs.md](dialogs.md) | 出现 alert / confirm / prompt / beforeunload，对话框阻塞流程时 |
| [screenshots.md](screenshots.md) | 需要截图、换算坐标、全页截图时 |
| [iframes-and-shadow-dom.md](iframes-and-shadow-dom.md) | 元素在 iframe 或 shadow DOM 里时 |
| [dropdowns.md](dropdowns.md) | 原生 select 或自定义下拉 / 搜索框时 |
| [drag-and-upload.md](drag-and-upload.md) | 拖放元素或文件上传时 |
| [downloads.md](downloads.md) | 需要判定"下载真的发生了"时 |
| [scroll-and-viewport.md](scroll-and-viewport.md) | 滚动、改视口、设备与偏好模拟时 |
| [pdf.md](pdf.md) | 页面转 PDF 时 |
| [static-content-fetch.md](static-content-fetch.md) | 第 2 步成本分流判定为静态内容后，转到这里选具体的无浏览器读取方式 |
| [concurrent-contexts.md](concurrent-contexts.md) | 多个任务要并行且互不干扰时，用有界并发与 owner 隔离 |
| [cpu-profiler.md](cpu-profiler.md) | 需要定位 JS 性能热点、采样函数自耗时时 |
| [challenge-flow.md](challenge-flow.md) | 要验证挑战（Turnstile 类）流程在通过/失败下的表单行为时 |
| [fingerprint-observe.md](fingerprint-observe.md) | 想知道当前浏览器暴露哪些指纹信号、保持配置一致时；扩展模式复用真实指纹/cookie/行为轨迹 |
| [input-authenticity.md](input-authenticity.md) | 动作要不要过"像不像人"这关时：isTrusted 真输入 vs 合成事件的分水岭与行为痕迹 |

## 通用纪律

- **先取快照再交互**：`snapshot` 给元素 ref，优先用 ref 定位，其次唯一 CSS 选择器。
- **动作后看反馈**：Modal state / Page / Events / Snapshot 等段落要看；未处理的对话框会阻塞后续所有命令。
- **不伪造状态**：不用脚本覆盖 dialog / 滚动 / 请求；`run-code` 调用工具标准接口属原生能力。
- **会话命名**：`-s=<session>` 用独立命名会话，避免触碰使用者日常浏览器。
- **路径占位**：`<...>` 尖括号表示由使用者按实际填入。
