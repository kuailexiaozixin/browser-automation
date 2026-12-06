# 抓取框架的可迁模式（framework patterns）

> 本篇汇总爬虫抓取中**工具无关的通行模式**与七件套内的做法。只记录本技能能实现的判据与命令；不在本技能范围内的能力一律不写。与生命周期主线（`01`–`07`）的关系：本篇是"模式速查"，具体步骤回查对应阶段篇。

## 判据（why，工具无关）

**一、抓取器三档选择（静态 → 动态 → 隐身，逐级升级）**
- 档 1「静态 HTTP」：简单页面、博客、新闻，直接 HTTP 请求最快；
- 档 2「浏览器渲染」：现代 Web App、动态内容、中等反爬，用真实浏览器执行 JS；
- 档 3「受保护页面」：遇到反爬/验证拦截时，按 `逆向/cdp-detection-surface.md` 的整体一致配置与只读自检处理，不逐字段伪造。
- 判据：**不确定时从档 1 起，失败或空内容再逐级升到档 2、档 3**，不要一上来就用最重的。这与 `01-analysis.md` 的"静态优先"和 `04-crawl.md` 的"渲染自适应"一致。

**二、元素自适应重定位（adaptive，抗站点改版）**
- 首次选中元素时**记录它的稳定属性**（可见文本、data-id、邻近锚点），而非只存一条 CSS 路径；
- 此后原选择器失效（站点改版换 class/加包裹层）时，按记录的属性在同类元素里找**相似度最高**的那个——文本相同、data-id 相同优先。
- 判据：**选择器会断，语义属性不易断**；多候选回退（稳定标识 → 语义文本 → 结构）比单点押注稳。典型情形：元素原本用 `#p1` 定位，站点改版后 id 变成 `data-id`，按记录的元素文本重定位仍能找到同一元素并取到相同值。

**三、主内容提取（readability，去噪取正文）**
- 文章页取正文时，先剥掉导航/页脚/侧栏/脚本/样式（`<nav>/<footer>/<aside>/<script>/<style>`），再取剩余文本——比整页 innerText 干净，喂给 LLM/RAG 省 token。
- 判据：**先去噪再提取**，不靠脆弱的正文 CSS 类。

**四、结构化提取（类 SQL 查询 DOM）**
- 多字段、带过滤/排序的提取，用"从元素数组映射出结构化对象"的方式（等价 `SELECT id,title,price FROM article WHERE ...`），一次拿到 `{id,title,price}` 数组，而非逐字段多次查询。
- 判据：**结构化提取用一次映射出对象数组**，字段来自真实 DOM，缺失值显式留空、不臆造。

**五、交互前后快照对比（auto-diff）**
- 每次会改变页面的操作后，重新取快照并与操作前对比，只看变化部分；元素引用（ref）**视为一次性**——任何交互、导航、tab 切换后都重新取，不跨操作复用。
- 判据：**"我点了"不等于"生效了"，靠前后快照 diff 证明**；长页面用视口分页读、用 grep 定位，不整棵快照倾倒（可能数十 KB）。

**六、输出格式由目标决定**
- 同一份数据按消费方输出不同形态：JSON（结构化）、CSV（表格）、Markdown（文档）、纯文本（喂 LLM）；扩展名或显式 `--format` 决定，不写死一种。
- 判据：**抓取与产出解耦**，先拿结构化数据，再按用途渲染。

**七、Windows shell 引号规避**
- 复杂 JS/SQL 含嵌套引号时，内联 `--sql "..."` / `eval "..."` 在 Windows 常被转义破坏。用**从文件加载**（`@file`）、**stdin 管道**、**base64 编码**三种方式传表达式，避免内联。
- 判据：**复杂表达式走文件/stdin/base64，不内联**；PowerShell 的 `@file` 要加引号（未加引号的 `@` 是 splatting 操作符）。

**八、会话是一个整体身份（identity-as-a-unit）**
- 一次抓取的身份 = cookie + IP/代理 + 请求头 + 指纹**绑在一起**，被封时应作为整体一起退役、一起换，而不是只换其中一个字段——只换 cookie 而 IP/指纹不变，仍会被关联识别。
- **用户日常浏览器是天然的整体真实身份**：扩展模式连到它时，真实指纹/真实 cookie/真实历史彼此自洽，是所有"身份"里最难被识别的一种；需要把它用于编程场景时，导出其存储状态（见 `Web自动化测试/core/auth-reuse.md`）再导入。
- 判据：**身份整体一致 > 局部拼接**；优先复用真实浏览器的整体身份，而不是在干净实例里拼字段。

**九、虚拟滚动的内容捕获（DOM 回收感知）**
- 无限滚动/虚拟列表只渲染视口附近元素，滚过的会被回收——一次性读 DOM 会漏掉大部分内容。
- 判据：**边滚边累积**：每滚一段就读当前可见项、用集合按文本/id 去重累积，直到滚动不再产生新内容或到达上限；不假设首屏 DOM 就是全部。

**十、够了就停（信息充分即收敛）**
- 定向抓取不必抓完整个站：先定义"要回答什么"，边抓边判断信息是否够，**够了就停**——省时、省请求、少触发风控。
- "够不够"是**语义判断，交 Agent**：技能只负责取回候选页面/链接与结构化数据，是否充分由 Agent 依任务目标裁决；不把主观充分性写成脚本规则。

**十一、按 URL 模式分流配置**
- 一批 URL 往往类型不同（文档页/API/普通页），需要不同抓取与提取策略。判据：**按 URL 模式匹配配置**（如文档走静态+Markdown、`*/api/*` 走 JSON、其余走渲染+提取），命中第一条为止，末条为兜底。
- 用标准库模式匹配自造，不引第三方；模式与配置的对应关系写在规则里、随任务调整。

**为什么框架先分档、再谈细节**：三档的成本与保真度差一个量级以上——静态直读几乎零成本但拿不到渲染后内容，真实浏览器最保真但慢且重。同一任务若不先判定"这一步需要哪一档"，默认上最重档就是用最贵的手段解决问题：慢、耗资源、还更容易在行为层留痕。判据"能静态就不渲染、够用即停"本质是保真度够用原则：每升一档都要有上一档读回的证据（数据缺失/结构不稳）背书，而不是一上来就按最难的页面形态设计管线。

**为什么身份必须整体退役、不能拼字段**：封禁判定看的是信号一致性而非单个字段。cookie 还在、IP 换了、指纹没变——服务端看到的是"同一设备换了出口"，关联识别照样成立，等于只花了换 IP 的成本却没买到新的身份。整体退役（cookie+IP+头+指纹一起换）才真正切断关联链；反过来，日常浏览器天然整体自洽，所以它是最难识别的身份——拼接字段的"干净实例"在一致性上天然吃亏，先拼后补每个字段都是在给关联识别递线索。

## 工具做法（how，七件套命令形态）

**三档升级 + 静态直读**：静态页用 `python scripts/run.py crawler crawl` 或 curl；需 JS 用 `playwright-cli -s=<s> goto` + `eval`；隐身档按 `逆向/cdp-detection-surface.md` 的整体一致配置，不逐字段伪造。

**adaptive 重定位**（`playwright-cli ... eval`，先在旧版记录属性、新版按相似度找）：
```
playwright-cli -s=<s> eval "() => { const el=document.querySelector('#p1'); return {text:el.querySelector('h3').textContent}; }"
# 改版后：原选择器失效则按记录的文本在同类元素里找
playwright-cli -s=<s> eval "() => { let el=document.querySelector('#p1'); if(!el) el=[...document.querySelectorAll('article')].find(e=>e.querySelector('h3')?.textContent==='<记录文本>'); return el?.textContent; }"
```

**readability 去噪取正文**：
```
playwright-cli -s=<s> eval "() => { const c=document.body.cloneNode(true); c.querySelectorAll('nav,footer,aside,script,style,header').forEach(e=>e.remove()); return c.innerText.replace(/\\s+/g,' ').trim(); }"
```

**结构化提取（类 SQL）**：
```
playwright-cli -s=<s> eval "() => [...document.querySelectorAll('article')].map(a=>({id:a.id||a.getAttribute('data-id'),title:a.querySelector('h3')?.textContent}))"
```

**auto-diff + ref 时效**：`playwright-cli -s=<s> snapshot` 操作前后各取一次对比；每次交互后重新 snapshot，不复用旧 ref。视口分页用大页面的分段读，`find <regex>` 在快照里定位。

**输出格式**：结构化数据用 `python scripts/run.py table-extract --input rows.json --format both --out result`（出 .json/.csv/.meta.json）；抓取结果 `crawler crawl --out` 落 JSONL。

**shell 引号规避**：复杂 JS 用 `playwright-cli run-code --filename <file>` 从文件加载；或用 base64/stdin（PowerShell 里 `@file` 路径加引号）。

**会话整体身份**：优先扩展模式连用户日常浏览器（见 `Web自动化测试/core/auth-reuse.md` 的"把扩展里的真实登录态搬到编程场景"）；需要多身份轮换时用多个隔离会话，被封的整体退役。

**虚拟滚动边滚边累积**：
```
playwright-cli -s=<s> run-code "async page => { const seen=new Set();
  for(let k=0;k<上限;k++){ const rows=await page.locator('<滚动容器选择器> .行').allTextContents();
    rows.forEach(r=>seen.add(r));
    await page.locator('<滚动容器选择器>').evaluate(el=>el.scrollTop=el.scrollHeight);
    await page.waitForTimeout(150); }
  return {count:seen.size, items:[...seen]}; }"
```

**按 URL 模式分流**（标准库 `fnmatch` 自造）：
```python
import fnmatch
RULES=[('*docs*','static+markdown'),('*/api/*','api+json'),('*','render+extract')]  # 末条兜底
def pick(url):
    for pat,cfg in RULES:
        if fnmatch.fnmatch(url,pat): return cfg
```

**够了就停**：技能只把候选页/链接与结构化数据取回（用上面各条 how），是否充分由 Agent 依任务目标判断后决定是否继续入队——不把充分性写死成脚本阈值。

**补位：chrome-devtools-mcp**

chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集：`take_snapshot`（AXTree）/ `evaluate_script`（readability 与结构化提取）/ `list_network_requests`（抓接口）作为 CLI 之外的即时补位，`pageId` 现读不写死。

## 来源标注

判据来自抓取的通行模式（三档升级、属性自适应、正文去噪、结构化映射、快照 diff、shell 转义规避、会话整体身份、虚拟滚动累积、信息充分即收敛、URL 模式分流），工具无关；how 全部落在七件套（playwright-cli / Playwright core / Python 标准库 / 自带 crawler、table-extract 工具 / chrome-devtools-mcp）内，命令形态以实时帮助为准。充分性判断交 Agent，技能只做取数与读回；产品级实现不写入本技能依赖。
