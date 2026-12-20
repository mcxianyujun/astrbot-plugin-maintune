# Maintune 双向桥接

> **Preview v0.1.0-preview.1** · 本项目使用 [MITNC-1.0 license](LICENSE)。

在 AstrBot 中接收 Maintune 通知、查询维护任务，并通过明确命令提交 Owner Decision。要求 AstrBot 4.26 或更高版本，已在 AstrBot 4.26.8 验证。

完整的中文安装、配置、权限规则、命令和故障排查说明位于项目首页 [README.md](README.md) 的中文部分；同一文件下半部分提供完整英文说明。

默认安全规则：未配置命令白名单时，只有 AstrBot 管理员可以通过私聊控制 Maintune。群聊必须显式加入 `allowed_groups`，且发送者仍必须是管理员或位于 `allowed_users`。自然语言不会被解释为 Owner approval。
