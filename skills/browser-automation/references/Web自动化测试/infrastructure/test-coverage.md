# 代码覆盖率（V8 coverage）

## 判据（why，工具无关）

- **覆盖率回答"哪些代码被跑到"**，不回答"测试得好不好"：高覆盖不等于高质量，它是发现盲区的工具，不是质量目标本身。
- **V8 原生覆盖**：Chromium 的 V8 引擎能直接产出 JS/CSS 覆盖数据，无需对源码插桩；这也是端到端测试拿覆盖率最轻的方式。
- **采集时机**：在导航前启动覆盖、跑完操作后停止；`resetOnNavigation: false` 可跨导航累计。
- **只要自己的代码**：原始覆盖含所有第三方脚本，必须按 URL 过滤出自己的源文件，否则数据无意义。
- **阈值是回归护栏**：设最低覆盖阈值并纳入 CI，让"覆盖率骤降"显式失败；但阈值应随项目渐进提高，不一步到位。
- **分片要合并**：分片各自采一部分覆盖，需合并后再判阈值。

## 工具做法（how）

工具：Playwright Test runner（七件套之一，Chromium 项目）。API 与参数以所用版本为准。

**1）单个用例采集 JS 覆盖**：

```js
await page.coverage.startJSCoverage({ resetOnNavigation: false });
await page.goto('/app');
// ...操作...
const coverage = await page.coverage.stopJSCoverage();
const own = coverage.filter(c => c.url.includes('/src/'));
```

**2）CSS 覆盖**：`page.coverage.startCSSCoverage()` / `stopCSSCoverage()`，返回数组。

**3）worker 级自动采集**：把覆盖启动/停止放进 worker-scoped、auto 的 fixture，统一落盘为 JSON；再按项目工具转成 Istanbul / HTML 报告。

**4）转换与阈值**：用项目已有的覆盖工具把 V8 JSON 转成可读报告并设阈值（具体命令依项目所选工具，以其实时帮助为准）。

**补位：chrome-devtools-mcp（不写用例时的即时覆盖线索）**

cdm 是本技能依赖边界内的能力集，`pageId` 现读不写死。它提供 `take_heapsnapshot`（堆快照）与 `performance_*trace`，可在排查内存/性能盲区时作为覆盖之外的补充证据；覆盖数据本身仍以 Test runner 的 `page.coverage` 为准。

## 来源标注

判据 = V8 原生覆盖与覆盖率作为盲区工具（而非质量目标）的通行原则，工具无关；命令 = 取自 Playwright Test runner 的 coverage API，参数以所用版本为准；cdm 补位取自其工具面。