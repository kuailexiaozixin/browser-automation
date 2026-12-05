# 滚动与视口（scroll / viewport）

## 判据（why，工具无关）

- **滚动用滚轮/脚本，坐标按 CSS 像素**：页面滚动可通过鼠标滚轮事件实现；滚动量与点击坐标同属 CSS 像素坐标系。
- **隐藏/后台标签滚动失效的根因常是焦点，不是"需要让它可见"**：当标签不在前台时，浏览器可能不响应滚动输入。此时优先尝试启用焦点模拟再滚动，而不是把标签切到前台去打扰用户——"超时"不等于"可以前台化"。仍失败就如实说明限制，不要用脚本自造滚动来假装成功。
- **视口尺寸可读可设、DPR 因机而异**：`innerWidth/innerHeight` 是 CSS 视口尺寸，`devicePixelRatio` 是像素比；都随窗口与显示器变化，必须现读、不要写死。
- **触摸模拟是设备模拟能力**：开启触摸模拟后 `navigator.maxTouchPoints` 反映模拟的触点数；这是模拟移动设备行为，测完按需恢复。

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
