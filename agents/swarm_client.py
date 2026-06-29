#!/usr/bin/env python3
"""
swarm_client.py - Tiny client that runs on any agent host to register
itself with the swarm and heartbeat.

Usage:
    swarm_client.py register --name openclaw --host root@100.102.130.38 \
        --role coder --runtime openclaw --ip 100.102.130.38 \
        --skills coding,review --swarm http://10.0.0.247:8084

    swarm_client.py heartbeat --name openclaw --swarm http://10.0.0.247:8084
"""
import argparse
import json
import sys
import urllib.request
import urllib.error


def post(url: str, data: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def cmd_register(args):
    body = {
        "name": args.name,
        "host": args.host,
        "role": args.role,
        "runtime": args.runtime,
        "tailscale_ip": args.ip,
        "skills": [s.strip() for s in (args.skills or "").split(",") if s.strip()],
    }
    out = post(f"{args.swarm}/api/agents", body)
    print(json.dumps(out, indent=2))


def cmd_heartbeat(args):
    out = post(f"{args.swarm}/api/agents/heartbeat", {"name": args.name, "status": args.status})
    print(json.dumps(out, indent=2))


def cmd_claim(args):
    out = post(f"{args.swarm}/api/tasks/{args.task_id}/claim?agent_name={args.name}", {})
    print(json.dumps(out, indent=2))


def cmd_complete(args):
    body = {"result": args.result, "error": args.error, "success": args.success}
    qs = f"?result={urllib.parse.quote(args.result or '')}&error={urllib.parse.quote(args.error or '')}&success={str(args.success).lower()}"
    req = urllib.request.Request(f"{args.swarm}/api/tasks/{args.task_id}/complete{qs}", method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        print(r.read().decode("utf-8"))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--swarm", default="http://localhost:8084")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("register")
    r.add_argument("--name", required=True)
    r.add_argument("--host", required=True)
    r.add_argument("--role", default="coder")
    r.add_argument("--runtime", default="openclaw")
    r.add_argument("--ip", default=None)
    r.add_argument("--skills", default="")
    r.set_defaults(func=cmd_register)

    h = sub.add_parser("heartbeat")
    h.add_argument("--name", required=True)
    h.add_argument("--status", default="online")
    h.set_defaults(func=cmd_heartbeat)

    c = sub.add_parser("claim")
    c.add_argument("--name", required=True)
    c.add_argument("--task-id", type=int, required=True)
    c.set_defaults(func=cmd_claim)

    d = sub.add_parser("complete")
    d.add_argument("--task-id", type=int, required=True)
    d.add_argument("--result", default="")
    d.add_argument("--error", default="")
    d.add_argument("--success", type=lambda v: v.lower() in ("1","true","yes"), default=True)
    d.set_defaults(func=cmd_complete)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()