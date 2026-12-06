# 下载（download）

## 判据（why，工具无关）

- **浏览器触发的下载 ≠ 直接抓取内容**：站点里点"下载"按钮走的是浏览器下载管道——会产生下载事件、有建议文件名、落到下载目录；而用 HTTP 请求直接取 URL 只是拿到字节，不会走这条管道。要模拟用户"点下载"，就得走前者。
- **判定下载真的发生的信号**：仅看页面没报错不够。可靠的证据是捕获到 download 事件、拿到建议文件名，并看到"开始下载/已下载到某路径"的事件记录；三者齐备才算下载真正发生。
- **副作用提醒**：触发下载时浏览器可能自动打开下载中心（如新标签），这是正常现象，收尾时留意不要把它误当成任务标签。

**为什么不能直接对 URL 发请求冒充"点下载"**：两者观测到的行为完全不同。HTTP 直取只证明"这个 URL 能取到字节"，浏览器下载管道才证明"用户点按钮会触发一次下载事件、落到某路径、带建议文件名"。若脚本要验证的是入口行为（按钮、响应头、事件链），直取会给出真实产物却掩盖触发环节损坏——线上用户点不出来，测试却全绿。判入口问题必须走管道，判字节内容才可直取，两件事不可互换。

**为什么判定下载发生要三件齐备**：页面无报错只能说明脚本没抛错，不证明下载真的发生；很多实现下点击后若无下载事件，页面照样静默。建议文件名证明事件被捕获，开始/已下载两条事件记录证明字节落盘，三者缺一都可能出现"看似成功、实则无物"的假绿。

## 工具做法（how，七件套命令形态）

工具：playwright-cli。

**1）点下载按钮并捕获下载事件**：用 `run-code` 把"等待下载事件"和"点击"并行发起，避免事件先发生而漏捕。

```
playwright-cli -s=<session> run-code "async page => { const [d] = await Promise.all([page.waitForEvent('download'), page.locator('#dlBtn').click()]); return {name: d.suggestedFilename()}; }"
```

返回的 `name` 来自 `suggestedFilename()`，即建议文件名。

**2）看事件记录确认落盘**：同一命令的输出 Events 段会出现 `Downloading file ...` 与 `Downloaded file ... to "<路径>"` 两条记录。建议文件名 + 这两条事件，就是下载确实发生的完整证据。

**3）查看标签变化**：

```
playwright-cli -s=<session> tab-list
```

下载后可能多出一个下载中心标签（如 `edge://downloads-hub/`），属正常副作用。

**补位：chrome-devtools-mcp（需要看下载请求本身、确认触发链路时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集；`pageId` / `reqid` 取自实时页面列表与请求列表，均现读、不写死。

- `list_network_requests { pageId, resourceTypes? }`：按资源类型过滤请求列表，找到触发下载的那个请求及其状态码。
- `get_network_request { pageId, reqid }`：看单条请求的响应头（如 `Content-Disposition`），判断它是否本应触发下载。

判据：下载事件的捕获用 playwright-cli 的 `waitForEvent('download')`；当要确认"请求是否真的返回了下载响应"时，用请求面证据补充。

**命令参数来源**：`run-code` / `tab-list` 以 playwright-cli 命令面及 `--help` 为准；`waitForEvent('download')`、`suggestedFilename()` 是 `run-code` 内的标准 Playwright API；chrome-devtools-mcp 工具名与参数取自其工具面。

## 来源标注

- 判据性质：浏览器下载管道与直接抓取的区别、下载发生的判定信号、下载中心副作用——均为浏览器下载机制通用原理，工具无关。
- 命令来源：`run-code` / `tab-list` 及 `waitForEvent('download')` 等标准 API 取自 playwright-cli 命令面，参数以工具实时 `--help` 为准。
