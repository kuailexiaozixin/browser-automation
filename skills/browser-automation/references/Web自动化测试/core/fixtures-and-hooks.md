# 夹具与钩子（生命周期管理、认证、数据库夹具）

## 判据（why，工具无关）

**夹具管生命周期，钩子管阶段**：写长期维护的测试时，不要把浏览器启动/登录/数据准备重复写进每条用例。夹具让每条用例自动拿到隔离的 `page` / `context` / `browser`，共享前置（登录、数据）放夹具，避免复制粘贴；`beforeEach` / `afterEach` 负责用例级前置后置，`beforeAll` / `afterAll` 负责文件级一次性操作。

**为什么用夹具而不是全局变量**：全局对象在并行/分片下会被多个 worker 共享写、时序不可控；夹具是测试框架的依赖注入——每个用例按声明拿自己的实例，隔离边界由框架保证，懒加载还省掉「没用到也创建」的浪费。判断标准：凡是「多个用例都要、但彼此不应互相看见」的资源，都走夹具；凡是「同一段代码每个用例前/后都要跑」的逻辑，走钩子。

核心判据：

- **每用例隔离**：默认每个用例独立上下文，互不污染；并行与分片才安全。
- **夹具懒加载**：只在用到夹具时才创建，浪费最小。
- **组合与覆盖**：夹具可用夹具作为依赖；`use` 前后分别做设置与拆解；`config.use` 可覆盖默认参数；`option: true` 夹具对全部用例生效。
- **认证不写死账密**：登录态用 `storageState` 导出/导入，多角色多个状态文件；页面类与断言分开，页面改版只改页面对象。
- **多 worker 隔离**：并行 worker 访问同一后端会冲突，用 `testInfo.workerIndex` 在 worker 级夹具里为每个 worker 生成独立数据。
- **反模式**：测试间共享可变状态、全局变量、不清理数据、在 `beforeAll` 里共享 `page` / `context`（除非串行测试并明确文档）、跨 worker 共享后端数据。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）内置夹具**：

- `page`：每用例新页面实例。
- `context`：浏览器上下文（cookies、localStorage）。
- `browser`：浏览器实例。
- `browserName`：`chromium` / `firefox` / `webkit`。
- `request`：API 请求上下文，直接发 `request.get('/api/users')` 等（与 API 测试 `request` fixture 同一入口）。

**2）自定义夹具**：

```
import { test as base } from '@playwright/test';

type MyFixtures = {
  todoPage: TodoPage;
  apiClient: ApiClient;
};

export const test = base.extend<MyFixtures>({
  todoPage: async ({ page }, use) => {
    const todoPage = new TodoPage(page);
    await todoPage.goto();
    await use(todoPage);
    await todoPage.clearTodos();
  },
  apiClient: async ({ request }, use) => {
    await use(new ApiClient(request));
  },
});

export { expect } from '@playwright/test';
```

**3）带选项的夹具**（可覆盖默认值，`config.use` 可再覆盖）：

```
export const test = base.extend<Options & Fixtures>({
  defaultUser: [{ email: '...', password: '...' }, { option: true }],
  authenticatedPage: async ({ page, defaultUser }, use) => {
    await page.goto('/login');
    await page.getByLabel('Email').fill(defaultUser.email);
    await page.getByRole('button', { name: 'Sign in' }).click();
    await use(page);
  },
});
```

**4）自动夹具**（对每条用例自动生效，无需显式声明）：

```
export const test = base.extend<{}, { setupDb: void }>({
  setupDb: [
    async ({}, use) => {
      await seedDatabase();
      await use();
      await cleanDatabase();
    },
    { auto: true },
  ],
});
```

**5）夹具作用域**：

- 默认 `test`：每条用例新建实例。
- `worker`：同 worker 内共享，不同 worker 各自独立；配合 `testInfo.workerIndex` 生成唯一测试数据，避免并行冲突。

**6）钩子**：

```
test.beforeEach(async ({ page }) => {
  await page.goto('/');
});

test.afterEach(async ({ page }, testInfo) => {
  if (testInfo.status !== 'passed') {
    await page.screenshot({ path: `failed-${testInfo.title}.png` });
  }
});

test.beforeAll(async ({ browser }) => { /* 一次性前置，不能用 page 夹具 */ });
test.afterAll(async () => {});
```

`test.describe("...", () => { test.beforeEach(...) })` 可只对该 describe 块生效。

**7）认证夹具**（storageState 复用）：

```
// auth.setup.ts
setup("authenticate", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel('Email').fill(process.env.TEST_EMAIL);
  await page.getByRole('button', { name: 'Sign in' }).click();
  await page.context().storageState({ path: '.auth/user.json' });
});

// playwright.config.ts
projects: [
  { name: 'setup', testMatch: /.*\.setup\.ts/ },
  { name: 'chromium', use: { storageState: '.auth/user.json' }, dependencies: ['setup'] },
];
```

多角色各用一个状态文件；页面夹具可连已登录上下文：

```
const context = await browser.newContext({ storageState: '.auth/admin.json' });
const page = await context.newPage();
```

**8）数据库夹具**（每用例隔离）：

```
export const test = base.extend<{ dbTransaction: Transaction }>({
  dbTransaction: async ({}, use) => {
    const transaction = await db.beginTransaction();
    await use(transaction);
    await transaction.rollback();
  },
});
```

## 来源标注

- 判据 = 测试框架通行原则（用例即代码、fixture 生命周期、隔离并行、认证不写死、多 worker 隔离），工具无关。
- 命令 = 取自 Playwright Test runner 夹具/钩子 API；具体参数以测试代码为准，不写死。