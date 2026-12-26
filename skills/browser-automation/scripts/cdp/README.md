# scripts/cdp —— CDP 与多 agent 会话组

（本文件由 `references/toolbox.md` 拆分而来；命令参数以工具自身 `--help` 为准，端口/路径等运行时传参、不写死。）

## cdp.mjs —— CDP 薄封装（协议级能力补位）

连接一个调试端点的页面目标，提供三层用法：

```bash
python scripts/run.py cdp list [--host H] [--port P]                       # 列页面目标
python scripts/run.py cdp version [--host H] [--port P]                    # 浏览器版本
python scripts/run.py cdp eval <表达式> [--url-key K] [--port P]            # Runtime.evaluate
python scripts/run.py cdp send <Domain.method> '<params-json>' [--url-key K] # 发任意 CDP 命令
python scripts/run.py cdp repl [--url-key K]                               # 交互式 REPL
```

- `--url-key` 用子串匹配目标 url/title，不传则取第一个 page 目标。
- **domain 封装**：作为模块 import 时，`const c = withDomains(client); await c.Network.enable()` 把 `Domain.method` 映射成方法调用。
- **事件订阅糖**：`client.on('Network.requestWillBeSent', cb)` 返回退订函数；`client.once(event, cb)` 一次性订阅。
- **REPL**：输入 `Domain.method {json}` / `on <Event>` / `eval <表达式>` / `.target` / `.quit`。
- 内部维护 `id → callback` 映射与超时，区分命令响应与事件通知，全部原生实现。

适用：需要协议级能力（拦截、注入脚本、性能/网络 domain）而官方 CLI 无对应命令时。

## crypto-hook.mjs —— 加解密链路的只读观察器

逆向加解密链路时，列出页面可用的 crypto/编码函数，并在导航前注入只读包装，记录调用的函数名与参数摘要（不改返回值、不替页面算结果），观察完移除注入。

```bash
python scripts/run.py crypto-hook list --port <端口> [--url-key <目标>]
python scripts/run.py crypto-hook watch --apis "<函数路径,逗号分隔>" [--trigger <触发表达式>] [--wait <毫秒>] --port <端口> [--url-key <目标>]
```

- `list`：探测 `crypto.subtle.digest/encrypt/decrypt/sign`、`atob`/`btoa` 等哪些在页面可用。
- `watch`：只接受点路径形式的函数名（防注入），注入包装 → 可选执行触发表达式 → 读回调用日志 → 移除注入。日志只记字符串前缀与字节长度等摘要，不落完整机密。
- 用于观察链路、不在本工具里实现加解密；配合 `cdp send` 做更细的控制。

## daemon.mjs + agent.mjs —— 多 agent 共享守护进程

一个常驻进程持有到浏览器的**一条** CDP 连接，多个 agent 作为不同 owner 共享，彼此隔离。

```bash
# 启动/停止/状态
python scripts/run.py agent ensure --port P [--idle 秒] [--forget 秒]
python scripts/run.py daemon status
python scripts/run.py daemon stop

# 每个 agent 带自己的 owner（也可用环境变量 BA_OWNER）
python scripts/run.py agent register --owner A
python scripts/run.py agent new-tab <url> --owner A          # 新建标签（浏览器支持时）
python scripts/run.py agent attach --owner A --url-key K     # 接管现有标签（不能新建时用）
python scripts/run.py agent list --owner A
python scripts/run.py agent select <targetId> --owner A
python scripts/run.py agent eval <表达式> --owner A
python scripts/run.py agent exec <method> '<params-json>' --owner A
python scripts/run.py agent events --owner A                 # 取该 owner 的事件缓冲
python scripts/run.py agent release --owner A                # 归还该 owner 的标签

# 强制接管别人的标签（谨慎）
python scripts/run.py agent attach --owner B --url-key K --force
```

机制：
- **owner 标识**：每条命令带 `--owner`，子 agent 必须显式指定，否则会撞到同一个 owner。
- **标签所有权**：标签归属某个 owner，其他 owner 操作会报 `tab-taken`；`--force` 显式抢占。
- **并发协调**：单连接 + per-owner 状态表（标签集/当前标签/事件缓冲）+ 本地 IPC（回环 HTTP + token），命令串行化处理。
- **attach 优先**：某些浏览器（如固定窗口的桌面应用）不支持 `new_tab`，用 `attach` 接管现有标签。
- **回收计时器**：`--idle` 秒后归还非当前标签，`--forget` 秒后释放整个 owner（默认可由调用方传）。

适用：多个 agent 需要复用同一登录态浏览器、且要避免互相踩踏时。

## 端口被失效旧壳占用时的判据

`/json/version` 返回 200 只说明调试端点存活，**不等于页面已正常渲染**：旧壳白屏、渲染进程被沙箱阻断时，页面级 `Runtime.evaluate` 会全部超时，此时不可再起第二个壳叠加占用端口。

复用既有调试端口前，必须先做页面级探活（例如对已打开的 page 目标执行 `cdp eval '1+1'` 或等价 `Runtime.evaluate` 并核对返回值）：

- 探活通过 → 直接复用该壳与登录态；
- 探活失败 → 报明确错误并退出（非零退出码），提示先处置失效旧壳，不静默叠加双壳、不把 `/json/version` 200 当作就绪。

若 WebView2 渲染进程被沙箱阻断，须在控件创建**前**经环境变量注入 `--no-sandbox` 并重启壳，再按上述判据复验。
