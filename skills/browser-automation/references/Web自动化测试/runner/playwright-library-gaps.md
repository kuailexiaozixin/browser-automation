# Playwright 库补位：命令式工具不具备的能力（library gaps）

## 判据（why，工具无关）

命令式 CLI（一条命令一个动作、快照 ref 交互）覆盖了绝大多数日常操作，但它的调用形态决定了有几类能力它天生够不到。判据是"**先认清缺口在哪一层，再决定用库脚本还是工具面**"：

- CLI 的 `run-code` 能执行一段 Playwright 代码，但只传入当前 `page`，且每条调用独立、返回值须可序列化。因此缺口集中在三处：
  1. **启动期配置**：地理定位、权限、语言/时区、视频录制等要在 `newContext()` 创建那一刻就定好，事后改不了；
  2. **多上下文/多身份隔离**：要新建第二个、第三个相互隔离的浏览器上下文（不同 cookie/存储），并长期持有各自的 page；
  3. **顶层对象与非序列化结果**：自定义选择器引擎在 `selectors` 顶层对象上注册；`evaluateHandle` 返回的是页面内句柄，需要在同一次脚本里继续操作、不能跨命令传递。
- **能读不等于必写脚本**：很多单点读取（求一个值、取样式、跑一次审计）用工具面更省；只有"需要启动期配置 / 多上下文 / 编程控制流 / 复用脚本"时才写库脚本。
- **能力边界要精确**：视频录制这类依赖外部编码组件的能力，库与 CLI 同样受组件约束——缺组件时两者都不可用，不算库的补位优势，改用截图/动作脚本补位。
- **时钟快进的参数形态有限**：时钟快进通常只接受数字毫秒或 `mm:ss`/`hh:mm:ss` 形式，不认 `5d` 这类口语时长；按接口约定传数值，别猜。

**为什么缺口要按"哪一层够不到"分、而不是按"哪个命令没有"分**：命令式 CLI 的限制来自调用形态（只传 page、调用相互独立、返回值须可序列化），不是少了几个命令——按命令缺失去补，会拿 `run-code` 硬凑启动期配置、拿多次调用拼多上下文，凑出来的东西在形态上断裂、用起来处处别扭。按层分则清楚：创建期定死的配置只能在创建那一刻给（newContext 选项），身份隔离只能在 context 层建句柄只能在一次脚本内闭环，顶层注册（如选择器引擎）只能在没有单页入口的顶层对象上做。先认清够不到的是哪一层，再决定写库脚本还是借工具面，选型才有据可依。

**为什么"能读不等于必写脚本"与时钟参数形态要单独钉**：库脚本的成本在可复用与控制流，不在单次读取——求一个值、取一次样式、跑一轮审计用工具面更快、失败面也更小，把这些任务都写成 `.mjs` 是把脚本当默认姿势、自己承担启动与维护成本。时钟快进是反例一侧：接口只认数值毫秒或 `hh:mm:ss`，传 `5d` 这类口语时长不会被纠错、只会静默不动或报错——参数形态有限的能力必须按约定传值，猜口语时长是把"接口没听懂"误读成"时钟没快进"，排查方向全错。

## 工具做法（how，七件套命令形态）

工具：Playwright 库（Node 版，七件套之一），用 `node` 运行 `.mjs` 脚本，模块路径与实际浏览器路径按运行时现读、不写死。以下都是"CLI 无对应一等命令、用库脚本补"的情形。

**1）启动期配置：地理定位 / 权限 / 语言 / 时区**（`newContext` 选项，创建后不可改）：

```
const context = await browser.newContext({
  geolocation: { latitude: <纬度>, longitude: <经度> },
  permissions: ['geolocation'],
  locale: '<语言标签>',
  timezoneId: '<时区名>',
});
const page = await context.newPage();
// 页面内 navigator.geolocation.getCurrentPosition 即可拿到上面设的坐标
```

**2）多上下文身份隔离**：两个 `newContext()` 各有独立存储；用 `context.addInitScript(fn)` 在**导航前**注入身份标记（页面加载后再加对已导航的页面不生效）：

```
const ctx1 = await browser.newContext();
await ctx1.addInitScript(() => { window.__who = '<身份1>'; });   // 建页/导航之前
const p1 = await ctx1.newPage();
const ctx2 = await browser.newContext();                          // 与 ctx1 存储隔离
await ctx2.addInitScript(() => { window.__who = '<身份2>'; });
const p2 = await ctx2.newPage();
```

**3）时钟 mock**：在页面导航前装时钟，再快进；快进传毫秒数值或 `mm:ss`/`hh:mm:ss`：

```
await page.clock.install({ time: new Date('<ISO 时间>') });
await page.goto('<目标地址>');
await page.clock.fastForward(<毫秒数>);          // 或 '05:00' 形式
```

**4）V8 代码覆盖率**：需 Chromium 内核；启动采集→导航→停止，产出的是**加载过的 JS 文件**条目（内联脚本不在其中）：

```
await page.coverage.startJSCoverage({ resetOnNavigation: false });
await page.goto('<目标地址>');
const entries = await page.coverage.stopJSCoverage();   // [{url, functions, ...}]
```

**5）非序列化句柄 `evaluateHandle`**：需要连续操作页面内对象时用句柄，在同一次脚本里 `.evaluate()` 后 `dispose()`；句柄不能跨命令传回 CLI：

```
const handle = await page.evaluateHandle(() => (<页面内对象表达式>));
const value = await handle.evaluate(obj => <读取表达式>);
await handle.dispose();
```

**6）自定义选择器引擎**：在 `selectors` 顶层对象注册，再用自定义语法定位：

```
await selectors.register('<引擎名>', () => ({
  query: (root, selector) => root.querySelector(selector),
  queryAll: (root, selector) => [...root.querySelectorAll(selector)],
}));
const n = await page.locator('<引擎名>=<选择器>').count();
```

**7）下载事件**：`page.waitForEvent('download')` 监听下载，拿到后读建议文件名/保存：

```
const dlPromise = page.waitForEvent('download', { timeout: <毫秒> });
await page.locator('<下载链接>').click();
const download = await dlPromise;
const name = download.suggestedFilename();
```

**补位：chrome-devtools-mcp（不必写脚本时的省事路径）**

上面多数能力也能通过命令式工具或 MCP 工具面达到同样目的，无需写 `.mjs`：
- `emulate { pageId, geolocation?, colorScheme?, ... }`：设置地理定位等模拟参数（页面已打开时）；
- `evaluate_script { pageId, function }`：单次求值，替代 `evaluateHandle` 的一次性读取；
- `list_network_requests` / `get_network_request`：观测请求，配合 `run-code` 的抓包判据；
- `set_logpoints`：临时日志点，替代改源码加日志。

判据：需要**启动期配置 / 多上下文长期持有 / 编程控制流 / 复用脚本**才写库脚本；单次设置或读取用工具面更省。

**命令参数来源**：`browser.newContext` / `context.addInitScript` / `page.clock.install|fastForward` / `page.coverage.startJSCoverage|stopJSCoverage` / `page.evaluateHandle` / `selectors.register` / `page.waitForEvent('download')` 均为 Playwright 库公开 API；chrome-devtools-mcp 工具名与参数取自其工具面；参数以所用版本实时 API 为准，值现读、不写死。

## 来源标注

- 判据 = CLI 调用形态的固有限制（只传 page、调用独立、返回值可序列化、启动期配置不可事后改）+ 工具无关的选择原则（先认清缺口层次再选脚本或工具面）。
- 命令 = 取自 Playwright 库公开 API 与 chrome-devtools-mcp 工具面；模块路径、浏览器路径、坐标、时间、选择器等按运行时现读，不写死。
