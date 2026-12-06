# Playwright 配置（testDir / use / projects / webServer / retries / workers / reporter / timeout）

## 判据（why，工具无关）

**配置是测试工程的骨架**：`playwright.config.*` 决定测试跑在什么环境、用什么参数、产出什么报告。配置错了，测试再稳也白搭。核心判据：

**为什么配置要分层**：配置项的作用域与失败症状一一对应——测试级 `timeout` 管「整个测试多久算挂」，断言级 `expect.timeout` 管「单个断言等多久」，导航级管「页面跳转多久算超时」。按症状选层，是因为一刀切的大 timeout 会把「断言写错」的慢也一起盖过去，掩盖 flaky；按层设值才能让失败定位到具体层。

- **超时分层**：`timeout`（测试级，默认 30s）、`expect.timeout`（断言级，默认 5s）、`navigationTimeout`（导航级，默认 30s）、`actionTimeout`（动作级，默认 0=无限，建议 10-15s）——按症状选层，不要一刀切。
- **环境分离**：`baseURL` + 相对路径，不要 `page.goto('http://localhost:4000/...')` 硬写；多环境用 `.env.{env}` + `TEST_ENV` 切换。
- **项目矩阵**：`projects` 定义浏览器/设备组合；PR 用 chromium 省时，主干跑全矩阵；认证/非认证用 `dependencies` 串联 setup 项目。
- **webServer 管理**：同仓应用用 `webServer` 自动起停（`reuseExistingServer: !CI`）；跨仓/已部署环境不设 `webServer`，只设 `baseURL`。
- **产物策略**：本地 `trace: 'off'` / CI `trace: 'on-first-retry'`；`screenshot: 'only-on-failure'`；`video: 'retain-on-failure'`——全开产物巨大且拖慢。
- **反模式**：全局 `timeout: 300_000` 掩盖 flaky；硬写 URL；PR 跑全浏览器；`trace: 'on'` 常开；`retries: 3` 本地；无 `forbidOnly`；`globalSetup` 做浏览器认证（无 page 夹具）；提交 `.env` 含凭据。

## 工具做法（how，命令形态）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）CLI 速查**：

```
npx playwright init                           # 脚手架 config + 首个测试
npx playwright test --config=custom.config.ts # 用备用 config
npx playwright test --project=chromium        # 只跑某 project
npx playwright test --reporter=html           # 覆盖 reporter
npx playwright test --grep @smoke             # 跑带 @smoke 标签的
npx playwright test --grep-invert @slow       # 排除 @slow
npx playwright show-report                    # 打开上次 HTML 报告
DEBUG=pw:api npx playwright test              # 详细日志
```

**2）生产级配置骨架**（`playwright.config.ts`）：

```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.spec.ts',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? '50%' : undefined,
  reporter: process.env.CI
    ? [['html', { open: 'never' }], ['github']]
    : [['html', { open: 'on-failure' }]],
  timeout: 30_000,
  expect: { timeout: 5_000 },
  use: {
    baseURL: process.env.BASE_URL || 'http://localhost:4000',
    actionTimeout: 10_000,
    navigationTimeout: 15_000,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
  ],
  webServer: {
    command: 'npm run start',
    url: 'http://localhost:4000',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
```

**3）环境分离**（`.env.{env}` + `TEST_ENV`）：

```typescript
const ENV = process.env.TEST_ENV || 'local';
const envConfig = {
  local:   { baseURL: 'http://localhost:4000',      retries: 0 },
  staging: { baseURL: 'https://staging.myapp.com',  retries: 2 },
  prod:    { baseURL: 'https://myapp.com',          retries: 2 },
};
export default defineConfig({
  retries: envConfig[ENV].retries,
  use: { baseURL: envConfig[ENV].baseURL },
});
```

**4）认证 setup 项目 + dependencies**：

```typescript
projects: [
  { name: 'setup', testMatch: /auth\.setup\.ts/ },
  {
    name: 'chromium',
    use: { ...devices['Desktop Chrome'], storageState: '.auth/session.json' },
    dependencies: ['setup'],
  },
];
```

**5）webServer 带构建步骤**：

```typescript
webServer: {
  command: process.env.CI ? 'npm run build && npm run preview' : 'npm run dev',
  url: 'http://localhost:4000',
  reuseExistingServer: !process.env.CI,
  timeout: 120_000,
  env: { NODE_ENV: 'test', DB_URL: process.env.DB_URL || '...' },
}
```

**6）globalSetup / globalTeardown**（一次性非浏览器工作，如 DB 种子）：

```typescript
export default defineConfig({
  globalSetup: './e2e/setup.ts',
  globalTeardown: './e2e/teardown.ts',
});
```

**7）标签过滤**（CI 分阶段跑子集）：

```typescript
grep: process.env.CI ? /@smoke|@critical/ : undefined,
grepInvert: process.env.CI ? /@flaky/ : undefined,
```

**8）产物策略**（本地/CI 差异）：

```typescript
use: {
  trace: process.env.CI ? 'on-first-retry' : 'off',
  screenshot: process.env.CI ? 'only-on-failure' : 'off',
  video: process.env.CI ? 'retain-on-failure' : 'off',
}
```

## 来源标注

- 判据 = 测试工程通行原则（超时分层、环境分离、项目矩阵、webServer 管理、产物策略、反模式），工具无关。
- 命令 = 取自 Playwright Test runner 配置 API；具体参数以配置代码为准，不写死。


## 增补：project 级 workers 与 failOnFlakyTests（1.65.2 实测）

- `projects[].workers`：项目级并发上限（类型 `number|string`），实测 `workers: 1` 的 project 输出 `Running 1 test using 1 worker`，与全局 `workers`（总数上限）叠加生效；敏感/慢场景给单 project 限流，全局不限。
- `failOnFlakyTests`（顶层布尔，默认 `false`）：重试后通过记为 flaky 时以非零退出码终止；须与 `retries` 配合（`retries: 0` 时无 flaky 可记），CI 常用 `!!process.env.CI`。
- 判据不变：超时分层与产物策略优先，两个开关只做并发与稳定性收口，不代配置骨架。
