# WebView 类桌面应用自动化（七件套）

## 判据（why，工具无关）

WebView 类桌面应用（在原生窗口里嵌一个 Chromium 系 WebView 控件的应用，如基于 WebView2 / WebKit / QtWebEngine 的壳）和常规浏览器、Electron 都不同：它的窗口是**原生程序**，页面由**嵌入式 WebView 渲染**，自动化要跨过"原生壳 → WebView 渲染引擎 → 页面"三层。理解下面几条，才知道为什么七件套里有的能用、有的要特殊配置、有的根本不适用。

- **先让宿主显式开启远程调试端口**：嵌入式 WebView 默认**不对外暴露 CDP 端口**——这和 Electron 应用可能自带调试端点不同。要让外部工具接管，必须由宿主在创建 WebView 环境时把 `--remote-debugging-port=<端口>` 追加到浏览器启动参数；没有这一步，任何 CDP 客户端都连不上。把它当普通浏览器直接 `connectOverCDP` 一个猜出来的端口，必然失败。
- **"F12 DevTools"不等于"暴露 CDP 端口"**：宿主自己的调试开关（如打开开发者工具界面）只是给人看的 GUI，**不等于对外部进程开放了 CDP 端口**。外部工具（Playwright / MCP / Puppeteer）要接管，必须显式开端口，两者是独立的两套机制。
- **开端口只是第一步，还要处理 CDP 的 WebSocket 来源校验**（WebView2 特有的坑）：CDP WebSocket 握手若携带 `Origin` 头，浏览器会校验并返回 **403**（报 "Rejected an incoming WebSocket connection from the ... origin"，提示需要 `--remote-allow-origins`）。**两套互斥方案，按客户端库选其一**：
  - **方案 A（首选）·握手不带 Origin**：非浏览器客户端本就不必发 Origin（RFC 6455），不动安全设置即可连上。Node 原生 WebSocket（`new WebSocket(wsUrl)`）、browser-automation 的 cdp.mjs、Playwright 框架自动处理 Origin，均属此类——可连未放行 flag 的端点。Python `websocket-client` 用 `create_connection(ws_url, suppress_origin=True)` 去 Origin（`origin=''` 不可靠）。详见 `governance/browser-lifecycle-discipline.md` 的去 Origin 参考写法表。
  - **方案 B·放行来源**：若客户端固定带 Origin 且无法去掉（如 `websocket-client` 主动发 `header=['Origin: ...']`，该库即使不传 header 也会自动补 Origin），则在环境创建前追加 flag `--remote-allow-origins=*`（经环境变量 `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` 或环境选项的 `AdditionalBrowserArguments` 传入，时机必须在环境创建之前）。放行后带任何 Origin 或不带都 OK，但放宽了 CDP 访问来源、有安全权衡。本技能 CDP 截图通道（cdp.mjs）即选此路线（它主动带 Origin）。
  - **判据**：先定客户端库是否自动补 Origin，再选 A 或 B，不要混用。
- **能力分两层，别混为一谈**：页面上能看到的（DOM、点击、填表、截图、`Runtime.evaluate`、控制台、抓包）走 CDP / 页面注入，页面层能力基本都能用；窗口状态可经 CDP `Browser` domain 读写（见下）；而托盘、系统原生菜单、原生对话框 CDP 够不到，需要宿主自己暴露的桥接或平台 API。如实说明边界，不要假装能操作原生层。
- **就绪判定要多维，别只等 `load`**：桌面壳的页面"加载完成"不等于"可驱动"——综合 DOM 完成、有内容、宿主 API 就绪、UI 静止（idle）多维判断，比单一 `load` 事件稳健；健康探针要独立于会阻塞的 API（否则 UI 线程卡在原生对话框时，探活也跟着挂）。
- **运行时事实现读，不写死**：调试端口、目标 id、页面数量、元素引用都随会话变化，必须现场从端点/快照读取。
- **驱动侧线程亲和是硬约束**：Playwright sync API 的 greenlet 绑定创建线程，同一 engine/连接跨线程调用会报 `Cannot switch to a different thread`；每线程各起一个 browser 在并发时又会资源争抢、launch 超时。长连 CDP 会话应在单一线程内复用；多请求并发进入时用「单一专用 worker 线程持有唯一 engine + 队列派发（调用方等待结果）」，让调用并发、执行串行。不要用多线程并发 attach 同一 engine。
- **识别前端 JS 挑战页用稳定字面、不认字节数**：某类 WAF 的挑战页对不同 URL 返回同一份固定模板，判据取页面内两个稳定字面（`arg1` 与 `renderData` 同时出现），**不要拿响应字节数当判据**——模板改文案字节数就漂，而拼装页（含导航/页脚）即使字节数碰巧相同也不是挑战页。JSON 响应含这些词、或字面藏在注释里都要排除，先判 `Content-Type`/结构再判字面。

**为什么"页面层 CDP 可用、部分原生层也够得到、另有一部分够不到"**：WebView 里的页面本质是一个 Chromium 渲染进程，CDP 是 Chromium 的调试协议，所以页面层能力天然可用。**窗口状态是例外**——CDP 的 `Browser` domain 能读写窗口边界/状态（`Browser.getWindowForTarget` 拿 windowId、`Browser.getWindowBounds`/`Browser.setWindowBounds` 读写 bounds，含 `windowState: minimized/maximized/normal`），WebView2 下 `setWindowBounds` 能把窗口最小化并读回。但**托盘图标、系统原生菜单、原生文件/消息对话框**属于宿主原生进程，不在 Chromium 渲染树/窗口树里，CDP 没有对应 domain，只能靠宿主暴露的桥（页面注入的 JS API 调回宿主）或操作系统 API。切不可把"窗口状态可控"与"原生层全够不到"混为一谈。

**为什么"截图走 CDP、交互走页面注入"要分开**：截图必须靠底层渲染器 CDP（页面合成层截图有空洞问题，且只有 Chromium 系有 CDP 端口），而 DOM 读取/点击/填表走页面注入 JS 更稳、且跨平台（WebKit 系没有 CDP 端口也能做交互）。因此工具应把"看"（截图，CDP）与"操作"（DOM/API，注入）拆成独立通道并各自标注平台边界，而不是全压在 CDP 上。

## 场景区分（先定连接通道，再谈工具形态）

WebView 自动化与另外两类场景严格区分，不可混用：

| 场景 | 连接通道 | 本篇是否适用 |
|---|---|---|
| **嵌入式 WebView 控件应用**（本篇） | 宿主显式开 `--remote-debugging-port`，外部工具经 CDP 附着；握手不带 Origin（403 时按需放行来源） | ✅ 本篇 |
| Electron 桌面应用 | 应用自带调试端点（通常 HTTP `/json/*` 可用），见 [electron-desktop-app.md](electron-desktop-app.md) | ❌ 看姊妹篇 |
| 用户日常浏览器（带登录态） | 扩展优先，回退读 `DevToolsActivePort` 拼 `ws://`，见 `governance/browser-lifecycle-discipline.md` | ❌ 看治理纪律 |

目标发现的通用形态（端口现读不写死）：

```
GET http://<host>:<调试端口>/json/version   # 浏览器级信息 + webSocketDebuggerUrl
GET http://<host>:<调试端口>/json/list      # 目标列表：type / url / title / webSocketDebuggerUrl
```

**host 现读不写死**：WebView2 的 CDP HTTP 端点绑定行为因版本/配置而异——某些版本下 `127.0.0.1:<端口>` 的 `/json/*` 返回 **404**，`localhost:<端口>`/`[::1]:<端口>` 才返回 200，且 `webSocketDebuggerUrl` 给的是 `ws://localhost:<端口>/...`。不要写死 `127.0.0.1`；优先用 `localhost` 或 `ws://` 端点。注意这与治理纪律里"用户浏览器用 DevToolsActivePort 现读、不依赖 http JSON 端点"并不矛盾——那是用户浏览器场景，此处是宿主显式开的 WebView 端口；两者都强调端点现读、不硬编码。

从靶点列表按 `type == "page"` 与目标 `url` 选中要操作的那张。多 WebView 实例/多标签场景要用"按 URL 提示选目标 + 安全回退"的逻辑——url 提示不匹配时跳过所有 http 页、回退到最后一个非 http 候选，是"宁可选到调试页也不误选错页面"的策略，不是 bug。

## 工具做法（how，七件套逐件）

七件套共享同一套 Playwright/Chromium 引擎，区别在调用形态；但**并非每件都适合 WebView 场景**——下面逐件给出"能不能用、怎么用、坑在哪"。命令与参数以各自实时 `--help` / schema 为准，本文只给命令形、不复刻参数全集。

### ① Playwright 库（编程式，推荐用于 WebView）

最灵活、最适合 WebView 自动化的形态——用 `connectOverCDP` 附着到宿主开的调试端口，拿到页面对象后用标准 locator / evaluate 操作。

```js
import { chromium } from 'file://<playwright 安装目录>/index.mjs';
const browser = await chromium.connectOverCDP('http://127.0.0.1:<调试端口>');
const ctx = browser.contexts()[0];
const page = ctx.pages().find(p => p.url().includes('<目标 url 关键字>'));
// 页面层：DOM 读取、点击、填表、截图
const title = await page.evaluate(() => document.title);
await page.screenshot({ path: '<输出路径>' });
```

要点：从 `browser.contexts()[0]` 取现有上下文与页面，**不要对它 `goto` 去"切窗口"**（会把当前页导航走）；`page.screenshot()` 依赖 CDP 端口，若握手带 Origin 被 403 拒绝，按上文首选「不带 Origin」处理。`connectOverCDP` 的 URL 传 `http://127.0.0.1:<端口>` 或浏览器级 `webSocketDebuggerUrl`。需要循环/条件/封装复杂流程时优先用库。

### ② playwright-cli（命令式，逐步探索）

适合交互式"看一步走一步"，快照给紧凑元素引用（token 高效）。会话用 `-s=<session>` 命名。附着 CDP 端点后，用快照 ref 定位、快照→点击/填表→再快照的节奏推进：

```
playwright-cli -s=<session> attach --cdp http://127.0.0.1:<调试端口>
playwright-cli -s=<session> snapshot
playwright-cli -s=<session> click <快照ref>
playwright-cli -s=<session> screenshot
```

命令面以 `playwright-cli --help` 为准。CLI 的优势是无需写脚本即可快速验证某个 WebView 页面能不能驱动、某步流程通不通。

### ③ playwright-mcp（MCP 工具协议）

消费者是 MCP 客户端 / 支持工具协议的 agent。以附着模式连到 CDP 端点后，用 `browser_*` 系列工具操作：`browser_snapshot` 读结构、`browser_evaluate` 求值、`browser_click` / `browser_type` 交互、`browser_take_screenshot` 截图、`browser_network_requests` 抓包、`browser_run_code_unsafe` 跑自定义脚本。工具面与参数以实时 schema 为准（见 `references/toolbox.md` 的 playwright-mcp 节）。

注意：**playwright-mcp 的 `--extension` 是复用日常浏览器登录态用的，不适用于 WebView 应用**——WebView 场景走 CDP 附着，不用 extension。

### ④ Playwright Test runner（结构化测试套件）

要把 WebView 页面操作写成可回归的自动化测试时，用 Test runner（`@playwright/test`）：用例组织、fixture、断言、报告、trace 回放、视觉回归都齐备。关键约束是**浏览器由被测项目 config 的 project 启动**——对 WebView 应用，要配置成连到宿主已开的调试端点（而非 launch 新浏览器），或在 fixture 里 `connectOverCDP`。命令与 config 细节见 `references/Web自动化测试/runner/playwright-test-runner.md`。

### ⑤ PlayWright Extension（登录态复用）

扩展形态用于"复用用户日常浏览器的登录态"。**对 WebView 类应用一般不适用**——WebView 应用有自己的会话数据（存在宿主的用户数据目录里），不是用户日常浏览器的 profile。若确实要复用某个已登录 WebView 的会话，正确做法是附着到那个运行中的应用窗口（CDP），而不是扩展。扩展的识别/连接/调用纪律见 `governance/extension-connection.md`。

### ⑥ ChromeDevTools（浏览器级调试端点）

ChromeDevTools 提供 CDP 端点发现的原语（`cdp list|version|eval|send` 等，经 `scripts/run.py` 分发）：`cdp list` 列靶点、`cdp version` 读浏览器级信息、`cdp eval '<表达式>'` 求值、`cdp send <Domain.method> [参数json]` 发原生 CDP 命令。适合**只读探查 / 轻量脚本 / 验证端点是否通**——零依赖、不写脚本就能确认"端口开没开、目标在不在、表达式能不能求值"。参数以 `--help` 为准，端口现读不写死。

### ⑦ chrome-devtools-mcp（结构化 CDP 工具）

以附着模式连到 CDP 端点，用其工具面做快照、求值、点击等，适合需要结构化工具/快照的场景：

```
chrome-devtools-mcp --browserUrl http://127.0.0.1:<调试端口>
# 或 --wsEndpoint <浏览器级 webSocketDebuggerUrl>
```

附着后先用列页工具拿 `pageId`，再以该 `pageId` 调快照 / 求值 / 点击工具——`pageId` 与快照里的元素引用都取自实时输出，不写死。

### 七件套选择速查

| 任务形态 | 选哪件 |
|---|---|
| WebView 页面自动化、循环/条件/复杂断言 | ① Playwright 库（`connectOverCDP`） |
| 逐步探索、token 高效、快速试流程 | ② playwright-cli |
| 接入 MCP 工具链、agent 驱动 | ③ playwright-mcp |
| 可回归的结构化测试套件 / CI | ④ Playwright Test runner |
| 复用日常浏览器登录态 | ⑤ Extension（**一般不适用 WebView**，见上） |
| 端点发现 / 只读探查 / 原生 CDP 命令 | ⑥ ChromeDevTools（`cdp.*`） |
| 结构化 CDP 快照 / 工具式驱动 | ⑦ chrome-devtools-mcp |

## 能力边界（如实标注）

- **页面层可用**：DOM 读写、点击、填表、`Runtime.evaluate`、控制台、网络抓包、截图（Chromium 系 + 端口 + 放行 flag）。
- **窗口状态可控**：`Browser.getWindowForTarget` → `Browser.getWindowBounds`/`setWindowBounds` 可读写窗口边界与 `windowState`（minimized/maximized/normal），Chromium 系（含 WebView2）可用；WebView2 下控制的是 WebView2 顶层窗口（edgechromium 后端即应用主窗口）。
- **原生层够不到**：托盘图标、系统原生菜单、原生文件/消息对话框——CDP 无对应 domain；需要宿主暴露的桥接或平台 API，工具本身无能为力。
- **截图平台受限**：CDP 截图仅 Chromium 系（WebView2 / QtWebEngine）；WebKit 系无 CDP 端口，截图能力缺失，但页面注入类交互（DOM/点击）仍可做。
- **端口与放行 flag 的时机**：`--remote-debugging-port` 必须在 WebView 环境创建前设，时机错了连接全失败；若确需 `--remote-allow-origins=*` 放行来源，也必须在环境创建前设，但它放宽了 CDP 访问来源、有安全权衡，非必要不用（首选握手不带 Origin）。
- **不是所有件都适用**：Extension 形态对 WebView 一般无用（会话在宿主数据目录，不在日常浏览器 profile）。

## CDP 直连补位手法（对话框应答 / 导航窗口期调用 / 右键菜单）

七件套封装之外的三个 CDP 层缺口：① 七件套工具命令覆盖不到的 js 对话框应答、② 导航销毁执行上下文时的调用悬挂、③ CDP 右键不触发页面 contextmenu。直连 CDP（WebSocket / `connectOverCDP` 后用 `Runtime.evaluate` / `Input.*`）时会遇到，工具无关：

**1）js 对话框（alert/confirm/prompt）须用 CDP 原生命令应答**：WebView 壳里宿主常不开 DevTools，对话框不会以 Modal state 呈现给外部命令行工具——直连 CDP 时先 `Page.enable` 收集 `Page.javascriptDialogOpening` 事件（拿到 `type`/`message`），再用 `Page.handleJavaScriptDialog` 应答：`{"accept": true|false}`；**prompt 要回填输入文本时参数名是 `promptText`**（不是 playwright 惯用的 `value`/`text`），不回填时 prompt 拿到 null。对话框四类语义、未处理会阻塞后续命令的判据与 [`../interaction/dialogs.md`](../interaction/dialogs.md) 相同，本条只补 CDP 直连路径的命令形态。

**2）导航窗口期内不得 await 宿主桥调用，改"发射 + 轮询中转"**：任何会触发导航的调用（宿主 js_api 的 navigate/load 类命令）在导航落地瞬间销毁当前执行上下文——此后对这个上下文发的 `Runtime.evaluate`（含 await 中的）全部落空或悬挂。形态：

```js
// 发射：不 await，把结果写进 window 上的中转变量
evaluate(`(function(){window.__probe_val=undefined;window.__probe_err=null;
  try{Promise.resolve(${callExpr}).then(v=>{window.__probe_val=v}).catch(e=>{window.__probe_err=String(e)});}
  catch(e){window.__probe_err=String(e)}return 1;})()`);
// 轮询：反复 evaluate 同步表达式读中转变量（表达式必须同步可求值）
evaluate(`(function(){return JSON.stringify({v:window.__probe_val===undefined?null:window.__probe_val,e:window.__probe_err})})()`);
```

**连带陷阱：等待函数轮询的表达式必须同步可求值**。把「调用返回 Promise 的桥方法」直接写进轮询表达式（如 `waitFor(api.someMethod().then(...))`）时，每轮 evaluate 得到一个 Promise 对象、`=== true` 永远不成立——表现为"目标明明完成了却一直等到超时"，是确定性假失败而非时序 flaky。含 Promise 的判定一律走上面的中转写法，轮询表达式只留同步读值。

**3）CDP 右键在 WebView 里不触发页面 contextmenu，须补发合成事件**：`Input.dispatchMouseEvent`（`button:"right"`）在 WebView2 下不保证派发 DOM `contextmenu` 事件——页面自绘的右键菜单（靠 `document.addEventListener('contextmenu')` 驱动）收不到。补发形态：右键 dispatch 后，对 `document.elementFromPoint(x,y)` 补 `dispatchEvent(new MouseEvent('contextmenu', {bubbles:true, cancelable:true, clientX, clientY}))`。注意这产出的合成事件 `isTrusted=false`——对宿主自绘菜单（自家 UI，只认事件类型）足够；要过站点行为关的场景不适用（见 [`../interaction/input-authenticity.md`](../interaction/input-authenticity.md)）。

## 复现路径决策（reload vs relaunch）

WebView 应用改完代码后如何重建现场，取决于改动落在哪一层：

- **仅页面/前端改动**：刷新现有 WebView 页面即可，不必重启宿主应用。
- **宿主/原生壳/启动代码改动**（含调试端口、放行 flag 这类环境参数）：必须重启宿主应用——这些在环境创建时生效，刷新页面不会重新执行。
- **拿不准就重启**：不确定时重启比在错误现场上排查更省时间。

判据：改动若在"刷新不会重新加载"的层（宿主/启动/环境参数），必须重启；端口/flag 这类尤其如此——它们只在 WebView 环境创建那一刻读取。

## 来源标注

- 判据 = 通用原理（工具无关）：嵌入式 WebView 的三层结构、远程调试端口须宿主显式开启、F12≠暴露端口、CDP WebSocket 的 Origin 校验与 403 处置（首选不带 Origin、慎放行来源）、页面层与原生层能力边界、多维就绪、分通道架构、运行时事实现读不写死、复现按改动分层选 reload/relaunch、js 对话框的 CDP 应答（`promptText` 参数）、导航窗口期"发射 + 中转变量 + 轮询同步读值"、CDP 右键不触发 contextmenu 须补发合成事件（`isTrusted=false` 边界见 `interaction/input-authenticity.md`）。
- 命令 = 取自工具的命令面 / API：`connectOverCDP` / locator / screenshot 来自 Playwright，`browser_*` 来自 playwright-mcp 工具协议，`cdp list|version|eval|send` 与 `scripts/run.py` 来自本工具箱，`chrome-devtools-mcp --browserUrl/--wsEndpoint` 来自工具自身帮助；参数以实时 `--help` / schema 为准。
- 实测结论（403 陷阱、多维就绪、分通道、目标选择、白名单注入）= 来自已验证的实践结果，此处只保留工具无关的通用结论，不标注具体来源。
