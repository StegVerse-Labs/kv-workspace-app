#!/usr/bin/env python3
"""records.py — EOS's published-record derivation layer (Leg 9, F13).

EOS's member acts — docket read, vault card, ask — derive from the
filed record, not from a process on any one machine. This module is
the derivation layer the app-repo build carries:

  - SOURCES names the published records EOS derives from. Every
    source is a StegVerse-infrastructure address serving a record
    that stands independent of the coordinator VM (Site dispatcher /
    establishment-loop exports, the chain read door, the chamber
    docket face).
  - A record that carries an anchor-form hash chain (entries of
    {seq, prev, payload} with entry hash = SHA-256 over the
    canonical JSON of that triple) is REPLAYED here, and its head
    is graded VERIFIED only when the fold recomputes MATCH against
    the head the record states for itself.
  - A record that states a head without carrying its chain is
    graded REPORTED — the grade is on the face of every projection
    this module returns, never silently upgraded.
  - Mirror mode: when EOS_RECORDS_DIR names a local directory, the
    same records are read from files of the same names in that
    directory (the demoted-mirror form: a mirror is refreshed from
    the published record by `records.py --sync`, and the face
    renders from the mirror; the published record stays the
    authority).

Member acts served from this layer:
  docket()     — the chamber docket projection (open + determined)
  vault_card() — a member vault's card from the SKAP custody
                 projection (labels and standing; never values)
  ask()        — the context an ask is answered against: the heads
                 of every source, each with its grade, so an answer
                 can cite the record it stands on and name OPEN
                 where no record stands

Stdlib only. Born per act, dies with it; holds nothing between acts.
"""

import hashlib
import json
import os
import sys
import urllib.request

SOURCES = {
    # name -> (url, mirror filename)
    "chain8374_manifest": (
        "https://8374.stegverse.org/chain/manifest.json",
        "chain8374_manifest.json"),
    "chain8374_export": (
        "https://8374.stegverse.org/chain/export.json",
        "chain8374_export.json"),
    "skap_custody": (
        "https://8374.stegverse.org/chain/skap/custody.json",
        "skap_custody.json"),
    "chamber_docket": (
        "https://stegverse.me/node/sandbox/docket?format=json",
        "chamber_docket.json"),
}

MIRROR_DIR = os.environ.get("EOS_RECORDS_DIR")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True).encode()


def entry_hash(entry):
    """Anchor form: SHA-256 over canonical {seq, prev, payload}."""
    return hashlib.sha256(canonical({
        "seq": entry["seq"], "prev": entry["prev"],
        "payload": entry["payload"]})).hexdigest()


def fold(entries):
    """Replay an anchor-form chain. Returns (verdict, head, count).

    verdict is MATCH only if every entry's hash recomputes, every
    prev links to its predecessor, and seq is continuous from the
    genesis the chain itself states."""
    prev = None
    for i, e in enumerate(entries):
        if e.get("seq") != i + 1 and not (i == 0 and "seq" in e):
            return ("MISMATCH", prev, i)
        if i > 0 and e.get("prev") != prev:
            return ("MISMATCH", prev, i)
        h = entry_hash(e)
        if e.get("hash") is not None and e["hash"] != h:
            return ("MISMATCH", prev, i)
        prev = h
    return ("MATCH", prev, len(entries))


def _load(name):
    url, fname = SOURCES[name]
    if MIRROR_DIR:
        with open(os.path.join(MIRROR_DIR, fname), "rb") as f:
            return json.loads(f.read().decode())
    req = urllib.request.Request(url, headers={"User-Agent": "eos-records/1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def chain_head():
    """The chain8374 head as a graded projection: VERIFIED when the
    export carries its chain and the fold matches the manifest's
    stated terminal anchor; REPORTED when only the manifest stands."""
    manifest = _load("chain8374_manifest")
    stated = manifest.get("terminal_anchor") or manifest.get("head")
    out = {"source": "chain8374_manifest", "stated_head": stated,
           "pairs": manifest.get("pairs"),
           "entries": manifest.get("entries"), "grade": "REPORTED"}
    try:
        export = _load("chain8374_export")
        entries = export.get("entries") or export.get("chain") or []
        if entries and all("payload" in e and "prev" in e
                           for e in entries):
            verdict, head, n = fold(entries)
            out.update({"fold": verdict, "fold_head": head,
                        "fold_entries": n})
            if verdict == "MATCH" and head == stated:
                out["grade"] = "VERIFIED"
    except Exception as e:  # export unavailable: manifest grade stands
        out["export_error"] = str(e)
    return out


def docket():
    """Chamber docket read: open and determined matters as the
    docket face publishes them, with the source's grade stated."""
    d = _load("chamber_docket")
    matters = d.get("matters") or d.get("docket") or []
    return {"source": "chamber_docket", "grade": "REPORTED",
            "open": [m for m in matters
                     if (m.get("state") or "").upper()
                     not in ("DETERMINED", "CLOSED")],
            "determined": [m for m in matters
                           if (m.get("state") or "").upper()
                           in ("DETERMINED", "CLOSED")],
            "count": len(matters)}


def vault_card(vault_id):
    """A vault card from the SKAP custody projection: the vault's
    entries by label and standing. Sealed values are never carried
    in a custody projection and never appear on a card."""
    c = _load("skap_custody")
    entries = c.get("entries") or c.get("custody") or []
    mine = [e for e in entries
            if e.get("vault") == vault_id
            or e.get("id") == vault_id
            or e.get("label") == vault_id]
    return {"source": "skap_custody", "grade": "REPORTED",
            "vault": vault_id,
            "card": [{"label": e.get("label") or e.get("id"),
                      "standing": e.get("status")
                      or e.get("specimen_status"),
                      "deposit_seq": e.get("deposit_seq")}
                     for e in mine]}


def ask():
    """The record an ask stands on: every source head with its
    grade. An answer cites these; where a source cannot be read,
    its entry names OPEN with the failure, never a guess."""
    out = {"heads": {}}
    for name in SOURCES:
        try:
            if name == "chain8374_manifest":
                out["heads"]["chain8374"] = chain_head()
            else:
                d = _load(name)
                out["heads"][name] = {
                    "grade": "REPORTED",
                    "head": d.get("head") or d.get("terminal_anchor"),
                    "count": d.get("count") or d.get("entries")}
        except Exception as e:
            out["heads"][name] = {"grade": "OPEN", "error": str(e)}
    return out


def sync(into):
    """Refresh a mirror directory from the published records.
    Run at install and per act by any holder; the mirror is a
    cache of the record, never its authority."""
    os.makedirs(into, exist_ok=True)
    written = []
    for name, (url, fname) in SOURCES.items():
        req = urllib.request.Request(
            url, headers={"User-Agent": "eos-records/1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        with open(os.path.join(into, fname), "wb") as f:
            f.write(data)
        written.append(fname)
    return written


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--sync":
        print(json.dumps({"synced": sync(sys.argv[2])}, indent=2))
    elif len(sys.argv) == 2 and sys.argv[1] == "ask":
        print(json.dumps(ask(), indent=2))
    else:
        print(__doc__)
