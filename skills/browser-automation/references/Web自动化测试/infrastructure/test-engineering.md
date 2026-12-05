# 测试工程结构（config / fixtures / POM / 标签 / 注解 / setup）

## 判据（why，工具无关）

一套可长期维护的测试，靠的是清晰的结构约定而非用例数量：

- **config 是单一事实源**：超时、baseURL、项目、reporter、webServer 集中在配置里，避免每个用例各写一套。
- **fixture 管资源生命周期**：需要"测试前建、测试后拆"的资源（登录态、数据库连接、API client、测试用户）放 fixture，保证 teardown 一定发生；fixture 要小而可组合，别做成单体。
- **POM 管页面交互**：当某页面/组件有 5+ 交互、且被 3+ 用例文件用到时，才抽成页面对象；页面对象只放"意图性方法"（如 `signIn`），不放资源生命周期（那是 fixture 的活）。
- **helper 管无状态工具**：生成测试数据、格式化、拼 URL 这类无副作用函数放 helper；有副作用要清理的，改放 fixture。
- **别过度抽象**：只有真实重复（3+ 处）或复杂（5+ 交互）才抽象；简单操作直接写更清楚。
- **标签用于筛选**：@smoke/@critical/@slow 之类标签，让 CI 能按优先级/场景挑跑（PR 跑快集、nightly 跑全集）。
- **注解表达意图**：skip（暂时不跑）、fixme（已知问题待修）、fail（预期失败）语义不同，别混用；慢测试单独标超时。

## 工具做法（how）

工具：Playwright Test runner（七件套之一）。API 与参数以所用版本为准。

**1）config 骨架**：`defineConfig({ testDir, timeout, retries, reporter, use:{baseURL}, projects:[...] })`。

**2）自定义 fixture**：`test.extend({ <name>: async ({ page }, use) => { /* setup */ await use(value); /* teardown */ } })`；作用域 `test`（默认）或 `worker`。

**3）POM**：页面类集中 locator 与业务方法，用例只调用方法、不散落选择器；配合 fixture 注入页面对象。

**4）标签筛选**：给用例加 `@tag`，用 `npx playwright test --grep "@smoke"` / `--grep-invert` 挑跑或排除。

**5）注解**：`test.skip()` / `test.fixme()` / `test.fail()`，`test.step()` 组织步骤。

**6）setup project / globalSetup**：一次性的环境准备（起服务、登录、迁移）放 setup project 或 globalSetup；能用 worker fixture 隔离的优先用 fixture。

**补位：chrome-devtools-mcp（结构之外的即时检查）**

结构化的断言之外的临时探查，cdm 可补：`evaluate_script` 即时读页面状态、`get_css_styles` 看某元素计算样式、`handle_dialog` 处理对话框——`pageId`/`uid` 现读不写死。它不替代用例，只是"写用例之前先看清楚"的补充。

**脚手架**：`scripts/run.py pw-scaffold` 可生成 config / POM / 用例 / CI 骨架，作为上述结构的起点（生成后可按需扩展 fixtures/tags/setup）。

## 来源标注

判据 = 测试套件的工程结构原则（config 单一事实源、fixture 生命周期、POM 阈值、helper 无状态、标签筛选、注解语义），工具无关；命令 = 取自 Playwright Test runner 的命令面与 API，参数以实时 `--help` / 所用版本为准；cdm 补位取自其工具面。