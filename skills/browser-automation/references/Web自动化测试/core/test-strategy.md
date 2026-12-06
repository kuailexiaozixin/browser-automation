# 测试策略：类型选择与依赖模拟边界

## 判据（why，工具无关）

**测试类型选择——最便宜且能给信心的那个**：
- 静态内容（本地 HTML、文本/JSON、源码、无需渲染即可回答的问题）→ 直接读文件/处理字符串，不开浏览器；这是成本最低的一档。
- 跨页、涉及 cookie/会话/跳转的流程（登录、下单）→ 端到端。
- 纯 CRUD、数据完整性优先 → 直接调 API，比走 UI 快且稳。
- 单个组件的隔离逻辑/校验态 → 组件级测试。
- 判据是"用能给出信心的最低成本测试"，不是"什么都走浏览器"。

**该不该 mock——边界原则**：
- **自己的服务尽量不 mock**：端到端要测的就是自己的前后端真实协作；mock 掉等于没测。
- **第三方才 mock**：支付、邮件、地图、限流/计费接口、慢或不稳定、按调用收费的外部依赖——这些该 mock。
- **按契约 mock**：mock 的响应要贴合真实契约（字段、状态码、错误态），否则测出一个线上不存在的假世界。
- **mock 后验证 payload**：不仅要让请求成功，还要检查实际发出的请求参数符合预期。
- **稳定复现/离线测试**用 mock：固定成功/失败场景，避免依赖外部可用性。
- **用完即移除**：mock 规则是全局的，不清理会污染后续请求。

**副作用**：mock 生效的证据是"同一 URL 在 mock 前后状态/响应变化"，且要能看到请求确实发出（即使被拦截）。

**为什么类型选择看"最便宜且给信心"而不是默认走浏览器**：测试的产出是证据，不是覆盖面本身。静态内容能从文件直接读到，未录渲染就读到的答案与浏览器读到的是同一事实——多走一趟浏览器只增加时序、视口、登录态三组无关变量，结论反而更不可复现。反之，跨 cookie/跳转的流程离开浏览器就测不了真实协作，那时浏览器是唯一能给信心的档位。判据问的是"这条结论的证据链需要哪几级环境"，按最低成本取级，贵的那一级只在它不可替代时才用。

**为什么 mock 只 mock 边界、且必须贴契约**：mock 的作用是隔离波动源，不是隔离被测系统。自己的服务参与协作找到 bug 才是端到端的目的，mock 掉它等于把被测面拿掉、用替身的绿字冒充真实链路的通过。第三方接口的慢与贵是波动源，才划到 mock 一侧。契约贴合是第二道门：字段名、状态码、错误态与真实不一致的 mock，会造出一个线下不存在的假世界——在那里通过的代码，上线即撞上真实的拒绝与异常。

## 工具做法（how）

**1）判断能否直连 API（测试类型选择）**：用请求列表看页面实际调用了哪些接口，能直连就直连。

```
playwright-cli -s=<session> requests
playwright-cli -s=<session> requests --static
playwright-cli -s=<session> request <序号>
playwright-cli -s=<session> response-body <序号>
```

Python 标准库也可直接发 HTTP 请求做 API 级校验（无需浏览器）。

**2）添加/查看/移除 mock 规则**：

```
playwright-cli -s=<session> route '<url 模式>' --status <状态码> --body '<响应体>' --content-type <类型>
playwright-cli -s=<session> route-list
playwright-cli -s=<session> unroute '<url 模式>'
```

加完后刷新/重触发请求，用 `requests` 对比 mock 前后同一 URL 的状态变化，确认规则生效；任务结束前用 `unroute` 清除。

**3）断网测降级**：

```
playwright-cli -s=<session> network-state-set offline
playwright-cli -s=<session> network-state-set online
```

**补位：chrome-devtools-mcp（需要结构化网络列表、按类型过滤控制台、整体断网/节流时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集；`pageId` 取自实时页面列表，不写死。

- `list_network_requests { pageId, resourceTypes? }`：按资源类型过滤的结构化请求列表，配合 `get_network_request { pageId, reqid }` 看单条；`reqid` 取自列表。
- `list_console_messages { pageId, types }`：按级别过滤控制台，验证"mock 后没有新报错"。
- `emulate { pageId, networkConditions }`：整体断网或节流，模拟慢网/离线降级；网络条件取值（如离线、慢速 3G 等）以工具面为准、注意大小写。

判据：测"降级行为"用整体断网/节流，测"特定依赖不可用"用单接口 mock；两者按目标选择。

**命令参数来源**：`requests` / `request` / `response-body` / `route` / `route-list` / `unroute` / `network-state-set` 以 playwright-cli 命令面与实时帮助为准；chrome-devtools-mcp 工具名与参数取自其工具面。

## 来源标注

- 判据 = "最便宜且给信心"的测试类型选择、自己的服务不 mock 第三方才 mock、按契约 mock 并验证 payload——均为测试工程通行原则，工具无关。
- 命令 = 取自 playwright-cli 命令面，参数以实时帮助为准；URL 模式、状态码、响应体按目标接口现读，不写死。
