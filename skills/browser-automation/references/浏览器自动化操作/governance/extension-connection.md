# 浏览器扩展的识别、连接与调用（extension lifecycle）

## 判据（why，工具无关）

浏览器自动化里"复用用户日常浏览器"的最高形态是**用它安装的官方扩展**——扩展运行在真实浏览器进程内，能读取真实指纹、cookie、登录态与行为轨迹，这些信号天然自洽，比在干净实例里逐字段伪装更难被风控识别。把这件事做稳，要理解它分三步，且每步失败的原因不同：

**一、识别（discover）——先确认扩展在不在、能不能用**：
- 扩展是装在浏览器 profile 里的（不是系统级 native-messaging），所以要按 profile 找：扫各 profile 的扩展目录、再看 prefs 记录，两者任一命中即算发现。
- 扩展"已装"不等于"能用"——认证 token 是 profile 唯一的，连接时要用它跳过人工批准。token 由扩展管理页生成，存在用户级持久化环境里；自动化进程的環境快照可能是在 `setx` 之前取的，所以检测要能读到用户级持久环境，不能只看进程环境。
- 判据：**识别 = 找到扩展 + 判定 token 可用**；两者都成立才走扩展通道，否则回退 CDP 或给安装指引。

**二、连接（attach）——走本地中继，不新起、不关闭**：
- 扩展不是被"直接连"的，而是通过一个**本地中继桥**转接：中继起一个本地 WebSocket 服务，暴露两条路径（一条给自动化客户端、一条给扩展）；扩展的后台脚本用浏览器的调试 API 附着到用户选中的标签，把 CDP 命令转发出去。
- 因为中继只认 WebSocket 升级请求，普通 HTTP 路径一律返回 404——**不要用 HTTP 端点去发现端口或路径**，那是另一套机制；端口与路径从浏览器写出的调试端口文件现读。
- token 匹配时连接直接落到一个新空白标签（无需人工在弹窗里逐个选）；token 不匹配/未配时走人工批准流程。
- 判据：**连接 = 复用已运行浏览器的一条通道**，全程不启动新实例、不关闭浏览器；断开用 `detach` 而不是 `close`。

**三、调用（invoke）——页面层可读，浏览器级 CDP 受限**：
- 连上后，页面层操作（只读求值、点击、填表、导出存储状态、读标签列表）都可正常进行，这与普通会话一致。
- **扩展通道对浏览器级 CDP 命令有限制**：请求附加 browser target 会被拒绝（`Not allowed`）——这是安全设计，不是故障。判据是**把扩展当"真实页面会话"用，而不是当"浏览器进程调试器"用**；需要浏览器级 CDP 时用直连 CDP 通道（见 `browser-lifecycle-discipline.md`）。
- 判据：**调用扩展的价值 = 在真实环境里取真实信号**（webdriver 为 false、真实 UA/插件/核数/屏幕/语言、视口小于窗口因为有真实边框），并把它导出成存储状态供编程场景复用（见 `Web自动化测试/core/auth-reuse.md`）。

**为什么"识别/连接/调用"三步要分开理解——每步失败原因不同**：三步各有独立的失败模式，混谈会导致排障跑偏。识别失败=扩展没装或 token 不可用（要按 profile 找扩展、且 token 在用户级持久环境里，进程快照可能早于 `setx`，检测要读用户级环境不能只看进程环境）；连接失败=中继桥没起或 WebSocket 握手失败（中继只认 WS 升级请求、普通 HTTP 一律 404，端口路径要从调试端口文件现读，不能用 HTTP 去探）；调用失败=越过了扩展通道的安全边界（请求 browser target 被拒是设计而非故障）。把三步分开，才能"对症下药"而非"一刀切回退"。

**为什么扩展通道"只当真实页面会话、不当浏览器进程调试器"**：扩展走本地中继附着到用户选中标签，它的价值就是把自动化跑进真实浏览器（真实指纹/cookie/登录态/行为轨迹天然自洽），而不是给浏览器进程下 CDP 调试命令。请求附加 browser target 被拒（`Not allowed`）是刻意的安全设计——扩展通道没有、也不应有"操纵整个浏览器进程"的能力。判据因此钉死"扩展=真实页面会话"，需要浏览器级 CDP 时切直连 CDP 通道（`browser-lifecycle-discipline.md`），而不是硬怼扩展。

## 工具做法（how，七件套命令形态）

工具：playwright-cli 与自带检测脚本（均为七件套内）。端口/路径/token 一律现读不写死，占位符 `<...>` 按实际填。

**识别**：
```
python scripts/run.py detect extension
# 关注 detected / matches[] / extensionId / tokenConfigured / tokenSource
```

**连接**（通道名按浏览器通道自动识别；若报找不到可执行文件，用 `--config` 指向含 `launchOptions.executablePath` 的配置）：
```
playwright-cli -s=<session> attach --extension=msedge
playwright-cli -s=<session> attach --extension=msedge --config=<含Edge可执行路径的配置>
```

**调用**：
```
# 读真实指纹（页面层，只读）
playwright-cli -s=<session> eval "() => ({ webdriver: String(navigator.webdriver), ua: navigator.userAgent, plugins: navigator.plugins.length, hardwareConcurrency: navigator.hardwareConcurrency, innerW: innerWidth, outerW: outerWidth })"
# 导出真实登录态（供编程场景复用）
playwright-cli -s=<session> state-save <状态文件路径>
# 读用户已开标签（可见状态，不导航走用户页面）
playwright-cli -s=<session> tab-list
# 断开连接（不关闭浏览器）；收尾带 --close-tabs 连标签/组一起清，之后 tab-list 复核
playwright-cli -s=<session> detach --close-tabs
playwright-cli -s=<session> tab-list
```

**录制/回放/拦截/导出（2026-12-05 实跑确认，官方通道替代腿）**：扩展通道与非扩展通道录制能力不同，分通道记——
- **录制**：`recording-start`/`recording-stop` 输出 JS 动作代码。非扩展通道 fill/type/click/select 均实跑成立（fill 两行、click 跳转、selectOption 一行）；扩展会话下 `click` 登录钮卡在 visible/enabled/stable 校验超时（非扩展通道同动作正常）。`keyboard.type` 会被录制器折算为 `fill`，不单独成行。crx 的 popup/侧边栏/options/Player 高亮回放/多语言导出在 CLI 无对应命令，如实缺口。
- **回放**：录制代码可改成重放脚本（密码占位为环境变量引用再新会话执行），新会话回放实跑到登录后页（6 枚商品），select 后首项顺序改变成立。
- **HTTP 拦截**：`route <pattern> --status/--body` 拦截实跑（418+自定义体命中、requests 留痕），`unroute` 撤销后恢复真实响应；`unroute [pattern]` 可删指定或全部。
- **结构化导出**：页面层提取行对象实跑落 CSV/JSON，字段完整性标记（complete/incomplete）对缺字段行正确判缺；合并单元格（rowspan/colspan）可读出跨度，提取不静默丢格。预算分档实测：默认快照 5759 字符 < `--json` 快照 22590 字符，body 纯文本 1385 字符，最省的是纯文本。

**补位：chrome-devtools-mcp**：本技能依赖边界内的 MCP 工具集，扩展/直连两条通道都可通过它做协议级补位（`evaluate_script` / `list_network_requests` 等，`pageId` 现读不写死）；它不提供扩展的安装/识别能力，那部分仍用检测脚本与给定命令。

## 来源标注

判据来自浏览器扩展的典型中继架构（本地 WebSocket 中继 + 浏览器调试 API 转发 + profile 唯一 token + 页面层/浏览器层 CDP 权限差异），属工具无关原理；命令取自 playwright-cli 与自带检测脚本的命令面，参数以实时 `--help` 为准。连接纪律见 `browser-lifecycle-discipline.md`，登录态复用见 `auth-reuse.md`。
