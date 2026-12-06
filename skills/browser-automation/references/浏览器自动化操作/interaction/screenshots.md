# 截图（screenshot）

## 判据（why，工具无关）

- **两套像素坐标系**：页面布局与点击坐标用 CSS 像素；截图文件用的是图像像素。高 DPI 屏上图像像素 = CSS 像素 × 设备像素比（DPR）。因此"截图里量到的位置"要除以 DPR 才是可点击的 CSS 坐标，否则按比例错位。先用脚本读出 `devicePixelRatio` 是换算前提。
- **默认够用、按需高清**：默认按 CSS 像素截图，尺寸可控、便于阅读；需要看清细节（如小字、细线）时才用设备像素的高清截图，代价是文件更大。
- **全页只在必要时用**：视口截图对应首屏；只有确认要看首屏以下的内容时才截全页，因为全页图很长、可能过大。
- **截图是证据，不能伪造**：截图必须来自真实页面当前状态，不要事后拼接或重放来制造"更干净"的结果。

**为什么 DPR 这件事必须每台机器现读**：CSS 像素与图像像素差一个设备像素比，而 DPR 随显示器、系统缩放、浏览器缩放而变（1、1.25、1.5、2 都有）。若把"截图里量到的位置 ÷ 2"写成死公式，在倍率不同的机器上必然错位——坐标换算错一倍，点击落点全偏，除以错的倍率比不除更糟。现读 `devicePixelRatio` 再换算，是把机器差异留在输入端而不是写进公式里。

**为什么默认 CSS 像素够用、高清反而慎用**：证据链里截图的作用多是定位与留档，CSS 像素尺寸小、文件小、便于人肉与模型阅读；高清图的细节增益只在"小字看不清、细线要核对"时才值回票价，而体积随倍率平方增长（DPR=2 时约四倍像素）。无差别全用高清，得到的是更大的文件而非更对的结论——先按需升级，不默认升级。

**为什么全页截图默认不用**：全页图把整段滚动高度拼成一张图，长页面动辄数万像素高，既超阅读与模型处理舒适区，也容易因懒加载、粘性定位出现重复或缺失。视口截图对应"用户当前看到什么"，全页图对应"这一页全部长什么样"——后者只有在确实需要首屏以下证据时才值得，前者才是默认证据形态。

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
