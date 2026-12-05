# scripts/scaffold —— 生成与生命周期组

（本文件由 `references/toolbox.md` 拆分而来；命令参数以工具自身 `--help` 为准，端口/路径等运行时传参、不写死。）

## site-note.py —— 站点手册模板

生成统一格式的站点手册模板，供逐站真机验证后填写。

```bash
python scripts/run.py site-note example.com --scene search --out ./references/爬虫
```

`--scene` 取 `search|scrape|login|checkout|api`。模板含 frontmatter（含 `verified: false` 提醒）与"直最佳路径/备选路径/计数锚点/风控/登录态/坑"章节。已存在的文件不覆盖。

## site-forge.py —— 半自动站点手册骨架

给一个已打开目标页的 playwright-cli 会话，抓取页面客观线索（标题/URL/可见链接/表单字段/标题结构），生成站点手册骨架。抓取到的是**线索不是已验证路径**，骨架里 `verified` 恒为 false，路径仍逐站真机验证后填写。

```bash
playwright-cli -s=<session> open "<url>"
python scripts/run.py site-forge --session <session> --domain example.com --scene scrape --out ./references/爬虫
python scripts/run.py site-forge --domain example.com --scene search --out ./notes --no-capture   # 仅空骨架
```

`--from-requests <请求清单.json>` 从请求清单（与 `har-diff.py` 输入同格式）静态归纳 API 端点线索，写进骨架的"请求清单线索"章节——端点是否可用、参数含义仍须真机验证。内部用 `run-code --filename` 从临时文件加载只读抓取脚本，避免 shell 转义问题；临时文件用完即删。抓取失败会告警并退化为 site-note 式空骨架。已存在文件不覆盖。

## pw-scaffold.py —— Playwright 测试项目骨架生成器

生成 config / 页面对象（POM）/ 用例 / CI 工作流的可改模板骨架，把测试工程化约定落成起点。只生成文件，不安装依赖、不运行测试。

```bash
python scripts/run.py pw-scaffold --lang node --out ./e2e --with-ci --base-url https://example.com
python scripts/run.py pw-scaffold --lang python --out ./e2e --with-ci --with-structure --with-manifest
```

`--lang` 取 `node|python`；`--with-ci` 生成 CI 工作流骨架；`--with-structure` 额外生成 fixture / 标签筛选 / global-setup 三类工程结构骨架；`--with-manifest` 额外生成清单 / 覆盖度 / 选择器审计三个 JSON 骨架（机器可读字段固定、值为占位）；`--base-url` 作为 baseURL
占位。生成内容遵循：语义定位器优先、断言自动等待、输入前读回事实、trace on-first-retry、CI 重试与报告上传。模板是骨架，按项目实际调整；已存在文件不覆盖。相关的定位/等待/稳定性判据见 `references/Web自动化测试/`
下各篇。

## with-server.py —— 被测服务器生命周期管理

一条命令完成"启动服务 → 端口探活等就绪 → 执行命令 → 清理服务"，省去手工启停与残留进程。

```bash
python scripts/run.py with-server --server "npm run dev" --port 5173 -- python automation.py
python scripts/run.py with-server --server "python -m http.server 8000" --port 8000 \
    --server "cd backend && npm start" --port 3000 -- python test.py
```

`--server` / `--port` 可重复且须一一对应；`--timeout` 是每个服务的就绪超时秒数；`--` 之后是要执行的命令（原样透传）。就绪判据为目标端口可建立 TCP 连接。无论执行命令成功或失败，`finally` 都会终止整棵服务进程树（Windows 用系统自带的 taskkill 递归终止，POSIX 用进程组），避免 shell 派生子进程变孤儿。服务命令在 shell 中执行以支持 `cd` / `&&`。
