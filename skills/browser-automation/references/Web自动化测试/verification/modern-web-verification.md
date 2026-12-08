# 前端改动的浏览器验证（布局偏移 / 减弱动效 / 配色 / 对话框焦点）

## 判据（why，工具无关）

- **静态规则与真实渲染是两回事**：前端规范/静态扫描只能告诉你"该怎么写"，不能告诉你"写出来是否生效"。判据：**每条应用的规则，必须在真实浏览器里有一条对应的检查并有证据**，没有浏览器检查的规则算未验证。
- **先取基线再改**：改 UI 之前先对同一地址量一次（数值或快照），改后再量一次；没有基线就无法判断"是否变好"。
- **布局偏移（CLS）**：用 Core Web Vitals 的 "good" 阈值 0.1 作为及格线，且必须低于改前基线；用带缓冲的 `layout-shift` 观察器读取累计值，并忽略 `hadRecentInput` 的位移（用户主动交互引起的位移不算布局偏移）。
- **减弱动效（prefers-reduced-motion）**：在同一元素上、两种偏好下读同一个计算样式属性（如 `transitionDuration` / `animationName`）对比。判据是"值按规范变化"——若规范只要求去掉缩放、保留淡入，时长应从正常值降到一个较短值而非 0；两种偏好下完全相同，说明样式表根本没响应该偏好。计算样式看不到过渡过程本身，需补录影像才能让人比较。
- **配色（prefers-color-scheme）**：在 dark / light 下分别读背景色等计算样式并截图；判据是"颜色确实不同且符合规范"（如 `color-scheme` 让表单控件与滚动条一起适配）。注意两个偏好是分别设置的：设其中一个可能把另一个重置，要测组合就显式同时设。
- **对话框焦点与惰性**：模态对话框打开时，其余页面应变为 inert——从无障碍树里消失、焦点移入对话框、背景点击被拦截、按 Esc 关闭后焦点回到触发元素。四条分别验：打开后的快照只列对话框内控件（否则背景仍可达）；活动元素在对话框内；点击背景应失败（被遮挡）；关闭后活动元素回到触发器。
- **报告口径**：每条规则一行（规则 / 检查方式 / 结果 / 证据），引用真实输出与截图路径；没有检查覆盖的明确标注"未验证"并说明原因，**不得仅因代码符合规范就判为通过**。

**为什么"静态规则与真实渲染是两回事"、必须各配一条浏览器检查**：规范/静态扫描只覆盖"书写是否符合约定"，不覆盖"写出来在浏览器里是否真的生效"。两端都可能脱节：书写对了但被更具体的选择器覆盖、生效了但媒体查询写错只在部分视口触发。判据钉死"每条应用规则都有一条真实渲染的检查且有证据"，没有的标"未验证"——把"代码看着对"和"跑起来对"分成两件事，是全篇的底线。

**为什么先取基线再改、没有基线就无法判"是否变好"**：单次读数只能说明"现在是这样"，说明不了"改好还是改坏"。布局偏移这类指标尤其依赖基线——阈值 0.1 只是及格线，判据还叠加"低于改前基线"，没有同地址的改前量就无法判断改进。基线也迫使"改的是同一个对象"，否则读数是两个不同页面的差异而非改动的效果。

## 工具做法（how，七件套命令形态）

工具：playwright-cli（七件套之一）。会话用 `-s=<session>` 命名。示例地址 `<页面地址>` 用项目自带的开发/预览服务器。

**1）基线（改前）与布局偏移（改后）**：用带缓冲的性能观察器读取累计 CLS（忽略用户交互后的位移）：

```
playwright-cli -s=<session> goto <页面地址>
playwright-cli -s=<session> run-code "async page => { await page.reload(); return await page.evaluate(() => new Promise(res => { let total=0; const o=new PerformanceObserver(list=>{for(const e of list.getEntries()){ if(!e.hadRecentInput) total+=e.value; }}); o.observe({type:'layout-shift',buffered:true}); setTimeout(()=>{o.disconnect(); res(String(total));},1500); })); }"
```

对同一地址在改动前后各跑一次，比较数值。

**2）减弱动效**：设置偏好 → 读计算样式 → 清除偏好 → 再读，对比：

```
playwright-cli -s=<session> set-reduced-motion reduce
playwright-cli -s=<session> eval "() => matchMedia('(prefers-reduced-motion: reduce)').matches"
playwright-cli -s=<session> eval "() => getComputedStyle(document.querySelector('<元素选择器>')).transitionDuration"
playwright-cli -s=<session> clear-reduced-motion
```

**3）配色**：设置明暗偏好 → 读背景色/配色属性 → 截图，再切另一偏好重复：

```
playwright-cli -s=<session> set-color-scheme dark
playwright-cli -s=<session> eval "() => matchMedia('(prefers-color-scheme: dark)').matches"
playwright-cli -s=<session> eval "() => getComputedStyle(document.body).backgroundColor"
playwright-cli -s=<session> screenshot --filename <绝对路径>/account-dark.png
playwright-cli -s=<session> set-color-scheme light
playwright-cli -s=<session> screenshot --filename <绝对路径>/account-light.png
```

恢复：`clear-color-scheme`。（偏好各自独立，需同时测就显式设置多组。）

**4）对话框焦点与惰性**：按四判据顺序验证：

```
playwright-cli -s=<session> click <打开对话框的按钮>
playwright-cli -s=<session> snapshot                  # 惰性：只应列对话框内控件
playwright-cli -s=<session> eval "() => document.activeElement && (document.activeElement.id || document.activeElement.tagName)"  # 初始焦点在对话框内
playwright-cli -s=<session> click <背景元素>           # 应失败：被对话框遮挡
playwright-cli -s=<session> press Escape
playwright-cli -s=<session> eval "() => document.activeElement && document.activeElement.id"  # 焦点回到触发器
```

**5）WebMCP 工具发现**：页面若注册了 WebMCP 工具，先列出再判断是否可直接用于任务：

```
playwright-cli -s=<session> webmcp-list
```

**补位：chrome-devtools-mcp（需要 Lighthouse 审计 / 计算样式来源 / 性能 trace 归因时）**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集，经 MCP 客户端调用；`pageId` / `uid` 取自实时页面列表与快照，不写死。以下三样是 playwright-cli 不具备的重量级补位：

- `lighthouse_audit { pageId, mode, device?, outputDirPath? }`：跑 Lighthouse，给出无障碍 / 最佳实践 / SEO 等分类评分与**失败审计项清单**（含说明与命中节点）。`mode` 取 `navigation`（整页加载审计）或
`snapshot`（当前状态审计）；`device` 取 `desktop` / `mobile`。适合把"无障碍/SEO
是否达标"一次性量化，而不是逐条手查。
- `get_css_styles { pageId, uid, computedProperties? }`：按 `uid` 读取某元素的**计算样式 + 来源样式表 + 继承链**（如来自 user agent stylesheet 还是页面规则）。比只 eval 一个计算值更能解释"样式为何如此"，用于配色/动效验证的证据。
- `performance_start_trace { pageId, reload?, autoStop?, ignoreCache?, filePath? }` + `performance_stop_trace { pageId, filePath? }` +
`performance_analyze_insight { pageId, insightSetId, insightName }`：录制性能 trace 并产出 insight（按导航分段，每段有 `insightSetId`）。`autoStop` 为真时 start 即完成录制并直接返回摘要（此时不要再调
stop，否则报"无活动 trace"）；为假时须显式 stop。用于 LCP/CLS 等 Core Web Vitals
的归因分析，比自建观察器更适合定位瓶颈。
- `emulate { pageId, colorScheme?, prefersReducedMotion?, forcedColors?, prefersContrast? }`：集中设置明暗、减弱动效、强制颜色、对比度，适合一次跑多组偏好组合。

**命令参数来源**：playwright-cli 命令以其 `--help` 为准；上述补位工具以 chrome-devtools-mcp 工具面为准（`mode` / `types` 等枚举值以实时工具面为准）。

## 来源标注

判据 = Chrome 现代 Web 指南的"改完必须在真实浏览器验证"原则与 Core Web Vitals / 无障碍的通行判据，工具无关；命令 = 取自 playwright-cli 命令面；Lighthouse 审计 / 计算样式来源 / 性能 trace 归因的补位工具取自 chrome-devtools-mcp 工具面，参数以实时帮助 / 工具面为准。
