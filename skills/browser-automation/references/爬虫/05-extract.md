# 提取阶段：递进提取、选择器兜底、字段校验、结构化输出（lifecycle ⑤）

> 爬虫生命周期：①分析 → ②定规则 → ③搭环境 → ④抓取 → ⑤提取 → （全程⑥保障） → ⑦验证交付。本篇是第 ⑤ 步。

## 判据（why，工具无关）

抓取拿到页面后，"怎么把目标字段准确取出来"是独立一环。判据是**按成本递进、多策略兜底、取完即校验**。

**提取策略递进（成本从低到高）**：
1. **选择器优先**：CSS / XPath / 文本 / 正则，无需 LLM，快且确定；固化成 schema 复用。
2. **Markdown 化**：页面转干净 Markdown（去导航/页脚/广告），适合喂 LLM / RAG；结构化字段用 schema 提 JSON。
3. **LLM 兜底**：规则提取不了的非结构化内容才用 LLM 按 schema 提取——成本最高，放最后。

**多策略兜底，而非单点押注**：站点会改版，单一选择器一断全盘皆输。
- **选择器多候选回退**：先试稳定标识（id/testid）、再试语义（文本/角色）、最后结构（CSS 路径）；逐个 `count()`，第一个命中即用，全不命中则明确报错。
- **列表 + 详情两阶段**：先抓列表项的稳定 id，再按 id 取详情，避免依赖脆弱的整页文本。
- **多种选择手段并用**：CSS 表达不了时用 JS 按文本/属性过滤，再不行按"第几个匹配元素"精细化。

**字段提取后即校验**：数量、必填字段、格式——对不上就报警，不静默产出空数据。

**为什么按成本递进、确定性策略排前**：三条路径的成本与确定性完全不同。选择器是确定性规则，一次写好可对全站复用且结果可复跑验证；Markdown 化要做一遍清洗与结构重组；LLM 提取每次调用都花钱、耗时且输出不可复现。把贵的放前面会让绝大多数步骤用最贵的方式干最便宜的活——先用选择器把能固化的部分固化下来，剩下的长尾才值得动用下一级，成本与可靠性两头都对。

**为什么先取稳定 id、再进详情取字段**：整页文本是最脆弱的载体——列表页的顺序、文案、广告位任何一处变化都会污染按位置或按全文匹配的结果。稳定 id 是站点自己的键，改版时id 与字段的对应关系远比页面布局稳定。先把 id 集落盘再逐个取详情，每一步的失败范围都被限定在单个对象里，某条详情取空不会连带整批作废。

**为什么取完就要校验而不是攒到交付时**：提取错误的代价随环节后移而放大——攒一批错数据去交付，对方才发现字段缺失时整批要重抓重提。数量、必填与格式在取完时校验，能把"选择器失效"这类问题定位在源头当场修；静默产出空数据则把失败推迟到最难溯源的环节，还会让下游误以为"目标本就没有"，这是最贵的一种假绿。

**为什么"Playwright 能解析 HTML"这句话要拆成两半说**：能解析的是它驱动的浏览器引擎，不是 Playwright 本身。Playwright 是驱动层，只经协议控制浏览器；页面加载、HTML 解析、DOM 构建与 JS 执行全是 Chromium/WebKit/Firefox 引擎在做的。所以"解析"只有三条成立路径：①导航加载后读活 DOM（`page.content()` 返回的是当前 DOM 的序列化即 doctype + `documentElement.outerHTML`，定位器查询的也是一棵已建好的树）；②`page.setContent(html)` 把现成字符串喂进页面帧由浏览器解析；③`page.evaluate()` 里借页面原生 API（`DOMParser`、`innerHTML=`）。三条路的解析者始终是浏览器。反过来，脱离浏览器要 Playwright 单独当解析器是不成立的——`evaluate()` 跑在页面上下文，服务端库（如 JSDOM）带不进去，已渲染好的页面再在服务端重解析纯属冗余。判据：要"浏览器眼中的 DOM"（JS 注入后、容错修正后）走上面三条路；只是对一段静态字符串取字段、不需要渲染语义，用轻量解析器（parse5/cheerio/parsel）即可，别为了解析而起浏览器。

## 工具做法（how，七件套命令形态）

**静态页字段提取**（自带工具箱 `crawler extract`，支持 #id/.class + 正则 + stdin）：
```
python scripts/run.py crawler extract --file <page.html> --selectors '#id,.class' --regex 'price=\$(\d+)'
cat <page.html> | python scripts/run.py crawler extract --selectors '#id'
```

**渲染页结构化提取**（playwright-cli eval；`content()`／定位器读的是活 DOM，须等渲染稳定后再取，读早了拿到初始 HTML 外壳）：
```
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('<选择器>')].map(e => ({...}))"
# CSS 选不到时按文本/属性过滤
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('<标签>')].filter(el => <条件>).map(el => el.textContent.trim())"
# 列表→详情两阶段：取稳定 id 数组
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('[data-id]')].map(e => e.dataset.id)"
# 现成 HTML 字符串按浏览器规则解析：setContent 是 Playwright API（非 CLI 命令），走库代码
# page.setContent(html); page.locator('<选择器>').innerText()
```

**行数据规范化 + 覆盖度**（自带工具箱 `table-extract`，completeness 恒为 unknown，不假设完整）：
```
playwright-cli -s=<session> eval "() => [...].map(...)" | python scripts/run.py table-extract --out <前缀>
```

**补位：chrome-devtools-mcp**：需要把页面整体转 Markdown/快照辅助提取时用 `take_snapshot`；需要核对某字段取值背后的请求响应用 `get_network_request`；`pageId` 现读、不写死。

## 来源标注

判据 = 通用数据提取方法论（选择器/Markdown/LLM 递进、多候选回退、列表详情两阶段、字段即校验），工具无关；命令 = 取自自带工具箱 `crawler` / `table-extract`、playwright-cli、chrome-devtools-mcp 命令面，参数以实时帮助为准。
