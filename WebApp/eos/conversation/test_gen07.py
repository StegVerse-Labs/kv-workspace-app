#!/usr/bin/env python3
"""GEN 07 unit tests — the guard-echo vacuity class (BUILD-Q-01).

Fixtures are extracted verbatim from the sealed/live segment files —
no transcribed candidates. Run against GEN 06 eos.py these tests FAIL
(echo_check does not exist; the echo was admitted). Against GEN 07
they must all pass.
"""
import json, sys
sys.path.insert(0, "/home/hatch/workspace/eos-conversation")
import eos

SEG = "/home/hatch/workspace/eos-conversation/segments/"

def turn(fname, seq):
    for ln in open(SEG + fname):
        r = json.loads(ln)
        if r.get("kind") == "TURN" and r["seq"] == seq:
            return r
    raise KeyError((fname, seq))

def subject_of(rec):
    b = rec.get("projection", {}).get("basis", {})
    if b.get("subject"):
        return b["subject"]
    t = rec["input"]["text"]
    return t.split("Analyze:", 1)[1].strip() if "Analyze:" in t else t

ENTRIES = {**eos.STARTERS, **eos.PRODUCTS}
EXCERPTS = ([f"{k}: {v}" for k, v in eos.STARTERS.items()]
            + [f"{k}: {v}" for k, v in eos.PRODUCTS.items()])
def ground(subject):
    return " | ".join(EXCERPTS) + " " + subject

fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)

# 1. The GEN 06 guard-echo (admitted live, eos-gen06 seq 2) must be
#    flagged as echo by the GEN 07 predicate.
r = turn("eos-gen06-20261115.jsonl", 2)
echo_cand, echo_subj = r["answer"]["text"], subject_of(r)
reason = eos.echo_check(echo_cand, echo_subj, ENTRIES)
check("gen06 echo flagged", reason is not None, f"echo_check returned {reason!r} for {echo_cand!r}")

# 2. The GEN 05 recombination (gen05b seq 3) must still be caught by
#    subject binding (GEN 06 regression).
r = turn("eos-gen05b-20261115.jsonl", 3)
unbound = eos.subject_binding_check(r["answer"]["text"], subject_of(r), ENTRIES)
check("gen05b recombination still unbound", len(unbound) > 0, f"unbound={unbound}")

# 3. The GEN 06 comparative control (admitted clean, attempt 1) must
#    pass every guard under GEN 07.
r = turn("eos-gen06-20261115.jsonl", 3)
cand, subj = r["answer"]["text"], subject_of(r)
check("comparative not echo", eos.echo_check(cand, subj, ENTRIES) is None)
check("comparative grounded", eos.grounding_check(cand, ground(subj)) == [])
check("comparative substantive", eos.substance_check(cand, ground(subj)))
check("comparative bound", eos.subject_binding_check(cand, subj, ENTRIES) == {})

# 4. A faithful LLC analysis (gen02 seq 7 — record-true, says what the
#    record supports and no more) must not be flagged as echo.
r = turn("eos-gen02-20261115.jsonl", 7)
cand, subj = r["answer"]["text"], subject_of(r)
check("faithful LLC answer not echo", eos.echo_check(cand, subj, ENTRIES) is None,
      f"got {eos.echo_check(cand, subj, ENTRIES)!r} for {cand!r}")

# 5. A faithful silence statement about the LLC (record gives no
#    founding date) must not be flagged as echo.
silence = ("The filed record does not state when StegVerse LLC was "
           "founded. It records StegVerse LLC as registered in Texas "
           "and as the designated contracting entity, and it attaches "
           "2026-11-14 to the PAT-003 filing, not to the LLC.")
check("faithful silence not echo",
      eos.echo_check(silence, echo_subj, ENTRIES) is None,
      f"got {eos.echo_check(silence, echo_subj, ENTRIES)!r}")

# 6. GEN 05 vacuity regression: 'Yes, Yes.' still fails substance.
r = turn("eos-gen05-20261115.jsonl", 5)
check("'Yes, Yes.' still insubstantial",
      not eos.substance_check(r["answer"]["text"], ground(subject_of(r))))

# 7. Apparatus phrases alone trip the predicate even with subject
#    tokens present (the seat cannot launder an echo by naming the
#    subject).
laundered = ("Regarding StegVerse LLC: the draft does not contain "
             "checkable tokens that appear in the filed record, and "
             "StegVerse LLC is registered in Texas.")
check("laundered echo still flagged",
      eos.echo_check(laundered, echo_subj, ENTRIES) is not None)

print()
print("FAILURES:", fails if fails else "none")
sys.exit(1 if fails else 0)
