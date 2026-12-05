# 移动端与设备模拟（mobile / emulation）

## 判据（why，工具无关）

- **视口不是设备的全部**：改视口尺寸只模拟了屏幕大小；真正的移动行为还涉及设备像素比、触摸事件、UA、isMobile 标志。按测试目的选择模拟深度。
- **触摸与鼠标是两套事件**：移动端的点击/滑动走触摸事件；用鼠标事件测不出触摸专属行为（长按、多指、惯性滚动）。
- **响应式要跨断点验证**：在多个典型宽度下检查布局与可用性，而不只测一个"手机宽度"。
- **偏好是独立维度**：深色模式、减弱动效、强制颜色、对比度偏好互相独立；测组合时要显式同时设置，设其一可能重置另一个。
- **节流模拟真实网络**：移动场景常伴随慢网，配合网络节流一起测加载态与超时。
- **模拟不等于真机**：设备模拟无法覆盖真机 GPU、字体渲染、系统 WebView 差异；关键场景需在真机复核。

## 工具做法（how）

工具：playwright-cli 与 chrome-devtools-mcp（均为七件套之一）。命令参数以实时 `--help` 为准。

**1）设备模拟**：playwright-cli 的 `open --device '<设备名>'` / `--mobile` 启动移动模拟；config 里设 `isMobile` / `hasTouch` / `deviceScaleFactor`。

**2）视口**：`resize <宽> <高>` 改视口，用于响应式断点验证。

**3）偏好模拟**：`set-color-scheme dark|light`、`set-reduced-motion reduce|no-preference`、`set-forced-colors`、`set-contrast`、`set-media`；各有对应 `clear-*` 复位。

**4）触摸手势**：用 Playwright 的 touchscreen/touch 事件 API（在 `run-code` 或 Test runner 里）模拟 tap/swipe。

**5）网络节流**：playwright-cli `network-state-set offline/online`，cdm `emulate.networkConditions` 设 Slow 3G 等。

**补位：chrome-devtools-mcp（集中式设备模拟）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` 现读不写死。它提供 `emulate { pageId, viewport, colorScheme, prefersReducedMotion, forcedColors, contrast, networkConditions,
cpuThrottlingRate, userAgent, extraHttpHeaders, geolocation }`，可一次设置多项模拟——适合"同时测深色+减弱动效+慢网"的组合场景；`resize_page` 单独改视口，`evaluate_script` 读
`navigator.maxTouchPoints`
等实际值核对。

## 来源标注

判据 = 设备模拟的深度选择、触摸与鼠标区分、断点验证、偏好独立、节流配合、模拟边界等原则，工具无关；命令 = 取自 playwright-cli 命令面与 Playwright API，参数以实时 `--help`/所用版本为准；cdm 补位取自其工具面。