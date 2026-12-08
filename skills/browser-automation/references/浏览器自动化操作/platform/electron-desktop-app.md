# Electron 桌面应用自动化（CDP 附着）

## 判据（why，工具无关）

Electron 桌面应用的窗口本质是一个 Chromium 渲染进程，开启远程调试后可以通过 **CDP（Chrome DevTools Protocol）端点**附着上去，像操作普通网页一样操作它。与常规浏览器自动化有几条关键差异：

- **先"附着现有窗口"，不是"启动新浏览器"**：目标应用通常已经在运行，正确做法是从调试端点发现它已打开的目标页并附着；不要把桌面应用当成 URL 去新开一个浏览器实例，那会得到与目标无关的页面。
- **页面可能走自定义协议**：Electron 应用常用自定义 scheme（形如 `<自定义协议>://...`）作为页面地址，而不是 `http://<host>:<port>`。发现目标时要按靶点列表里的真实 `url` / `type` 识别，不要假设它是 HTTP；GUI 服务器另开的 HTTP 端口往往是另一条带鉴权的通道，不等于 CDP 调试端点。
- **不要对现有靶点页用 `goto` 去"切换窗口"**：`goto` 会把当前附着的那张页面导航走（离开原应用界面），而不是切到另一张已存在的窗口。要操作某个现有窗口，就从靶点列表选出对应那张 page 对象直接操作；只有确实需要导航时才 `goto`，并知道它会改变当前页。
- **CDP 的可见面有限**：DOM 读写、点击、填表、抓包、`Runtime.evaluate`、控制台这类**页面层**能力都能用；而托盘、系统菜单等**Electron 原生层**未必够得到，能力边界要如实说明，不要假装能操作。
- **URL / 端口 / PID 都是运行时事实**：调试端口、target id、页面数量、按钮数量都随会话变化，必须现场读取，不能写死。

**为什么是"附着现有窗口"而不是"启动新实例"**：桌面应用的价值在它的运行态——已加载的登录态、会话数据、当前工作区。新开一个应用实例，拿到的是全新空白页（重新登录、重新初始化），与目标当前状态无关，附着到现有窗口才能操作"它此刻正在显示的那个界面"。启动新实例只在目标未运行、且你确需一个干净环境时才用。

**为什么 `goto` 不等于"切窗口"**：CDP 里一张"窗口/标签"对应一个 target（page）。`goto` 作用在**当前附着的那张 page 上**，会把它的文档导航走——等于让这张页面跳到别的地址，不是把视图切到另一张已存在的窗口。要操作另一张已打开的窗口，正确做法是从靶点列表（`/json/list` 等）里选出那张 target 的 page 对象、附着到它再操作；只有"确实要当前页导航到某地址"才用 `goto`，并且明确它改变的是当前页本身。

**为什么"页面常走自定义协议、要按真实 url 识别而非假设 HTTP"**：Electron 应用把资源打包进 `file://` 或自定义 scheme（`<自定义协议>://...`），首屏地址不是 `http://<host>:<port>`。若按"它是 HTTP 页面"去猜 host/port，会连错或连不上；判据是**从靶点列表读每项真实的 `url` 与 `type`**，按 url 关键字选中要操作的那张，而不是假设它是 HTTP。另要注意：GUI 服务器另开的 HTTP 端口常是另一条带鉴权的 API 通道，不等于 CDP 调试端点，两者不可混用。

**为什么"URL/端口/PID 必须现读、不写死"**：调试端口由应用启动参数决定、target id 每次启动都变、页面数量随用户开窗口增减——这些都是运行时事实。写死任何一项，重跑就断（连到上一次的端口/id 已不存在）。判据落在"现场从 `/json/version`、`/json/list` 读，再据此附着"，把一切会变的量都留到运行时现读。

## 工具做法（how，七件套命令形态）

**场景区分**：本篇的 HTTP `/json/*` 发现针对的是 **Electron 应用自身启动时暴露的调试端点**（应用自带的端口，通常 HTTP 路由可用）。若要连的是**用户日常 Edge/Chrome 浏览器**（带登录态），一律走 `governance/browser-lifecycle-discipline.md` 的纪律——扩展优先，回退时读 `DevToolsActivePort` 拼 `ws://` 端点，不依赖 HTTP 端点，且全程不关闭/不重启浏览器。两者不可混用。

目标发现：先用调试端点的 HTTP 接口列出靶点（chrome-devtools-mcp / CDP，七件套内）。

```
GET http://127.0.0.1:<调试端口>/json/version     # 浏览器级信息 + webSocketDebuggerUrl
GET http://127.0.0.1:<调试端口>/json/list        # 目标列表；每项含 type / url / title / webSocketDebuggerUrl
```

从列表中按 `type == "page"` 与目标 `url` 选出要操作的那张页（自定义协议页按真实 url 识别）。`<调试端口>` 由应用启动时决定，现读不写死。

**路 A — Playwright 库附着（推荐，编程式）**：用 Playwright 的 CDP 连接能力直接附着，拿到现有页面对象后即可用标准 locator / evaluate 操作。

```js
const browser = await chromium.connectOverCDP('http://127.0.0.1:<调试端口>');
const page = browser.contexts()[0].pages().find(p => p.url().includes('<目标 url 关键字>'));
await page.evaluate(() => document.title);   // 读页面；不要 goto 去切窗口
```

**路 B — 原生 JavaScript 裸 CDP（零依赖）**：用运行时自带的 `fetch` + `WebSocket` 直接发 CDP 命令，适合只读探查或轻量脚本。

```js
const list = await (await fetch('http://127.0.0.1:<调试端口>/json/list')).json();
const page = list.find(t => t.type === 'page');
const ws = new WebSocket(page.webSocketDebuggerUrl);
ws.onopen = () => ws.send(JSON.stringify({
  id: 1, method: 'Runtime.evaluate',
  params: { expression: 'document.title', returnByValue: true }
}));
ws.onmessage = e => console.log(JSON.parse(e.data).result.result.value);
```

CDP 方法是标准协议：`Runtime.evaluate` 执行页面表达式、`Page.navigate` 导航、`Network.*` 抓包等。

**路 C — chrome-devtools-mcp 附着（需结构化工具/快照时）**：以附着模式连到现有调试端点，再用其工具面操作。

```
chrome-devtools-mcp --browserUrl http://127.0.0.1:<调试端口>
# 或 --wsEndpoint <浏览器级 webSocketDebuggerUrl>
```

附着后先用 `list_pages` 列出目标、拿到 `pageId`（数字），再以该 `pageId` 调 `take_snapshot` / `evaluate_script` / `click` 等工具——`pageId` 与快照里的 `uid` 都取自实时输出，不写死。

**能力边界**：三路都只能覆盖页面层；托盘、系统菜单等原生层若 CDP够不到，就如实说明，不臆造操作。

**复现路径决策（reload vs relaunch）**：改完代码后如何重建现场，取决于改动落在哪一层——

- **仅渲染层/前端改动**：刷新现有页面或 Electron 窗口即可，不必重启应用。
- **主进程 / 预加载脚本 / 启动代码改动**：必须重启应用，刷新页面不会重新执行这些代码。
- **对进程归属或启动逻辑有新疑问**：直接重启，不要靠猜测继续；不确定时重启比在错误现场上排查更省时间。

判据：改动若在"刷新不会重新加载"的层（主进程/preload/启动），就必须重启；拿不准就重启而非猜。

## 来源标注

- 判据 = 通用原理（工具无关）：CDP 附着模型、自定义协议页面识别、`goto` 会导航走当前页而非切换窗口、页面层与原生层的能力边界、改后复现按改动分层选 reload/relaunch、运行时事实现读不写死。
- 命令 = 取自工具的命令面 / API：`connectOverCDP` 与裸 CDP 方法来自 Playwright 与 CDP 标准协议，`--browserUrl` / `--wsEndpoint` 与 MCP 工具名来自工具自身帮助；参数以实时 `--help` 为准。
