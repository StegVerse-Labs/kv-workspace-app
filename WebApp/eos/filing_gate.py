"""filing_gate.py — the EOS filing-status gate.

The principal's rule (2026-12-08): any public-facing component
that has a patent awaiting filing is gated by that filing
status; once the filing is confirmed, the component is enabled
or unlocked. This module is the status-based mechanism the rule
runs on. It generalizes the matter-based patent withholding
(EOS-DOCKET-PATENT-TEXT-EXPOSURE-001) the app already applies:
instead of the surface hard-coding which patent matter is
withheld, the surface consults this register, and the register's
state is the only difference between a locked component and an
enabled one — no code change stands between them.

The register (filing_status.json, beside this module) carries
one entry per patent: its status (FILED or AWAITING_FILING) and,
for FILED entries, the filing evidence (application number,
filing date, standing). The register is read at query time, on
every consultation — no cache survives a single request, and no
poller or watcher stands behind it; state is read when a
question arrives, in the ecosystem's standing form.

A status flip is a recorded act, never a hand-edit:
record_transition() appends a gate-transition record to the
append-only transition log (filing_gate_transitions.jsonl,
beside the register; hash-chained in the app's canonical form —
SHA-256 over canonical JSON of {seq, prev, payload}, first prev
the string GENESIS) carrying the filing evidence (application
number, filing date, confirmation handle), and only then updates
the register as the log's projection. A transition without the
full evidence, for an unregistered patent, or for a patent
already FILED is refused and writes nothing.

Components declare their patent dependency in COMPONENTS below:
the filed patents' bibliographic facts (served from the
definitions register) and each unfiled packet's determination
content (served, when unlocked, from the chamber). The /ask and
/query doors consult the gate through the query surface; the
app face and /filing-gate.json render its state: LOCKED means
the bound patent is awaiting filing, and the unlock condition —
the filing confirmed and recorded — is named on the face.
"""

import hashlib
import json
import os
import threading
import time

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REGISTER_PATH = os.path.join(APP_DIR, "filing_status.json")
TRANSITIONS_NAME = "filing_gate_transitions.jsonl"

FILED = "FILED"
AWAITING_FILING = "AWAITING_FILING"

UNLOCK_CONDITION = (
    "Unlocks when the filing is confirmed and the confirmation "
    "is recorded in the filing-status register by a transition "
    "act carrying the filing evidence (application number, "
    "filing date, confirmation handle). No code change stands "
    "between locked and enabled; the register's state is the "
    "only difference.")

LOCKED_REASON = "patent awaiting filing"

# ------------------------------------------- component bindings --

# Each public-facing component whose subject matter is a patent
# declares the patent it is bound to. The gate derives the
# component's state from the bound patent's register status.
COMPONENTS = [
    {"component_id": "filed-patent-facts-pat-003",
     "kind": "filed_patent_facts", "patent_id": "PAT-003",
     "label": "Filed-patent facts — PAT-003 (existence, "
              "application number, filing date, patent-pending "
              "status, as its filing states)"},
    {"component_id": "filed-patent-facts-lunar-comms",
     "kind": "filed_patent_facts", "patent_id": "LUNAR-COMMS",
     "label": "Filed-patent facts — LUNAR-COMMS (existence, "
              "application number, filing date, patent-pending "
              "status, as its filing states)"},
    {"component_id": "determination-content-packet-a",
     "kind": "determination_content", "patent_id": "A",
     "label": "Determination content — patent packet A "
              "(PATENT-REVIEW-A-WARRANT-DOOR)"},
    {"component_id": "determination-content-packet-b",
     "kind": "determination_content", "patent_id": "B",
     "label": "Determination content — patent packet B "
              "(PATENT-REVIEW-B-API-KEY-BRIDGE)"},
    {"component_id": "determination-content-packet-d-5",
     "kind": "determination_content", "patent_id": "D-5",
     "label": "Determination content — patent packet D-5 "
              "(PATENT-REVIEW-D5-WORKSPACE-NECESSITY)"},
    {"component_id": "determination-content-packet-d-6",
     "kind": "determination_content", "patent_id": "D-6",
     "label": "Determination content — patent packet D-6 "
              "(PATENT-REVIEW-D6-EOS-APP)"},
    {"component_id": "determination-content-packet-d-7",
     "kind": "determination_content", "patent_id": "D-7",
     "label": "Determination content — patent packet D-7 "
              "(PATENT-REVIEW-D7-THE-SPIN)"},
    {"component_id": "determination-content-packet-d-8",
     "kind": "determination_content", "patent_id": "D-8",
     "label": "Determination content — patent packet D-8 "
              "(PATENT-REVIEW-D8-PHOTO-ARTWORK)"},
]

_LOCK = threading.RLock()


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def transitions_path_for(register_path=None):
    """The transition log stands beside the register it records
    transitions for."""
    register_path = register_path or DEFAULT_REGISTER_PATH
    return os.path.join(os.path.dirname(
        os.path.abspath(register_path)), TRANSITIONS_NAME)


# ------------------------------------------------------ register --

def load_register(register_path=None):
    """Read the register fresh from disk. Called at query time,
    on every consultation: no caching across requests."""
    with open(register_path or DEFAULT_REGISTER_PATH) as fh:
        return json.load(fh)


def patent_entry(patent_id, register_path=None):
    reg = load_register(register_path)
    return (reg.get("patents") or {}).get(patent_id)


def is_filed(patent_id, register_path=None):
    """The gate's one question. An unregistered patent fails
    closed: not filed."""
    entry = patent_entry(patent_id, register_path)
    return bool(entry) and entry.get("status") == FILED


_MATTER_PREFIX = "PATENT-REVIEW-"


def patent_for_matter(matter_id):
    """The patent a chamber patent-review matter is bound to,
    from the matter's own id (PATENT-REVIEW-A-WARRANT-DOOR -> A;
    PATENT-REVIEW-D5-... -> D-5). Returns None when the matter
    is not a patent-review matter or its token names no patent
    this gate knows — callers fail closed on None."""
    if not matter_id or not matter_id.startswith(_MATTER_PREFIX):
        return None
    token = matter_id[len(_MATTER_PREFIX):].split("-", 1)[0]
    if len(token) == 2 and token[0] == "D" and token[1].isdigit():
        token = "D-" + token[1]
    known = {c["patent_id"] for c in COMPONENTS}
    return token if token in known else None


# ------------------------------------------------- gate state -----

def component_states(register_path=None):
    reg = load_register(register_path)
    patents = reg.get("patents") or {}
    out = []
    for comp in COMPONENTS:
        entry = patents.get(comp["patent_id"]) or {}
        filed = entry.get("status") == FILED
        state = {"component_id": comp["component_id"],
                 "kind": comp["kind"],
                 "patent_id": comp["patent_id"],
                 "label": comp["label"],
                 "state": "ENABLED" if filed else "LOCKED"}
        if not filed:
            state["reason"] = LOCKED_REASON
            state["unlock_condition"] = UNLOCK_CONDITION
        out.append(state)
    return out


def gate_state(register_path=None):
    """The gate's full state, read at query time: every
    registered patent with its status and (where FILED) its
    filing evidence, every bound component with its derived
    state, and the transition log's replay verdict."""
    reg = load_register(register_path)
    patents = []
    for pid in sorted((reg.get("patents") or {}).keys()):
        entry = reg["patents"][pid]
        filed = entry.get("status") == FILED
        row = {"patent_id": pid,
               "label": entry.get("label", pid),
               "status": entry.get("status"),
               "gate": "ENABLED" if filed else "LOCKED"}
        if filed:
            row["filing"] = entry.get("filing")
        else:
            row["reason"] = LOCKED_REASON
            row["unlock_condition"] = UNLOCK_CONDITION
        patents.append(row)
    components = component_states(register_path)
    return {
        "register": reg.get("register", "eos-filing-status"),
        "read_at": _now(),
        "rule": reg.get("rule"),
        "patents": patents,
        "components": components,
        "counts": {
            "filed": sum(1 for p in patents
                         if p["status"] == FILED),
            "awaiting_filing": sum(
                1 for p in patents
                if p["status"] == AWAITING_FILING),
            "components_enabled": sum(
                1 for c in components if c["state"] == "ENABLED"),
            "components_locked": sum(
                1 for c in components if c["state"] == "LOCKED")},
        "transitions": _TransitionLog(
            transitions_path_for(register_path)).replay()}


# --------------------------------------------- transition log -----

def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode()


def _entry_hash(seq, prev, payload):
    return hashlib.sha256(_canon(
        {"seq": seq, "prev": prev, "payload": payload})).hexdigest()


class _TransitionLog:
    """The gate's append-only transition record, in the app's
    canonical chain form (the query surface's SegmentChain
    form), standing beside the register."""

    def __init__(self, path):
        self.path = path

    def _read_all(self):
        if not os.path.exists(self.path):
            return []
        out = []
        with open(self.path) as fh:
            for line in fh:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
        return out

    def append(self, payload):
        with _LOCK:
            entries = self._read_all()
            seq = len(entries) + 1
            prev = entries[-1]["hash"] if entries else "GENESIS"
            entry = {"seq": seq, "prev": prev,
                     "hash": _entry_hash(seq, prev, payload),
                     "payload": payload}
            with open(self.path, "a") as fh:
                fh.write(json.dumps(entry, sort_keys=True,
                                    ensure_ascii=False) + "\n")
            return entry

    def replay(self):
        entries = self._read_all()
        prev = "GENESIS"
        for i, e in enumerate(entries, start=1):
            if e.get("seq") != i or e.get("prev") != prev:
                return {"verdict": "MISMATCH",
                        "entries": len(entries),
                        "problem": f"linkage broken at seq {i}"}
            if e.get("hash") != _entry_hash(e["seq"], e["prev"],
                                            e["payload"]):
                return {"verdict": "MISMATCH",
                        "entries": len(entries),
                        "problem": f"hash mismatch at seq {i}"}
            prev = e["hash"]
        return {"verdict": "MATCH", "entries": len(entries),
                "terminal_anchor": prev}


# ------------------------------------------------- transitions ----

_EVIDENCE_KEYS = ("application_number", "filing_date",
                  "confirmation")


def record_transition(patent_id, evidence, recorded_by,
                      register_path=None):
    """The only path by which a status changes. Records the
    filing's confirmation as a transition act — the evidence
    rides on the append-only transition log — and updates the
    register as the log's projection. Refuses, writing nothing,
    when the evidence is incomplete, the patent is not
    registered, or the patent already stands FILED."""
    register_path = register_path or DEFAULT_REGISTER_PATH
    evidence = evidence or {}
    missing = [k for k in _EVIDENCE_KEYS
               if not str(evidence.get(k) or "").strip()]
    if missing:
        return {"ok": False,
                "failed_predicate":
                    "filing_evidence_incomplete:missing "
                    + ",".join(missing)}
    with _LOCK:
        reg = load_register(register_path)
        entry = (reg.get("patents") or {}).get(patent_id)
        if entry is None:
            return {"ok": False,
                    "failed_predicate":
                        "patent_not_registered:" + str(patent_id)}
        if entry.get("status") == FILED:
            return {"ok": False,
                    "failed_predicate":
                        "patent_already_filed:" + str(patent_id)}
        filing = {"application_number":
                      str(evidence["application_number"]).strip(),
                  "filing_date":
                      str(evidence["filing_date"]).strip(),
                  "confirmation":
                      str(evidence["confirmation"]).strip(),
                  "standing": "patent pending"}
        log = _TransitionLog(transitions_path_for(register_path))
        record = log.append({
            "kind": "FILING_CONFIRMED",
            "recorded_at": _now(),
            "recorded_by": recorded_by,
            "patent_id": patent_id,
            "from_status": entry.get("status"),
            "to_status": FILED,
            "evidence": filing})
        entry["status"] = FILED
        entry["filing"] = filing
        tmp = register_path + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(reg, fh, indent=1, sort_keys=True,
                      ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp, register_path)
        return {"ok": True, "patent_id": patent_id,
                "status": FILED, "filing": filing,
                "transition": {"seq": record["seq"],
                               "hash": record["hash"]}}
