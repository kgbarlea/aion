# Deployment

Use this page after `aion agent -m "Hello!"` works locally. Deployment keeps long-running surfaces online: WebUI, chat apps, heartbeat, Dream, cron jobs, and channel connections.

## Before You Deploy

Check these once before Docker, systemd, or LaunchAgent:

| Check | Why it matters |
|---|---|
| `aion status` shows the expected config and workspace | Confirms the process will read the instance you meant to run |
| `aion agent -m "Hello!"` works | Proves install, config, provider, model, and workspace writes before adding a service layer |
| Secrets are in environment variables or protected config files | API keys, bot tokens, OAuth state, and chat credentials should not be world-readable |
| `~/.aion/` or your custom config/workspace path is persistent | Sessions, memory, channel login state, generated artifacts, and cron jobs live there |
| Channel access control is intentional | Use `allowFrom`, pairing, WebSocket `token`/`tokenIssueSecret`, or private test channels before exposing the bot |
| Ports are planned | Gateway health defaults to `18790`; WebUI/WebSocket defaults to `8765`; `aion serve` defaults to `8900` |
| Logs are easy to reach | Use `docker compose logs`, `journalctl`, LaunchAgent log files, or `aion gateway --verbose` while diagnosing startup |

Restart the deployed process after editing `config.json`. Long-running processes read config at startup.

## Choose a Runtime

| Runtime | Use it for | State location | Useful first command |
|---|---|---|---|
| Docker Compose | Repeatable container runs on Linux servers or workstations | Bind-mount `~/.aion` to `/home/aion/.aion` | `docker compose run --rm aion-cli agent -m "Hello!"` |
| Docker CLI | Manual container testing or small one-off hosts | Bind-mount `~/.aion` to `/home/aion/.aion` | `docker run -v ~/.aion:/home/aion/.aion --rm aion status` |
| systemd user service | Linux user-level gateway that restarts automatically | Host user's `~/.aion` unless you pass explicit paths | `systemctl --user status aion-gateway` |
| macOS LaunchAgent | macOS gateway that starts after login | Host user's `~/.aion` unless the plist passes explicit paths | `launchctl list | grep ai.aion.gateway` |

## Docker

> [!TIP]
> The `-v ~/.aion:/home/aion/.aion` flag mounts your local config directory into the container, so your config and workspace persist across container restarts.
> The container runs as the non-root user `aion` (UID 1000) and reads config from `/home/aion/.aion`. Always mount your host config directory to `/home/aion/.aion`, not `/root/.aion`.
> If you get **Permission denied**, fix ownership on the host first: `sudo chown -R 1000:1000 ~/.aion`, or pass `--user $(id -u):$(id -g)` to match your host UID. Podman users can use `--userns=keep-id` instead.
>
> [!IMPORTANT]
> Official Docker usage currently means building from this repository with the included `Dockerfile`. Docker Hub images under third-party namespaces are not maintained or verified by Kaduabo/aion; do not mount API keys or bot tokens into them unless you trust the publisher.

> [!IMPORTANT]
> The gateway and WebSocket channel default to `host: "127.0.0.1"` in `config.json` (set in `aion/config/schema.py`). Docker `-p` port forwarding cannot reach a container's loopback interface, so for the host or LAN to reach the exposed ports you must set both binds to `0.0.0.0` in `~/.aion/config.json` before starting the container. To serve the bundled WebUI from Docker, enable the WebSocket channel and protect bootstrap with a secret:
>
> ```json
> {
>   "gateway": { "host": "0.0.0.0" },
>   "channels": {
>     "websocket": {
>       "enabled": true,
>       "host": "0.0.0.0",
>       "port": 8765,
>       "tokenIssueSecret": "your-secret-here"
>     }
>   }
> }
> ```
>
> When the WebSocket `host` is `0.0.0.0`, the channel refuses to start unless `token` or `tokenIssueSecret` is also configured — see [`webui/README.md`](../webui/README.md) for details.

### Docker Compose

```bash
docker compose run --rm aion-cli onboard   # first-time setup
vim ~/.aion/config.json                     # add API keys
docker compose up -d aion-gateway           # start gateway
```

```bash
docker compose run --rm aion-cli agent -m "Hello!"   # run CLI
docker compose logs -f aion-gateway                   # view logs
docker compose down                                      # stop
```

### Docker

```bash
# Build the image
docker build -t aion .

# Initialize config (first time only)
docker run -v ~/.aion:/home/aion/.aion --rm aion onboard

# Edit config on host to add API keys
vim ~/.aion/config.json

# Run gateway (connects to enabled channels, e.g. Telegram/Discord/Mochat).
# Mirrors the security caps and port mappings declared in docker-compose.yml:
#   - `--cap-drop ALL --cap-add SYS_ADMIN` + unconfined apparmor/seccomp are required
#     when `tools.exec.sandbox: "bwrap"` is enabled (bwrap needs CAP_SYS_ADMIN for
#     user namespaces). Without them, `bwrap` exits with `clone3: Operation not permitted`.
#   - `-p 8765:8765` exposes the WebSocket channel / WebUI alongside the gateway health
#     endpoint on 18790.
docker run \
  --cap-drop ALL --cap-add SYS_ADMIN \
  --security-opt apparmor=unconfined \
  --security-opt seccomp=unconfined \
  -v ~/.aion:/home/aion/.aion \
  -p 18790:18790 -p 8765:8765 \
  aion gateway

# Or run a single command
docker run -v ~/.aion:/home/aion/.aion --rm aion agent -m "Hello!"
docker run -v ~/.aion:/home/aion/.aion --rm aion status
```

## Linux Service

Run the gateway as a systemd user service so it starts automatically and restarts on failure.

**1. Find the aion binary path:**

```bash
which aion   # e.g. /home/user/.local/bin/aion
```

**2. Create the service file** at `~/.config/systemd/user/aion-gateway.service` (replace `ExecStart` path if needed):

```ini
[Unit]
Description=aion Gateway
After=network.target

[Service]
Type=simple
ExecStart=%h/.local/bin/aion gateway
Restart=always
RestartSec=10
NoNewPrivileges=yes
ProtectSystem=strict
ReadWritePaths=%h

[Install]
WantedBy=default.target
```

**3. Enable and start:**

```bash
systemctl --user daemon-reload
systemctl --user enable --now aion-gateway
```

**Common operations:**

```bash
systemctl --user status aion-gateway        # check status
systemctl --user restart aion-gateway       # restart after config changes
journalctl --user -u aion-gateway -f        # follow logs
```

If you edit the `.service` file itself, run `systemctl --user daemon-reload` before restarting.

> **Note:** User services only run while you are logged in. To keep the gateway running after logout, enable lingering:
>
> ```bash
> loginctl enable-linger $USER
> ```

## macOS LaunchAgent

Use a LaunchAgent when you want `aion gateway` to stay online after you log in, without keeping a terminal open.

**1. Get the absolute `aion` path:**

```bash
which aion   # e.g. /Users/youruser/.local/bin/aion
```

Use that exact path in the plist. It keeps the Python environment from your install method.

**2. Create `~/Library/LaunchAgents/ai.aion.gateway.plist`:**

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>ai.aion.gateway</string>

  <key>ProgramArguments</key>
  <array>
    <string>/Users/youruser/.local/bin/aion</string>
    <string>gateway</string>
    <string>--workspace</string>
    <string>/Users/youruser/.aion/workspace</string>
  </array>

  <key>WorkingDirectory</key>
  <string>/Users/youruser/.aion/workspace</string>

  <key>RunAtLoad</key>
  <true/>

  <key>KeepAlive</key>
  <dict>
    <key>SuccessfulExit</key>
    <false/>
  </dict>

  <key>StandardOutPath</key>
  <string>/Users/youruser/.aion/logs/gateway.log</string>

  <key>StandardErrorPath</key>
  <string>/Users/youruser/.aion/logs/gateway.error.log</string>
</dict>
</plist>
```

**3. Load and start it:**

```bash
mkdir -p ~/Library/LaunchAgents ~/.aion/logs
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/ai.aion.gateway.plist
launchctl enable gui/$(id -u)/ai.aion.gateway
launchctl kickstart -k gui/$(id -u)/ai.aion.gateway
```

**Common operations:**

```bash
launchctl list | grep ai.aion.gateway
launchctl kickstart -k gui/$(id -u)/ai.aion.gateway   # restart
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/ai.aion.gateway.plist
```

After editing the plist, run `launchctl bootout ...` and `launchctl bootstrap ...` again.

> **Note:** if startup fails with "address already in use", stop the manually started `aion gateway` process first.
