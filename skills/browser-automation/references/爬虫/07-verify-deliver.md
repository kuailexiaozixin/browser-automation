# 验证交付阶段：门禁、可复盘、覆盖度、回归（lifecycle ⑦）

> 爬虫生命周期：①分析 → ②定规则 → ③搭环境 → ④抓取 → ⑤提取 → （全程⑥保障） → ⑦验证交付。本篇是最后一步。

## 判据（why，工具无关）

一个抓取任务从提出到交付，按什么顺序推进、每步门禁是什么——跳步是返工主因。生命周期各步的门禁：

1. **分析（①）**：字段、分页、登录、反爬四问有答案。门禁：能说出"数据从哪来、怎么翻页"。
2. **定规则（②）**：robots、限速、深度/域/路径边界、去重口径先定。**门禁：规则先于第一行抓取代码**。
3. **搭环境（③）**：工具选型可追溯到分析结论，被测服务能启停，会话就绪。门禁：路径可追溯。
4. **抓取（④）**：小样本先抓 1–2 页验证；规则化后批量。门禁：小样本字段正确可复现、中断能续、失败能重试。
5. **提取（⑤）**：字段映射固化成 schema。门禁：字段数/格式对得上，不静默产空。
6. **保障（⑥）全程**：异常有告警、变更有检测。门禁：不静默产出空数据。
7. **验证交付（⑦）**：加工、覆盖度自检、按格式交付、留档回归。门禁：交付物与需求字段逐项对得上。

**贯穿纪律**：**边抓边记录**（问题当场留存）、**证据分级**（按问题类型决定截图/录制/原文）、**授权范围**（只抓授权公开数据）、**重试不盲重放**（翻页/写操作失败先诊断效果）。

**可复盘验证**：每个规则留"输入 URL → 期望字段 → 实际结果"记录；产物（截图/响应原文/提取 JSON/hash）落本地当工作台；站点改版后用同一批 URL 回归。覆盖度分级（full/partial/smoke/missing/blocked）见 `Web自动化测试/verification/coverage-rubric.md`。

## 工具做法（how，七件套命令形态）

**加工交付**：
```
python scripts/run.py har-diff <A.json> <B.json>                  # 两次录制 diff 找参数
python scripts/run.py table-extract --input <rows.json> --out <前缀>  # 行数据规范化 + coverage 元数据
python scripts/run.py site-forge --session <s> --domain <域名> --from-requests <清单>  # 沉淀逐站手册
```

**验证读回与留证**：
```
playwright-cli -s=<session> eval "...<关键字段读回>..."
playwright-cli -s=<session> screenshot --filename <产物路径>
```
引擎 `items.jsonl` 的 `sha256_16` 即内容 hash，留档后下次比对即变更检测。

**覆盖度自检**：`check-coverage` 对照清单与用例文本推断覆盖度；`analyze-failures` 读 Test runner JSON 报告归纳失败（见 `scripts/audit/README.md`）。

**补位：chrome-devtools-mcp**：分析阶段用 `list_network_requests` / `get_network_request` 看 initiator 与调用栈判断签名/数据来源，比 CLI 请求列表更细；`pageId` 现读、不写死。

## 来源标注

判据 = 端到端抓取项目的通用流程与门禁（分析→规则→环境→抓取→提取→保障→验证交付→回归）、边抓边记录、证据分级、可复盘验证，工具无关；命令 = 取自 playwright-cli 命令面与自带工具箱，参数以实时 `--help` 为准；补位工具名与参数取自其工具面。
