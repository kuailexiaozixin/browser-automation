# 测试架构（test-suite-structure / page-object-model / projects / dependencies / globalSetup）

## 判据（why，工具无关）

**测试工程结构是可维护的根基**：文件命名、目录划分、POM/页面对象、多项目与依赖串联，决定测试可读、可定位、可并行。核心判据：

- **文件命名**：`*.spec.ts` / `*.test.ts` 与 config `testMatch` 一致；不要随机命名。
- **目录划分**：按 feature 分组（`features/`）、按类型分组（`unit/` `e2e/`）；保持 flat 清单可枚举，避免嵌套无规则。
- **POM（Page Object Model）**：把交互逻辑放进页面对象类（`page.fillShippingInfo(address, city)` 这类方法），而不是每个用例内联 20 行操作。
- **多项目矩阵**：早期单 chromium 快；预发布跑全部浏览器；PR 只 chromium（省 CI 时间）。
- **全局 setup**：一次性非浏览器工作（DB 种子、模块装配）用 `globalSetup` / `globalTeardown`，不要用页面 fixture。
- **认证**：共享登录态用 setup 项目 + `dependencies`；不要 `globalSetup`（无 page 上下文）。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）目录结构**：

```
e2e/
  features/
    login/
      login.spec.ts
      login.fixture.ts
    checkout/
      checkout.spec.ts
  unit/
    parser.test.ts
```

**2）页面对象**（POM）：

```typescript
// pages/checkout.page.ts
export class CheckoutPage {
  constructor(page) { this.page = page; }

  async fillShippingInfo(address, city) {
    await this.page.getByLabel('Address').fill(address);
    await this.page.getByLabel('City').fill(city);
  }

  async completePayment(cardNumber) {
    await this.page.getByLabel('Card').fill(cardNumber);
    await this.page.getByRole('button', { name: 'Pay' }).click();
  }
}
```

**3）多项目矩阵**：

```typescript
projects: [
  { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
  { name: 'webkit', use: { ...devices['Desktop Safari'] } },
]
```

**4）setup 项目 + dependencies**（认证）：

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

**5）globalSetup / globalTeardown**：

```typescript
// e2e/setup.ts
import { FullConfig } from '@playwright/test';

export default async function globalSetup(config: FullConfig) {
  const { execSync } = await import('child_process');
  execSync('npx prisma db seed', { stdio: 'inherit' });
  process.env.TEST_RUN_ID = `run-${Date.now()}`;
}

// e2e/teardown.ts
export default async function globalTeardown(config: FullConfig) {
  const { execSync } = await import('child_process');
  execSync('npx prisma db push --force-reset', { stdio: 'inherit' });
}
```

**6）config 与 testMatch**：

```typescript
export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.spec.ts',  // 或 '**/*.test.ts'
});
```

## 来源标注

- 判据 = 测试工程通行原则（命名、目录、POM、多项目矩阵、全局 setup、认证串联），工具无关。
- 命令 = 取自 Playwright Test runner 配置/测试 API；具体参数以测试代码为准，不写死。