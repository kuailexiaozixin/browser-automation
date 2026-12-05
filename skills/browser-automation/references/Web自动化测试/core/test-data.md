# Test Data（测试数据）

## 判据（why，工具无关）

**测试数据是 flaky 的头号来源**：硬编码数据、共享可变状态、不清理、跨 worker 冲突——每一条都能让"本地过、CI 挂"。核心判据：

- **每用例独立数据**：默认 fixture 每用例新建；需要唯一标识时用 `testInfo.workerIndex` + 随机后缀，避免并行冲突。
- **数据工厂优于硬编码**：把"造一个用户/订单"封装成函数/类，参数化（role、状态），而不是每条用例里 `fill('user@example.com')` 复制粘贴。
- **DB 事务回滚**：`beginTransaction` → `use` → `rollback`，每个 worker 独立数据库。
- **Faker 假数据**：姓名/邮箱/地址/电话用 Faker 现造，避免真实个人信息；种子固定可复现（`faker.seed(123)`）。
- **环境隔离**：测试数据不写死 `http://localhost:4000`，用 `baseURL` + 相对路径；多环境用 `.env.{env}` 切换。
- **反模式**：测试间共享可变对象（全局数组/对象）；用生产数据跑测试；不清理导致下次跑挂；`beforeAll` 共享 `page`/`context`（应每测试一 context，或 beforeEach 新 page）。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

### Fixture 隔离（每用例独立）

```typescript
export const test = base.extend<{ checkoutPage: CheckoutPage }>({
  checkoutPage: async ({ page }, use) => {
    const checkoutPage = new CheckoutPage(page);
    await use(checkoutPage);
  },
});
```

### 数据工厂（参数化造数据）

```typescript
export function createUser(overrides = {}) {
  return {
    id: `user-${Date.now()}`,
    email: `test-${Date.now()}@example.com`,
    name: 'Test User',
    role: 'user',
    ...overrides,
  };
}
```

### DB 事务回滚（每 worker 独立 DB）

```typescript
async function globalSetup(config: FullConfig) {
  const workerCount = config.workers || 1;
  for (let i = 0; i < workerCount; i++) {
    const dbName = `test_db_worker_${i}`;
    await createDatabase(dbName);
    await runMigrations(dbName);
    await seedDatabase(dbName);
  }
}

// global-teardown.ts
async function globalTeardown(config: FullConfig) {
  const workerCount = config.workers || 1;
  for (let i = 0; i < workerCount; i++) {
    await dropDatabase(`test_db_worker_${i}`);
  }
}
```

### Faker 假数据

```typescript
import { faker } from '@faker-js/faker';

test("signup", async ({ page }) => {
  faker.seed(123); // 固定种子，可复现
  const user = {
    name: faker.person.fullName(),
    email: faker.internet.email(),
    phone: faker.phone.number(),
  };
  await page.getByLabel('Name').fill(user.name);
  await page.getByLabel('Email').fill(user.email);
});
```

### 环境数据分离（.env.{env}）

```typescript
const envFile = process.env.CI ? '.env.ci' : '.env.test';
dotenv.config({ path: path.resolve(process.cwd(), envFile) });
for (const key of ['DATABASE_URL', 'API_KEY', 'TEST_EMAIL']) {
  if (!process.env[key]) throw new Error(`Missing required environment variable: ${key}`);
}
```

## 来源标注

- 判据 = 测试数据管理通行原则（每用例隔离、数据工厂、Faker、事务回滚、环境分离、反模式），工具无关。
- 命令 = 取自 Playwright Test runner / dotenv / prisma CLI；具体参数以配置代码为准，不写死。
