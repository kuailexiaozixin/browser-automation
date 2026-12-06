# Playwright core 脚本化（API 层）

## 判据（why，工具无关）

当"一条命令一个动作"的交互不够用时，直接用 Playwright 库写脚本：把流程变成可复用、可循环、带条件与断言的程序。这是 Playwright 生态的原生 API 层，与命令式工具共享同一个引擎。

核心对象模型（从外到内）：
- **browser**：浏览器实例，由 `launch`（启动新实例）或 `connectOverCDP`（附着已运行实例）得到。
- **context**：浏览器上下文，一个独立的环境（cookie/存储隔离）；要登录态复用、多账号隔离，就在 context 层做。
- **page**：标签页，页面内的一切操作都在它上面。

判据：
- **优先复用已有浏览器/登录态**：能用 `connectOverCDP` 附着已运行且带登录态的浏览器，就别 `launch` 一个干净的。
- **启动参数因机而异**：浏览器可执行文件路径、headless 开关、视口都按运行时探测/配置给，不写死在脚本里。
- **路径写法**：脚本里的 Windows 路径用正斜杠或 `file://`/原始字符串，避免反斜杠被转义吞掉。
- **locator 统一用法**：定位、等待、断言都围绕 locator 做，带自动重试；不要自己轮询 DOM。
- **断言失败要显式抛出**：脚本里的断言用"条件不满足就抛错"的形式，让失败可见。
- **资源要关闭**：脚本结束前 `close()` 浏览器，避免进程残留。

**为什么对象模型必须按 browser/context/page 三层分、登录态只在 context 层做**：三层分别对应进程、环境、标签页三个不同粒度的生命周期。登录态（cookie、localStorage、权限）是环境级状态而非标签级——它属于"这台浏览器此刻以谁的身份存在"，多开标签共用同一份、换账号就得换一个新环境。把登录态塞进 page 层，多标签下会各自漂移、多账号时必然串话；把它放在 browser 层则一个进程只能活一个身份。context 层正是为"一个浏览器进程里并存多个隔离环境"设计的，分层不是 API 癖好，是状态归属的唯一正确位置。

**为什么优先复用已有浏览器、不轻易 launch 新实例**：launch 一个干净浏览器除了贵，还丢掉现有登录态与已打开的页面现场，等于把真实任务起点推倒重来——且新实例的行为指纹与用户常用浏览器从第一帧起就不同，更易被风控单独标记。connectOverCDP 附着已运行实例，登录态与现场原样在位，脚本做的只是"借现有浏览器干活"，失败面小一个量级。这条与"扩展模式优先于 CDP"的总判据同源：已有会话是资产，新进程是负债。

## 工具做法（how，七件套命令形态）

工具：Playwright 库（Node 版，七件套之一），用 `node` 运行 `.mjs` 脚本。模块路径以实际安装位置为准，用 `file://` URL 导入；浏览器路径从环境变量/配置读取，不写死。

**1）最小脚本骨架**（启动 → 上下文 → 页面 → 操作 → 关闭）：

```
import { chromium } from 'file://<playwright 安装目录>/index.mjs';
const browser = await chromium.launch({ executablePath: <浏览器路径>, headless: true });
const context = await browser.newContext({ viewport: { width: <宽>, height: <高> } });
const page = await context.newPage();
await page.goto('<目标地址>');
const title = await page.getByRole('heading', { name: '<标题>' }).innerText();
console.log(title);
await browser.close();
```

**2）附着已运行浏览器（复用登录态）**：把 `chromium.launch(...)` 换成 `chromium.connectOverCDP(<调试端点>)`，再从 `browser.contexts()[0]` 取现有上下文与页面，直接在那个 page 上操作；不要对它 `goto` 换页（会改变现有窗口）。

**3）locator 与断言**：

```
const loc = page.getByTestId('<标识>');
const value = await loc.innerText();
if (value !== '<期望值>') throw new Error('断言失败：期望 <期望值>，实际 ' + value);
```

**4）等待具体信号**：`await loc.waitFor({ state: 'visible' })`、`await page.waitForFunction(() => <条件>)`，替代固定睡眠。

**5）网络模拟与登录态**：

```
await context.route('<url 模式>', route => route.fulfill({ status: <码>, contentType: '<类型>', body: '<响应体>' }));
await context.storageState({ path: '<状态文件>' });                 // 导出：context 方法
const ctx2 = await browser.newContext({ storageState: '<状态文件>' }); // 导入：新建上下文时传入
```

`route` 与导出 `storageState` 是 context 的方法；导入是通过 `newContext({ storageState })` 选项。命令式工具里对应 `route` / `state-save` / `state-load`（见相关笔记）。

**补位：chrome-devtools-mcp（需要不写脚本就求值/取样式/审计时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` 取自实时页面列表，不写死。当只想读一个值/取样式而没必要写 `.mjs` 脚本时，用它的工具面更省事：

- `evaluate_script { pageId, function }`：在页面执行求值函数并返回结果，等价于脚本里的一次 `page.evaluate`，无需新建脚本文件。
- `get_css_styles { pageId, uid }` / `lighthouse_audit { pageId, mode }`：取计算样式、跑可访问性/最佳实践快扫（模式取 `navigation` 或 `snapshot`），省去自建审计脚本。

判据：需要编程控制流（循环/条件/封装）才写 Playwright 库脚本；只是单点求值/检查用工具面即可。

**命令参数来源**：`chromium.launch` / `connectOverCDP` / `browser.newContext` / `context.newPage` / `page.goto` / `getByRole` / `getByTestId` / `waitFor` /
`waitForFunction` / `context.route` / `context.storageState` 均为 Playwright 库的公开 API；chrome-devtools-mcp 工具名与参数取自其工具面；具体参数以所用版本的 API
为准。

## 来源标注

- 判据 = browser/context/page 对象模型、复用优先、路径/参数因机而异、locator 统一用法、资源关闭——均为 Playwright 生态通行原则。
- 命令 = 取自 Playwright 库公开 API；模块路径、浏览器路径、目标地址、期望值按运行时现读，不写死。
