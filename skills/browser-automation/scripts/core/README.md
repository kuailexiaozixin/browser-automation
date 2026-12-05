# scripts/core —— 环境检测组

（本文件由 `references/toolbox.md` 拆分而来；命令参数以工具自身 `--help` 为准，端口/路径等运行时传参、不写死。）

## detect.py —— 自动检测（技能第一项的唯一入口）

环境检测是任何任务开始前的必经步骤：识别系统/浏览器/Node/七件套/Extension/缓存与子技能新旧，输出结构化结果供决策。

```
python scripts/run.py detect
python scripts/run.py detect install
python scripts/run.py detect update
python scripts/run.py detect help
```

判读方法与输出契约见 `SKILL.md` 第一项；本工具不写死任何路径/版本，一律以检测结果为准。只检测与安装依赖边界内的工具，不下载浏览器、不装重型工具。
