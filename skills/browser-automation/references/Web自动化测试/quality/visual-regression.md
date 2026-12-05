# 视觉回归测试（visual regression）

## 判据（why，工具无关）

- **先消除噪声再比图**：动态内容（时间、随机 ID、广告）和动画是视觉 diff 的头号噪声源。截图前要掩蔽易变区域、禁用 CSS 动画（并等 JS 动画稳定），否则"失败"全是假阳性。
- **掩蔽而非删除**：用遮罩盖住易变区域，保持布局不变；删掉元素会让整页重排，diff 反而更大。
- **阈值容忍微小差异**：字体抗锯齿、亚像素渲染会让不同环境差几个像素；设合理的 pixel 阈值，而不是追求 0 差异。
- **环境必须一致**：基线要在与 CI 相同的 OS/浏览器/字体下生成，否则跨平台差异必然失败；基线随代码提交、由固定环境产出。
- **按项目分基线**：不同浏览器渲染不同，每个浏览器/项目应有自己的基线快照。
- **只在有价值处用**：功能断言已覆盖的关键元素不必都做视觉回归；快照太多会变成维护负担。
- **更新要审阅**：快照更新（`--update-snapshots`）会重设基线，必须逐张审阅 diff，确认是有意变更而非掩盖回归。

## 工具做法（how）

工具：Playwright Test runner（七件套之一）。API 与参数以所用版本为准。

**1）视觉断言**：`await expect(page).toHaveScreenshot('name.png', { mask: [locator], animations: 'disabled', threshold: 0.2 })`；元素级用 `locator.toHaveScreenshot(...)`。

**2）掩蔽与动画**：`mask` 接受定位器数组；`animations: 'disabled'` 让工具注入 CSS 把动画/过渡时长归零并等待完成；JS 驱动动画需先等稳定态。

**3）全页 vs 元素**：页面级 `toHaveScreenshot` vs 元素级 `locator.toHaveScreenshot`；按需选，元素级更聚焦。

**4）更新基线**：`npx playwright test --update-snapshots` 重设基线；报告里会并排显示 expected/actual/diff。

**5）CI 一致**：用固定镜像/字体生成基线；跨平台提交对应平台的快照。

**补位：chrome-devtools-mcp（截图参数微调）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` / `uid` 现读不写死。它的 `take_screenshot` 支持 `omitBackground`（透明背景）、按 `uid` 截单元素、`format`/`quality`——作为视觉基线之外的即时截图补充；正式的基线比对仍以 Test runner 的截图断言为准。

## 来源标注

判据 = 视觉回归的噪声消除、阈值容忍、环境一致、分项目基线与快照治理原则，工具无关；命令 = 取自 Playwright Test runner 的截图断言与 CLI，参数以所用版本/实时帮助为准；cdm 补位取自其工具面。