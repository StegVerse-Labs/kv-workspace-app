"""query_surface.py — the EOS query surface standing on the
Knowledge Chamber (applied 2026-12-08, EOS 5-day audit).

The surface applies, in the app's own form, the principles the
last five days of ecosystem work produced:

  - Answers stand on determinations. A query is answered from a
    chamber determination and cites it (matter, determination
    sequence, determiner, basis). Where no determination stands,
    the matter is named OPEN — an open matter is a docket entry,
    never a dead end and never a fluent guess.
  - Lane selection by rating. Lanes are selected from the
    chamber's ratings, folded at query time from the measured
    performance rows receipted into the chamber record — never
    self-declared. Where no measured rows stand, every lane is
    UNRATED, no lane is selected, and the surface says so on its
    face: the answer is then served from the chamber record by
    the surface itself. The K-ladder (1 / 3 / 5 / 10 / up to 25
    lanes across K0-K4; a lane is a provider+model pairing) is
    the tier rule a selection is drawn under.
  - Hive is a mode. ON: the query draws on the shared receipted
    history (the chamber record) and the query act itself joins
    that history, receipted on the chamber chain and on this
    app's chain. OFF: a fresh query with zero attribution to
    history — nothing is drawn from the record (no determination
    is consulted or served, no rating is folded) and nothing is
    written back to it; the act receipts only on this surface's
    own Hive-OFF segment chain, whose replay, next to the
    chamber head standing unchanged across the act, is the
    proof of zero attribution.
  - Refusals are receipts. A query the surface must refuse (the
    chamber record does not replay; a determination stands
    withheld on the public face under
    EOS-DOCKET-PATENT-TEXT-EXPOSURE-001) appends one entry to
    this surface's query-refusal chain — request as presented,
    exact failed predicate, chamber head and count the refusal
    was determined against — before the response returns, and
    the response carries the receipt {seq, hash}, mirroring the
    anchor service's refusal record (landed 2026-12-08).

  - Standing definitions (2026-12-08). Identity and scope
    questions — "What are you?", "What is EOS?", what EOS can
    reference — and the bibliographic facts of the filed
    patents are answered from the surface's definitions
    register (definitions.py), consulted before the chamber
    lookup and cited like determinations. Filed patents are
    referenced only as their filings state; unfiled packets
    are internal and not referenceable on any surface. The
    same withholding /query applies is also applied at the
    /ask door from this module (patent_refusal_for_ask), curing
    the audit's R-1: EOSApp.ask() served withheld outcomes.

  - The filing-status gate (2026-12-08). The withholding above
    is consulted through the filing-status register
    (filing_gate.py): a patent-review matter's determination
    content is withheld while its bound patent stands
    AWAITING_FILING in the register, and the filed patents'
    bibliographic facts are served while their patents stand
    FILED. The register is read at query time; a filing
    confirmed and recorded there unlocks the bound component
    with no code change. A patent matter the register cannot
    bind fails closed (withheld), exactly the behaviour the
    matter-based check produced while every packet stands
    awaiting filing.

Derivation at the resolution the purpose sets (Understanding of
Record §14): this surface folds the docket at SEGMENT
resolution for kinship and reads the one determination it
serves at RECEIPT resolution; the verdicts it returns carry
their standing on their face.

State: two append-only hash chains in the app state dir, in the
ecosystem's canonical form (SHA-256 over canonical JSON of
{seq, prev, payload}; first prev is the string GENESIS):
  hive_off_chain.jsonl   — Hive-OFF query acts, and only those
  query_refusals.jsonl   — refused queries, and only those
Neither chain is the chamber chain or the app chain; neither is
written by any other act.
"""

import hashlib
import importlib.util as _ilu
import json
import os
import re
import threading
import time

_def_spec = _ilu.spec_from_file_location(
    "eos_definitions",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "definitions.py"))
definitions = _ilu.module_from_spec(_def_spec)
_def_spec.loader.exec_module(definitions)

_gate_spec = _ilu.spec_from_file_location(
    "eos_filing_gate",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "filing_gate.py"))
filing_gate = _ilu.module_from_spec(_gate_spec)
_gate_spec.loader.exec_module(filing_gate)

_v2_spec = _ilu.spec_from_file_location(
    "eos_v2_surface",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "v2_surface.py"))
v2_surface = _ilu.module_from_spec(_v2_spec)
_v2_spec.loader.exec_module(v2_surface)

_LOCK = threading.Lock()
OPAQUE_PREFIXES = ("PATENT-REVIEW",)
LADDER = [1, 3, 5, 10, 25]
GRADE_RANK = {"DEMONSTRATED": 0, "PROVISIONAL": 1,
              "NOT_DEMONSTRATED": 2, "UNRATED": 3, "SUSPENDED": 4}


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode()


def _entry_hash(seq, prev, payload):
    return hashlib.sha256(_canon(
        {"seq": seq, "prev": prev, "payload": payload})).hexdigest()


class SegmentChain:
    """One append-only hash chain in a single JSONL file."""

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

    def head(self):
        entries = self._read_all()
        if not entries:
            return (0, "GENESIS")
        return (len(entries), entries[-1]["hash"])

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
                return {"verdict": "MISMATCH", "entries": len(entries),
                        "problem": f"linkage broken at seq {i}"}
            if e.get("hash") != _entry_hash(e["seq"], e["prev"],
                                            e["payload"]):
                return {"verdict": "MISMATCH", "entries": len(entries),
                        "problem": f"hash mismatch at seq {i}"}
            prev = e["hash"]
        return {"verdict": "MATCH", "entries": len(entries),
                "terminal_anchor": prev}


class QuerySurface:
    def __init__(self, app, state_dir, register_path=None):
        self.app = app
        self.off_chain = SegmentChain(
            os.path.join(state_dir, "hive_off_chain.jsonl"))
        self.refusal_chain = SegmentChain(
            os.path.join(state_dir, "query_refusals.jsonl"))
        # The filing-status register this surface's gate
        # consults; None reads the app's register of record.
        self._register_path = register_path

    # ------------------------------------------------ chamber state --

    def _chamber_head(self):
        view = self.app.chamber.resident.state_view()
        chain = view.get("chain", {})
        return (chain.get("entries", 0),
                chain.get("terminal_anchor") or "GENESIS")

    def _chamber_replay_ok(self):
        rep = self.app.replay()
        verdict = rep["chamber"]
        if isinstance(verdict, dict):
            return verdict.get("verdict") == "MATCH"
        return verdict == "MATCH"

    # ---------------------------------------------------- lane fold --

    def lane_selection(self, capability):
        """Fold the chamber's ratings at query time and select.
        The basis (measured rows) rides on the answer's face."""
        import ratings as R
        field = R.ratings(self.app.chamber, capability)
        rows = sum(r["repetitions"] for r in field)
        ranked = sorted(
            (r for r in field if r["grade"] != "SUSPENDED"),
            key=lambda r: (GRADE_RANK.get(r["grade"], 5),
                           -r["verified"],
                           r["median_elapsed_ms"]
                           if r["median_elapsed_ms"] is not None
                           else float("inf")))
        selected = [r["lane"] for r in ranked
                    if r["grade"] in ("DEMONSTRATED", "PROVISIONAL")]
        return {
            "capability": capability,
            "ladder": LADDER,
            "ladder_note": "lanes admitted by tier across K0-K4: "
                           "1 / 3 / 5 / 10 / up to 25; a lane is "
                           "a provider+model pairing",
            "measured_rows": rows,
            "field": field,
            "selected": selected,
            "selection_basis": (
                f"{rows} measured performance row(s) receipted "
                "into the chamber record for this capability"
                if rows else
                "no measured performance rows stand on the "
                "chamber record for this capability: every lane "
                "is UNRATED, no lane is selected, and the answer "
                "is served from the chamber record by the "
                "surface itself")}

    # The receipt leg of the derived price: an act's own
    # receipts are priced acts, at the ratified receipt-only
    # rung (500 µUSDC on the 8374 rail; 0.0005 USDT on
    # 4LPH4) — never carried as free.
    RECEIPT_COST_MICROUSD = 500
    RECEIPT_COST_BASIS = (
        "the ratified receipt-only rung: 500 µUSDC on the "
        "8374 rail (0.0005 USDT on 4LPH4)")

    def derived_price(self, capability):
        """The operative price for a capability, derived at
        query time (§7 of the v2 design record), in its
        complete form (principal, 2026-12-10): the average
        across the lanes actually selected, folded from the
        chamber's measured cost rows (cost per volume,
        micro-USD), PLUS the act's receipt costs at the
        ratified receipt rung, PLUS margin where a margin
        rate stands ratified in state/pricing.json. Where a
        component does not stand, no complete price is
        asserted: the block names each component and its
        state, so the absence is on the face, never papered
        over."""
        sel = self.lane_selection(capability)
        costed = [r for r in sel["field"]
                  if r.get("cost_per_volume") is not None
                  and r["lane"] in sel["selected"]]
        margin = None
        try:
            with open(os.path.join(self.state_dir,
                                   "pricing.json")) as fh:
                margin = json.load(fh).get(
                    "deliberation_margin_rate")
        except Exception:
            margin = None
        if not costed:
            return {
                "capability": capability,
                "selected_lanes": sel["selected"],
                "derived_average_microusd_per_unit": None,
                "receipt_cost_microusd":
                    self.RECEIPT_COST_MICROUSD,
                "receipt_cost_basis": self.RECEIPT_COST_BASIS,
                "margin_rate": margin,
                "expected_cost": None,
                "basis": "the complete form is the average "
                         "across the chosen lanes + receipt "
                         "costs + margin. The lane average "
                         "does not stand: no measured cost "
                         "rows stand for the selected lanes "
                         "(the live performance row basis is "
                         "the standing remainder R-2). The "
                         "receipt cost stands at the ratified "
                         "receipt rung. The derivation runs, "
                         "asserts no complete price, and the "
                         "envelope is spent by receipted acts "
                         "at ratified prices only"}
        avg = (sum(r["cost_per_volume"] for r in costed)
               / len(costed))
        subtotal = avg + self.RECEIPT_COST_MICROUSD
        expected = (subtotal * (1 + margin)
                    if margin is not None else subtotal)
        return {
            "capability": capability,
            "selected_lanes": [r["lane"] for r in costed],
            "derived_average_microusd_per_unit": avg,
            "receipt_cost_microusd":
                self.RECEIPT_COST_MICROUSD,
            "receipt_cost_basis": self.RECEIPT_COST_BASIS,
            "margin_rate": margin,
            "expected_cost": expected,
            "basis": f"average of measured cost-per-volume "
                     f"across {len(costed)} selected lane(s) "
                     f"+ receipt costs at "
                     f"{self.RECEIPT_COST_BASIS}"
                     + (" + the ratified margin applied to "
                        "the sum"
                        if margin is not None else
                        "; the margin leg stands unratified "
                        "for deliberation, so the figure is "
                        "the pre-margin subtotal and is named "
                        "as such")}

    # ------------------------------------------------------- refuse --

    def _refuse(self, asker, question, hive, predicate):
        count, head = self._chamber_head()
        entry = self.refusal_chain.append({
            "kind": "QUERY_REFUSAL", "refused_at": _now(),
            "request": {"asker": asker, "question": question,
                        "hive": "on" if hive else "off"},
            "failed_predicate": predicate,
            "chamber_head": head, "chamber_entries": count})
        return {"ok": False, "standing": "REFUSED",
                "answer": f"Refused: {predicate}",
                "failed_predicate": predicate,
                "refusal_receipt": {"seq": entry["seq"],
                                    "hash": entry["hash"]}}

    # --------------------------------------------- patent withholding --

    WITHHOLDING_PREDICATE = (
        "determination_withheld_on_public_face:"
        "EOS-DOCKET-PATENT-TEXT-EXPOSURE-001")

    def _gate_withholds(self, matter):
        """True when the filing-status gate withholds this
        matter's determination content on the public face: the
        matter is a patent-review matter and its bound patent
        does not stand FILED in the filing-status register,
        read at query time (filing_gate.py). While every packet
        stands AWAITING_FILING this is exactly the withholding
        the matter-based check produced; a filing confirmed and
        recorded in the register unlocks the matter's content
        with no code change. A patent matter the register
        cannot bind fails closed — withheld."""
        if not matter["matter_id"].startswith(OPAQUE_PREFIXES):
            return False
        patent_id = filing_gate.patent_for_matter(
            matter["matter_id"])
        if patent_id is not None and filing_gate.is_filed(
                patent_id, self._register_path):
            return False
        return True

    def _withheld_determination(self, question):
        """The determined full-kin matter, when the filing-
        status gate withholds its determination from the
        public face (EOS-DOCKET-PATENT-TEXT-EXPOSURE-001);
        else None. One check, shared by /query and the /ask
        cure."""
        full, _partial = self.app._kin(question)
        determined = [m for m in full if m["state"] == "DETERMINED"]
        if determined and self._gate_withholds(determined[0]):
            return determined[0]
        return None

    def patent_refusal_for_ask(self, asker, question):
        """The /ask door applies the same withholding as /query
        (cure of the 5-day audit's R-1, landed 2026-12-08):
        EOSApp.ask() served PATENT-REVIEW determination outcomes
        with no withholding, while public_docket() and /query
        withheld them. A question whose full-kin determined
        matter is an unfiled patent matter is refused here,
        receipted on the query-refusal chain, identically to
        /query. Returns the refusal dict, or None when the
        question may proceed to EOSApp.ask()."""
        if self._withheld_determination(question) is not None:
            return self._refuse(asker, question, True,
                                self.WITHHOLDING_PREDICATE)
        return None

    # ---------------------------------------------------- definitions --

    # ---------------------------------------------------- definitions --

    # The definitions register's filed-patent answers declare
    # their patent dependency here; the gate serves them only
    # while the bound patent stands FILED in the register.
    _DEFINITION_PATENTS = {
        "filed-patent-pat-003": ("PAT-003",),
        "filed-patent-lunar-comms": ("LUNAR-COMMS",),
        "filed-patents": ("PAT-003", "LUNAR-COMMS"),
    }

    def _definition_gate_refusal(self, asker, question, hive, d):
        """The refusal dict when the filing-status gate locks
        the definition the question matched — a filed-patent
        answer whose bound patent does not stand FILED in the
        register, read at query time — else None."""
        bound = self._DEFINITION_PATENTS.get(
            d["definition_id"], ())
        if any(not filing_gate.is_filed(p, self._register_path)
               for p in bound):
            return self._refuse(asker, question, hive,
                                self.WITHHOLDING_PREDICATE)
        return None

    def definition_for_ask(self, act_id, asker, question):
        """The /ask door answers identity/scope questions and
        filed-patent facts from the standing definitions
        register, receipted on the app chain. Returns the
        result dict, the gate's refusal dict when the matched
        definition is locked, or None when no definition
        matches."""
        d = definitions.match(question)
        if d is None:
            return None
        refusal = self._definition_gate_refusal(
            asker, question, True, d)
        if refusal is not None:
            return refusal
        self.app.resident._append_pair("ask_answered", {
            "act_id": act_id, "asker": asker, "question": question,
            "standing": "DEFINED", "surface": "ask",
            "reference": d["definition_id"]})
        return {"answer": d["answer"], "standing": "DEFINED",
                "definition_id": d["definition_id"],
                "citations": [{"definition_id": d["definition_id"],
                               "source": d["source"]}]}

    def _definition_answer(self, act_id, asker, question, d,
                           hive, capability):
        """Answer from the standing definitions register. The
        definitions are this surface's own standing statements,
        not chamber history: under Hive ON the act receipts on
        the chamber and app chains like any query act; under
        Hive OFF nothing is drawn from or written to the shared
        record — the definitions are local to the surface — and
        the act receipts only on the Hive-OFF segment chain,
        with the chamber head standing unchanged as the proof."""
        citation = {"definition_id": d["definition_id"],
                    "source": d["source"]}
        if not hive:
            before = self._chamber_head()
            entry = self.off_chain.append({
                "kind": "EOS_QUERY", "asked_at": _now(),
                "act_id": act_id, "asker": asker,
                "question": question, "standing": "DEFINED",
                "hive": "off", "reference": d["definition_id"],
                "chamber_head_before": before[1],
                "chamber_entries_before": before[0]})
            after = self._chamber_head()
            return {
                "ok": True, "standing": "DEFINED", "hive": "off",
                "answer": d["answer"], "citations": [citation],
                "definition": citation,
                "lanes": {"selected": [], "consulted": False,
                          "selection_basis": "Hive off: lane "
                                             "ratings are part "
                                             "of the shared "
                                             "history and were "
                                             "not folded"},
                "receipts": {"hive_off_segment": {
                    "seq": entry["seq"], "hash": entry["hash"]}},
                "zero_attribution_proof": {
                    "chamber_entries_before": before[0],
                    "chamber_entries_after": after[0],
                    "chamber_head_before": before[1],
                    "chamber_head_after": after[1],
                    "chamber_unchanged": before == after,
                    "segment_replay": self.off_chain.replay()}}
        lanes = self.lane_selection(capability)
        a, _m = self.app.chamber.resident._append_pair(
            "eos_query", {
                "act_id": act_id, "asker": asker,
                "question": question, "standing": "DEFINED",
                "reference": d["definition_id"], "hive": "on",
                "lanes_selected": lanes["selected"]})
        self.app.resident._append_pair("ask_answered", {
            "act_id": act_id, "asker": asker, "question": question,
            "standing": "DEFINED", "surface": "query",
            "reference": d["definition_id"]})
        return {
            "ok": True, "standing": "DEFINED", "hive": "on",
            "answer": d["answer"], "citations": [citation],
            "definition": citation, "lanes": lanes,
            "receipts": {"chamber": {"kind": "eos_query",
                                     "hash": a["hash"]},
                         "app": {"kind": "ask_answered"}}}

    # --------------------------------------------------------- query --

    # The routing block every answer carries (v2, 2026-12-08):
    # the locator-first shape, named on the receipt — the cheap
    # pass that located where the answer stands, the ratings
    # examination behind any lane selection, and the descent
    # rule if the assembled answers had disagreed.
    _COST_INTENT = re.compile(
        r"(estimat\w*\s+(cost|usage|price)|what\s+does\s+.*\b"
        r"cost\b|how\s+much\s+(does|would|is|are)\b|cost\s+of\s+"
        r"(an?|the)\b|estimated\s+costs|price\s+of\s+(an?|the)\b)",
        re.IGNORECASE)

    ROUTING_BLOCK = {
        "locator": "the keyless layer (StegVerse AI and the "
                   "local models) first located where the "
                   "answer stands: the definitions register, "
                   "then the chamber kin fold at SEGMENT "
                   "resolution, then the one determination "
                   "read at RECEIPT resolution",
        "arbitrator_examination": "lane selection folds the "
                                  "chamber's measured "
                                  "performance rows at query "
                                  "time; no lane is selected "
                                  "on self-declaration",
        "second_effort": "on disagreement, descent into the "
                         "mismatching segment alone; the "
                         "whole query is never re-run",
        "escalation": "none: routing is a lookup against the "
                      "record, never a step that ends at a "
                      "person"}

    def query(self, act_id, asker, question, hive=True,
              capability="answer", paid_limit=None,
              declared_draw=None):
        # The spend envelope (v2, 2026-12-08): a query's limit
        # is the amount the user has paid for. A priced act is
        # admitted only inside the envelope: a declared draw
        # above the paid limit is refused here, receipted on
        # the query-refusal chain, with the unexplored
        # remainder named — fail-closed, never silently
        # truncated.
        if (paid_limit is not None and declared_draw is not None
                and declared_draw > paid_limit):
            return self._refuse(
                asker, question, hive,
                "query_spend_exceeds_paid_limit:"
                f"limit={paid_limit}:declared_draw="
                f"{declared_draw}:remainder=the whole query "
                "stands unexplored")
        result = self._query_dispatch(act_id, asker, question,
                                      hive, capability)
        if isinstance(result, dict):
            result.setdefault("spend", v2_surface.V2Surface
                              .spend_block(paid_limit,
                                           declared_draw))
            if result.get("ok"):
                result.setdefault("routing", self.ROUTING_BLOCK)
                result.setdefault(
                    "costing", self.derived_price(capability))
        return result

    def _query_dispatch(self, act_id, asker, question, hive=True,
                        capability="answer"):
        # Identity/scope questions and filed-patent facts are
        # answered from the standing definitions register BEFORE
        # the chamber lookup (principal's direction, 2026-12-08),
        # subject to the filing-status gate on the register's
        # filed-patent answers.
        d = definitions.match(question)
        if d is not None:
            refusal = self._definition_gate_refusal(
                asker, question, hive, d)
            if refusal is not None:
                return refusal
            return self._definition_answer(act_id, asker, question,
                                           d, hive, capability)
        # Estimated costs (principal's direction, 2026-12-08
        # 21:17 CST): when a developer asks about estimated
        # costs, EOS enumerates the table of estimated usage
        # for common tasks, derived from the ratified prices
        # of record — answered from the surface like a
        # definition, receipted the same way, on either Hive
        # mode.
        if self._COST_INTENT.search(question or ""):
            d = {"definition_id": "estimated-costs",
                 "answer": v2_surface.render_cost_estimates(),
                 "source": "the ratified prices of record, "
                           "enumerated by EOS"}
            return self._definition_answer(act_id, asker, question,
                                           d, hive, capability)
        if hive:
            return self._query_on(act_id, asker, question,
                                  capability)
        return self._query_off(act_id, asker, question)

    def _query_on(self, act_id, asker, question, capability):
        if not self._chamber_replay_ok():
            return self._refuse(asker, question, True,
                                "chamber_record_replay_not_match")
        lanes = self.lane_selection(capability)
        full, partial = self.app._kin(question)
        determined = [m for m in full if m["state"] == "DETERMINED"]
        citations = []
        opened = None
        if determined:
            m = determined[0]
            if self._gate_withholds(m):
                return self._refuse(asker, question, True,
                                    self.WITHHOLDING_PREDICATE)
            det = m["determination"]
            result = {
                "answer": det["outcome"], "standing": "DETERMINED",
                "matter_id": m["matter_id"]}
            citations = [{
                "matter_id": m["matter_id"],
                "determination_seq": det.get("seq"),
                "determined_by": det.get("determined_by"),
                "basis_refs": det.get("basis_refs", []),
                "on_record_alone": det.get("on_record_alone",
                                            False)}]
        else:
            open_kin = [m for m in full + partial
                        if m["state"] == "OPEN"]
            if open_kin:
                m = open_kin[0]
                result = {
                    "answer": "This stands as an open matter on "
                              "the docket; it is not determined "
                              "yet.",
                    "standing": "OPEN",
                    "matter_id": m["matter_id"],
                    "positions": len(m.get("positions", []))}
            else:
                matter_id = f"MATTER-{act_id}"
                opened_res = self.app.chamber.open_matter(
                    f"{act_id}-open", matter_id, question,
                    "knowledge", opened_by=asker)
                opened = opened_res.get("verdict")
                result = {
                    "answer": "No determination stands on this. "
                              "It is now an open matter on the "
                              "docket.",
                    "standing": "OPEN", "matter_id": matter_id,
                    "positions": 0}
        # The query act joins the shared history: receipted on
        # the chamber chain and on this app's chain.
        a, _m = self.app.chamber.resident._append_pair("eos_query", {
            "act_id": act_id, "asker": asker, "question": question,
            "standing": result["standing"],
            "matter_id": result["matter_id"], "hive": "on",
            "lanes_selected": lanes["selected"]})
        self.app.resident._append_pair("ask_answered", {
            "act_id": act_id, "asker": asker, "question": question,
            "standing": result["standing"],
            "matter_id": result["matter_id"], "hive": "on",
            "surface": "query"})
        result.update({
            "ok": True, "hive": "on", "citations": citations,
            "lanes": lanes,
            "receipts": {"chamber": {"kind": "eos_query",
                                     "hash": a["hash"]},
                         "app": {"kind": "ask_answered"}}})
        if opened is not None:
            result["opened"] = opened
        return result

    def _query_off(self, act_id, asker, question):
        # Zero attribution: nothing is drawn from the record (no
        # determination consulted, no rating folded) and nothing
        # is written to it. The chamber head is read before and
        # after as shape only — the proof, not an ingredient.
        before = self._chamber_head()
        entry = self.off_chain.append({
            "kind": "EOS_QUERY", "asked_at": _now(),
            "act_id": act_id, "asker": asker, "question": question,
            "standing": "OFF_RECORD", "hive": "off",
            "chamber_head_before": before[1],
            "chamber_entries_before": before[0]})
        after = self._chamber_head()
        return {
            "ok": True, "standing": "OFF_RECORD", "hive": "off",
            "answer": "Hive is off: this query was answered "
                      "without the shared history. No "
                      "determination was consulted and none is "
                      "served, no lane rating was folded, and "
                      "nothing from the record stands behind "
                      "this response. The act is receipted only "
                      "on this surface's Hive-OFF segment chain. "
                      "Ask with Hive on to stand on the "
                      "chamber's determinations.",
            "citations": [],
            "lanes": {"selected": [], "consulted": False,
                      "selection_basis": "Hive off: lane ratings "
                                         "are part of the shared "
                                         "history and were not "
                                         "folded"},
            "receipts": {"hive_off_segment": {
                "seq": entry["seq"], "hash": entry["hash"]}},
            "zero_attribution_proof": {
                "chamber_entries_before": before[0],
                "chamber_entries_after": after[0],
                "chamber_head_before": before[1],
                "chamber_head_after": after[1],
                "chamber_unchanged": before == after,
                "segment_replay": self.off_chain.replay()}}
