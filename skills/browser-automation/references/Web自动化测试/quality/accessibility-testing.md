# 无障碍测试基础（a11y）

## 判据（why，工具无关）

- **语义先于视觉**：可访问性看的是 DOM 的语义（角色、名称、标签、层级），不是"看起来对不对"。按钮有没有可访问名、图片有没有 alt、表单有没有 label，都能从 DOM 判定。
- **键盘可达是硬指标**：只用键盘（Tab/Shift+Tab/Enter/Esc/方向键）能否走完关键流程，是 a11y 的核心验收；焦点顺序要符合视觉顺序，焦点不能掉进陷阱。
- **模态焦点管理**：对话框打开时焦点应移入、背景应 inert（不可达）、Esc 可关闭、关闭后焦点回到触发元素。
- **跳过链接与地标**：skip link、main/nav 等地标帮助辅助技术跳转，应存在且可用。
- **自动扫描只是起点**：规则扫描（如 axe 类）能抓大量问题，但覆盖不了全部；人工键盘走查与语义核对不可省。
- **对比度与动效偏好**：颜色对比、prefers-reduced-motion、prefers-color-scheme 都属于可访问性范畴，需在对应偏好下验证（见 modern-web-verification.md）。

## 工具做法（how）

工具：Playwright（Test runner/core）与 playwright-cli（七件套之一）。API 与参数以所用版本/实时帮助为准。

**1）读语义属性**：用 `eval`/`evaluate_script` 读元素的 role、aria-label、alt、label 关联，核对可访问名。

**2）键盘走查**：`press_key`（cdm）/ `keyboard.press`（Playwright）模拟 Tab/Enter/Esc；检查焦点落点（`document.activeElement`）。

**3）焦点顺序与陷阱**：连续 Tab 记录 activeElement 序列；模态打开后确认焦点在对话框内、背景不可达。

**4）自动扫描**：若项目引入 a11y 扫描库（专有依赖，需用户自行授权安装），按其 API 跑；本技能不默认引入该依赖。

**5）偏好模拟**：playwright-cli 的 `set-reduced-motion` / `set-color-scheme` / `set-contrast`，或 cdm 的 `emulate`（prefersReducedMotion/colorScheme/forcedColors/contrast）。

**补位：chrome-devtools-mcp（语义快照与样式）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` / `uid` 现读不写死。它的 `take_snapshot` 产出带角色/名称的无障碍树快照、`get_css_styles` 读计算样式——直接用于语义与焦点核对，无需额外依赖。

## 来源标注

判据 = 无障碍测试的语义优先、键盘可达、焦点管理、扫描为起点等原则，工具无关；命令 = 取自 Playwright/playwright-cli 与键盘 API，参数以所用版本/实时帮助为准；cdm 补位取自其工具面（无障碍树快照）。