# 浏览器生命周期纪律（复用优先、绝不误关）

## 判据（why，工具无关）

用户日常使用的浏览器里装着最有价值的东西：登录态、cookies、打开的标签、正在浏览的页面。自动化一旦"顺手关掉浏览器"或"另起一个干净实例"，轻则丢登录态、重则打断用户正在进行的工作。所以浏览器生命周期的总原则是**复用现有、保持打开、不擅自重启**：

- **不关闭**：绝不主动终止/关闭/强制停止正在运行的浏览器进程，操作完成后也不关闭——浏览器窗口与标签必须与操作前一样保持打开。关闭会丢登录态、打断用户、销毁正在进行的任务。
- **不重启**：不为启用调试模式或其它目的而"关掉再开"。需要调试端点时应当连到**已经运行**的浏览器，而不是重启它。
- **不新起（当用户已有浏览器）**：用户已开浏览器时，一律连到那个实例；新起干净实例意味着丢登录态、多占资源、与用户各用各的。
- **不打扰**：不关闭、最小化、隐藏用户正在用的窗口，不导航走用户留开的标签——可见状态属于用户，自动化只借它干活。
- **例外——用户完全未开浏览器时**：若确认机器上没有任何正在运行的浏览器实例，才允许新开一个用于当前任务；即便如此，任务完成后也保持打开、不关闭（供用户使用或后续任务复用）。

这些纪律适用于所有场景与所有工具形态；它们是"用户环境优先"决策原则的直接体现。

**为什么复用现有实例、而不是另起干净实例**：用户浏览器实例携带的登录态、cookie 与打开的页面是自动化最值钱的输入——另起一个干净实例等于从零开始且拿不到这些状态，任务往往因此做不下去；即便做得下去，产物也无法在用户真实环境复现。另外起实例还在机器上多堆一个浏览器进程，与用户各用各的，资源与可见状态双双失控。连上已运行实例，状态、身份与工作现场一次接全。

**为什么不关闭、也不为调试而重启**：关闭浏览器会销毁登录态与用户正在进行的工作，重启更会丢掉用户标签与未保存状态。需要调试端点时连接已运行实例即可得到——Edge 的 `DevToolsActivePort` 文件恰好就是为"连到已在运行的实例"准备的。关掉再开是用破坏现场的代价换一个本可直接连上的端点，不划算且不可逆。

**为什么自己新开的标签组必须及时清**：临时标签常驻会吃渲染与内存、拖慢整个浏览器；更麻烦的是会话自断后标签组变灰成孤儿，`detach --close-tabs` 关不到它们，攒到任务结尾还未必找得齐。开页即记账、用完即关、收尾复核三件齐了，清理才不依赖记忆与运气——漏一页不是"没收好"，是给用户留下一个会持续拖慢其浏览器的残留。

**为什么连接通道优先扩展模式、而不用 CDP 做主通道**：Edge 的 CDP 通道依赖浏览器的「远程调试」开关——该开关状态不能持久维持，且浏览器会频繁要求重新开启，任务执行到一半就弹窗要求"点同意开启远程调试"。无人监守的自动化任务不可能在中途停下来等一个人去点按钮：每弹一次窗，任务就断一次；反复要求开启本身就是把"需要人工在场"写进了任务的执行路径。扩展通道的连接建立在用户日常浏览器已装的扩展上，不经过这个开关，连接后可长时间不断线（单会话长连纪律正建立在此之上），任务从头到尾不依赖任何人工确认动作。反过来 CDP 的价值在协议级诊断与无扩展时的兜底附着——它是备用通道，不是主通道。主通道选错，代价不是慢一点，而是任务根本连贯不起来、无法无人值守跑完。

## 工具做法（how，七件套命令形态）

连接路径的选择顺序与命令形态（参数以工具实时 `--help` 为准，端口/路径现读不写死）：

**1）优先扩展模式（保留登录态、无需 CDP 端口）**：要实际动手识别、连接、调用浏览器安装的扩展（detect→attach→eval/state-save/tab-list 三步链）时，转到 `governance/extension-connection.md`，本篇只定纪律、不展开操作。

```
playwright-cli -s=<session> attach --extension=msedge
playwright-mcp --extension --executable-path <Edge可执行文件路径> --user-data-dir <Edge用户数据目录>
```

* `playwright-cli` 的 `attach --extension=<通道名>` 按浏览器通道名自动识别 Edge，无需显式给可执行文件路径。
* **扩展模式的两个前置门禁（token + 可执行路径）**：第 1 步 `detect extension` 输出 `detected`（扩展文件存在）、`tokenConfigured`（token 已设）、`tokenSource`（token 来自进程环境还是用户级持久环境）。
  * **token**：`PLAYWRIGHT_MCP_EXTENSION_TOKEN` 由扩展管理页生成、绑浏览器 profile。检测脚本会**先读进程环境、再读 Windows 用户级持久环境**（`setx` 写入注册表）——因为 Loomy/Agent 进程可能是在 `setx` 之前启动的，进程环境快照里没有、但用户级已配。若确为 `tokenConfigured=false`，提示用户到 `extension://<扩展ID>/manage.html` 复制 token 并 `setx PLAYWRIGHT_MCP_EXTENSION_TOKEN "<token>"`（重启 Agent 或按 `tokenSource=user-persisted` 由工具读取）。
  * **进程环境没有 token 时 `attach` 会挂起**：检测脚本能读到用户级持久环境而判定已配，但 `playwright-cli` 直启时只认进程环境；进程快照里没有该 token 时，`attach --extension` 会无输出挂起等人工批准（实测）。连之前把用户级持久环境里的 token 注入当前进程环境即可无弹窗连上（PowerShell：`$env:PLAYWRIGHT_MCP_EXTENSION_TOKEN = [Environment]::GetEnvironmentVariable('PLAYWRIGHT_MCP_EXTENSION_TOKEN','User')`）。挂起超过约 30 秒且无任何输出，先查这条，不要反复重试。
  * **可执行路径**：`attach --extension=msedge` 若报 `"msedge" executable not found`，是 CLI 在非标准位置找不到 Edge，不是 token 问题——用 `--config` 指向含 `launchOptions.executablePath` 的配置文件即可连上（指定 Edge 路径后 `attach --extension=msedge` 能成功读到真实标签）。
  * 两个门禁任一不满足都按纪律回退 CDP，**不反复重试、不重启浏览器**。
* 连接失败（扩展未装、token 未配、`Playwright Extension not found` 等）一律按纪律回退 CDP，不重启浏览器。
* `playwright-mcp` 扩展模式默认查找 Chrome 的 User Data，**必须**用 `--executable-path` 与 `--user-data-dir` 显式指向 Edge，否则会去 Chrome 路径找扩展、报 "Playwright Extension not found in ...Chrome\\User Data"。
* 扩展模式连接的是用户正在用的那个浏览器，天然满足"不新起、不关闭"。**为什么优先扩展模式（见判据节「为什么连接通道优先扩展模式、而不用 CDP 做主通道」）**：Edge 的 CDP 远程调试开关无法持久维持、会被频繁要求重新开启，无人值守任务中途弹窗等人工点"同意"即断连，任务连贯性无从谈起；扩展通道不经过该开关，可单会话长连。
* **扩展优先于 CDP 的可执行判据**：能用扩展附着（`attach --extension`）就先用扩展，不要一开始就落 CDP。CDP 主通道的两个失败形态都是"需要人工在场"——`DevToolsActivePort` 不存在（远程调试开关没开）→ 要人工去开；开关开着但会话需要持续点"同意远程调试"→ 每断一次要人工点一次。无人值守自动化无法在中途停下等人，故 CDP 只作**扩展不可用时的兜底附着 + 协议级诊断**，不作长任务主通道；判据落在"主通道是否依赖人工确认动作"——依赖就换扩展，不依赖才长连。
* **连接通道不限于 CLI/MCP**：连到用户浏览器的本质有两条——扩展通道（上面 CLI/MCP 的 `--extension`）与 CDP 通道（下面 `DevToolsActivePort` + `ws://`）。后者不依赖官方 CLI/MCP：运行时原生 WebSocket（Node 全局 `WebSocket`、Python `websocket-client`）按协议握手即可发 CDP 命令，Playwright 的 `connectOverCDP(wsUrl)` 也可附着。判据：**扩展通道是主通道（复用登录态与真实指纹、连接不依赖远程调试开关、可单会话长连）；CDP 通道是备用通道（协议级读写与诊断、扩展不可用时的兜底附着，前提是远程调试开关已开且可能中途要求重开）**。两者都连已运行实例，都不关闭浏览器。用原生 WebSocket 直连时须遵守两条协议纪律——握手不带 Origin 头（否则浏览器返回 403）、客户端帧必须 masked；端点 URL 一律从 `DevToolsActivePort` 现读，UUID 每次启动都变，不得硬编码。

**扩展未安装怎么办**：检测到未装时，提示用户到官方扩展商店安装并配置 token——扩展的实际安装涉及浏览器原生手势与系统权限，由用户完成；本技能负责检测状态、给出准确的安装页与步骤。商店不可得时（企业策略/区域受限），可用上游源码构建后以 `--load-extension` 注册进日常 Edge profile：脚本在 `scripts/core/install-playwright-extension.ps1`（从根目录 `playwright-extension/` 构建 dist 并核对 manifest `key` 钉住 ID `mmlmfjhmonkocbjadbfplnigmagldckm`）；构建需上游源码树与一次网络，注册那一次启动是否允许属用户决定，不自动执行。

**2）扩展未装/连接失败 → 回退 CDP（连到已运行浏览器）**：CDP 是明确的备用通道——它的前提是浏览器「远程调试」开关已开，而该开关会被浏览器频繁要求重新开启、无法持久维持（反复弹窗要求点同意，见「判据」节「为什么连接通道优先扩展模式」），所以 CDP 只用于扩展不可用时的兜底附着与协议级诊断，不作为长任务的主通道；长任务走 CDP 必须预料中途断连重开，不要把连贯性押在它上面。

连接前**读取浏览器用户数据目录下的 `DevToolsActivePort` 文件**：第一行是端口、第二行是 WebSocket 路径，拼成 `ws://127.0.0.1:<端口><路径>`：

```
# 读文件第一行=端口，第二行=ws 路径，拼成 ws:// 端点（现读，不写死）
PORT=$(sed -n '1p' "<用户数据目录>/DevToolsActivePort")
WSPATH=$(sed -n '2p' "<用户数据目录>/DevToolsActivePort")
ENDPOINT="ws://127.0.0.1:${PORT}${WSPATH}"

playwright-cli -s=<session> attach --cdp "$ENDPOINT"
playwright-mcp --cdp-endpoint "$ENDPOINT"
```

* `playwright-cli attach --cdp` 接的是**完整端点 url**（即拼出的 `ws://...`）；`playwright-mcp` 对应参数是 `--cdp-endpoint`。
* **playwright-cli 的 CDP 回退有两级写法**：`attach --cdp=msedge` 按通道名自动发现并连接已运行的 Edge（读到真实标签、保留登录态）；当它无法自动发现时，用 `attach --cdp="$ENDPOINT"` 直连拼出的 ws:// URL。两者都只连已运行实例，不新起、不关闭。
* **Playwright 库的 `connectOverCDP`**：七件套内用它编程式附着时，**必须传 `ws://` 端点**；传 `http://127.0.0.1:<端口>` 会报 `Unexpected status 404 when connecting to .../json/version` 并提示 "try connecting via ws://"。传 ws:// 端点即可连上并读取现有页面，且框架自动处理 Origin，无需手动设置。
* **用 `ws://` WebSocket 端点，不用 `http://`**：CDP 浏览器级连接走 WebSocket。`http://<host>:<port>/json/version`、`/json`、`/json/list` 这类 HTTP 端点在本环境不可用于连接或发现端口/ws 路径——不要依赖它们做端口扫描或路径发现；一律以 `DevToolsActivePort` 文件的读取结果为准。
* **握手不得带 Origin 头**：WebSocket 握手若携带 Origin，浏览器会校验并可能返回 `403 Forbidden`（报 "Rejected an incoming WebSocket connection from the ... origin"，提示需要 `--remote-allow-origins`）。正确做法是握手时不带 Origin，而不是用 `--remote-allow-origins=*` 放开限制——后者的安全保障来自 `DevToolsActivePort` 文件的本地文件系统权限（只有能读该文件的本地进程才拿得到端口与 UUID），这已是足够的屏障，放宽 Origin 反而削弱它。
* **客户端帧必须 masked**：按 WebSocket 协议，客户端发往服务端的帧必须设置 mask 位；用运行时原生 WebSocket 实现（Node 的全局 `WebSocket`、浏览器 `WebSocket`）会自动处理，不要手写未 masked 的帧。

**跨语言/库的"去 Origin"参考写法**（连接知识，工具无关）：不携带 Origin 是握手成功的关键。不同客户端库去掉 Origin 的参数各不同，按你实际使用的库选用；这些是**参考写法**——本技能自身不安装这些库、保持零依赖，七件套内优先用 playwright-cli / playwright-mcp 或 Playwright 库 `connectOverCDP`（框架已自动处理 Origin，无需手动设置）：

| 客户端 | 去掉 Origin 的写法 | 备注 |
|---|---|---|
| Playwright `connectOverCDP` | 传 `ws://` 端点即可，框架自动处理 | 七件套内首选，无需额外参数 |
| Python `websocket-client` | `websocket.create_connection(ws_url, suppress_origin=True)` | `suppress_origin` 是去 Origin 的专用参数；`origin=''` 不可靠 |
| Python `websockets`（asyncio） | `await websockets.connect(ws_url, origin=None)` | 显式不提供 Origin |
| Node.js `ws` | `new WebSocket(ws_url, { headers: { Origin: '' } })` | 该库默认带 Origin，需显式置空 |
| Node 原生 `WebSocket`（运行时自带） | 直接 `new WebSocket(ws_url)` | 原生实现握手不带 Origin、帧自动 masked，无需额外处理 |
| PowerShell `ClientWebSocket` | `ws.Options.SetRequestHeader('Origin', '')` | 清空 Origin 头 |

判据：非浏览器客户端本就不必发 Origin（RFC 6455）；去掉 Origin 是安全的，因为 CDP 的访问控制靠 `DevToolsActivePort` 文件的本地权限，而非 Origin 校验。不要用 `--remote-allow-origins=*` 放开限制。
* **UUID 每次启动都会变**：`DevToolsActivePort` 第二行的 ws 路径形如 `/devtools/browser/<uuid>`，浏览器每次启动都重新生成。**严禁硬编码该 UUID**，每次连接前都重新读取文件。
* 端口必须现读——浏览器每次启动的调试端口不同，写死会连到陈旧端口（报 `ECONNREFUSED` 或连接被拒）；文件本身也可能是上一次会话的陈旧残留，连接前要确认该端口确实可连，连不上先回扩展模式或按纪律处理，不擅自重启浏览器。
* **端点不可用的两种观测**：HTTP `/json/version` 返回 `404`、或 ws:// 握手得到 `ECONNRESET` / 连接超时，都表示"这个调试端点当前不可用"（端口或 UUID 已失效、或浏览器正在重启）——此时按纪律回扩展模式，不反复重试、不重启浏览器。不要把这类连接失败误判成命令写错。

**3）连接前的判断顺序**：

1. 先看第 1 步检测结果：有正在运行的浏览器 + 扩展已装 → 走扩展模式；
2. 扩展不可用但浏览器在跑且有调试端口 → 读 `DevToolsActivePort` 走 CDP；
3. 没有任何浏览器在跑 → 才允许新开，之后保持打开。

**4）收尾：不关浏览器，但要清理自己新开的标签与组**。核心是区分三类对象——
- **绝不关闭**：浏览器进程本身、用户原有的标签与窗口（纪律主线，任何时候不变）；
- **必须清理**：本次任务**自己新建**的标签页、标签组——任务结束后及时关掉，别把临时标签/组留给用户；
- **只断连接（对用户浏览器与 attach 会话）**：`close`/`close-all`/`kill-all`/`browser.close()` 一律禁止（会关掉用户浏览器），断开连接用 `detach`。
- **例外——清理自己新开的一次性实例**：用户完全未开浏览器时由本任务用 `open` 新开的隔离实例（in-memory profile、headless），任务结束可用 `close` 关掉——它不含用户数据，关它正是"清理自己新开的"。**判据：关自己创建的一次性实例可以，关用户浏览器/用户会话绝不行**。

具体命令（均经命令面与实跑确认）：
```
# 普通会话（open / isolated）：逐个关掉本次新建的标签，按索引从高到低关（索引会重排）
playwright-cli -s=<session> tab-new <url>          # 新建临时标签
playwright-cli -s=<session> tab-list               # 收尾前核对：哪些是本任务新建的
playwright-cli -s=<session> tab-close <index>       # 关闭指定新标签（高索引先关）
# 扩展会话（--extension）：从源头避免建组，收尾连标签一起清
playwright-cli -s=<session> attach --extension=<通道名> --no-tab-group   # 不把会话标签放进标签组
playwright-cli -s=<session> detach --close-tabs     # 关闭本会话标签（及其组）后再 detach
# 不带 --close-tabs 的 detach 只断连接、保留标签——会留下临时标签/组，仅在需要保留时才有意使用
```
判据：**收尾前 `tab-list` 对照任务开始时，确认只关自己新建的、不碰用户原有的；索引从高到低关避免重排错位；扩展会话优先 `--no-tab-group` + `detach --close-tabs` 一次清干净**。任务结束后浏览器应仍打开、标签/组与任务开始前一致。

**及时关闭与上限（本节纪律的强化）**：

- **及时关**：自己新开的临时标签**用完立刻关**（`tab-close`），不要攒到任务结尾一并关——原因有两个：①临时标签长时间驻留会占用渲染/内存，大量常驻标签和标签组会显著拖慢整个浏览器；②攒到最后才关，一旦中途崩溃就成批遗留。任务中每完成一段、关掉一个用完的标签，是默认节奏。
- **上限 4**：本任务常驻并发临时标签不超过 **4 个**。需要第 5 个时先关掉最旧的用完标签，再开新的；隔离上下文（`isolatedContext`）同样计入这个上限。单次任务新建的标签页与标签组总数没有放任上限——靠“及时关 + 并发上限”压住驻留量，而不是靠事后大扫除。
- **标签组同样及时清**：扩展会话默认建组时，收尾用 `detach --close-tabs` 连组一起清；普通会话里自己建的组用完即解散/关掉，不要把组留给用户。关组前仍只动自己建的组，不碰用户原有组。
- **自断后同链清理（强制）**：扩展会话在 await / 长等待后常自断（`is not open` / `is not attached`）。此时单跑 `detach --close-tabs` 只会报错、标签组原样残留。正确收尾是**同一条命令链**内连续执行 `attach --extension=<通道> --session=<名> --session-color=<色>` 紧接 `detach --close-tabs`，把「重连—关组—断开」一次做完；多个历史会话（旧名残留组）逐个同链清。禁止把 attach 与 detach 拆到两轮工具调用或两条独立命令之间。
- **中途自检（强制）**：长任务每完成一站/一段验证即跑一次 `tab-list`：只剩当前在用页签（≤4）才继续；发现用完页签或空组残留，当场 `tab-close` / 同链 `detach --close-tabs` 清掉，再开下一段。禁止以「收尾统一清」代替中途自检——攒到最后才会成批遗留并拖慢浏览器。
- **收尾复核（必做，不可跳过）**：全部关闭后**必须再跑一次 `tab-list`**，与任务开始时的标签清单对照：只应剩下任务开始时的原有标签（普通会话可能只剩自己的占位回退页 `about:blank`，见实跑记录）；若复核发现自己新建的标签/组残留，继续关到复核干净为止。复核结果要在回复里可引用（如“`tab-list` 复核：剩 0 枚（仅占位页）”），不能只说“已清理”。
- **固化方法（开页即记账 → 三关 → 回读，下轮开工前先清上轮残留）**：①**开工记账**：任务开始跑一次 `tab-list` 留底，记当前页数与组标题；本任务每新开一页/一组就记 `session 名 + 组标题 + 索引` 三样。②**三关**：页关用 `tab-close`（高索引先关）；组关用同链 `attach→detach --close-tabs`（禁止两轮拆开）；历史孤儿组（组标题为旧会话名、色已灰、页内是历史测试页）经扩展页程序化流程关闭（见下「孤儿组程序化清理与单会话长连」）；**禁止**在普通页面上下文用 `chrome.tabs.remove` 按组标题删除——桥页面上下文没有 `chrome.tabs`（实测 keys 仅 `loadTimes/csi/app`），按标题删组无此通道；合法路径是经扩展管理页上下文调 `chrome.tabs.remove` 删灰组空白页签，不得把清理推给用户手动勾选选择器。③**回读（固化为一命令，2026-12-06）**：优先直接跑 `node scripts/cdp/postflight-tabs-cleanup.mjs --ext-id=<扩展ID> [--session=<固定会话名>] [--also-prefix=<遗留url前缀>]`——脚本自动 attach→管理页全枚举→删 junk（灰组空白页/未分组空白页/遗留扩展管理页/--also-prefix 命中页，用户页绝不删）→复枚举→detach，输出 `{groups, junkLeft, removed, userTabs}` 且 exit 0 即收尾完成；手写探针仅在该脚本不可用时兜底。原要求：关完回读本会话 `tab-list` 数字并另判孤儿灰组是否仍在（`tab-list` 只列本会话页签，只剩占位页不证明浏览器干净）；两个数字都写进回复，灰组仍在时如实报告残留，不得宣称完成或浏览器已干净。④**下一轮开工先清上轮**：上一轮若因崩溃/自断没清干净，本轮第一步先同链清理并回读，再开始新任务——不把上轮残留带进新一轮。硬线：任何时刻不得让自动化新开的标签页或标签组成批常驻；常驻超限即视为未及时关，必须当轮清完才能继续下一步。
- **单会话长连（强制，源码级结论）**：扩展模式每次新建会话名连接都会打开连接页，带令牌自动连时空选择直连、连接页本身被改为 `about:blank` 并认领——**每次全新会话名 `attach` 必然 +1 个空白页签**，且未带 `--no-tab-group` 时再 +1 个以会话名为标题的新组；与后续命令条数无关，`tab-list`/`eval`/`run-code` 只是第一个发现它的命令（工具层无当前页时 `newTab()`→`chrome.tabs.create`）。断开只把组刷灰（`ORPHAN_COLOR=grey`）留存，不删组、不关页；`detach --close-tabs` 只关本会话认领页签。纪律：全程**一个固定会话名长连**（如 `taxsop`），默认 `--no-tab-group`；禁止为每站/每轮新建会话名，禁止逐个历史会话名试探 `attach`，禁止把 `attach` 与 `detach` 拆两轮；同一会话内复用页签（`tab-new`/`tab-close`），任务结束同链 `detach --close-tabs`。会话自断的代价是下次重连再 +1 空白页，故自断后优先同链重连清理收尾，不要另起新名「试试哪个还活着」。
- **孤儿组程序化清理（扩展页上下文）**：灰色孤儿组页签不属于任何当前会话，`pages()` 里没有它们，`detach --close-tabs` 关不到；桥页面上下文无 `chrome.tabs`，故须借扩展页上下文——扩展 manifest 含 `tabs`/`tabGroups` 权限，扩展页（`manage.html`）与扩展同源、页面脚本可直接调 `chrome.tabs.query`/`chrome.tabGroups.query`/`chrome.tabs.remove`（`docs` 无 `tabGroups.remove`，组靠组内页签全部移除后自动消失）。流程（必须同一条命令链、固定单会话名如 `taxsop`、带 `--no-tab-group`）：①`attach --extension=<通道> --no-tab-group`；②`tab-new` 打开扩展管理页 `chrome-extension://<扩展ID>/manage.html`（扩展 ID 由 detect 运行时给出，不写死）；③`run-code --filename=<无引号绝对路径>` 在扩展页上下文枚举 `chrome.tabGroups.query({})` 与 `chrome.tabs.query({})`，判定三类：`color=grey` 组内且 url 为空/`about:blank` → 待删；未分组 `about:blank` → 待删；其余（当前扩展页自身、非灰组、用户页、非空白页）→ 跳过并记录；④`chrome.tabs.remove(待删tabIds)` 一次批量删除，`removeError` 非空即停手报告不得重试轰炸；⑤关扩展页签并 `detach --close-tabs` 收尾；⑥同链复枚举回读 `groups` 与 `tabs` 数字写入回复，两项都干净（groups=0、只剩用户页与本轮占位）才可宣称已清。实测样本（2026-12-05）：灰组 4 个（taxsop×3、taxsplit×1）各含 1 个 `about:blank`，连同未分组空白页共 8 个页签一次删净，删后 `groupsAfter=[]`，用户 WeTab 页原样保留。边界：灰组内若混有非空白页签（疑似用户手动拖入）逐个跳过并报告，绝不误关；扩展页本身被删除会报 Target closed 属预期，紧接着的 `detach` 仍须执行；本流程全程程序化，用户已拒绝任何手动操作（包括去连接选择器勾选），禁止再以“请用户勾选”为清理路径，禁止逐会话名试探式 `attach` 冒充清理。**扩展管理页自身也会成为残留**（2026-12-06 实测）：会话自断后其管理页不属于任何活动会话，`detach --close-tabs` 永远关不掉，只能在下一轮 attach 后经扩展页上下文把它列入 junk 删除——终检枚举必须覆盖它。

**补位：chrome-devtools-mcp**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集；它同样支持 `--cdp-endpoint` 与扩展相关连接参数，作为 playwright-mcp/cli 之外的连接补位。其连接参数以自身实时工具面为准，遵守同一套"复用现有、不新起、不关闭、ws:// 端点现读"的纪律。

## 来源标注

判据来自浏览器自动化的通行原则（登录态是最高价值资产、可见状态属于用户、连接已运行实例优于新起），工具无关；命令与参数取自 playwright-cli / playwright-mcp 的命令面，以实时 `--help` 为准；端口与路径现读不写死。
