# React 应用测试（frameworks/react）

## 判据（why）
- 测 DOM 而非内部状态：`page.evaluate(() => store.getState())` 会把测试耦合到实现，React 升级即红。
- 状态正确性由 UI 呈现证明：context（主题/语言/权限）与全局 store（Redux/Zustand）的变更必须能在跨页跳转后观察到。
- 客户端路由是 React Router 的职责，服务端路由是 Next.js 的职责，两者的断言方式不同，不可混用。
- 自定义 Hook 只能通过它驱动的 UI 观察，Playwright 无法直接调用 Hook；纯计算逻辑归单元测试。
- 表单库（react-hook-form/Formik）对 Playwright 透明：操作 DOM 即可，无需感知库的存在。
- Portal 组件（modal/tooltip/dropdown）渲染在父 DOM 之外，但 Playwright 看到的是整个文档，因此按角色定位即可。
- 错误边界只捕获渲染期错误，事件处理器与异步代码里的错误不归它管。

**为什么测 DOM 而不测内部状态**：内部状态（store、hook 返回值）是实现细节，测试一旦直接读它，耦合对象就从"用户可见行为"变成"框架内部结构"——React 升级、状态库替换甚至一次无行为变化的重构都会让测试变红，红的理由与质量无关。测 DOM 则把断言钉在用户真正能感知的表面：状态改对了必在 UI 显形，显形对了必是改对了。中间多了一个可被独立观察的证据面，绿/红都可归因。

**为什么客户端路由与服务端路由断言不可混用**：两者的失败形态完全不同——客户端路由错了是"URL 变了但视图没变"（整页刷新缺失、状态残留），服务端路由错了是"请求根本没到对的页面"（整页导航、文档结构变化）。用一方的断言方式测另一方，会把一类错误测成假绿：例如对服务端导航用等 URL 变化的断言，客户端跳转同样满足，却漏掉"整页未刷新"这一关键判据（本篇做法里用 window 标记专门验这一条）。先判路由归属，再选断言，是避免假绿的第一步。

**为什么 Hook 的断言次数必须跑生产构建**：严格模式下 effect 在开发期故意双跑（挂载—卸载—再挂载），是框架的防错设计而非缺陷。dev 下断言"接口只调一次"测的不是你的防抖逻辑，而是框架这张安全网，必然红且红得无信息。生产构建不双跑，次数断言才真正测到业务逻辑本身——同一条断言换个构建模式含义就不同，这是 React 语境特有的判据陷阱。

## 做法（how）
- 配置（Vite）：`testDir: './tests'`、`baseURL` 指向 dev server 端口、`webServer.command` 在 CI 下先 build 再 preview、非 CI 下 `reuseExistingServer`；`projects` 至少覆盖桌面 Chromium 与一台移动设备。
- CRA 与 Vite 的差异要落到配置上：默认端口、构建产物目录、生产预览命令、环境变量前缀四者都不同，照抄另一套的命令会起不来。
- 主题切换：`page.getByRole('switch', { name: 'Enable dark theme' }).click()` 后断言 `html` 的 class，再跳到另一页复断一次，证明状态是全局的而非页面局部的。
- 购物车计数：用 `page.getByTestId('cart-badge')` 作为唯一观测点，加购后断言 `toHaveText('1')`，跳转后复断一次。
- 登录态：断言 `Login` 链接由可见变隐藏、用户名文本出现，而不是去读 store。
- 路由：点链接后 `page.waitForURL('/inventory')`，再用 `page.evaluate` 写入的 window 标记验证 SPA 未整页刷新；query 参数变化断言标题；嵌套路由断言父标题与二级标题同时可见；`page.goBack()`/`goForward()` 断言 URL 序列；受保护路由断言被重定向到登录页；未知路径断言 404 标题。
- Hook 观测：`page.route('**/api/query*', ...)` 收集请求，用 `pressSequentially` 逐字输入后断言列表条数与调用次数上限，证明防抖生效。
- 分页组件：断言「Page 1 of 10」，点 Next 后断言第 2 页，点 Previous 回到第 1 页且按钮 disabled。
- 表单：空提交断言必填提示；`fill` 后 `blur()` 断言即时校验；密码强度断言 class 在 invalid/valid 间切换；成功提交断言跳转与欢迎语；把提交接口 `route` 延迟后断言按钮进入禁用态。
- Portal：modal 断言 `getByRole('dialog')` 可见且焦点落在 Cancel；Escape 关闭；tooltip 用 `hover()` 后断言可见、鼠标移开后断言隐藏；下拉菜单断言 `menu` 可见、点菜单项后隐藏；toast 断言出现后带 timeout 断言自动消失。
- 错误边界：`route.fulfill` 返回 `widgets: null` 触发崩溃，断言兜底文案、Retry 按钮与导航仍可见；Retry 第二次返回正常数据，断言恢复。
- 组件测试（实验特性）：独立 `playwright-ct.config.ts` 指定 `ctPort`，用例用 `mount(<Stepper initial={0} />)`，断言交互与回调收到的值序列、边界禁用。
- 严格模式：dev 下 effect 会跑两次，不要在 dev 模式断言接口调用次数；要断言次数就跑生产构建。
- 懒加载：`Suspense` 路由点入后直接断言标题可见（Playwright 自动等待），不要加固定 sleep。
- 内存泄漏：监听 `console` 的 warning 文本里是否含 `unmounted`，走完「进面板→设置→后退→档案」后断言数组为空。

## 来源（source）
- React 官方文档（context、Strict Mode、Suspense、错误边界、`createPortal`）。
- React Router 文档（路由配置、`useNavigate`、受保护路由）。
- react-hook-form 与 Formik 文档（校验时机与提交状态）。
- Playwright 官方文档（`getByRole`、`toHaveText` 自动重试、`page.route`、`experimental-ct-react`）。
- 实践来源：本仓库 `references/Web自动化测试/core/locator-and-waiting.md`、`core/assertions-and-waiting.md`、`testing-patterns/forms-validation.md`、`testing-patterns/component-testing.md`、`core/test-architecture.md`。