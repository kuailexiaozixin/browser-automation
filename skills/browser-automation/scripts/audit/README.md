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
