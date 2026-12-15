---
name: 税屋网栏目拼音URL映射
summary: 税屋栏目URL用拼音命名：中央法规NianDuCaiShuiFaGui/地方法规DiFangCaiShuiFaGui/实务解读ShiWuJiDu/税收优惠ShuiShouYouHui/税务合规ShuiWuChouHua等，均/article/<拼音>/
tags: [税屋, shui5, 栏目, 拼音URL, 税种, 映射]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；调研 shui5_columns.json（47 栏）。

## 站点事实

栏目列表 URL 形如 `https://www.shui5.cn/article/<拼音>/`，实测顶部导航拼音映射：

| 栏目 | 拼音段 | URL |
|---|---|---|
| 中央法规 | NianDuCaiShuiFaGui | /article/NianDuCaiShuiFaGui/ |
| 地方法规 | DiFangCaiShuiFaGui | /article/DiFangCaiShuiFaGui/ |
| 实务解读 | ShiWuJiDu | /article/ShiWuJiDu/ |
| 税收优惠 | ShuiShouYouHui | /article/ShuiShouYouHui/ |
| 税务合规 | ShuiWuChouHua | /article/ShuiWuChouHua/ |
| 税务稽查 | ShuiWuJiChaAnLi | /article/ShuiWuJiChaAnLi/ |
| 纳税评估 | NaShuiPingGu | /article/NaShuiPingGu/ |
| 税会差异 | NaShuiTiaoZhen | /article/NaShuiTiaoZhen/ |
| 问答 | ShuiWuWenDa | /article/ShuiWuWenDa/ |
| 财税表单 | CaiShuiBiaoDan | /article/CaiShuiBiaoDan/ |
| 资讯与投稿 | Bulletin | /article/Bulletin/ |
| 年度法规 | 2026NianFaGui | /article/2026NianFaGui/（调研） |
| 增值税 | ZengZhiShui | /article/ZengZhiShui/（调研） |

- 中央法规页实测标题「中央财税法规_税 屋…」、正文 12054 字、257 个 article 链接，面包屑「税屋 > 中央法规」。
- 栏目拼音大小写敏感，须照抄（如 `NianDuCaiShuiFaGui` 非 `nianducaishuifagui`）。

## 界面定位

- 栏目页文章列表：`a[href*="/article/"][href$=".html"]`（排除顶部导航的 3 个固定文章）。
- 面包屑文本：`税屋 > <栏目名>`。

## 会话与凭据

- 栏目页 goto 放行可读，无需登录；同页 fetch 触发挑战（见 20 篇）。

## 交互流程

栏目抓取工作流：1) 从首页导航取拼音段 → 2) goto `/article/<拼音>/` → 3) 验放行 + 标题 → 4) 取文章链接列表（hex/id）→ 5) 逐篇进 08 篇。多栏目串行、控制频率。

## 七件套取证

- `goto` 栏目页 + `eval` 取 `document.title/body.innerText.length/a[href*=article]`（落盘解码）。

## 复核记录

- 2026-12-15：11 个顶部栏目拼音 + 年度/增值税拼音映射实测/调研确认；中央法规页 257 链接。valid。
