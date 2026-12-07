# 浏览器自动化操作（references 域索引）

本域收录"如何正确操作浏览器"的判据，属工作流第二项 `references/` 的细化；只在 `subskills/` 官方指引无法覆盖该细节时读取。工具箱索引在本域之外的 `references/toolbox.md`（跨场景共用）。判据篇统一三段式：判据（why，工具无关）+ 做法（how）+ 来源标注；命令参数以工具实时帮助为准，本文不写死。

## 子域导航

| 子域 | 何时读 |
|---|---|
| [interaction/](interaction/README.md) | 遇到具体页面交互（对话框、截图、iframe、下拉、拖放上传、下载、滚动视口、PDF） |
| [session/](session/README.md) | 涉及会话命名、登录态、多 agent 共享、人机协作、观测质量 |
| [governance/](governance/README.md) | 涉及安全边界、敏感操作确认、不可信数据 |
| [platform/](platform/README.md) | 目标是 Electron 桌面应用而非普通网页 |

## 逐篇速查

**interaction（元素级交互）**：[dialogs](interaction/dialogs.md) 对话框 · [screenshots](interaction/screenshots.md) 截图 · [iframes-and-shadow-dom](interaction/iframes-and-shadow-dom.md) iframe/影子 DOM · [dropdowns](interaction/dropdowns.md) 下拉 · [drag-and-upload](interaction/drag-and-upload.md) 拖放上传 · [downloads](interaction/downloads.md) 下载 · [scroll-and-viewport](interaction/scroll-and-viewport.md) 滚动视口 · [pdf](interaction/pdf.md) 页面转 PDF · [static-content-fetch](interaction/static-content-fetch.md) 静态内容无浏览器读取 · [concurrent-contexts](interaction/concurrent-contexts.md) 并发上下文隔离 · [cpu-profiler](interaction/cpu-profiler.md) JS 性能热点采样 · [challenge-flow](interaction/challenge-flow.md) 挑战流程验证 · [fingerprint-observe](interaction/fingerprint-observe.md) 指纹信号观测 · [input-authenticity](interaction/input-authenticity.md) 真输入 vs 合成事件

**session（会话与身份）**：[session-and-state](session/session-and-state.md) 会话隔离/登录态 · [session-etiquette](session/session-etiquette.md) 连接纪律 · [cooperation](session/cooperation.md) 人机协作 · [observation-and-identity](session/observation-and-identity.md) 观测质量与身份正交

**governance / platform**：[agent-safety](governance/agent-safety.md) Agent 安全纪律 · [browser-lifecycle-discipline](governance/browser-lifecycle-discipline.md) 浏览器生命周期（复用/保持打开/扩展优先/CDP ws://） · [extension-connection](governance/extension-connection.md) 官方扩展的识别→连接→调用三步链 · [extension-inventory](governance/extension-inventory.md) 各种扩展的清单枚举与可连/可调边界 · [electron-desktop-app](platform/electron-desktop-app.md) Electron CDP 附着

网络请求/mock/离线的完整判据在 `Web自动化测试/runtime/network.md`（跨域指针）。

**跨域参考**：流量存档（HAR）的录制矩阵/识别/提取/回放/凭据卫生见 [../逆向/har-guide.md](../逆向/har-guide.md)。
