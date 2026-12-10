---
name: 新浪财经资讯与行情读取
summary: 新浪滚动新闻 feed.mix.sina.com.cn/api/roll/get 访客可读（result.data 10 条）；行情 hq.sinajs.cn 为 JSONP 脚本型、注入式复测被拒，改用 qt.gtimg.cn
tags: [新浪财经, sina, 滚动新闻, 行情, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 sina_scraper.py。

## 站点事实

- 财经首页 `https://finance.sina.com.cn/` 可达，标题「新浪财经_金融信息服务商」（页面 7 条 console error，不影响取数）。
- 滚动新闻 `GET https://feed.mix.sina.com.cn/api/roll/get?pageid=153&lid=2516&num=10&page=1`：200，顶层只 `result` 键，`result` 含 `status/timestamp/top/pdps/cre/total/end/start/lid/rtime/data`；`result.data[]` 返回 10 条（字段含 ctime/mtime/intime/authoruid/level/vid/channelid 等），`result.total` 为总数锚点。
- 行情接口 `https://hq.sinajs.cn/list=<codes>`：返回 JS 变量声明 `var hq_str_<code>="..."`，是 **JSONP 脚本型接口**（靠 `<script>` 加载，不是 CORS JSON）。页面原生 `<script>` 请求在 requests 中可见 200（带 `rn=<时间戳>` 参数，如 #547/#548/#561）；但本轮三种注入式复测均失败——页面上下文 `fetch` → `Failed to fetch`（无 CORS）、裸 `goto` → body "Forbidden"、注入 `<script>` → onload 超时。**裸读不可用，必须依赖页面原生脚本或换端点。**
- 替代行情端点 `https://qt.gtimg.cn/q=<codes>`（腾讯）：裸 `goto` 可读，返回 GBK 文本 `v_<code>="1~贵州茅台~600519~1525.52~..."`（波浪号分隔），本轮实测 `sh600519` 返回完整行情串（现价 1525.52、涨跌幅 0.17% 等）。
- 公司资料页 `https://vip.stock.finance.sina.com.cn/corp/go.php/vCI_CorpInfo/stockid/<代码>.phtml`（上游脚本），需 Referer `finance.sina.com.cn`；本轮未重测，标 unknown。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 滚动新闻条目 | 新闻列表正文 | 未稳定登记（以 API result.data 为准） | 未登记 | 接口返回 10 条 | 直接读 feed API |
| 行情值 | 行情页现价/涨幅 | — | — | hq.sinajs.cn 脚本型 | 换 `qt.gtimg.cn` 读文本 |
| 等待条件 | 等 `result.data` 数组 / 行情脚本变量 | — | — | 接口直达优先 | `goto` 端点读正文 |

## 会话与凭据
- 登录探针：滚动新闻 `result.data` 非空即访客可用；无需登录。
- 请求形态：滚动 `pageid/lid/num/page`（只记名称）；行情 `list`（逗号分隔代码）+ `rn` 时间戳。Referer 要求 `https://finance.sina.com.cn/`（上游脚本明确）。
- 获取方式：`goto` 财经首页 → 页面上下文 `fetch` 滚动新闻 API（本轮成功）；行情优先 `qt.gtimg.cn` 裸 `goto` 读文本，`hq.sinajs.cn` 仅在页面原生脚本环境可用。
- 不做：不绕过 hq.sinajs.cn 的 Forbidden、不写请求头实值。

## 交互流程
- 新闻：`goto` 财经首页 → 页面内 `fetch feed.mix.sina.com.cn/api/roll/get` → 解析 `result.data[]` + `result.total`。
- 行情：`goto https://qt.gtimg.cn/q=sh600519,sh000001` → 读 body → 按 `~` 分割取字段（索引 1=名称、3=现价等）。
- 失败分诊：hq.sinajs.cn `Failed to fetch`/Forbidden/超时 → 判定为脚本型不可注入复测，改 `qt.gtimg.cn`；滚动新闻空 → 换 lid/pageid。
- 限速：上游对连读有间隔要求，本轮串行未见限流。

## 七件套取证
- 接口与计数→`playwright-cli goto` + `run-code --filename` 页面内 `fetch`，base64 回执解码；行情文本→`goto qt.gtimg.cn` + `eval document.body.innerText`。
- 关键断言（2026-12-10）：滚动新闻 status200/result.data 10 条/有 result.total；hq.sinajs.cn 三形态复测失败（fetch/Forbidden/script 超时）；qt.gtimg.cn 返回 v_sh600519 完整行情串。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 base64 回执与 `eval`。

## 复核记录 2026-12-10 22:48

- 环境：playwright-cli 0.1.25，扩展通道 `msedge`（session=finmem），route=extension。
- 断言：滚动新闻可用、hq.sinajs.cn 注入不可用、qt.gtimg.cn 可用——均实测成立。
- 结论：valid（新闻 + 行情替代路径）；公司资料页 unknown（本轮未测）。上游脚本 hq.sinajs.cn 直取在自动化环境不可靠，应优先 qt.gtimg.cn。
