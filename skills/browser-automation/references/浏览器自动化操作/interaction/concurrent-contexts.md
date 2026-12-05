# 并发与多上下文（concurrent contexts）

## 判据（why，工具无关）

多个抓取/操作任务并行时，关键是**隔离与有界**：

- **隔离**：每个任务用独立的浏览器上下文（context），各自 cookie / localStorage 互不干扰；需要多 agent 共享一条浏览器连接时，用 owner 标识区分各自占用的标签，避免互相导航走对方页面。
- **有界**：并发数必须受控——无限并发会打爆目标站、耗尽运行资源。用信号量（Semaphore）把同时在跑的任务数钉在上限内。
- **worker pool 而非无界 fan-out**：正确形态是固定 N 个 worker 共享一个队列，每个 worker 一次只持有一个 context；并发数由 worker 数决定、与 URL 数量无关。不要对每个 URL 都建一个 context/page——那会瞬间吃光内存与文件句柄。
- **context 按页预算回收**：长跑的 context 会累积 service worker、IndexedDB、HTTP 缓存；每处理一定页数后关闭重建，比跑到内存溢出便宜。页面按任务创建、用完即关；context 按预算重建。
- **规模看目标站不看本机**：并发上限受目标站限流约束，超过其每 IP 预算，加再多 worker 只会换来更多拒绝；并发数先测后调。
- **一轮失败不拖垮整体**：并发任务各自独立，单个超时/失败单独记录、有界重试后入失败清单，其余继续；进度单调——每个任务要么写出、要么重试、要么记为失败。

## 工具做法（how，七件套命令形态）

**1）多 URL 有界并发**（本技能自带 `crawler async`，Python 标准库 `asyncio.Semaphore` + `gather`）：

```
python scripts/run.py crawler async <url1> <url2> <url3> --concurrency 3 --timeout 15
```

**2）多 agent 共享一条浏览器连接、owner 隔离**（本技能自带 `daemon` + `agent`）：

```
python scripts/run.py daemon start
python scripts/run.py agent register --owner A
python scripts/run.py agent attach --owner A --url-key <页面关键字>
python scripts/run.py agent list --owner A
python scripts/run.py daemon stop        # 用完停守护进程，避免常驻残留
```

一条 CDP 连接由 daemon 持有，多个 agent 以不同 owner 共享，彼此隔离、互不踩踏。

**3）隔离上下文**（Playwright 库）：`browser.newContext()` 建多个独立上下文，各自存储隔离；适合需要不同登录态/身份的并行流程。

详细的 daemon 多 agent 编排见工具箱说明；Playwright 库的启动期配置与多上下文见 `Web自动化测试/runner/playwright-library-gaps.md`。

## 来源标注

判据来自并发任务的隔离与有界原则，工具无关；`crawler async` 的 `asyncio.Semaphore`/`gather`、`daemon`/`agent` 的 owner 隔离、Playwright `newContext` 均为标准库接口与工具面能力。命令参数以各工具实时 `--help` 为准。
