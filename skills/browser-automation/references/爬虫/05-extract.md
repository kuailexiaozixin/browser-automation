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

## 工具做法（how，七件套命令形态）

**静态页字段提取**（自带工具箱 `crawler extract`，支持 #id/.class + 正则 + stdin）：
```
python scripts/run.py crawler extract --file <page.html> --selectors '#id,.class' --regex 'price=\$(\d+)'
cat <page.html> | python scripts/run.py crawler extract --selectors '#id'
```

**渲染页结构化提取**（playwright-cli eval）：
```
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('<选择器>')].map(e => ({...}))"
# CSS 选不到时按文本/属性过滤
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('<标签>')].filter(el => <条件>).map(el => el.textContent.trim())"
# 列表→详情两阶段：取稳定 id 数组
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('[data-id]')].map(e => e.dataset.id)"
```

**行数据规范化 + 覆盖度**（自带工具箱 `table-extract`，completeness 恒为 unknown，不假设完整）：
```
playwright-cli -s=<session> eval "() => [...].map(...)" | python scripts/run.py table-extract --out <前缀>
```

**补位：chrome-devtools-mcp**：需要把页面整体转 Markdown/快照辅助提取时用 `take_snapshot`；需要核对某字段取值背后的请求响应用 `get_network_request`；`pageId` 现读、不写死。

## 来源标注

判据 = 通用数据提取方法论（选择器/Markdown/LLM 递进、多候选回退、列表详情两阶段、字段即校验），工具无关；命令 = 取自自带工具箱 `crawler` / `table-extract`、playwright-cli、chrome-devtools-mcp 命令面，参数以实时帮助为准。
