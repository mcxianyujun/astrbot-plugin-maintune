# Maintune 双向桥接

> **Preview v0.1.0-preview.1** · 本项目使用 [MITNC-1.0 license](LICENSE)。

在 AstrBot 中接收 Maintune 通知、查询维护任务，并通过明确命令提交 Owner Decision。

已验证兼容 AstrBot 4.26.8，要求 AstrBot 4.26 或更高版本。插件通过 Maintune 的认证 WebSocket 连接工作，不要求 AstrBot 开放公网端口。

## 功能

- 接收任务、PR 和 CI 关键通知
- 查询 Maintune 状态、任务列表和任务详情
- 提交 `implement`、`reject`、`defer` 三种明确 Owner Decision
- WebSocket 心跳、自动重连和指数退避
- 根据事件 ID 去重，避免重连后重复发送 QQ 通知
- 命令权限白名单与通知目标完全分离

## 要求

- AstrBot >= 4.26
- 支持 Plugin API v1 的 Maintune
- Maintune 中已安装并启用 `official.astrbot-bridge`
- 可访问 Maintune HTTPS 地址

## 安装

1. 从 GitHub Preview Release 下载源码 ZIP，并通过 AstrBot 插件管理器的本地 ZIP 安装功能安装；也可以按 AstrBot 的源码插件方式安装 tag `v0.1.0-preview.1`。
2. 在 Maintune 的插件页面安装并启用 AstrBot Bridge `.mtp`。
3. 在 Maintune 的 AstrBot Bridge 设置中生成 Bridge Token。
4. 通过环境变量或仅插件可读的文件向 AstrBot 提供 Token。
5. 配置 `maintune_url` 和通知目标，然后重新加载插件。

## 配置

| 配置项 | 说明 | 默认值 |
| --- | --- | --- |
| `maintune_url` | Maintune 的 HTTPS 根地址 | `https://maintune.example.com` |
| `bridge_token` | Bridge Token 的安全引用 | `${MAINTUNE_BRIDGE_TOKEN}` |
| `platform_id` | AstrBot 平台实例 ID，通常是 `default` | `default` |
| `allowed_users` | 允许执行命令的 QQ 用户 ID | `[]` |
| `allowed_groups` | 允许执行命令的 QQ 群 ID | `[]` |
| `notify_users` | 接收私聊通知的 QQ 用户 ID | `[]` |
| `notify_groups` | 接收通知的 QQ 群 ID | `[]` |
| `notify_events` | 要推送的 Maintune 事件 | 关键任务、PR、CI 事件 |

`bridge_token` 只能写为 `${MAINTUNE_BRIDGE_TOKEN}`，或使用插件数据目录内权限受限文件的 `file:bridge-token` 引用。不要把真实 Token 直接写进插件配置。

### 默认权限规则

未配置命令白名单时，只有 AstrBot 管理员可以通过私聊控制 Maintune。

群聊必须显式加入 `allowed_groups`，并且发送者仍必须是 AstrBot 管理员或位于 `allowed_users`。把群加入 `allowed_groups` 不会自动授权全体群成员。`notify_groups` 只控制通知去向，不授予任何命令权限。

## 命令

```text
/maintune help
/maintune status
/maintune tasks
/maintune task <任务引用>
/maintune implement <任务引用>
/maintune reject <任务引用>
/maintune defer <任务引用>
```

通知中会显示唯一的短任务引用；完整任务 UUID 仍然兼容。自然语言不会被解释为 Owner approval，诸如“可以”“干吧”不会触发决策。

## 常见问题

### 一直显示未连接

检查 Maintune HTTPS 地址、反向代理的 WebSocket 支持、Maintune 插件运行状态和 Token 是否已被重新生成。重新生成 Token 后旧 Token 立即失效。

### 收不到 QQ 通知

确认 `notify_users` / `notify_groups` 已配置、`platform_id` 对应当前 AstrBot 平台实例，并检查 `notify_events` 是否包含目标事件。

### 群内命令被拒绝

群 ID 必须在 `allowed_groups` 中，同时发送者必须是 AstrBot 管理员或位于 `allowed_users`。

## 安全说明

插件不接收 Maintune 管理员令牌、GitHub 凭据、模型密钥、SMTP 密钥或 Sandbox 凭据。日志不会记录 Bridge Token。Owner Decision 只能通过结构化命令提交，并由 Maintune Controller 和既有 Policy 继续处理。

---

## English

# Maintune Bidirectional Bridge

> **Preview v0.1.0-preview.1** · Licensed under the [MITNC-1.0 license](LICENSE).

Receive Maintune notifications, query maintenance tasks, and submit explicit Owner Decisions from AstrBot.

Verified with AstrBot 4.26.8 and requires AstrBot 4.26 or later. The plugin connects to Maintune over an authenticated WebSocket and does not require a public port on AstrBot.

## Features

- Receive selected task, pull request, and CI notifications
- Query Maintune status, task lists, and task details
- Submit explicit `implement`, `reject`, and `defer` Owner Decisions
- WebSocket heartbeat, automatic reconnect, and exponential backoff
- Event ID deduplication to prevent duplicate QQ notifications after reconnects
- Separate command authorization from notification destinations

## Requirements

- AstrBot >= 4.26
- Maintune with Plugin API v1
- `official.astrbot-bridge` installed and enabled in Maintune
- Network access to the Maintune HTTPS URL

## Installation

1. Download the source ZIP from the GitHub Preview Release and use AstrBot's local ZIP installation, or install tag `v0.1.0-preview.1` using AstrBot's source-plugin workflow.
2. Install and enable the AstrBot Bridge `.mtp` package in Maintune.
3. Generate a Bridge Token in the Maintune plugin settings.
4. Provide the token to AstrBot through an environment variable or a plugin-only file.
5. Configure `maintune_url` and notification destinations, then reload the plugin.

## Configuration

| Setting | Description | Default |
| --- | --- | --- |
| `maintune_url` | Maintune HTTPS root URL | `https://maintune.example.com` |
| `bridge_token` | Secure Bridge Token reference | `${MAINTUNE_BRIDGE_TOKEN}` |
| `platform_id` | AstrBot platform instance ID, usually `default` | `default` |
| `allowed_users` | QQ user IDs allowed to run commands | `[]` |
| `allowed_groups` | QQ group IDs where commands may run | `[]` |
| `notify_users` | QQ users receiving private notifications | `[]` |
| `notify_groups` | QQ groups receiving notifications | `[]` |
| `notify_events` | Maintune events to deliver | Key task, PR, and CI events |

`bridge_token` must be `${MAINTUNE_BRIDGE_TOKEN}` or a `file:bridge-token` reference to a permission-restricted file in the plugin data directory. Never put the raw token in plugin configuration.

### Default authorization

If no command whitelist is configured, only AstrBot administrators may control Maintune, and only through private chat.

Group chat must be explicitly listed in `allowed_groups`, and the sender must still be an AstrBot administrator or listed in `allowed_users`. Adding a group does not authorize every member. `notify_groups` controls delivery only and never grants command permissions.

## Commands

```text
/maintune help
/maintune status
/maintune tasks
/maintune task <task-reference>
/maintune implement <task-reference>
/maintune reject <task-reference>
/maintune defer <task-reference>
```

Notifications show a unique short task reference; full task UUIDs remain compatible. Natural language is never interpreted as Owner approval.

## Troubleshooting

### The bridge stays disconnected

Check the Maintune HTTPS URL, reverse proxy WebSocket support, Maintune plugin runtime status, and whether the token was regenerated. Regeneration immediately revokes the previous token.

### QQ notifications do not arrive

Check `notify_users` / `notify_groups`, ensure `platform_id` matches the active AstrBot platform instance, and confirm that `notify_events` includes the event.

### Group commands are denied

The group must be listed in `allowed_groups`, and the sender must also be an AstrBot administrator or listed in `allowed_users`.

## Security

The plugin never receives the Maintune administrator token, GitHub credentials, model keys, SMTP secrets, or Sandbox credentials. Logs redact the Bridge Token. Owner Decisions use explicit structured commands and remain subject to the Maintune Controller and existing policy.
