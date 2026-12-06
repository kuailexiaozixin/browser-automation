# 测试注解与组织（skip / fixme / fail / slow / steps / custom）

## 判据（why，工具无关）

**注解让测试可读、可控、可追踪**：不用注解的测试套件，CI 里全跑、失败难查、标记不清。核心判据：

**为什么用注解而不是 `if (!ready) return`**：`if` 分支是代码级早退，报告里看不出「这条为什么没跑」、无法筛选、也无法统计已知缺陷数；注解是测试框架的一等公民——进报告、可按 type 筛选、可统计、与工单号挂钩。判断标准：只要「不跑/反判/标记慢」是有意为之且会长期存在，就用注解把它显性化，不留给读代码的人猜。

- **skip**：功能暂不适用（环境/平台/未实现） ⇒ 不跑，直接标记。
- **fixme**：已知缺陷需排查 ⇒ 不跑，但保留追踪（如关联工单号）。
- **fail**：预期会失败（追踪已知 bug） ⇒ 跑，若意外通过 ⇒ 测试失败（说明 bug 已修，需清理注解）。
- **slow**：耗时远超常规 ⇒ 自动 3× 超时，CI 报告里显著标记；或显式 `test.setTimeout(ms)`。
- **steps**：长流程拆解 ⇒ 报告里可按步骤看失败点；嵌套步骤可回滚到子步骤层。
- **自定义注解**：`testInfo.annotations.push({type, description})` 把优先级、工单号、责任人挂上去，报告里可筛选。

**反模式**：不写注解全跑（CI 慢、报告乱）；用 `if (!ready) return` 代替注解（不可筛选、不进报告）；slow 不加注解（超时掩盖真慢）。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）skip（不执行）**：

```
test.skip("feature not implemented", async ({ page }) => { /* 不跑 */ });

// 条件 skip
test("webkit only", async ({ page, browserName }) => {
  test.skip(browserName !== "webkit", "WebKit only");
});

test("not on CI", async ({ page }) => {
  test.skip(!!process.env.CI, "CI 环境跳过");
});

// 整个 describe skip
test.describe("Admin features", () => {
  test.skip(({ browserName }) => browserName === "firefox", "Firefox bug");
  test("admin dashboard", async ({ page }) => { });
});
```

**2）fixme（已知缺陷，不执行但追踪）**：

```
test.fixme("broken after refactor", async ({ page }) => { });

test("flaky on CI", async ({ page }) => {
  test.fixme(!!process.env.CI, "CI flakiness - ticket #123");
});
```

**3）fail（预期失败，执行并反向判定）**：

```
test("known bug", async ({ page }) => {
  test.fail();
  // 若这里通过了 ⇒ 测试判为失败（说明 bug 已修，需清理 fail）
});

test("fails on webkit", async ({ page, browserName }) => {
  test.fail(browserName === "webkit", "WebKit rendering bug #456");
});
```

**区别速查**：

| 注解 | 执行? | 典型场景 |
|---|---|---|
| `test.skip()` | 否 | 功能不适用/未实现/环境不符 |
| `test.fixme()` | 否 | 已知缺陷、关联工单、待排查 |
| `test.fail()` | 是 | 预期失败、追踪 bug、防止意外修复被忽略 |

**4）slow（慢测标记）**：

```
test("large data import", async ({ page }) => {
  test.slow(); // 自动 3× 默认超时
});

test("video processing", async ({ page, browserName }) => {
  test.slow(browserName === "webkit", "WebKit video 慢");
});

// 显式超时
test("very long", async ({ page }) => {
  test.setTimeout(120_000); // 2 分钟
});

test.describe("Integration", () => {
  test.describe.configure({ timeout: 60_000 }); // 整块 60s
});
```

**5）steps（流程分步）**：

```
test("checkout flow", async ({ page }) => {
  await test.step("Add item", async () => {
    await page.goto("/products");
    await page.getByRole("button", { name: "Add to Cart" }).click();
  });

  await test.step("Checkout", async () => {
    await page.getByRole("link", { name: "Cart" }).click();
    await page.getByRole("button", { name: "Checkout" }).click();
  });
});
```

嵌套步骤（子步骤回滚）：

```
await test.step("Fill form", async () => {
  await test.step("Personal", async () => { ... });
  await test.step("Security", async () => { ... });
});
```

步骤返回值（链式）：

```
const orderId = await test.step("Create order", async () => {
  await page.goto("/checkout");
  await page.getByRole("button", { name: "Place Order" }).click();
  return await page.getByTestId("order-id").textContent();
});
await test.step("Verify", async () => {
  await page.goto(`/orders/${orderId}`);
});
```

Page Object 里用步骤：

```
async fillShippingInfo(address, city) {
  await test.step("Fill shipping", async () => {
    await this.page.getByLabel("Address").fill(address);
    await this.page.getByLabel("City").fill(city);
  });
}
```

**6）自定义注解（报告里可筛选）**：

```
test("important", async ({ page }, testInfo) => {
  testInfo.annotations.push({ type: "priority", description: "high" });
  testInfo.annotations.push({ type: "ticket", description: "JIRA-123" });
  testInfo.annotations.push({ type: "owner", description: "alice" });
});
```

**注解夹具**（统一风格）：

```
export const test = base.extend<{ annotate: { ticket: (id) => void; priority: (l) => void } }>({
  annotate: async ({}, use, testInfo) => {
    await use({
      ticket: (id) => testInfo.annotations.push({ type: "ticket", description: id }),
      priority: (level) => testInfo.annotations.push({ type: "priority", description: level }),
    });
  },
});

// 用法
test("with fixture", async ({ annotate }) => {
  annotate.ticket("JIRA-123");
  annotate.priority("high");
});
```

## 来源标注

- 判据 = 测试框架通行原则（skip/fixme/fail 分型、slow 标记、steps 分层、自定义注解可筛选），工具无关。
- 命令 = 取自 Playwright Test runner 注解 API；具体参数以测试代码为准，不写死。