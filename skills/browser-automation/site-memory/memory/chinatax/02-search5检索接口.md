---
name: 税务总局 search5 检索接口
summary: GET www.chinatax.gov.cn/search5/search/s 匿名可读（200），siteCode=bm29000002固定；命中在searchResultAll.searchTotal[]、总数在.total；增值税total=12898但每页实回10
tags: [国家税务总局, chinatax, search5, 检索接口, siteCode, 匿名]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（browse.sh、一言即诺）。

## 站点事实

- **主检索接口**：`GET https://www.chinatax.gov.cn/search5/search/s`，匿名 `fetch(credentials:'omit')` 实测 200，无验证码/登录。
- 固定 `siteCode=bm29000002`（总局站代码）；`searchWord`=<关键词/文号>（UTF-8 单编码，见 03 篇）。
- **响应结构**：`searchResultAll`（实测 23 个键）下——
  - 命中数组 `searchTotal[]`（本轮增值税 total=12898，每页实回 **10** 条，即便 pageSize=20/50）
  - 总数 `total`（增值税 12898、企业所得税 6013）
  - 分面 `*List`（agingList/searchProposal/taxDiscountList/industrytypenameList/formulatedYearList/columnList/labelList/taxPolicyList/effectLevelList 等，见 08 篇）
- 命中字段 60+（见 04 篇），含 title/url/pubDate/pubDate/govDoc/xxgk_*/downloadAppendix。
- **同源相对路径 fetch 在 run-code 会失败**（"Failed to parse URL from /search5/..."）——必须用绝对 URL（22 篇）。

## 界面定位

- 页面搜索入口：首页搜索框（"精准/模糊"、"全部/文件/解读"）——但推荐直接调 API，渲染结果页首屏几乎空白（调研 scrollHeight~109）。

## 会话与凭据

- 匿名可读（credentials:omit 也 200），不依赖登录 cookie。

## 交互流程

检索工作流：1) 构造绝对 URL（siteCode + searchWord + pageNum + pageSize + orderBy + uc + left_right_index）→ 2) `fetch` → 3) 取 `searchResultAll.searchTotal` 与 `total` → 4) 剥标题高亮（05 篇）→ 5) 核对 xxgk_aging（06 篇）。

## 七件套取证

- `run-code --filename`：`fetch(BASE+'/search5/search/s?...',{credentials:'omit'})` → json → base64 落盘解码。

## 复核记录

- 2026-12-15：匿名 200、siteCode、searchTotal/total、每页10条均实测确认。valid。
