# 测试标签（test tags）

## 判据（why，工具无关）

**标签让测试可按维度筛选执行**：CI 里 PR 只跑 @smoke，主干跑全量，nightly 跑 @regression——没有标签就只能全跑或全不跑。核心判据：

- **标签按维度组织**：速度（@fast/@slow）、优先级（@critical/@p0/@p1/@p2）、类型（@smoke/@regression/@e2e）、功能域（@auth/@payments/@settings）、流水线阶段（@pr/@nightly/@release）、健康状态（@flaky/@wip/@quarantine）、环境（@local/@staging/@prod）、团队（@team-frontend/@team-backend/@team-qa）。
- **标签写在 details 对象，不写在标题**：`test("name", { tag: "@smoke" }, async ({ page }) => {})`，不要 `test("name @smoke", ...)`。
- **describe 块可继承标签**：`test.describe("group", { tag: "@admin" }, () => { ... })`，块内用例自动带 @admin。
- **过滤用 --grep / --grep-invert**：`--grep @smoke` 跑带标签的；`--grep-invert @slow` 排除；`--grep "@fast|@smoke"` 或；`--grep "(?=.*@e2e)(?=.*@critical)"` 与。
- **config 里可设默认过滤**：`grep: /@smoke/`、`grepInvert: /@flaky/`；project 级也可设。
- **反模式**：每用例 5+ 标签（难维护）；命名不一致；漏 @ 前缀；标签含义重叠；不用标签（只能全跑）；标签写在标题里（难解析）。

**为什么标签按维度组织、而不是随手打**：标签的价值在"按一个维度筛出一组用例"——速度/优先级/类型/功能域/阶段各自是一个正交维度，CI 的筛选（PR 跑 @smoke、nightly 跑 @regression）依赖的就是"一个维度对应一个筛选意图"。随手打（同一用例既 @smoke 又 @flaky 又 @auth 又 @payments…）让每个维度都混入别的意图，筛选出来的集合不再等于"你想跑的那组"，标签退化成装饰品。

**为什么标签写 details 对象、不写标题**：写在标题（`"name @smoke"`）时，@ 是普通文本，grep 匹配的是字符串子串——"user smoke test" 也会命中 `@smoke` 的模糊匹配、拼错一个字母就漏；写 details（`{ tag: "@smoke" }`）是结构化字段，过滤器按精确标签匹配，不会误伤标题里恰好含该词的用例。可解析性直接决定筛选的可靠性。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）基本标签**（details 对象）：

```
test("test login", { tag: "@fast" }, async ({ page }) => {
  await page.goto("/login");
});

test("test dashboard", { tag: "@slow" }, async ({ page }) => {
  await page.goto("/dashboard");
});
```

**2）describe 块标签**（继承）：

```
test.describe("admin features", { tag: "@admin" }, () => {
  test("admin dashboard", async ({ page }) => { /* 带 @admin */ });
  test("admin settings", { tag: ["@slow", "@critical"] }, async ({ page }) => {
    /* 带 @admin, @slow, @critical */
  });
});
```

**3）运行带标签的测试**：

```
npx playwright test --grep @fast        # 跑 @fast
npx playwright test --grep-invert @slow # 排除 @slow
```

**4）逻辑组合**：

```
npx playwright test --grep "@fast|@smoke"                    # 或
npx playwright test --grep "(?=.*@fast)(?=.*@critical)"      # 与
npx playwright test --grep "@api" --grep-invert "@slow"      # 排除
```

**5）config 级过滤**：

```typescript
export default defineConfig({
  grep: /@smoke/,
  grepInvert: /@flaky/,
});
```

**6）project 级过滤**：

```typescript
projects: [
  { name: "smoke", grep: /@smoke/ },
  { name: "regression", grepInvert: /@smoke/ },
  { name: "critical-only", grep: /@critical/ },
]
```

**7）环境级过滤**：

```typescript
const isCI = !!process.env.CI;
export default defineConfig({
  grep: isCI ? /@smoke|@critical/ : undefined,
  grepInvert: isCI ? /@flaky/ : undefined,
});
```

**8）标签组织示例**：

| 类别 | 标签 | 用途 |
|---|---|---|
| 速度 | @fast, @slow | 执行时间分类 |
| 优先级 | @critical, @p0, @p1, @p2 | 业务重要性 |
| 类型 | @smoke, @regression, @e2e | 套件分类 |
| 功能 | @auth, @payments, @settings | 功能域分组 |
| 状态 | @flaky, @wip, @quarantine | 测试健康追踪 |
| 环境 | @local, @staging, @prod | 目标环境 |
| 团队 | @team-frontend, @team-backend, @team-qa | 团队归属 |

**反模式对照**：

| 反模式 | 问题 | 正解 |
|---|---|---|
| 每用例 5+ 标签 | 难维护 | 限 2-3 个相关标签 |
| 命名不一致 | 过滤混乱 | 建立命名约定 |
| 漏 @ 前缀 | 过滤不匹配 | 始终 @ 前缀 |
| 标签含义重叠 | 分类模糊 | 定义清晰语义 |
| 不用标签 | 只能全跑 | 按类型/优先级/功能打标签 |
| 标签写标题 | 难解析 | 用 details 对象 |

## 来源标注

- 判据 = 测试标签通行原则（维度组织、details 对象、继承、过滤语法、config/project 级、反模式），工具无关。
- 命令 = 取自 Playwright Test runner 标签 API；具体参数以测试代码为准，不写死。