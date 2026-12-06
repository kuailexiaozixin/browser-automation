# extract/ 工具组

零第三方依赖（Python 标准库；`page-markdown` 经官方 playwright-cli 通道执行，不自起浏览器）。统一入口：`python scripts/run.py <工具名> [参数...]`，参数以各工具 `--help` 为准。

| 工具 | 入口 | 何时用 |
|---|---|---|
| `har-diff` | `har-diff.py` | 对比两次录制的 HAR，自动区分参数与固定值（逆向流程） |
| `table-extract` | `table-extract.py` | 结构化表格/列表提取，输出 JSON/CSV + coverage 元数据（不假设完整） |
| `crawler` | `crawler.py` | 零依赖轻量爬虫引擎（robots/限速/去重/BFS·DFS/边界/退避/续爬/字段提取） |
| `compact-snapshot` | `compact-snapshot.py` | 把 playwright-cli 快照 YAML 转稳定 `@eN` 清单；`delta` 只回新增/消失/文字变化；`refs` 查 `@eN -> eN` 映射。基线 `.compact_snapshot_baseline.json` 落当前工作目录 |
| `resolve-snapshot` | `resolve-snapshot.py` | 在同一基线下把稳定 `@eN` 解析为当前快照的原生 `eN`，输出可执行的 `playwright-cli click/fill` 命令形 |
| `page-markdown` | `page-markdown.py` | 把已渲染页面读成 markdown（页内 DOM_TO_MD 载荷经官方 `playwright-cli run-code` 执行，不自起浏览器、不走裸 CDP）；支持 `--outline`（只出标题大纲）、`--filter`（只留含关键词的段落，标题恒留）、`--current`（读当前活动标签页，不导航） |
| `annotate` | `annotate.py` | 在已打开页面上画红框编号覆盖层并截图，产 `labels.json`（标签/id/名/aria/文本/视口坐标）；画完自删覆盖层。用官方 `run-code` 通道，不自起浏览器。截图在会话 cwd 的 `.playwright-cli\page-*.png` |
| `if-changed` | `if-changed.py` | 跳变单帧判定：页内 DOM 签名（可交互元素 标签/id/rect/文本 串）与前帧比对，变了才经官方通道存截图帧；只做单帧，轮询由调用方驱动。**非像素差分**（页内 drawImage(documentElement) 本机实测 TypeError，不可行），签名只覆盖可交互元素面 |
| `react-renders` | `react-renders.py` | React 重渲染分析 + Suspense 分类（官方通道；载荷迁自 PlayWright react_renders.py 页内三段）：遍历 fiber 分类 Suspense(tag13)/Offscreen(tag22)，`--watch` 窗口内经 DevTools 提交钩子采热点。dev 构建最佳，生产构建计数为空附 note |
| `react-introspect` | `react-introspect.py` | React 深度内省（官方通道；载荷迁自 PlayWright react_introspect.py 页内遍历）：组件名 + props + state + hooks，值截断/深度限制/循环保护。dev 最佳，生产名混淆 |
| `human-move` | `human-move.py` | 拟人曲线鼠标移动（官方通道；几何纯函数迁自 PlayWright human_move.py）：二次贝塞尔 + smoothstep 缓起缓停 + 中间抖动 + 不等速节律，逐航点一次 run-code 移动（命令数=航点数，长距离慎用；`--dry-run` 只算路径） |
| `web-vitals` | `web-vitals.py` | Web Vitals 五指标（官方通道；INJECT 载荷迁自 PlayWright web_vitals.py，纯 PerformanceObserver）：ttfb/lcp/cls/fid/inp。边界：官方通道无导航前 init script，只对已打开页注入，CLS 为注入后增量、历史事件靠 buffered 补读、TTFB 取 navigation entry |
| `webmcp` | `webmcp.py` | 页面 WebMCP 工具列举/调用（官方通道；COLLECT/CALL 载荷迁自 PlayWright webmcp.py）：读 `document.modelContext ?? navigator.modelContext`，过滤非本页工具。CALL 参数形态：executeTool(tool, 对象) / tool.invokeTool(name, 对象) / invokeTool(name, 对象) 三路（mock 页实证）。真实页需 Edge 加 `--enable-features=WebMCP` 自起，官方通道浏览器由 cli 管理无法加该参数；真页已验（2026-12-06 headed Edge 158：原生面=document.modelContext，registerTool→await getTools()→executeTool(原生实例,对象) 全通；`'window' in t` 对本页工具同样成立、不得作剔除条件；探针在 ba-staging/webmcp-live-probe*.py），mock 页亦已验 |
| `screenshot-diff` | `screenshot-diff.py` | 两帧 PNG 像素差（纯标准库 zlib+struct 解码，不引 PIL）：基线与当前同尺寸同 scale，逐像素 RGB 比对，任一通道差 > `--threshold`（默认 0）记变化；输出 `{matches, changedPixels, totalPixels, changedRatio, width, height, threshold}`，自比恒 0（2026-12-05 与 PIL 版对拍 2189 一致）。只支持 8-bit 非隔行 PNG |
| `occlusion` | `occlusion.py` | 遮挡探测（官方通道；elementFromPoint 中心点判定）：目标被盖住时回 `covered:true` + 遮挡物 `{tag,id,cls,text}`——补官方 click/fill 无遮挡信号的缺口（2026-12-05 实跑：基线 false → 盖住 true(top=__occ_overlay) → 移除回 false）。选择器为 CSS 选择器，先探再点 |

## 纪律

- `compact-snapshot` / `resolve-snapshot` 只处理快照文本，不连浏览器；基线文件落 cwd，同一任务内保持同一 cwd，否则 `@eN` 编号会漂移。
- `page-markdown` 在官方命名会话中执行（`--session` 必填）；输出 `--out` 文件为 600 权限，stdout 末行输出 JSON 统计 `{ok,url,source,chars,headings}`。
- 迁移定性：`page-markdown` 只迁来源页内 DOM_TO_MD 载荷，来源的 Python playwright 壳与自起 Edge 不迁；`annotate` 只迁来源页内覆盖层载荷（纯 DOM/CSS 绘制），`if-changed` 的 PIL 灰度像素差不可迁（改页内 DOM 签名）；`react-renders`/`react-introspect` 只迁来源页内三段/遍历载荷（本机无真 React 进程，载荷逻辑经 mock fiber 页验证为真，见各文件头部）；`human-move` 只迁纯几何 `gen_path`（逐航点官方通道）；`web-vitals` 只迁 INJECT 载荷（官方通道对已打开页注入，边界见表）；`webmcp` 只迁 COLLECT/CALL 载荷（真页已验：自起 headed Edge 158 原生 document.modelContext 注册→枚举→执行全通，探针 ba-staging/webmcp-live-probe*.py；`'window' in t` 非剔除条件）。其余来源模块定性见 `references/toolbox.md`「来源模块迁移定性」表（webgpu/doctor/视频/会话/金库/看板关闭理由、Mock/Trace 已覆盖理由）。
- 载荷纪律：回执一律 base64 单行；页内 IIFE 必须用表达式体 `() => (<IIFE>)` 强制返回，块体形 `() => { <IIFE> }` 不 return 会让回执恒为空串（tidb6 探针定因，两件 React 工具曾共同踩中）。
