#!/usr/bin/env python3
"""crossing_test.py — the crossing record on test fixtures (no real
assessment determination is represented here)."""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from crossing import Crossings  # noqa: E402

HOSTED = {"part_id": "b", "carrier_class": "HOSTED_LANE_REQUIRED",
          "reason": "fixture reason",
          "budget_bound": {"budget_authorization_ref": "fixture",
                           "maximum_compute_cost_usd": 0.5},
          "return_specification": "text"}
DET = {"work_unit": "fixture",
       "parts": [{"part_id": "a", "carrier_class": "LOCAL_WEIGHT"},
                 HOSTED]}


def main():
    with tempfile.TemporaryDirectory() as d:
        c = Crossings(d)
        v = c.enter("t", "the full prompt — é")
        cid = v["crossing_id"]
        assert v["window"]["outstanding"] == ["assessment determination"]

        # no hosted crossing without a determination
        assert not c.receive(cid, "b", "x", 0.1)["ok"]
        for key in ("reason", "budget_bound", "return_specification"):
            part = {k: val for k, val in HOSTED.items() if k != key}
            r = c.determine(cid, {"work_unit": "f", "parts": [part]})
            assert not r["ok"] and r["refusal_receipt"], key

        v = c.determine(cid, DET, threshold=1)
        assert [p["carrier"] for p in v["parts"]] == [
            "LOCAL_LAYER", "HOSTED_LANE"]
        assert "the full prompt" not in json.dumps(v["parts"],
                                                   ensure_ascii=False)
        assert not c.determine(cid, DET)["ok"]

        assert c.mark(cid, "a", "working")["ok"]
        assert not c.mark(cid, "a", "received")["ok"]
        v = c.receive(cid, "a", "local result")
        w = v["window"]
        assert w["integrity_percent"] == 50 and w["threshold_reached"]
        assert not w["complete"] and v["response"] is None

        v = c.answer_now(cid)
        assert v["answer_now"]["complete"] is False
        assert v["answer_now"]["absent"] == ["b"]
        assert v["answer_now"]["segments"][0]["cite"] == v["parts"][0]["cite"]
        assert not v["window"]["complete"]

        assert not c.receive(cid, "b", "over", 0.6)["ok"]
        assert not c.receive(cid, "b", "unstated")["ok"]
        v = c.receive(cid, "b", "hosted result", 0.5)
        assert v["window"]["integrity_percent"] == 100
        assert [s["text"] for s in v["response"]["segments"]] == [
            "local result", "hosted result"]
        # Answer Now after completion writes nothing
        assert c.answer_now(cid)["receipts"] == v["receipts"]

        # a separate process replays the same view from the record
        out = subprocess.run(
            [sys.executable, os.path.join(HERE, "crossing.py"),
             d, "view", cid], capture_output=True, text=True, check=True)
        assert json.loads(out.stdout) == v

        assert not c.view("../" + cid)["ok"]
        assert not c.view(cid + "\n")["ok"]
        assert not c.enter("a", "p" * 32001)["ok"]

        # an interrupted return still composes at the next read
        cut = os.path.join(d, cid + ".jsonl")
        with open(cut, encoding="utf-8") as fh:
            lines = fh.readlines()
        assert json.loads(lines[-1])["payload"]["kind"] == "COMPOSED"
        with open(cut, "w", encoding="utf-8") as fh:
            fh.writelines(lines[:-1])
        v = c.view(cid)
        assert v["response"]["complete"]
        path = os.path.join(d, cid + ".jsonl")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace("local result", "altered", 1))
        assert not c.view(cid)["ok"]
    print("crossing_test: PASS")


if __name__ == "__main__":
    main()
