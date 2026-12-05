# 截图（screenshot）

## 判据（why，工具无关）

- **两套像素坐标系**：页面布局与点击坐标用 CSS 像素；截图文件用的是图像像素。高 DPI 屏上图像像素 = CSS 像素 × 设备像素比（DPR）。因此"截图里量到的位置"要除以 DPR 才是可点击的 CSS 坐标，否则按比例错位。先用脚本读出 `devicePixelRatio` 是换算前提。
- **默认够用、按需高清**：默认按 CSS 像素截图，尺寸可控、便于阅读；需要看清细节（如小字、细线）时才用设备像素的高清截图，代价是文件更大。
- **全页只在必要时用**：视口截图对应首屏；只有确认要看首屏以下的内容时才截全页，因为全页图很长、可能过大。
- **截图是证据，不能伪造**：截图必须来自真实页面当前状态，不要事后拼接或重放来制造"更干净"的结果。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（七件套之一，`-s=<session>` 命名会话）。

**1）默认截图（CSS 像素）**：

```
playwright-cli -s=<session> screenshot --filename=<绝对路径>/shot.png
```

默认按 CSS 像素截图（`scale: 'css'`），尺寸可控。

**2）高清截图（设备像素）**：

```
playwright-cli -s=<session> screenshot --filename=<绝对路径>/shot_hires.png --hires
```

`--hires` 切换到设备像素（`scale: 'device'`），适合看清小字/细线。

**3）全页截图**：

```
playwright-cli -s=<session> screenshot --filename=<绝对路径>/shot_full.png --full-page
```

`--full-page` 截取整页（`fullPage: true`），仅在需要首屏以下内容时使用。

**4）先读 DPR 再决定是否换算坐标**：

```
playwright-cli -s=<session> eval () => ({w: innerWidth, h: innerHeight, dpr: devicePixelRatio})
```

该表达式一次读出视口宽、高与设备像素比。`dpr` 即 DPR；DPR 因机器、显示器与缩放而异，务必现读、不要写死倍率。需要页面标题时可用 `eval () => ({title: document.title, w: innerWidth, dpr: devicePixelRatio})` 一并读取。

**补位：chrome-devtools-mcp（需要透明背景 / 元素级精确截图时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` 取自实时页面列表、`uid` 取自快照，均不写死。

- `take_screenshot { pageId, uid?, format?, quality?, fullPage?, omitBackground?, filePath? }`：`omitBackground` 得到透明背景图；给 `uid` 只截该元素；`format` / `quality` 控制体积（有损格式更小）；`filePath` 落盘。参数取自其工具面。

**命令参数来源**：`screenshot` 的 `--filename` / `--full-page` / `--hires` 及 `eval` 均以 `playwright-cli screenshot --help` 等命令面为准；`take_screenshot` 以 chrome-devtools-mcp 工具面为准。

## 来源标注

- 判据性质：CSS 像素与设备像素的关系、全页/视口取舍、截图不可伪造——均为浏览器渲染与图像处理通用原理，工具无关。
- 命令来源：`screenshot` 及其参数、`eval` 读 DPR，取自 playwright-cli 命令面；透明背景 / 元素截图补位工具 `take_screenshot` 取自 chrome-devtools-mcp 工具面。参数均以工具实时帮助 / 工具面为准。
