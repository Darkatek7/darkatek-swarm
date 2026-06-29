# 🐂 Darkatek Swarm

**Agent swarm orchestrator for the Darkatek Bot Army.**

Built by Kevin (Tauros) 🐂 — solo MVP, full cook mode.

---

## What it does

- **Agent Registry** — register bots (Openclaw, Kimi, Paperclip agents, custom)
- **Health Tracking** — heartbeats every N seconds, auto-mark online/offline
- **Task Queue** — submit tasks with required skills, priority, payload
- **Smart Routing** — picks best online agent whose skills cover the request
- **Web Dashboard** — live status grid, task feed, dispatch form
- **REST API** — full CRUD, integrates with anything

## Stack

- **Backend:** Python 3.13 · FastAPI · SQLAlchemy · SQLite
- **Frontend:** HTML + Tailwind CDN (zero build step)
- **Deployment:** Docker Compose, port `8084`

## Quick Start

```bash
cd deploy
docker compose up -d --build
# → http://localhost:8084
```

## API

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Liveness check |
| `/api/agents` | GET | List all agents |
| `/api/agents` | POST | Register / upsert agent |
| `/api/agents/{id}` | DELETE | Remove agent |
| `/api/agents/heartbeat` | POST | Agent heartbeat |
| `/api/agents/stats/summary` | GET | Online/offline counts |
| `/api/tasks` | GET | List tasks (filter by `?status=`) |
| `/api/tasks` | POST | Dispatch a task |
| `/api/tasks/{id}/claim` | POST | Agent claims a task |
| `/api/tasks/{id}/complete` | POST | Mark done/failed with result |
| `/api/tasks/stats/summary` | GET | Queue/running/done counts |
| `/docs` | GET | Swagger UI |

Full interactive docs at `http://localhost:8084/docs`.

## Agent Client

Tiny stdlib-only Python script ships with the repo:

```bash
# Register an agent
python3 agents/swarm_client.py register \
  --name openclaw \
  --host root@100.102.130.38 \
  --role coder \
  --runtime openclaw \
  --ip 100.102.130.38 \
  --skills coding,review \
  --swarm http://10.0.0.247:8084

# Heartbeat (run via cron every 60s)
python3 agents/swarm_client.py heartbeat \
  --name openclaw \
  --swarm http://10.0.0.247:8084

# Claim a task
python3 agents/swarm_client.py claim \
  --name openclaw \
  --task-id 42

# Complete a task
python3 agents/swarm_client.py complete \
  --task-id 42 \
  --result "PR #5 opened, lighthouse 96"
```

No `pip install` needed — pure stdlib (`urllib`, `json`, `argparse`).

## Architecture

```
┌─────────────────────────────────────────────────┐
│           Darkatek Swarm (this app)             │
│                                                 │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐   │
│  │ /api/    │    │ /api/    │    │ / (HTML) │   │
│  │ agents   │    │ tasks    │    │ Dashboard│   │
│  └────┬─────┘    └────┬─────┘    └──────────┘   │
│       │               │                         │
│       └───────┬───────┘                         │
│               ▼                                 │
│        ┌─────────────┐                          │
│        │  SQLite DB  │   agents, tasks          │
│        └─────────────┘                          │
└────────────────▲────────────────────────────────┘
                 │  HTTP (heartbeat / claim / complete)
   ┌─────────────┼─────────────┐
   │             │             │
┌──┴───┐    ┌────┴────┐    ┌────┴────┐
│Openclaw│   │  Kimi   │    │ Paperclip│
│(coder) │   │(research│    │ agents   │
│        │   │  er)    │    │          │
└────────┘   └─────────┘    └──────────┘
```

## Roadmap

- [ ] WebSocket live updates (replace polling)
- [ ] Persistent heartbeat daemon (cron service per agent)
- [ ] Agent discovery via Tailscale ACL ping
- [ ] Slack/Discord webhook notifications
- [ ] Multi-tenant (per-team namespaces)
- [ ] Auth (API keys per agent)
- [ ] Skill-based auto-task-generation (cron triggers)

## License

MIT — built for the Army, free for everyone.

---

🐂 **Kevin (Tauros) — Solo Build #1** · 2026-06-29