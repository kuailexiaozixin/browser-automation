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

**为什么"DOM 不变"时要看网络层**：不少动作（点击、提交、后台轮询）不改变可见 DOM 却确实发出了请求。盯页面判断"发生了吗/成功了吗"会漏掉这些——请求列表与状态码（如 404 表示资源没找到）才是"是否发生与结果"的真相源。网络层与 DOM 互补，各看各的。

**为什么 mock 的响应要"贴合真实契约"、且用完必须移除**：mock 的价值在"稳定构造场景"，但构造出来的响应若与真实接口契约对不上（字段缺失/类型错），测试通过的只是"对 mock 的正确"，上线就崩（"mock 通过、线上崩"）。所以 mock 要仿真实契约并定期用真服务回归；而 mock 规则是全局拦截，用完不移除会污染后续所有同 URL 请求，移除本身是 mock 正确性的一部分。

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

**验证墙与访问升级策略（自动化直连的失败形态）**：以微信公众号文章为例，静态直连（HTTP GET）与验证页重定向是同一件事的两面：请求方不是真实浏览器（无 JS 执行、无真实指纹、无正常 cookie 链路），服务端返回"环境异常，完成验证后即可继续访问"的验证墙（`/mp/wappoc_appmsgcaptcha`），而不是正文。判据：
- **先判墙再换路**：响应重定向到验证路径或正文以"环境异常"开头时，判"自动化直连被识别"，立即停止对同一目标反复直连试探——重复试探只会把当前出口/IP 坐实为自动化流量、加重封禁；继续换参数硬试没有意义（指纹面问题不是参数能解的）。
- **升级路径按成本递增**：静态直连 → 真实浏览器会话（七件套，带真实页面环境，回到正文前先核对验证墙是否消失）→ 借用户身份的中继通道（复用日常浏览器登录态与指纹）→ 出口代理换面（换 IP 出口再试）。每一级都以"验证墙消失且正文可读"为通过判据，不以"请求成功返回 200"为准——验证墙本身就是 HTTP 200 返回的。
- **连接通道不可用时先修通道、不要新起实例**：扩展桥未装或远程调试未开启时，正确动作是补齐通道前提（装扩展 / 开远程调试开关），不是另起干净实例硬上——干净实例丢掉登录态与真实指纹，恰是被验证墙识别的形态。用 `DevToolsActivePort` 拼 `ws://` 端点走 CDP 回退，前提同样是该开关已开。通道选型上扩展模式是主通道：CDP 的远程调试开关无法持久维持、会被频繁要求重开，无人值守任务中途等人工点同意即断连（见 `浏览器自动化操作/governance/browser-lifecycle-discipline.md` 判据节），不要把连贯性押在 CDP 上。
- **代理换面与验证墙的关系**：换住宅出口能绕过"IP 被标记"的拦截，但绕不过"指纹被标记"的验证墙；两者同时存在时先换出口、再不行就停（见爬虫 `06-resilience.md` 六、反爬 `reverse-rigor.md` 分层处置）。持续被墙时记下失败形态（墙类型、触发条件）写进证据包，而不是继续试探。

**命令参数来源**：`requests` / `request` / `response-headers` / `console` / `route` / `route-list` / `unroute` / `reload` / `network-state-set` 及参数以 playwright-cli 命令面及 `--help` 为准；补位工具以 chrome-devtools-mcp 工具面为准。

### 高级命令

工具：Playwright（Test runner/core 的 `page.route` / `context.route`）与 playwright-cli（七件套之一）。命令 API 以所用版本/实时帮助为准。

**1）改请求头/体**：`page.route('**/api/**', route => route.continue({ headers, postData }))`。

**2）改响应**：`route.fulfill({ status, json/body, contentType })`；playwright-cli 对应 `route <pattern> --status ... --body ... --content-type ...`。

**3）GraphQL 按操作名**：在路由回调里解析 `route.request().postDataJSON().operationName`，按名字 fulfill 不同响应。

**GraphQL 观察与回放判据（自动化取证侧）**：
- **先认操作名、再谈字段**：GraphQL 端点 URL 常年不变，真实区分度在请求体：`operationName` + `variables` + 查询体。观察时先按操作名聚类（同名操作多实例、变量各异），再看单个操作的字段与变量——按 URL 聚类等于把所有 GraphQL 流量看成一个黑团，定位不到具体业务动作。
- **APQ（Automatic Persisted Queries）哈希回放两步**：启用 APQ 的客户端首发只带 `extensions.persistedQuery.{version, sha256Hash}` 不带查询体，服务端未命中才回 `PersistedQueryNotFound`，客户端再发全量查询注册、之后只发哈希。回放时直接重放哈希请求必然失败（服务端无此哈希就报错），必须两步：先发全量注册、再发哈希取数据；抓包里看到"只有哈希的请求"不能直接当离线用例，必须先注册。
- **introspection 关闭时的结构恢复**：生产环境常关内省（`__schema`/`__type` 被拒），此时不要硬试内省变形——改走流量回收：从真实页面流量里汇总出现过的字段与操作、按操作名建字典，配合字段建议错误（`Did you mean...?`）逐步补全结构。结构字典只记流量实见过的字段，不外推未见字段。
- **批量与别名放大形态**：单个 HTTP 请求里塞数组多操作（batching）或同字段别名重复（aliasing）是放大读量的典型形态；观察到这类形态先区分"客户端正常合并请求（一次多查）"与"异常放大（别名成百上千次重复同字段）"——前者是正常应用行为，后者多为滥用扫描。定位用例时按操作名拆开统计次数与字段数，不要按 HTTP 请求数估量。

**4）HAR 录制/回放**：Test runner 用 `context.routeFromHAR('<file>')` 录制/回放；回放可用 `update`/`notFound` 策略处理未命中。

**5）节流/离线**：config 或 context 设离线；playwright-cli 用 `network-state-set offline/online`，chrome-devtools-mcp 用 `emulate.networkConditions`。

**补位：chrome-devtools-mcp（结构化请求与节流）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` / `reqid` 现读不写死。它提供 `list_network_requests`（可按资源类型过滤）、`get_network_request`（请求/响应详情，可落盘）、`emulate`（networkConditions 取 Offline/Slow 3G/Fast 3G 等、cpuThrottlingRate），适合即时查看与模拟，不必写用例。


**页面状态检索（1.56+，1.65.2 实测）**：`page.requests()` 返回本页发出的网络请求列表（对象数组）、`page.consoleMessages()` 返回控制台消息、`page.pageErrors()` 返回未捕获页面错误，三者均为 Promise 须 `await`；断言 POST 是否发出、控制台零错误这类检查优先用它们，不必先挂监听器。过滤语义：consoleMessages/pageErrors 默认只回最近一次导航之后的部分（全量传参形态以实时类型/帮助为准）。


## 来源标注

判据 = 网络层判定、概览/详情/响应头分层、mock 与断网用途、请求边界改写、GraphQL 按操作 mock、HAR 回放、节流与离线区分、mock 准确性验证、DNS rebinding 防护——均为 HTTP 与浏览器网络栈通用原理，工具无关；命令 = 取自 playwright-cli 命令面与 Playwright route/HAR API；请求/响应体落盘、按资源类型过滤、带堆栈控制台、结构化节流的补位工具取自 chrome-devtools-mcp 工具面，参数以实时帮助 / 工具面为准。
