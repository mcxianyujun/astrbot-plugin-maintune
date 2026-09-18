# astrbot-plugin-maintune

Compatible with AstrBot 4.26 and later; compatibility was verified against
AstrBot 4.26.8 using its official hot-install plugin API.

AstrBot 4.26+ integration for Maintune's authenticated WebSocket bridge. It
sends selected Maintune events to OneBot/QQ destinations and supports bounded
status, task, and explicit Owner Decision commands.

Configure `maintune_url`, `platform_id`, `allowed_users`, `allowed_groups`, `notify_users`,
`notify_groups`, and `notify_events`. Keep command authorization separate from
notification destinations. `platform_id` is the AstrBot platform instance ID
(normally `default`), not the adapter type. `bridge_token` must remain the environment reference
`${MAINTUNE_BRIDGE_TOKEN}` or a `file:bridge-token` reference to a mode-600 file
inside this plugin's AstrBot data directory. The raw value is never stored or
displayed in plugin configuration.

If no command whitelist is configured, only AstrBot administrators may control
Maintune, and only through private chat. A group in `allowed_groups` does not
authorize every member: the sender must still be an AstrBot administrator or be
listed in `allowed_users`.

Commands: `/maintune help`, `/maintune status`, `/maintune tasks`,
`/maintune task <task_id>`, and explicit `/maintune implement|reject|defer
<task_id>`. Natural-language approval is intentionally unsupported.

Install the plugin using AstrBot's plugin manager, configure the HTTPS Maintune
URL and whitelists, set the Bridge Token environment variable, then reload the
plugin. For connection failures, verify HTTPS/WebSocket proxying, token age,
Maintune plugin runtime status, and the AstrBot log error category. Tokens are
never logged.
