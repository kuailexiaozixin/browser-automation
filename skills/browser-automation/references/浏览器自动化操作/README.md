# 浏览器自动化操作（references 域索引）

本域收录"如何正确操作浏览器"的判据，属工作流第二项 `references/` 的细化；只在 `subskills/` 官方指引无法覆盖该细节时读取。工具箱索引在本域之外的 `references/toolbox.md`（跨场景共用）。判据篇统一三段式：判据（why，工具无关）+ 做法（how）+ 来源标注；命令参数以工具实时帮助为准，本文不写死。

## 场景内工作流主线（按此顺序推进，文档按环节协同）

本域各篇不是并列清单，而是一条操作闭环上的环节；按"连接 → 会话 → 观察 → 交互 → 取证 → 收尾"推进，每步读对应篇，篇章之间以上一步的产物为输入：

1. **连接**：按母 SKILL 第 1 步的 `route` 连上带登录态的浏览器——扩展优先、CDP 回退；识别/连接/调用三步链见 [governance/extension-connection.md](governance/extension-connection.md)，连接纪律见 [session/session-etiquette.md](session/session-etiquette.md)。
2. **会话定界**：定稳定会话名、记账本任务新开标签、复用登录态而非重新登录——[session/session-and-state.md](session/session-and-state.md) 与 [session/cooperation.md](session/cooperation.md)；命名会话承载不同身份做隔离。
3. **观察定位**：先快照后截图，认身份与可交互元素——[session/observation-and-identity.md](session/observation-and-identity.md)；读页面正文/数据用快照、DOM 无法表达（canvas）才截图。
4. **交互**：按页面元素类型取对应篇（对话框 / 下拉 / iframe / 拖放上传 / 下载 / 滚动视口 / PDF 等），见 [interaction/](interaction/README.md)；真输入与合成事件的区别见 [interaction/input-authenticity.md](interaction/input-authenticity.md)。
5. **取证 / 断言**：需要可复核证据时按母 SKILL 第 5 步「确定性 E2E 取证闭环」走 PASS 门禁；静态问题无浏览器读取见 [interaction/static-content-fetch.md](interaction/static-content-fetch.md)。
6. **收尾**：单会话长连、用完 `detach`（不 `close`）、新开标签/组即开即清、跑 post-flight 归零——完整纪律见 [governance/browser-lifecycle-discipline.md](governance/browser-lifecycle-discipline.md)，安全边界与敏感操作闸门见 [governance/agent-safety.md](governance/agent-safety.md)。

**跨场景协同**：任一步遇到失败 / 异常 / 性能回退，转母 SKILL 第 5 步「纪律化诊断回路」；性能热点采样见 [interaction/cpu-profiler.md](interaction/cpu-profiler.md)。目标是 Electron 桌面应用而非网页时，改走 [platform/electron-desktop-app.md](platform/electron-desktop-app.md)。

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
