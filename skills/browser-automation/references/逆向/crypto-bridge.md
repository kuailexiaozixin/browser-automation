# 加解密链路的代理桥接（crypto bridge）

## 判据（why，工具无关）

`crypto-flow-reverse.md` 讲"挂钩观察加解密函数的入参出参"；本篇讲**把逆向结果变成可改包的测试通道**——这是加解密逆向的落地形态。判据：

- **桥接解决"Burp 里全是密文"的问题**：请求体加密、参数/请求头带签名时，抓包工具看到的是密文、无法直接改包重放。解法是在本地搭一条代理链：**客户端 → 解密端 → 抓包工具（改明文）→ 加密端 → 服务器**。测试者全程操作明文，目标仍收到合法密文。
- **可逆与不可逆要分清**：AES / DES / 3DES / SM4 等对称加密、RSA / SM2 等非对称方案通常可桥接；而 **Hash / HMAC 是单向的，不能"解密"**——诚实做法是明确告警"不可逆"，改用"把该步骤改写成恒等（identity）让明文通过"的绕过思路，再在出口重新计算摘要。假装能解哈希是错误行为。
- **混合方案要分解**：AES+RSA、会话密钥等混合加密，要按步骤链逐段识别，而非当成单一算法；每一段的输入/输出都要能在链上验证。
- **自动识别 + 人工确认**：编码识别（Base64 / Hex / JWT）可自动，算法识别可先按规则匹配再人工/AI 辅助；但生成的代码必须**对采样流量试算验证**，失败就回灌修正——不能生成完就信。
- **密钥与产物按机密对待**：含真实密钥的项目包、AI 配置、抓包数据不入版本库；只在授权测试/自有系统使用。
- **只在授权范围内**：拦截、解密、修改流量是针对你有权限评估的目标进行的；否则超出合法用途。

## 工具做法（how，命令形态）

本技能用七件套做**观察与验证**，不内置 mitmproxy 代理链或 Burp 扩展——那些是产品级组件。以下为七件套真实工具面，值现读不写死。

**1）用加解密观察器取得"算法 + 入参出参"事实**（本技能自带工具）：

```
python scripts/run.py crypto-hook list --port <端口> --url-key <目标>
python scripts/run.py crypto-hook watch --apis "<函数路径>" [--trigger "<触发表达式>"] --port <端口> --url-key <目标>
```

**2）手动挂钩加密函数入口/出口**（需要更细控制时，CDP 新风文档注入）：

```
python scripts/run.py cdp send "Page.addScriptToEvaluateOnNewDocument" '{"source":"<观察脚本>"}' --port <端口> --url-key <目标>
python scripts/run.py cdp send "Page.reload" '{"ignoreCache":true}' --port <端口> --url-key <目标>
python scripts/run.py cdp eval "<读回日志表达式>" --port <端口> --url-key <目标>
```

**3）对照"密文是否真的发出、发给谁"**：

```
playwright-cli -s=<session> requests
python scripts/run.py cdp send "Network.enable" '{}' --port <端口> --url-key <目标>
# 订阅 Network.requestWillBeSent / requestWillBeSentExtraInfo 收集请求与头
```

**4）验证一段算法假设**（Python / Node 标准库现算，不引入第三方依赖）：对称加密/摘要可用运行时标准库自行实现或核对已知向量；把观察器取得的明文、密钥、算法参数代入，看是否得到抓包里的密文/签名。命令因算法与语言而异，不在此固化。

**补位：chrome-devtools-mcp**：需要带调用栈的控制台、按内容过滤请求、在指定源码行打日志点时，用 `get_console_message` / `list_network_requests` / `get_network_request` / `set_logpoints`（配合 `evaluate_script` 读回）；参数以工具面为准。cdm 不提供代理桥接与加解密计算，这部分如实不在本技能做法内。

## 来源标注

判据 = 加解密链路桥接的通用原则（解密→改包→加密代理链、可逆/不可逆分清、混合方案分解、识别后试算验证、密钥与授权边界），工具无关；命令 = 取自本技能 CDP 薄封装、加解密观察器、playwright-cli 的命令面，chrome-devtools-mcp 工具名与参数取自其工具面。文中占位值一律现读、不写死。
