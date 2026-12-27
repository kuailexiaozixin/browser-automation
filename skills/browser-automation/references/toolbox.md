# 自带工具箱索引（scripts/）

本技能的自造工具全部**零第三方依赖**——只用 Node 标准库 + 原生 JavaScript，或 Python 标准库。它们是官方七件套之外的**能力补位**，只在官方工具不覆盖时使用。所有命令经统一入口 `python scripts/run.py <工具名> [参数...]` 调用，参数以工具自身 `--help` 为准，本文不写死端口、目标 id、路径等因机而异的值。

HAR（流量存档）的跨域总纲（规格字段、录制矩阵、识别/提取/回放/凭据卫生）见 [逆向/har-guide.md](逆向/har-guide.md)；本篇只列 `har-diff` 工具行。

## 何时用哪个

| 组 | 工具（详细用法见该组 README） | 何时用 |
|---|---|---|
| `cdp/` | `cdp`、`daemon`、`agent`、`crypto-hook`、`postflight-cleanup` | 协议级能力（发任意 CDP 命令 / domain 封装 / 事件订阅 / REPL）；多 agent 复用同一登录态浏览器且互不踩踏；只读观察页面调用的加解密函数与参数摘要；任务收尾终检：强制清理残留空组/未分组空白页/非本会话扩展页，复枚举归零才 exit 0（用户页绝不删） |
| `core/` | `detect` | 任何任务开始前的自动检测（技能第一项唯一入口） |
| `extract/` | `har-diff`、`table-extract`、`crawler`、`compact-snapshot`、`resolve-snapshot`、`page-markdown`、`annotate`、`if-changed`、`react-renders`、`react-introspect`、`human-move`、`web-vitals`、`webmcp`、`screenshot-diff`、`occlusion` | 对比两次录制找参数；把行数据规范化为 CSV/JSON + coverage 元数据；零依赖轻量爬虫引擎（robots/限速/去重/BFS·DFS/边界/退避/续爬/字段提取）；快照 YAML 转稳定 `@eN` + delta 省 token + `@eN` 解析；已渲染页面转 markdown（官方通道）；截图标注（红框编号+labels.json，官方通道）；跳变单帧判定（DOM 签名非像素差，官方通道）；React 重渲染热点 + Suspense 分类（官方通道，dev 最佳）；React 组件树内省（官方通道，dev 最佳）；拟人曲线鼠标移动（贝塞尔+抖动，逐航点官方通道，`--dry-run` 先看路径）；Web Vitals 五指标页内采集（已打开页注入，官方通道）；WebMCP 工具列举/调用（真实页需 Edge WebMCP 启动参数，载荷已验、待真页）；两帧 PNG 像素差（纯标准库解码，须同尺寸同 scale）；遮挡探测（elementFromPoint 中心点判定，盖住时回遮挡物信息，补官方无遮挡信号）
 |
| `evidence/` | `evidence-pack`、`debug-capture`、`hitl-loop.template`（模板，非 run.py 工具） | 把证据按步骤打包成报告；把调试证据链编排成一条命令；客观边界必须真人操作时的复制式人工在环模板 |
| `scaffold/` | `pw-scaffold`、`site-note`、`site-forge`、`with-server` | 生成测试项目骨架 / 站点手册模板与骨架 / 管理被测服务器生命周期 |
| `security/` | `approval-token` | 敏感操作的一次性审批令牌（决策四态、防重放） |
| `audit/` | `generate-manifest`、`audit-selectors`、`check-coverage`、`analyze-failures`、`self-check`、`check-contracts` | 反向审计已有测试资产：从源码生成清单、选择器稳定性审计、覆盖度检查、失败归类与修复计划；技能自身自检门全集（结构闭包 S2.7 双向核脚本↔映射、文档闭包 S11.1-3 核孤岛篇/工具文档/subskill 提名、S3.4 Edge 定位腿、S9/S10 链接可达；门数见 `python scripts/run.py self-check` 输出，不写死在本文）；`check-contracts` 静态核 SKILL 纪律唯一定义、post-flight 终检、subskills 路由文件在位、不写不稳定计数与站点记忆 schema 回指 |

各组 README：`scripts/cdp/README.md`、`scripts/core/README.md`、`scripts/extract/README.md`、`scripts/evidence/README.md`、`scripts/scaffold/README.md`、`scripts/security/README.md`、`scripts/audit/README.md`。能复用官方工具就优先复用，工具箱只补官方缺口。

**反向审计组（audit/）**：`generate-manifest` 从前端源码抽出路由/元素/API 线索生成待核对清单；`audit-selectors` 审计选择器是否带稳定属性；`check-coverage` 对照清单与用例文本推断覆盖度（五级）；`analyze-failures` 读 JSON 报告做失败归类与修复计划。四者只读源码/清单/报告、只写报告文件，纯静态分析、不运行测试。详见 `scripts/audit/README.md`。

**技能自检（audit/self-check）**：`self-check` 是技能自身的离线自检门，跑一遍即全树结构/文档/闭包核验——S2.7 闭世界核「scripts/<子目录> 脚本 ≡ run.py TOOLS 映射」双向（防草件漏进 shipped、防映射悬空），S11.1/S11.2/S11.3 文档闭包核「references 无孤岛篇 / run.py 每个工具在 toolbox.md 有一行 / subskills/ 每个子技能被 SKILL.md 提名」，S3.4 核 install 脚本的 Edge 定位腿在 CheckOnly 下能命中（注册表 `App Paths\msedge.exe` 优先），S9/S10 核 references 与 vendor 家族跨域 .md 链接全可达。纯离线、不联网、不装东西，`python scripts/run.py self-check` 一行跑完，全部检查 PASS 即技能结构健康；其中 S6.1 串入 `check-contracts` 静态契约（纪律唯一定义、post-flight 终检、subskills 路由文件在位、无不稳定计数、站点记忆 schema 回指），把 SKILL.md 的自然语言纪律变成可执行红线。详见 `scripts/audit/README.md`。

**轻量爬虫引擎（extract/crawler）**：`crawler` 把爬虫通用机制（robots 合规、自适应限速、规范化去重、BFS/DFS、深度/域/路径边界、错误分类退避、checkpoint 续爬、字段提取）封装成一条命令；只做 HTTP 静态抓取，需 JS 渲染/登录态的页面交给浏览器工具。详见 `scripts/extract/README.md`。

**截图标注与跳变判定（extract/annotate、if-changed）**：`annotate` 在已打开页面上画红框编号覆盖层并截图，产 `labels.json`（每元素 标签/id/名/aria-label/文本/视口坐标），画完自删覆盖层；`if-changed` 只做单帧判定——页内采可交互元素 DOM 签名（标签/id/rect/文本串）与前帧比对，变了才经官方 screenshot 通道存帧，轮询由调用方驱动。明确边界：页内像素差分（drawImage(documentElement)）在本机实测 TypeError 不可行，签名只覆盖可交互元素面、非全像素差分。两者走官方 `playwright-cli run-code` 通道，不自起浏览器、不走裸 CDP。

**React 运行期诊断（extract/react-renders、react-introspect）**：`react-renders` 遍历 fiber 分类 Suspense/Offscreen 边界并在 `--watch` 窗口内经 onCommitFiberRoot 采重渲染热点；`react-introspect` 遍历 fiber 树输出 组件名 + props + state + hooks。两者都是「辅助看」不是定位手段（定位仍优先渲染后 DOM），且生产压缩构建名混淆、仅 dev 构建最佳。本机无真 React 进程，载荷逻辑经 mock fiber 页在官方通道验证（分类三边界、类组件 state、计数触发）；页内 IIFE 必须用表达式体强制返回，块体形不 return 会让回执恒空。

**拟人移动 / Vitals / WebMCP（extract/human-move、web-vitals、webmcp）**：`human-move` 几何纯函数迁自源（贝塞尔 + smoothstep + 抖动 + 不等速节律），逐航点经官方 run-code 做 `page.mouse.move`（命令数=航点数，长距离慎用，先 `--dry-run` 看路径再驱动）；`web-vitals` 的 INJECT 载荷原样迁（纯 PerformanceObserver 五指标），边界是官方通道无导航前 init script、只对已打开页注入，CLS 为注入后增量、历史事件靠 buffered 补读、TTFB 取 navigation entry；`webmcp` 的 COLLECT/CALL 载荷迁入，CALL 参数形态经 mock 页实证为三路对象形（`executeTool(tool, 对象)` / `tool.invokeTool(name, 对象)` / `invokeTool(name, 对象)`），真实页需 Edge 加 `--enable-features=WebMCP` 自起、官方通道浏览器由 cli 管理无法加该参数 ⇒ 本机实测：普通页（真实页 + about:blank）及隔离探针双拼写（`--enable-features=WebMCP` / `WebMCP,WebMcp`，独立临时 profile 自起浏览器，2026-12-05）均 `hasModelContext:false`，真实页可用性维持「载荷就绪、待真页」定性（普通页回 count=0、mock 页已验），不冒充已验证。

**截图差分与遮挡点名（browse 对照，2026-12-05 实跑定性）**：`screenshot_diff` 像素腿在官方通道成立——基线帧与当前帧须同尺寸同 scale（css/device 不可混），PIL 逐像素计数 `changedPixels/totalPixels`，自比恒 0（实证 2189/921600，1280×720）；阈值是单像素颜色容差、不是面积配额，与 `if-changed` 的 DOM 签名互补（像素差看视觉变化、签名看结构变化）。遮挡点名在官方通道**未复现**：盖住 Add to cart 按钮（rect 420,339）后 `click` 仍 rc=0 成功，报错文本无遮挡物名 ⇒ browse 的「click/fill 遮挡报错点名遮挡物」在官方通道下无等价信号。我方已自建补位并实跑三态（2026-12-05）：`extract/occlusion.py` 以 elementFromPoint 中心点判定，基线 `covered:false` → 盖住后 `covered:true` 且回遮挡物 `{tag,id,cls,text}` → 移除回 false。`pdf` 命令在官方通道只有 `--filename` 一参（无 `landscape/format`），相对文件名一次成功（44972~221401B）。

### 来源模块迁移定性（PlayWright scripts → 本技能）

| 来源模块 | 定性 | 落点/理由 |
|---|---|---|
| read-markdown | 已迁 | `extract/page-markdown.py`（只迁 DOM_TO_MD 载荷） |
| compact-snapshot / resolve | 已迁 | `extract/compact-snapshot.py`、`extract/resolve-snapshot.py` |
| annotate / if-changed | 已迁（改形） | `extract/annotate.py`；`if-changed` 的 PIL 灰度像素差不可迁，改页内 DOM 签名单帧判定 |
| react-renders / react-introspect | 已迁 | `extract/react-renders.py`、`extract/react-introspect.py`（载荷经 mock fiber 页验） |
| human-move / web-vitals / webmcp | 已迁 | `extract/human-move.py`、`extract/web-vitals.py`、`extract/webmcp.py`（边界见上；真实页待真页：隔离探针双拼写实测无 modelContext） |
| webgpu 启动预设 | 定性关闭 | 本机三路实测 `navigator.gpu` 均不存在（2026-12-05：无头、headed、软件回退 swiftshader 三路 `hasGpu:false`），预设标志不保证可用且官方通道浏览器由 cli 管理、无法在此注入启动参数，不迁 |
| doctor | 定性关闭 | 四项体检（python_playwright 版本 / browser_binaries / Edge 路径 / CDP 可达）与 `scripts/core/detect.py` 已覆盖面高度重叠（版本、路径、channel、ms-playwright 缓存、扩展、runningBrowsers 均在 detect 内），不新立近亲工具 |
| 截图差分（browse screenshot_diff） | 已迁 | `extract/screenshot-diff.py`（纯标准库 PNG 解码逐像素差；2026-12-05 实跑：库存页改一字 `changedPixels=2189/921600`，与 PIL 版对拍一致、自比恒 0）；阈值容差与 css/device 同源须同帧形（与 `if-changed` 的 DOM 签名互补：像素差看视觉、签名看结构） |
| 视频录制包装（record.py） | 定性关闭 | 官方 video 已等价覆盖录制；GIF 合成依赖 PIL（本技能零第三方依赖纪律），不迁 |
| 会话持久化（session_persist） | 定性关闭（大半） | 官方 storageState 已覆盖登录态保存/恢复；仅「标签页 URL 清单+restore 重开」为增量，未单独成件（待真实需求再立） |
| 安全固化登录态（credential_vault） | 定性关闭 | AESGCM 加密链依赖 cryptography（第三方），且与目标「审批令牌」纪律冲突；拦截/恢复走官方 storageState + route |
| Mock 与前端逆向 | 已覆盖关闭 | 官方 route/unroute + har-diff/crawler 逆向面已覆盖；拦截/撤销/重放闭环已实跑（418 拦截→unroute 恢复） |
| 实时看板（live_board） | 定性关闭 | 常驻 http.server 推帧服务与官方通道形态不同源（自起服务），不整迁；帧抓取需要时走官方 screenshot 通道 |
| Trace 分析与调试 | 已覆盖关闭 | 官方 tracing-start/stop 产 trace.zip + evidence-pack/debug-capture 已覆盖；本轮已实跑产 `.trace`（29005B） |
| 扩展安装脚本（install-playwright-extension.ps1） | 已迁 + 实跑打通 + 自动下载源码 | `scripts/core/install-playwright-extension.ps1`：源码树缺失时经 GitHub REST API 自动下载官方 `microsoft/playwright` 的 `packages/extension`（`-UpstreamRef` 可指定 ref，`GITHUB_TOKEN` 可提额），注入 `scripts/core/playwright-extension-build.mjs` 后构建 dist（rollup+TypeScript 编译器 API、esbuild:false 绕 Windows spawn EFTYPE）+ 核对 manifest key 钉住 ID `mmlmfjhmonkocbjadbfplnigmagldckm` + Edge `App Paths\msedge.exe` 注册表定位 + `--load-extension` 注册进日常 Edge profile；`-CheckOnly` 无参默认只读自检（源码/自动下载就绪/dist/Edge 定位/注册态，不联网不下载），构建段 2026-12-05 实跑成功（`dist/manifest.json` v0.6.0 key 钉死、CheckOnly 全绿）；self-check S4 钉自动下载链与 build 模板，入口 `python scripts/run.py install-extension`（无参=CheckOnly，离线安全） |
| Windows 安全构建模板（playwright-extension-build.mjs） | 已迁（随技能分发） | `scripts/core/playwright-extension-build.mjs`：rollup + TypeScript 编译器 API（`ts.transpileModule`，`esbuild:false`）转译 TS/TSX 并拷贝 `icons/` 与 `manifest.json` 到 `dist/`，由 `install-extension` 自动下载上游源码后注入为 `playwright-extension/build.mjs`；也可经 `python scripts/run.py build-extension` 在已有源码目录直接调用 |
| 遮挡探测（browse 遮挡点名补位） | 已迁（自建） | `extract/occlusion.py`：elementFromPoint 中心点判定（2026-12-05 实跑三态——基线 false → 盖住 true 并回遮挡物 → 移除回 false）；官方 click/fill 无遮挡信号，故为探测面非拦截面 |
| 两篇 references（open-web-hardening / playwright-mcp） | 不整迁（登记关闭） | open-web-hardening 的信任轴与连接优先级已在 SKILL 决策原则与治理文档内同源表述，整篇迁入只会双源漂移；playwright-mcp 为纯指针篇，工具面以本文件七件套节为准。二者随来源树删除，关闭理由即本行 |

**快照后处理与页面转 markdown（extract/compact-snapshot、resolve-snapshot、page-markdown）**：`compact-snapshot` 把 `playwright-cli snapshot` 的 YAML 转跨快照稳定的 `@eN` 清单（路径+role+可访问名哈希），`delta` 只回新增/消失/文字变化省 token；`resolve-snapshot` 在同一基线里把 `@eN` 映射回当前快照的原生 `eN` 并输出可执行的 `playwright-cli click/fill` 命令形。`page-markdown` 用官方 `playwright-cli run-code` 在已打开页面上运行 DOM_TO_MD 载荷读回 markdown（`--outline` 只出大纲、`--filter` 只留关键词段落、`--current` 读当前活动页），不自起浏览器、不走裸 CDP。详见 `scripts/extract/README.md`。

## 官方工具能力补记：playwright-mcp

playwright-mcp 是七件套之一，以 **MCP 工具协议**暴露浏览器能力——消费者是 MCP 客户端或支持工具协议的 agent。它与 playwright-cli 共享 Playwright 引擎，区别是调用形态（结构化工具 vs 命令）。命令/参数以 `playwright-mcp --help` 与工具实时 schema 为准。

**工具面（`browser_*` 系列，按用途分组）**：

| 组 | 工具 | 关键参数（实时 schema） |
|---|---|---|
| 导航/标签 | `browser_navigate`、`browser_navigate_back`、`browser_tabs`、`browser_close` | navigate 需 `url`；tabs 需 `action`（含 `index`/`url`/`isolatedContext`） |
| 读取/观察 | `browser_snapshot`、`browser_find`、`browser_evaluate`、`browser_console_messages` | snapshot 可选 `target`/`depth`/`boxes`；evaluate 需 `function`；find 用 `text`/`regex`；console 需 `level` 且可 `all`/`filename` |
| 交互 | `browser_click`、`browser_type`、`browser_fill_form`、`browser_select_option`、`browser_press_key`、`browser_hover`、`browser_drag`、`browser_drop`、`browser_file_upload` | click/type/hover 用 `target`（快照 ref）；type 需 `text`；select 需 `values`；press 需 `key`；drag 需 `startTarget`/`endTarget` |
| 网络 | `browser_network_requests`、`browser_network_request` | requests 需 `static`，可 `filter`/`all`/`filename`；单条需 `index`，可 `part`/`filename` |
| 对话框/媒体 | `browser_handle_dialog`、`browser_emulate_media`、`browser_resize` | dialog 需 `accept`（可 `promptText`）；media 可 `colorScheme`/`reducedMotion`/`forcedColors`/`contrast`/`media`；resize 需 `width`/`height` |
| 截图/等待/脚本 | `browser_take_screenshot`、`browser_wait_for`、`browser_run_code_unsafe` | 截图需 `scale`，可 `fullPage`/`filename`；wait 用 `time`/`text`/`textGone`；脚本用 `code`/`filename` |

**登录态（extension）**：playwright-mcp 支持 `--extension`（可指定浏览器，如 `--extension=msedge`），用于复用用户日常浏览器的登录态；未配 token 时需用户在浏览器窗口批准。它以独立 tab group 承载 agent 标签，不碰用户普通标签。

**与另两者的分工**（与 SKILL.md「四件套如何选」段落一致）：要用**编程控制流**（循环/条件/封装）选 Playwright 库；要**逐步 token 高效探索**选 playwright-cli；要**接入 MCP 工具链**选 playwright-mcp。`browser_run_code_unsafe` 是 mcp 形态下写自定义脚本的通道，但需清醒使用（unsafe）。

## 工具实测面（装/验/坑）

各工具的安装分诊（没装/版本不符/参数面变了）、回执判读（rc+关键字）、实测坑与错误原文对照（超时三形/429 两形/回执缺失/崩溃不排队/单位混用/参数面漂移）见本篇 [附录 A：工具实测面](#附录-a工具面与实测坑)。

## 共同纪律

- 全部零第三方依赖；不下载、不安装任何东西。
- 端口、目标 id、路径等一律运行时传参，工具内不写死因机而异的值。
- `cdp.mjs` / daemon 需要浏览器处于可调试状态（有 CDP 端点）；没有时先按第一项检测指引开启调试。
- daemon 用完 `stop`，避免常驻进程残留。

## 附录 A：工具面与实测坑

工具面（how，`python scripts/run.py <工具名>` 命令形态，参数以实时 `--help` 为准）+ 实测坑（why 与 现象原文对照）。
所有占位值现读不写死；回执形以实测为准。

## 工具面（安装/版本/子命令面）

**判据（why）**：工具不可用时先分清「没装 / 版本不符 / 参数面变了」三种形——
① 没装：detect 报缺失，走 `detect install`；② 版本不符：detect 报 outdated，走 `detect update` 后复检；
③ 参数面变了：工具在、版本对、但子命令/参数名变了（升级最常见），**以该工具自身 `--help` 为唯一权威**，不照文档/记忆拼参数。
回执判读：`rc=0` 且输出含预期关键字=成功；`rc≠0` 先读 stderr 首行再动手，不盲目重试。

**工具做法（how）**：
```
python scripts/run.py detect                 # 唯一入口：七件在位/版本/路由（输出 JSON，route 字段=路由决策）
python scripts/run.py detect install|update   # 补缺失 / 升过时后复检（子命令以实时 --help 为准）
python scripts/run.py cdp list|version|eval <表达式>|send <Domain.method> [参数json]
python scripts/run.py crypto-hook list|watch --apis <名字,...> [--trigger <表达式>] [--wait ms]
python scripts/run.py har-diff <A.har> <B.har>   # 两次录制找参数（可参数化端点/query 差异/仅 A/仅 B）
python scripts/run.py debug-capture --session <s> --repro <步骤> --out <目录> [--cwd CWD] [--pack]
python scripts/run.py crawler crawl|retry|extract|store|middleware|async   # 轻量爬虫引擎（04-crawl 的分页游标节是其抓取面）
```
回执形（实测）：detect 输出 JSON（`route` 字段=路由决策）；`cdp list` 无目标时=空数组；`har-diff` rc=0 且输出「无共同端点」=两份 HAR 流程不同，先确认录的是同一流程；`crypto-hook watch` 缺 `--apis` 报 `ERR 缺少 --apis`（rc=1）；缺参工具（crawler/har-diff/debug-capture）回执形=`usage:` 行 + `error: the following arguments are required: …`（rc=2）——**缺参是调用面问题不是工具坏了，补参重跑即可，不读成工具故障**。

## 实测坑（现象→处置，错误原文对照）

**判据（why）**：每个坑=「现象原文 + 误读方式 + 正确处置」三件套；错误原文照实记，不猜不改写。

**工具做法（how，按坑列）**：
- **超时三形**：连接超时 / 读取超时 / 总闸超时——三形的错误原文不同，处置也不同（连接形可换通道重试；读取形先查响应体大小再调阈值；总闸形是预算问题不是网络问题，**不靠调超时解决**）。
- **429 两形**：配额形（`Retry-After` 有值、退避后同参数可恢复）vs 拦截形（验证组件出现、退避无效）——**同是 429，读法相反**；配额形退避，拦截形进风控面（06-resilience）。
- **回执缺失**：工具 rc=0 但输出无预期关键字（静默失败）——**不得当成功读**；把「rc=0 + 关键字缺席」记为观察，重跑或换通道前先把缺的关键字列出来。
- **崩溃不排队**：`Target closed`/`context destroyed` 三族（目标进程死 / 上下文销毁 / 会话过期）——**重开不重试**（重试的是活目标；死目标先重开，重开后才谈重试）。
- **单位混用**：字节 vs 码元（gzip 场景 `content-length` 描述压缩流，解压后正文长度不同；长度守卫须显式记 not-applicable）；秒 vs 毫秒（工具间默认单位不一致，换算发生在调用方，不发生在参数里）。
- **参数面漂移**：升级后子命令名变（如工具入口新增子命令、旧名变行为）——**跑 `--help` 以实时输出为准**，本文只给命令形不给参数全集（实测：入口检测命令带未知子命令参数时回执 `unknown command: <参数>` 且 rc≠0，此时去掉参数重跑即可）。

## 来源标注

判据 = 通用工具使用纪律（三形分诊/回执判读/退避读法/崩溃处置/单位纪律），工具无关；
工具做法 = 取自自带工具箱各工具（detect/cdp/crypto-hook/har-diff/debug-capture/crawler）实测回执形，参数以实时 `--help` 为准。
与本篇正文的分工：正文答「有哪些、何时用哪个」，本附录答「装/验/坑」三个动作面。
