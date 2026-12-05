# Playwright Test runner（结构化自动化测试套件）

## 判据（why，工具无关）

playwright-cli 适合"一条命令一个动作"的探索式操作，但要长期维护一套自动化测试，需要测试框架提供的结构化能力——用例组织、fixture、并行与分片、失败重试、报告、轨迹回放、UI 模式。这些能力的价值：

- **用例即代码、可版本管理**：测试写成文件，随项目提交、评审、回归，而不是散落的临时命令。
- **fixture 管生命周期**：每个用例自动得到隔离的 `page` / `context` / `browser`，无需手写启动清理；共享前置（登录、数据）放 fixture，避免复制粘贴。
- **隔离与并行**：每个用例默认独立上下文，互不污染；并行与分片缩短套件总时长。
- **失败可诊断**：失败自动留截图/轨迹/错误上下文，配 `--trace on` / UI 模式可回放定位，而非只看一句报错。
- **按需筛选**：`--grep` 按标题跑子集、`--last-failed` 只跑上次失败的、`--shard` 在 CI 上分片——大套件必备。

与 Playwright 库的区别：库是"自己写脚本控制流程"，Test runner 是"按测试框架的约定组织用例并附带工程能力"。两者共享 Playwright 引擎；要写可长期维护的测试套件就选 Test runner，要写一次性/通用脚本就选库。

## 工具做法（how，命令形态）

工具：Playwright Test runner（`@playwright/test`，七件套之一，版本以第一项检测为准）。命令与参数以其 `test --help` 为准，本文不复刻全部参数。

**1）项目结构**：配置 `playwright.config.*` + 用例目录 `tests/*.spec.*` + 可选 `pages/`（POM）+ 报告/轨迹产物目录。最小用例：

```
import { test, expect } from '@playwright/test';
test('标题正确', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('h1')).toHaveText('期望标题');
});
```

`page` 是框架内置 fixture，每个用例自动获得独立页面。

**2）运行与筛选**：

```
npx playwright test                          # 跑全部用例
npx playwright test --list                   # 只列出用例，不执行
npx playwright test --grep "关键字"           # 按标题过滤
npx playwright test --project=chromium       # 只跑某个 project
npx playwright test --workers=1              # 限制并发数
npx playwright test --repeat-each=N          # 每条重复 N 次（排查不稳定）
npx playwright test --shard=i/n              # 第 i/n 片（CI 分片）
npx playwright test --last-failed            # 只跑上次失败的用例
```

**3）失败诊断与轨迹**：

```
npx playwright test --trace on               # 为每条用例留完整轨迹
npx playwright show-trace <trace.zip>        # 打开轨迹查看器回放
npx playwright test --ui                     # 交互式 UI 模式（选择/回放/调试）
npx playwright test --debug                  # 调试模式单步
```

失败用例会在产物目录留下错误上下文与轨迹；轨迹能回放每一步的 DOM 快照、网络、控制台，是定位不稳定的首选证据。

**4）报告**：

```
npx playwright test --reporter=list          # 列表报告（默认）
npx playwright test --reporter=json > r.json # JSON 报告（供 CI/程序消费）
```

其他报告器（html / line / dot / junit 等）以 `--help` 实时清单为准。

**5）配置与工程化**：`playwright.config.*` 里定义 `testDir`、`use`（baseURL / trace / viewport）、`projects`（浏览器/设备矩阵）、`retries`、`workers`、`reporter`。测试 scaffolding 可用工具箱 `pw-scaffold.py` 生成起点模板（config / POM / 用例 / CI 骨架），再按项目实际调整。

**6）fixture 与 POM**：共享前置（登录态、测试数据）写成 fixture 或 `test.beforeEach`；页面细节封装成页面对象（POM）——locator 集中在页面类、业务方法调用它们、断言留在用例里。这样页面改版只改页面对象。

**7）登录态复用**：把已登录的存储状态导出为文件，配置里通过 `storageState` 引入，避免每条用例重复登录；多角色用多个状态文件。命令形态与"登录态复用"笔记一致（playwright-cli 的 `state-save` / `state-load` 与配置里的 `storageState` 是同一思想的不同入口）。

**入口注意**：脚手架/录制入口以工具实时帮助为准（`playwright --help` 列出 `open` / `codegen` / `install` / `show-trace` 等子命令）；不要臆测未在某版本出现的子命令。

**补位：chrome-devtools-mcp（测试框架之外的即时检查与证据）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，当不想为一次性检查写用例时，可作为 Test runner 的补充；`pageId` 取自实时页面列表，不写死。

- `screencast_start { pageId }` / `screencast_stop { pageId }`：录制一段屏幕操作作为证据，保存在工具给出的路径；无需视频编码组件。
- `lighthouse_audit { pageId, mode }`：对当前页跑可访问性/最佳实践快扫（模式取 `navigation` 或 `snapshot`），作为质量门禁的即时补充。
- `evaluate_script { pageId, function }` / `get_css_styles { pageId, uid }`：即时求值/取计算样式，用于写用例前的现场探查。

判据：长期回归用 Test runner 用例固化；一次性探查/取证据用工具面即时完成，两者互补而非互相替代。

## 来源标注

- 判据 = 自动化测试套件的通行工程原则（用例即代码、fixture 生命周期、隔离并行、失败可诊断、按需筛选），工具无关。
- 命令 = 取自 Playwright Test runner 的命令面与 `--help`；具体参数以使用者当前安装版本为准，本文只给命令形态与用法。
