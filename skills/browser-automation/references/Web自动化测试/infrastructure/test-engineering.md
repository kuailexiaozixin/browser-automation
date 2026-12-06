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

**为什么分工按"资源归谁管"划、不按"写起来顺手"划**：四件套的边界不是代码美学，是失败时改哪里。config 里只有的配置改错时，症状是"全集慢/全集错向"，和用例无关——单一事实源让这种故障一眼定位到一处；fixture 管的是有始有终的资源，teardown 不发生的资源泄漏（没退的浏览器、没删的用户）会污染后续所有用例，归 fixture 才有地方兜底；POM 只放意图方法，页面改版时改动收敛在一处，用例文件不动；helper 无状态，写坏了只影响调用点。反过来，把登录态塞进 helper、把超时散落在用例里、把选择器写进每个用例，故障就会在用例层反复出现、却找不到该改的源头——结构分工的全部价值，是让每次失败都有唯一的归属层。

**为什么抽象设阈值（3 处重复/5 个交互）、不一上来就抽象**：没有阈值的抽象会先于变化发生，条件往往是猜的——第 2 次重复就抽，抽出来的接口等到第 3、4 次发现形状不对，改接口的成本比直接复制还高。阈值的作用是让抽象发生在"重复已被证实、形状已被三例钉住"之后：此时抽出来的方法有真实调用面兜底，改版时可验证。过早抽象的代价是维护一个不存在的共性；过晚抽象的代价是重复修改。阈值把第一种代价压到可接受、把第二种推迟到可证明，3 处与 5 个交互就是这条线的经验落点。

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