---
name: flk 首页聚合 aggregateData
summary: GET /law-search/index/aggregateData 匿名200，data含flflCount(6类计数)/xfsd(新法速递)/popularSearch/popularDownload(各5)/flcaStatus；本轮实测法律305行政法规607监察2地方法规15815司法解释563
tags: [flk, npc, aggregateData, 首页聚合, 类别计数]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（cn-law-hub）。

## 站点事实

- `GET https://flk.npc.gov.cn/law-search/index/aggregateData` 匿名 200，`code:200`，`data` 键：`flflCount`/`xfsd`/`popularSearch`/`popularDownload`/`xf`/`flcaStatus`。
- 本轮实测长度：`flflCount`=6 类、`xfsd`=5、`popularSearch`=5、`popularDownload`=5。
- 首页显示的类别计数（本轮 DOM 实测）：宪法/法律 **305**/行政法规 **607**/监察法规 **2**/地方法规 **15815**/司法解释 **563**（合计约 1.7 万，与调研"17261 现行有效"吻合）。
- 新法速递样本：跨境赌博防治条例(2026-11-23)、反跨境腐败法(2026-11-06)等。

## 界面定位

- 对应首页类别计数区 + 新法速递 + 热门查询/下载模块。

## 会话与凭据

- 匿名。

## 交互流程

1. goto 首页 → 读 aggregateData 拿计数/新法/热门。
2. 计数用于分类导航口径，具体法规走 list 检索。

## 七件套取证

- GET + base64 落盘；DOM 计数用 `document.body.innerText` 取样交叉验证。

## 复核记录

- 2026-12-15：aggregateData 结构与计数实测。valid。
