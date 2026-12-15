---
name: 税务总局 label 文档类型过滤
summary: search5用label=逗号串过滤权威文档类型，11类词表（法律/行政法规/税务部门规章/税务规范性文件/财税文件/工作通知/国务院文件/其他文件/文字政策解读/政策问答/政策指引）；带label与去label的total差异大须分别记录
tags: [国家税务总局, chinatax, search5, label, 文档类型, 过滤]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-15；全网调研（browse.sh、devgou 任务URL）。

## 站点事实

- `label` 参数接受逗号分隔的文档类型，词表（调研 + 实测）：
  `法律,行政法规,税务部门规章,税务规范性文件,财税文件,工作通知,国务院文件,其他文件,文字政策解读,政策问答,政策指引`（11 类）。
- **权威法规查询**用子集：`label=法律,行政法规,税务部门规章,税务规范性文件,财税文件,国务院文件,工作通知,其他文件`（排除解读/问答/新闻噪音）。
- 本轮实测：`label=法律` + `searchWord=增值税法` → 命中 **1 条**（《中华人民共和国增值税法》，url `/zcfgk/c100009/c5237365/content.html`，aging=全文有效）——label 过滤精准。
- 带 label 与去 label 的 `total` 差异大（现有主库记录）：如企业所得税带10枚文件类 label total=361，去 label 数量不同——**两种口径分别记录**，不可混。
- devgou 任务 URL 还见过 `column=政策法规,政策解读,政策指引` + 多 label 组合，说明 label 与 column 可叠加。

## 界面定位

- 高级搜索"文件/解读/全部"分类对应 label 分组。

## 会话与凭据

- 匿名。

## 交互流程

label 过滤工作流：1) 明确要法规还是解读 → 2) 法规用8类文件 label 子集、解读用"文字政策解读" → 3) 叠加 column=政策法规 → 4) 记录带/不带 label 的 total 分别留痕 → 5) 空格多词再本地 AND。

## 七件套取证

- `label=` + encodeURIComponent(中文逗号串)；本轮法律条实测命中1。

## 复核记录

- 2026-12-15：11类词表、label=法律命中增值税法1条、带/不带label口径差异均实测/调研确认。valid。
