#!/usr/bin/env python3
"""Kasbo uptime check (runs every 5 minutes from GitHub Actions in this public repo; stdlib only).

Probes each service in services.json twice (20 s apart) before calling it down, so one blip is not an outage.
Writes status.json (current state per service) and incidents.json (state changes) only when something changes,
and posts each change to the Telegram monitor bot. Logs show only up/down, never response bodies.

  python3 check.py [--dry-run]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DRY = "--dry-run" in sys.argv


def load(name, default):
    try:
        with open(os.path.join(HERE, name)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(name, data):
    with open(os.path.join(HERE, name), "w") as f:
        json.dump(data, f, indent=1, sort_keys=True)
        f.write("\n")


def probe_once(svc):
    req = urllib.request.Request(svc["url"], headers={"user-agent": "kasbo-status (+https://github.com/mrjoya/kasbo-status)"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            status, body = r.status, r.read(4096).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        status, body = e.code, e.read(4096).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 (any failure is the signal)
        return False, f"no answer ({type(e).__name__})"
    ms = int((time.time() - t0) * 1000)
    if status != svc.get("status", 200):
        return False, f"HTTP {status}"
    if svc.get("contains") and svc["contains"] not in body:
        return False, f"HTTP {status}, unexpected answer"
    return True, f"{ms} ms"


def probe(svc):
    ok, why = probe_once(svc)
    if not ok:
        time.sleep(20)
        ok, why = probe_once(svc)
    return ok, why


def plan(services, results, status, now):
    """Pure: next status.json, new incident rows and the alert lines for these results."""
    nxt, incidents, lines = {}, [], []
    for svc in services:
        sid, ok, why = svc["id"], *results[svc["id"]]
        state = "up" if ok else "down"
        prev = status.get(sid)
        if prev is None or prev["state"] != state:
            nxt[sid] = {"name": svc["name"], "state": state, "since": now}
            if prev is not None or state == "down":
                incidents.append({"id": sid, "name": svc["name"], "state": state, "at": now, "detail": why})
                if state == "down":
                    lines.append(f"🔴 {svc['name']} is DOWN: {why}")
                else:
                    mins = int((now - prev["since"]) / 60)
                    lines.append(f"✅ {svc['name']} is back up (was down {mins} min)")
        else:
            nxt[sid] = {**prev, "name": svc["name"]}
    return nxt, incidents, lines


def telegram(lines):
    token, chat = os.environ.get("MONITOR_BOT_TOKEN"), os.environ.get("MONITOR_CHAT_ID")
    if not (token and chat) or DRY:
        print("alert (not sent):", " | ".join(lines))
        return
    text = "Kasbo uptime\n" + "\n".join(lines) + "\nhttps://mrjoya.github.io/kasbo-status/"
    data = urllib.parse.urlencode({"chat_id": chat, "text": text, "disable_web_page_preview": "true"}).encode()
    for attempt in range(3):
        try:
            urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=20).read()
            return
        except Exception:  # noqa: BLE001
            time.sleep(5)
    print("::error::Telegram alert could not be sent")


def main():
    services = load("services.json", [])
    status = load("status.json", {})
    now = int(time.time())
    results = {s["id"]: probe(s) for s in services}
    for s in services:
        print(f"{s['name']}: {'up' if results[s['id']][0] else 'DOWN'} ({results[s['id']][1]})")
    nxt, incidents, lines = plan(services, results, status, now)
    if nxt != status and not DRY:
        save("status.json", nxt)
    if incidents and not DRY:
        save("incidents.json", (incidents + load("incidents.json", []))[:200])
    if lines:
        telegram(lines)


if __name__ == "__main__":
    main()
