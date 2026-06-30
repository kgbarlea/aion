# CLI Reference

Use this page when you know what you want to run and need the command shape. For a guided first run, start with [`quick-start.md`](./quick-start.md).

## Choose a Command

| Goal | Command | Notes |
|---|---|---|
| Check the install | `aion --version` | If this fails, try `python -m aion --version` |
| Create or refresh config | `aion onboard` | Creates `~/.aion/config.json` and `~/.aion/workspace/` |
| Use guided setup | `aion onboard --wizard` | Best when you prefer prompts over hand-editing JSON |
| Check config without calling a model | `aion status` | Reads the default config and summarizes the active model/provider |
| Send one test message | `aion agent -m "Hello!"` | First proof that install, config, provider, model, and workspace all work |
| Chat in the terminal | `aion agent` | Interactive local chat; exit with `exit`, `/exit`, `:q`, or `Ctrl+D` |
| Use WebUI or chat apps | `aion gateway` | Keep this terminal running while those surfaces are in use |
| Serve an OpenAI-compatible API | `aion serve` | Starts `/v1/chat/completions`, `/v1/models`, and `/health` |
| Check chat channel setup | `aion channels status` | Useful before starting `aion gateway` |
| Log in to QR/OAuth-style channels | `aion channels login <channel>` | Used by channels such as WhatsApp and WeChat |
| Log in to OAuth model providers | `aion provider login <provider>` | Used by OAuth providers such as OpenAI Codex and GitHub Copilot |

## Global

```bash
aion --help
aion --version
python -m aion --help
python -m aion --version
```

`python -m aion ...` is useful when the package is installed but the `aion` script is not on `PATH`.

## Common Patterns

Most day-to-day commands use the default config and workspace. Advanced or multi-instance runs usually pass both paths explicitly:

```bash
aion agent --config ./bot-a/config.json --workspace ./bot-a/workspace -m "Hello"
aion gateway --config ./bot-a/config.json --workspace ./bot-a/workspace
aion serve --config ./bot-a/config.json --workspace ./bot-a/workspace
```

Use `--verbose` on long-running processes when you need startup or runtime logs:

```bash
aion gateway --verbose
aion serve --verbose
```

Long-running commands keep working until you stop them. Press `Ctrl+C` in that terminal to stop `aion gateway` or `aion serve`.

## Setup

| Command | Description |
|---|---|
| `aion onboard` | Initialize or refresh the default config and workspace |
| `aion onboard --wizard` | Use the interactive setup wizard |
| `aion onboard --config <path> --workspace <path>` | Initialize or refresh a specific instance |

Default paths:

| Path | Default |
|---|---|
| Config | `~/.aion/config.json` |
| Workspace | `~/.aion/workspace/` |

## Agent CLI

| Command | Description |
|---|---|
| `aion agent -m "Hello!"` | Send one message and exit |
| `aion agent` | Start interactive terminal chat |
| `aion agent --session <id>` | Use a specific session key |
| `aion agent --workspace <path>` | Override workspace |
| `aion agent --config <path>` | Use a specific config file |
| `aion agent --no-markdown` | Print plain text instead of Rich-rendered Markdown |
| `aion agent --logs` | Show runtime logs while chatting |

Interactive mode exits with `exit`, `quit`, `/exit`, `/quit`, `:q`, or `Ctrl+D`.

## Gateway

`aion gateway` starts enabled chat channels, WebUI/WebSocket when configured, cron-backed system jobs, Dream, heartbeat, and the health endpoint.

| Command | Description |
|---|---|
| `aion gateway` | Start the gateway with config defaults |
| `aion gateway --verbose` | Show verbose runtime output |
| `aion gateway --port <port>` | Override `gateway.port` for the health endpoint |
| `aion gateway --workspace <path>` | Override workspace |
| `aion gateway --config <path>` | Use a specific config file |

Default health endpoint:

```text
http://127.0.0.1:18790/health
```

The bundled WebUI is served by the WebSocket channel, usually on port `8765`, not by the gateway health endpoint.

## OpenAI-Compatible API

| Command | Description |
|---|---|
| `aion serve` | Start `/v1/chat/completions`, `/v1/models`, and `/health` |
| `aion serve --host <host>` | Override API bind host |
| `aion serve --port <port>` | Override API port |
| `aion serve --timeout <seconds>` | Override per-request timeout |
| `aion serve --verbose` | Show runtime logs |
| `aion serve --workspace <path>` | Override workspace |
| `aion serve --config <path>` | Use a specific config file |

Default API endpoint:

```text
http://127.0.0.1:8900
```

See [`openai-api.md`](./openai-api.md) for request examples.

## Status

```bash
aion status
```

Shows the default config path, workspace path, active model, and provider summary. This command does not currently accept `--config`; use explicit `--config` and `--workspace` on `agent`, `gateway`, or `serve` when debugging a specific instance.

## Channels

| Command | Description |
|---|---|
| `aion channels status` | Show configured channel status |
| `aion channels status --config <path>` | Show channel status for a specific config |
| `aion channels login <channel>` | Run interactive login for supported channels |
| `aion channels login <channel> --force` | Re-authenticate even if credentials already exist |
| `aion channels login <channel> --config <path>` | Use a specific config file |

Examples:

```bash
aion channels login whatsapp
aion channels login weixin
aion channels status
```

See [`chat-apps.md`](./chat-apps.md) for channel-specific setup.

## Provider OAuth

| Command | Description |
|---|---|
| `aion provider login openai-codex` | Authenticate OpenAI Codex provider |
| `aion provider login github-copilot` | Authenticate GitHub Copilot provider |
| `aion provider logout openai-codex` | Remove OpenAI Codex OAuth state |
| `aion provider logout github-copilot` | Remove GitHub Copilot OAuth state |

See [`providers.md`](./providers.md#oauth-providers) for when OAuth providers need explicit provider/model selection.

## Useful First Checks

```bash
aion --version
aion status
aion agent -m "Hello!"
```

If these fail, use [`troubleshooting.md`](./troubleshooting.md) before debugging WebUI, chat apps, Docker, systemd, or SDK integrations.
