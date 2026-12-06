# 页面对象模型（POM）

## 判断（why，工具无关）

**页面对象把交互逻辑封装进类**：不用 POM 的套件，每个用例内联 20 行 `getByRole/click/fill`，页面改版时每个用例都要改；用了 POM，只改页面对象。核心判断：

- **页面对象代表页面/组件**：`CheckoutPage`、`LoginPage`、`DashboardComponent`，每个负责自己的交互。
- **页面对象里只写操作，不写断言**：断言留在测试用例里，页面对象负责 `getByRole` + `click/fill`，返回值（如 orderId）可返回。
- **页面对象不跨页面**：不要一个类管全部页面，按页面/组件拆，类名对应页面。
- **构造函数接收 page**：`constructor(page)` 传入页面夹具，不用内部 new。
- **反模式**：页面对象里做断言；类名与页面不符；一个类跨多页面；内部自己创建浏览器。

**为什么页面对象里不写断言**：断言写进页面对象，失败点就从用例挪到了被复用的类上——同一个类被十个用例共用时，堆栈里只剩类内部那一行，看不出是哪个用例的期望错、是数据错还是类写错，而且改类会静默改变全部用例的通过率。断言留在用例里，失败信号和用例名一一对应，类只负责稳定到达页面状态这一件事，职责才分得开。

**为什么页面对象不跨页面**：一个类管全部页面听起来省事，但它把"这一步操作属于哪一页"藏掉了。页面改版时本来应只波及对应的页类，跨页大类要把登录、列表、结算全翻一遍；且跨页类的方法会越积越厚，调用方根本分不清某方法是为哪个页面写的。按页面/组件拆，类名即归属，改版时改动面与页面一一对应。

## 工具做法（how）

工具：Playwright Test runner（`@playwright/test`，七件套之一）。命令与参数以其 `--help` 为准，本文不复刻全部参数。

**1）页面对象类**：

```typescript
// pages/checkout.page.ts
export class CheckoutPage {
  constructor(private page: Page) {}

  async fillShippingInfo(address: string, city: string) {
    await this.page.getByLabel('Address').fill(address);
    await this.page.getByLabel('City').fill(city);
  }

  async completePayment(cardNumber: string) {
    await this.page.getByLabel('Card').fill(cardNumber);
    await this.page.getByRole('button', { name: 'Pay' }).click();
  }

  async getOrderId() {
    return await this.page.getByTestId('order-id').textContent();
  }
}
```

**2）在测试里用**：

```
import { test as base, expect } from '@playwright/test';
import { CheckoutPage } from './pages/checkout.page';

type Fixtures = { checkoutPage: CheckoutPage };
export const test = base.extend<Fixtures>({
  checkoutPage: async ({ page }, use) => {
    const checkoutPage = new CheckoutPage(page);
    await use(checkoutPage);
  },
});

test('checkout', async ({ checkoutPage }) => {
  await checkoutPage.fillShippingInfo('123 Test St', 'Test City');
  await checkoutPage.completePayment('4242424242424242');
  await expect(checkoutPage.page.getByText('Order confirmed')).toBeVisible();
});
```

**3）页面对象的做与不做**：

| Do | Don't |
|---|---|
| `page.getByRole(...)` + `click/fill` 操作封装 | 在页面对象里写断言 `expect(...).toBeVisible()` |
| 返回元素值（如 orderId）给用例 | 类跨多页面管理 |
| 构造函数接收 page | 类内自己 `new Page` |
| 按页面/组件拆分类 | 一个类管全部页面 |

## 来源标注

- 判断 = POM 通行原则（页面对象封装交互、不写断言、按页面拆分、构造函数传 page），工具无关。
- 命令 = 取自 Playwright Test runner 测试 API；具体参数以测试代码为准，不写死。