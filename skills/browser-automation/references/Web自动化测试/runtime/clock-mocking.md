# 时钟与日期测试（clock mocking）

## 判据（why，工具无关）

- **导航前装时钟**：时钟要在页面加载前安装，否则页面初始化时读到的已是真实时间，后续改时钟不会回溯。
- **固定时间测日期逻辑**：订阅到期、节日横幅、"几天前"这类功能依赖当前日期，把时钟钉到已知时刻才能得到确定断言。
- **用 ISO 字符串表达时间**：日期用明确的 ISO 字符串，避免时区/解析歧义。
- **推进时间测定时器**：要测倒计时、轮询、session 过期，用"快进时间"而不是真的等待；可暂停/恢复、可执行挂起的定时器。
- **时区是独立维度**：同一时刻在不同时区显示不同，时区要单独设、单独测。
- **时钟 mock 不替代真实等待**：涉及真实网络/动画节奏的场景，不要用假时间制造"已过很久"的错觉。

## 工具做法（how）

工具：Playwright（Test runner 或 core，七件套之一）。注意：playwright-cli 没有独立的 `clock` 子命令；时钟能力走 Playwright 的 `page.clock` API（在 Test runner 用例里，或通过 `run-code` 调用）。API 形态以所用版本为准。

**1）安装固定时钟**：导航前 `await page.clock.install({ time: new Date('<ISO 时间>') })`，再 `goto`，页面即读到该时刻。

**2）推进/暂停**：`page.clock.fastForward(...)` 快进、`page.clock.pauseAt(...)` 暂停到某点、`page.clock.runFor(...)` 执行期间的定时器。

**3）时区**：在 context/browser 层设置 timezoneId（如 Test runner config 的 `use.timezoneId`），同一用例集在不同时区跑。

**4）定时器链**：用 fastForward/runFor 触发 `setInterval` / `setTimeout` 链，验证到期行为。

**补位：chrome-devtools-mcp（时间相关状态核对）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` 现读不写死。它提供 `evaluate_script` 可读取页面当前时间与派生的显示文本、`emulate` 可设置部分环境参数——作为时钟改动的即时核对手段；时钟控制本身仍以 Playwright 的 `page.clock` 为准。

## 来源标注

判据 = 时间依赖功能测试的原则（导航前装时钟、固定与推进、ISO 表达、时区独立、真假等待区分），工具无关；命令 = 取自 Playwright `page.clock` API，参数以所用版本为准；cdm 补位取自其工具面。