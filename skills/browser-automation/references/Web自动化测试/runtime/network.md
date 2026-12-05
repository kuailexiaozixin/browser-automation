# 网络请求与高级网络（requests / route / console / HAR / GraphQL / 节流）

## 判据（why，工具无关）

### 基础：看请求、看控制台、做 mock

- **DOM 不变时看网络层**：有些动作（点击、提交、后台刷新）不改变页面可见内容，但确实发出了请求。判断是否发生、成功与否，要看请求列表与状态码（例如一个 `404` 说明资源没找到），而非盯着页面。
- **概览、详情、响应头分三层看**：先用请求列表拿到 URL/方法/状态；再按序号看单条请求的头部、类型、耗时；必要时看响应头。逐层缩小范围。
- **请求 mock 用于稳定复现/离线测试**：把匹配某 URL 模式的请求替换为指定状态码与响应体，可以稳定构造成功/失败场景；用完必须**移除规则**，避免污染后续请求。mock 生效的判据是"同一 URL 在 mock 前后状态码变化"。
- **整体断网测降级**：把网络切到 offline 可观察站点的离线提示/缓存行为，测完恢复 online。
- **控制台单独看**：JS 报错、资源加载失败会出现在 console，与请求列表互补。

### 高级：改写 / GraphQL / HAR / 节流

- **在边界改写**：请求改写（改 header / 改 body / 改响应）应发生在网络边界，用路由拦截统一处理，而不是散落在用例里。
- **GraphQL 按操作名 mock**：GraphQL 请求 URL 常相同、靠 body 里的 operationName 区分；mock 要按操作名/查询体匹配，不能只按 URL。
- **条件 mock**：按请求体内容、第几次请求、延迟来 mock，可构造"按状态变化"的多次响应序列。
- **HAR 用于录制回放**：把真实流量录成 HAR 再回放，适合稳定的端到端复现；回放要能处理未命中的请求（fallback 到真实网络或失败）。
- **节流与离线分开测**：慢网（Slow 3G）与完全离线是不同降级路径；节流用于看超时/加载态，离线用于看错误恢复。
- **mock 要验证准确性**：mock 的响应必须贴合真实契约；定期用真实服务回归，避免"mock 通过、线上崩"。

## 工具做法（how，七件套命令形态）

### 基础命令

工具：playwright-cli（七件套之一）。

**1）请求列表**：

```
playwright-cli -s=<session> requests
playwright-cli -s=<session> requests --filter api/data
```

列表给出方法、URL、状态码；`--filter` 按子串过滤；静态资源默认不显示，`--static` 可查看。

**2）单条详情与响应头**：

```
playwright-cli -s=<session> request 2
playwright-cli -s=<session> response-headers 2
```

按序号查看单条请求的状态、耗时、类型、mimeType 与请求头，以及响应头。

**3）控制台**：

```
playwright-cli -s=<session> console
```

列出 console 的 error / warning 等消息。

**4）请求 mock 及验证**：

```
playwright-cli -s=<session> route "**/api/data*" --status 200 --body "{\"ok\":true}" --content-type application/json
playwright-cli -s=<session> route-list
playwright-cli -s=<session> reload
playwright-cli -s=<session> requests --filter api/data
playwright-cli -s=<session> unroute "**/api/data*"
```

`route` 添加规则，`route-list` 查看现有规则，reload 后同一 URL 会同时出现 mock 前后两条记录（状态码变化即 mock 生效的证据），`unroute` 移除规则。

**5）整体断网/恢复**：

```
playwright-cli -s=<session> network-state-set offline
playwright-cli -s=<session> network-state-set online
```

**补位：chrome-devtools-mcp（需要按资源类型过滤、请求/响应体落盘、带堆栈的控制台时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` / `reqid` / `msgid` 取自实时页面列表与对应列表，不写死。

- `list_network_requests { pageId, resourceTypes?, pageSize?, pageIdx?, includePreservedRequests? }`：按资源类型过滤请求列表并分页。
- `get_network_request { pageId, reqid, requestFilePath?, responseFilePath? }`：单条请求详情，并可把请求体 / 响应体落盘到文件——适合请求体过大、内联不便阅读的场景。
- `list_console_messages { pageId, types?, pageSize?, pageIdx?, includeStackTraces? }`：按类型过滤控制台消息、可带堆栈；`types` 的取值以工具面为准（如 `error` / `warn` / `log`，用 `warn` 而非 `warning`）。
- `get_console_message { pageId, msgid }`：单条控制台消息的完整参数与堆栈，定位报错来源行号。

这些是 playwright-cli 的请求 / 控制台命令不具备的"落盘、按类型过滤、带堆栈"能力，按需补位。

**安全边界：请求守卫之后还有二次解析（DNS rebinding）**：对 URL 做安全检查时，检查端解析域名得到的是公网地址，但浏览器真正建立连接时会**再次解析**同一个域名；遇到DNS 重绑，第二次可能拿到私网或云元数据地址，从而在"检查通过"之后连到不该连的地方。判据：
- 只拦请求 URL 不够——拦截发生在检查端的解析结果上，浏览器连接时的解析是第二次、独立的一次；
- 若系统允许访问内网/云元数据等敏感地址，要把"域名解析"从浏览器手里拿出来：让浏览器把主机名交给一个本地回环代理，由该代理只解析一次并只连接已核验证的地址；
- 敏感地址（私网段、云元数据端点）默认拒绝，显式开启才放行；被拒绝的解析要 fail closed，不能超时后放行。

工具层面的出边界如实说明：完整的本地 SOCKS5 固定解析代理属于产品级基础设施，本技能不提供；能用的是上面"检查 URL + 明确拒绝敏感地址 + 不假设检查=连接"的判据。

**命令参数来源**：`requests` / `request` / `response-headers` / `console` / `route` / `route-list` / `unroute` / `reload` / `network-state-set` 及参数以 playwright-cli 命令面及 `--help` 为准；补位工具以 chrome-devtools-mcp 工具面为准。

### 高级命令

工具：Playwright（Test runner/core 的 `page.route` / `context.route`）与 playwright-cli（七件套之一）。命令 API 以所用版本/实时帮助为准。

**1）改请求头/体**：`page.route('**/api/**', route => route.continue({ headers, postData }))`。

**2）改响应**：`route.fulfill({ status, json/body, contentType })`；playwright-cli 对应 `route <pattern> --status ... --body ... --content-type ...`。

**3）GraphQL 按操作名**：在路由回调里解析 `route.request().postDataJSON().operationName`，按名字 fulfill 不同响应。

**4）HAR 录制/回放**：Test runner 用 `context.routeFromHAR('<file>')` 录制/回放；回放可用 `update`/`notFound` 策略处理未命中。

**5）节流/离线**：config 或 context 设离线；playwright-cli 用 `network-state-set offline/online`，chrome-devtools-mcp 用 `emulate.networkConditions`。

**补位：chrome-devtools-mcp（结构化请求与节流）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` / `reqid` 现读不写死。它提供 `list_network_requests`（可按资源类型过滤）、`get_network_request`（请求/响应详情，可落盘）、`emulate`（networkConditions 取 Offline/Slow 3G/Fast 3G 等、cpuThrottlingRate），适合即时查看与模拟，不必写用例。


**页面状态检索（1.56+，1.65.2 实测）**：`page.requests()` 返回本页发出的网络请求列表（对象数组）、`page.consoleMessages()` 返回控制台消息、`page.pageErrors()` 返回未捕获页面错误，三者均为 Promise 须 `await`；断言 POST 是否发出、控制台零错误这类检查优先用它们，不必先挂监听器。过滤语义：consoleMessages/pageErrors 默认只回最近一次导航之后的部分（全量传参形态以实时类型/帮助为准）。


## 来源标注

判据 = 网络层判定、概览/详情/响应头分层、mock 与断网用途、请求边界改写、GraphQL 按操作 mock、HAR 回放、节流与离线区分、mock 准确性验证、DNS rebinding 防护——均为 HTTP 与浏览器网络栈通用原理，工具无关；命令 = 取自 playwright-cli 命令面与 Playwright route/HAR API；请求/响应体落盘、按资源类型过滤、带堆栈控制台、结构化节流的补位工具取自 chrome-devtools-mcp 工具面，参数以实时帮助 / 工具面为准。
