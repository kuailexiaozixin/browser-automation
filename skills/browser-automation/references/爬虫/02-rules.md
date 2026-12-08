# 定规则阶段：合规、限速、边界、去重（lifecycle ②）

> 爬虫生命周期：①分析 → ②定规则 → ③搭环境 → ④抓取 → ⑤提取 → （全程⑥保障） → ⑦验证交付。本篇是第 ② 步，**规则先于第一行抓取代码**。

## 判据（why，工具无关）

爬虫规则是"开爬之前先定、全程强制遵守"的约束。四类规则缺一不可：

**一、合规与礼貌（先于一切）**
- **robots.txt 是前置检查，不是可选项**：抓前先读 `robots.txt`，遵守 `Disallow`、`Crawl-delay`、`Request-rate`；被 `Disallow` 的 URL 直接跳过，不入队。
- **尊重站点条款与隐私**：只抓授权范围内的公开数据，不绕过明确的访问限制。
- **声明身份**：用带联系方式的 User-Agent，让站点能识别并联系到你。

**二、限速与节流（自适应优于固定）**
- **固定延迟是起点、自适应才是目标**：先用 `Crawl-delay` 作基线；遇到 429 按 `Retry-After` 退避、加倍延迟；恢复后逐步加速。
- **按域限流，不是全局一刀切**：不同域承受能力不同，延迟按域维护。
- **限流信号要退避**：429、503、"Blocked" 页都是信号，继续猛冲只会招致封禁。

**三、范围边界（决定爬什么）**
- **深度限制**：设 `max_depth` 防止无限扩散；广度/深度优先按目标选。
- **域与路径过滤**：允许域（同域/子域）、拒绝路径（`/private`、`/admin`）、扩展名过滤——**在入队时就过滤**，不是抓回来再丢。
- **幂等去重**：同一 URL 只抓一次；规范化后再判重。

**四、去重口径**
- 判重键 = 规范化 URL；规范化至少含：相对转绝对、去 `#fragment`、query 按需排序、统一尾斜杠。
- 去重集合贯穿整个 crawl 生命周期，与 checkpoint 一起持久化，续爬后不重复。
- 记录级去重（同一资源的多页/多路径形态）以**记录主键**为键而非 URL+页码——数据位移时页码会重号（判据见 04-crawl 的"游标与 offset 混用"陷阱）。

**五、选择器与结构稳定性（写规则前先体检，不等它坏）**
- 判据：①写进抽取规则的选择器，**优先稳定身份**（`data-*` 业务属性 / 语义标签 / 唯一文本）> 结构路径（`div > div:nth-child` 一形改版必死）；②对候选锚点先量漂移再选用——结构漂移（路径层数变化）与文本漂移（词集 Jaccard，跨语言/跨措辞恒为 0，**不得把结构分高外推成语义匹配**）；③改版后重定位按分层降级（稳定标识 → 唯一文本 → 结构相对路径 → 模糊匹配），每级过验证集（≥3 个样本页）才许写入规则。
- **工具做法**：规则面用 `playwright-cli` 现读——写规则前先用 `eval` 确认目标元素的稳定身份（`document.querySelector('<候选>')` 命中数恰为 1），再把它写进规则；改版后按 06-resilience 三的重定位流程找回（双字段写回，旧选择器留档不覆盖）。

**为什么规则要"先于第一行抓取代码"、且范围过滤放"入队时"而非抓回后**：先定规则是把约束前置，避免"边爬边补规则"导致越界后才收紧、已抓的一批作废；把域/路径/扩展名过滤放在入队时，是省掉"抓回来再丢"的整段成本（下载、解析、去重全白跑），也避免把本就不该抓的 URL 短暂拉进内存/队列。判据落在"规则先定、过滤前移到入队"。

**为什么限流用"按域自适应"而非全局固定延迟、且限流信号要退避**：不同域承受能力不同，全局一刀切的延迟要么对强域过慢（浪费）、要么对弱域过快（招封）。自适应目标=以 `Crawl-delay` 为基线，遇 429/503/"Blocked" 按 `Retry-After` 退避并加倍，恢复后再逐步加速；限流信号本身是站点在喊"慢点"，继续猛冲只会升级成封禁。判据是"按域维护延迟 + 信号触发退避"，把"礼貌"从口号变成可执行的退避策略。

## 工具做法（how，七件套命令形态）

**robots 解析与限速读取**（Python 标准库 `urllib.robotparser`）：
```
import urllib.robotparser
rp = urllib.robotparser.RobotFileParser()
rp.set_url("<基线URL>/robots.txt"); rp.read()
allowed = rp.can_fetch("*", "<目标URL>")   # False 跳过
delay = rp.crawl_delay("*")                 # 秒，该域延迟基线
```

**URL 规范化 + 去重**（`urllib.parse`）：
```
import urllib.parse
def normalize(u, base):
    u = urllib.parse.urljoin(base, u)        # 相对转绝对
    return urllib.parse.urldefrag(u)[0]      # 去 fragment
seen = set()
if normalize(raw, current_url) not in seen: ...
```

**引擎一键落地**：以上规则已封装进自带工具箱 `crawler`，开爬时直接带参：
```
python scripts/run.py crawler crawl --seed <url> --depth 2 --delay 1 \
    --deny '/private' --out <目录>              # 默认遵守 robots，限速取 max(--delay, Crawl-delay)
python scripts/run.py crawler crawl --seed <url> --external --out <目录>  # 允许跨站（默认只同域）
python scripts/run.py crawler crawl --seed <url> --ignore-robots --out <目录>  # 跳过合规（需授权理由）
```

**chrome-devtools-mcp 补位**：浏览器抓取场景下，`emulate` 可设网络节流模拟慢网，`list_network_requests` 核对实际请求是否符合限速/范围规则；参数以其工具面为准，值现读、不写死。

## 来源标注

判据 = 通用爬虫合规与 polite-crawling 原则（robots 优先、自适应限速、按域边界、规范化去重），工具无关；命令 = 取自 Python 标准库与自带工具箱 `crawler`、chrome-devtools-mcp 工具面，参数以实时帮助为准。
