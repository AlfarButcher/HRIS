"""Durable attendance transport. The vendor adapter must return normalized JSON lines."""
import argparse
import datetime as dt
import getpass
import hashlib
import json
import pathlib
import random
import sqlite3
import subprocess
import time
import urllib.error
import urllib.request


def event_from_log(serial, log):
    native_id = log["native_id"]
    external_id = log["external_id"]
    occurred_at = log["occurred_at"]
    if not isinstance(native_id, str) or not native_id.strip():
        raise ValueError("native_id must be a stable nonempty string")
    if not isinstance(external_id, str) or not external_id.strip() or len(external_id) > 100:
        raise ValueError("external_id must be a string of 1–100 characters")
    if dt.datetime.strptime(occurred_at, "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M:%S") != occurred_at:
        raise ValueError("Invalid Asia/Jakarta timestamp")
    identity = json.dumps([serial, native_id], ensure_ascii=False, separators=(",", ":"))
    return {"external_event_id": "p208-" + hashlib.sha256(identity.encode()).hexdigest(),
            "external_id": external_id, "occurred_at": occurred_at}


class Outbox:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS outbox (
            event_id TEXT PRIMARY KEY, body TEXT NOT NULL, occurred_at TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
            next_retry_at REAL NOT NULL DEFAULT 0, last_error TEXT)""")

    def enqueue(self, events):
        with self.db:
            for event in events:
                body = json.dumps(event, sort_keys=True)
                old = self.db.execute("SELECT body FROM outbox WHERE event_id=?", (event["external_event_id"],)).fetchone()
                if old and old[0] != body:
                    raise ValueError("Adapter reused a transaction ID with different data")
                self.db.execute("INSERT OR IGNORE INTO outbox(event_id,body,occurred_at) VALUES(?,?,?)",
                                (event["external_event_id"], body, event["occurred_at"]))

    def first(self):
        return self.db.execute("""SELECT event_id, body, attempts, next_retry_at
            FROM outbox AS pending WHERE state='pending'
            AND NOT EXISTS (SELECT 1 FROM outbox AS review WHERE review.state='review'
              AND json_extract(review.body, '$.external_id')=json_extract(pending.body, '$.external_id')
              AND review.occurred_at<=pending.occurred_at)
            ORDER BY occurred_at,event_id LIMIT 1""").fetchone()

    def update(self, event_id, state, error=None, retry_at=0):
        with self.db:
            self.db.execute("""UPDATE outbox SET state=?, last_error=?, next_retry_at=?,
                attempts=attempts+1 WHERE event_id=?""", (state, error, retry_at, event_id))

    def counts(self):
        return dict(self.db.execute("SELECT state,COUNT(*) FROM outbox GROUP BY state"))

    def requeue(self, event_id):
        with self.db:
            self.db.execute("UPDATE outbox SET state='pending',next_retry_at=0,last_error=NULL WHERE event_id=? AND state='review'", (event_id,))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def send(endpoint, token, body):
    request = urllib.request.Request(endpoint, data=body.encode(), method="POST",
                                     headers={"Authorization": "Bearer " + token,
                                              "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            payload = json.loads(response.read(65536))
            if isinstance(payload, dict) and payload.get("status") in ("recorded", "duplicate"):
                return "sent", None, 0
            return "review", "Unexpected acknowledgment", 0
    except urllib.error.HTTPError as exc:
        status = exc.code
        if status in (401, 403):
            return "blocked", f"HTTP {status}: check unit registration/token", 0
        if status == 429 or status >= 500:
            delay = exc.headers.get("Retry-After", "")
            try:
                delay = int(delay)
            except ValueError:
                try:
                    from email.utils import parsedate_to_datetime
                    delay = max(0, parsedate_to_datetime(delay).timestamp() - time.time())
                except (ValueError, TypeError, OverflowError):
                    delay = 0
            return "pending", f"HTTP {status}", delay
        return "review", f"HTTP {status}: inspect mapping, schedule or conflicting event", 0
    except (OSError, ValueError):
        return "pending", "Network or invalid response", 0


def drain(outbox, endpoint, token, sender=send):
    while row := outbox.first():
        event_id, body, attempts, retry_at = row
        if retry_at > time.time():
            break
        state, error, delay = sender(endpoint, token, body)
        if state == "blocked":
            outbox.update(event_id, "pending", error, time.time() + 300)
            break
        if state == "pending":
            delay = max(delay, min(3600, 2 ** min(attempts + 1, 12)) + random.random())
            outbox.update(event_id, state, error, time.time() + delay)
            break
        outbox.update(event_id, state, error)


def poll_adapter(config):
    """Read-only adapter command must return complete, stable log records as JSONL."""
    result = subprocess.run(config["adapter_command"], capture_output=True, text=True,
                            encoding="utf-8", timeout=120, check=True)
    events = [event_from_log(config["serial_number"], json.loads(line))
              for line in result.stdout.splitlines() if line.strip()]
    start = config["start_at"]
    dt.datetime.strptime(start, "%Y-%m-%d %H:%M:%S")
    return [event for event in events if event["occurred_at"] >= start]


def windows_secret(path, store=False):
    """DPAPI protection via Windows PowerShell; token never appears on its command line."""
    if store:
        token = getpass.getpass("Device bearer token: ")
        if not 40 <= len(token) <= 200:
            raise ValueError("Token length must be 40–200")
        # Convert from plaintext in redirected stdin, without terminal echo.
        command = "$s = [Console]::ReadLine() | ConvertTo-SecureString -AsPlainText -Force; $s | ConvertFrom-SecureString"
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                                input=token + "\n", text=True, capture_output=True, check=True)
        path.write_text(result.stdout.strip(), encoding="utf-8")
        return None
    command = "$s = [Console]::ReadLine() | ConvertTo-SecureString; [System.Net.NetworkCredential]::new('', $s).Password"
    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                            input=path.read_text(encoding="utf-8") + "\n", text=True,
                            capture_output=True, check=True)
    return result.stdout.rstrip("\r\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["configure-token", "run", "status", "requeue"])
    parser.add_argument("--config", required=True, type=pathlib.Path)
    parser.add_argument("--event-id")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    base = args.config.resolve().parent
    endpoint = config["endpoint"]
    if not isinstance(config.get("serial_number"), str) or not config["serial_number"].strip():
        raise ValueError("Verified serial_number required")
    if not endpoint.startswith("https://") or not endpoint.endswith("/api/fingerprint/events"):
        raise ValueError("Use an HTTPS fingerprint endpoint")
    if args.action == "configure-token":
        windows_secret(base / "token.dpapi", store=True)
        return
    outbox = Outbox(base / "outbox.sqlite3")
    if args.action == "status":
        reviews = outbox.db.execute("SELECT event_id,occurred_at,last_error FROM outbox WHERE state='review' ORDER BY occurred_at").fetchall()
        print(json.dumps({"counts": outbox.counts(), "review": reviews}))
        return
    if args.action == "requeue":
        if not args.event_id:
            parser.error("--event-id required")
        outbox.requeue(args.event_id)
        return
    token = windows_secret(base / "token.dpapi")
    while True:
        try:
            outbox.enqueue(poll_adapter(config))
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
            print(f"Adapter unavailable: {type(error).__name__}", flush=True)
        drain(outbox, endpoint, token)
        print("Outbox:", outbox.counts(), flush=True)
        time.sleep(max(10, int(config.get("poll_seconds", 30))))


if __name__ == "__main__":
    main()
