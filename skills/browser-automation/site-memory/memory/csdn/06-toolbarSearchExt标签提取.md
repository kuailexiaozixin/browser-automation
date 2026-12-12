---
name: CSDN toolbarSearchExt 标签提取
summary: 文章标签不在可见 DOM 而在 script 字符串变量 toolbarSearchExt（JSON 串，含 id/tag/title/queryWord/landingWord）；实测样本 tag=["人工智能"]
tags: [CSDN, 标签, toolbarSearchExt, script变量, JSON解析]
kind: reference
noteTypes: [reference]
---

来源：browser-automation 七件套真机实测，2026-12-12；全网调研（CSDN 博客《热榜文章热门词汇分析》亦用此变量取标签）。

## 站点事实

- 文章标签**不在可见 DOM**（实测 `.article-tags`/`.tag-list`/`#treeSkill` 均 found=false），而在页面 `<script>` 里的字符串变量 `toolbarSearchExt`。
- 实测样本（文章 172163178）该 script 文本：

```
var toolbarSearchExt = '{"id":172163178,"landingWord":[],"queryWord":"","tag":["人工智能"],"title":"「让 AI 落地，用实战说话」&mdash;&mdash; 2026 CSDN 硬核技术实战征文"}';
```

- `toolbarSearchExt` 全局 typeof = **string**（不是 object），内容是 **JSON 字符串**，须 `JSON.parse` 二次解析；`tag` 是字符串数组，`title` 含 HTML 实体（`&mdash;&mdash;`）需解码。
- 字段：`id`（文章 ID）、`tag`（标签数组）、`queryWord`、`landingWord`、`title`（含实体）。

## 界面定位

| 目标 | 定位 | 取法 |
|---|---|---|
| 标签源 | 全局 `toolbarSearchExt`（string） | `eval('toolbarSearchExt')` 或遍历 script 文本匹配 `toolbarSearchExt` |
| 标签数组 | JSON.parse 后 `.tag` | 字符串数组 |
| 标题实体 | JSON.parse 后 `.title` | HTML 实体解码 |

## 会话与凭据

- 该变量 SSR 注入，访客态即有；无需登录。

## 交互流程（标签提取工作流）

1. 取全局 `toolbarSearchExt`（typeof string）。若 undefined，遍历 `document.querySelectorAll('script')` 找 `textContent` 含 `toolbarSearchExt` 的，正则截取引号内 JSON 串。
2. `JSON.parse` → 得对象；取 `.tag` 数组。
3. 需要标题时取 `.title` 并解码 HTML 实体（`&mdash;`→`—` 等）。
4. 不要把标签当可见元素去 `querySelector`——正确来源是 script 变量。

## 七件套取证

- `eval "() => typeof toolbarSearchExt"` → "string"；`eval "() => toolbarSearchExt"` → JSON 串。
- 调研印证：热榜词频分析教程用 `soup.find('script', text=re.compile('toolbarSearchExt'))` 取同一变量，说明该机制长期稳定。

## 协同

- 文章结构 → 03 篇；元信息 → 05 篇；热榜文章标签需逐篇详情页取（08 篇说明热榜接口本身不含 tag）。

## 复核记录

- 2026-12-12 首建：toolbarSearchExt typeof string + JSON 样本实测，tag=["人工智能"]。

## 来源标注

- 判据：script 变量实测 + 调研教程交叉印证，工具无关。
- 命令：playwright-cli 实时帮助为准。
