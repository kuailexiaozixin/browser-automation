---
name: 集思录可转债数据读取
summary: 集思录可转债接口已改版：旧 /data/cbnew/cb_list/ 失效，新 GET /webapi/cb/list/ 访客可读（code200、data[] 含 bond_id/price/premium_rt）
tags: [集思录, jisilu, 可转债, cb, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 jisilu_scraper.py。

## 站点事实

- 首页 `https://www.jisilu.cn/` 可达，标题「集思录」，访客可读（含投资日历、收费数据入口）。
- **关键漂移**：上游脚本用的 `/cbnew/` 首页本轮 404（"文件未找到"）、`/data/cbnew/cb_list/` GET 返回空、`/webdata/cb/cb_list.php` 返回 "File not found."。新路径为 `https://www.jisilu.cn/web/data/cb/list`（标题「列表 - 可转债 - 集思录」）。
- 可转债列表新接口 `GET https://www.jisilu.cn/webapi/cb/list/`：`{"code":200,"msg":"","data":[...]}`，`data[]` 字段含 `bond_id/bond_nm/bond_py/price/increase_rt/stock_id/stock_nm/sprice/convert_price/convert_value/premium_rt/dblow/rating_cd/maturity_dt/year_left/volume/turnover_rt/ytm_rt/last_time/qstatus` 等。本轮访客态返回完整数据（首条 113615 金诚转债 price 424.778）。
- 等权指数接口 `GET /webapi/cb/index_quote/`（200）；可转债温度 `POST /data/indicator/get_cb_temperature/` 返回 `{"cb_temperature":"37.23"}`；实时指标 `POST /data/indicator/get_last_indicator/`（200）。
- 页面可见统计：转债等权指数 2424.570、价格中位数 126.063、溢价率中位数 61.87%、到期收益率 -4.84%、温度 37.23°C——访客态可读，佐证数据非登录墙。
- 其余数据频道（同站）：`/data/etf/`、`/data/qdii/`、`/data/repo/`、`/data/lof/`、`/data/new_stock/`、`/data/cnreits/` 等（首页导航可见）。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 可转债列表 | 行号/代码/价格/溢价率表格 | 未稳定登记（以 webapi data[] 为准） | 未登记 | 主文档 | 直接读 `/webapi/cb/list/` |
| 温度/指数 | 「转债等权指数」「°C」文本 | — | — | 主文档可见 | 读 get_cb_temperature/index_quote |
| 等待条件 | 等 `code:200` + data 数组 | — | — | 接口直达优先 | `goto` 列表页读正文 |

## 会话与凭据
- 登录探针：`/webapi/cb/list/` 返回 `code:200` + data 非空即访客可用；"仅看自选/仅看持仓" 才需登录。
- 请求形态：`GET /webapi/cb/list/`（无翻页参数即返回全部可见列表本轮）；温度走 POST `/data/indicator/get_cb_temperature/`。只记参数名。
- 获取方式：`goto https://www.jisilu.cn/web/data/cb/list` 建立同域 → 页面内 `fetch /webapi/cb/list/` 或 `goto` 该 API 端点直读 body；上游脚本先 GET 首页取 cookie 再 POST 的做法对新接口非必需（本轮 GET 直达可读）。
- 不做：不代登录、不带出会员数据（收费数据入口属账号范畴）。

## 交互流程
- `goto` 新列表页 → 从 requests 取 `/webapi/cb/list/` 现成 URL → 页面内 `fetch`/`goto` 端点 → 解析 `data[]`（bond_id/price/premium_rt/rating_cd 等）。
- 指数/温度：读 `/webapi/cb/index_quote/` 与 POST `/data/indicator/get_cb_temperature/`。
- 失败分诊：旧 `/data/cbnew/cb_list/` 空/404 → 换 `/webapi/cb/list/`；`/cbnew/` 404 → 用 `/web/data/cb/list`；返回需登录字段 → 停手（不代登录）。
- 限速：上游设 Referer `https://www.jisilu.cn/cbnew/`（旧页）与 rate_limit；新接口本轮串行未见限流。

## 七件套取证
- 接口与计数→`playwright-cli goto` + `run-code --filename` 页面内 `fetch`/`response-body`；页面统计→`eval document.body.innerText`。
- 关键断言（2026-12-10）：`/webapi/cb/list/` code=200 + data[]（首条 113615 金诚转债 price 424.778）、温度 {"cb_temperature":"37.23"}、新列表页标题正确；旧三路径失效（404/空/File not found）。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 `response-body` 与 `eval`。

## 复核记录 2026-12-10 22:49

- 环境：playwright-cli 0.1.25，扩展通道 `msedge`（session=finmem），route=extension。
- 断言：新接口可用 + 旧路径失效 + 页面统计可读——均实测成立。
- 结论：valid（新 webapi 路径）；上游 jisilu_scraper.py 的旧 cb_list 路径已失效，须更新为 `/webapi/cb/list/`。
