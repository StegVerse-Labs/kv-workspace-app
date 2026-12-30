#!/usr/bin/env python3
"""records_test.py — fixture proof for the EOS records layer.

Builds an anchor-form chain in a temp mirror directory, folds it
through records.chain_head() in mirror mode, and asserts:
  1. an untampered chain grades VERIFIED with head == stated head;
  2. a tampered payload breaks the fold (MISMATCH, grade stays
     REPORTED — never upgraded);
  3. docket() partitions open vs determined from the fixture;
  4. vault_card() returns labels/standing and no sealed values.

Run: python3 records_test.py   (stdlib only, no network)
"""

import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def entry(seq, prev, payload):
    h = hashlib.sha256(json.dumps(
        {"seq": seq, "prev": prev, "payload": payload},
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"seq": seq, "prev": prev, "payload": payload, "hash": h}


def main():
    tmp = tempfile.mkdtemp()
    entries, prev = [], None
    for i in range(1, 6):
        e = entry(i, prev, {"act": "FIXTURE-%d" % i})
        entries.append(e)
        prev = e["hash"]
    manifest = {"terminal_anchor": prev, "pairs": 2, "entries": 5}
    with open(os.path.join(tmp, "chain8374_manifest.json"), "w") as f:
        json.dump(manifest, f)
    with open(os.path.join(tmp, "chain8374_export.json"), "w") as f:
        json.dump({"entries": entries}, f)
    with open(os.path.join(tmp, "chamber_docket.json"), "w") as f:
        json.dump({"matters": [
            {"id": "M-1", "state": "OPEN"},
            {"id": "M-2", "state": "DETERMINED"}]}, f)
    with open(os.path.join(tmp, "skap_custody.json"), "w") as f:
        json.dump({"entries": [
            {"id": "SKI-FIXTURE-1", "vault": "SKI-FIXTURE-1",
             "label": "fixture key", "status": "SEALED",
             "deposit_seq": 7}]}, f)

    os.environ["EOS_RECORDS_DIR"] = tmp
    import records

    head = records.chain_head()
    assert head["grade"] == "VERIFIED", head
    assert head["fold"] == "MATCH" and head["fold_entries"] == 5

    entries[2]["payload"] = {"act": "TAMPERED"}
    with open(os.path.join(tmp, "chain8374_export.json"), "w") as f:
        json.dump({"entries": entries}, f)
    head2 = records.chain_head()
    assert head2["fold"] == "MISMATCH" and head2["grade"] == "REPORTED", head2

    d = records.docket()
    assert len(d["open"]) == 1 and len(d["determined"]) == 1, d

    card = records.vault_card("SKI-FIXTURE-1")
    assert card["card"][0]["standing"] == "SEALED", card
    assert "value" not in json.dumps(card).lower().replace(
        "vault", ""), card

    print("records_test: PASS (VERIFIED fold, tamper MISMATCH, "
          "docket partition, vault card)")


if __name__ == "__main__":
    main()
