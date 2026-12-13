"""definitions.py — EOS's standing definitions register.

Authored 2026-12-08 at the principal's direction. The Site EOS
could not answer "What are you?" or "What is EOS?", and that
absence made it ambiguous which surfaces EOS is capable of
referencing. This register carries the standing definitions,
each with its source named, so identity and scope questions are
answered from the register and cited to it — the same discipline
as a chamber determination, at the surface's own grade: these
are the surface's standing statements about itself, not chamber
determinations, and they say so on their face.

The query path consults this register BEFORE the chamber lookup
for identity/scope questions and for the bibliographic facts of
the filed patents. Filed patents (PAT-003, LUNAR-COMMS) may be
referenced and described in as much as the filings actually
state — here: existence, application number, filing date, and
patent-pending status. Unfiled patents are internal documents
and are not referenceable on any surface; a question seeking a
determination (an outcome, a verdict, a grading) about patent
matter never matches this register — it falls through to the
chamber path, where the withholding applies.
"""

import re

SOURCE = ("Standing definitions register of the EOS app "
          "(eos-app/definitions.py), authored 2026-12-08 at the "
          "principal's direction")

WHAT_IS_EOS = {
    "definition_id": "what-is-eos",
    "source": SOURCE,
    "answer": (
        "EOS is the StegVerse ecosystem's knowledge surface. It "
        "answers questions from the determinations of the "
        "Knowledge Chamber: where a determination stands, EOS "
        "serves it and cites it — the matter, who determined it, "
        "and the basis it stands on. Where no determination "
        "stands, EOS names the matter open on the docket rather "
        "than guessing; an unanswered question is a docket entry, "
        "never a dead end. EOS receipts its own acts on hash "
        "chains anyone can replay, and when a question calls for "
        "lane work it selects lanes by ratings folded from "
        "measured performance rows receipted into the chamber "
        "record, never by self-declaration. EOS is part of the "
        "StegVerse ecosystem, built by Rigel Randolph."),
}

WHAT_ARE_YOU = {
    "definition_id": "what-are-you",
    "source": SOURCE,
    "answer": (
        "You are talking to EOS at eos.stegverse.org — the "
        "public surface of the StegVerse ecosystem's knowledge "
        "surface. From here you can ask questions and receive "
        "answers that carry their standing on their face: "
        "determined, with the determination cited; open, with "
        "the matter named; or refused, with the refusal "
        "receipted. You can anchor a SHA-256 digest into the "
        "public anchor chain and verify digests against it, and "
        "you can read the chamber's docket, the anchor issuance "
        "chain, and its companion refusal chain. This surface "
        "serves the public projection of the record. It seats no "
        "one and determines nothing itself; determinations are "
        "made in the chamber, and this surface stands on them. "
        "What it cannot reference, it refuses on the record "
        "rather than improvising."),
}

WHAT_EOS_CAN_REFERENCE = {
    "definition_id": "what-eos-can-reference",
    "source": SOURCE,
    "answer": (
        "EOS can reference: the Knowledge Chamber's "
        "determinations and its open docket; the public anchor "
        "issuance chain and its companion refusal chain; the "
        "machine-economy endpoint chains (the 8374 receipt and "
        "evaluation crossings and the 4LPH4 crossings); and the "
        "filed patents — PAT-003 and LUNAR-COMMS — in as much "
        "as their filings state. EOS cannot reference: unfiled "
        "patent packets or the determinations on them, which are "
        "internal documents withheld on every public surface; "
        "private correspondence; material held behind the "
        "ecosystem's gates before admission — and the absence "
        "of something from this record is not evidence about "
        "gated work; and SV-011 beyond its standing as an "
        "observed, observe-only experiment, which this surface "
        "may display but never enforces."),
}

WHAT_IS_SAVE_LOCALLY = {
    "definition_id": "what-is-save-locally",
    "source": SOURCE,
    "answer": (
        "Save Locally is a card in EOS's deck, and it is the "
        "root card: it decides where EOS's memory of you lives. "
        "With it standing, EOS maintains a record of your "
        "interactions — questions, answers, consents given and "
        "declined — in a KnowledgeVault on storage you choose, "
        "written as receipted entries on a chain in your "
        "storage that replays without StegVerse in the room. "
        "Your data, on your storage. Reaching that storage "
        "takes a credential, and there are two doors, spelled "
        "out before you proceed: deposit it in your own SKAP "
        "Vault, where EOS never holds it and every access is "
        "released per act under a warrant you can revoke; or "
        "keep your own credentials and grant EOS scoped access "
        "to the one location yourself. Either way the election "
        "is receipted, and if you disconnect the vault, EOS "
        "keeps no memory of the interactions at all — absent by "
        "construction, not deleted on request. Select the Save "
        "Locally card and EOS will walk you through it in chat "
        "before anything is written."),
}

WHAT_ARE_CARDS = {
    "definition_id": "what-are-cards",
    "source": SOURCE,
    "answer": (
        "EOS's capabilities are cards in a deck. Each card is "
        "a capability of your KnowledgeVault, with its price "
        "and terms on its face. Selecting a card executes "
        "nothing: it opens a chat in which EOS states the full "
        "details — what the capability does, what it costs, "
        "what credential it needs and through which door, what "
        "will be written and where — and asks you to proceed "
        "or not. Proceed, and the capability unlocks and the "
        "act receipts; decline, and nothing changes, with the "
        "decline receipted too. An unlock reveals the cards "
        "that capability makes possible. A card your standing "
        "cannot open yet stays visible and sealed, its terms "
        "on its face, because declining is only meaningful "
        "when it is informed. Save Locally is the first card: "
        "the cards that depend on a usage record on your own "
        "storage stay sealed until it stands."),
}

WHAT_IS_THE_SPEND_LIMIT = {
    "definition_id": "what-is-the-spend-limit",
    "source": SOURCE,
    "answer": (
        "A query's spend limit is the amount you have paid "
        "for: your tier amount for the window, drawn at the "
        "ratified pricing metric. It is a warrant for "
        "deliberation in the same shape as every warrant here "
        "— bounded, single-purpose, and set by the "
        "consideration paid, not by what the platform feels "
        "like allowing. It should rarely bind in a single "
        "query, because EOS first asks the cheap question — "
        "where does the answer stand — and only calls priced "
        "deliberation at the located surface. When the limit "
        "does bind, it binds fail-closed and receipted: work "
        "already landed stands, the unexplored remainder is "
        "named, and nothing is silently truncated. Your spend "
        "receipts land in your own usage chain under Save "
        "Locally, so the limit is verifiable from your side, "
        "not just enforced from this one."),
}

WHAT_IS_SKAP = {
    "definition_id": "what-is-skap",
    "source": SOURCE,
    "answer": (
        "SKAP is your own vault for credentials. Secrets live "
        "there, under your authority — not with EOS, and not "
        "with StegVerse. When a service needs a credential "
        "that stands in SKAP, it leaves the vault only under "
        "a signed, short-lived warrant bound to the exact act "
        "being performed, and the issuance and release are "
        "receipted on the vault's record. Revoking a warrant "
        "class ends that access with real effect. Save "
        "Locally's first use of SKAP is reaching the storage "
        "you chose for your KnowledgeVault: the credential "
        "stays yours, and EOS reaches the storage per act, "
        "under warrant, or not at all."),
}

FOUNDER_PRICING = {
    "definition_id": "founder-pricing",
    "source": SOURCE,
    "answer": (
        "Founder-class DevKV invitations are pay as you go: "
        "actual usage at the ratified prices, plus margin — "
        "no tier window, no subscription. Ask EOS about "
        "estimated costs and it enumerates a table of "
        "estimated usage for common tasks, derived from the "
        "ratified prices of record; a task with no ratified "
        "price is named as not yet estimable, never priced by "
        "invention. Outside the founder class, the developer "
        "tier stands in its discussed form — a spend window "
        "that governs limits, never capability, never the "
        "unit price."),
}

HOW_EOS_ROUTES = {
    "definition_id": "how-eos-routes",
    "source": SOURCE,
    "answer": (
        "EOS routes a question before it answers one. First "
        "the cheap pass: where does the answer stand — a "
        "determination already on the chamber's record, an "
        "open matter, a standing definition. That locating "
        "work is done by the keyless layer, StegVerse AI and "
        "the local models, which also examine the arbitrators: "
        "the lanes' ratings, folded from measured performance "
        "rows receipted into the chamber record. Only then is "
        "a metered lane called, at the located surface and at "
        "the resolution the act requires, and its answer lands "
        "as a position under the matter beside the others. "
        "Where assembled answers disagree, EOS descends into "
        "the mismatching part alone and re-derives there, "
        "instead of paying for the whole query twice. Routing "
        "is a lookup against the record, never a negotiation, "
        "and it never escalates to a person as a routing step."),
}

# ----------------------------------------------------- filed patents --

FILED_PATENTS = {
    "PAT-003": {
        "name": "PAT-003",
        "application_number": "64/198,910",
        "filed": "November 14, 2026",
        "status": "patent pending",
    },
    "LUNAR-COMMS": {
        "name": "LUNAR-COMMS",
        "application_number": "64/211,678",
        "filed": "December 3, 2026",
        "status": "patent pending",
    },
}

FILED_PATENT_SOURCE = (
    "The filings of record: PAT-003, U.S. application "
    "64/198,910, filed 2026-11-14; LUNAR-COMMS, U.S. "
    "application 64/211,678, filed 2026-12-03. This surface "
    "references a filed patent only as its filing states: "
    "existence, application number, filing date, and "
    "patent-pending status.")


def _patent_answer(p):
    return (
        f"{p['name']} is a filed patent application: U.S. "
        f"application number {p['application_number']}, filed "
        f"{p['filed']}, and standing {p['status']}. That is "
        "what the filing states, and it is the extent of what "
        "this surface references about it.")


def _all_patents_answer():
    parts = [_patent_answer(p) for p in FILED_PATENTS.values()]
    return (" ".join(parts) +
            " Unfiled patent packets are internal documents "
            "and are not referenceable on this surface.")


# ------------------------------------------------------------ matching --

_DETERMINATION_SEEKING = re.compile(
    r"\b(determin\w*|outcome|verdict|graded?|grading|ruling|"
    r"decided|containment)\b")
_PATENT_KIN = re.compile(r"(patent|packet|pat-003|lunar|d-\d)")

_PATTERNS = [
    ("what-are-you", WHAT_ARE_YOU, [
        r"\bwhat are you\b", r"\bwho are you\b",
        r"\bwhat is this (surface|site|app|page|service)\b",
        r"\bwhat do you do\b", r"\bwhat is this place\b",
        r"\bwhat am i (looking at|talking to)\b",
    ]),
    ("what-eos-can-reference", WHAT_EOS_CAN_REFERENCE, [
        r"\bwhat can you reference\b",
        r"\bwhat can eos reference\b",
        r"\bwhat (can|could) you not reference\b",
        r"\bwhat can'?t you reference\b",
        r"\bwhat are your sources\b",
        r"\bwhat do you have access to\b",
        r"\bwhat can you (see|access|draw on)\b",
        r"\bwhat can eos (see|access|draw on|use)\b",
        r"\bwhat are you able to reference\b",
        r"\bwhich surfaces can (you|eos) reference\b",
        r"\bwhat can (you|eos) cite\b",
    ]),
    ("what-is-eos", WHAT_IS_EOS, [
        r"\bwhat is eos\b", r"\bwhat'?s eos\b",
        r"\bwhat does eos stand for\b",
        r"\btell me about eos\b",
        r"\bwhat does eos do\b",
    ]),
    ("what-is-save-locally", WHAT_IS_SAVE_LOCALLY, [
        r"\bwhat is save locally\b", r"\bsave locally\b",
        r"\bwhat is save usage\b", r"\bsave usage\b",
        r"\bwhere (is|does) (my|the) (data|usage|memory)\b",
        r"\bhow does eos remember\b",
        r"\bwhere does eos (keep|store|save)\b",
        r"\bmy own storage\b",
    ]),
    ("what-are-cards", WHAT_ARE_CARDS, [
        r"\bwhat are (the )?cards\b", r"\bwhat is a card\b",
        r"\bhow do cards work\b", r"\bthe deck\b",
        r"\bhow do i unlock\b", r"\bwhat can i unlock\b",
        r"\bunlock a capability\b",
    ]),
    ("what-is-the-spend-limit", WHAT_IS_THE_SPEND_LIMIT, [
        r"\bspend limit\b", r"\bquery (spend|cost|price)\b",
        r"\bhow much can a query (spend|cost)\b",
        r"\bwhat does a query cost\b",
        r"\bhow is a query (priced|charged)\b",
    ]),
    ("what-is-skap", WHAT_IS_SKAP, [
        r"\bwhat is skap\b", r"\bwhat'?s skap\b",
        r"\bskap vault\b", r"\bwhere do (my )?credentials\b",
        r"\bwho holds (my )?credentials\b",
    ]),
    ("founder-pricing", FOUNDER_PRICING, [
        r"\bfounder (class )?(pricing|price|cost)\b",
        r"\bhow (is|are) (a )?(devkv|developer accounts?) "
        r"(priced|charged)\b",
        r"\bdevkv (pricing|price|cost)\b",
        r"\bpay as you go\b",
    ]),
    ("how-eos-routes", HOW_EOS_ROUTES, [
        r"\bhow does eos (route|choose|select|decide)\b",
        r"\bhow are queries routed\b",
        r"\bhow do you (route|choose lanes|select lanes)\b",
        r"\bwho answers (my )?question\b",
        r"\bwhat is svai\b", r"\bste?gverse ai\b",
    ]),
]

_PAT_003 = re.compile(r"\bpat[\s\-]?003\b")
_LUNAR = re.compile(r"\blunar[\s\-]?comms\b")
_GENERIC_FILED = re.compile(
    r"\bfiled patents?\b|\bwhich patents\b|"
    r"\bwhat patents\b[^?]*\bfiled\b|"
    r"\bpatents? (has|have) been filed\b|"
    r"\bpatents? are filed\b")


def match(question):
    """Return {"definition_id", "answer", "source"} when the
    question is an identity/scope question or a bibliographic
    question about a filed patent; otherwise None. A question
    seeking a determination about patent matter never matches:
    it belongs to the chamber path, where the withholding on
    unfiled packets applies."""
    q = " " + re.sub(r"\s+", " ",
                     (question or "").lower()).strip() + " "
    if _DETERMINATION_SEEKING.search(q) and _PATENT_KIN.search(q):
        return None
    for _did, definition, patterns in _PATTERNS:
        for pat in patterns:
            if re.search(pat, q):
                return dict(definition)
    has_pat = bool(_PAT_003.search(q))
    has_lunar = bool(_LUNAR.search(q))
    if has_pat and has_lunar:
        return {"definition_id": "filed-patents",
                "answer": _all_patents_answer(),
                "source": FILED_PATENT_SOURCE}
    if has_pat:
        return {"definition_id": "filed-patent-pat-003",
                "answer": _patent_answer(FILED_PATENTS["PAT-003"]),
                "source": FILED_PATENT_SOURCE}
    if has_lunar:
        return {"definition_id": "filed-patent-lunar-comms",
                "answer": _patent_answer(
                    FILED_PATENTS["LUNAR-COMMS"]),
                "source": FILED_PATENT_SOURCE}
    if _GENERIC_FILED.search(q):
        return {"definition_id": "filed-patents",
                "answer": _all_patents_answer(),
                "source": FILED_PATENT_SOURCE}
    return None
