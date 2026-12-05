# scripts/evidence —— 证据链组

（本文件由 `references/toolbox.md` 拆分而来；命令参数以工具自身 `--help` 为准，端口/路径等运行时传参、不写死。）

## evidence-pack.py —— 证据打包（缺陷复现/录制判据的落地）

把散落的截图/录制/trace 按步骤整理成报告目录 + 清单。

```bash
python scripts/run.py evidence-pack steps.json --out ./report [--title "覆盖标题"]
```

`steps.json` 形如 `{"title":"...","steps":[{"n":1,"desc":"...","files":["/path/01.png"]}, ...]}`。输出 `report/manifest.md`、`report/index.json`、`report/evidence/`（复制并重命名，带 sha256）。**只读源文件、只写目标目录**。

## debug-capture.py —— 调试证据链编排

把调试证据链（开始捕获→复现→停止→打包）编排成一条命令。先启动 trace，再执行给出的复现命令，然后停止 trace，把控制台/网络日志与 trace 清单整理成报告目录；只用 Python 标准库，浏览器操作通过命名会话的 playwright-cli 完成。

```bash
python scripts/run.py debug-capture --session <session> --repro "<复现命令>" --out ./debug-report [--pack]
```

`--repro` 是一条 shell 命令（目标选择器建议不带引号或用双引号，避免被 shell 二次解析）；`--pack` 额外调用 `evidence-pack.py` 生成 `evidence/` 子目录。产物：`steps.json`、`console.txt`、`network.txt`、`trace-manifest.md`、`capture.json`。判据见 `references/Web自动化测试/core/flaky-triage.md` 的调试证据链流程。
