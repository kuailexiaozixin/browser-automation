# 搭环境阶段：工具选型与被测服务（lifecycle ③）

> 爬虫生命周期：①分析 → ②定规则 → ③搭环境 → ④抓取 → ⑤提取 → （全程⑥保障） → ⑦验证交付。本篇是第 ③ 步。

## 判据（why，工具无关）

"搭环境"回答的是**这个抓取任务每个阶段该用哪件工具、被测服务怎么起、会话怎么备**。判据是"按阶段选工具，不迷信单一工具"。

**阶段 → 工具角色的通用映射**：
- **环境检测 / 被测服务**：检测浏览器与工具可用性；本地被测站点需要一条命令启停。
- **探索与渲染**：交互式看页面、拿快照、跑真实浏览器 JS、复用登录态——命令式 CLI 与浏览器库各有所长。
- **批量与录制**：多 URL 批量出图/出 PDF、抓网络流量——需要能编排与留存的能力。
- **数据加工**：请求 diff 找参数、行数据规范化、字段审计——抓完后的加工。
- **受限能力**：按类型过滤请求、看调用栈、性能审计——命令式 CLI 往往缺，由 MCP 工具补位。

**选型判据**：
- **一条命令能搞定的，别写脚本**（CLI 优先）；
- **需要启动期配置 / 多上下文 / 循环断言的，写库脚本**（Playwright 库，见 `Web自动化测试/runner/playwright-library-gaps.md`）；
- **CLI 确实没有的能力，用 MCP 工具补位**，不硬凑；
- **会话与登录态**：登录后导出存储状态，下次导入跳过重复登录（见 `Web自动化测试/core/auth-reuse.md`）；多个命名会话各带身份。

## 工具做法（how，七件套命令形态）

工具均在本技能边界内（七件套 + 自带工具箱），工具箱统一经 `python scripts/run.py <工具名>` 调用。

| 阶段 | 工具 | 典型用法 |
|---|---|---|
| 环境检测 | `detect` | `python scripts/run.py detect`（任务开始前确认工具与浏览器） |
| 被测服务生命周期 | `with-server` | `python scripts/run.py with-server --server "<启动命令>" --port <端口> -- <抓取命令>`（启服务→探活→执行→清理） |
| 探索/渲染/取数 | `playwright-cli` | `goto` / `snapshot` / `eval` / `screenshot` / `pdf` / `state-save` / `state-load` |
| 结构化/批量脚本 | Playwright 库（Node） | `chromium.launch` / `newContext` / `locator.allTextContents` / `page.evaluate` |
| 批量静态抓取 | `crawler` | `python scripts/run.py crawler crawl --seed <url> --out <目录>`（零依赖引擎，见 ④） |
| 网络流量对照 | `har-diff` | `python scripts/run.py har-diff <A.json> <B.json>`（两次录制 diff 找参数） |
| 行数据规范化 | `table-extract` | `python scripts/run.py table-extract --input <rows.json> --out <前缀>` |
| 站点手册骨架 | `site-forge` / `site-note` | `python scripts/run.py site-forge --session <s> --domain <域名> --from-requests <清单>` |
| 资产反向审计 | `generate-manifest` / `audit-selectors` / `check-coverage` / `analyze-failures` | 见 `scripts/audit/README.md` |

**会话准备**：
```
playwright-cli -s=<session> goto <登录页>        # 登录一次
playwright-cli -s=<session> state-save <状态文件>
playwright-cli -s=<other> state-load <状态文件>  # 另一会话复用登录态
```

**能力对照（CLI 缺、谁来补）**：按资源类型过滤请求 / initiator 调用栈 / 快照树 / 性能审计 → chrome-devtools-mcp；启动期配置（地理/权限/语言）/ 多上下文隔离 / 时钟 mock / V8 覆盖 / 自定义选择器 → Playwright 库脚本。

**补位：chrome-devtools-mcp**：`list_network_requests` / `get_network_request` / `take_snapshot` / `lighthouse_audit`；`pageId` 现读、不写死。

## 来源标注

判据 = 工具链按阶段分工的通用工程方法（阶段选工具、CLI 优先、脚本补编程能力、MCP 补协议能力、会话复用），工具无关；命令 = 取自各工具实时命令面，参数以实时 `--help` 为准；补位工具名与参数取自其工具面。
