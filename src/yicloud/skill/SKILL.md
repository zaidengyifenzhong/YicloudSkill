---
name: yicloud
description: 使用 yicloud CLI 查询和管理仪电智算云资源，执行 SSH 操作和任务排错，以及使用官方 rjobv3 提交训练、使用 rlaunch 调试开发机 Worker。
---

# Yicloud 平台操作

根据用户目标选择能力：Workspace 用于交互开发，Job 用于托管训练，Ray 用于分布式作业，Serving 用于持续推理。沿用用户指定的机器、框架、账号和资源；查询或连接已有资源不进入创建流程。

## 核心操作

信息齐全时直接执行首选命令。需要补参数或处理异常时，只读对应手册。

| 操作 | 入口命令 | 手册 |
|---|---|---|
| 查询我的开发机 | `yicloud --json workspace list --mine --all`。单查名称用 `yicloud --json workspace status "$workspace_name" --by-name --mine`。沿用当前项目和可用区，有状态就直接交付 | [查询已有资源](references/query.md) |
| 查询现有开发机和 Job 及其状态 | `yicloud workspace list` / `yicloud job list`；单项用 `status` | [查询已有资源](references/query.md) |
| 创建开发机 | `yicloud workspace create` | [开发机创建](references/workspace/create.md) |
| 创建 Job | `yicloud job create` | [训练执行](references/jobs/run.md) |
| 使用官方 CLI 提交或管理自定义训练任务 | `rjobv3`（开发机内） | [官方训练 CLI](references/jobs/rjobv3.md) |
| 在已有开发机上启动临时调试 Worker | `rlaunch`（开发机内） | [开发机 Worker 调试](references/workspace/rlaunch.md) |
| 连接开发机 | `yicloud workspace ssh` | [连接与远程操作](references/workspace/connect.md) |
| 连接 Job 实例（普通用户 / root） | `yicloud job ssh`；未登记时按已核实控制台协议生成连接 | [连接与远程操作](references/workspace/connect.md) |
| 查询镜像仓库和版本 | `yicloud registry list-public-repositories` / `list-custom-repositories` | [镜像查询](references/images/query.md) |
| 管理镜像仓库和标签 | `yicloud registry create-custom-repository` / `delete-image` / `update-custom-repository-visibility` | [镜像管理](references/images/manage.md) |
| 保存开发机环境或推送本地镜像 | `yicloud workspace release-process` / `docker image push` | [镜像保存与推送](references/images/publish.md) |
| Job 运行管理、日志与产物 | `yicloud job status` / `logs` / `wait` / `stop` / `delete` | [Job 运行管理](references/jobs/observe.md) |
| 开发机启动、停止、重启与删除 | `yicloud workspace start` / `stop` / `restart` / `delete` | [开发机生命周期](references/workspace/manage.md) |
| 查询存储、配额、挂载与持久化 | `yicloud fs list-filesets-with-quota-info` | [存储管理](references/storage.md) |
| 查询计算资源、配额与节点 | `yicloud resources skus` / `quota-groups` / `nodes`；`yicloud project quota` | [计算资源查询](references/resources.md) |

## 其他任务按需读取

| 任务 | 手册 |
|---|---|
| 配置账号、切换项目与可用区 | [访问与上下文](references/access.md) |
| 远程命令与文件复制 | [连接开发机和训练实例](references/workspace/connect.md) |
| SSH、GPU 或镜像初始化报错 | [远程环境排错](references/workspace/troubleshoot.md) |
| Ray 作业及 Worker 调整 | [Ray](references/ray.md) |
| 创建推理部署 | [部署创建](references/serving/create.md) |
| 查询、启动、停止或删除部署 | [部署管理](references/serving/manage.md) |
| 手动或自动扩缩容 | [扩缩容](references/serving/scaling.md) |
| 推理日志查询或下载 | [部署日志](references/serving/logs.md) |
| 模型、数据集版本管理 | [资产](references/assets.md) |
| 容器应用托管 / 沙盒 | [应用](references/applications.md) / [沙盒](references/sandbox.md) |
| 权限、项目、配额管理 | [管理变更](references/administration.md) |
| 账单和指标查询 | [观测](references/observability.md) |
| 离线依赖、内部源与环境镜像 | [环境准备](references/environment.md) |
| 命令、安装或诊断异常 | [CLI 诊断](references/diagnostics/cli.md) |
| 复杂请求、通用 API 调用 | [API 操作](references/diagnostics/api.md) |
| 字段差异、未知响应、协议限制 | [兼容问题](references/diagnostics/compatibility.md) |

## 执行约定

- 需要核对平台流程、限制或权限时，优先查阅用户指定的[最新飞书文档索引](https://iqeubg8au73.feishu.cn/wiki/BG9Bwc6RliG4DbkIu2OckJKZnxh)及对应章节；CLI 参数以当前子命令帮助为准。本地 schema 接受某值不证明平台支持该业务操作；文档与接口不一致时先核实，不用写请求试探。无法读取最新说明时明确未核实。
- 先按目标定位命令，再补齐其必要参数；缺资源信息时用对应只读查询，不用不完整的写请求试错。已知语法直接使用，不确定时只读该子命令的 `--help`。复杂请求查询 `api describe SERVICE ACTION`，它描述固定 SDK 的请求结构，不是实时服务端能力或响应合同。不要为单项任务加载全部接口目录。
- `yicloud` 的 `--json`、`--account`、`--context` 等全局选项放在子命令前。优先从当前 context、用户输入、已核实资源或查询结果取得参数；只补问真正缺少的信息，不猜镜像、路径、规格或拓扑。`rjobv3` 和 `rlaunch` 各自使用开发机内的配置，按对应手册核对参数和 API 网关。
- SSH 先查连接缓存；没有记录时，按[连接手册](references/workspace/connect.md)查询实例并生成普通用户 / root 的完整命令，先用 `connection set` 按实例和身份分别缓存，再连接。后续复用缓存，实例更换时刷新；不要把未登记直接当作需要用户提供 SSH 命令。
- 文中的 `$变量` 是调用形式说明：必须先取得真实值并赋值才执行；代码块不是待逐行执行的脚本。无需参数的命令直接使用。完整请求用 `--file`，生命周期附加字段用 `--extra-file`。
- 显示名称使用命令支持的 `--by-name`；把分页、名称消歧、字段转换交给 CLI。零匹配或多匹配时不写入。通用 API 不提供全部工作流保护，使用前阅读其手册。
- 对支持 dry-run 的 API 写入先校验请求。失败则修正有明确依据的格式或调用问题；通过不代表权限、容量、镜像和业务条件满足。名称解析可能先发起只读查询。
- 执行范围以当前用户授权为准，已有明确授权无需重复确认。改变规格、费用、访问范围、数据位置、运行策略或删除重建，必须属于当前授权；不能为了提交成功自行改变意图。
- 写入结果未知时先查实际状态，避免重复提交。同名资源需结合创建时间、配置和请求关联证据核对，不能冒认旧资源；暂时查不到也可能是可见延迟。等待超时或 Ctrl-C 不代表远端已停止。未知状态或未识别响应不能解释为成功或不存在。
- 验收深度由任务决定：提交成功、任务完成、产物可读、服务可调用分别取证。清理仅覆盖用户要求或本次创建且约定清理的内容。

项目资产与内部源按需读取当前项目或用户指定位置的 `YICLOUD.md`，不扩展搜索主目录。不写入凭据、临时访问 URL 或测试流水；保留可复用资源标识、路径和适用范围。
