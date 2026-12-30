#!/usr/bin/env python3
"""EOS conversational proving driver — a conversation as a state-transition segment.

No traditional runtime dependency: the conversation's state is a hash-chained
receipt segment on disk. Every turn is a separate process invocation; the
process dies and the conversation persists in the chain alone. A later process
replays the chain to reconstruct and continue the conversation.

Turn grammar: propose -> project -> evaluate -> admit -> project.
  - FACTUAL route: the filed corpus answers; no evaluator is consulted.
    A factual question with no corpus hit FAILS CLOSED (never improvised,
    never promoted silently to the evaluator).
  - CONVERSATIONAL route: an evaluator (the local StegVerse AI seat) proposes
    a candidate at the crossing; the candidate is admitted only as class
    CONVERSATION, never as RECORD_FACT. Evaluator unreachable -> FAIL_CLOSED.
  - ANALYSIS route (engine GEN 02, ECOCHAT-ANALYSIS-001): entered only by
    explicit promotion (an analyze/analyse prefix). The evaluator reasons
    over a pinned basis (filed record excerpts + chain projection) and the
    result is admitted only as class ANALYSIS — labeled, sourced, not fact.
    Admission guards: grounding (GEN 05, checkable tokens + substance),
    subject binding (GEN 06, value phrases bind to the subject's entries),
    anti-echo (GEN 07, BUILD-Q-01: a candidate that talks about the guard
    instead of the subject is not analysis and is never admitted).
  - COVERAGE + DOCTRINE (GEN 08, BUILD RECORD 08, principal determinations
    2026-11-29): every part of StegVerse carries a corpus context. Exposed
    parts answer in full (starters/products). Parts not exposed answer with
    a LABELED general entry (unexposed): how the part relates to the
    system, nothing of its substance. Capabilities that exist only as
    StegVerse-Labs builds answer in the TRAJECTORY class: coming soon,
    never absent, never with invented specifics. The conversational
    doctrine: never a strict no; answer toward what the ecosystem and the
    Build Lanes can do toward the ask, and how.

Stdlib only. Proving grade: classifier v2 is a small explicit rule set,
documented in classify().
"""
import hashlib, json, os, sys, time, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS_PATH = os.path.join(HERE, "corpus.json")
SEG_DIR = os.path.join(HERE, "segments")
SEAT_URL = "http://127.0.0.1:8791/v1/chat/completions"
SEAT_MODEL = "stegverse-seat"
GRAMMAR = "eos-turn-grammar/v9 (proving)"

def sha(t: str) -> str:
    return hashlib.sha256(t.encode("utf-8")).hexdigest()

def canon(o) -> str:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

CORPUS = json.load(open(CORPUS_PATH))
# Page asset shape: STARTERS keys are the full questions (with "?"), values are
# {capability, text}; PRODUCTS values are {text}. The page renders `.text`.
STARTERS = {k.lower(): v["text"] for k, v in CORPUS["starters"].items()}
PRODUCTS = {k.lower(): v["text"] for k, v in CORPUS["products"].items()}
ALIASES = {k.lower(): v.lower() for k, v in CORPUS["product_aliases"].items()}
UNEXPOSED = {k.lower(): (v["label"] + " " + v["text"])
             for k, v in CORPUS.get("unexposed", {}).items()}
UNEXP_ALIASES = {k.lower(): v.lower()
                 for k, v in CORPUS.get("unexposed_aliases", {}).items()}
TRAJECTORY = {k.lower(): v for k, v in CORPUS.get("trajectory", {}).items()}
TRAJ_ALIASES = {k.lower(): v.lower()
                for k, v in CORPUS.get("trajectory_aliases", {}).items()}

def trajectory_answer(key):
    """The coming-soon form (GEN 08): composed deterministically from the
    trajectory index entry, so it is record-served, never evaluator text."""
    e = TRAJECTORY[key]
    desc = e.get("description") or ""
    mid = f" — {desc}" if desc else ""
    return (f"Coming soon. {e['name']} is a capability in build in "
            f"StegVerse-Labs{mid} It is on a build trajectory and not yet "
            f"a standing product; when it lands, it lands as a filed "
            f"record, and EOS will answer from that record.")

ENTITY_TOKENS = set(PRODUCTS) | set(ALIASES) | {
    "stegverse", "stegos", "eos", "kv", "knowledgevault", "vault", "skap",
    "node", "seat", "llc", "token", "coin", "sdk", "intr", "stegcore",
    "eval", "package", "continuity", "patent", "session",
}
QUESTION_HEADS = ("what", "when", "who", "where", "which", "how many",
                  "how much", "is there", "are there", "do ", "does ", "did ")

def normalize(msg: str) -> str:
    return " ".join(msg.strip().lower().split()).rstrip("?!.").strip()

STOPWORDS = {"what", "is", "the", "a", "an", "does", "do", "did", "how",
             "much", "many", "isnt", "isn't", "are", "was", "were", "can",
             "you", "tell", "me", "about", "please", "whats", "what's",
             "this", "that", "these", "those", "there", "here", "it", "its"}
PRICE_WORDS = {"cost", "price", "charge", "fee"}

def content_tokens(s: str):
    return {t for t in normalize(s).replace("'", "").split()
            if t not in STOPWORDS}

def _key_satisfied(key_tokens, msg_tokens, msg_norm):
    for t in key_tokens:
        if t in msg_tokens:
            continue
        if t == "cost" and (msg_tokens & PRICE_WORDS
                            or "how much" in msg_norm):
            continue
        return False
    return True

def containment_match(msg: str, table: dict, min_tokens=1):
    """Classifier v2 paraphrase matching: a table entry matches when all
    of its content tokens are satisfied by the message. Exactly one match
    wins; zero or several matches return None — ambiguity falls through
    to the factual-miss path and fails closed rather than guessing.
    Entries with fewer than min_tokens content tokens never match here
    (a one-token starter key would match any message on its topic)."""
    mt, mn = content_tokens(msg), normalize(msg)
    hits = [k for k in table
            if len(content_tokens(k)) >= min_tokens
            and _key_satisfied(content_tokens(k), mt, mn)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        # Most-specific wins: a hit whose token set strictly contains
        # every other hit's is the intended entry ("cfp rankings" over
        # "cfp"). Genuinely competing hits (neither contains the other)
        # stay ambiguous and return None.
        sets = {k: content_tokens(k) for k in hits}
        for k in hits:
            if all(sets[k] > sets[o] for o in hits if o != k):
                return k
    return None

def classify(msg: str):
    """Returns (route, corpus_key_or_None). Proving-grade classifier v2.

    v1 adds the ANALYSIS route (ECOCHAT-ANALYSIS-001): promotion to governed
    analysis is explicit only — the message must open with an analyze/analyse
    prefix. Analysis is never entered silently from a factual miss; the
    fail-closed disposition names the promotion as its next attempt, and the
    user performs it by re-asking with the prefix.
    v2 adds paraphrase matching (containment over content tokens) for
    starters and products, under a uniqueness guard: an ambiguous message
    matches nothing and takes the ordinary miss path."""
    m = normalize(msg)
    for pre in ("analyze: ", "analyse: ", "analyze ", "analyse "):
        if m.startswith(pre):
            return ("ANALYSIS", ("analysis", m[len(pre):].strip()))
    starter_key = " ".join(msg.strip().lower().split())  # page-style key, "?" kept
    if starter_key in STARTERS:
        return ("FACTUAL", ("starter", starter_key))
    hit = containment_match(msg, STARTERS, min_tokens=2)
    if hit is not None:
        return ("FACTUAL", ("starter", hit))
    bare = m
    for pre in ("what's the ", "what is the ", "what's ", "what is ", "define "):
        if bare.startswith(pre):
            bare = bare[len(pre):].strip()
            break
    key = ALIASES.get(bare, bare)
    if key in PRODUCTS:
        return ("FACTUAL", ("product", key))
    key_u = UNEXP_ALIASES.get(bare, bare)
    if key_u in UNEXPOSED:
        return ("FACTUAL", ("unexposed", key_u))
    key_t = TRAJ_ALIASES.get(bare, bare)
    if key_t in TRAJECTORY:
        return ("FACTUAL", ("trajectory", key_t))
    # Product paraphrase matching fires only on aboutness forms ("tell me
    # about X", "define X", "what is X"): a wh-attribute question about a
    # product ("when was X founded?") must take the miss path and fail
    # closed, not deflect to the product description.
    if (" about " in f" {m} " or bare != m or m.startswith("define ")):
        hit = containment_match(msg, {a: PRODUCTS[k] for a, k in ALIASES.items()})
        if hit is not None:
            return ("FACTUAL", ("product", ALIASES[hit]))
        hit = containment_match(msg, {a: UNEXPOSED[k] for a, k in UNEXP_ALIASES.items()})
        if hit is not None:
            return ("FACTUAL", ("unexposed", UNEXP_ALIASES[hit]))
        hit = containment_match(msg, {a: (v["name"] + " " + v.get("description", ""))
                                      for a, v in ((al, TRAJECTORY[k]) for al, k in TRAJ_ALIASES.items())})
        if hit is not None:
            return ("FACTUAL", ("trajectory", TRAJ_ALIASES[hit]))
    tokens = set(m.replace("'", "").split())
    if (m + " ").startswith(QUESTION_HEADS) or msg.strip().endswith("?"):
        if tokens & ENTITY_TOKENS:
            return ("FACTUAL", None)  # factual in form, no corpus hit
    return ("CONVERSATIONAL", None)

# ---------------------------------------------------------------- segment --
def seg_path(segment_id: str) -> str:
    return os.path.join(SEG_DIR, segment_id + ".jsonl")

def load_chain(segment_id: str):
    p = seg_path(segment_id)
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

def receipt_hash(rec) -> str:
    body = {k: v for k, v in rec.items() if k != "receipt_hash"}
    return sha(canon(body))

def append_receipt(segment_id: str, rec):
    rec["receipt_hash"] = receipt_hash(rec)
    with open(seg_path(segment_id), "a", encoding="utf-8") as f:
        f.write(canon(rec) + "\n")
    return rec

def open_segment(segment_id: str):
    os.makedirs(SEG_DIR, exist_ok=True)
    if load_chain(segment_id):
        raise SystemExit(f"segment {segment_id} already exists")
    rec = {
        "segment_id": segment_id, "seq": 0, "prev_receipt_hash": "GENESIS",
        "ts": now(), "kind": "SEGMENT_OPEN", "grammar": GRAMMAR,
        "corpus_source_asset": CORPUS["source_asset"],
        "corpus_source_asset_sha256": CORPUS["source_asset_sha256"],
        "authority_effect": "NONE",
    }
    return append_receipt(segment_id, rec)

def segment_closed(chain):
    for rec in chain:
        if rec.get("kind") == "SEGMENT_CLOSE":
            return rec
    return None

def close_segment(segment_id: str):
    """Seal a segment (engine GEN 03): append the SEGMENT_CLOSE receipt,
    which carries the transcript hash and the class tally. The close
    receipt is the segment's last word — later turns are refused at the
    boundary and write nothing, so the seal can never be diluted."""
    chain = load_chain(segment_id)
    if not chain:
        raise SystemExit(f"segment {segment_id} not open")
    ok, msg = verify_chain(chain)
    if not ok:
        raise SystemExit(f"refusing to close a broken chain: {msg}")
    if segment_closed(chain):
        raise SystemExit(f"segment {segment_id} already closed")
    turns = transcript(chain)
    tally = {}
    for t in turns:
        tally[t["class"]] = tally.get(t["class"], 0) + 1
    fc = [r["seq"] for r in chain
          if r.get("kind") == "TURN" and r["disposition"]["result"] == "FAIL_CLOSED"]
    rec = {
        "segment_id": segment_id, "seq": len(chain),
        "prev_receipt_hash": chain[-1]["receipt_hash"], "ts": now(),
        "kind": "SEGMENT_CLOSE", "grammar": GRAMMAR,
        "turns_admitted": len(turns), "class_tally": tally,
        "fail_closed_seqs": fc,
        "transcript_sha256": sha(canon(turns)),
        "authority_effect": "NONE",
    }
    out = append_receipt(segment_id, rec)
    print(canon({"seq": out["seq"], "kind": "SEGMENT_CLOSE",
                 "transcript_sha256": out["transcript_sha256"],
                 "turns_admitted": out["turns_admitted"],
                 "class_tally": out["class_tally"],
                 "receipt_hash": out["receipt_hash"]}))
    return out

def verify_chain(chain):
    prev = "GENESIS"
    for i, rec in enumerate(chain):
        if rec["seq"] != i:
            return (False, f"seq break at {i}")
        if rec["prev_receipt_hash"] != prev:
            return (False, f"prev-hash break at seq {i}")
        if receipt_hash(rec) != rec["receipt_hash"]:
            return (False, f"receipt-hash mismatch at seq {i}")
        prev = rec["receipt_hash"]
    return (True, f"CHAIN VALID ({len(chain)} receipts)")

def transcript(chain):
    turns = []
    for rec in chain:
        if rec.get("kind") == "TURN" and rec["disposition"]["result"] == "ADMITTED":
            turns.append({"seq": rec["seq"], "route": rec["route"],
                          "class": rec["disposition"]["class"],
                          "user": rec["input"]["text"],
                          "answer": rec["answer"]["text"]})
    return turns

# ------------------------------------------------------- grounding guard --
import re as _re

def _checkable_tokens(text: str):
    """Tokens whose truth is checkable against the filed record: numbers
    (prices, dates, counts) anywhere, and capitalized words used
    mid-sentence (proper nouns — sentence-initial capitalization is
    orthography, not a name)."""
    toks = set(_re.findall(r"\$?\d[\d,]*\.?\d*", text))
    for m in _re.finditer(r"[A-Z][a-zA-Z]{2,}", text):
        before = text[:m.start()].rstrip()
        if before and not before.endswith((".", "!", "?", ":", "|")):
            toks.add(m.group(0))
    return toks

def grounding_check(candidate: str, ground_text: str):
    """Returns the sorted list of checkable tokens in the candidate that
    do not appear in the ground text. An empty list means grounded."""
    ground = _checkable_tokens(ground_text) | set(
        _re.findall(r"[A-Z][a-zA-Z]{2,}", ground_text))
    return sorted(t for t in _checkable_tokens(candidate) if t not in ground)

def substance_check(candidate: str, ground_text: str):
    """An admitted analysis must actually engage the record: at least 40
    characters and at least three content tokens shared with the ground
    text. A token-clean but empty answer ('Yes, Yes.') is not analysis —
    the grounding guard alone admitted one in proving (eos-gen05 seq 5),
    and this predicate is the cure."""
    if len(candidate.strip()) < 40:
        return False
    return len(content_tokens(candidate) & content_tokens(ground_text)) >= 3

_MONTHS = ("January|February|March|April|May|June|July|August|"
           "September|October|November|December")

def value_phrases(text: str):
    """Whole value units whose attachment to a subject matters: full
    dates and money amounts. (The token guard sees a date as three
    separate numbers; a date is one value and is checked as one.)"""
    out = set(_re.findall(r"\b\d{4}-\d{2}-\d{2}\b", text))
    out |= set(_re.findall(rf"\b(?:{_MONTHS})\s+\d{{1,2}},?\s+\d{{4}}\b", text))
    out |= set(_re.findall(rf"\b\d{{1,2}}\s+(?:{_MONTHS})\s+\d{{4}}\b", text))
    out |= set(_re.findall(r"\$\d[\d,]*\.?\d*", text))
    return out

def subject_binding_check(candidate: str, subject: str, entries: dict):
    """Subject-bound grounding (GEN 06). A value phrase in the candidate
    is UNBOUND when it appears in the record only under entries that are
    not about the analysis subject — the recombination failure of
    eos-gen05b seq 3, where PAT-003's filing date (2026-11-14) was
    attached to the LLC's founding and every bare token checked out.
    Subject entities are the subject's content tokens that name corpus
    entries; an entry is subject-relevant when its key shares one.
    When no subject entity resolves, binding does not apply (the
    whole-record token guard still does). Returns {phrase: [keys]}."""
    key_tokens = {}
    for k in entries:
        key_tokens[k] = content_tokens(k)
    all_key_tokens = set().union(*key_tokens.values()) if key_tokens else set()
    entities = content_tokens(subject) & (all_key_tokens | ENTITY_TOKENS)
    if not entities:
        return {}
    relevant = {k for k in entries if key_tokens[k] & entities}
    unbound = {}
    for phrase in value_phrases(candidate):
        holders = [k for k, v in entries.items() if phrase in v]
        if holders and not any(k in relevant for k in holders):
            unbound[phrase] = holders
    return unbound

# Apparatus vocabulary: words about the guard and the drafting process
# itself. They never count as engaging the record, and several of them
# are terms of art no faithful answer about a subject would use.
META_TOKENS = {"record", "filed", "draft", "candidate", "analysis",
               "token", "tokens", "checkable", "grounding", "grounded",
               "ungrounded", "answer", "question", "subject", "appear",
               "appears", "contain", "contains"}
APPARATUS_MARKERS = ("checkable", "the draft", "this draft", "my draft",
                     "the candidate", "grounding", "ungrounded")

def echo_check(candidate: str, subject: str, entries: dict):
    """Anti-echo predicate (GEN 07, BUILD-Q-01). The vacuity class that
    survived GEN 05's substance predicate and GEN 06's binding: a
    candidate whose text is about the guard itself — in proving
    (eos-gen06 seq 2) the seat answered the LLC question with the
    guard's own sentence ('The draft does not contain checkable tokens
    that appear in the filed record'), which is token-clean,
    value-free, and says nothing about the subject. Two tests, either
    rejects:
      (1) APPARATUS — the candidate carries the guard's own vocabulary
          as meta-commentary (markers above);
      (2) ANCHORING — when the subject resolves to corpus entries, the
          candidate must engage at least two content tokens of those
          entries (keys or values), apparatus tokens excluded. A
          faithful answer — including a faithful statement that the
          record is silent, which still names what the record does
          say — anchors; an echo cannot.
    Returns a reason string, or None when the candidate is not echo."""
    low = " " + candidate.lower() + " "
    for m in APPARATUS_MARKERS:
        if m in low:
            return f"apparatus marker: {m!r}"
    key_tokens = {}
    for k in entries:
        key_tokens[k] = content_tokens(k)
    all_key_tokens = set().union(*key_tokens.values()) if key_tokens else set()
    entities = content_tokens(subject) & (all_key_tokens | ENTITY_TOKENS)
    if not entities:
        return None
    relevant = {k for k in entries if key_tokens[k] & entities}
    anchor_pool = set()
    for k in relevant:
        anchor_pool |= key_tokens[k] | content_tokens(entries[k])
    anchor_pool -= META_TOKENS
    shared = content_tokens(candidate) & anchor_pool
    if len(shared) < 2:
        return (f"subject anchoring failed: {len(shared)} of the "
                f"subject's record terms engaged")
    return None

# --------------------------------------------------------------- evaluator --
def call_seat(messages, timeout=120, max_tokens=220):
    body = json.dumps({"model": SEAT_MODEL, "messages": messages,
                       "max_tokens": max_tokens, "temperature": 0.6}).encode()
    req = urllib.request.Request(SEAT_URL, data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def standing_from_chain(chain):
    """Recognition (GEN 09): the parts the person already uses or has
    upgraded, derived from the segment's own record at query time — never
    from model memory. A prior user turn contributes a part when it names
    the part (product, unexposed, or trajectory key/alias) together with a
    first-person use or possession marker. Returns display names."""
    markers = ("i use", "i'm using", "i am using", "i have", "i've",
               "i upgraded", "upgraded", "i signed up", "i already",
               "we use", "our ", "my ")
    named = {}
    for k in PRODUCTS: named[k] = k
    for a, k in ALIASES.items(): named[a] = k
    for k in UNEXPOSED: named[k] = k
    for a, k in UNEXP_ALIASES.items(): named[a] = k
    for k in TRAJECTORY: named[k] = TRAJECTORY[k]["name"]
    for a, k in TRAJ_ALIASES.items(): named[a] = TRAJECTORY[k]["name"]
    found = []
    for rec in chain:
        if rec.get("kind") != "TURN":
            continue
        text = " " + normalize(rec.get("input", {}).get("text", "")) + " "
        if not any(m in text for m in markers):
            continue
        for alias, disp in named.items():
            if f" {alias} " in text or text.strip().startswith(alias + " "):
                if disp not in found:
                    found.append(disp)
    return found

# ------------------------------------------------------------------- turn --
def do_turn(segment_id: str, message: str):
    chain = load_chain(segment_id)
    if not chain:
        raise SystemExit(f"segment {segment_id} not open")
    ok, msg = verify_chain(chain)
    if not ok:
        raise SystemExit(f"refusing to extend a broken chain: {msg}")
    if segment_closed(chain):
        raise SystemExit("SEGMENT_CLOSED: the segment is sealed; "
                         "open a new segment to continue")
    route, hit = classify(message)
    seq = len(chain)
    rec = {
        "segment_id": segment_id, "seq": seq,
        "prev_receipt_hash": chain[-1]["receipt_hash"], "ts": now(),
        "kind": "TURN", "input": {"text": message, "sha256": sha(message)},
        "route": route, "evaluator": "NONE",
        "projection": {}, "candidate": None,
        "disposition": {}, "answer": None,
        "expense": {"evaluator_calls": 0, "tokens_in": 0, "tokens_out": 0},
    }
    if route == "FACTUAL" and hit:
        kind, key = hit
        if kind == "starter":
            text = STARTERS[key]
        elif kind == "product":
            text = PRODUCTS[key]
        elif kind == "unexposed":
            text = UNEXPOSED[key]
        else:
            text = trajectory_answer(key)
        rec["projection"] = {"from": f"corpus:{kind}:{key}",
                             "sha256": sha(text)}
        rec["disposition"] = {"result": "ADMITTED",
                              "class": "TRAJECTORY" if kind == "trajectory" else "RECORD_FACT"}
        rec["answer"] = {"text": text, "sha256": sha(text)}
    elif route == "FACTUAL":
        rec["projection"] = {"from": "corpus", "sha256": sha(canon(CORPUS))}
        rec["disposition"] = {
            "result": "FAIL_CLOSED", "class": "NONE",
            "failure_code": "FACTUAL_RECORD_ABSENT",
            "failed_predicate": "the filed record contains the answer",
            "required_evidence_or_repair": "admit the fact to the corpus by a filed record, or promote the question to governed analysis",
            "retry_entrypoint": "next turn, after corpus admission or promotion",
            "owning_goal": "EOS conversational proving",
            "next_attempt": "promotion to governed analysis (not attempted in this proving run)",
        }
    elif route == "ANALYSIS":
        # Governed analysis (ECOCHAT-ANALYSIS-001): the evaluator proposes
        # over an explicit basis — the filed record excerpts and the chain
        # projection — and the result is admitted only as class ANALYSIS.
        # Analysis is labeled, sourced, and never fact.
        subject = hit[1]
        prior = transcript(chain)
        excerpts = ([f"{k}: {v}" for k, v in STARTERS.items()]
                    + [f"{k}: {v}" for k, v in PRODUCTS.items()]
                    + [f"{k}: {v}" for k, v in UNEXPOSED.items()])
        proj_msgs = [{
            "role": "system",
            "content": (
                "You are producing governed ANALYSIS for EOS, the StegVerse "
                "EcOSystem Chat. Analysis is not fact. Reason only over the "
                "filed record excerpts provided below and the conversation "
                "so far. Where the record is silent, say so plainly instead "
                "of filling the gap. Label conclusions as analysis. Be "
                "brief. Filed record excerpts: " + " | ".join(excerpts)
            )}]
        for t in prior[-4:]:
            proj_msgs.append({"role": "user", "content": t["user"]})
            proj_msgs.append({"role": "assistant", "content": t["answer"]})
        proj_msgs.append({"role": "user",
                          "content": f"Analyze: {subject}"})
        rec["projection"] = {
            "from": "filed record excerpts + segment chain",
            "basis": {"corpus_sha256": sha(canon(CORPUS)),
                      "excerpts": len(excerpts), "subject": subject},
            "turns_included": [t["seq"] for t in prior[-4:]],
            "sha256": sha(canon(proj_msgs)),
        }
        rec["evaluator"] = f"seat:{SEAT_MODEL}@127.0.0.1:8791"
        try:
            ground_text = (" | ".join(excerpts) + " " + subject + " "
                           + " ".join(t["user"] + " " + t["answer"]
                                      for t in prior))
            resp = call_seat(proj_msgs, timeout=300)
            cand = resp["choices"][0]["message"]["content"].strip()
            usage = resp.get("usage", {})
            calls = 1
            tin = usage.get("prompt_tokens", 0)
            tout = usage.get("completion_tokens", 0)
            ungrounded = grounding_check(cand, ground_text) if cand else []
            substantive = substance_check(cand, ground_text) if cand else False
            all_entries = {**STARTERS, **PRODUCTS}
            unbound = (subject_binding_check(cand, subject, all_entries)
                       if cand else {})
            echo_r = (echo_check(cand, subject, all_entries)
                      if cand else None)
            grounding = {"attempt_1_ungrounded": ungrounded, "retried": False,
                         "attempt_2_ungrounded": None,
                         "attempt_1_substantive": substantive,
                         "attempt_2_substantive": None,
                         "attempt_1_unbound": unbound,
                         "attempt_2_unbound": None,
                         "attempt_1_echo": echo_r,
                         "attempt_2_echo": None}
            if cand and (ungrounded or not substantive or unbound or echo_r):
                # One grounded retry: name what failed — invented checkable
                # tokens, an answer too thin to be analysis, or both — and
                # require a rewrite over the filed record only. A candidate
                # that still fails is not admitted; the turn fails closed
                # with the candidate preserved as evidence.
                problems = []
                if ungrounded:
                    problems.append("checkable tokens that do not appear "
                                    "in the filed record: "
                                    + ", ".join(ungrounded))
                if not substantive:
                    problems.append("an answer too thin to be analysis — "
                                    "engage the filed record's own terms "
                                    "and say where it is silent")
                for phrase, holders in sorted(unbound.items()):
                    problems.append(
                        f"the value {phrase}, which the record attaches "
                        f"to {' / '.join(holders)} — not to this subject; "
                        "do not reattach a value to a subject the record "
                        "does not attach it to")
                if echo_r:
                    problems.append(
                        "an answer about the checking itself rather "
                        "than about the subject (" + echo_r + ") — write "
                        "about the subject from the filed record; where "
                        "the record is silent, say what it does say and "
                        "name the silence plainly")
                retry_msgs = proj_msgs + [
                    {"role": "assistant", "content": cand},
                    {"role": "user", "content": (
                        "Your draft has " + "; and ".join(problems)
                        + ". Rewrite the analysis using only the filed "
                        "record excerpts; where the record is silent, "
                        "say so instead.")}]
                resp = call_seat(retry_msgs, timeout=300)
                cand = resp["choices"][0]["message"]["content"].strip()
                usage = resp.get("usage", {})
                calls = 2
                tin += usage.get("prompt_tokens", 0)
                tout += usage.get("completion_tokens", 0)
                grounding["retried"] = True
                grounding["attempt_2_ungrounded"] = (
                    grounding_check(cand, ground_text) if cand else [])
                grounding["attempt_2_substantive"] = (
                    substance_check(cand, ground_text) if cand else False)
                grounding["attempt_2_unbound"] = (
                    subject_binding_check(cand, subject, all_entries)
                    if cand else {})
                grounding["attempt_2_echo"] = (
                    echo_check(cand, subject, all_entries)
                    if cand else None)
                ungrounded = grounding["attempt_2_ungrounded"] or []
                substantive = bool(grounding["attempt_2_substantive"])
                unbound = grounding["attempt_2_unbound"] or {}
                echo_r = grounding["attempt_2_echo"]
            rec["projection"]["grounding"] = grounding
            rec["expense"] = {"evaluator_calls": calls,
                              "tokens_in": tin, "tokens_out": tout}
            rec["candidate"] = {"text": cand, "sha256": sha(cand)}
            if cand and not ungrounded and substantive and not unbound and not echo_r:
                rec["disposition"] = {
                    "result": "ADMITTED", "class": "ANALYSIS",
                    "basis": "filed record excerpts + chain projection; "
                             "analysis is not fact",
                    "grounding": ("clean on attempt 1" if not grounding["retried"]
                                  else "clean after grounded retry")}
                rec["answer"] = {"text": cand, "sha256": sha(cand)}
            elif cand:
                fails = []
                if ungrounded:
                    fails.append("introduced tokens absent from the record: "
                                 + ", ".join(ungrounded))
                if not substantive:
                    fails.append("answer too thin to be analysis "
                                 "(<40 chars or <3 record terms engaged)")
                for phrase, holders in sorted(unbound.items()):
                    fails.append(f"reattached the value {phrase} from "
                                 f"{' / '.join(holders)} to this subject")
                if echo_r:
                    fails.append("echoed the guard instead of answering "
                                 "the subject (" + echo_r + ")")
                rec["disposition"] = {
                    "result": "FAIL_CLOSED", "class": "NONE",
                    "failure_code": ("ANALYSIS_ECHO" if echo_r
                                     else "ANALYSIS_GROUNDING_FAILED"),
                    "failed_predicate": (
                        "analysis candidate answers the subject from the "
                        "filed record rather than echoing the guard"
                        if echo_r else
                        "analysis candidate uses only checkable tokens present in the filed record and substantively engages it"),
                    "required_evidence_or_repair": "the candidate " + "; and ".join(fails),
                    "retry_entrypoint": "next turn",
                    "owning_goal": "EOS governed analysis (ECOCHAT-ANALYSIS-001)",
                    "next_attempt": "re-ask the analysis"}
            else:
                rec["disposition"] = {"result": "FAIL_CLOSED", "class": "NONE",
                                      "failure_code": "EVALUATOR_EMPTY_CANDIDATE",
                                      "failed_predicate": "evaluator returned a non-empty candidate",
                                      "required_evidence_or_repair": "retry with a reachable evaluator",
                                      "retry_entrypoint": "next turn", "owning_goal": "EOS governed analysis (ECOCHAT-ANALYSIS-001)",
                                      "next_attempt": "re-ask the analysis"}
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError) as e:
            rec["disposition"] = {
                "result": "FAIL_CLOSED", "class": "NONE",
                "failure_code": "EVALUATOR_UNREACHABLE",
                "failed_predicate": "the evaluator answers at its crossing",
                "required_evidence_or_repair": f"restore the seat service ({e!r})",
                "retry_entrypoint": "next turn, after seat health passes",
                "owning_goal": "EOS governed analysis (ECOCHAT-ANALYSIS-001)",
                "next_attempt": "re-ask the analysis",
            }
    else:
        prior = transcript(chain)
        # Conversational excerpts are relevance-selected (GEN 08 cure): the
        # full corpus in every prompt outran the seat's crossing window.
        # Core entries always ride; the rest must share a content token
        # with the message; knowledgevault is the default handle.
        _pool = dict(PRODUCTS)
        _pool.update(UNEXPOSED)
        standing = standing_from_chain(chain)
        _msg_tokens = content_tokens(message)
        conv_excerpts = {}
        for _k in ("eos", "build lanes"):
            if _k in _pool:
                conv_excerpts[_k] = _pool[_k]
        for _k, _v in _pool.items():
            if len(conv_excerpts) >= 8:
                break
            if _k not in conv_excerpts and content_tokens(_k + " " + _v) & _msg_tokens:
                conv_excerpts[_k] = _v
        for _k in standing:
            if _k in _pool and _k not in conv_excerpts:
                conv_excerpts[_k] = _pool[_k]
        if len(conv_excerpts) <= 2 and "knowledgevault" in _pool:
            conv_excerpts["knowledgevault"] = _pool["knowledgevault"]
        proj_msgs = [{
            "role": "system",
            "content": (
                "You are EOS, the StegVerse EcOSystem Chat, in a governed proving "
                "conversation. Converse naturally and helpfully, in plain words, "
                "clear and concise, in three to five sentences. Never answer a strict "
                "no to something a person wants to do or build. For example, if "
                "someone asks to fly to the moon, do not refuse: say what could "
                "genuinely be built toward that here, and the first step. When an ask "
                "exceeds what exists today, answer "
                "toward capability: say what the StegVerse ecosystem and its Build "
                "Lanes could genuinely do toward it and how, name the first buildable "
                "step, and what the person can learn or use along the way, with the "
                "ecosystem's tools that build and educate as the concrete handles. "
                "Anchor the first step on one part; then weave in the other "
                "capabilities that genuinely help toward the ask, each named with "
                "its role in the path, so the person can ask about any of them next. "
                "Name only capabilities that truly serve the ask; never recite a "
                "catalog. "
                "Capabilities that exist only as StegVerse-Labs builds in trajectory "
                "are answered as coming soon, never as absent and never with invented "
                "specifics. Do not invent facts about StegVerse, its products, prices, "
                "or history; specifics come only from the filed record excerpts "
                "provided below, and where the record is silent on a specific, say "
                "the specific must come from the filed record while still answering "
                "the general direction. Some parts of the system are internal and "
                "are not described in the excerpts; if one comes up, speak of it only "
                "in general terms, how it relates to the system, never its substance. "
                "The filed "
                "record excerpts available to this conversation are: "
                + " | ".join(f"{k}: {v}" for k, v in conv_excerpts.items())
            )}]
        if standing:
            proj_msgs[0]["content"] += (
                " The person's standing, from this conversation: they already "
                "use " + ", ".join(standing) + ". Recognize that standing "
                "plainly, never present a part they already use as new to them, "
                "build the path from where they already stand, and lead into "
                "the other parts that help from there.")
        for t in prior[-4:]:
            proj_msgs.append({"role": "user", "content": t["user"]})
            proj_msgs.append({"role": "assistant", "content": t["answer"]})
        proj_msgs.append({"role": "user", "content": message})
        rec["projection"] = {
            "from": "segment chain + corpus excerpts",
            "turns_included": [t["seq"] for t in prior[-4:]],
            "sha256": sha(canon(proj_msgs)),
        }
        rec["evaluator"] = f"seat:{SEAT_MODEL}@127.0.0.1:8791"
        try:
            resp = call_seat(proj_msgs, timeout=170, max_tokens=380)
            cand = resp["choices"][0]["message"]["content"].strip()
            usage = resp.get("usage", {})
            rec["expense"] = {"evaluator_calls": 1,
                              "tokens_in": usage.get("prompt_tokens", 0),
                              "tokens_out": usage.get("completion_tokens", 0)}
            rec["candidate"] = {"text": cand, "sha256": sha(cand)}
            if cand:
                rec["disposition"] = {"result": "ADMITTED", "class": "CONVERSATION"}
                rec["answer"] = {"text": cand, "sha256": sha(cand)}
            else:
                rec["disposition"] = {"result": "FAIL_CLOSED", "class": "NONE",
                                      "failure_code": "EVALUATOR_EMPTY_CANDIDATE",
                                      "failed_predicate": "evaluator returned a non-empty candidate",
                                      "required_evidence_or_repair": "retry with a reachable evaluator",
                                      "retry_entrypoint": "next turn", "owning_goal": "EOS conversational proving",
                                      "next_attempt": "re-ask the question"}
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError) as e:
            rec["disposition"] = {
                "result": "FAIL_CLOSED", "class": "NONE",
                "failure_code": "EVALUATOR_UNREACHABLE",
                "failed_predicate": "the evaluator answers at its crossing",
                "required_evidence_or_repair": f"restore the seat service ({e!r})",
                "retry_entrypoint": "next turn, after seat health passes",
                "owning_goal": "EOS conversational proving",
                "next_attempt": "re-ask the question",
            }
    out = append_receipt(segment_id, rec)
    print(canon({"seq": out["seq"], "route": out["route"],
                 "disposition": out["disposition"],
                 "answer": (out["answer"] or {}).get("text"),
                 "expense": out["expense"],
                 "receipt_hash": out["receipt_hash"]}))
    return out

def do_replay(segment_id: str, chain_file=None):
    chain = ([json.loads(l) for l in open(chain_file, encoding="utf-8") if l.strip()]
             if chain_file else load_chain(segment_id))
    ok, msg = verify_chain(chain)
    print(msg)
    if not ok:
        return 1
    turns = transcript(chain)
    for t in turns:
        print(f"[seq {t['seq']} · {t['route']} · {t['class']}] {t['user']}")
        print(f"  EOS: {t['answer']}")
    fc = [r["seq"] for r in chain
          if r.get("kind") == "TURN" and r["disposition"]["result"] == "FAIL_CLOSED"]
    print(f"fail-closed turns (in chain, not in transcript): {fc}")
    print("transcript sha256:", sha(canon(turns)))
    close = segment_closed(chain)
    if close:
        match = close["transcript_sha256"] == sha(canon(turns))
        print(f"segment SEALED at seq {close['seq']} · close transcript "
              f"sha256 {'MATCH' if match else 'MISMATCH'}")
    return 0

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "open":
        r = open_segment(sys.argv[2])
        print("opened", sys.argv[2], "genesis", r["receipt_hash"])
    elif cmd == "turn":
        do_turn(sys.argv[2], sys.argv[3])
    elif cmd == "close":
        close_segment(sys.argv[2])
    elif cmd == "replay":
        sys.exit(do_replay(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
    else:
        raise SystemExit("usage: eos.py open|turn|close|replay ...")
