---
name: 中债国债收益率曲线读取
summary: 中债inityc POST返回数组[期限映射,曲线块]，seriesData为[年,收益率]点阵（505点，1Y1.12/10Y1.5245）；页面上下文fetch可用
tags: [中债, chinabond, 国债收益率, 收益率曲线, 金融, playwright-cli]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-10。参照上游 cnfinancialscraper/全能金融爬虫 的 market_data_scraper.py。

## 站点事实

- 收益率页面 `https://yield.chinabond.com.cn/cbweb-mn/yield_main?locale=zh_CN` 可达，标题「中国债券信息网 --中债收益率」（页面 1 console error，不影响取数）。
- **主接口** `POST https://yield.chinabond.com.cn/cbweb-mn/yc/inityc`，表单参数 `xyzSelect=txy`（国债；政策性金融债 `tpxy`）/`workTime`(空=最新)/`dxbj=0`/`qxll=0`/`yqqxN=N`/`yqqxK=K`/`wrjxCBFlag=0`/`locale=zh_CN`。页面上下文 fetch 可用（同源 POST）。
- 响应是**位置型数组**（非对象包络），顶层 2 项：
  - `[0]` 期限代码映射对象：`{"0":"R01Y","1":"R01D","2":"R06M",...,"10":"R000","11":"R21D","12":"R02D","13":"R14D"}`（键为索引，值为 R+期限代码）。
  - `[1]` 曲线块：数组，内含 `{seriesData:[[年限, 收益率], ...]}`。本轮 `seriesData` **505 点**，首点 `[0, 1]`（0 年=1.0），`[1, 1.12]`（1Y），`[10, 1.5245]`（10Y），`[5, 1.2753]`（5Y）。
- 收益率单位：百分数数值（1.12 = 1.12%），年限为浮点年（0.083333≈1月，1.0=1年，30.0=30年）。
- 页面辅助接口（本轮 requests，均 200）：`/yc/queryTree`、`/yc/ycDetail`（返回 HTML 表格，需 ycDefIds）、`/yc/bzqx`；ycDetail 的 ycDefIds 示例 `2c9081e50a2f9606010a3068cae70001`。
- 工作口径：空 `workTime` 返回最新曲线；指定日期用 `workTime=yyyy-MM-dd`（上游脚本意图，本轮未重测，标 unknown）。

## 界面定位
| 元素 | 语义定位 | CSS | XPath | 作用域/count | 回退 |
|---|---|---|---|---|---|
| 收益率曲线表 | 页面曲线图/期限-收益率表 | 未稳定登记（以 inityc seriesData 为准） | 未登记 | 主文档 | 读 inityc 数组 |
| 期限代码映射 | 数组首项索引→R代码 | — | — | inityc[0] | 用映射解 seriesData 含义 |
| 等待条件 | 等 inityc 返回长度2数组 | — | — | 接口直达优先 | goto 落地页看现成请求 |

## 会话与凭据
- 登录探针：inityc 返回长度≥2 的数组且 seriesData 非空即访客可用；无需登录。
- 请求形态（只记名称）：`xyzSelect/workTime/dxbj/qxll/yqqxN/yqqxK/wrjxCBFlag/locale`（页面 URL 用 `&&` 双与拼接空值参数，实测可接受）。
- 请求头（上游，只记名称）：Referer `yield.chinabond.com.cn/cbweb-mn/yield_main?locale=zh_CN`。
- 获取方式：`goto` yield_main 页 → 页面上下文 `fetch inityc`（POST）→ 解析数组（注意是位置型数组，不是 `{data:...}` 包络）；或 `goto` 端点 / `response-body` 读现成请求。
- 不做：不带出凭据、不假设固定日期。

## 交互流程
- 取数：`goto` yield_main → `fetch inityc`（POST，xyzSelect=txy）→ 取 `[1]` 块中 `{seriesData}` → 按年限查点（如 1Y=找 x≈1.0 的 y）。
- 政策债：改 `xyzSelect=tpxy`。指定日期：`workTime=yyyy-MM-dd`（本轮未测，标 unknown）。
- 失败分诊：返回非数组/缺 seriesData → 查 xyzSelect 与 locale 参数；跨域 fetch 失败 → goto 端点或页面现成请求 response-body；曲线点为空 → 查 workTime。
- 限速：本轮串行 2 次请求未见限流。

## 七件套取证
- 接口与曲线→`playwright-cli goto` + `run-code --filename` 页面内 `fetch`（base64 回执）；页面现成接口→`requests`/`response-body`（#367）。
- 关键断言（2026-12-10）：inityc status200/顶层数组长度2/termMap 14 键/seriesData 505 点/首点[0,1]/1Y=1.12/10Y=1.5245/5Y=1.2753；页面标题正确。
- 证据指针：本轮未另存截图/HAR（未留档），断言来自 base64 回执与 response-body。

## 复核记录 2026-12-10 23:17

- 环境：playwright-cli 0.1.25，扩展通道 msedge（session=finm2），route=extension，未用 cdp。
- 断言：inityc 可用 + 位置型数组结构 + 曲线点数字——均实测成立。
- 结论：valid（国债收益率曲线）。政策债 tpxy 与指定日期 workTime unknown（本轮未测）。上游 market_data_scraper.py 解析须按"位置型数组 + seriesData 点阵"口径，非普通对象包络。
