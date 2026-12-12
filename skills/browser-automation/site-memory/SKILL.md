---
name: site-memory
description: 持久记忆系统，为浏览器自动化任务提供跨会话的上下文保持能力。基于 Markdown 文件存储，支持索引管理、语义召回、多种笔记类型。**强制启用，记忆存储于本技能专属目录。**
license: MIT
---

# site-memory - 持久记忆子系统

**强制启用规则**：使用 browser-automation 技能时，必须自动启动 site-memory 子技能，记忆存储于本子技能专属目录。

## 记忆存储目录

实际布局（以 `memory-core.mjs` 的 `getRuntimeBase` 为准）：默认根目录是本子技能下的 `memory/`（可被 `--runtime-base` 或环境变量 `SITE_MEMORY_HOME` 覆盖），根下**只有 `INDEX.md` 与笔记 `.md` 文件**（flat），按 frontmatter 的 `kind:`（operator / guidance / context / reference）区分类型，**不再按 `notes/{operator,guidance,context,reference}/` 子目录分目录**（旧版布局，已废弃）。二进制证据（截图、trace、HAR、录屏）**不进记忆根**，只在本机仓外目录留存，笔记里只记指针。

```
site-memory/memory/
├── INDEX.md                  # 记忆索引（ensureMemoryRoot 自动创建，首跑为空）
└── <topic>.md                # 笔记文件（flat，按 frontmatter kind: 分类）
```

`manifest.json` 是 `scanManifest` 在内存中生成的清单，**不落盘**；文档里出现的 `manifest.json` 字样仅指这份内存清单，不代表磁盘上有该文件。

## 笔记格式

frontmatter 至少含 `name` / `summary` / `tags` / `kind` / `noteTypes`。示例（站点笔记见下文模板）：

```markdown
---
name: 登录偏好
summary: 用户偏好使用扫码登录
tags: [登录, 偏好, 扫码]
kind: guidance
noteTypes: [guidance]
---

当需要登录时，优先使用扫码登录方式而非账号密码。
```

## 强制集成规则

### 1. 任务开始时（Pre-Flight，四步缺一不可）

```bash
node site-memory/scripts/init-memory-root.mjs
node site-memory/scripts/build-recall-input.mjs --task "<当前任务描述>" --recent-tools "browser"
# 按 selectorUserPrompt/policyPrompt 选笔记后：
node site-memory/scripts/read-recalled-files.mjs --files "<note1.md,note2.md>"
```

读回的笔记注入当前任务上下文，据此调整行为（如登录偏好、已验证的最佳路径）。

### 2. 任务执行中

按召回笔记的断言执行；发现与笔记不一致时以实测为准，并为 Post-Flight 修正留痕（旧断言标 stale，不静默覆盖）。

### 3. 任务结束后（Post-Flight，强制）

将真机验证过的事实写入 `memory/` 根下对应笔记（按 frontmatter `kind:` 分类，一站一篇，禁止多站合并）。**写入前先过本技能「质量闸口」自检**；未验证、一次性现象、主观判断不写成断言。同步维护 `INDEX.md` 一行指针（`文件名 — 一句话摘要`），并跑校验。

## 快速使用

```bash
node site-memory/scripts/init-memory-root.mjs                                   # 初始化
node site-memory/scripts/build-recall-input.mjs --task "自动登录并下载报表" --recent-tools "browser,login"  # 召回
node site-memory/scripts/read-recalled-files.mjs --files "note1.md,note2.md"    # 读取
node site-memory/scripts/verify-notes.mjs                                      # 校验全部笔记结构
```

## 笔记类型说明

| 类型 | 用途 | 分类方式 |
|------|------|----------|
| `operator` | 操作记录（一次任务的操作流水与结果） | frontmatter `kind: operator`，文件直接放根下 |
| `guidance` | 用户偏好/规则/操作打法 | frontmatter `kind: guidance`，文件直接放根下 |
| `context` | 上下文信息（站点窗口期、风控形态等背景） | frontmatter `kind: context`，文件直接放根下 |
| `reference` | 站点手册（可重验断言） | frontmatter `kind: reference`，文件直接放根下，一站一篇 |

### Post-Flight 标签清理工作流（强制，写入前必做）

这是复跑/验证任务的收尾主流程，按 ①→⑤ 顺序走完；其中单会话长连是贯穿全程的纪律，孤儿组清理是终检不过时的回退分支。

1. **过程中即清（贯穿全程）**：每完成一站即 `tab-close` 关用完页签，常驻并发临时标签 ≤4；扩展会话优先 `--no-tab-group`。**单会话长连纪律**：一轮复跑只用一个固定会话名连接到底（如 `taxsop`），禁止为每站新建会话名——扩展桥每次全新连接必然新建一个 `about:blank` 页签（连接页直连转空白并认领），未带 `--no-tab-group` 时再建一个以会话名为标题的新组；断开只把组刷灰留存、不删组不关页。禁止逐个历史会话名试探 `attach`，禁止把 `attach`/`detach` 拆两轮调用。
2. **收尾清组**：在同一条命令链内 `attach` 紧接 `detach --close-tabs` 清组（会话自断时裸 `detach` 无效）。
3. **扩展页全枚举终检**：`tab-list` 只列本会话页签、`detach --close-tabs` 只关认领页，均覆盖不到自断会话遗留页（扩展管理页、接口直达遗留页）；终检优先一命令执行 `node scripts/cdp/postflight-tabs-cleanup.mjs --ext-id=<扩展ID>`（attach → 枚举 → 删 junk → 复枚举 → detach，exit 0 = 完成）；手写探针仅兜底。灰组数与自动化遗留页签数均归 0 才算 Post-Flight 完成，数字写入当次回复，不归 0 继续清。
4. **回退分支——孤儿组程序化清理**（终检仍有残留时；2026-12-05 实测通过，用户禁手动操作）：同一条命令链内单会话 `attach --extension=<通道> --no-tab-group` → `tab-new` 打开扩展管理页 → `run-code` 文件在扩展页上下文枚举组/页签 → 只删 `grey` 组内 `about:blank` 页签与未分组 `about:blank`（`chrome.tabs.remove` 批量，组自动消失），当前页与用户页跳过 → 删后复枚举验证并把组数/页数写入回复。普通页面上下文确无 `chrome.tabs`，禁止按组标题在页面上下文删组，禁止以反复新建连接冒充清理。详见治理文件「孤儿组程序化清理与单会话长连」。
5. **完成判定**：本流程与主技能/browser 生命周期治理同级；违反（攒到最后、裸 detach、每站新建会话、跳过双复核）视为未完成 Post-Flight。

## 一、reference 类笔记必须记录的信息（信息清单）

站点手册的目标是**隔会话可复跑整站任务**（取数 + 页面操作），不只是接口字典。每篇按以下小节写（标题原文即校验锚点，全部必填，不适用写「无」）：

### 1. ## 站点事实（接口轴）

- 直达最佳路径：URL/端点、方法、参数表（含必填/可选、默认值、枚举值域）。
- 响应结构：顶层键、结果数组路径、计数锚点字段、行内关键字段、分页口径（页码起点、每页上限、总数是否随分页变化）。
- 排序/筛选语义：精确 vs 模糊、任一命中 vs 全部命中、分类只认叶节点等站内约束。
- 正文取法：容器选择器、取文规则（只提哪些标签）、示例长度/计数断言。
- 数据窗口与去重：索引起止、一稿多发去重键、同稿异题处理。

### 2. ## 界面定位（UI 轴）

- **元素登记表**：每个关键元素一行——`元素 | 语义定位(role+name/文本) | CSS | XPath | frame/作用域 | count断言 | 回退`。语义定位优先；CSS 须稳定属性（id/testid/data-*），禁止脆弱结构链作唯一锚；XPath 只记经验证的代表式。
- **作用域**：iframe 名/id、shadow root、内部滚动容器、虚拟化与否；列表/详情/弹窗等状态切换点。
- **等待条件**：等什么（元素可见、计数变化、网络空闲、文本出现），禁写死等待秒数作唯一等待。
- ref 纪律：`playwright-cli` 快照 ref（`e15`）是会话临时编号，**禁止写入笔记**，必须翻译成上述语义定位器。

### 3. ## 会话与凭据（会话轴）

- **登录验证探针**：一条可执行判据（页面文本块、头像选择器、接口业务码），含正负两种形态。
- **存储清单**：cookie 名称（域/Path/HttpOnly/Secure/SameSite）、localStorage/sessionStorage 键名、请求头名、URL token 参数名——**只记名称与标志，禁止记值**。
- **获取方式**：cookie 用 `context.cookies()` 或 CDP `Network.getCookies`（HttpOnly 时 `document.cookie` 读不到属正常）；storage 键用 `page.evaluate` 读；token 的刷新触发条件（401/业务码/过期时长）与验证请求。
- **保存与复用**：storageState 适用工具（Playwright 库/Test runner 走 storageState；cli/mcp 走扩展复用日常 profile）、文件位置指针（仓外，不进记忆根）、失效症状。
- **不做事项**：不代登录、不绕验证码、不写死任何凭据值；遇墙标记受阻。

### 4. ## 交互流程（操作轴）

- 可复跑步骤序列：`动作 → 等待 → 断言` 三元组，一步一行；滚动/翻页/筛选/详情下钻各一条路径，首推最短路径。
- 失败分诊：每类失败（跳转登录、挑战页、空结果、`code!=0`、限流）对应的页面/响应判据与处置（停手标记、换路径、等窗口），不笼统写“失败重试”。
- 限速纪律：串行/间隔/单发要求及其触发症状（如连读被掐 TLS）。

### 5. ## 七件套取证（证据轴）

- 每类事实注明取证工具：接口与计数→`playwright-cli run-code`/`eval` 或 mcp `browser_evaluate`；元素与 a11y→snapshot/`browser_snapshot`、ChromeDevTools 元素与网络面板；cookie→`context.cookies()`/CDP。
- 证据指针：截图/trace/HAR/video 的仓外路径与日期（md 只记指针与结论数字，不粘二进制）。
- 双形态留痕：关键元素同记语义定位与至少一种代码定位（CSS 或 XPath 任一），便于换工具复跑。

### 6. ## 复核记录

- 每次真机验证追加一行段：日期、登录态、工具、关键断言数字（状态码、总数、行数、长度）。
- 结论三值：`valid`（断言仍成立）/ `stale`（已变，本次已修正）/ `unknown`（本次未验到）。unknown 如实保留，不擅自当成立、也不删除。

通用硬纪律（写入任何一节时适用）：

- **存断言不存散文**：每条写成「在某路径下应看到什么」的可复验形式，不写无法判对错的结论。
- **先验后写**：写前在页面/接口实测通过；验不了的入「未验证」口头说明，不进 reference 断言。
- **一站一篇**：新站新建文件，不往他站文件追加；更新只改本篇并追加复核记录。
- **best path 优先**：能直达 API/URL 就不模拟点击，但 UI 路径仍记录（作回退与无 API 站的唯一路径）。
- 生成骨架可用 `python scripts/run.py site-forge`（`--from-requests` 从请求清单归纳端点）、空模板用 `site-note`；产物 `verified` 恒为 `false`，真机验证后再置 true。

## 二、写作 SOP（逐篇执行，不得跳步）

1. **定位**：打开站点，确认要记的页面/端点（列表、详情、登录态各至少一处）。同域原则：先 `goto` 同域首页再发站内请求。
2. **接口取证**：按「站点事实」逐项发请求，记录状态码、顶层键、结果路径、计数与分页实测数字。解析失败先修解析脚本再下结论，禁止拿脚本 bug 当站点结论。
3. **界面取证**：用 snapshot 定语义定位，再用页面求值核 CSS/XPath 的 `count()` 与唯一性；登记 frame/滚动作用域与等待条件。
4. **会话取证**：列 cookie/storage 名单（值不外泄），跑登录探针正负两形态，确认获取方式与刷新条件。
5. **流程复跑**：按「交互流程」从入口完整跑通一条取数或操作路径，含失败分诊各判据至少触发/排除一次。
6. **成稿**：按模板六节组织（`## 站点事实` / `## 界面定位` / `## 会话与凭据` / `## 交互流程` / `## 七件套取证` / `## 复核记录`），标题原文照抄。`name`/`summary` 与 INDEX 一行同步更新。
7. **过闸**：跑 `node site-memory/scripts/verify-notes.mjs`，本篇六节齐全、无 ref 编号、无凭据值形态、无悬空 INDEX 行后才算完成。
8. **回写**：追加复核记录行（日期+数字+三值结论）。导航类/通用站（登录、跳转、风控盘点）可按需取舍接口小节，但 UI、会话、证据三节仍须按实测填写，不适用写「无」并说明原因。

复跑（改版后回归）SOP：对既有六节断言逐条重测 → 成立标 valid、新数字入复核记录；变化标 stale 并就地修正该条；未测标 unknown 并保留原文。禁止整篇重写覆盖历史复核行。

**失败处置（用户令 2026-12-06，强制）**：复跑失败的断言不得止步于标 unknown——先穷尽绕行（换端点/监听 route/换域名分流/波动窗口重试，至少两种替代路径），全部失败后**删除该失败内容**（相关小节/条目移除，留一行墓碑：日期+失败方式+待登录态重估），不以 unknown 长期占用笔记；**整个案例所有断言均失败时删除整个案例文件并同步 INDEX**；删除前须确认绕行已穷尽且有实测证据（错误码/关页/404 原文），凭据/登录墙类失败不得用代登录绕过。

## 三、质量闸口（写入前自检，缺一不写）

- [ ] 真机验证过（五步 SOP 全走），每条断言可重验并带数字。
- [ ] 六节齐全；`界面定位` 每个关键元素含语义定位与代码定位、count 断言、作用域。
- [ ] `会话与凭据` 只记名称/标志/获取方式，**无任何凭据值**（无 `Bearer ` 实值、无长随机串、无 cookie 值）。
- [ ] 无 `e15` 类快照 ref、无写死端口/路径/用户目录。
- [ ] `INDEX.md` 有本篇一行且文件名与磁盘一致；跑通 `verify-notes.mjs`。
- [ ] 证据指针可达（仓外截图/trace/HAR 路径存在）或已注明「未留档」。

**强制规则（不可跳过）**：
1. **Pre-Flight**：任务开始前必须按序执行初始化 → 召回 → 读取 → 注入上下文，四步缺一不可。
2. **Post-Flight**：任务结束后必须将操作记录或上下文写入对应笔记；站点笔记按第二节 SOP 成稿并过第三节闸口。
3. **记忆存储**：所有笔记必须存于 `site-memory/memory/` 专属目录，二进制证据不进记忆根，只记指针。
4. **违规处理**：跳过 Pre-Flight / Post-Flight 或质量闸口任意步骤 = 违反本技能强制规则。
