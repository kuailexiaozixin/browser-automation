# 测试架构（test-suite-structure / page-object-model / projects / dependencies / globalSetup）

## 判据（why，工具无关）

**测试工程结构是可维护的根基**：文件命名、目录划分、POM/页面对象、多项目与依赖串联，决定测试可读、可定位、可并行。核心判据：

- **文件命名**：`*.spec.ts` / `*.test.ts` 与 config `testMatch` 一致；不要随机命名。
- **目录划分**：按 feature 分组（`features/`）、按类型分组（`unit/` `e2e/`）；保持 flat 清单可枚举，避免嵌套无规则。
- **POM（Page Object Model）**：把交互逻辑放进页面对象类（`page.fillShippingInfo(address, city)` 这类方法），而不是每个用例内联 20 行操作。
- **多项目矩阵**：早期单 chromium 快；预发布跑全部浏览器；PR 只 chromium（省 CI 时间）。
- **全局 setup**：一次性非浏览器工作（DB 种子、模块装配）用 `globalSetup` / `globalTeardown`，不要用页面 fixture。
- **认证**：共享登录态用 setup 项目 + `dependencies`；不要 `globalSetup`（无 page 上下文）。

**为什么结构决定可维护性、而不是测试代码本身**：单个用例写得再漂亮，放到无规则的目录与命名里也无法定位、无法筛选、无法并行。结构（命名与 `testMatch` 一致、按 feature 分目录、flat 清单可枚举）是测试套件的"索引"，决定了新增用例往哪放、批量筛选怎么跑、失败如何归类。代码质量决定单条用例对错，结构质量决定整个套件生不生得下去——后者的问题只有在套件长大后才爆，爆时改造成本已经最高。

**为什么 POM 的价值是"收敛改动面"而不是"少写代码"**：少写几行操作算不上收益，真正的收益是变化的传导半径。页面改版时，内联写法要改几十处用例、每处都可能漏——漏一处就是一条假红。收敛到页面对象后只有一处要改，改完所有用例一起受益。POM 的判据不是"代码行数"，是"一个 UI 变化需要改几个地方"是否收敛到 1。

**为什么认证要走 setup 项目而非 globalSetup**：`globalSetup` 在浏览器启动之前执行、没有 page 上下文，它能播种数据库却登录不了——登录需要真实浏览器走完表单并落 `storageState`。用 setup 项目（本质是一个真跑的测试、先行于依赖它的项目）把登录本身变成可重试、可诊断的一步，失败时能像普通用例一样看 trace；硬塞进 globalSetup 则登录失败无证据可查。两种"一次性前置"分工不同：数据归 globalSetup、身份归 setup 项目。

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