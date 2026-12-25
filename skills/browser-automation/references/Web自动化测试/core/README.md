# 测试基础（core 子域索引）

| 文档 | 何时读 |
|---|---|
| [locator-and-waiting.md](locator-and-waiting.md) | 选定位器策略、web-first 等待、读回事实比对时 |
| [text-extraction.md](text-extraction.md) | 定位到元素后取文本：textContent/innerText 取舍、批量、筛选后取、evaluate 兜底 |
| [assertions-and-waiting.md](assertions-and-waiting.md) | Web-First 断言、通用断言、软断言、等待策略、轮询、自定义匹配器、自写 waitFor 的同步求值陷阱 |
| [fixtures-and-hooks.md](fixtures-and-hooks.md) | 夹具与钩子：生命周期管理、认证、数据库夹具 |
| [configuration.md](configuration.md) | 配置 testDir/use/projects/webServer/retries/workers/reporter/timeout |
| [annotations.md](annotations.md) | 测试注解：skip/fixme/fail/slow/steps/custom |
| [test-tags.md](test-tags.md) | 测试标签：@smoke/@regression/@critical 等，--grep 过滤 |
| [test-data.md](test-data.md) | 测试数据：fixture 隔离、数据工厂、Faker、事务回滚 |
| [test-suite-structure.md](test-suite-structure.md) | 测试工程结构：目录、命名、POM、多项目、globalSetup |
| [page-object-model.md](page-object-model.md) | 页面对象模型（POM）：封装交互逻辑 |
| [global-setup.md](global-setup.md) | 全局设置与清理：globalSetup/globalTeardown、setup projects、worker 隔离 |
| [projects-dependencies.md](projects-dependencies.md) | 项目与依赖：多项目配置、依赖串联、setup project、共享配置 |
| [flaky-triage.md](flaky-triage.md) | 测试时好时坏、排查决策树、最小自包含复现、调试证据链、宿主壳桥接偶发时 |
| [test-strategy.md](test-strategy.md) | 选择测试类型、判断该不该 mock、静态直读分流时 |
| [api-testing.md](api-testing.md) | 直接调接口做自动化测试：状态码/契约/鉴权/CRUD、与 E2E 的分工、三种发请求路径 |
| [auth-reuse.md](auth-reuse.md) | 登录态跨运行复用、UI/API/存储状态取舍时 |

## 来源标注

- 来源 = 本文件是域导航索引，列出域内篇目与路由；篇目内容判据见各篇自身「来源标注」节。
