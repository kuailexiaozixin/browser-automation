---
name: 税务总局 URL形态与双域迁移
summary: 命中url两种形态并存——www.chinatax.gov.cn/chinatax/<码>/<id>/content.html 与 fgk.chinatax.gov.cn/zcfgk/<码>/<id>/content.html；http经302升https；用命中url不手工拼
tags: [国家税务总局, chinatax, url, 双域迁移, 302, content.html]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（browse.sh）。

## 站点事实

- 本轮实测命中 url 有**两种形态并存**：
  - `http://www.chinatax.gov.cn/chinatax/c102419/c5204653/content.html`（普通检索首条，www 域 + /chinatax/ 路径）
  - `http://fgk.chinatax.gov.cn/zcfgk/c100009/c5237365/content.html`（label=法律，fgk 域 + /zcfgk/ 路径）
  - 调研也见 `http://fgk.chinatax.gov.cn/zcfgk/c100010/c5194422/content.html`（行政法规）
- **两种路径（/chinatax/ 与 /zcfgk/）和双域（www/fgk）并存**，疑为站点迁移/双轨痕迹；两者详情页正文结构一致（14 篇）。
- **`http` 经 302 自动升 `https`**（调研）——调用一律用 HTTPS、跟重定向。
- **用命中返回的 url 字段**，不手工拼（调研强调 c 码未文档化、双轨并存下手拼易错）。
- articleId = url 中第二段 c 号（`.../c100009/c5237365/content.html` → 5237365），第一段是栏目码（13 篇）。

## 界面定位

- 详情页 url 形态不影响解析，goto 命中 url 即可。

## 会话与凭据

- 匿名可读；302 后 https 正常。

## 交互流程

url 处理工作流：1) 取命中 url → 2) `http` 换 `https`（或让 fetch/goto 跟随302）→ 3) 正则取第二段 c 号作 articleId → 4) goto 详情页读正文 / 调关联 API → 5) 不手工拼 url。

## 七件套取证

- `url.replace(/^http:/,'https:')`；`url.match(/\/c(\d+)\/content\.html$/)` 取 articleId。

## 复核记录

- 2026-12-15：两种 url 形态实测并存、http302升https、不手拼 url 均确认。valid。
