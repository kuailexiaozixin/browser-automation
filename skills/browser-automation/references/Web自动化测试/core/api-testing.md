# API 自动化测试（直接测接口，不经过浏览器渲染）

## 判据（why，工具无关）

**API 测试与 Web UI（E2E）测试是互补的两种类型，不是替代关系**。判据是"用能给出信心的最低成本测试"：

- **API 测试测什么**：状态码、响应契约（字段/类型/schema）、数据完整性、鉴权与权限、错误路径、幂等性、边界值。它直接发 HTTP 请求，不渲染页面、不执行前端 JS——因此**快、稳、适合大量 CRUD 与回归**。
- **E2E 测什么**：跨页会话、真实用户路径、布局/视觉、前端交互逻辑、无障碍——这些必须开浏览器，**API 测试覆盖不了**。
- **何时用 API 测试**：纯数据 CRUD、数据驱动校验、后端回归、需要构造 UI 难以到达的状态。
- **何时必须回到 E2E**：涉及登录会话流转、页面跳转、前端渲染结果、视觉与交互——API 返回 200 不代表页面正确显示。
- **组合而非二选一**：同一功能常用 API 测试覆盖数据分支、E2E 覆盖关键用户路径；E2E 过程中也可用 API 直接铺设前置数据（比走 UI 快）。
- **测自己的服务，mock 第三方**：端到端价值在验证自己的前后端真实协作；外部依赖（支付/邮件/限流）才 mock——与 `test-strategy.md` 的 mock 边界一致。
- **响应断言要对契约**：不只断 `status=200`，还要断响应体结构、关键字段值与错误码分支；只看"没报错"会漏掉契约漂移。
- **鉴权与机密**：令牌通过请求头/运行时注入，不写死在用例里；导出的会话/凭据按机密对待。

**为什么 API 测试与 E2E 是互补而非替代、断言必须对契约**：两者测的失败面正交——API 测试绕开渲染层，直达状态码、响应结构、鉴权分支与幂等性，快而稳，适合大量 CRUD 与回归；E2E 测跨页会话、真实路径与前端渲染，API 返回 200 绝不代表页面把数据正确显示出来。拿 API 测试替代 E2E，会漏掉所有"后端对了、前端显示错了"的缺陷；拿 E2E 替代 API 测试，为验证数据分支去走 UI 是用最贵的方式测最便宜的问题。断言只看 `status=200` 同理不成立：契约漂移（字段改名、类型变了、错误码分支悄悄合并）时状态码仍是 200，只有对着契约断结构与字段值，漂移才会在测试里现形而不是在线上。

**为什么令牌运行时注入、且写操作要回读**：写死在用例里的令牌随环境轮换立刻失效，且机密一旦进版本库就无法收回——运行时注入让用例本身不持有秘密，环境变量或上下文配置才是机密的唯一落点，轮换时只换一处。写操作只断返回 200 不够：服务端可能接受了请求却没落库、或落库的是另一份数据，POST 后 GET 回读核对状态与字段，把"请求成功"与"数据真的写对了"分开验收——前者是链路通，后者才是数据对。

## 工具做法（how，命令形态）

七件套里有三条"主动发 API 请求"的路径，按场景选一条：

**1）独立脚本：`request.newContext()`（Playwright 库的 APIRequestContext）**——适合脱离浏览器、批量调接口：

```js
import { request } from '<playwright 模块>';
const ctx = await request.newContext({ baseURL: '<baseURL>', extraHTTPHeaders: { /* 公共头 */ } });
const r = await ctx.get('/api/items', { params: { name: 'x' } });   // GET + query
r.status(); r.ok(); await r.json(); r.headers();                    // 状态/结构/头断言
await ctx.post('/api/items', { data: { /* JSON body */ } });        // POST 创建
await ctx.put('/api/items/<id>', { data: { /* ... */ } });          // PUT 全量更新
await ctx.patch('/api/items/<id>', { data: { /* ... */ } });        // PATCH 部分更新
await ctx.delete('/api/items/<id>');                                // DELETE
await ctx.get('/api/protected', { headers: { Authorization: '<token>' } }); // 按请求带鉴权
await ctx.dispose();
```

`baseURL`、`extraHTTPHeaders` 让路径与公共头只写一次；`params` 生成 query；`data` 发 JSON。断言读 status / ok / json() / headers()。

**2）结构化用例：Test runner 的 `request` fixture**——适合写进自动化测试套件（自带断言与报告）：

```js
test('接口契约', async ({ request }) => {
  const r = await request.get('<url>');
  expect(r.status()).toBe(200);
  expect(r.ok()).toBeTruthy();
  const body = await r.json();
  expect(body).toHaveProperty('<关键字段>');
});
```

`create/readback` 校验写操作：POST 拿到 id → GET 回读确认；鉴权与错误码分别断言（无令牌 401、带令牌 200）。

**3）已开会话里顺手发：`run-code` 里的 `page.request`**：适合在 UI 流程中直接铺数据或查接口：

```
playwright-cli -s=<session> run-code "async page => { const r = await page.request.get('<url>'); return { status: r.status(), body: await r.json() }; }"
```

**观测已发请求（不是主动发）**：`requests` / `request <n>` / `request-headers <n>` / `request-body <n>` / `response-body <n>` 用于看浏览器已经发出的请求，配合 E2E 验证"页面确实按预期发了请求、带对了 payload"——这是 API 测试与 E2E 的接合点。

**chrome-devtools-mcp 补位**：需要在 E2E 流程里按资源类型过滤请求、看请求/响应体详情时，用 `list_network_requests { pageId, resourceTypes? }` 与 `get_network_request { pageId, reqid }`；`evaluate_script { pageId, function }` 可在页面上下文发起 `fetch` 并读回结果。这些是**观测/页面内取数**，不替代独立的 API 请求上下文；`pageId` / `reqid` 现读、不写死。

## 来源标注

- 判据 = 测试金字塔与契约测试的通行原则（用最低成本测试给出信心、API 与 E2E 互补、测自己的服务 mock 第三方、断言契约而非仅状态码），工具无关。
- 命令 = 取自 Playwright 库（`request` / APIRequestContext）、Playwright Test runner（`request` fixture）、playwright-cli（`run-code` / `requests` / `request` 系列）的命令面；参数以所用版本实时帮助为准，占位值现读不写死。
- 与 `test-strategy.md`（类型选型与 mock 边界）、`auth-reuse.md`（登录态复用）、`runtime/network.md`（E2E 中观测网络）互补：本篇专注"主动发接口请求做测试"，其余各司其职。
