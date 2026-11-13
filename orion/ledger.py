import hashlib
import json
from datetime import datetime, timezone

GENESIS = "0" * 64
_FIELDS = ("ts", "action", "analyst", "candidate_id", "payload", "prev_hash")


def _digest(row):
    body = json.dumps({k: row[k] for k in _FIELDS}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode()).hexdigest()


def append(conn, action, analyst, payload, candidate_id=None):
    prev = conn.execute("SELECT hash FROM ledger ORDER BY id DESC LIMIT 1").fetchone()
    row = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        "action": action, "analyst": analyst, "candidate_id": candidate_id,
        "payload": json.dumps(payload, sort_keys=True),
        "prev_hash": prev["hash"] if prev else GENESIS,
    }
    row["hash"] = _digest(row)
    conn.execute("INSERT INTO ledger(ts, action, analyst, candidate_id, payload, prev_hash, hash) "
                 "VALUES (:ts, :action, :analyst, :candidate_id, :payload, :prev_hash, :hash)", row)
    return row["hash"]


def verify(conn):
    prev = GENESIS
    for r in conn.execute("SELECT * FROM ledger ORDER BY id"):
        if r["prev_hash"] != prev or _digest(r) != r["hash"]:
            return False, r["id"]
        prev = r["hash"]
    return True, None
