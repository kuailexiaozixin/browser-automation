# Vue 应用测试（frameworks/vue）

## 判据（why，工具无关）

测 Vue 应用的原则是**通过用户可见行为证明状态正确，不耦合组件内部**：

- **v-model 是标准 HTML 事件，不是特殊机制**：`v-model` 在组件上编译为一个值 prop（`modelValue`，Vue 3.4+ 由 `defineModel()` 宏生成）加一个更新事件（`update:modelValue`）；落到原生表单元素上，就是标准的 `input`/`change` 事件。因此 Playwright 用 `fill` / `check` / `selectOption` 就会自动触发双向绑定，**不需要也不应该去调用 Vue 内部 API**。
- **断言绑定结果，不断言绑定过程**：填完输入框后断言页面上依赖该值的可见结果（文本、列表、按钮可用态），而不是去读组件实例或 store —— 后者把测试钉死在实现上，组件重构即红。
- **Pinia / Vuex 状态由 UI 证明**：全局 store 的变更要能在跨页跳转后仍观察到，才算真正全局；直接读 store 不能证明用户看到了什么。
- **组件测试走 story gallery + mount**：Playwright 从 **1.62** 起组件测试改为框架无关的 stories 模型——`fixtures.mount()` 导航到你自己的 story gallery 页面（暴露 `window.mount()` / `window.unmount()`），按 story id 渲染，返回根 Locator；旧的实验性 `@playwright/experimental-ct-vue` 包已不再发布。返回的 Locator 带 `update(props)`（同 story 换 props、保留组件状态）与 `unmount()` 两个方法；story id 可经生成的 `Stories` 注册表做类型检查。组件内部要断言的值，由 story 写进隐藏表单的 `data-testid` 输入，测试用 `toHaveValue()` 读回（web-first 自动重试）。
- **何时用组件测试、何时用 E2E**：纯交互组件（表单控件、数据表、下拉）适合组件测试；强依赖 Pinia/Router/后端数据的流程用 E2E。

**为什么操作走标准 HTML 事件、不碰 Vue 内部 API**：`v-model` 在原生表单元素上落到标准 `input`/`change` 事件，Playwright 的 `fill`/`check`/`selectOption` 触发的事件与真实用户输入完全等价，双向绑定随之更新。走真实事件路径=测的就是用户那条路；若去调组件实例或手动 emit `update:modelValue`，等于绕过真实输入机制，测试通过不代表用户那样操作也通过。

**为什么断言绑定结果、不断言绑定过程**：读组件实例或 store 把测试绑死在实现上——换个 store、重构组件内部，测试就红，但用户看到的其实没变。断言"填完之后依赖该值的可见结果"（文本/列表/按钮可用态），验证的是行为契约而非内部结构，实现怎么改都不影响。Pinia/Vuex 同理：store 变更要在跨页跳转后仍能观察到，才算真正全局，直接读 store 证明不了用户看到什么。

## 做法（how，七件套命令形态）

工具：playwright-cli（七件套之一）与 Playwright Test runner（用例/组件测试）。选择器与命令形态以实时帮助为准，值为占位、现读不写死。

**1）v-model 文本输入**：`playwright-cli -s=<session> fill "<输入框>" "<值>"`，然后 `eval` 或 `snapshot` 读回依赖该值的可见结果。Playwright 的 `fill` 触发 `input` 事件，等价 `v-model` 的更新。

**2）v-model 复选框 / 下拉**：`check "<复选框>"`、`selectOption "<下拉>" "<值>"` 分别触发 `change` / `input` 事件，双向绑定随之更新；断言联动的可见状态。

**3）自定义组件的 v-model**：组件内部是 `modelValue` prop + `update:modelValue` 事件。测试只操作 DOM（点按钮、填原生 input）、断言父组件呈现的值；不要去触发 `update:modelValue` 事件本身。

**4）组件测试（Test runner 的 `mount` fixture，需 1.62+）**：用例 `test('...', async ({ mount }) => { const c = await mount('<story-id>'); await c.getByRole('button').click(); await expect(c.getByTestId('model')).toHaveValue('1'); await c.update({ count: 2 }); /* 保留状态重渲染 */ await c.unmount(); })`。story 把要观察的值写进隐藏 `data-testid` 输入；查询从返回的根 Locator 起作用域（`c.getByRole(...)`），不从 page 起——这是 stories 模型与旧 CT 包的关键差别。

**5）declaration/platform**：组件测试需一个自托管的 story gallery 页面暴露 `window.mount()` / `window.unmount()`；`baseURL` 指向它。这是框架特有一部分，其余断言能力来自 Playwright Test runner。

**补位：chrome-devtools-mcp**

当需要在浏览器里即时核对 v-model 更新后的 DOM/事件状态时，chrome-devtools-mcp 的 `take_snapshot`（读 ARIA 树）、`evaluate_script`（读可见值）、`list_network_requests`（若绑定触发请求）提供观测补位；命令与参数以自身工具面为准。

## 来源标注

判据来自 Vue 官方文档（组件 `v-model`、`defineModel()`、编译为 `modelValue`/`update:modelValue`）与 Playwright 组件测试文档（`fixtures.mount()` + story gallery、旧实验 CT 包已移除），工具无关；命令取自 playwright-cli / Playwright Test runner 命令面，参数以实时帮助为准。框架特定部分需目标 Vue 项目作为验证上下文。
