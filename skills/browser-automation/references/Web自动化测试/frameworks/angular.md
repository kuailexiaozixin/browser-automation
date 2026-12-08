# Angular 应用测试（frameworks/angular）

## 判据（why，工具无关）

测 Angular 应用（尤其用 Angular Material）的原则是**只用面向用户的稳定契约定位，不碰框架内部产物**：

- **避开 Angular 内部属性**：`_ngcontent-*`、`_nghost-*`、`ng-reflect-*` 是 Angular 编译/调试产物，每次构建都可能变，不能进选择器。
- **Material 组件有 ARIA，用 role 定位**：MatSelect 实现 **ARIA combobox 1.2 模式**，触发器是 `combobox`、弹出的 popup 是 `role="listbox"`、选项是 `option`；MatDialog 默认 `role="dialog"`（可配 alertdialog），打开时焦点自动落在第一个可 tab 元素、关闭后焦点归还触发者、Esc 默认关闭。MatTable 用 `grid/table`。用 `getByRole` 既稳又贴近用户感知；避免 `.mat-mdc-button` / `.mat-option` 这类版本间会变的 CSS 类。断言弹窗时可直接验 `dialog` 角色与焦点落点。
- **CDK Overlay 无需特殊处理**：dialog / select / autocomplete / menu 渲染到 body 级的 `cdk-overlay-container`，看着像"脱离组件树"，但 Playwright 看到的是整个文档，直接 `getByRole('dialog')` / `getByRole('option')` 即可，不需要进 iframe 或切上下文。
- **harness 思想移植到 E2E**：Angular 官方推荐 component harness（通过受支持 API 与组件交互、隔离 DOM 内部变化）。E2E 里对应的做法是把 Material 组件当黑盒、走 role 与可见状态断言，把重复交互封装成页面对象方法。
- **变更检测会自动完成**：harness 在动作后自动触发变更检测并等待 fixture 稳定；E2E 里 Playwright 的自动等待与 web-first 断言承担了等价角色，不需要手动 sleep 等 Angular 渲染。

**为什么只用"面向用户的稳定契约"定位、避开框架内部产物**：`_ngcontent-*` / `_nghost-*` / `ng-reflect-*` 是 Angular 编译/调试产物，每次构建都可能变，进选择器等于把测试绑死在"某次构建的内部实现"上，下次改版选择器就全断。稳定契约（role + 无障碍名、可见文本）对应的是"用户看到什么"，与内部结构解耦，改 DOM 层级也不影响。

**为什么 Material 组件优先走 role、把组件当黑盒**：MatSelect/MatDialog/MatTable 等实现 ARIA 模式（combobox/listbox/option、dialog、grid），`getByRole` 既稳又贴近用户感知；而 `.mat-mdc-button` / `.mat-option` 这类 CSS 类版本间会改，靠它们定位会把测试绑在组件库的具体实现上。把组件当黑盒、走 role 与可见状态断言（harness 思想），DOM 内部怎么改都不影响测试——这是"稳定"与"脆弱"的分界。

## 做法（how，七件套命令形态）

工具：playwright-cli（七件套之一）与 Playwright Test runner。选择器与命令以实时帮助为准，值为占位、现读不写死。

**1）mat-select 下拉**：`snapshot` 里确认 combobox 的 aria-label；`click "role=combobox[name='主题']"` 展开，再 `click "role=option[name='深色']"` 选中，断言 combobox 文本更新。选项出现在 CDK overlay，但用 `role=option` 直接可见。

**2）mat-autocomplete**：`fill` 输入框后，`snapshot` 断言 `role=option` 的建议项可见，点选后断言输入框值。

**3）mat-dialog**：点触发按钮后，`getByRole('dialog')` 定位弹窗，断言其中文本、可断言焦点落在第一个可 tab 元素；在弹窗内点 Cancel/Confirm，断言弹窗隐藏（默认 Esc 也关闭）。若业务关闭后触发元素已不存在，Material 无法自动归还焦点——这是已知边界，需业务自行处理，不必在测试里强求。

**4）mat-table 排序 / 分页**：点 `role=columnheader` 后断言其 `aria-sort` 属性（升序/降序）；读 `role=cell` 的文本列表断言顺序；分页用 `role=combobox[name='每页条数']` 选值后断言范围文本。

**5）避开内部属性**：写选择器时先问"用户能看到它的角色/文本吗"——能则用 role/text/label；不要用 `_ngcontent` / `ng-reflect` / `.mat-mdc-*`。

**6）变更检测等待**：用 web-first 断言（`toHaveText` / `toBeVisible`）自动重试 Angular 渲染，不用固定 sleep；需要等接口时等具体响应或 URL。

**补位：chrome-devtools-mcp**

即时排查 Material 组件的可访问性树与 overlay 结构时，chrome-devtools-mcp 的 `take_snapshot`（看 role/aria）、`evaluate_script`（读可见状态）提供观测补位；以自身工具面为准。

## 来源标注

判据来自 Angular 官方文档（component harness、避免内部属性）与 Angular Material 组件库（ARIA 契约、CDK overlay）及 Playwright locators 文档（role 优先），工具无关；命令取自 playwright-cli / Playwright Test runner 命令面，参数以实时帮助为准。框架特定部分需目标 Angular 项目作为验证上下文。
