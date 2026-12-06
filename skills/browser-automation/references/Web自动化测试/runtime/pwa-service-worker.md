# Service Worker / PWA / 离线测试

## 判据（why，工具无关）

- **等注册完成再断言**：Service Worker（SW）注册是异步的，页面加载完不代表 SW 已激活。要等它的状态变为 activated 再测缓存等行为。
- **SW 有自己的上下文**：SW 逻辑跑在独立线程，读它的状态要拿到 SW 对象/上下文，不能只在主页面 DOM 里找。
- **缓存要显式验证**："离线能打开"不等于"缓存策略正确"；要检查具体资源是否进缓存、更新后是否刷新、旧缓存是否被清理。
- **离线分两类**：PWA 的"设计上离线可用"（缓存/后台同步）与"意外断网的错误恢复"是不同场景，测法不同。
- **隔离历史 SW**：旧 SW 可能残留影响测试，测试前按需注销、用干净上下文，避免上次的缓存污染本次结果。
- **推送与后台同步需要模拟**：真实推送不可控，测的是"收到消息后的处理逻辑"，用注入事件代替真推送。

**为什么等激活再断言**：页面 load 完成与 SW 激活是两个独立的时点，SW 还在 installing/waiting 时缓存行为未生效。注册未完成就断言"资源进缓存了吗"，得到的是时序未定的中间态——偶尔真红、偶尔假绿，最难复现。等 `ready` 且状态为 activated，把观察点固定在生命周期确定点上，结论才可比。

**为什么要读 SW 自身上下文**：SW 跑在独立线程，页面主线程的 DOM 与全局对象里没有它的状态。只在页面内找 SW 信息，等于隔着玻璃门猜——取到的永远是"有没有注册"这类间接信号，取不到脚本版本、缓存名这些要诊断的东西。拿到 SW 对象在其上下文求值，观察面才和被测对象同处一个执行域。

**为什么缓存要显式逐项验**：离线能打开只证明"大体可用"，缓存策略对不对另说——关键资源漏缓存（下次打开就白屏）、旧缓存不清理（更新不生效）、缓存多出不该有的（隐私数据落盘）都是"能打开"之外的缺陷。逐资源列出 cache keys 并逐项核对，等于把策略从"感觉对"变成"清单对"。

## 工具做法（how）

工具：Playwright（Test runner 或 core，七件套之一）。API 与参数以所用版本为准。

**1）等注册并读状态**：用 `page.evaluate` 等 `navigator.serviceWorker.ready`，再读 `registration.active.state`。

**2）读 SW 上下文**：通过 `context.serviceWorkers()` 拿到 SW 对象，在其上求值或检查脚本 URL。

**3）离线切换**：`context.setOffline(true/false)`；playwright-cli 对应 `network-state-set offline/online`。

**4）缓存验证**：在页面内用 Cache API 列出 `caches.keys()` / 某 cache 的 keys，确认目标资源在内。

**5）注销 SW**：测试前在页面内遍历 `navigator.serviceWorker.getRegistrations()` 并 `unregister()`，清空 `caches`。

**补位：chrome-devtools-mcp（离线与缓存的即时排查）**

cdm 是本技能依赖边界内的 MCP 工具集，`pageId` 现读不写死。它提供 `emulate`（含 `networkConditions` 如 Offline/Slow 3G、`cpuThrottlingRate`）可在不写用例的情况下模拟离线与慢网，`list_network_requests` 看请求是否命中缓存、`evaluate_script` 读 Cache API——作为 SW 测试的即时补充。

## 来源标注

判据 = Service Worker 生命周期与离线优先测试的通行原则（等激活、独立上下文、缓存显式验证、离线分类、隔离历史状态），工具无关；命令 = 取自 Playwright API 与 playwright-cli，参数以所用版本/实时帮助为准；cdm 补位取自其工具面。