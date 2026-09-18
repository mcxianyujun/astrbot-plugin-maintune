# astrbot-plugin-maintune

兼容 AstrBot 4.26 及更高版本；已使用 AstrBot 4.26.8 的官方插件热安装 API
完成兼容性验证。

面向 AstrBot 4.26+ 的 Maintune 双向桥接插件。它把选定的 Maintune 事件发送到
OneBot/QQ 私聊或群聊，并提供受限的状态、任务查询和显式 Owner Decision 命令。

配置项包括 `maintune_url`、`platform_id`、`allowed_users`、`allowed_groups`、`notify_users`、
`notify_groups` 和 `notify_events`。命令授权与通知目标彼此独立。
`platform_id` 是 AstrBot 平台实例 ID（通常为 `default`），不是适配器类型。
`bridge_token` 必须使用环境变量引用 `${MAINTUNE_BRIDGE_TOKEN}`，或指向插件
数据目录内权限为 600 的文件引用 `file:bridge-token`；真实值不会保存在插件
配置或显示在管理界面。

如果没有配置命令白名单，只有 AstrBot 管理员能在私聊中控制 Maintune。
把群加入 `allowed_groups` 不代表全群都有控制权；发送者仍必须是 AstrBot 管理员
或位于 `allowed_users`。

支持 `/maintune help`、`/maintune status`、`/maintune tasks`、
`/maintune task <task_id>` 和显式的 `/maintune implement|reject|defer
<task_id>`。插件不会把自然语言推断为批准。

通过 AstrBot 插件管理安装，配置 Maintune HTTPS 地址和白名单，设置 Bridge
Token 环境变量后重新加载插件。连接失败时检查 HTTPS/WebSocket 代理、Token
是否已重新生成、Maintune 插件进程状态和 AstrBot 日志错误类别。Token 不会写入日志。
