# 连接与调用浏览器安装的扩展（extension connect & invoke）

## 判据（why，工具无关）

本技能七件套能识别、连接、调用用户浏览器安装的**各个扩展**——不只是官方自动化扩展。关键在于按扩展的运行形态选对 target 与通道，而不是把扩展当黑盒只观测它对页面的副作用。

一个已安装扩展在运行时有三种可操作形态，对应三种调用方式：

- **后台脚本（Manifest V3 service_worker）**：扩展的逻辑中枢，跑在独立 worker 里。连到它就能调用 `chrome.runtime` 等扩展 API、读它的身份与清单。这是"调用扩展"最直接的层。
- **扩展页面（popup / options / 其它 `chrome-extension://` 页）**：扩展的 UI，本质是网页。作为 page target 附着即可读 DOM、调页面内逻辑。
- **注入效果**：内容脚本对普通页面的 DOM/网络改变，用普通页面会话就能观察，不需要附着扩展本身。

还有一条**身份通道**：官方自动化扩展实现了本地中继协议，连上它即复用用户真实指纹/cookie/登录态。它适合"借身份"，而上面三种形态适合"调功能"——两者按需组合。

判据：**先按形态确定要操作哪一层，再用对应通道连上去调用**。三层都能由本技能七件套做到。

**为什么先按形态分层、再选通道**：扩展的三种形态住在不同执行域里——SW 在独立 worker、扩展页是 page target、注入效果在普通页面。把三者当成一件事去连，必然连错层：想调扩展逻辑却只看页面副作用，等于隔着墙猜屋里的人在做什么。对象住哪一层就用哪条通道，观察面与被测对象同域，读到的才是内部状态而不是外部痕迹。

**为什么识别要走本地安装目录而非页面脚本**：页面脚本处于内容脚本隔离世界，既看不到其他扩展的清单，也无法请求 `chrome-extension://` 资源（未授权一律失败）。在页面内问"装了哪些扩展"，得到的是被隔离策略过滤后的空集，容易误判成"没装"。本地安装目录是浏览器自己的登记簿，不受页面隔离约束，`name/version/background.service_worker` 都在其中且可直接算出下一步要连的 target。

**为什么身份通道与功能通道要分开算**：官方扩展通道的价值是"借用户身份"（中继协议复用的指纹、cookie、登录态），它并不提供任意调用他扩展的能力——受限视图里看不到他扩展的 SW，导航内部页也被拒。把借身份的通道当成调功能的通道用，处处受限又查不到原因；按需组合（要身份走中继、要功能走 CDP），两条通道各司其职。

## 工具做法（how，七件套命令形态）

工具：自带检测脚本、playwright-cli、Playwright core（`connectOverCDP`）、自带 `cdp.mjs`。路径、扩展 id、token 一律现读不写死。

**1）识别——列出浏览器装了哪些扩展**：遍历各 profile 的 `<用户数据目录>/<profile>/Extensions/<id>/<版本>/manifest.json`，读 `name / version / manifest_version / background.service_worker / action.default_popup / permissions`。名称若为 `__MSG_...__` 占位，从 `manifest.json` 指定默认语言目录下的 `messages.json` 解析。`service_worker` 与 `action.default_popup` 两个字段直接给出下一步要连的 target 路径。自带检测脚本的 `detect extension` 给出官方扩展的 `detected / extensionId / tokenConfigured / tokenSource`。

**2）连接——连到已运行的浏览器实例**：两种方式按可用性选——
```
# 方式 A：Playwright core 附着到用户浏览器（ws 端点或通道名）
const browser = await chromium.connectOverCDP('<ws://端点 或 msedge 通道名>');
# 方式 B：官方扩展的中继通道（复用真实登录态）
playwright-cli -s=<session> attach --extension=<通道名>
```
方式 A 的端点从浏览器用户数据目录的 `DevToolsActivePort` 文件现读（第一行端口、第二行 ws 路径）拼 `ws://`；也可直接用 `msedge` 通道名让工具自行发现。两种方式都只连已运行实例、不新起、不关闭浏览器。

**3）调用后台脚本（service_worker）**：
```
const ctx  = browser.contexts()[0];
const sws  = ctx.serviceWorkers();                       // 列出所有扩展 SW
const sw   = sws.find(s => s.url().includes('<扩展id>'));
const info = await sw.evaluate(() => ({
  id: chrome.runtime.id,
  name: chrome.runtime.getManifest().name,
  version: chrome.runtime.getManifest().version,
}));                                                      // 调用扩展内部逻辑、读回身份
```
MV3 的 SW 空闲约 30 秒会自动休眠、按需重启，Playwright 保持同一 Worker 句柄、重启窗口内的 evaluate 会自动续上。

**4）调用休眠中的扩展——先唤起再调用**：若 `serviceWorkers()` 里找不到目标扩展（它休眠了），用它 manifest 的 `action.default_popup` 路径唤起：
```
const cdp = await ctx.newCDPSession(ctx.pages()[0]);
await cdp.send('Target.createTarget', { url: 'chrome-extension://<扩展id>/<popup路径>' });
await new Promise(r => setTimeout(r, 2000));
const sw = ctx.serviceWorkers().find(s => s.url().includes('<扩展id>'));
await sw.evaluate(...);                                   // 唤起后即可调用
```
打开 popup 会触发该扩展的 SW 启动，重新列举即可找到——"枚举不到 ≠ 调不了"。

**5）调用扩展页面（popup / options）**：popup 被 `Target.createTarget` 打开后即为可附着 page target，用 `page.evaluate()` 读它的 DOM 与页面内逻辑；也可在 Playwright 里直接 `ctx.pages().find(p => p.url().includes('<扩展id>'))` 拿到。

**6）CDP 裸命令形态**（自带 `cdp.mjs` 的 `send` 支持任意 `Domain.method`，适合不用 Playwright core 时）：
```
Target.getTargets                                    # 枚举，按 url 含 chrome-extension:// 筛扩展
Target.attachToTarget {targetId, flatten:true}        # 拿 sessionId
Runtime.evaluate {expression, returnByValue:true}     # 带 sessionId 调用扩展内部
```

**7）观测注入效果**：无需附着扩展，`playwright-cli -s=<session> goto <目标站点>` + `snapshot` / `eval` 读扩展对页面 DOM/网络的影响。

**8）验证调用成功**：读到扩展的 `chrome.runtime.id` 与 manifest 的 `name / version`，即证明已连上并调用了该扩展——三步齐全（识别到 id → 连上 target → evaluate 读回内部），任一缺失都不算完成。

**收尾**：断开连接用 `detach`（扩展通道）或直接退出 CDP 连接对象（Playwright core / cdp.mjs），**绝不调用 `browser.close()`**——浏览器窗口必须保持打开。

**补位：chrome-devtools-mcp**：依赖边界内的 MCP 工具集，`evaluate_script` / `get_network_request` 辅助观测扩展对页面与网络的影响（`pageId` 现读不写死）。

## 边界与失败处置（简要）

- 官方扩展的中继通道是"受限视图"：`context.serviceWorkers()` 看不到其他扩展的 SW、导航到 `chrome-extension://` 内部页会报 `Not allowed`——要调某个具体扩展请走上面的 CDP 通道，别在扩展通道里试。
- 连接失败先分层：端口不监听=未开调试；HTTP `/json/*` 404=HTTP 路由不可用，改 `ws://`；TCP 通但 WS 握手挂起=端点瞬时拒连，**不反复重试、不重启浏览器**，稍后再试或回退。
- 页面里的 JS 识别用户装了哪些扩展基本做不到（内容脚本隔离世界、未授权资源请求一律失败）——识别走上面的本地安装目录。

**扩展作为 Playwright 驱动通道**：浏览器扩展的 `chrome.debugger` API 能作为 Playwright 的底层传输，让 Playwright 直接驱动**用户日常浏览器**里已附着的标签，而不是另起一个干净实例——这正是"在真实登录态浏览器里录制/回放脚本"的底层原理。对本技能的意义：录制/生成代码（`recording-start` / `recording-stop`、`codegen`）、性能轨迹（`tracing-start/stop`）这些能力在扩展会话里同样可用，数据来源是用户真实浏览器。判据：**要录制的页面带登录态、要求真实指纹/行为轨迹时，优先在扩展会话里录制**，而不是在隔离实例里录完再想办法搬登录态。录制产物与回放的规范见 `Web自动化测试/evidence/recording-evidence.md`。

用官方扩展替代"在真实浏览器里驱动/录制"的完整做法（三项均基于扩展会话）：
```
# 连接官方扩展（--no-tab-group 避免遗留标签组）
playwright-cli -s=<session> attach --extension=msedge --no-tab-group --config=<含Edge路径的配置>
playwright-cli -s=<session> tab-list                 # attach 真实标签
playwright-cli -s=<session> recording-start          # 开始录制
# ...真实操作...
playwright-cli -s=<session> recording-stop           # 产出 Playwright 代码
playwright-cli -s=<session> tracing-start            # 录制性能轨迹（产出 trace/network/resources）
# ...真实操作...
playwright-cli -s=<session> tracing-stop
playwright-cli -s=<session> detach --close-tabs      # 收尾：关本会话标签/组，不关浏览器
```
这覆盖了"在真实浏览器里录制脚本、attach 标签、录性能轨迹"的核心需求；扩展自身的 popup/side panel/快捷键只是触发这些动作的 UI 外壳，命令行直接调用即可等价实现，不必复刻那层界面。

**实跑确认（2026-12-05，官方扩展会话上逐条验证）**：`detect extension` 显示 Edge Default 已装官方扩展且 token 持久化已配（`tokenSource=user-persisted`）；命令行直接启动时进程环境快照可能没有该 token，连接会挂起等待批准——先把用户级持久环境里的 token 注入当前进程环境再 `attach --extension=msedge`，即可无弹窗连上。在该扩展会话里实跑通过：`recording-start`/`recording-stop` 产出可重放的 Playwright 代码（如 `page.locator('[data-test="username"]').fill(...)`）；`tracing-start`/`stop` 产出 trace/network/resources 三件（落在 `.playwright-cli/traces/`）；`screenshot --full-page` 产出整页截图；`eval` 做结构化提取（把列表页提成 JSON 数组）；`detach` 后浏览器保持打开、会话列表清空。`video-start` 因本机缺 FFmpeg 组件明确报错（`FFmpeg is not installed`），需先 `install-browser ffmpeg`，属前置条件缺失而非扩展通道故障。扩展会话拦 `file:` 协议，需要本地页时走 http 或真实站点。

**2026-12-05 补实跑（同日逐缺口复测，官方通道两通道分记）**：
- **借标签/归还**：官方扩展 `attach` 实测只落 `about:blank` 占位页，自己开的标签 `tab-close` 关掉、`detach` 清空会话，Edge 进程与用户原标签不动（`list` 复核为 `(no browsers)`）；「attach 直接接管用户已有登录标签并原样归还」**未验证到**——attach 不接管已有标签，借还缺口如实保留。
- **录制分通道**：非扩展通道 fill/click/select 录制实跑成立（fill 两行、click 跳转、selectOption 一行），`keyboard.type` 被折算为 `fill` 不单独成行；扩展会话下 `click` 登录钮卡 `visible/enabled/stable` 校验超时——录制结论必须分通道记，crx 的 popup/side panel/options/Player 高亮回放/多语言导出在 CLI 无对应命令。
- **回放**：录制代码转重放脚本（密码脱敏为环境变量引用）新会话回放实跑成功（登录后页 6 枚商品、排序后首项改变）。
- **HTTP 拦截**：`route --status/--body/--content-type` 实跑（418+自定义体、requests 留痕 `[418] I'm a teapot`），`unroute` 撤销后恢复真实 404。
- **结构化导出**：提取落 CSV/JSON 实跑成立；删字段行正确判 `incomplete`（complete/incomplete 标记实测有效）；活页合并单元格表（rowspan/colspan）跨度可读，提取不静默丢格。
- **调试材料与证据**：`requests`/`console`/`tracing-*` 材料齐备并拼装出证据 JSON（935B 落盘）；BrowserSkill 的共享控制/常驻操作审计/自动关联时间线视图无官方等价，为定性缺口。
- **分档预算**（同页实测）：正文纯文本 1385 字符 < 默认快照 5759 字符 < `--json` 快照 22590 字符。
- **快照 ref 只在当次快照有效**：复用旧 ref 报 `Ref … not found`，每轮现采现用；`eval` 经 shell 传参一律单行表达式，多行会被展开劈开。

## 来源标注

判据来自浏览器扩展的运行形态（后台 service_worker / 扩展页面 / 注入效果）、CDP target 模型与 `serviceWorkers()`/`attachToTarget`/`createTarget` 调用机制、MV3 SW 休眠重启语义，属工具无关原理；命令取自 Playwright core、`cdp.mjs`、playwright-cli 与自带检测脚本的命令面，参数以实时帮助为准。官方扩展的中继连接见 `extension-connection.md`，连接纪律与端点约束见 `browser-lifecycle-discipline.md`，登录态复用见 `auth-reuse.md`。
