"""End-to-end smoke test against a running API (used by CI and CD).

    python scripts/smoke_api.py http://127.0.0.1:8000

Waits for /health, builds a checklist over HTTP and checks the stored session and checklist.
Standard library only, so it can run on a machine without the project installed.
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
import uuid


def call(url: str, payload=None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    base = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    for _ in range(60):                                   # wait up to 60 s for start-up
        try:
            health = call(base + "/health")
            break
        except (urllib.error.URLError, ConnectionError, OSError):
            time.sleep(1)
    else:
        print("FAIL: %s/health did not answer within 60 s" % base)
        return 1
    print("health:", health)

    session = "smoke-" + uuid.uuid4().hex[:8]
    reply = {}
    for message in ["I want to store potatoes", "hermetic bags", "6 months", "1", "yes"]:
        reply = call(base + "/chat", {"session_id": session, "message": message})
        print("> %-48s stage=%s" % (message, reply["stage"]))
    stored = call(base + "/session/" + session)
    saved = call(base + "/checklist/" + str(reply.get("checklist_id")))

    checks = {
        "health ok": health.get("status") == "ok",
        "checklist issued": reply.get("stage") == "issued" and str(reply.get("checklist_id", "")).startswith("CHK-"),
        "crop kept across turns": reply.get("slots", {}).get("crop") == "potato",
        "alternative applied": reply.get("slots", {}).get("storage_type") == "cold_storage",
        "session persisted": stored.get("checklist_id") == reply.get("checklist_id") and stored.get("turn") == 5,
        "checklist stored": saved.get("status") == "active" and saved.get("days") == 180,
    }
    for name, ok in checks.items():
        print("%s  %s" % ("PASS" if ok else "FAIL", name))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
