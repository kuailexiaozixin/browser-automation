# 定位器与等待（自动化测试的稳定性根基）

## 判据（why，工具无关）

**定位器优先级**：自动化脚本脆不脆，八成取决于怎么定位元素。按"用户如何看待页面"从稳到脆排序：

1. **角色 / 无障碍名**（最稳）：按元素对人和辅助技术呈现的角色与名称定位；页面改样式、改 DOM 层级都不影响。
2. **标签 / 占位提示**：表单控件用可见标签或 placeholder 定位，随可见文本走。
3. **文本 / 标题**：按可见文本定位，适合按钮、链接、标题。
4. **测试标识**（test id）：语义定位确实做不到时，用页面专门埋的稳定标识——它比 CSS 路径抗重构。
5. **CSS / XPath**（最后手段）：结构路径最脆，`div > div:nth-child(2) > button` 这类随 DOM 微调就断。

配套判据：
- **过滤缩小范围，而非拼长路径**：先定位集合再按文本/属性过滤，比一条冗长 CSS 链稳定。
- **动态 id 不可靠**：会变的 id、时间戳类名不要当定位锚点。

**等待策略**：等待的目标永远是"你期待的事发生"，不是"睡够固定时长"。

- **web-first 自动重试**：对元素/页面的断言会内置重试直到满足条件或超时，比"读一次就判断"稳；不要读一次值就下结论。
- **等具体信号**：元素达到某状态（可见/可点/隐藏）、某文本出现/消失、某网络响应返回、某条件函数为真——按信号等，而不是 `waitForTimeout(固定毫秒)`。
- **固定 sleep 是反模式**：它是"赌 N 秒后就好了"，机器快慢、网络抖动都会让它时好时坏（正是 flaky 的主要来源）。
- **导航与网络**：跨页面用"等待导航完成"；依赖后端数据用"等待响应到达"，并且**在触发动作之前就挂好等待**，避免响应先到导致漏等。
- **读回事实**：输入/提交前把关键事实（价格、数量、收件人、选中项）重新读回比对，因为等待期间页面可能已变化。

**为什么定位器按"用户视角"从稳到脆排、而不是按选择器复杂度**：排序的准则是"页面改了之后还认不认得出"，不是"写起来多复杂"。角色/无障碍名随"这个控件对人呈现什么"走，改 DOM 层级不影响；CSS 路径随结构走，一次重排就断。按复杂度排会把"好写但脆"的 XPath 排在"稍麻烦但稳"的角色定位前，短期省事、长期每次改版都修选择器——按存活率排才把维护预算放对。

**为什么等待要等"具体信号"而不是固定时长**：固定 sleep 赌的是"N 秒后恰好好了"，机器快慢、网络抖动都会让同一个 N 秒有时够有时不够，这正是 flaky 的主要来源。等元素可见/文本出现/响应到达等具体信号，等到的是"你期待的那件事发生了"，与机器快慢解耦；web-first 断言内置重试同理，把"读一次就判断"升级成"等到满足或超时"。

## 工具做法（how）

工具：playwright-cli（版本以第一项自动检测为准），会话用 `-s=<session>` 命名。定位器与等待用 `run-code` 传入 Playwright 代码段（代码以 `async page => {...}` 形式给出）。

**1）定位器优先级**（每行的 count/innerText 均为已验证可用形态）：

```javascript
playwright-cli -s=<session> run-code "async page => await page.getByRole('button', { name: '<无障碍名>' }).count()"
playwright-cli -s=<session> run-code "async page => await page.getByLabel('<标签文本>').count()"
playwright-cli -s=<session> run-code "async page => await page.getByPlaceholder('<占位提示>').count()"
playwright-cli -s=<session> run-code "async page => await page.getByText('<可见文本>').count()"
playwright-cli -s=<session> run-code "async page => await page.getByTestId('<测试标识>').innerText()"
playwright-cli -s=<session> run-code "async page => await page.locator('<css>').count()"
```

**2）过滤缩小范围**：

```javascript
playwright-cli -s=<session> run-code "async page => await page.locator('<行选择器>').filter({ hasText: '<文本>' }).getAttribute('<属性>')"
```

**3）等待具体信号（替代固定 sleep）**：

```javascript
playwright-cli -s=<session> run-code "async page => { await page.getByText('<文本>').waitFor({ state: 'visible' }); return await page.locator('<目标>').innerText(); }"
playwright-cli -s=<session> run-code "async page => { await page.waitForFunction(() => <条件表达式>); return '<信号名>'; }"
```

`waitFor` 的 `state` 取 `visible` / `hidden` / `attached` / `detached` 等，按实际期待选；条件表达式写成页面里能求值的 JS。

**4）读回事实比对（决策事实保护）**：

```javascript
playwright-cli -s=<session> run-code "async page => ({ price: await page.getByTestId('<价格标识>').innerText(), count: await page.locator('<行选择器>').count() })"
```

把读回的 `price` / `count` 与做决定时看到的值比对，不一致就停下来重新观察，不要带着旧事实继续。

**补位：chrome-devtools-mcp（需要带 uid 的快照、等待、计算样式核对时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集；`pageId` 取自实时页面列表、`uid` 取自快照，均现读、不写死。

- `take_snapshot { pageId, verbose? }`：产出带 `uid` 的无障碍树快照，按角色/名称定位。
- `wait_for { pageId, text, timeout? }`：等待指定文本出现；`text` 是数组、大小写敏感，取页面上的唯一短子串，别用会跨空白规范化的长句。
- `get_css_styles { pageId, uid, properties? }`：读某元素的计算样式与来源链，核对"样式是否真的生效"；`uid` 必须是元素节点（不能用根文档节点）。

**判据**：语义/样式核对优先读回真实 DOM 与计算样式，不凭代码推断；定位与等待都依赖当前页面状态，页面变化后重新取快照。**定位到元素后若要取出文本、且需区分可见/全部或要批量取时，转到 `text-extraction.md`**——本篇只解决"怎么找到元素"，取文本的方法取舍在那一篇。

**命令参数来源**：`getByRole` / `getByLabel` / `getByPlaceholder` / `getByText` / `getByTestId` / `locator` / `filter` / `waitFor` / `waitForFunction` 均为 Playwright 定位与等待 API；chrome-devtools-mcp 工具名与参数取自其工具面；`run-code` 参数以 playwright-cli 实时帮助为准；具体选择器、文本、属性、条件按目标页面现读，不写死。

## 来源标注

- 判据 = 定位器优先级与等待策略的通行原则（角色/语义定位稳于结构路径、等信号不 sleep、读回事实比对），工具无关；定位器优先级参考 Playwright 官方定位指南，等待策略参考 web-first 断言与 flaky 归因实践。
- 命令 = 取自 Playwright 定位与等待 API（getByRole/getByLabel/getByPlaceholder/getByText/getByTestId/locator/filter/waitFor/waitForFunction）与 chrome-devtools-mcp 工具面；`run-code` 参数以 playwright-cli 实时 `--help` 为准。