# 分析阶段：站点分析与取数手法（lifecycle ①）

> 爬虫生命周期：①分析 → ②定规则 → ③搭环境 → ④抓取 → ⑤提取 → （全程⑥保障） → ⑦验证交付。本篇是第 ① 步。

## 判据（why，工具无关）

面对一个站点，先用**最小成本**搞清楚"数据在哪、怎么拿到"，再决定后面所有环节。分析错了，框架再好也抓不到或对不上。

**站点分析四问**（动手前先回答）：
1. 数据在**静态 HTML**里，还是**前端渲染/接口**后才出现？
2. 有没有**分页、无限滚动、"加载更多"**？分别怎么翻页？
3. 需不需要**登录态**？列表页能否直达详情页？
4. 有没有**反爬**（签名、验证码、请求头校验、频率限制）？

**第一个分岔：能不能不开浏览器**。静态页 / 直达 API 直接 HTTP 请求最省；只有必须渲染或必须借登录态时才上浏览器。成熟抓取工具把"静态抓取""浏览器渲染""接口直取"做成可切换模式，正是因为站点差异主要落在这几个维度。

**取数手法优先级（从稳到脆）**：
1. **站点自己的结构化接口**：数据以 JSON 返回、字段稳定——最省最稳；
2. **浏览器上下文里取现成结果**：在已登录的真实浏览器里执行 JS，读取页面已算好的值（如带签名的请求参数、渲染后的数据）——**借结果而不重算**，把"JS 签名算法逆向"降到"会用浏览器"；
3. **语义化 DOM 提取**：按可见文本、角色、稳定 id/testid 取值；
4. **CSS/XPath 结构定位**：最后手段，站点改版最容易断。

**分析产出要可复盘**：把"输入 URL → 数据位置 → 取数手法 → 分页方式 → 风险点"记成一张分析笔记（记入 `site-memory/memory/` 的 reference 笔记，写法见 `site-memory/SKILL.md`）；产物（快照/响应原文）落本地当工作台，不把大段内容塞进上下文。

## 工具做法（how，七件套命令形态）

工具：playwright-cli、Playwright 库、Python 标准库（均属七件套及其运行时）。值一律现读、不写死。

**1）看数据来自 HTML 还是接口**：
```
playwright-cli -s=<session> goto <url>
playwright-cli -s=<session> snapshot                 # 看结构
playwright-cli -s=<session> requests                 # 看加载以来的请求
playwright-cli -s=<session> response-body <序号>      # 看某请求的响应体，判断是否接口出数
```

**2）探测是否需渲染**（同一任务静态判失败再升级）：
```
# 静态抓后看目标选择器是否存在/非空；空则升级浏览器
playwright-cli -s=<session> eval "() => document.querySelector('<选择器>')?.textContent ?? null"
```

**3）两种取数手法**（Playwright 库脚本，`node` 运行）：
```
// 多元素结构化提取（提取所有匹配元素）
await page.locator('<稳定选择器>').allTextContents()
// CSS 选不到时按文本/属性过滤
await page.evaluate(() => [...document.querySelectorAll('<标签>')]
  .filter(el => <条件>).map(el => el.textContent.trim()))
// 借浏览器现成结果（免逆向签名）
await page.evaluate(() => window.<页面已算好的值或函数>())
```

**4）记录分析产物**：把请求原文落盘（standalone 工具 `har-diff` 的输入形态），供后续参数 diff 与回归。

**补位：chrome-devtools-mcp**：需要看某个接口请求的 initiator 调用栈、按资源类型过滤网络、或把页面转快照辅助分析时，用 `list_network_requests` / `get_network_request` / `take_snapshot` / `evaluate_script`；`pageId` 现读、不写死。

## 来源标注

判据 = 通用站点分析与取数方法论（静态优先、借现成结果、手法按稳定性排序、分析可复盘），工具无关；命令 = 取自 playwright-cli 命令面与 Playwright 库 API，参数以实时 `--help` / API 为准；补位工具名与参数取自其工具面。
