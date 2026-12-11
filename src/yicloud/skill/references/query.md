# 查询已有开发机和 Job

## 确定查询范围

查询清单或单项状态时读取。沿用用户指定的账号、项目和可用区；缺少时先看 `context show`，已有明确范围不重新配置账号。

- 缺项目或可用区时，按需执行 `project list --all`、`resources zones`。唯一且符合用户要求的候选可直接使用；多个候选只补问尚未确定的范围，不默认选第一项或扫描全部项目。不要从历史资源记录猜当前范围。
- “当前有哪些”默认查询已确定的项目、可用区，并在结果中说明覆盖范围；不是整个账号所有地域的清单。“所有人”改变个人筛选，不自动扩大项目和可用区。
- 明确要求所有项目或可用区时，先取得当前账号、地域下的真实项目和可用区清单，再分别查询要求覆盖的组合；不可访问的组合单列为未查明。只查一个可用区不能声称覆盖项目的全部可用区，也不能把当前地域说成所有地域。

## 查询清单

“我的”与“当前项目可见的”使用不同筛选：

| 目标 | 开发机 | Job |
|---|---|---|
| 我的资源 | `--mine` | `--set 'Self=true'` |
| 当前范围可见资源 | 不加个人筛选 | 不加个人筛选 |

范围已知就直接执行。选中的 context 已包含项目和可用区时，可省略两个范围参数。`--mine` 自动读取已保存的用户名，缺失时在原范围读取一页个人 Job（`Self=true`、`Limit=5`）。样本的 `Creator` 一致且无 `RealCreator` 冲突时，CLI 用该身份查询开发机。

```bash
yicloud --json workspace list --project "$project" --zone "$zone" --all --mine
yicloud --json job list --project "$project" --zone "$zone" --all --set 'Self=true'
```

查询可见清单时移除上面的个人筛选。取得完整清单使用 `--all`，不要另写分页脚本；它遍历当前请求范围内的分页，不会遍历项目或可用区。未要求只看运行中时，保留已停止、失败或完成但仍在清单中的资源，不自行加状态过滤。

## 查询指定资源状态

已有真实 ID 时直接调用 `workspace status` 或 `job status`。按名称查询加 `--by-name`，查个人 Job 再加 `--lookup-set 'Self=true'`。CLI 会在范围内完整分页并精确消歧。

按名称查个人开发机：

```bash
yicloud --json workspace status "$workspace_name" --by-name --project "$project" --zone "$zone" --mine
```

报告“身份未确认”时，已有经确认的用户名可按[账号手册](access.md#保存平台用户名)保存后重试，或直接用 `Creator` 筛选。仍缺身份时只补问平台用户名。将 `$creator_filter` 设为 `Creator=` 加该用户名的 JSON 字符串，例如 `Creator="user@example.org"`。列表加 `--set "$creator_filter"`。按名称查状态这样写：

```bash
yicloud --json workspace status "$workspace_name" --by-name --project "$project" --zone "$zone" --lookup-set "$creator_filter"
```

列表已有状态就直接汇总，不逐项调用 status。缺少状态或需要核对某一项时再查详情；未知状态保留原值，不推断成功、停止或不存在。纯清单和状态查询不需要 SSH、日志、replicas、等待终态或创建资源。

## 交付与不完整结果

分别汇总开发机和 Job，给出名称、真实 ID、项目、可用区及实际状态，说明本次账号和查询范围。只输出这些查询所需信息，不展开启动命令、环境变量或无关任务内容。

- 使用正确的个人筛选并完整分页后，空结果报告为“该范围内未返回个人资源”，不扩张为平台上全局没有资源。已有未加个人筛选的列表不作为个人结果。
- 一类查询失败时仍交付另一类已查到的结果；权限错误、网络失败、未完成分页或缺少筛选信息属于未查明，不记作零条。
- 说明未查询的项目、可用区或未核验的个人归属；不为消除这些缺口擅自切换账号、修改 context 或创建资源。

开发机查询未加 `Creator` 时，空清单或名称零匹配都不足以判断个人开发机是否存在。先通过 `--mine` 或已确认的 `Creator` 在原范围重查，再报告结果。
