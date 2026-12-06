# 性能优化（performance）

## 判据（why，工具无关）

**性能优化让 Playwright 测试在保持可靠的前提下缩短执行时间。** 核心判据：

**为什么性能优化排在可靠性之后**：先测量后优化，是因为没定位瓶颈就砍 wait、砍断言会把「测得全」换成「测得快」，flaky 率反而升；可靠性的成本（慢）是确定的，性能优化的收益（快）是边际的——阈值不过线就别动，过线了先 profile 出 Top 耗时项再针对性砍（并行/分片/资源拦截/产物降级），不做全局「一刀切提速」。

- **何时使用**：测试套件执行时间超过目标阈值（如 PR 中 > 5 分钟、夜间回归 > 20 分钟），或 CI 分钟数/成本明显偏高；避免过早优化（先测量后优化）。
- **并行执行**：`workers` 设置为 CPU 核心数百分比（如 50%-100%）；CI 环境下建议降低（如 50%），避免资源争用导致超时。
- **分片（sharding）**：套件超过 10 分钟时使用 `--shard` 分片配合 CI 平台并行；分片过多导致报告合并开销抵消收益，建议 2-8 片。
- **浏览器上下文复用**：同一浏览器实例下多个 `context` 比多个 `browser` 实例更轻量；避免在每个测试中启动新浏览器。
- **页面跳转最小化**：`page.goto` 调用越少越快；同一域内的多个测试可共享一个页面并通过 URL 导航，而非重新打开浏览器。
- **选择器优化**：`getByRole`/`getByLabel` 等语义化选择器比复杂 CSS/XPath 更稳定且更快；避免 `page.waitForTimeout` 等固定等待。
- **资源拦截**：非关键资源（图片、字体、CSS、第三方脚本）可通过 `route.abort()` 拦截，减少页面加载时间；仅在确认不影响测试目标时使用。
- **trace 与 video**：CI 中默认关闭或仅在失败时启用 `trace`/`video`，避免持续记录带来的 I/O 开销。
- **report 格式**：CI 中使用 `blob`+`dot` 而非每次生成完整 HTML 报告，减少写入开销；最终结果再合并生成 HTML。
- **测试数量与粒度**：单元测试层面可处理的逻辑不要放在 E2E 中；E2E 专注关键路径，减少不必要的端到端场景。
- **数据隔离**：每个测试使用独立的上下文/存储状态，避免测试间相互干扰导致重试；但避免在每个测试中重新登录，可复用 `storageState`。

## 工具做法（how）

工具：Playwright Test runner（七件套之一）+ CI 平台。命令与参数以其 `--help` 为准，本文不复刻全部参数。

### 基础配置（适用：大多数项目）

```typescript
// playwright.config.ts
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? '50%' : undefined,
  reporter: process.env.CI ? [['blob'], ['dot']] : [['html', { open: 'on-failure' }]],
  use: {
    baseURL: process.env.BASE_URL,
    trace: 'retain-on-failure',
    video: 'retain-on-failure',
    screenshot: 'only-on-failure',
    actionTimeout: 10_000,
    navigationTimeout: 30_000,
  },
  projects: [
    { name: 'chromium', use: devices['Desktop Chrome'] },
  ],
});
```

### 分片执行（适用：套件超过 10 分钟）

```bash
# 4 片并行（在 CI 平台上分别运行）
npx playwright test --shard=1/4
npx playwright test --shard=2/4
npx playwright test --shard=3/4
npx playwright test --shard=4/4

# 合并报告
npx playwright merge-reports --reporter=html ./blob-report
```

### 资源拦截（适用：页面加载慢，非关键资源可拦截）

```typescript
// 在 test.beforeEach 或 fixture 中
await page.route('**/*.{png,jpg,jpeg,svg,woff,woff2}', route => route.abort());
await page.route('**/googletagmanager.com/**', route => route.abort());
await page.route('**/google-analytics.com/**', route => route.abort());
```

### 存储状态复用（适用：多个测试需相同登录态，避免重复登录）

```typescript
// auth.setup.ts
import { test as setup, expect } from '@playwright/test';

setup('authenticate', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Username').fill('user');
  await page.getByLabel('Password').fill('pass');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await page.context().storageState({ path: 'auth.json' });
});

// playwright.config.ts
export default defineConfig({
  use: {
    storageState: 'auth.json',
  },
});
```

### 场景对照表

| 场景 | 推荐方案 | 预期收益 |
|------|----------|----------|
| PR 中套件 > 5 min | `workers: '50%'` + `--shard` 分片 | 缩短 wall-clock 时间 |
| 夜间回归 > 20 min | 4-8 片并行 + `blob` 报告 | 大幅降低总执行时间 |
| 页面加载慢（图片/字体多）| `route.abort()` 拦截非关键资源 | 减少页面加载时间 |
| 多测试共享登录态 | `storageState` 复用 | 避免重复登录，节省时间 |
| CI 分钟数偏高 | PR 仅跑 Chromium；主干跑全部浏览器 | CI 成本降低约 2/3 |
| 报告生成慢 | CI 用 `blob`+`dot`，仅失败时生成 HTML | 减少写入开销 |

### 常见错误

| 错误 | 问题 | 修复 |
|------|------|------|
| 无 `workers` 限制 | CI 资源争用导致超时 | 设置 `workers: process.env.CI ? '50%' : undefined` |
| 每个测试启动新浏览器 | 启动开销大 | 使用 `browserContext` 复用，或共享 `storageState` |
| 固定 `page.waitForTimeout` | 测试变慢且不稳定 | 改用 `waitForSelector`/`waitForResponse` 等条件等待 |
| CI 中持续生成 trace/video | I/O 开销大 | 设置 `trace: 'retain-on-failure'`、`video: 'retain-on-failure'` |
| 每次生成完整 HTML 报告 | 写入开销大 | CI 用 `blob`+`dot`，失败后再生成 HTML |
| 过早优化 | 浪费时间在非瓶颈上 | 先测量（`--reporter=dot` 看耗时），再优化瓶颈 |
| 分片过多 | 报告合并开销抵消收益 | 建议 2-8 片，根据套件大小调整 |
| E2E 处理单元测试逻辑 | 执行缓慢 | 将非 E2E 逻辑下放到单元测试层 |

### 故障排除

#### CI 中测试超时

**原因**：CI 资源有限，`workers` 过高导致争用。

**修复**：降低 workers 并提高超时：

```typescript
workers: process.env.CI ? '50%' : undefined,
use: {
  actionTimeout: process.env.CI ? 15_000 : 10_000,
  navigationTimeout: process.env.CI ? 30_000 : 15_000,
},
```

#### 页面加载慢

**原因**：加载了大量非关键资源（图片、字体、第三方脚本）。

**修复**：通过 `page.route()` 拦截非关键资源：

```typescript
await page.route('**/*.{png,jpg,jpeg,svg,woff,woff2}', route => route.abort());
```

#### 测试间相互干扰导致重试

**原因**：共享状态（cookie、localStorage、登录态）未隔离。

**修复**：每个测试使用独立的上下文，或在测试前清理存储状态；登录态可通过 `storageState` 复用，避免重复登录。

#### 分片后报告不完整

**原因**：每个分片生成独立的 HTML 报告，未合并。

**修复**：CI 中使用 `blob` reporter，测试结束后合并：

```bash
npx playwright merge-reports --reporter=html ./blob-report
```

## 来源标注

- 判据 = Playwright 性能优化通行原则（何时用并行/分片/资源拦截/storageState/trace-video/report 格式/测试粒度/数据隔离），工具无关。
- 命令 = 取自 Playwright Test runner 配置与 CLI；具体参数以 playwright.config.ts 为准，不写死。
- 相关关联：见 `parallel-and-sharding.md`（分片策略）、`reporting-and-trace.md`（reporter/trace 配置）、`test-coverage.md`（覆盖率与阈值）。