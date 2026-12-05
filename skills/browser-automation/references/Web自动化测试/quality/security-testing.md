# Web 安全基础测试（XSS / CSRF / 认证授权）

## 判据（why，工具无关）

- **安全测试有边界**：自动化能做"基础探针"（表单是否转义、CSRF token 是否存在、越权是否可能被拦截），不能替代专业渗透测试；发现可疑点应上报而非自行深挖。
- **XSS 看执行不看字符串**：注入 `<script>`/`onerror` 等探针后，判据是"脚本是否真的执行"（弹窗/标记出现在 DOM），不是"页面是否原样显示这段文本"（被转义显示是安全的好现象）。
- **CSRF 看 token**：表单/请求是否带 CSRF token、缺 token 是否被拒、token 是否与会话绑定——三件事分别验。
- **认证/授权分开**："没登录能不能访问"（认证）与"登录 A 能不能看 B 的数据"（授权/IDOR）是不同测试。
- **会话过期与并发**：过期会话是否被拒、同一账号多会话是否按预期处理，是常见安全回归点。
- **安全响应头**：CSP、X-Content-Type-Options 等头可通过网络响应校验；CSP 违规可从控制台观察。
- **只在授权范围测试**：这些探针针对自己的系统或有授权的目标，不对第三方站点使用。

## 工具做法（how）

工具：Playwright（Test runner/core）与 playwright-cli（七件套之一）。API 与参数以所用版本/实时帮助为准。

**1）XSS 探针**：在输入框填入探针串并提交，用页面监听 `dialog` 或检查 DOM 是否出现执行标记；同时确认页面文本是被转义显示（安全）。

**2）CSRF token**：用 `requests`/请求列表检查表单是否含隐藏 CSRF 字段、请求头是否带 token；发出缺 token 的请求看是否被拒。

**3）越权**：用账号 A 的会话访问账号 B 的资源标识，断言被拒绝（403/重定向）。

**4）安全头**：从响应头检查 CSP 等；从控制台观察 CSP 违规消息。

**补位：chrome-devtools-mcp（即时观察注入与响应头）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` / `reqid` / `msgid` 现读不写死。它提供 `get_network_request`（看响应头）、`list_console_messages`（看 CSP/错误）、`evaluate_script`（注入探针、读执行标记）、`handle_dialog`（捕获 alert 型 XSS 执行）——作为 Test runner 之外的即时核查手段。

## 来源标注

判据 = Web 安全基础探针的原则（看执行而非原样显示、CSRF token 三验、认证与授权分离、响应头校验、授权范围约束），工具无关；命令 = 取自 Playwright API 与 playwright-cli，参数以所用版本/实时帮助为准；cdm 补位取自其工具面。