#!/usr/bin/env python3
"""
heartbeat_daemon.py - Persistent heartbeat service for swarm agents.

Runs as systemd service. Auto-registers on first start, heartbeats every N seconds,
reports alive until SIGTERM.

Config via /etc/swarm/agent.yaml or env vars:
  SWARM_URL       — http://10.0.0.247:8084
  SWARM_KEY       — API key (X-Agent-Key)
  AGENT_NAME      — this agent's name
  AGENT_ROLE      — coder|researcher|lead|qa|devops|pm
  AGENT_HOST      — human-readable host string
  AGENT_RUNTIME   — openclaw|paperclip|custom
  HEARTBEAT_EVERY — seconds (default 60)
"""
import os
import sys
import time
import signal
import socket
import json
import urllib.request
import urllib.error
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("swarm-heartbeat")


def load_config():
    """Load config from /etc/swarm/agent.yaml if present, else env."""
    cfg = {
        "url": os.environ.get("SWARM_URL", "http://10.0.0.247:8084"),
        "key": os.environ.get("SWARM_KEY", ""),
        "name": os.environ.get("AGENT_NAME", socket.gethostname()),
        "role": os.environ.get("AGENT_ROLE", "coder"),
        "host": os.environ.get("AGENT_HOST", f"{os.environ.get('USER', 'root')}@{socket.gethostname()}"),
        "runtime": os.environ.get("AGENT_RUNTIME", "openclaw"),
        "tailscale_ip": os.environ.get("TAILSCALE_IP"),
        "skills": [s.strip() for s in os.environ.get("AGENT_SKILLS", "").split(",") if s.strip()],
        "every": int(os.environ.get("HEARTBEAT_EVERY", "60")),
    }

    cfg_path = Path("/etc/swarm/agent.yaml")
    if cfg_path.exists():
        # Tiny YAML-ish loader (key: value lines, comma lists)
        for line in cfg_path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            env_k = f"SWARM_{k.upper()}"
            if k == "every":
                cfg["every"] = int(v)
            elif k == "skills":
                cfg["skills"] = [s.strip() for s in v.split(",") if s.strip()]
            elif k == "tailscale_ip":
                cfg["tailscale_ip"] = v or None
            elif k in ("url", "key", "name", "role", "host", "runtime"):
                cfg[k] = v
    return cfg


def auto_detect_tailscale():
    """Try to get tailscale IP, fall back to None."""
    try:
        import subprocess
        r = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=5)
        ip = r.stdout.strip().split("\n")[0]
        if ip and "." in ip:
            return ip
    except Exception:
        pass
    return None


def http_post(url, body, headers=None, timeout=10):
    data = json.dumps(body).encode("utf-8")
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class Daemon:
    def __init__(self):
        self.cfg = load_config()
        self.running = True
        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)

    def stop(self, *a):
        log.info("stop signal received, shutting down")
        self.running = False

    def register(self):
        """Register self with the swarm. Idempotent."""
        if not self.cfg["tailscale_ip"]:
            self.cfg["tailscale_ip"] = auto_detect_tailscale()
        body = {
            "name": self.cfg["name"],
            "host": self.cfg["host"],
            "role": self.cfg["role"],
            "runtime": self.cfg["runtime"],
            "tailscale_ip": self.cfg["tailscale_ip"],
            "skills": self.cfg["skills"],
        }
        headers = {}
        if self.cfg["key"]:
            headers["X-Agent-Key"] = self.cfg["key"]
        try:
            out = http_post(f"{self.cfg['url']}/api/agents", body, headers=headers)
            log.info(f"✓ registered as '{out['name']}' (id={out['id']}, role={out['role']})")
            return True
        except urllib.error.HTTPError as e:
            if e.code == 401:
                log.error("✗ registration failed: invalid SWARM_KEY")
            else:
                log.error(f"✗ registration failed: HTTP {e.code} {e.reason}")
            return False
        except Exception as e:
            log.error(f"✗ registration failed: {e}")
            return False

    def beat(self):
        """Send a single heartbeat."""
        body = {"name": self.cfg["name"], "status": "online", "metadata": {"host": self.cfg["host"]}}
        headers = {}
        if self.cfg["key"]:
            headers["X-Agent-Key"] = self.cfg["key"]
        try:
            http_post(f"{self.cfg['url']}/api/agents/heartbeat", body, headers=headers)
            log.debug(f"♥ beat ok")
            return True
        except urllib.error.HTTPError as e:
            log.warning(f"♥ beat failed: HTTP {e.code}")
            return False
        except Exception as e:
            log.warning(f"♥ beat failed: {e}")
            return False

    def run(self):
        log.info(f"🐂 swarm-heartbeat starting for '{self.cfg['name']}' → {self.cfg['url']} every {self.cfg['every']}s")
        # Initial registration
        if not self.register():
            log.warning("initial registration failed, will retry via heartbeat")
        # Main loop
        while self.running:
            time.sleep(self.cfg["every"])
            if not self.running:
                break
            self.beat()
        # Shutdown heartbeat: mark offline
        try:
            body = {"name": self.cfg["name"], "status": "offline"}
            headers = {"X-Agent-Key": self.cfg["key"]} if self.cfg["key"] else {}
            http_post(f"{self.cfg['url']}/api/agents/heartbeat", body, headers=headers)
        except Exception:
            pass
        log.info("🐂 swarm-heartbeat stopped")


def main():
    Daemon().run()


if __name__ == "__main__":
    main()