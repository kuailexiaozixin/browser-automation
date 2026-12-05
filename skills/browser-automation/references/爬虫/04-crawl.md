# 抓取阶段：队列、调度、渲染自适应、会话与并发（lifecycle ④）

> 爬虫生命周期：①分析 → ②定规则 → ③搭环境 → ④抓取 → ⑤提取 → （全程⑥保障） → ⑦验证交付。本篇是第 ④ 步。

## 判据（why，工具无关）

规则定好后，框架负责把"一个个 URL"变成一条可靠的抓取流水线。成熟爬虫框架的骨架一致：

- **请求队列是核心**：待抓 URL 进持久队列，按策略出队；新发现链接在回调里入队。队列要能去重、持久化、动态追加。
- **调度策略决定顺序**：BFS（浅层全覆盖）、DFS（沿链深挖）、best-first（按优先级）。出队 = `popleft`（BFS）或 `pop`（DFS）。
- **回调处理每页**：解析 → 提取数据 → 发现新链接入队。回调产出数据项与后续请求两类东西。
- **渲染自适应**：静态 HTTP 优先；静态判失败（空 DOM / 占位符 / 目标选择器不存在）再升级浏览器；成熟框架会"从已爬页面学习哪些需渲染"，混合成本最低。
- **会话与身份**：会话 = 一组一致的身份属性（cookie/IP/头/指纹）；会话池轮换，被封标记 retire；登录态导出复用。
- **每域并发 + 全局并发**两级控制，配合规则层延迟，避免打爆目标。
- **分层存储**：抓到的数据（dataset）与队列/状态分开存。
- **checkpoint 续爬**：frontier（待抓）与 seen（已抓）周期性落盘，重启载入继续。
- **生命周期 Hook**：启动/每请求前后/失败/结束留钩子，注入日志、认证、清理。
- **模板方法 + 工厂分层（多站点复用）**：抽象基类钉死骨架（启动/登录/搜索/存储），各站点子类填差异，工厂按代号创建——看懂一个站点，其余可平移。
- **部件间的耦合约束（先后顺序即正确性）**：去重必须在**入队时**做（否则队列膨胀）；限速必须在**出队后、发起前**做（否则来不及）；存储必须与队列**分离**（否则续爬时数据状态混乱）。这三处顺序不是细节，错了整个流水线就不正确。

## 工具做法（how，七件套命令形态）

**零依赖引擎一键抓取**（自带工具箱 `crawler`，封装了队列/BFS-DFS/robots/限速/去重/边界/续爬/输出）：
```
python scripts/run.py crawler crawl --seed <url> --strategy bfs --depth 2 \
    --delay 1 --max-pages 20 --out <目录>
python scripts/run.py crawler crawl --seed <url> --strategy dfs --deny '/private' --out <目录>
python scripts/run.py crawler crawl --seed <url> --checkpoint <ck.json> --out <目录>
python scripts/run.py crawler crawl --seed <url> --checkpoint <ck.json> --resume --out <目录>
```
输出 `<目录>/items.jsonl`（url/depth/title/status/sha256_16/bytes）+ `errors.jsonl`。路径参数相对调用方当前目录。

**需要渲染时升级 playwright-cli**（引擎只做静态，JS/登录页交浏览器）：
```
playwright-cli -s=<session> goto "<url>"
playwright-cli -s=<session> eval "() => document.querySelector('<选择器>')?.textContent ?? null"
# null/空 → 需渲染；有值 → 静态即可
```

**链接提取**（命令式工具没有独立的 links 命令，用 eval）：
```
playwright-cli -s=<session> eval "() => [...document.querySelectorAll('a[href]')].map(a => new URL(a.getAttribute('href'), location.href).href)"
```

**分页与游标**（翻页是抓取最易出错的一环，先判型再动手）：

- **先读分页机制再定策略**，四种形态读法各异：页码式（`?page=n`，边界=最大页码或下一页跳回）/ offset 式（`?offset=` 或 `start/end`，**每跳必须带上一跳的总数与步长**——站点总数在爬取期间会变，只按页号推进会在数据位移时重复或跳号）/ 游标式（不透明 token，`?cursor=`）/ 混合式（前几页页码、深层页切游标，两种读法都要备）。
- **游标单调性是判据不是习惯**：游标只能前进、不得回退；每一跳把上一页返回的游标原样带回，**禁止自己编造游标**（截断/补全/换编码都会拿到空页或被拒绝）。
- **末页判定靠回执不靠猜**：游标接口通常「末页给空游标或 `has_more=false`」，两形都要认（实跑验证：两形常同接口混出——末页同给 `has_more=false` 与空游标；空结果页=正常终止，不得把"这页没东西"读成"接口坏了"）。
- **游标与 offset 混用是经典陷阱**：同一次抓取里两条路径并存时，同一记录会从两条路径各取一次——去重必须发生在合并层（02-rules 的去重口径），且以「记录主键」而非「URL+页码」为键（页码式 URL 会随数据位移重号）。
- **整站结构面（有 sitemap 的站优先建结构模型，再谈游标）**：先 `curl -s <origin>/sitemap.xml` 探测（有 200 与可解析的 URL 集就建路径模型，没有就退回链接扩展），对模型做三向漂移量——本轮新增路径 / 消失路径 / 状态码变化路径（新增 0 且消失 0 才是"无漂移"）；**漂移是结构读数，不是抓取进度**（"消失"可能是未爬到，判据见 06-resilience 的"不确定不是失败"纪律）。A 树 `crawler crawl` 产物即结构模型面：`items.jsonl` 的路径集 + 出链（上节链接提取的 eval 形）构成可复跑的结构存档，逐轮对比即得漂移量。

**会话池 + 登录态复用**：多个命名会话各带身份，`state-save` / `state-load` 导出/导入；并发用标准库 `concurrent.futures` 做有界并发，每域单独限流。

**chrome-devtools-mcp 补位**：看"抓取时实际发出哪些请求、响应状态"用 `list_network_requests` / `get_network_request` 结构化核对；模拟慢网用 `emulate`；值现读、不写死。

## 来源标注

判据 = 通用爬虫框架骨架（持久队列 / 调度 / 回调 / 渲染自适应 / 会话池 / 两级并发 / 分层存储 / checkpoint / Hook / 模板方法），工具无关；命令 = 取自自带工具箱 `crawler`、playwright-cli、chrome-devtools-mcp 命令面，参数以实时帮助为准。
