# 并行与分片（parallel / sharding）

## 判据（why，工具无关）

并行和分片都是"用更多机器/worker 换更短的套件时长"，但前提是**用例之间真正隔离**：

- **隔离是并行的前提**：每个用例必须自己创建数据、自己清理，绝不依赖或修改共享状态（同一个账号、同一条记录、同一目录）。并行下暴露的 flaky，多半是隔离没做好。
- **worker 级隔离**：多个 worker 碰同一后端时，用 worker 索引派生独立的用户/租户/端口（如 `user-<workerIndex>`），让并发不互相覆盖数据。
- **分片 vs 更多 worker**：分片是把用例集切成多份分给多台 CI 机器；worker 是一台机器内的并发。先加 worker，不够再上分片。
- **不是越多越快**：worker 数超过 CPU 核数、或用例都抢同一个后端/DB 时，反而更慢更不稳。以实际总时长为准，不盲目加。
- **分片报告要合并**：分片各跑各的，报告需用 blob reporter 汇总，否则 HTML 报告是空的。
- **诊断"单独跑过、一起跑挂"**：这是典型的共享状态泄漏或资源竞争，先查隔离再查超时。

## 工具做法（how）

工具：Playwright Test runner（七件套之一）。命令参数以 `test --help` 为准。

**1）控制并发**：

```bash
npx playwright test --workers=4          # 指定 worker 数
npx playwright test --workers=1          # 串行，用于排查隔离问题
```

配置里 `fullyParallel: true` 让文件内用例也并行；`workers` 可按环境设百分比。

**2）分片（CI 多台机器）**：

```bash
npx playwright test --shard=1/3          # 第 1 片，共 3 片
npx playwright test --shard=2/3
npx playwright test --shard=3/3
```

**3）合并分片报告**：各片用 `blob` reporter 产出，再用 `merge-reports` 汇总成 HTML。

**4）worker 级数据隔离**（config/fixture 层）：从 `testInfo.workerIndex` 派生唯一标识，每个 worker 用自己的数据集。

**补位：chrome-devtools-mcp（并发问题的即时诊断）**

cdm 是本技能依赖边界内的 MCP 工具集；`pageId` 取自实时页面列表、不写死。当 Test runner 报告指向某个并发失败时，用 `evaluate_script` 即时读回共享状态（cookie/localStorage/计数器）、`list_console_messages` 看是否有一致的错误模式——作为"先看现象再改隔离"的补充。

## 来源标注

判据 = 并行测试的隔离原则与分片经济学（隔离为前提、worker 级数据、按需扩展、报告合并），工具无关；命令 = 取自 Playwright Test runner 命令面，参数以实时 `--help` 为准；cdm 补位取自其工具面。