# scripts/audit —— 测试资产反向审计组

（命令参数以工具自身 `--help` 为准，端口/路径等运行时传参、不写死。）

本组工具回答"**已有的测试资产覆盖得怎么样、哪里脆弱**"——与 `scaffold/`（正向生成骨架）互补：scaffold 造起点，audit 反向查缺口。全部只读源码/清单/报告、只写报告文件，纯静态分析、不运行测试，只用 Python 标准库。

## generate-manifest.py —— 从前端源码生成清单骨架

与 `pw-scaffold --with-manifest` 的空骨架互补：本工具从真实源码抽取路由、标题、按钮、链接、表单字段、表格、对话框、API 调用线索，生成一份**待人工核对**的清单。扫描结果是线索不是事实，未验证项保持占位。

```bash
python scripts/run.py generate-manifest --root <项目根> --out <manifest.json> [--pretty]
```

## audit-selectors.py —— 选择器稳定性审计

扫描前端可交互元素，统计是否带稳定属性（id / data-testid / aria-label / name / placeholder / href），给出稳定性评分与需改进元素清单。

```bash
python scripts/run.py audit-selectors --root <项目根> --out <audit.json> [--pretty]
```

## check-coverage.py —— 测试资产覆盖度检查

对照 manifest 声明的页面/元素与实际用例文本，推断行为信号覆盖情况，输出五级覆盖度（full/partial/missing 等）。静态匹配，completeness 不为 true，未命中须人工复核。

```bash
python scripts/run.py check-coverage --manifest <manifest.json> --tests-dir <用例目录> --root <项目根> --out <coverage.json> [--pretty]
```

## analyze-failures.py —— 失败归类与修复计划

读 Playwright JSON 报告，把失败用例按原因归类（locator/timeout/assertion/navigation/permission/network/data/other），每类给修复建议，输出修复计划 JSON。

```bash
python scripts/run.py analyze-failures --report <results.json> --out <plan.json> [--rerun-command "<命令>"] [--pretty]
```

## self-check.py —— 技能自回归门（离线、只读）

断言本技能自身的关键面在位（当前 38 门），不启浏览器、不杀进程、不写文件：

- **S1** SKILL.md 关键段在位（路由优先级 / 版本锁 / 本地构建+Edge 注册路径 / 扩展 ID / 不走 esbuild 铁律 / 浏览器生命周期铁律 / 标签收尾）；
- **S2** `run.py` 工具映射完整（install-extension 在列、无参默认 CheckOnly、`help` 可列工具、**TOOLS 无重复键**——重复键后者静默覆盖前者，曾漏；**映射目标脚本全部在位 + .py 语法可解析**）；
- **S3** install 脚本 `-CheckOnly` 离线可跑（exit=0 且含 `No changes made.`；**S3.4** 断言 Edge 定位腿在位——输出须含 `Edge executable found=True`，防 32 位宿主里 `GetEnvironmentVariable` 取不到 32 位目录导致定位退化）；
- **S4** 构建链可复现（`build.mjs` 在位 + `dist/manifest.json` 在位 + manifest key 钉死 + esbuild 绕法 + TypeScript 编译器 API）；
- **S5** 几何纯函数离线可验证（`human-move.py` 在位 + `--dry-run` 出航点回执，不碰浏览器）；
- **S6** install 文档与 build 链一致（`toolbox.md` install-extension 行写「已迁 + 实跑打通」，不再写「未实跑」，防 build 链改动后文档漂移）；
- **S7** `subskills/SOURCES.json` 内部一致（entries 的 `origin` 版本与 `packageVersion`、`sources` 面声明版本对齐，无 1.14/1.15 错配；npm origin 取最后一个 `@` 后版本以避 `@scope` 前缀误判）；
- **S8** subskills 文件完整性（`SOURCES.json` 的 `files` 登记 bytes/sha256 与磁盘一致，防子技能字节漂移）；
- **S9** references 跨域 `.md` 链接可达（references 文件里的相对 `.md` 链接不指向缺失文件，防文档漂移后跨域断链）。
- **S10** vendor 家族（`chrome-devtools-mcp` / `cuawright-web` / `playwright-cli`）`references/` 跨域 `.md` 链接可达——补 S9 只扫顶层 `references/` 的盲区（家族自带 references 与顶层不同根）。
- **S11** 文档闭包三门（防「加了新件/新工具/新子技能但 SKILL.md 或 toolbox.md 没跟」）：
  - **S11.1** `references/` 无孤岛篇——每篇 .md 必须能从 `SKILL.md` 直接点名或从别的 reference 篇相对链接走到（当前 107 篇，全可达）；
  - **S11.2** `run.py` TOOLS 映射的每个工具名在 `references/toolbox.md` 里有一行（当前 33 工具全在 toolbox 表里）；
  - **S11.3** `subskills/` 下每个子技能目录名在 `SKILL.md` 被提名（当前 3 个：`chrome-devtools-mcp` / `cuawright-web` / `playwright-cli`）。
  - 三门判据都带**非空断言**（`len(...) >= N`），防首版 S2.7 那样的「一个都没扫到就恒 PASS」空洞门。

全部 PASS exit=0，任一 FAIL exit=1。纯只读；S3 调 install 脚本的 `-CheckOnly`（本身 NoRelaunch 只读），不碰浏览器。

> **编号说明**：`S3.2 / S4.3 / S5.2 / S7.2 / S8.2` 各在源码里出现两次——第一次是 try 分支的成功断言，第二次是 except 分支的「可跑」断言（try 抛异常时只报 except 那行，门号与成功路径同）。所以 `run.py help` 会列 38 条门名，但去重后是 35 个门号；本 README 按 38 条「检查事件」计数（每次 try 跑或每次 except 触发记一条），与 `self-check` 输出的 `=== self-check: N checks` 一致。

```bash
python scripts/run.py self-check
```
