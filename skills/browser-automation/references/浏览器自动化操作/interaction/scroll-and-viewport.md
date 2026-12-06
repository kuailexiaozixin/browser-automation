# 滚动与视口（scroll / viewport）

## 判据（why，工具无关）

- **滚动用滚轮/脚本，坐标按 CSS 像素**：页面滚动可通过鼠标滚轮事件实现；滚动量与点击坐标同属 CSS 像素坐标系。
- **隐藏/后台标签滚动失效的根因常是焦点，不是"需要让它可见"**：当标签不在前台时，浏览器可能不响应滚动输入。此时优先尝试启用焦点模拟再滚动，而不是把标签切到前台去打扰用户——"超时"不等于"可以前台化"。仍失败就如实说明限制，不要用脚本自造滚动来假装成功。
- **视口尺寸可读可设、DPR 因机而异**：`innerWidth/innerHeight` 是 CSS 视口尺寸，`devicePixelRatio` 是像素比；都随窗口与显示器变化，必须现读、不要写死。
- **触摸模拟是设备模拟能力**：开启触摸模拟后 `navigator.maxTouchPoints` 反映模拟的触点数；这是模拟移动设备行为，测完按需恢复。

**为什么滚动量与坐标同用 CSS 像素**：页面布局、滚动偏移、点击坐标在同一坐标系里互相引用；若滚动按设备像素计量，DPR≠1 的屏幕上滚动量与元素位置对不齐，滚到的地方和算出来的地方差一个倍率。统一到 CSS 像素，前提是坐标系一致，算术才成立。

**为什么隐藏标签先尝试焦点模拟而不是切前台**：标签不在前台时滚动失效是焦点问题，不是可见性问题。把标签切到前台去"解决"它，治的是现象且打扰真实用户正在看的页面；焦点模拟只补缺失的那一个前提（视作获得焦点），既不动用户面对的界面，又不伪造"看起来滚了"的脚本假动作。模拟在 `finally` 里成对关闭，保证不遗留状态。

**为什么 DPR 必须现读**：DPR 随显示器缩放与窗口跨屏变化，同一台机器多屏之间都不同。把某个数写死进脚本，换台机器、拖个窗口就悄悄错位，截图与坐标全线偏移且不报错。现读现算，倍率永远对应当前渲染表面。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（七件套之一）。

**1）滚轮滚动**：

```
playwright-cli -s=<session> mousewheel 0 600
```

两个参数是水平/垂直滚动量（CSS 像素）。

**2）读视口尺寸与 DPR**：

```
playwright-cli -s=<session> eval () => ({w: innerWidth, h: innerHeight, dpr: devicePixelRatio})
```

一次读出视口宽、高与像素比；DPR 因机器、显示器而异，务必现读、不要写死。

**3）设置视口尺寸**：

```
playwright-cli -s=<session> resize 1280 900
```

参数为宽、高（CSS 像素）。

**4）焦点模拟（隐藏标签滚动失效时用）**：

```
playwright-cli -s=<session> run-code "async page => { const c = await page.context().newCDPSession(page); await c.send('Emulation.setFocusEmulationEnabled', {enabled: true}); try { await page.mouse.wheel(0, 600); } finally { await c.send('Emulation.setFocusEmulationEnabled', {enabled: false}); } }"
```

要点：启用模拟→操作→在 `finally` 里关闭，成对出现、不遗留状态。

**5）触摸模拟**：

```
playwright-cli -s=<session> run-code "async page => { const c = await page.context().newCDPSession(page); await c.send('Emulation.setTouchEmulationEnabled', {enabled: true, maxTouchPoints: 5}); try { return await page.evaluate('() => navigator.maxTouchPoints'); } finally { await c.send('Emulation.setTouchEmulationEnabled', {enabled: false}); } }"
```

`newCDPSession`、`Emulation.*`、`navigator.maxTouchPoints` 都是 `run-code` 内可用的标准 API；`maxTouchPoints` 的取值是模拟所用值，不是固定上限，测完在 `finally` 里关闭。

**补位：chrome-devtools-mcp（需要结构化模拟移动端/网络/CPU/配色对比度时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` 取自实时页面列表，不写死。它把多重设备模拟集中在一个工具里，适合一次设置多项：

- `emulate { pageId, viewport?, colorScheme?, prefersReducedMotion?, forcedColors?, prefersContrast?, networkConditions?, cpuThrottlingRate?, userAgent?,
geolocation?, extraHttpHeaders? }`：一次设置视口、明暗、减弱动效、强制颜色、对比度、网络条件、CPU 节流等。比逐条 CDP
命令更集中；测完按需恢复。
- `resize_page { pageId, width, height }`：设置视口尺寸。
- `wait_for { pageId, text, timeout?, visible? }`：等待指定文本出现/可见，`text` 参数是数组（如 `["加载完成"]`）。

这些是 playwright-cli 没有"集中式模拟工具"时的补位；参数取值以工具面为准。

**命令参数来源**：`mousewheel` / `resize` / `eval` / `run-code` 以 playwright-cli 命令面及 `--help` 为准；补位工具以 chrome-devtools-mcp 工具面为准。

## 来源标注

- 判据性质：滚动坐标、隐藏标签焦点根因、视口/DPR 因机而异、触摸模拟语义——均为浏览器渲染与焦点模型通用原理，工具无关。
- 命令来源：上述命令与代码片段取自 playwright-cli 命令面与其标准 API；集中式设备模拟 / 等待的补位工具取自 chrome-devtools-mcp 工具面。参数均以工具实时帮助 / 工具面为准。
