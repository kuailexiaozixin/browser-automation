# 实时通信测试（WebSocket / SSE）

## 判据（why，工具无关）

- **连接先于消息**：WebSocket 是在导航时建立的。要监控消息，须在导航**之前**挂好监听或等待连接的 Promise；导航后再挂会漏掉早期帧。
- **双向都要看**：不仅要验证"收到了服务端推送"（framereceived），也要能捕获"客户端发出的帧"（framesent）——许多协议握手靠客户端首帧。
- **实时断言用轮询/事件，不用固定 sleep**：消息到达时机不定，用"等到消息数达标/内容匹配"的轮询断言，而不是 `sleep(3)` 赌它到了。
- **重连要单独测**：断网→重连是独立场景，需验证连接能恢复、消息续上；不能只测"连得上"。
- **mock 用于稳定复现**：要构造特定消息序列（错误、边界值）时，注入/模拟消息比等真实服务端发更可控。
- **SSE 是单向流**：Server-Sent Events 走 HTTP 流，按"收到若干事件"来断言，思路与 WS 类似但无发送帧。

**为什么监听必须在导航之前挂**：WebSocket 在页面导航时就建立，首帧握手随即发出。导航后再挂监听，早期帧已经从通道流过，补挂只能看到之后的部分——观察窗口天然缺失开头，协议握手这类只发生一次的消息永远抓不到。先挂后导航，等于把记录仪在事件发生前就位，时序上才完整。

**为什么要同时看 framesent 与 framereceived**：很多实时协议是"客户端首帧先行"——鉴权、订阅、心跳都由客户端先发。只看收到帧，能证明的只有服务端有响应，证明不了客户端发对了；协议卡在第一步时，只验 received 会把问题误判成服务端没推。双向都看，断点定位在"没发出去"还是"发了没回"。

**为什么实时断言用轮询不用 sleep**：消息到达时机由服务端与网络决定，与本地时钟无关。固定 sleep 赌它到了，赌赢了是时序侥幸、赌输了报假红，两种结果都不归因于功能本身。轮询等到"消息数达标或内容匹配"这一事件发生，把断言挂在事件而非时刻上，结论才与机器快慢无关。

## 工具做法（how）

工具：Playwright（Test runner 或 core，七件套之一）。API 与参数以所用版本为准。

**1）等待并校验连接**：导航前 `const wsPromise = page.waitForEvent('websocket')`，导航后 `const ws = await wsPromise`，校验 `ws.url()`。

**2）监控收到的帧**：导航前 `page.on('websocket', ws => ws.on('framereceived', f => messages.push(f.payload)))`，之后用轮询断言等消息到达并校验结构。

**3）捕获发出的帧**：`ws.on('framesent', ...)`。

**4）注入/mock 消息**（构造特定消息序列，稳定复现）：等连接就绪后，在页面内派发一个消息事件给应用的事件通道，再读回 UI 变化确认被处理。

```
playwright-cli -s=<session> run-code "async page => {
  await page.waitForFunction(() => window.<socket句柄> && window.<socket句柄>.readyState === 1);
  await page.evaluate(() => window.<socket句柄>.dispatchEvent(
    new MessageEvent('message', { data: JSON.stringify({ type: '<消息类型>', content: '<内容>' }) })));
  return await page.<目标元素>.innerText();          // 读回应用是否消费了这条消息
}"
```

判据：先等 socket 就绪再派发，否则消息丢失；派发的是**页面自己监听的那个事件通道**（事件名、载荷形状按目标应用现读），不是凭空造一个 WebSocket；需要连接前就替换实现时，用 `context.addInitScript()` 在导航前注入覆盖构造器。无法派发（应用没暴露事件对象）时如实说明，改用真实服务端触发。

**5）重连**：用离线/在线切换（Test runner 的 `context.setOffline` 或 playwright-cli 的 `network-state-set`）制造断连，再验证重连。

**补位：chrome-devtools-mcp（抓 WS 握手与帧）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` / `reqid` 现读不写死。它提供 `list_network_requests` / `get_network_request` 可查看握手请求与响应，`evaluate_script` 可在页面内挂帧监听——作为 Test runner 之外的即时排查补充。

## 来源标注

判据 = 实时通信测试的时序原则（监听先于导航、双向帧、事件断言、重连场景、可复现 mock），工具无关；命令 = 取自 Playwright API 与 Test runner，参数以所用版本为准；cdm 补位取自其工具面。