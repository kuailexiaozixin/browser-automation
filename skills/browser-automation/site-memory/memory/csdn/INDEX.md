# CSDN 深度案例库（csdn/）

本站点的案例体量大、细节点多，单篇站点手册无法承载，故在本子目录按**细节点逐篇**组织。本目录是 `site-memory/memory/` 下的独立案例库：召回机制 `scanManifest()` 递归扫描子目录，能正常召回本库笔记（文件名形如 `csdn/xxx.md`）；而结构校验 `verify-notes.mjs` 只扫根目录，故本库不参与主库 INDEX 一致性检查——这是刻意的隔离，避免 20+ 篇正文撑爆根索引。

## 来源与取证口径

- **真机实测**：2026-12-12，browser-automation 七件套，playwright-cli 0.1.25，扩展通道 `attach --extension=msedge`（复用用户日常浏览器，已是登录态），会话 `csdn`，单会话长连、`--no-tab-group`，收尾 `detach --close-tabs` + postflight（removed:1，用户页全保留）。**未用 cdp，未下载浏览器**。
- **全网调研**：GitHub `tamnd/csdn-cli`（公开读接口清单与反爬说明）、`secsilm/csdn2md`、`acedatacloud/skills` csdn 连接器、CSDN 博客《获取博客内容接口的 x-ca-signature 签名算法研究》、技术栈/掘金的多篇逆向教程、吾爱破解《某N博客反爬虫机制分析》。
- **口径**：只记可复验断言与真实回执；数字为实测时点值，随时点漂移；失效接口留一行墓碑（记原文 + 替代），不以 unknown 长期占位。

## 细节点文档清单（按主题分组）

### 一、站点与架构
| 文档 | 细节点 |
|---|---|
| [01-域名矩阵与站点架构.md](01-域名矩阵与站点架构.md) | 8 个域名实测、SSR 架构、Next.js/Nuxt 混用 |
| [02-robots与合规边界.md](02-robots与合规边界.md) | robots.txt 实测、AI 训练禁令、内容版权 |

### 二、文章读取
| 文档 | 细节点 |
|---|---|
| [03-文章详情页SSR结构.md](03-文章详情页SSR结构.md) | DOM 容器树、h1、articleId、canonical |
| [04-正文提取与article-content.md](04-正文提取与article-content.md) | #article_content / #content_views、SSR 直读 |
| [05-文章元信息提取.md](05-文章元信息提取.md) | 标题/时间/阅读/点赞/收藏、meta description |
| [06-toolbarSearchExt标签提取.md](06-toolbarSearchExt标签提取.md) | script 变量标签、queryWord/landingWord |
| [07-编辑器API与markdown原文.md](07-编辑器API与markdown原文.md) | bizapi getArticle、markdowncontent、墓碑 |

### 三、接口族
| 文档 | 细节点 |
|---|---|
| [08-热榜接口hot-rank.md](08-热榜接口hot-rank.md) | phoenix/web/blog/hot-rank、字段清单 |
| [09-搜索接口.md](09-搜索接口.md) | so.csdn.net/api/v3/search、result_vos 结构与字段 |
| [10-用户主页与文章列表.md](10-用户主页与文章列表.md) | 主页 SSR、get-business-list、521 边界 |
| [11-评论接口与混淆挑战.md](11-评论接口与混淆挑战.md) | queryArticleCommentList、521 JS 挑战样本 |
| [12-互动接口与登录态写操作.md](12-互动接口与登录态写操作.md) | batchGetLike、点赞/收藏/关注、安全闸门 |

### 四、逆向与反爬
| 文档 | 细节点 |
|---|---|
| [13-x-ca签名机制.md](13-x-ca签名机制.md) | HMAC-SHA256、stringToSign 结构、签名失效墓碑 |
| [14-521安全验证挑战.md](14-521安全验证挑战.md) | 安全验证页、触发条件、绕行边界 |
| [15-混淆JS反调试.md](15-混淆JS反调试.md) | bv/jq 挑战、十六进制数组、RC4/反调试 |
| [16-风控cookie指纹.md](16-风控cookie指纹.md) | bc_bot_* 系列、指纹含义、风控评分 |

### 五、身份与边界
| 文档 | 细节点 |
|---|---|
| [17-登录态与cookie体系.md](17-登录态与cookie体系.md) | cookie 名清单、UserName/AU/UN、登录探针 |
| [18-登录页passport.md](18-登录页passport.md) | passport 登录入口、客观边界 |
| [19-VIP会员与付费边界.md](19-VIP会员与付费边界.md) | VIP 文章提示、会员可见性 |

### 六、其他产品面
| 文档 | 细节点 |
|---|---|
| [20-下载资源域.md](20-下载资源域.md) | download.csdn.net、Next.js/Turbopack、积分墙 |
| [21-问答与学院域.md](21-问答与学院域.md) | ask/edu 域、SSR 特征 |
| [24-文章到GitCode联盟跳转链路.md](24-文章到GitCode联盟跳转链路.md) | 正文 link.gitcode.com 短链→302→带 utm 的镜像URL、from_id/from_link 对应、登录态 isLogin=1 |

### 七、方法论
| 文档 | 细节点 |
|---|---|
| [22-七件套取证方法.md](22-七件套取证方法.md) | run-code --filename、base64 回执、跨域 fetch、会话纪律 |
| [23-失败诊断与墓碑清单.md](23-失败诊断与墓碑清单.md) | 全部失效/受阻点汇总、错误原文、替代路径 |

## 使用约定

- 读单篇即取该细节点的完整断言；跨细节点协同见各篇「协同」行。
- 需要可复核证据时，按母 SKILL 第 5 步「确定性 E2E 取证闭环」走 PASS 门禁。
- 失败/失效信息以墓碑形式（原文 + 替代）保留，防止未来重复踩坑；不写"长期 unknown"占位。
