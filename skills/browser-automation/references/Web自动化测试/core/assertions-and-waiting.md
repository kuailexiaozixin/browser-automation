# 断言与等待（Web-First 断言 + 通用断言 + 软断言 + 等待策略 + 轮询与自定义匹配器）

## 判据（why，工具无关）

**断言分型**：自动化脚本脆不脆，八成取决于断言方式。有两类断言分型——web-first（带自动重试）与 generic（立即执行）：

- **Web-first 断言优先**：对 DOM/页面/响应的断言，自动重试直到条件满足或超时，比"读一次就判断"稳；不要对 DOM 元素用 generic 断言。
- **Generic 断言只用于非 UI 值**（纯数据/状态变量）：这些不依赖页面状态，不重试——立即执行、失败立即发现。
- **软断言不中断**：`expect.soft` 失败记下但不停 test，全部软断言完成后汇总报告；适合检查一组互不依赖的事实。

**等待策略**：等待的目标永远是"你期待的事发生"，不是"睡够固定时长"。

- **自动等待**：元素/动作出发自动等待（附着、可见、稳定、可交互、收到事件）。
- **等待具体信号**：等可见/可点/隐藏等元素状态、某文本出现/消失、网络响应到达、条件函数为真——按信号等，而不是 `waitForTimeout(固定毫秒)`。
- **固定 sleep 是反模式**：它是"赌 N 秒后就好了"，机器快慢、网络抖动都会让它时好时坏。
- **轮询**：对不会自动更新的条件（数据加载、任务完成），用 `toPass()` 或 `expect.poll()` 轮询直到满足或超时。

**为什么 DOM 断言必须自动重试、读一次就判必然脆**：页面状态是时间函数——元素出现、文本落地、网络返回各有时点，"读一次"等于在随机时点对抽样判决：快机器上绿、慢机器上红，失败与否由机器速度决定而非被测对象对错。Web-first 断言把抽样升级为"在超时窗口内持续核对、条件成立即过"，判决对象从时点变成状态区间。脆性八成的来源就是这一条：把时序抽样当状态断言用。

**为什么等待必须等信号、固定 sleep 是假等待**：sleep 等的不是"目标发生"，是"时间流过"，目标可能在更早或更晚发生——早则白白烧时长，晚则直接假红。等信号（元素状态、文本出现、响应到达）是把等待条件与被测事实对齐：信号到=事成了，没到=事没成，等待本身就是一次断言。sleep 之所以诱人是它在快机器上总能蒙对，但这种"蒙对"是不可移植的假绿，换台 CI 机器就原形毕露。

**为什么软断言只适合互不依赖的事实组**：软断言的价值是"一次跑完一组事实、汇总所有失败"，前提是后一条不依赖前一条的结论。若事实间有依赖（先登录成功才验首页文案），前一条失败后继续跑只会产生连环假失败，把真实根因淹没在噪声里。分水岭不在断言本身，在事实的依赖图上：无依赖平铺→软断言一次全查；有依赖链→硬断言在第一个断点停。混用不分场合，要么漏查、要么全是噪声。

**为什么轮询是最后手段而非默认等待**：轮询是没有信号可等时的兜底（条件不挂在任何元素/事件上，只能反复试）。它能用，但每轮询一次就多一次无效检查且无法被框架优化，与 auto-wait/信号等待不是一个量级的成本。先穷尽信号（元素、网络、事件），轮询只留给真正无信号源的外部状态。

**轮询表达式必须同步可求值（自写 waitFor 的确定性陷阱）**：自己实现 `waitFor(expression)` 轮询循环时（CDP 直连/驱动宿主壳场景常见），表达式的求值结果必须是同步布尔——`Runtime.evaluate` 对含 Promise 的表达式**不加 `awaitPromise` 就返回 Promise 对象本身**，`result === true` 永远不成立。典型症状：目标已完成却一路等到超时，且每轮都"成功求值"，看似时序 flaky 实为确定性假失败。含异步判定的正确形态是"发射 + 中转变量 + 轮询同步读值"：先把 Promise 结果写进 `window.__probe_val`（一次性 evaluate，不等待），再轮询 `JSON.stringify({v:window.__probe_val,e:window.__probe_err})` 这类同步表达式；或对单次求值直接用 `awaitPromise: true` + `awaitPromise` 语义的求值调用。宿主壳场景的完整形态见 `../../浏览器自动化操作/platform/webview-desktop-app.md` 的「CDP 直连补位手法」。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）Web-first 断言（选择器/页面/响应）**：

```
npx playwright test
```

示例形状（参数以测试代码为准）：
- 可见/隐藏：`await expect(locator).toBeVisible()` / `toBeHidden()` / `not.toBeVisible()`
- 可点/不可点：`await expect(locator).toBeEnabled()` / `toBeDisabled()`
- 文本： `toHaveText('Welcome')` / `toHaveText(/welcome/i)` / `toContainText('Welcome')`
- 数量：`await expect(locator).toHaveCount(5)`
- 属性：`toHaveAttribute('href', '/home')` / `toHaveAttribute('alt', /logo/i)` / `toHaveClass(/primary/)` / `toHaveCSS('color', 'rgb(0, 0, 255)')`
- 输入：`toHaveValue('user@example.com')` / `toBeEmpty()` / `toBeFocused()`
- 勾选/可选：`toBeChecked()` / `not.toBeChecked()` / `toBeEditable()`
- 页面级：`await expect(page).toHaveURL('/dashboard')` / `toHaveTitle('Dashboard - MyApp')` / `toHaveTitle(/dashboard/i)`
- 响应级：`await expect(response).toBeOK()` / `not.toBeOK()`

**2）Generic 断言（非 UI 值，立即执行）**：

```
expect(value).toBe(5)
expect(object).toEqual({ name: 'Test' })
expect(array).toContain('item')
expect(value).toBeTruthy()
expect(value).toBeNull()
expect(value).toBeUndefined()
expect(value).toBeDefined()
expect(value).toBeGreaterThan(5)
expect(value).toBeLessThanOrEqual(10)
expect(value).toBeCloseTo(5.5, 1)
expect(string).toMatch(/pattern/)
expect(string).toContain('substring')
expect(array).toHaveLength(3)
expect(object).toHaveProperty('key', 'value')
expect(() => fn()).toThrow()
```

Generic 断言不重试；失败立即抛出。

**3）软断言（不中断，汇总）**：

```
await expect.soft(locator).toHaveText('Dashboard');
if (expect.soft.hasFailures()) { return; }
```

软断言继续执行，全部收集后汇总；`hasFailures()` 可提前退出。

**4）等待（替代固定 sleep）**：

```
await locator.waitFor({ state: 'visible' })        # 等元素状态（visible/hidden/attached/detached）
await page.waitForURL('**/dashboard')           # 等导航完成（可与动作并行）
const responsePromise = await page.waitForResponse('**/api/users');
await page.waitForLoadState('networkidle')      # 等网络空闲
await page.waitForFunction(() => <条件表达式>)    # 等 JS 条件
```

**5）轮询（不会自动更新的条件）**：

```
await expect(async () => {
  const response = await page.request.get('/api/status');
  expect(response.status()).toBe(200);
  const data = await response.json();
  expect(data.ready).toBe(true);
}).toPass({ intervals: [1000, 2000, 5000], timeout: 30000 });
```

```
await expect.poll(async () => {
  const response = await page.request.get('/api/job/123');
  return (await response.json()).status;
}, { intervals: [1000, 2000, 5000], timeout: 30000 }).toBe('completed');
```

**6）自定义匹配器（扩展 expect）**：

```
import { expect } from '@playwright/test';
expect.extend({
  async toHaveDataLoaded(page) {
    const locator = page.getByTestId('data-container');
    let pass = false;
    try {
      await expect(locator).toBeVisible();
      await expect(locator).not.toContainText('Loading');
      pass = true;
    } catch (e) { /* 记录原因 */ }
    return { pass, message: () => message };
  },
});
await expect(page).toHaveDataLoaded();
```

**超时配置**：`playwright.config` 中 `timeout: 30000`（测试）与 `expect: { timeout: 5000 }`（断言）；单断言可用 `{ timeout: 10000 }`。

## 来源标注

- 判据 = Web-first 自动重试优先、generic 立即执行、软断言汇总、等待具体信号而非固定睡眠、轮询表达式必须同步可求值——均为自动化测试通行原理，工具无关。
- 命令 = 取自 Playwright Test runner 断言/等待 API；具体参数以测试代码为准，不写死。