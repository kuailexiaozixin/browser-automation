---
name: CSDN 热榜接口 hot-rank
summary: GET blog.csdn.net/phoenix/web/blog/hot-rank?page=0&pageSize=25&type= 访客可读（code200/data[]），字段含文章/作者/热度/评论收藏浏览；标签需逐篇详情页取
tags: [CSDN, 热榜, hot-rank, phoenix, 热度, 接口]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12；全网调研（多篇热榜爬虫教程交叉印证）。

## 站点事实

- **接口**：`GET https://blog.csdn.net/phoenix/web/blog/hot-rank?page=0&pageSize=25&type=`（另有别名 `hotRank`，带 `child_channel` 分类参数）。实测 `pageSize=5` 返回 `code:200, message:"success"`，`data[]` 为文章数组。
- 另一个变体 `hotRank`（首字母大写）：`phoenix/web/blog/hotRank?page=0&pageSize=25&child_channel=c%2Fc%2B%2B`——`child_channel` 是内容分类（URL 编码），调研资料据此抓分领域热榜。
- **分页**：`page` 从 0 起；调研称全站综合热榜共 4 页、每页 25、约 100 条；下拉加载型页面 `floor-rank-item` 计数达 100 即到底。
- 实测响应首条（样本）：`period:"2026-12-12-04"`、`hotRankScore:"29750"`、`pcHotRankScore:"3.0w"`、`nickName:"CSDN官方博客"`、`userName:"blogdevteam"`、`articleTitle:"「让 AI 落地，用实战说话」…"`、`articleDetailUrl:"…/172163178"`、`commentCount:"6"`、`favorCount:"13"`、`viewCount:"1903"`。

## 界面定位

| 字段 | 来源 | 说明 |
|---|---|---|
| 文章标题/链接 | `articleTitle`/`articleDetailUrl` | 接口直接给 |
| 作者 | `nickName`/`userName`/`avatarUrl` | 接口直接给 |
| 热度 | `hotRankScore`（数字串）/`pcHotRankScore`（缩写文案 3.0w） | 两者都有 |
| 互动数 | `commentCount`/`favorCount`/`viewCount` | 字符串数字 |
| 关注态 | `loginUserIsFollow` | 登录态下有意义 |
| 标签 | **不在接口** | 需逐篇详情页取 toolbarSearchExt（见 06 篇） |

`data[]` 完整字段（实测）：period/hotRankScore/pcHotRankScore/loginUserIsFollow/nickName/avatarUrl/userName/articleTitle/articleDetailUrl/commentCount/favorCount/viewCount/hotComment/picList/isNew/productId/productType/recommendType/report_data。

## 会话与凭据

- 访客态可读（本轮登录态下测，但调研确认匿名 + 浏览器头即可）；`loginUserIsFollow` 需登录才有意义。
- 无签名要求（非 bizapi 域），但受反爬边缘约束（见 02/14 篇）——高频 `pageSize` 改大可能被判爬虫。

## 交互流程（热榜采集工作流）

1. `goto` 或 `fetch` `hot-rank?page=N&pageSize=25&type=`，校验 `code:200`。
2. 逐条取 data[] 字段；`pcHotRankScore` 保留文案、`hotRankScore` 作排序数值。
3. 需要标签时：对每条 `articleDetailUrl` 打开详情页取 toolbarSearchExt（06 篇）——注意频率，别并发轰炸。
4. 翻页按 data 非空续，空则止；不写死"4 页 100 条"（随时点/分类变）。

## 七件套取证

- `goto '…hot-rank?page=0&pageSize=5&type='` + `eval "() => document.body.innerText.slice(0,900)"` → 直接得 JSON 文本（实测）。
- 关键断言（2026-12-12）：code:200，首条 productId=172163178、hotRankScore=29750、viewCount=1903。

## 协同

- 标签 → 06 篇；详情 → 03/04 篇；反爬 → 14 篇；一词多义的接口别名（hot-rank/hotRank）提醒：读数前以页面实时请求为准。

## 复核记录

- 2026-12-12 首建：hot-rank code200 + 全字段样本实测。

## 来源标注

- 判据：接口实测 + 教程交叉，工具无关；分页规模不写死。
- 命令：playwright-cli 实时帮助为准。
