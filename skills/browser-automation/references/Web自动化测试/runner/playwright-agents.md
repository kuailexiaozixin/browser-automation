# Playwright Agents（planner / generator / healer，经 `run-test-mcp-server` 驱动 Test runner）

## 判据（why，工具无关）

**Agents 不替代 Test runner，是 Test runner 的上游作者与维护者**：Test runner 仍是被测代码的唯一执行者（fixture/断言/重试/报告/trace 全归它）；Agents 只是 LLM 角色定义，借 `run-test-mcp-server` 的 MCP 工具操作浏览器、读写计划与代码、跑测试与修失败。分工判据：

- **可独立、串行、链式三种用法**：只需计划用 planner；已有计划只需代码用 generator；已有失败用例用 healer。串行 `planner → generator → healer` 产出并维护覆盖。
- **非确定性是固有属性**：质量取决于提示词清晰度、范围与上下文；禁止“一句话生成完美套件”的预期。人工把关两个点：**测什么**（计划评审）与**断言是否被弱化**（healer 补丁评审）。
- **浏览器路径与 extension 互斥**：Agents 经 config 的 project 启动浏览器（channel/device 由 config 定），**不复用日常浏览器登录态**；需 Edge 登录态的探索/验证任务改走 playwright-cli/mcp 的 extension 模式，不要指望 Agents 带 `--extension`。
- **种子先行**：`seed.spec.ts` 是全局 setup/fixture/hooks 的基线，planner 运行它并以之为生成范例；无种子则 planner 创建默认种子，质量不可控。
- **定义随版本刷新**：每次升级 Playwright 都重新 `init-agents`，以取最新工具与指令；手改定义会被覆盖。

**为什么 Agents 是 runner 的上游而不是替代**：被测代码只能由 Test runner 执行（fixture/断言/重试/报告/trace 是 runner 的领域），Agents 的角色是"写和修这套代码的人"。把 LLM 当 runner 等于让它在运行时决定"什么算过"，断言语义就脱离了代码、无法回归；让 LLM 当上游作者（出计划、写 spec、修失败），最终仍由 runner 以确定性规则裁决，质量才有可审计的落点。分工判据一句话：**LLM 产出的东西要能被 runner 重新执行并复现，而不是 LLM 自己说了算**。

**为什么人工把关钉在"测什么"和"断言是否被弱化"两个点**：非确定性意味着 LLM 会在两个方向出错——漏测（计划没覆盖到关键场景）与弱化（把断言改松以让测试通过）。前者在计划评审拦住（测的范围对不对），后者在 healer 补丁评审拦住（有没有把 `expect` 改弱、用 `skipped` 掩盖真失败）。这两点是 LLM 非确定性最容易"悄悄降级"的地方，且都发生在"代码看起来通过了"的时刻，不评审就会把弱化当成修复收进主干。

**为什么"浏览器路径与 extension 互斥"、需登录态就改走 playwright-cli**：Agents 经 config 的 project 自启浏览器（channel/device 由 config 定），这条路径**不复用日常浏览器登录态**；硬让它带 `--extension` 等于把两条互斥的浏览器启动路径拧在一起，既拿不到真实登录态也破坏了 runner 的确定性。需要 Edge 登录态的探索/验证任务，改走 playwright-cli / mcp 的 extension 模式——判据是"要登录态就换通道，不在 Agents 通道上凑"。

**为什么"种子先行"与"定义随版本刷新"是质量的地基**：`seed.spec.ts` 是全局 setup/fixture/hooks 的基线，planner 以它为生成范例；没有种子，planner 只能自造默认，质量不可控。每次升级 Playwright 都要重跑 `init-agents` 取最新工具与指令、手改定义会被覆盖——不刷新就会拿旧工具面生成新代码，工具漂移与代码漂移脱节。

## 工具做法（how，命令形态）

工具：Playwright Test runner（`@playwright/test` ≥ 1.56，含 `init-agents` 与 `run-test-mcp-server` 子命令）。参数以所用版本实时 `--help` 为准，本文不写死 loop 枚举。

**1）初始化（任选其一 loop，在被测仓库根执行）**：

```
npx playwright init-agents --loop=<loop>            # loop 以 --help 枚举为准（如 vscode/claude/codex/opencode 系更新后同理）
npx playwright init-agents --loop=<loop> -c <config> --project <project>  # 指定 config/project 做种子基线
npx playwright init-agents --loop=<loop> --prompts   # 含提示词初始化
```

实测（1.65.2，|loop 落点）：

| loop | Agent 定义 | Test server 入口 |
|---|---|---|
| claude | `.claude/agents/playwright-test-{planner,generator,healer}.md` | `.mcp.json`（`playwright-test` → `npx playwright run-test-mcp-server`） |
| vscode / copilot | `.github/agents/playwright-test-*.agent.md` + `.github/workflows/copilot-setup-steps.yml` | `.vscode/mcp.json`（输出还打印 TODO 提示去仓库设置配 MCP） |
| codex | `.codex/agents/playwright_test_*.toml` | 各 agent 文件内 `[mcp_servers.playwright-test]` |
| opencode | `.opencode/prompts/playwright-test-*.md` | `opencode.json` |
| vscode-legacy | `.github/chatmodes/🎭 *.chatmode.md` | `.vscode/mcp.json` |

附带生成 `specs/README.md`（计划目录说明）。种子文件保持仓库原有 `tests/seed.spec.ts` 形态（`init-agents` 不覆盖既有种子）。

**2）三角色输入/输出与动作序**（定义文件 frontmatter 的 `tools:` 即其工具面，执行前以生成文件为准）：

- **planner**：输入=明确请求 + seed（可选）+ PRD（可选）；先调 `planner_setup_page` 起页探索，再以结构化 `overview/suites/tests/steps(expect 数组)` 调 `planner_save_plan` 落 `specs/*.md`（含场景/步骤/期望/Seed 标注），或 `planner_submit_plan` 提交。
- **generator**：输入=`specs/` 计划；先 `generator_setup_page`，边操作浏览器（`browser_*`）边实证选择器与断言，经 `generator_read_log` 取执行日志后 `generator_write_test` 写 `tests/*.spec.ts`（头注 `// spec:`、`// seed:`）。
- **healer**：输入=失败用例名；`test_run` 跑套件 → `test_debug` 复现 → 读快照/报错定位 → 改 locator/等待/数据 → 重跑至过或护栏停。可用 `browser_generate_locator` 现场生成等价定位器。宽容输出：判定功能真坏时给出 skipped（`test.fixme` 一行记现象）而非强行改绿。

**3）`run-test-mcp-server` 专属工具面（与通用 `browser_*` 之外共 9 个，92 工具握手实测）**：

```
planner_save_plan, planner_setup_page, planner_submit_plan
generator_setup_page, generator_read_log, generator_write_test
test_list, test_run, test_debug
```

其余 `browser_*`（导航/快照/交互/网络/截图/存储状态等）与 playwright-mcp 同名同形，不在本篇复刻，见 `references/toolbox.md` 的 playwright-mcp 节。服务端启动：`npx playwright run-test-mcp-server [-c <config>] [--headless]`（默认 headed；SSE 需 `--host/--port`）。

**4）config 约束**：`playwright.config.*` 必须是合法 TS/JS（JSON 误写进 `.ts` 会在 init/运行时报 `Missing semicolon` 解析错——先过 `npx playwright test --list` 再 init）；seed 所在 project 须可被 `-c/--project` 定位，否则 planner 报 seed 未找到。

**5）与手工生成流的分工**：playwright-cli 的 `test-generation.md`（`--debug=cli` + attach 交互生成）仍是无 loop 工具/需 extension 登录态时的生成路径；Agents 路径要求被测仓库已落地 config+seed 且有可用 loop 宿主。两路产物同为 `tests/*.spec.ts`，合并评审标准一致（禁 `.first()/.nth()` 掩盖歧义、禁固定等待、禁 `force` 点击、负断言须在前置状态之后）。

## 来源标注

判据 = Agents 与 runner 分工、非确定性边界、种子基线、定义刷新，工具无关；命令与落点 = 取自 Playwright 官方 test-agents 文档与 1.56 发布说明，并经本机 `@playwright/test 1.65.2` 实测（`init-agents --help` 五 loop 落点、`run-test-mcp-server` 92 工具握手、Edge 通道跑通 seed 用例）校正；参数以实时 `--help` 与生成定义文件为准。
