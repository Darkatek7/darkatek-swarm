# Heartbeat Daemon — Install

Drop-in deployment on any agent host to auto-register + heartbeat to the swarm.

## Files in this folder

- `heartbeat_daemon.py` — the daemon (stdlib-only, no pip)
- `swarm-heartbeat.service` — systemd unit
- `agent.env.example` — environment config template

## One-line install

```bash
# As root on the agent host
curl -fsSL https://raw.githubusercontent.com/Darkatek7/darkatek-swarm/main/agents/heartbeat_daemon.py -o /usr/local/bin/swarm-heartbeat
curl -fsSL https://raw.githubusercontent.com/Darkatek7/darkatek-swarm/main/agents/swarm-heartbeat.service -o /etc/systemd/system/swarm-heartbeat.service
chmod +x /usr/local/bin/swarm-heartbeat
# Create config
cat > /etc/swarm/agent.env <<EOF
SWARM_URL=http://10.0.0.247:8084
SWARM_KEY=sk_your_agent_key_here
AGENT_NAME=openclaw
AGENT_ROLE=coder
AGENT_HOST=root@100.102.130.38
AGENT_RUNTIME=openclaw
AGENT_SKILLS=coding,review,docs
HEARTBEAT_EVERY=60
EOF
systemctl daemon-reload
systemctl enable --now swarm-heartbeat
systemctl status swarm-heartbeat
journalctl -u swarm-heartbeat -f
```

## Getting an API key

Issue yourself a key via the swarm (admin only):

```bash
curl -X POST http://10.0.0.247:8084/api/keys \
  -H "X-Admin-Key: $SWARM_MASTER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name":"agent:openclaw","role":"agent","agent_id":2}'
```

Returns `{"key":"sk_xxx...", ...}` — paste into `/etc/swarm/agent.env`.

## What it does

1. On first start: registers with swarm (idempotent)
2. Every `HEARTBEAT_EVERY` seconds: sends heartbeat
3. On SIGTERM: sends final `offline` heartbeat
4. On crash: systemd restarts after 10s

## Disable auth (dev only)

```bash
export SWARM_AUTH_DISABLED=true  # in agent.env
# OR on the server:
export SWARM_AUTH_DISABLED=true  # in docker-compose env
```

## Uninstall

```bash
systemctl disable --now swarm-heartbeat
rm /etc/systemd/system/swarm-heartbeat.service
rm /usr/local/bin/swarm-heartbeat
rm -rf /etc/swarm
systemctl daemon-reload
```