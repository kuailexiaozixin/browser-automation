# 迭代式验证与交付门禁（QA signoff loop）

## 判据（why，工具无关）

改完代码就"跑一下看看"不够——交付前要有一套覆盖清单驱动的验证闭环，三类质量各自独立通过才算完成。

- **覆盖清单先于验证**：验收范围来自三处——用户明确请求、页面可见的控件/状态/对外声明、探索过程中新发现的项。验证按清单逐条走，而不是临时抽查；探索出新控件/新状态要补进清单并覆盖后才能交付。
- **三类质量独立门禁**：功能正确、视觉质量、视口适配必须**各自通过**，一个通过不蕴含另一个。功能过了不代表视觉没问题；某个视口看着好不代表最小视口不溢出。
- **功能 QA 用真实控件**：签核要基于真实用户输入（点击/键盘/触摸/填充），至少跑通一条端到端关键流程并确认**可见结果**，而不只是读内部状态。用脚本注入/改写状态可以帮助布置场景，但不计入签核输入。可翻转控件要测完整循环（初始→改变→回到初始）。脚本检查通过后，再做一段 30–90 秒的正常探索，不用预设路径。
- **视觉 QA 与功能分离**：用同一份覆盖清单，逐条核对每个"用户可见声明"在其应有的状态下被看过；先看初始视口（核心承诺若首屏看不清就是缺陷），再看所有必需区域、交互后的状态、过渡中的状态；区分"技术上存在"与"清晰可感知"（对比度弱、被遮挡、被裁切都算视觉失败）。
- **视口适配独立检查**：对最低支持视口（未定义则取一个较小但真实的尺寸）单独做一轮视觉检查；窗口类应用要先在**启动时的尺寸与位置**下检查，再手动调整。
- **改完怎么复现要选对路径**：仅渲染层改动→刷新现有页面/窗口；主进程、预加载、启动代码改动→重启应用；对进程归属或启动代码有新疑问→重启而不是猜。
- **签核清单**：功能路径真实输入通过、覆盖对照清单显式列出（含有意排除项）、视觉覆盖整个相关界面、每条可见声明都有对应截图、视口检查通过、探索环节完成、截图判读与数值指标冲突时先查清（可见裁切不能被滚动指标否决）、执行了清理或明确保留会话。

## 工具做法（how）

工具：playwright-cli（会话用 `-s=<session>`）与 Playwright Test runner（版本以第一项检测为准）；chrome-devtools-mcp 作为补位。

**1）功能 QA——真实控件交互 + 读回可见结果**

```
playwright-cli -s=<session> click <target>
playwright-cli -s=<session> eval "() => document.querySelector(<sel>).textContent"
```

`click`/`fill`/`press` 走真实输入；`eval` 只读回可见结果做确认，不作为签核输入。`run-code` 里可用 `locator.click()`、`page.keyboard`、`expect` 断言串起关键流程。

**2）视觉 QA——viewport 截图 + 稳定后取图**

```
playwright-cli -s=<session> screenshot --filename=<路径>
playwright-cli -s=<session> screenshot <target> --filename=<路径>
playwright-cli -s=<session> run-code "async page => { await page.waitForTimeout(<短暂稳定>); ... }"
```

默认 viewport 截图用于签核，全页截图作为辅助；动画导致画面不稳时先等界面稳定再截取正在评估的画面。

**3）视口适配——resize + 计算样式 + 偏好模拟**

```
playwright-cli -s=<session> resize <宽> <高>
playwright-cli -s=<session> eval "() => getComputedStyle(<元素>).backgroundColor"
playwright-cli -s=<session> set-reduced-motion reduce
```

在目标视口下读计算样式、看元素是否溢出；媒体偏好分别设置，测组合时显式同时设。

**4）结构化签核**：用 Test runner 把上述检查写成用例，按清单逐条对应；覆盖分级与缺口记录见 `coverage-rubric.md`。

**补位：chrome-devtools-mcp**

chrome-devtools-mcp 是本技能工具集内的 MCP 工具集，经 MCP 客户端调用；`pageId`/`uid` 现读不写死。

- `take_snapshot { pageId, verbose? }`：取带 uid 的无障碍树快照，核对控件/状态是否与覆盖清单一致，比只看截图更能发现"存在但不可达"的控件。
- `get_css_styles { pageId, uid }`：读某元素的计算样式与来源链，判断对比度/裁切问题的成因。
- `emulate { pageId, colorScheme?, prefersReducedMotion?, forcedColors?, viewport? }`：集中设置视觉偏好与视口，做多组合视觉检查。
- `screencast_start { pageId }` / `screencast_stop { pageId }`：需要看过渡态/动画稳定性时录制一段影像，弥补单张截图的不足。

## 来源标注

- 判据 = 迭代式 QA 的通行原则（覆盖清单驱动、功能/视觉/视口三独立门禁、真实控件签核、改后按层选择复现路径、显式签核清单），工具无关。
- 命令 = 取自 playwright-cli 与 chrome-devtools-mcp 的命令面，参数以实时 `--help` 与工具 schema 为准。
