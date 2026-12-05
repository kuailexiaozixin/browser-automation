# 全程保障：去重、重试、自适应、缓存、变更检测（lifecycle ⑥）

> 爬虫生命周期：①分析 → ②定规则 → ③搭环境 → ④抓取 → ⑤提取 → （**全程⑥保障**） → ⑦验证交付。本篇横跨整个生命周期，不是单独一步。

## 判据（why，工具无关）

"保障"是贯穿全程的韧性零件，决定爬虫在异常与变化面前能否稳住：

**一、指纹去重（请求级）**
- 判重不止 URL 字符串：同一资源可能多个 URL（尾斜杠/参数顺序/跟踪参数）。规范化 URL + 请求指纹（method + 规范化 URL + body 关键字段）联合判重。
- seen 集合与 checkpoint 一起持久化，续爬后不重复。

**二、错误分类与重试**
- **失败分类，不是一律重试**：网络错误（超时/连接失败）可重试；4xx（除 429）通常不重试；429/503 按 `Retry-After` 退避重试。
- **会话轮换与重试分开计数**：代理/会话被封导致的轮换，不计入普通重试上限。
- **封禁检测**：响应出现 "Blocked"/验证页/异常短内容 → 判被封，换会话/IP 重试。
- **抓取通常只读，重试安全**。

**三、元素自适应重定位**
- 站点改版后 CSS 路径失效；用文本、邻近锚点、属性、结构相似度重新定位，不写死 `div > div:nth-child(2)`。
- 记录每个字段的位置线索，改版后按线索重新定位，让规则随站点适配。
- **重定位是分层降级，不是单点重找**：按 ①稳定标识（`data-*`/testid/语义标签）→ ②唯一文本 → ③结构相对路径（锚点 + 兄弟序）→ ④模糊匹配（前缀/包含）逐级降级，**每级都要过验证集（至少 3 个不同样本页）才许写入规则**，直接跳到模糊匹配是改版后假阳的主要来源。
- **候选锚点先量漂移再选用**：对锚点候选集算 ①结构漂移分（路径层数变化）②文本漂移分（词集 Jaccard，**跨语言/跨措辞恒为 0，不得把结构分高外推成语义匹配**——`"Sign up"` 与 `"注册"` 在词集面是零重合，结构项仍然有效）③稳定性分（近 N 次抓取存活率）；三项取交集，不取平均分。
- **写回是双字段**：`selector`（旧形留档）与 `selectorNew`（新形生效）并存，`drift` 记录两者差；**禁止原地覆盖旧选择器**——历史比对与回滚都靠这两个字段。
- **锚点选择本身是风险面**：站点常把稳定 id 挂在营销/埋点属性上（改版必删）；优先级 `data-*` 业务属性 > 语义标签（`article`/`nav`）> 文本锚 > 结构路径。

**四、缓存与产物管理**
- 同 URL 有效期内用缓存，提供 `bypass` 强制重抓；缓存键 = 规范化 URL + 关键请求头。
- **产物不覆盖**：已有同名文件自动用带序号新名（`x.1.ext`），保留历史便于比对。
- **内容 hash 变更检测**：产物求哈希留档，下次不同即判站点变化，触发回归/重定位。

**五、懒加载与全页滚动**
- 无限滚动/懒加载页要滚到底触发加载，等新内容出现再提取；判据是"内容是否还在增加"，不是固定滚几次。

## 工具做法（how，七件套命令形态）

**引擎内置保障**（`crawler` 已封装去重/退避/checkpoint）：
```
python scripts/run.py crawler retry <url> --retries 2 --backoff 1   # 429/5xx 退避重试
python scripts/run.py crawler crawl --seed <url> --checkpoint <ck.json> --resume --out <目录>  # 续爬不重复
```
引擎输出 `items.jsonl` 带 `sha256_16`（内容 hash），`errors.jsonl` 记录失败 URL 与状态码，可用于变更检测与封禁分析。

**错误分类退避**（标准库，引擎内部逻辑同构）：
```
import urllib.error, time
try: r = urllib.request.urlopen(req, timeout=T)
except urllib.error.HTTPError as e:
    if e.code == 429: time.sleep(float(e.headers.get('Retry-After','1')))
    elif 500 <= e.code < 600: retry(...)
    # 其他 4xx：记失败不重试
```

**元素自适应定位**：用稳定属性而非结构路径：
```
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('[data-id]')].map(e=>({id:e.dataset.id, text:e.textContent.trim()}))"
```

**全页滚动**：`playwright-cli mousewheel` 滚动 + `eval` 读条数，循环到不再增加。

**缓存**：标准库把 URL→结果写本地 JSON/文件，抓前查缓存、有效期内直接用。

**补位：chrome-devtools-mcp**：`get_network_request` 核对响应体/状态码；`list_network_requests` 观察懒加载触发的请求；值现读、不写死。

## 来源标注

判据 = 通用爬虫韧性机制（请求指纹去重、错误分类退避、元素自适应、缓存与产物不覆盖、内容 hash 变更检测、懒加载滚动），工具无关；命令 = 取自自带工具箱 `crawler`、playwright-cli、chrome-devtools-mcp 命令面，参数以实时帮助为准。
