# 项目与依赖（projects & dependencies）

## 判据（why，工具无关）

**项目 = 分组执行**：多浏览器、按环境、按类型（e2e/api/visual）分开项目；**依赖 = 串联 setup**（setup project → 主测试）。核心判据：

**为什么按维度拆项目**：一个维度 = 一组需要统一前置条件与执行参数的测试。按浏览器拆，是因为渲染引擎差异（同一选择器在 chromium 过、webkit 挂）；按环境拆，是因为 baseURL/数据/权限不同，混跑会让断言互相串味；按类型拆，是因为 e2e 慢而重、api 快而轻、visual 依赖视口固定——各自节奏不同。维度正交就正交拆，不正交就别拆——每多一个项目就多一份 CI 成本与报告噪音。

- 基本多项目 = 按浏览器分组（chromium/firefox/webkit），用 `devices` 预设。
- 环境项目 = 按 baseURL 分组（staging/production/local）。
- 类型项目 = 按 testDir 分组（e2e/api/visual）。
- 依赖 = setup project（`testMatch: /.*\.setup\.ts/`）跑在依赖项目之前。
- 多个身份 = 多个 setup 项目（admin.setup.ts / user.setup.ts）+ 各自 storageState。
- 链式依赖 = db-setup → auth-setup → seed-setup → tests。
- **反模式**：过多浏览器项目（CI 慢/昂贵）；缺依赖声明（随机失败）；配置重复（难维护）；不用 setup project（每个测试重复认证）。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

### Basic Multi-Browser Setup

```typescript
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...devices["Desktop Firefox"] } },
    { name: "webkit", use: { ...devices["Desktop Safari"] } },
  ],
});
```

### Environment-Based Projects

```typescript
export default defineConfig({
  projects: [
    { name: "staging", use: { baseURL: "https://staging.example.com" } },
    { name: "production", use: { baseURL: "https://example.com" } },
    { name: "local", use: { baseURL: "http://localhost:3000" } },
  ],
});
```

### Test Type Projects

```typescript
export default defineConfig({
  projects: [
    { name: "e2e", testDir: "./tests/e2e", use: { ...devices["Desktop Chrome"] } },
    { name: "api", testDir: "./tests/api", use: { baseURL: "http://localhost:3000" } },
    { name: "visual", testDir: "./tests/visual", use: { ...devices["Desktop Chrome"], viewport: { width: 1280, height: 720 } } },
  ],
});
```

### Setup Dependency (推荐)

```typescript
export default defineConfig({
  projects: [
    { name: "setup", testMatch: /.*\.setup\.ts/ },
    { name: "chromium", use: { ...devices["Desktop Chrome"], storageState: ".auth/user.json" }, dependencies: ["setup"] },
    { name: "firefox", use: { ...devices["Desktop Firefox"], storageState: ".auth/user.json" }, dependencies: ["setup"] },
  ],
});
```

### Multiple Auth States

```typescript
export default defineConfig({
  projects: [
    { name: "setup-admin", testMatch: /admin\.setup\.ts/ },
    { name: "setup-user", testMatch: /user\.setup\.ts/ },
    { name: "admin-tests", testDir: "./tests/admin", use: { storageState: ".auth/admin.json" }, dependencies: ["setup-admin"] },
    { name: "user-tests", testDir: "./tests/user", use: { storageState: ".auth/user.json" }, dependencies: ["setup-user"] },
    { name: "integration-tests", testDir: "./tests/integration", dependencies: ["setup-admin", "setup-user"] },
  ],
});
```

### Chained Dependencies (数据库 → 认证 → 数据)

```typescript
export default defineConfig({
  projects: [
    { name: "db-setup", testMatch: /db\.setup\.ts/ },
    { name: "auth-setup", testMatch: /auth\.setup\.ts/, dependencies: ["db-setup"] },
    { name: "seed-setup", testMatch: /seed\.setup\.ts/, dependencies: ["auth-setup"] },
    { name: "tests", testDir: "./tests", dependencies: ["seed-setup"] },
  ],
});
```

### Data Seeding Setup

```typescript
// seed.setup.ts
import { test as setup } from "@playwright/test";

setup("seed test data", async ({ request }) => {
  await request.post("/api/test/seed", {
    data: { users: 10, products: 50, orders: 100 },
  });
});
```

### Cleanup Setup

```typescript
// cleanup.setup.ts
import { test as setup } from "@playwright/test";

setup("cleanup previous run", async ({ request }) => {
  await request.delete("/api/test/cleanup");
});
```

### Run Specific Project

```
npx playwright test --project=chromium
npx playwright test --project=chromium --project=firefox
```

### Run by Grep

```
npx playwright test --grep @smoke
npx playwright test --project=chromium --grep @critical
npx playwright test --grep-invert @slow
```

### Project-Specific Grep

```typescript
export default defineConfig({
  projects: [
    { name: "smoke", grep: /@smoke/, use: { ...devices["Desktop Chrome"] } },
    { name: "regression", grepInvert: /@smoke/, use: { ...devices["Desktop Chrome"] } },
  ],
});
```

### Base Configuration

```typescript
const baseConfig = {
  timeout: 30000,
  expect: { timeout: 5000 },
  use: { trace: "on-first-retry", screenshot: "only-on-failure" },
};

export default defineConfig({
  ...baseConfig,
  projects: [
    { name: "chromium", use: { ...baseConfig.use, ...devices["Desktop Chrome"] } },
    { name: "firefox", use: { ...baseConfig.use, ...devices["Desktop Firefox"] } },
  ],
});
```

### Shared Project Settings

```typescript
const sharedBrowserConfig = {
  timeout: 60000,
  retries: 2,
  use: { video: "on-first-retry", trace: "on-first-retry" },
};

export default defineConfig({
  projects: [
    { name: "chromium", ...sharedBrowserConfig, use: { ...sharedBrowserConfig.use, ...devices["Desktop Chrome"] } },
    { name: "firefox", ...sharedBrowserConfig, use: { ...sharedBrowserConfig.use, ...devices["Desktop Firefox"] } },
  ],
});
```

### Conditional Projects

```typescript
const projects = [
  { name: "chromium", use: { ...devices["Desktop Chrome"] } },
];

if (process.env.CI) {
  projects.push({ name: "firefox", use: { ...devices["Desktop Firefox"] } });
}

if (process.env.TEST_MOBILE) {
  projects.push({ name: "mobile", use: { ...devices["iPhone 14"] } });
}

export default defineConfig({ projects });
```

### Project Metadata

```typescript
export default defineConfig({
  projects: [
    { name: "chromium", metadata: { platform: "desktop", browser: "chromium", priority: "high" } },
  ],
});

test("example", async ({ page }, testInfo) => {
  const { platform, priority } = testInfo.project.metadata;
  console.log(`Running on ${platform} with ${priority} priority`);
});
```

### Teardown Projects

```typescript
export default defineConfig({
  projects: [
    { name: "setup", testMatch: /.*\.setup\.ts/, teardown: "teardown" },
    { name: "teardown", testMatch: /.*\.teardown\.ts/ },
    { name: "tests", dependencies: ["setup"] },
  ],
});

// cleanup.teardown.ts
import { test as teardown } from "@playwright/test";

teardown("cleanup", async ({ request }) => {
  await request.delete("/api/test/data");
});
```

## 来源标注

- 判据 = 项目配置通行原则（多项目分组、依赖串联、认证 setup、共享配置、反模式），工具无关。
- 命令 = 取自 Playwright Test runner projects 配置 API；具体参数以配置代码为准，不写死。