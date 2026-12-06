# 全局设置与清理（globalSetup / globalTeardown / setup projects / worker 隔离）

## 判据（why，工具无关）

**一次性工作用 globalSetup，每项目/每 worker 用 setup projects 或 fixture**：

- **globalSetup / globalTeardown**：跑一次，无 page/request/context 夹具。适合：DB 迁移、服务启动、Docker Compose 起依赖、环境变量加载、快照恢复。所有 worker 共享其产出的状态。
- **setup project（`dependencies`）**：每项目跑一次，有 page/request 夹具。适合：共享登录态（storageState）、生成各浏览器的认证文件。
- **worker-scoped fixture**：每 worker 独立（用 `workerInfo.workerIndex` 隔离 DB/用户/端口）。适合：并行跑时的 DB/服务/数据隔离。

**并行陷阱**：globalSetup 只跑一次，产出共享状态；若测试修改共享状态 ⇒ worker 冲突。用 worker-scoped fixture 代替。

**反模式**：globalSetup 里造单用户（所有 worker 抢）；teardown 不清理（CI 容器丢弃也会漏）；硬写 URL；无等待超时（挂死）；per-test 数据用 globalSetup。

**为什么一次性工作归 globalSetup、身份与隔离归另外两层**：分层的依据是三件事的生命周期根本不同。DB 迁移、服务启动这类"整轮只做一次且与浏览器无关"的工作，放 globalSetup 恰好一次、无 page 也用得上；登录态则需要真实浏览器走完表单并落文件，只有带 page 夹具的 setup project 能做。把两者混在一层，要么登录被"无 page"的限制噎住，要么迁移被 per-project 重复跑而白烧时间。分层不是风格，是三条生命周期各自的物理约束。

**为什么共享状态一旦被改就必须逃到 worker-scoped**：globalSetup 的产出是全 worker 共享的一份，任何一条用例改了它，就等于在改所有并行用例的前提。冲突不会当场报错——它表现为偶发失败，本地还经常绿，因为本地 worker 少、时序错得开。共享可变状态是"并发下才现形"的缺陷，唯一根治是让每个 worker 拿自己的一份（独立 DB/用户/端口），把共享面缩回只读种子。CI 丢容器不等于可以不清理：清理是给下一次运行的保险，不是给本次的仪式。

**为什么带返回值的清理函数优于独立 globalTeardown**：独立 teardown 容易与 setup 的实际产出漂移（setup 起了 A、B 两个服务，teardown 只记得停 A）。setup 返回清理函数时，清理与产出同处一个函数的生命周期内，起什么就停什么，漂移无从发生；而且不需要单独注册两个钩子，少一处配置错位。这是"谁起谁停"的封装，把成对关系钉死在代码结构里而不是靠人记得住。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）globalSetup 基础**（`global-setup.ts`）：

```typescript
import { FullConfig } from '@playwright/test';

async function globalSetup(config: FullConfig) {
  // 一次性：DB 迁移、种子、起服务、环境变量
}

export default globalSetup;
```

**config 注册**：

```typescript
import { defineConfig } from '@playwright/test';

export default defineConfig({
  globalSetup: require.resolve('./global-setup'),
  globalTeardown: require.resolve('./global-teardown'),
});
```

**2）带返回值的 globalSetup**（返回清理函数替代 globalTeardown）：

```typescript
async function globalSetup(config: FullConfig): Promise<() => Promise<void>> {
  const server = await startTestServer();
  return async () => { await server.stop(); };
}

export default globalSetup;
```

**3）globalSetup 读配置**：

```typescript
async function globalSetup(config: FullConfig) {
  const { baseURL } = config.projects[0].use;
  const workers = config.workers;
  const timeout = config.timeout;
  const isCI = !!process.env.CI;
}
```

**4）globalTeardown 基础**：

```typescript
import { FullConfig } from '@playwright/test';
import fs from 'fs';

async function globalTeardown(config: FullConfig) {
  if (process.env.CI) return; // CI 容器丢弃，跳过
  if (fs.existsSync('.auth')) fs.rmSync('.auth', { recursive: true });
  await cleanupTestDatabase();
  await stopTestServices();
}

export default globalTeardown;
```

**5）DB 迁移 + 种子**：

```typescript
import { execSync } from 'child_process';

async function globalSetup() {
  execSync('npx prisma migrate deploy', { stdio: 'inherit' });
  execSync('npx prisma db seed', { stdio: 'inherit' });
}
```

**6）DB 快照模式**（首跑造快照，后续恢复）：

```typescript
import { execSync } from 'child_process';
import fs from 'fs';

const SNAPSHOT = './test-db-snapshot.sql';

async function globalSetup() {
  if (fs.existsSync(SNAPSHOT)) {
    execSync(`psql $DATABASE_URL < ${SNAPSHOT}`, { stdio: 'inherit' });
    return;
  }
  execSync('npx prisma migrate deploy', { stdio: 'inherit' });
  execSync('npx prisma db seed', { stdio: 'inherit' });
  execSync(`pg_dump $DATABASE_URL > ${SNAPSHOT}`, { stdio: 'inherit' });
}
```

**7）每 worker 一个测试 DB**（并行隔离）：

```typescript
// global-setup.ts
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

**8）起服务等待就绪**：

```typescript
import { spawn } from 'child_process';

let serverProcess: any;

async function globalSetup() {
  serverProcess = spawn('npm', ['run', 'start:test'], {
    stdio: 'pipe', detached: true,
  });
  await waitForServer('http://localhost:3000/health', 30000);
  process.env.SERVER_PID = serverProcess.pid.toString();
}

async function waitForServer(url: string, timeout: number) {
  const start = Date.now();
  while (Date.now() - start < timeout) {
    try { const r = await fetch(url); if (r.ok) return; } catch {}
    await new Promise(r => setTimeout(r, 1000));
  }
  throw new Error(`Server 未在 ${timeout}ms 内就绪`);
}
```

**10）环境变量加载**：

```typescript
import dotenv from 'dotenv';
import path from 'path';

async function globalSetup() {
  const envFile = process.env.CI ? '.env.ci' : '.env.test';
  dotenv.config({ path: path.resolve(process.cwd(), envFile) });
  for (const key of ['DATABASE_URL', 'API_KEY', 'TEST_EMAIL']) {
    if (!process.env[key]) throw new Error(`缺必需环境变量: ${key}`);
  }
}
```

**11）setup project + dependencies**（共享登录态）：

```typescript
projects: [
  { name: 'setup', testMatch: /.*\.setup\.ts/ },
  {
    name: 'chromium',
    use: { ...devices['Desktop Chrome'], storageState: '.auth/user.json' },
    dependencies: ['setup'],
  },
  {
    name: 'firefox',
    use: { ...devices['Desktop Firefox'], storageState: '.auth/user.json' },
    dependencies: ['setup'],
  },
];
```

**12）两者结合**（globalSetup 起服务/迁移 + setup project 造认证）：

```typescript
export default defineConfig({
  globalSetup: require.resolve('./global-setup'),
  globalTeardown: require.resolve('./global-teardown'),
  projects: [
    { name: 'setup', testMatch: /auth\.setup\.ts/ },
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'], storageState: '.auth/user.json' },
      dependencies: ['setup'],
    },
  ],
});
```

## 来源标注

- 判据 = 测试工程通行原则（globalSetup vs setup project vs worker fixture、并行隔离、DB 迁移/快照/每 worker DB、服务等待、Docker Compose、环境变量、反模式），工具无关。
- 命令 = 取自 Playwright Test runner globalSetup/globalTeardown/projects API；具体参数以配置代码为准，不写死。