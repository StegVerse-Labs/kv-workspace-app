#!/usr/bin/env python3
"""crossing.py — the EOS flow crossing in derivation form
(EOS-COUPLING-001).

A prompt entered at EOS opens a crossing record: one hash chain per
crossing, in the surface's segment form (query_surface.SegmentChain).
Each step is a receipted entry:

  PROMPT         the work as entered (accepted without gate)
  DETERMINATION  the work assessment it runs under, verbatim
  ROUTE          the parts and their carriers; a hosted part
                 carries only what the determination states for it
  LANE_STATE     a carrier's part moves: received, working
  RETURN         a part's result returns to the local layer (closed)
  COMPOSED       the response: the recombination of the returned
                 results, each cited to its receipt, nothing else
  ANSWER_NOW     the same recombination while parts are
                 outstanding, labeled incomplete; closes nothing
  REFUSED        a refused act and its failed predicate

Nothing is held between acts and nothing watches the record: every
view is folded from the chain at the moment it is read.

The determination is produced by WORK-ASSESSMENT-001
(StegVerse-org/StegVerse-SDK#665), never by this surface. Its schema
is not yet published, so only the three form rules stated in that
item are applied here; the field names read below are this face's
reading of its prose and stand to be reconciled with the schema.

The face's HTTP doors accept a prompt, a read and Answer Now only.
The determination, lane states and results are entered on the host
that holds the record, through this CLI:

  crossing.py DIR determine ID FILE.json [THRESHOLD]
  crossing.py DIR mark ID PART_ID received|working
  crossing.py DIR return ID PART_ID FILE [COST_USD]
  crossing.py DIR view ID
"""

import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import sys
import time

from query_surface import SegmentChain

ID_RE = re.compile(r"x-[0-9a-f]{32}")
MAX_PROMPT_CHARS = 32000
LOCAL_CLASSES = ("ECOSYSTEM_CONTAINED", "LOCAL_WEIGHT")
HOSTED_CLASS = "HOSTED_LANE_REQUIRED"
STATES = ("directed", "received", "working", "closed")


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _sha(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, separators=(",", ":"),
        ensure_ascii=False).encode()).hexdigest()


def _is_amount(value):
    return (isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value) and value >= 0)


def determination_defect(det):
    """The first failed predicate of a determination, or None."""
    if not isinstance(det, dict) or not det.get("work_unit"):
        return "the determination names a unit of work"
    parts = det.get("parts")
    if not isinstance(parts, list) or not parts:
        return "the determination names at least one part"
    seen = set()
    for part in parts:
        if not isinstance(part, dict):
            return "every part is an object"
        pid = part.get("part_id")
        if not isinstance(pid, str) or not pid or pid in seen:
            return "every part carries a unique part_id"
        seen.add(pid)
        cls = part.get("carrier_class")
        if cls in LOCAL_CLASSES:
            continue
        if cls != HOSTED_CLASS:
            return f"part {pid}: carrier_class is a named class"
        if not part.get("reason"):
            return f"part {pid}: a hosted part names its reason"
        bound = part.get("budget_bound")
        if not (isinstance(bound, dict)
                and bound.get("budget_authorization_ref")
                and _is_amount(bound.get("maximum_compute_cost_usd"))):
            return f"part {pid}: a hosted part carries a budget bound"
        if not part.get("return_specification"):
            return (f"part {pid}: a hosted part carries a return "
                    "specification")
    return None


def _fold(entries):
    """The crossing as its record states it."""
    view = {"crossing_id": None, "prompt": None, "asker": None,
            "determination": None, "threshold": None, "parts": [],
            "response": None, "answer_now": None, "receipts": []}
    parts = {}
    for e in entries:
        p = e["payload"]
        kind = p["kind"]
        view["receipts"].append(
            {"seq": e["seq"], "kind": kind, "hash": e["hash"]})
        if kind == "PROMPT":
            view.update(crossing_id=p["crossing_id"],
                        prompt=p["prompt"], asker=p["asker"])
        elif kind == "DETERMINATION":
            view["determination"] = {
                "determination_sha256": p["determination_sha256"],
                "work_unit": p["determination"]["work_unit"],
                "seq": e["seq"], "hash": e["hash"]}
        elif kind == "ROUTE":
            view["threshold"] = p["threshold"]
            parts = {x["part_id"]: dict(x, state="directed",
                                        result=None, cite=None)
                     for x in p["parts"]}
        elif kind == "LANE_STATE":
            parts[p["part_id"]]["state"] = p["state"]
        elif kind == "RETURN":
            parts[p["part_id"]].update(
                state="closed", result=p["result"],
                cite={"seq": e["seq"], "hash": e["hash"]})
        elif kind in ("COMPOSED", "ANSWER_NOW"):
            rendering = dict(p["rendering"], seq=e["seq"],
                             hash=e["hash"])
            view["response" if kind == "COMPOSED"
                 else "answer_now"] = rendering
    view["parts"] = list(parts.values())
    closed = sum(x["state"] == "closed" for x in view["parts"])
    addressed = len(view["parts"])
    view["window"] = {
        "addressed": addressed,
        "closed": closed,
        "integrity_percent":
            closed * 100 // addressed if addressed else 0,
        "threshold": view["threshold"],
        "threshold_reached":
            addressed > 0 and closed >= view["threshold"],
        "outstanding": [x["part_id"] for x in view["parts"]
                        if x["state"] != "closed"] if addressed
        else ["assessment determination"],
        "complete": addressed > 0 and closed == addressed}
    return view


def _rendering(view):
    """The recombination of what the record holds: each segment cited,
    each outstanding part named absent."""
    window = view["window"]
    return {
        "complete": window["complete"],
        "integrity_percent": window["integrity_percent"],
        "segments": [{"part_id": x["part_id"], "text": x["result"],
                      "cite": x["cite"]}
                     for x in view["parts"] if x["state"] == "closed"],
        "absent": window["outstanding"]}


class Crossings:
    def __init__(self, directory):
        self.directory = directory

    def _path(self, name):
        base = os.path.realpath(self.directory)
        path = os.path.normpath(os.path.join(base, name))
        if not path.startswith(base + os.sep):
            raise ValueError("a crossing path stays in its directory")
        return path

    def _chain(self, crossing_id):
        return SegmentChain(self._path(crossing_id + ".jsonl"))

    @contextlib.contextmanager
    def _held(self, crossing_id):
        """Hold one crossing's chain across a read and its appends;
        the face and the CLI are separate processes."""
        with open(self._path(crossing_id + ".lock"), "a") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            yield self._chain(crossing_id)

    def _missing(self, crossing_id):
        if (not isinstance(crossing_id, str)
                or not ID_RE.fullmatch(crossing_id)
                or not os.path.exists(self._chain(crossing_id).path)):
            return {"ok": False, "failed_predicate":
                    "a crossing record stands under this id"}
        return None

    def _read(self, chain):
        if chain.replay()["verdict"] != "MATCH":
            return {"ok": False, "failed_predicate":
                    "the crossing record replays MATCH"}
        view = _fold(chain._read_all())
        # composed by whichever act or read first finds every part
        # closed, so an interrupted return cannot strand the cycle
        if view["window"]["complete"] and not view["response"]:
            chain.append({"kind": "COMPOSED", "at": _now(),
                          "rendering": _rendering(view)})
            view = _fold(chain._read_all())
        return dict(view, ok=True)

    def _refuse(self, chain, act, predicate, request):
        entry = chain.append({
            "kind": "REFUSED", "at": _now(), "act": act,
            "failed_predicate": predicate, "request": request})
        return {"ok": False, "failed_predicate": predicate,
                "refusal_receipt": {"seq": entry["seq"],
                                    "hash": entry["hash"]}}

    def enter(self, asker, prompt):
        if len(prompt) + len(str(asker)) > MAX_PROMPT_CHARS:
            return {"ok": False, "failed_predicate":
                    f"the prompt and asker fit within "
                    f"{MAX_PROMPT_CHARS} characters"}
        os.makedirs(self.directory, exist_ok=True)
        crossing_id = "x-" + os.urandom(16).hex()
        with self._held(crossing_id) as chain:
            chain.append({
                "kind": "PROMPT", "at": _now(),
                "crossing_id": crossing_id, "asker": asker,
                "prompt": prompt, "prompt_sha256": _sha(prompt),
                "authority_effect": "NONE"})
            return self._read(chain)

    def view(self, crossing_id):
        missing = self._missing(crossing_id)
        if missing:
            return missing
        with self._held(crossing_id) as chain:
            return self._read(chain)

    def determine(self, crossing_id, det, threshold=None):
        missing = self._missing(crossing_id)
        if missing:
            return missing
        with self._held(crossing_id) as chain:
            view = self._read(chain)
            if not view["ok"]:
                return view
            defect = determination_defect(det)
            if view["parts"]:
                defect = "a crossing runs under one determination"
            elif not defect:
                if threshold is None:
                    threshold = len(det["parts"])
                if not 1 <= threshold <= len(det["parts"]):
                    defect = "the threshold lies within the parts"
            if defect:
                return self._refuse(chain, "determine", defect, det)
            chain.append({
                "kind": "DETERMINATION", "at": _now(),
                "schema": "WORK-ASSESSMENT-001",
                "checked": "three form rules; published schema "
                           "not applied",
                "determination": det,
                "determination_sha256": _sha(det)})
            chain.append({
                "kind": "ROUTE", "at": _now(), "threshold": threshold,
                "parts": [dict(
                    part, carrier="HOSTED_LANE"
                    if part["carrier_class"] == HOSTED_CLASS
                    else "LOCAL_LAYER") for part in det["parts"]]})
            return self._read(chain)

    def _part_act(self, crossing_id, part_id, act, request, step):
        missing = self._missing(crossing_id)
        if missing:
            return missing
        with self._held(crossing_id) as chain:
            view = self._read(chain)
            if not view["ok"]:
                return view
            part = next((x for x in view["parts"]
                         if x["part_id"] == part_id), None)
            if part is None:
                return self._refuse(
                    chain, act, "the part is routed under an "
                    "assessment determination", request)
            defect, payload = step(part)
            if defect:
                return self._refuse(chain, act, defect, request)
            chain.append(dict(payload, at=_now(), part_id=part_id))
            return self._read(chain)

    def mark(self, crossing_id, part_id, state):
        def step(part):
            if (state not in ("received", "working")
                    or STATES.index(state)
                    <= STATES.index(part["state"])):
                return "a lane state only moves forward", None
            return None, {"kind": "LANE_STATE", "state": state}
        return self._part_act(crossing_id, part_id, "mark",
                              {"part_id": part_id, "state": state}, step)

    def receive(self, crossing_id, part_id, result, cost_usd=None):
        def step(part):
            if part["state"] == "closed":
                return "a part returns once", None
            if not isinstance(result, str) or not result.strip():
                return "a returned result is non-empty text", None
            payload = {"kind": "RETURN", "result": result,
                       "carrier_class": part["carrier_class"]}
            if part["carrier_class"] == HOSTED_CLASS:
                bound = part["budget_bound"]["maximum_compute_cost_usd"]
                if not _is_amount(cost_usd) or cost_usd > bound:
                    return ("the hosted cost is stated and within the "
                            "budget bound"), None
                payload["cost_usd"] = cost_usd
            return None, payload
        return self._part_act(
            crossing_id, part_id, "return",
            {"part_id": part_id, "result": result,
             "cost_usd": str(cost_usd)}, step)

    def answer_now(self, crossing_id):
        missing = self._missing(crossing_id)
        if missing:
            return missing
        with self._held(crossing_id) as chain:
            view = self._read(chain)
            if not view["ok"] or view["window"]["complete"]:
                return view
            chain.append({"kind": "ANSWER_NOW", "at": _now(),
                          "rendering": _rendering(view)})
            return self._read(chain)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    crossings = Crossings(argv[0])
    cmd, crossing_id, rest = argv[1], argv[2], argv[3:]
    if cmd == "view" and not rest:
        out = crossings.view(crossing_id)
    elif cmd == "determine" and len(rest) in (1, 2):
        with open(rest[0], encoding="utf-8") as fh:
            det = json.load(fh)
        out = crossings.determine(
            crossing_id, det,
            int(rest[1]) if len(rest) == 2 else None)
    elif cmd == "mark" and len(rest) == 2:
        out = crossings.mark(crossing_id, *rest)
    elif cmd == "return" and len(rest) in (2, 3):
        with open(rest[1], encoding="utf-8") as fh:
            result = fh.read()
        out = crossings.receive(
            crossing_id, rest[0], result,
            float(rest[2]) if len(rest) == 3 else None)
    else:
        print(__doc__)
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
