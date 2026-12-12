# Web自动化测试（references 域索引）

本域收录 Web 自动化测试的判据与做法，按八个职能子域组织。先判需求属于哪一类，再进对应子域取文档；只有 subskills 无法覆盖时才读这里。每个子域有自己的 README（文档清单 + 何时读哪篇），命令形态以工具实时帮助为准。

## 场景内工作流主线（测试生命周期，按此推进）

八个子域是"按职能取用"的横切视角；真正做事时按测试生命周期推进，每一步到对应子域取篇，前一步的产出是后一步的输入：

1. **定策略**：测什么类型、哪些用 mock、边界在哪——[core/test-strategy.md](core/test-strategy.md)、[core/test-tags.md](core/test-tags.md)。
2. **写测试**：定位与等待 [core/locator-and-waiting.md](core/locator-and-waiting.md)、断言 [core/assertions-and-waiting.md](core/assertions-and-waiting.md)、登录态 [core/auth-reuse.md](core/auth-reuse.md)、数据 [core/test-data.md](core/test-data.md)、架构 [core/test-suite-structure.md](core/test-suite-structure.md)；用库/框架/ Agents 写见 [runner/](runner/README.md)。
3. **专项与运行时**：按质量维度（a11y / 视觉 / 安全 / 移动 / 多用户 / 表单i18n）取 [quality/](quality/README.md)，按页面运行时特性（WS / SW / 时钟 / 网络）取 [runtime/](runtime/README.md)，具体框架取 [frameworks/](frameworks/README.md)。
4. **跑与诊断**：执行见 [runner/playwright-test-runner.md](runner/playwright-test-runner.md)；失败排查先复现再看证据 [evidence/debugging-and-repro.md](evidence/debugging-and-repro.md)、不稳定按成因分型 [core/flaky-triage.md](core/flaky-triage.md)。棘手 Bug / 性能回退统一转母 SKILL 第 5 步「纪律化诊断回路」，本域只提供浏览器侧证据手段。
5. **验证门禁**：改后按 [verification/modern-web-verification.md](verification/modern-web-verification.md)、[verification/qa-signoff-loop.md](verification/qa-signoff-loop.md) 过门禁，覆盖度按 [verification/coverage-rubric.md](verification/coverage-rubric.md) 分级。
6. **工程化与交付**：并行分片 [infrastructure/parallel-and-sharding.md](infrastructure/parallel-and-sharding.md)、报告轨迹 [infrastructure/reporting-and-trace.md](infrastructure/reporting-and-trace.md)、覆盖率 [infrastructure/test-coverage.md](infrastructure/test-coverage.md)；录制证据规范见 [evidence/recording-evidence.md](evidence/recording-evidence.md)。

**跨场景协同**：需要留可复核证据的验收 / 复现 / 回归，走母 SKILL 第 5 步「确定性 E2E 取证闭环」（本域文档提供断言、门禁、报告判据）。

## 子域导航（按职能取用）

| 子域 | 何时进 | 覆盖 |
|---|---|---|
| [core/](core/README.md) | 写测试的基础能力 | 定位/等待/断言/flaky/策略/登录态/配置/fixture/注解/标签/data/POM/项目依赖/setup/API 测试 |
| [runner/](runner/README.md) | 用 Playwright 库或 Test runner 写结构化测试 | core 脚本 / Test runner / 库补位 / Aria 快照 / Agents |
| [infrastructure/](infrastructure/README.md) | 本地可实跑的测试工程能力 | 分片/报告/覆盖率/性能/工程结构（5 篇；本技能不执行 CI） |
| [runtime/](runtime/README.md) | 页面涉及运行时/协议特性 | 实时通信/SW·PWA/时钟/网络 |
| [quality/](quality/README.md) | 从某个质量维度验证 | a11y/视觉/安全/移动/多用户/表单i18n/浏览器 API |
| [evidence/](evidence/README.md) | 失败排查、复现、录制证据 | 调试复现/录制证据 |
| [verification/](verification/README.md) | 改后验证门禁、覆盖度、WebMCP | 前端改动验证/QA signoff/覆盖度契约/WebMCP |
| [frameworks/](frameworks/README.md) | 针对具体前端框架的测试 | React / Vue / Angular（框架特有操作，按项目上下文取用） |

## 逐篇速查（subskills 无法覆盖时按需求定位）

**core（基础）**：[locator-and-waiting](core/locator-and-waiting.md) 定位与等待 · [assertions-and-waiting](core/assertions-and-waiting.md) web-first/通用/软断言 · [flaky-triage](core/flaky-triage.md) 不稳定排查 · [test-strategy](core/test-strategy.md) 类型选择与 mock 边界 · [auth-reuse](core/auth-reuse.md) 登录态复用 · [api-testing](core/api-testing.md) 直接测接口 · [configuration](core/configuration.md) 配置 · [fixtures-and-hooks](core/fixtures-and-hooks.md) fixture 与钩子 · [global-setup](core/global-setup.md) 全局设置 · [annotations](core/annotations.md) 注解 · [test-tags](core/test-tags.md) 标签 · [test-data](core/test-data.md) 测试数据 · [page-object-model](core/page-object-model.md) POM · [projects-dependencies](core/projects-dependencies.md) 项目与依赖 · [test-suite-structure](core/test-suite-structure.md) 测试架构 · [text-extraction](core/text-extraction.md) 元素文本提取

**runner（脚本与框架）**：[playwright-core-scripting](runner/playwright-core-scripting.md) 库脚本 · [playwright-test-runner](runner/playwright-test-runner.md) 测试套件 · [playwright-agents](runner/playwright-agents.md) 官方三 Agents 生成与维护 · [playwright-library-gaps](runner/playwright-library-gaps.md) 库补 CLI 缺口 · [aria-snapshots](runner/aria-snapshots.md) 结构指纹断言

**infrastructure（工程能力）**：[parallel-and-sharding](infrastructure/parallel-and-sharding.md) 并行分片 · [reporting-and-trace](infrastructure/reporting-and-trace.md) 报告轨迹 · [test-coverage](infrastructure/test-coverage.md) 代码覆盖率 · [performance](infrastructure/performance.md) 性能优化 · [test-engineering](infrastructure/test-engineering.md) 工程结构

**runtime（运行时特性）**：[realtime-websocket](runtime/realtime-websocket.md) WS/SSE · [pwa-service-worker](runtime/pwa-service-worker.md) SW/PWA · [clock-mocking](runtime/clock-mocking.md) 时钟 · [network](runtime/network.md) 网络与高级网络 · HAR 存档全生命周期见 [../逆向/har-guide.md](../逆向/har-guide.md)（跨域总纲）

**quality（质量维度）**：[accessibility-testing](quality/accessibility-testing.md) 无障碍 · [visual-regression](quality/visual-regression.md) 视觉回归 · [security-testing](quality/security-testing.md) Web 安全 · [mobile-and-emulation](quality/mobile-and-emulation.md) 移动模拟 · [multi-user-and-context](quality/multi-user-and-context.md) 多用户 · [forms-and-i18n](quality/forms-and-i18n.md) 表单/上传/国际化 · [browser-apis](quality/browser-apis.md) 浏览器 API

**evidence / verification**：[debugging-and-repro](evidence/debugging-and-repro.md) 调试复现 · [recording-evidence](evidence/recording-evidence.md) 录制证据 · [modern-web-verification](verification/modern-web-verification.md) 前端改动验证 · [qa-signoff-loop](verification/qa-signoff-loop.md) QA 门禁 · [coverage-rubric](verification/coverage-rubric.md) 覆盖度契约 · [webmcp-tools](verification/webmcp-tools.md) WebMCP

**frameworks（框架专项，目标项目确为该框架时取用）**：[react](frameworks/react.md) React 测 DOM 不测 store · [vue](frameworks/vue.md) Vue `fill`/`check`/`selectOption` 即标准事件 · [angular](frameworks/angular.md) Angular 避开 `_ngcontent`/Material 用 role 定位。框架篇判据仍受 core/quality 通用判据约束，框架特定操作以目标项目为验证上下文（详见 [frameworks/README.md](frameworks/README.md)）。

命令形态以工具实时帮助为准；具体值（端口/选择器/阈值/路径）一律现读、不写死。

## 来源标注

- 来源 = 本文件是域导航索引，列出域内篇目与路由；篇目内容判据见各篇自身「来源标注」节。
