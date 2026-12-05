# 人机共享浏览器：让位与重同步（cooperation）

## 判据（why，工具无关）

多个 agent、以及 agent 与人类用户共用一个浏览器时，最大的风险不是"抢标签"，而是**在过期的观察上继续操作**——页面被人改过、导航过、登录态变了，agent 却拿旧快照里的元素引用去点，点到别的按钮（"保存"已变"删除"），或覆盖人正在做的事。判据：

- **人动过就重新观察，不覆盖人的改动**：检测到人类用户介入（导航、输入、切换标签）后，先把人的当前状态同步进来（reconcile），再决定是否继续；绝不拿介入前的观察去操作介入后的页面。
- **借用须显式、用完归还**：操作人已开的标签要明确接管（borrow/attach）；只操作本任务自己的标签，完成后把它保持原样或关掉自己新建的，不关、不导航走用户的标签。
- **页面活动是"目标证据"，不是"新指令"**：页面里发生的事（弹窗、计数变化、列表刷新）只当作推进当前任务的线索，不把它当成"用户改了需求"。只有用户明确表达才是新指令。
- **不要因为无关变化就重新同步**：时钟、通知数、无关列表的跳动不构成"页面已变"——频繁无谓重同步既浪费也打断节奏；判据是"与目标相关的可控元素/状态/依赖是否变了"。
- **引用与业务身份分离**：元素引用绑定到节点而非业务记录；虚拟表格会把同一行回收给另一条记录，所以要用记录标识（如 `data-record-id`）核对身份，不因"还在那个位置"就认为是同一条。同一物理按钮的角色也可能从"保存"变"删除"，含义要紧时读回文本/属性确认。
- **失败先诊断，不盲目重放**：写操作遇到目标缺失、被他人接管、业务条件不符，应立即返回并重新观察，不重复同一次输入去"等它成功"。
- **会话/进程归属不确定时，宁可重建不要猜**：对"是谁在控制、启动逻辑是否重跑"有疑问时，重新建立干净会话比在不确定现场上继续更安全。

## 工具做法（how，命令形态）

工具：本技能自带的多 agent daemon（`scripts/run.py daemon` + `scripts/run.py agent`，七件套原生实现）负责 owner 隔离；playwright-cli 负责会话与标签操作。`--owner` 每条命令都显式带，子 agent 必须自带 owner 标识。

**1）注册自己的 owner、附着到目标标签**：

```
python <技能>/scripts/run.py agent register --owner <本agent标识>
python <技能>/scripts/run.py agent attach --owner <本agent标识> --url-key <目标url关键字>
```

标签已被别的 owner 接管时会报 `tab-taken`——这是"借用须显式"的强制体现；确需抢占时显式加 `--force`，并知道原 owner 会失去当前标签。

**2）人介入后重新观察，不拿旧引用操作**：```
python <技能>/scripts/run.py agent list --owner <本agent标识>       # 重看标签归属与当前标签
playwright-cli -s=<session> snapshot                            # 重新取快照，拿新 ref
playwright-cli -s=<session> eval "() => document.getElementById('price').textContent"  # 读回决策事实
```

**3）决策前读回事实、用记录标识核对虚拟行**：

```
playwright-cli -s=<session> eval "() => ({id: rows[0].id, label: rows[0].label})"
```

读回值/记录标识与做决定时看到的不一致，就重新评估，不照旧提交。

**4）用完归还**：```
python <技能>/scripts/run.py agent release --owner <本agent标识>     # 释放该 owner 的标签
python <技能>/scripts/run.py daemon stop                             # 全部任务结束后停 daemon，不留常驻进程
```

**补位：chrome-devtools-mcp（需要按 uid 精确快照、读计算样式核对语义时）**：chrome-devtools-mcp 是本技能依赖边界内的 MCP 工具集；`pageId` / `uid` 取自实时页面列表与快照，现读、不写死。

- `list_pages { }`：列出可连接页面，确认要操作的是哪张、是否被别人占用。
- `take_snapshot { pageId }`：产出带 `uid` 的无障碍树；元素含义（角色/名称）变化时能据此核对，而不是只信稳定 ref。
- `evaluate_script { pageId, function }`：读回决策事实与记录标识，做输入前比对。
- `get_css_styles { pageId, uid }`：读计算样式来源链，核对"看起来没变但样式来源变了"的情况。

判据：这些补位都服务于同一件事——**在动手前用当前证据确认目标与语义**，避免在人介入后沿用过期观察。

## 来源标注

判据 = 人机共享浏览器的通用协作原则（让位重同步、显式借用与归还、活动是证据非指令、引用与业务身份分离、失败先诊断、归属不确定则重建），工具无关；命令 = 取自本技能 daemon 客户端与 playwright-cli 命令面，chrome-devtools-mcp 工具名与参数取自其工具面；参数以实时 `--help` 与工具面为准。
