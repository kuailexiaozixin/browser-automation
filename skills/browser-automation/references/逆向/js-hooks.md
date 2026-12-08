# JS hook 片段库：零依赖、可直接下发到页面的取证片段

## 判据（why，工具无关）

把"盯页面自己怎么组装参数、写存储、做编码"的观察者代码当场下发到页面里——按用途分组的片段（network / storage / crypto / dom / runtime）+ 统一降噪 + 反例清单。全部纯页面 JS：零依赖、不引第三方库、不改站点源码；下发即生效、刷新即消失。它是"弹药"，不是"阶梯"——取证深度分级与契约验证在 `js-reverse-workflow.md`（L1-L5 阶梯），本篇只给可下发的片段本体与挂上之后的读法。

**一条验收纪律**：挂上 hook 之后的读数只算线索——**摘掉 hook 复现一次，读数一致才当验收**。带着 hook 跑绿，等于用被怀疑的对象自证它自己。三条配套纪律（都踩过坑）：

- `document.cookie` 钩子只看到 **JS 写入**；cookie 若来自 `Set-Cookie` 下发，必须同时查响应头——两条来路分不开就会把服务端下发读成页面自写。
- 挂 hook 会双向暴露：页面也能用 `Function.prototype.toString` 看出 `btoa`/`fetch` 被换过（`js-reverse-workflow.md` 加密入口一节）。报"页面在反调试"之前，先排除**我们自己更早的注入**。
- 注入进不去先分清是不是 CSP 拦的：`page.evaluate` 与"新文档执行脚本"类注入不受页面 CSP 约束（已测事实），多数"挂不上"跟 CSP 无关（见 `detect` 域的 csp 篇）。

**什么时候读**：

- 盯一个可疑参数**在页面里被谁组装、何时编码**：先挂 network 组找请求，顺发射栈换 crypto 组在编码收口读明文。
- SDK 型页面：xhr 与 fetch 同时走，**漏一条就会误判"签名函数没跑到"**——两条通道都要挂。
- cookie / 存储读不到，想分清"JS 写入"与"Set-Cookie 下发"两种来路。
- 想知道注入代码从哪进来（动态 chunk、Worker、Blob）、页面在等什么节点出现。
- 程序化批量装配片段：run-code / 脚本里 import 装填器，按组拼装。

**为什么挂 hook 后的读数只算线索、必须摘掉复现才验收**：hook 改变了被观察对象本身——带着它跑绿，等于用被怀疑的对象自证它正常（观测者效应）。判据因此钉死"摘掉 hook 复现一次、读数一致才当验收"，把"观测工具是否引入了偏差"从隐含假设变成显式检查。这是逆向取证里最容易被跳过、也最致命的一步。

**为什么 SDK 型页面 xhr 与 fetch 两条通道都要挂**：页面网络栈常同时走 XHR 与 fetch（不同库、不同入口）。只挂一条，漏掉的那条就会把"签名函数没跑到"误判成"没触发"——实际上触发的是另一条通道。判据是"按请求实际走的协议挂对应 hook，两条都挂"，漏挂一通道是这类误判的头号成因。

## 片段分组（what）

### network

- **XHR.open 按 URL 片段下 debugger**：包 `XMLHttpRequest.prototype.open`，`String(u).indexOf(frag)>=0` 时 `debugger`；盯断住时调用栈里第一个非框架函数。
- **setRequestHeader 盯签名头**：包 `setRequestHeader`，正则命中（`authorization|x-sign|x-s|token` 之类）打 `[hdr]` 值前 200 字 + `console.trace`。
- **fetch 包装**：SDK 页常走这条；漏挂它，XHR 全绿也可能签名根本没经 XHR。打 `[fetch]` url/method + trace。
- **WebSocket 双向**：包 `WebSocket.prototype.send`（`[ws>]`）与 `message` 事件（`[ws<]`）；盯发出去与回来的帧族是不是同一条握手。
- **jQuery 存在时优先包 `$.ajax` 层**：多数拦截器挂在这，比包 XHR 更接近变异点。
- **postMessage 双向**：`[msg<]`（origin+data 前 200 字）与 `[msg>]`；bridge 页里 SDK 与主文档互相投的载荷从这里过。
- **逃逸 isolated world**：Console 默认执行层摸不到主世界对象时，把 hook 体经主世界 `<script>` 注进去自执行（createElement + appendChild + remove）。

**盯什么字段**：断住后的业务栈帧；`[*.stack]` trace 行里第一个非框架函数（callFrames 的字段陷阱见 `js-reverse-workflow.md` 发射栈节）。**命中后下一步**：顺发射栈定位组装点 → 挂 crypto 组在编码收口读明文 → 摘 hook 复现。

### storage

- **cookie 描述符覆写**：沿原型链找 `cookie` 描述符的真正 owner 再覆写 get/set（别假设挂在 document 实例或固定原型上）；写入打 `[cookie=]` + trace。
- **Storage.prototype 一对覆盖**：local+session 的 `setItem`/`removeItem`，打 `[store=]`（含命名空间）/`[store-]`。
- **判据（不是钩子）**：`localStorage.foo = value` 这类属性赋值**不走 setItem**，只挂上面会误判"没有写入"——两条写入路径要分开看。

**盯什么**：`[cookie=]` 写入串与栈；Set-Cookie 来路 hook 看不见（验收纪律第一条）。

### crypto

- **btoa/atob**：签名类参数最常见的编码收口，命中即见入参明文；包装的 `toString` 伪装成 native（只骗朴素检测——页面也能反测我们，见验收纪律第二条）。
- **SubtleCrypto 原型**：改**原型**比改 `window.crypto.subtle` 实例更稳；逐方法（digest/encrypt/decrypt/sign/verify/deriveBits/deriveKey/importKey/wrapKey/unwrapKey）打 `[subtle]` 算法名与首参 + trace。
- **随机源与编码器长度指纹**：`getRandomValues` 打申请长度、`TextEncoder.encode` 打原文前 200 字。

**盯什么**：`[subtle]` 第一参的 algorithm name 与被喂数据前 200 字；`[btoa]` 入参明文（拿到明文=拿到组装点的下游一步）。命中后：把明文与输出记成**固定向量**，本地重放同输入同输出（L5），摘 hook 才当验收。

### dom

- **createElement/appendChild 只盯 script**：动态加载的签名器常从这里进来；`[script+]` 打 src 或正文前 120 字。
- **MutationObserver 看页面在等什么节点出现**：签名器常在元素就绪后才跑；只打前 5 条防刷屏。
- **canvas getContext 取用面**：指纹类页面常在 `getContext` 就露形。

**命中后下一步**：新 chunk 到手 → `bundle-reverse.md` 认模块图/解字符串；怀疑这些读取本身会被站点察觉 → 行为检测判据见 `captcha-and-challenges.md`（行为挑战的只读自检与通过观测）。

### runtime

- **JSON 成帧点**：`JSON.parse`/`stringify` 只对可疑键名（`sign|token|nonce|"ts"`）打栈，别全量转储。
- **eval 与 Function 构造器**：盯被求值文本前 80 字与发射栈。
- **Blob + createObjectURL**：sourcemap 与 Worker 常经它进页面；打 size/type。
- **Worker 构造器包装**：签名器藏进 worker 时，主线程能看到的只有入参这一步。
- **定时器定向观察**：按过滤串盯可疑回调（`debugger|sign|token|cookie`）；**绝不粗暴清空所有定时器**，那会把页面跑坏。

## 降噪与输出形状（how 侧纪律）

- 统一降噪契约五字段：全量开关（默认关）、载荷截断（片段内按 80/200 写死）、栈深上限（超出截断）、URL 过滤（只放命中子串的请求）、重复命中去重（**开全量前先看重复抑制——轮询页不去重会把 Console 刷死**）。
- 挂上后 Console **应当**看到的 tag 全集：`[hdr] [fetch] [ws>] [ws<] [ajax] [msg<] [msg>]`（network）；`[cookie=] [store=] [store-]`（storage）；`[btoa] [atob] [subtle] [random] [encode]`（crypto）；`[script+] [mut] [canvas]`（dom）；`[JSON.parse] [JSON.stringify] [eval] [Function] [blob-url] [worker] [timeout?] [interval?]`（runtime）。
- **栈行落到 `app.chunk.js:2345:12` 这一形才算"定位成功"**；只有 tag 没有栈（或栈顶全是框架帧）= 挂错层，先换通道/换世界（isolated world 逃逸见 network 组的逃逸片段）。

## 工具做法（how，命令形态）

片段是纯页面 JS，**下发通道**用本技能已有能力：

```
# 1) 程序化下发（导航前注入，页面脚本执行前装好）
python scripts/run.py cdp send "Page.addScriptToEvaluateOnNewDocument" '{"source":"<片段体>"}' --port <端口> --url-key <目标>
python scripts/run.py cdp send "Page.reload" '{"ignoreCache":true}' --port <端口> --url-key <目标>
# 2) 读回：控制台行 / 断点帧
python scripts/run.py cdp send "Runtime.enable" '{}' --port <端口> --url-key <目标>
#    订阅 consoleAPICalled 取 [tag] 行；断点命中后 Debugger.evaluateOnCallFrame 读暂停态
# 3) 摘除（验收前必须）
python scripts/run.py cdp send "Page.removeScriptToEvaluateOnNewDocument" '{"identifier":"<id>"}' --port <端口> --url-key <目标>
#    或 playwright-cli 会话里重新 open / detach 重置
```

`crypto-hook` 工具（`python scripts/run.py crypto-hook list|watch`）是**加解密函数**这一组的现成封装（list 列出页面可用函数、watch 导航前挂钩观察入参出参）；其余四组走上面的 cdp 手工通道。

## 反例清单（不做默认收录的四类）

1. **大范围去 debugger**（改写/短路全站 debugger 语句）：改动被测对象太深，读数不再代表原页面。
2. **替换所有 `console.*`**：会吞掉自己的 `[*.stack]` 行，还会触发依赖 Console 的页面逻辑。
3. **全局清 `setInterval` / 所有定时器**：把页面跑坏——要观察就按过滤串定向看。
4. **粗暴重写 RegExp、Date、Function.prototype.constructor**：全站求值语义被改掉，"命中"读数是钩子自己造出来的。

另有四类大副作用脚本不默认收录（埋点、广告、Worker 长连、第三方统计的全量流量改写）：它们改变出站请求集合本身，取证对象被自己污染了。要动先读验收纪律。

## 不得宣称

1. 只保证"片段能挂、读数能看"；**不保证读到的就是无 hook 世界**——验收判据永远回到"摘 hook 复现"。
2. hook 看见明文 ≠ 算法已还原：编码收口只是下游一步，组装点与固定向量验证走 `js-reverse-workflow.md` L3-L5。
3. 片段按"形状与上游同源、现场未逐组复测"对待——逐组补跑前不得宣称已实测。
4. hook 片段 ≠ 流量存档：一轮进出的留存与离线回放走 `har-diff` / HAR 通道，本篇只看不存。
5. 求解验证码、模拟执行环境、TLS 指纹伪装属依赖边界，不在本篇。

## 来源标注

- 判据 = 零依赖页面观察者的通用原则（按用途分组的片段、验收纪律、降噪契约、反例清单），工具无关。
- 命令 = 取自本技能 CDP 薄封装（导航前注入/读回/摘除）与 crypto-hook 工具面（加解密组现成封装）；片段本体是原生页面 JS（依赖边界内）。端口、url 关键字、过滤串一律现读、不写死。
