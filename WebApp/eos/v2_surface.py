"""v2_surface.py — the Build Lanes v2.0 design decisions, landed
in the EOS app at the principal's direction (2026-12-08 evening,
in conversation):

  1. ROUTING IS GRAMMAR, NOT CONVERSATION. A capability boundary
     produces its standard output — the predicate named and the
     work re-issued to the capability that holds it — never an
     escalation to the principal. In this app the same shape
     holds at the user surface: capability selection is a lookup
     against standing records (the chamber's ratings fold, the
     deck's card states), not a negotiation.

  2. LOCATOR FIRST (section 14 applied to questions). A query is
     first asked at the cheapest resolution — where does the
     answer stand — by the keyless layer (SVAI and the local
     models examining the arbitrators: the lanes' measured
     ratings). Metered deliberation is called only at the
     located surface, at the resolution the act requires;
     answers assemble as positions under the matter; a
     disagreement descends into the mismatching segment alone
     instead of re-running the whole query. The query surface
     already walks this shape (definitions register, then the
     kin fold at SEGMENT resolution, then the one determination
     read at RECEIPT resolution); this module names it on the
     query receipt.

  3. THE QUERY SPEND LIMIT IS WHAT THE USER HAS PAID FOR. Each
     query carries an envelope: the limit is the amount the user
     has paid for (their tier amount for the window), drawn at
     the ratified metric. It should rarely bind in one query —
     the locator pass runs at keyless cost, so deep metered
     spend is the rare case the money exists for. When it binds
     it binds fail-closed and receipted: work already landed
     stands, the unexplored remainder is named, nothing is
     silently truncated. A query that burns its whole envelope
     without a determination is a drain specimen against the
     routing layer, grading the scoping, not the person who
     paid. Enforcement lives at the admission of a priced act:
     a declared draw above the paid limit is refused on the
     query-refusal chain (query_surface). This surface performs
     no priced acts at its current grade, so its own draw is
     zero and stated as such on the receipt; binding settled
     payments to the envelope is the standing remainder R-3.

  4. SAVE LOCALLY. A simple card in the deck: selecting it
     prompts EOS to explain, in chat, using a KnowledgeVault on
     the user's preferred storage — EOS maintains its memory
     of all interactions inside the storage location the user
     chooses; their data on their storage. By the user's choice
     this is the first use of their SKAP Vault to access that
     storage location, spelled out clearly on the surface
     before they proceed; or the user elects to maintain their
     own credentials and provide EOS access. EOS holds no
     credential under either door: the SKAP door releases per
     act under warrant; the own-credentials door is a scoped
     grant the user makes and can revoke. The election, the
     grant and every later revocation are receipted. Disconnect
     the vault and EOS is amnesiac about the user by
     construction. Query and spend receipts land in the user's
     usage chain too, so the spend cap is verifiable from the
     user's side.

  5. CARDS UNLOCK CAPABILITIES. Perplexity's card picture, as
     discussed: any KV capability can be unlocked through the
     deck simply by selecting its card. Selection is ingress —
     free and unconditional — and executes nothing: it opens
     the EOS chat, where EOS states the details (what the
     capability does, its price and terms, what credential it
     needs and through which door, what will be written and
     where) and asks the user to proceed or not. The answer is
     the governed act: proceed and the unlock executes and
     receipts; not, and nothing changes, the decline itself
     receipted. An unlock reveals the cards the capability
     makes possible. A card the user's standing cannot open
     yet stays visible and sealed, its terms on its face —
     declining is free and informed. Save Locally is the root
     card: the cards that depend on a standing usage record
     stay sealed until it stands.

  6. ONE AWARENESS, TAILORED PRIMARY SCREENS (2026-12-08
     20:07 CST, on the containment census in
     CENSUS__KV__STEGWS__CONTAINMENT__01.md). Each app —
     browser apps included — reflects nearly the same
     awareness and capability for the user; awareness and
     capability belong to the record, not the app. The
     difference between apps is the primary interface screen.
     The census proved the MyKV and StegWS functions contain
     in this deck function by function; the five cards below
     (new-vault, my-vault, communications, workspace,
     vault-storage) host them, wired to the workspace service
     that already performs them (127.0.0.1:8826) and to this
     app's own doors. Each app also initiates the acts of the
     other two within its own framework — the device-signal
     door is that mutual initiation, not a separate ingress.

  7. STANDING AT OPEN; THE PARAMETERS DERIVE (2026-12-08
     20:23 CST). Standing is established upon opening the app.
     A download's price converts at the standing rate into
     native StegCoins, enabling demo mode and standing as the
     user's balance for all receipted acts — the purchase is
     the envelope's first funding (open_app records both sides
     of the conversion as the purchase act presents them; this
     surface invents no rate). The API-lanes parameters are
     derivations: the operative price is the established
     average price per unit across the lanes actually
     selected, margin included (query_surface.derived_price
     folds the chamber's measured cost rows; where no cost
     rows stand, the costing names its basis and asserts no
     price). Lane selection by expectation of cost is itself
     part of how the tier's allotted StegCoin is spent: each
     tier carries its established lane count (1 / 3 / 5 / 10 /
     up to 25 across K0–K4), and expensive lanes spend the
     allotment faster. Two bars carry the spend on the face:
     actual spend available, 0 to the tier's amount; and
     purchased non-expiring StegCoins, measured in units of
     one full tier amount and presented in multiples 2X to 5X,
     5X the maximum.

  8. NOTHING HIDDEN (2026-12-08 20:24 CST). Everything clear:
     standing, spend, terms, and seals read from the face —
     the price before the act, the bars at the top, the terms
     on the card, the refusal with its predicate. A surface
     that makes the user dig through menus to learn their own
     standing has failed the design.

  9. THE DevKV CLASS (2026-12-08 21:05-21:10 CST, built the
     same evening). A sixth KV class, born from the record:
     offered first, Founder-marked, to contacts whose
     contributions moved the needle. A DevKV integrates with
     the personal, Org, and Company classes — recognized
     beside them under one handle, reachable through knocks,
     admissions, the shared feed, and ask-across (the first
     direct and group messaging across accounts) — and
     remains separate: its own resident, its own chain, its
     own standing, no record merged with any other class.
     The class is data in the workspace service's KV_CLASSES
     and in this module's; the machinery was already
     class-generic, so no constitution was rewritten to
     admit it.

  10. ACTIVITY — THE NOTIFS CARD (2026-12-09, on the
     principal's Mistral Knowledge specimen). A card whose
     face is the app's own recent record in plain language,
     folded at query time from the chains the app already
     keeps — the app chain, the query-refusal chain, and the
     user's own usage chain when Save Locally stands. There
     is no activity store and nothing polls; the record is
     the log. Standing items ride the same face (the
     chamber's open matters; the reopening conditions the
     continuity-search service carries, or that leg named
     unavailable when it does not answer). The user may
     dismiss the card — a receipted act that hides the
     presentation until new activity lands and deletes
     nothing: the record is append-only, in the user's own
     vault. The consumer pattern's promise is inverted on
     purpose: not "we save nothing sensitive," but
     "everything is saved, as receipts, and it is yours."

  11. THE USAGE FACE (2026-12-09, on the principal's Claude
     and Grok usage-screen specimens; design record §12). The
     bars gain a face in the consumer pattern's grammar, with
     the record's own content: a plain-language pace verdict
     at the top (spend against the tier window's elapsed
     fraction — ahead, on track, or at risk — or the named
     reason no pace can be read; nothing beyond that ratio is
     projected); bar 1 segmented by lane from the window's
     draws, lanes at zero listed at zero; the window's end on
     the face; and the purchased coins' non-expiry stated as
     the deliberate contrast with the specimens' expiring
     reset inventory. Window bounds stand on the record
     exactly as the funding act presents them — this surface
     invents no term, as it invents no conversion rate.

State: state/v2_state.json (per-asker card and Save Locally
state — the app's own record of elections and unlocks, never
of interaction content) and, per configured user, a usage
chain (usage_chain.jsonl, the ecosystem's canonical hash-chain
form) inside the storage location the user chose. Neither file
holds a credential.
"""

import urllib.error
import urllib.parse
import urllib.request

import datetime
import hashlib
import json
import os
import threading
import time

_LOCK = threading.Lock()


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode()


def _entry_hash(seq, prev, payload):
    return hashlib.sha256(_canon(
        {"seq": seq, "prev": prev, "payload": payload})).hexdigest()


class UsageChain:
    """One append-only hash chain in a single JSONL file — the
    ecosystem's canonical form, identical to the query
    surface's segment chains, so a user's usage record replays
    with the same rule as every other chain here."""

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


# ------------------------------------------------------------ cards --

SAVE_LOCALLY_EXPLANATION = (
    "Save Locally puts my memory of you in your hands. "
    "Instead of keeping a record of our interactions on "
    "StegVerse's side, I maintain them in a KnowledgeVault on "
    "storage you choose: every question, every answer, every "
    "consent you give or decline, written as receipted entries "
    "on a chain that lives in your storage and replays without "
    "StegVerse in the room. Your data, on your storage. "
    "To reach that storage I need a credential, and there are "
    "two doors. The first is your SKAP Vault: you deposit the "
    "storage credential in your own vault, I never hold it, "
    "and each access is released per act under a warrant you "
    "can revoke — revoking it ends my access with real effect. "
    "This is the stronger custody, and for most people it is "
    "the right door; choosing Save Locally is its first use, "
    "and this explanation is the spelling-out of what that "
    "means before you agree to anything. The second door is "
    "yours entirely: you maintain your own credentials and "
    "grant me scoped access to the one storage location. "
    "Either way, the election and the grant are receipted, "
    "the access is scoped to that location alone, and if you "
    "ever disconnect the vault I keep no memory of our "
    "interactions at all — not deleted on request, absent by "
    "construction. Tell me the storage location and which "
    "door, and answer proceed, and the first entry written "
    "there is this configuration itself, so the feature proves "
    "itself in the act of being turned on.")

CARDS = [
    {
        "card_id": "save-locally",
        "title": "Save Locally",
        "kind": "root",
        "summary": "EOS keeps its memory of your interactions "
                   "in a KnowledgeVault on your own storage.",
        "terms": "No fee. Writes go only to the storage "
                 "location you name. Credential by your SKAP "
                 "Vault (first use) or by your own scoped "
                 "grant. Revocable at any time, with real "
                 "effect.",
        "requires": [],
        "details": SAVE_LOCALLY_EXPLANATION,
        "fields": ["storage_path", "door"],
    },
    {
        "card_id": "activity",
        "title": "Activity",
        "kind": "record",
        "summary": "What has happened here, in plain words: "
                   "your recent acts in EOS, what still "
                   "stands open, and what is waiting on new "
                   "evidence — read from the record itself at "
                   "query time. There is no separate log; the "
                   "record is the log.",
        "terms": "No fee. Reads the app's own record and, "
                 "when Save Locally stands, your usage chain "
                 "in your storage. Dismissing the card hides "
                 "it until new activity lands; dismissing "
                 "deletes nothing.",
        "requires": [],
        "details": (
            "This is the app's own record, read back to you "
            "in plain words: the questions you asked and how "
            "they stood, the cards you proceeded on or "
            "declined, the vaults stood up and connected, "
            "the priced acts and what they cost — newest "
            "first, derived at query time from the chains "
            "themselves. There is no separate activity store "
            "and nothing watches in the background; the "
            "record is read when you ask. Standing on the "
            "same face: the questions still open in the "
            "Knowledge Chamber, and the reopening conditions "
            "still waiting on evidence that has not landed. "
            "You can dismiss this card, and it stays out of "
            "your deck until something new happens. "
            "Everything here is saved — as receipts, on "
            "chains that replay, in your own vault when Save "
            "Locally stands — and dismissing this card only "
            "hides the card: the record itself is append-only "
            "and is never deleted by this surface."),
        "fields": [],
    },
    {
        "card_id": "usage-history",
        "title": "Your usage record",
        "kind": "capability",
        "summary": "Read the standing of the usage chain EOS "
                   "maintains for you: every interaction, every "
                   "spend receipt, replayed at query time.",
        "terms": "No fee. Reads your own record only.",
        "requires": ["save-locally"],
        "details": (
            "Your usage record is the chain Save Locally "
            "maintains in your storage: each interaction and "
            "each consent, receipted as it happened. Selecting "
            "proceed shows its standing read at query time — "
            "entries, head, and replay verdict — derived from "
            "your storage, never from a copy on this side."),
        "fields": [],
    },
    {
        "card_id": "connect-kv",
        "title": "Connect a KnowledgeVault",
        "kind": "capability",
        "summary": "EOS connects externally to a KV you "
                   "already stand connected to, and handles "
                   "business for it from here.",
        "terms": "No fee. EOS originates no connection beyond "
                 "the ones you already stand in; disconnecting "
                 "yours drops EOS's door with it.",
        "requires": [],
        "details": (
            "EOS connects only to a KnowledgeVault or StegWS "
            "you are already connected to — your connection is "
            "the door; EOS adds none of its own. Once "
            "connected, business for that vault can be handled "
            "from here, receipted on the vault's own chain. "
            "Name the vault and answer proceed, and the "
            "connection act receipts on both chains."),
        "fields": ["kv_id"],
    },
    {
        "card_id": "hive",
        "title": "Hive",
        "kind": "mode",
        "summary": "Queries draw on the shared receipted "
                   "history, and their acts join it — or run "
                   "fresh, with zero attribution either way.",
        "terms": "Hive on draws at an increased rate under the "
                 "same pricing metric plus margin, in StegCoin; "
                 "the rate is the history the query carries. "
                 "Hive off is priced at the base metric. Every "
                 "act is receipted under both modes.",
        "requires": [],
        "details": (
            "Hive is a mode on the query, not a tier. On: the "
            "query draws on the shared receipted history, the "
            "lanes answering carry that history, and the "
            "query's own acts join the history attributed. "
            "Off: a fresh query — nothing drawn from the shared "
            "history, nothing attributed back to it, and the "
            "zero attribution is provable from the query's own "
            "receipts. Proceed records your standing "
            "preference; the toggle in the chat chrome still "
            "sets each query as you send it."),
        "fields": ["mode"],
    },
    {
        "card_id": "new-vault",
        "title": "Start a KnowledgeVault",
        "kind": "root",
        "summary": "Stand up a new KnowledgeVault under your "
                   "handle, in any of the six classes — MyKV, "
                   "OrgKV, CompanyKV, GovKV, EDUKV, DevKV. One "
                   "grammar, six constitutions.",
        "terms": "The download carries its price (MyKV and "
                 "StegWS at their ratified prices), converted "
                 "at the standing rate into native StegCoins "
                 "that fund your envelope. Installation creates "
                 "identity and standing files only — no key "
                 "material; custody lives in your SKAP Vault. "
                 "A DevKV is the developer class: its own chain "
                 "and record, separate from your personal, Org, "
                 "and Company vaults, integrating through the "
                 "same doors — knocks, admissions, the shared "
                 "feed, and ask-across — and the first DevKVs "
                 "are offered, Founder-marked, on contribution "
                 "evidence in the record. Founder-class DevKVs "
                 "are pay as you go — actual usage at the "
                 "ratified prices, plus margin — and EOS "
                 "enumerates estimated usage for common tasks "
                 "whenever a developer asks about costs.",
        "requires": [],
        "details": (
            "A vault is stood up as a transition, not a "
            "download of software: your handle and the class "
            "you choose, the resident stood up at the storage "
            "location, and the entry pair ledgered on the "
            "interface chain. Standing is established on "
            "opening, and the entry is idempotent — entering "
            "again opens the vault that stands; it never "
            "installs a second one. Name the handle and the "
            "class, and answer proceed."),
        "fields": ["handle", "kv_class"],
    },
    {
        "card_id": "my-vault",
        "title": "My vault",
        "kind": "capability",
        "summary": "Your vault's full interface, full-screen: "
                   "standing, record, ask, rundown, the "
                   "receipts and follow-up register, files, "
                   "and views.",
        "terms": "Reads derive from the vault's own chain at "
                 "query time. Acts receipt on the vault's own "
                 "chain, as they would from inside the app. "
                 "Instantiated per connected vault.",
        "requires": ["connect-kv"],
        "details": (
            "This card opens your vault the way its own app "
            "does, hosted here: its standing (receipts, open "
            "follow-ups, chain verdict and head, device "
            "continuity, storage location), recording acts as "
            "receipt pairs, asking over its own record with "
            "the source receipt cited, the Assistant's "
            "rundown, the receipts and follow-up register, "
            "its files gathered by recognized kind, and its "
            "projections and posts. Proceed reads the vault's "
            "standing now and opens its full-screen face."),
        "fields": ["kv_id"],
    },
    {
        "card_id": "communications",
        "title": "Communications",
        "kind": "capability",
        "summary": "Knocks at your vault's door, admissions, "
                   "the feed across vaults, interactions, "
                   "copies under agreement, notifications, and "
                   "usage search.",
        "terms": "Organization and company vaults are barred "
                 "from interacting with a personal vault unless "
                 "admitted — the class line stands. Every "
                 "interaction receipts on the actor's chain; a "
                 "barred interaction is refused, and the refusal "
                 "itself becomes a knock.",
        "requires": ["my-vault"],
        "details": (
            "The social layer of your vault, hosted here: who "
            "is knocking and asking admission, the feed of "
            "posts across the vaults you stand in, "
            "interactions and copies under agreement at their "
            "stated prices, notifications derived at query "
            "time from other viewers' acts on your "
            "projections — there is no push; the record is "
            "read when you ask — and usage search, finding "
            "where an image has been used across vaults by "
            "its pixel frame. Proceed reads your knocks, "
            "notifications, and feed as they stand."),
        "fields": ["kv_id"],
    },
    {
        "card_id": "workspace",
        "title": "StegWS — your vaults together",
        "kind": "capability",
        "summary": "Your vaults organized together: workspace "
                   "standing, what the records jointly require, "
                   "asking across vaults, affiliations, and "
                   "memberships.",
        "terms": "The workspace view stands on one vault; "
                 "expressing a necessity — the act that brings "
                 "EOS to bear across vaults, its fee split "
                 "across the evaluating branches — stands when "
                 "a second vault is connected, or when you ask "
                 "about organizing several. Asking opens this "
                 "card; nothing about the condition is hidden.",
        "requires": ["my-vault"],
        "details": (
            "StegWS is what your vaults are together: their "
            "combined standing, the necessities their records "
            "jointly derive at query time, asking across "
            "several vaults at once with the ask receipted on "
            "each vault's chain, your affiliations and your "
            "role in each, and memberships granted, revoked, "
            "and verified on the organization's own chain. "
            "Proceed reads the workspace standing as it is "
            "now."),
        "fields": ["kv_id"],
    },
    {
        "card_id": "vault-storage",
        "title": "Your vault's storage",
        "kind": "capability",
        "summary": "Where your vault lives: the locations "
                   "view, the provider catalogue, custom "
                   "locations, and binding a vault at a "
                   "location.",
        "terms": "A vault is findable gone when its location "
                 "disconnects — that state is derived, never "
                 "assumed. Registering a custom location "
                 "qualifies at the act: an absolute, writable "
                 "root, or a refusal with its predicate.",
        "requires": ["my-vault"],
        "details": (
            "Your vault lives somewhere, and this card is "
            "where that stands: the locations and which are "
            "connected, the provider catalogue (the ecosystem "
            "host and custom locations stand built; a provider "
            "whose login door is not built is named as such on "
            "its face), registering a custom location, and "
            "binding a vault at the location you choose. This "
            "registry is the same one EOS's connection gate "
            "reads. Proceed reads the locations as they "
            "stand."),
        "fields": ["kv_id"],
    },
]
CARD_BY_ID = {c["card_id"]: c for c in CARDS}

# ------------------------------------------------------- activity --

# The continuity-search service: the ecosystem's receipt-chain
# search engine, whose reopening-match query carries the
# standing reopening conditions the Activity face names. Read
# at query time like every other leg of the face; when it does
# not answer, the face names that leg unavailable (fail-closed)
# rather than omitting it.
CONTINUITY_SEARCH_URL = os.environ.get(
    "EOS_CONTINUITY_SEARCH_URL", "http://127.0.0.1:8833")

ACTIVITY_LINE_CAP = 10

# The Activity card's record sentence, in one plain sentence on
# the face: the deliberate difference from the consumer pattern
# this card is modeled on. Their card promises nothing
# sensitive is saved; this one saves everything, as receipts,
# in the user's own vault — and dismissal is presentation only.
ACTIVITY_RECORD_SENTENCE = (
    "Everything here is saved — as receipts, on chains that "
    "replay, in your own vault when Save Locally stands — and "
    "dismissing this card only hides the card: the record "
    "itself is append-only and is never deleted by this "
    "surface.")


def _parse_ts(value):
    """Parse an ISO timestamp from any of the chains into an
    aware datetime for ordering. A value that does not parse
    orders as the epoch — the entry still renders; only its
    position in the order is approximate."""
    if not value:
        return datetime.datetime.min.replace(
            tzinfo=datetime.timezone.utc)
    try:
        parsed = datetime.datetime.fromisoformat(
            str(value).replace("Z", "+00:00"))
    except Exception:
        return datetime.datetime.min.replace(
            tzinfo=datetime.timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.timezone.utc)
    return parsed


def _http_get_json(url, timeout=5):
    """One GET of a JSON face. A failure is a named predicate,
    never a fabricated answer — the same convention as the
    workspace calls."""
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as fh:
            return {"ok": True,
                    "result": json.loads(fh.read().decode())}
    except Exception as exc:
        return {"ok": False,
                "failed_predicate":
                    "continuity_search_unreachable:"
                    + type(exc).__name__}

# ------------------------------------------- workspace service --

# The margin of record on a priced act: the pricing book's
# developed value (GEN 05), $0.05 per priced act.
MARGIN_PER_PRICED_ACT_USD = 0.05

FOUNDER_PRICING = (
    "Founder-class DevKV invitations are pay as you go: "
    "actual usage at the ratified prices, plus margin — no "
    "tier window, no subscription. Outside the founder class, "
    "the developer tier stands as discussed (the K3 form: a "
    "spend window governing limits, never capability, never "
    "the unit price).")


def cost_estimates():
    """Estimated usage for common tasks, enumerated from the
    ratified prices of record only (principal's direction,
    2026-12-08 21:17 CST: founder-class usage is pay as you
    go plus margin, with a table of estimated usage for
    common tasks that EOS enumerates when a developer asks).
    A task with no ratified price is named as not yet
    estimable — never priced by invention. Estimates explain
    expected usage; actuals settle at the receipted prices."""
    return {
        "form": FOUNDER_PRICING,
        "margin_per_priced_act_usd": MARGIN_PER_PRICED_ACT_USD,
        "rows": [
            {"task": "Anchor a chain head (issuance)",
             "estimate": "$3.00",
             "basis": "the ratified anchor issuance price"},
            {"task": "Receipt-only crossing on the 8374 rail",
             "estimate": "500 µUSDC ($0.0005)",
             "basis": "the ratified receipt-only rung"},
            {"task": "Full evaluation crossing on the 8374 "
                     "rail",
             "estimate": "15,000 µUSDC ($0.015)",
             "basis": "the ratified full-evaluation rung"},
            {"task": "4LPH4 receipt-tier crossing",
             "estimate": "0.0005 USDT",
             "basis": "the ratified 4LPH4 receipt tier"},
            {"task": "4LPH4 full-evaluation crossing",
             "estimate": "0.015 USDT",
             "basis": "the ratified 4LPH4 evaluation tier"},
            {"task": "Margin on a priced act",
             "estimate": "$0.05 per priced act",
             "basis": "the pricing book's developed margin "
                      "value (GEN 05)"},
            {"task": "Acts over your own record — record an "
                     "act in your own vault, replay your own "
                     "chain",
             "estimate": "no platform fee",
             "basis": "local runs over the user's own record "
                      "carry no fee"},
            {"task": "An EOS deliberation query (Hive)",
             "estimate": "not yet estimable",
             "basis": "priced in StegCoin at the ratified "
                      "metric from measured lane costs; the "
                      "measured cost basis stands empty (the "
                      "standing remainder R-2), so no estimate "
                      "is asserted"},
            {"task": "Ask-across and workspace expressions",
             "estimate": "per the workspace service's own "
                         "schedule",
             "basis": "the workspace's fee figures are its "
                      "configuration data, not a ratified "
                      "ecosystem price; they are reported on "
                      "its face at the act"},
        ]}


def render_cost_estimates():
    est = cost_estimates()
    lines = ["Estimated usage for common tasks — pay as you "
             "go at the ratified prices, plus margin "
             "($0.05 per priced act). Estimates explain "
             "expected usage; actuals settle at the receipted "
             "prices.", ""]
    for r in est["rows"]:
        lines.append(f"- {r['task']}: {r['estimate']} "
                     f"({r['basis']}).")
    return "\n".join(lines)


WS_BASE = os.environ.get("EOS_WORKSPACE_URL",
                         "http://127.0.0.1:8826")

KV_CLASSES = ("MyKV", "OrgKV", "CompanyKV", "GovKV", "EDUKV",
              "DevKV")

# The Assistant tier ladder, as ratified: tier amount for the
# window and the number of knowledge lanes the tier carries.
TIERS = {
    "K0": {"amount": 10, "lanes": 1},
    "K1": {"amount": 100, "lanes": 3},
    "K2": {"amount": 500, "lanes": 5},
    "K3": {"amount": 2500, "lanes": 10},
    "K4": {"amount": 10000, "lanes": 25},
}

# The purchased coins' term, stated on the usage face (§7,
# §12): the deliberate contrast with the consumer specimens'
# expiring reset inventory. A purchased StegCoin is not a
# reset grant; no window end reaches it.
PURCHASED_STEGCOIN_TERMS = (
    "Purchased StegCoins do not expire. They are not a "
    "reset inventory: no window end reaches them, and they "
    "stand until spent (the §7 settlement).")


def _ws_call(method, path, body=None, timeout=25):
    """One call to the workspace service — the service that
    already performs the MyKV / StegWS functions these cards
    host. A failure is a named predicate, never a fabricated
    answer."""
    data = None
    headers = {}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(WS_BASE + path, data=data,
                                 headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as fh:
            return {"ok": True,
                    "result": json.loads(fh.read().decode())}
    except Exception as exc:
        return {"ok": False,
                "failed_predicate":
                    "workspace_service_unreachable:"
                    + type(exc).__name__}


class V2Surface:
    def __init__(self, app, state_dir):
        self.app = app
        self.state_path = os.path.join(state_dir, "v2_state.json")

    # ----------------------------------------------------- state --

    def _state(self):
        try:
            with open(self.state_path) as fh:
                return json.load(fh)
        except Exception:
            return {"askers": {}}

    def _save_state(self, state):
        with _LOCK:
            tmp = self.state_path + ".tmp"
            with open(tmp, "w") as fh:
                json.dump(state, fh, indent=1, sort_keys=True)
            os.replace(tmp, self.state_path)

    def _asker(self, state, asker):
        rec = state.setdefault("askers", {}).setdefault(
            asker, {"save_locally": None, "unlocks": {}})
        rec.setdefault("save_locally", None)
        rec.setdefault("unlocks", {})
        rec.setdefault("activity_dismissed", None)
        rec.setdefault("standing", None)
        rec.setdefault("spend", {"tier": None, "funding": [],
                                 "priced_draws": []})
        rec["spend"].setdefault("window", None)
        rec["spend"].setdefault("past_windows", [])
        return rec

    def _receipt(self, kind, payload):
        """Receipt an act on the app chain, as every other act
        of this app is receipted."""
        self.app.resident._append_pair(kind, payload)

    # ---------------------------------------------- save locally --

    def _usage_chain(self, cfg):
        return UsageChain(os.path.join(cfg["storage_path"],
                                       "usage_chain.jsonl"))

    def save_locally_card(self, asker):
        state = self._state()
        cfg = self._asker(state, asker)["save_locally"]
        card = dict(CARD_BY_ID["save-locally"])
        if not cfg:
            card.update({
                "state": "UNCONFIGURED",
                "standing": "not configured: EOS holds no "
                            "usage record for you on your own "
                            "storage"})
            return card
        chain = self._usage_chain(cfg)
        rep = chain.replay()
        count, head = chain.head()
        card.update({
            "state": "STANDING" if rep["verdict"] == "MATCH"
                     else "BROKEN",
            "standing": rep["verdict"],
            "storage_path": cfg["storage_path"],
            "door": cfg["door"],
            "configured_at": cfg["configured_at"],
            "usage_entries": count,
            "usage_head": head,
            "replay": rep})
        return card

    def record_usage(self, asker, payload):
        """Write one usage entry to the asker's own chain when
        Save Locally stands. Returns the entry receipt, or None
        when the user has not configured it — EOS then keeps
        the act on its own chains only, and says so."""
        state = self._state()
        cfg = self._asker(state, asker)["save_locally"]
        if not cfg:
            return None
        entry = self._usage_chain(cfg).append(payload)
        return {"seq": entry["seq"], "hash": entry["hash"],
                "storage_path": cfg["storage_path"]}

    def after_query(self, asker, question, result):
        """The usage dual-write: a query's act, and its spend
        block, land in the user's own usage chain when Save
        Locally stands. The result gains the usage receipt."""
        usage = self.record_usage(asker, {
            "kind": "EOS_QUERY", "asked_at": _now(),
            "question": question,
            "standing": result.get("standing"),
            "lanes_selected": (result.get("lanes") or {}).get(
                "selected") or [],
            "spend": result.get("spend")})
        if usage is not None:
            result["usage_receipt"] = usage
        return result

    # ------------------------------------------- chat history --

    def record_history(self, asker, question, result):
        """One entry in the asker's own chat history with EOS:
        the question as asked and the answer as served, kept in
        the app's per-asker record at query time. This record is
        what the app face's thread renders — the user's own
        history, never the chamber docket. Bounded to the most
        recent 200 exchanges."""
        state = self._state()
        rec = self._asker(state, asker)
        hist = rec.setdefault("history", [])
        hist.append({
            "asked_at": _now(),
            "question": question,
            "standing": result.get("standing"),
            "answer": result.get("answer") or result.get("error")
                      or "",
            "citations": result.get("citations") or [],
            "matter_id": result.get("matter_id"),
            "positions": result.get("positions"),
            "failed_predicate": result.get("failed_predicate"),
            "refusal_receipt": result.get("refusal_receipt"),
            "spend": result.get("spend"),
            "costing": result.get("costing")})
        del hist[:-200]
        self._save_state(state)

    def history(self, asker):
        """The asker's chat history with EOS, with its source
        named on its face: the asker's own asks and the answers
        served, recorded by this app at query time in the app's
        per-asker record. Each ask is additionally receipted on
        the chamber chain (Hive on) or the app's own segment
        chain (Hive off), and on the asker's usage chain when
        Save Locally stands."""
        state = self._state()
        rec = self._asker(state, asker)
        return {"asker": asker,
                "source": "the asker's own asks to EOS and the "
                          "answers served, recorded by this app "
                          "at query time in the app's per-asker "
                          "record",
                "entries": rec.get("history", [])}

    # ------------------------------------------- standing / open --

    def open_app(self, asker, presented=None):
        """Opening the app establishes standing (§7). When the
        opening carries a purchase — a download's price,
        presented with its conversion — the conversion is the
        envelope's first funding: both sides recorded exactly
        as the purchase act presents them (price paid, StegCoin
        credited); this surface invents no rate. The credited
        balance is non-expiring and enables demo mode."""
        presented = presented or {}
        state = self._state()
        rec = self._asker(state, asker)
        first = rec["standing"] is None
        if first:
            rec["standing"] = {"established_at": _now()}
            self._receipt("standing_established", {
                "asker": asker, "at": _now()})
        funding = None
        price = presented.get("price_paid")
        credited = presented.get("stegcoin_credited")
        if price is not None and credited is not None:
            funding = {"at": _now(),
                       "source": presented.get("source",
                                               "app_download"),
                       "price_paid": price,
                       "currency": presented.get("currency",
                                                 "USD"),
                       "stegcoin_credited": credited}
            rec["spend"]["funding"].append(funding)
            self._receipt("envelope_funded", {
                "asker": asker, **funding})
            self.record_usage(asker, {
                "kind": "ENVELOPE_FUNDED", **funding})
        tier = presented.get("tier")
        if tier in TIERS:
            rec["spend"]["tier"] = tier
        window = self._stamp_window(asker, rec, presented)
        self._save_state(state)
        return {"ok": True, "asker": asker,
                "standing": rec["standing"],
                "first_open": first, "funding": funding,
                "window": window,
                "bars": self.bars(asker)}

    def _stamp_window(self, asker, rec, presented):
        """The tier window's bounds, recorded exactly as the
        opening act presents them (§12): the window opens at
        the tier act, and its end stands only when the act
        presents one — this surface invents no term, as it
        invents no conversion rate. Stamping over a standing
        window (a new tier, or new bounds presented) archives
        the old window in past_windows; its draws stay on the
        record and are attributed by their timestamps. An
        ordinary re-open with nothing new presented changes
        nothing and receipts nothing."""
        spend = rec["spend"]
        tier = spend.get("tier")
        current = spend.get("window")
        presented_window = presented.get("window") or {}
        if tier not in TIERS:
            return current
        if (current and current.get("tier") == tier
                and not presented_window):
            return current
        if current:
            spend["past_windows"].append(current)
        window = {
            "tier": tier,
            "opened_at": presented_window.get("opened_at")
                         or _now(),
            "ends_at": presented_window.get("ends_at"),
            "bounds_source": (
                "presented by the act that opened the window"
                if presented_window else
                "opened at the tier act; no window end was "
                "presented, and this surface invents no term")}
        spend["window"] = window
        self._receipt("tier_window_opened", {
            "asker": asker, **window})
        return window

    def _conversion_rate(self, rec):
        """StegCoin per unit of currency, derived from the
        asker's own funding acts — never asserted."""
        paid = sum(f["price_paid"] for f in rec["spend"]["funding"]
                   if f.get("price_paid"))
        credited = sum(f["stegcoin_credited"]
                       for f in rec["spend"]["funding"]
                       if f.get("stegcoin_credited"))
        if paid and credited:
            return credited / paid
        return None

    def bars(self, asker):
        """The two spend bars (§7), readable from the face:
        actual spend available on a scale of 0 to the tier's
        amount; and purchased non-expiring StegCoins in units
        of one full tier amount, presented in multiples 2X to
        5X, 5X the maximum the bar presents. Draws counted here
        are priced acts receipted at ratified prices
        (record_priced_act); a surface performing no priced
        acts draws zero, and says so in its spend block."""
        state = self._state()
        rec = self._asker(state, asker)
        spend = rec["spend"]
        tier = spend.get("tier")
        purchased = sum(f["stegcoin_credited"]
                        for f in spend["funding"]
                        if f.get("stegcoin_credited"))
        drawn = sum(d["amount"] for d in spend["priced_draws"])
        rate = self._conversion_rate(rec)
        tier_bar = {"kind": "tier_spend", "tier": tier,
                    "state": "NO_TIER_STANDING"}
        purchased_bar = {"kind": "purchased_stegcoin",
                         "balance_stegcoin": purchased,
                         "state": "NO_FUNDING_ACT",
                         "expiry": "none",
                         "terms": PURCHASED_STEGCOIN_TERMS}
        if tier in TIERS:
            amount = TIERS[tier]["amount"]
            tier_bar = {
                "kind": "tier_spend", "tier": tier,
                "state": "STANDING",
                "scale": "0 to the tier amount",
                "tier_amount": amount,
                "lanes": TIERS[tier]["lanes"],
                "drawn": drawn,
                "available": max(amount - drawn, 0),
                "fraction_available":
                    max(amount - drawn, 0) / amount}
            if rate:
                tier_units = amount * rate
                multiple = (purchased / tier_units
                            if tier_units else 0)
                purchased_bar = {
                    "kind": "purchased_stegcoin",
                    "state": "STANDING",
                    "balance_stegcoin": purchased,
                    "unit": "one full tier amount",
                    "tier_amount_stegcoin": tier_units,
                    "multiple": multiple,
                    "presentation": "multiples 2X to 5X; 5X "
                                    "the tier amount is the "
                                    "maximum presented",
                    "fraction_of_max": min(multiple, 5) / 5,
                    "expiry": "none",
                    "terms": PURCHASED_STEGCOIN_TERMS}
        return {"tier_bar": tier_bar,
                "purchased_bar": purchased_bar,
                "demo_enabled": purchased > 0,
                "demo_basis": "the converted download price "
                              "enables demo mode (§7)",
                "usage_face": self._usage_face(
                    rec, tier_bar, purchased_bar)}

    # ------------------------------------------------ usage face --

    @staticmethod
    def _fmt_amount(value):
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    @staticmethod
    def _fmt_ts(value):
        if not value:
            return None
        return _parse_ts(value).strftime(
            "%a %b %d, %I:%M %p UTC")

    @staticmethod
    def _window_draws(window, draws):
        """Split the spend record's draws at the window's
        bounds: the draws inside the current window, and the
        count standing outside it (earlier windows, or draws
        carrying no timestamp to attribute). Attribution is
        by the draw's own recorded moment — nothing is
        reassigned."""
        if not window:
            return [], len(draws)
        opened = _parse_ts(window.get("opened_at"))
        ends = (_parse_ts(window.get("ends_at"))
                if window.get("ends_at") else None)
        inside, outside = [], 0
        for d in draws:
            if not d.get("at"):
                outside += 1
                continue
            at = _parse_ts(d["at"])
            if at >= opened and (ends is None or at < ends):
                inside.append(d)
            else:
                outside += 1
        return inside, outside

    def _pace_verdict(self, tier, window, window_spent,
                      draws_in_window, draws_outside):
        """The verdict line (§12): one plain sentence, derived
        at query time from the window's spend against the
        window's elapsed fraction. Pace is the spent fraction
        divided by the elapsed fraction — nothing beyond that
        ratio is projected. Where the record cannot support
        a pace (no tier, no window end standing, no draw in
        the window, no time elapsed), the line says exactly
        that and names the missing leg, instead of a canned
        sentence."""
        evidence = {
            "source": "the asker's spend record, read at "
                      "query time; the same draws stand on "
                      "the asker's usage chain when Save "
                      "Locally stands",
            "draws_in_window": draws_in_window,
            "draws_outside_window": draws_outside}
        if tier not in TIERS:
            return {"state": "UNSUPPORTED",
                    "line": "No pace can be read: no tier "
                            "standing stands, so no window "
                            "stands.",
                    "evidence": {
                        **evidence,
                        "missing": "tier standing"}}
        amount = TIERS[tier]["amount"]
        evidence["tier_amount"] = amount
        evidence["spent_in_window"] = window_spent
        if not window:
            return {"state": "UNSUPPORTED",
                    "line": "No pace can be read: no tier "
                            "window stands on the record.",
                    "evidence": {**evidence,
                                 "missing": "window record"}}
        evidence["window_opened_at"] = window.get("opened_at")
        evidence["window_ends_at"] = window.get("ends_at")
        evidence["bounds_source"] = window.get("bounds_source")
        if not window.get("ends_at"):
            return {"state": "UNSUPPORTED",
                    "line": "No pace can be read yet: the "
                            "window's end does not stand on "
                            "the record — the act that opened "
                            "this window presented no end, and "
                            "this surface invents no term.",
                    "evidence": {**evidence,
                                 "missing": "window end"}}
        if draws_in_window == 0 or not window_spent:
            return {"state": "UNSUPPORTED",
                    "line": "No pace can be read yet: no "
                            "draw stands in the current "
                            "window, so there is no spend to "
                            "set against the window's "
                            "passage.",
                    "evidence": {**evidence,
                                 "missing": "a draw in the "
                                            "window"}}
        opened = _parse_ts(window["opened_at"])
        ends = _parse_ts(window["ends_at"])
        now = datetime.datetime.now(datetime.timezone.utc)
        span = (ends - opened).total_seconds()
        elapsed = ((now - opened).total_seconds() / span
                   if span > 0 else 0)
        if elapsed <= 0:
            return {"state": "UNSUPPORTED",
                    "line": "No pace can be read yet: the "
                            "window's opening stands at the "
                            "present moment, so none of it "
                            "has elapsed on the record.",
                    "evidence": {**evidence,
                                 "missing": "elapsed window "
                                            "time"}}
        elapsed = min(elapsed, 1.0)
        spent_fraction = window_spent / amount
        pace = spent_fraction / elapsed
        evidence.update({
            "spent_fraction": round(spent_fraction, 4),
            "elapsed_fraction": round(elapsed, 4),
            "pace": round(pace, 4),
            "pace_definition": "pace = the spent fraction "
                               "of the tier amount divided "
                               "by the elapsed fraction of "
                               "the window; a pace of 1.0 "
                               "spends the envelope exactly "
                               "as the window ends. Nothing "
                               "beyond that ratio is "
                               "projected.",
            "bands": "pace at or under 0.8 reads ahead; "
                     "over 0.8 and at or under 1.0 reads on "
                     "track; over 1.0 reads at risk"})
        spent_s = self._fmt_amount(window_spent)
        amount_s = self._fmt_amount(amount)
        pct = round(100 * elapsed)
        if window_spent >= amount:
            return {"state": "AT_RISK",
                    "line": f"The envelope for this window "
                            f"already stands spent: "
                            f"{spent_s} of {amount_s} drawn, "
                            f"with {100 - pct}% of the "
                            f"window still to run.",
                    "evidence": evidence}
        if pace <= 0.8:
            return {"state": "AHEAD",
                    "line": f"Ahead of the window: {spent_s} "
                            f"of {amount_s} spent, {pct}% of "
                            f"the window gone — at the pace "
                            f"on record, the envelope "
                            f"outlasts the window.",
                    "evidence": evidence}
        if pace <= 1.0:
            return {"state": "ON_TRACK",
                    "line": f"On track: {spent_s} of "
                            f"{amount_s} spent, {pct}% of "
                            f"the window gone — at the pace "
                            f"on record, you reach the "
                            f"window's end with room to "
                            f"spare.",
                    "evidence": evidence}
        return {"state": "AT_RISK",
                "line": f"At risk: {spent_s} of {amount_s} "
                        f"spent, only {pct}% of the window "
                        f"gone — at the pace on record, the "
                        f"envelope runs out before the "
                        f"window ends.",
                "evidence": evidence}

    def _selected_lanes(self, rec, window):
        """The lanes the asker has selected in the window, as
        named on their own usage chain's query receipts
        (after_query records the selection each query
        carried). Empty when no usage chain stands — the
        face then names the draws as its only lane basis."""
        cfg = rec.get("save_locally")
        if not cfg:
            return []
        try:
            entries = self._usage_chain(cfg)._read_all()
        except Exception:
            return []
        opened = (_parse_ts(window.get("opened_at"))
                  if window else None)
        ends = (_parse_ts(window.get("ends_at"))
                if window and window.get("ends_at") else None)
        lanes = []
        for e in entries:
            p = e.get("payload") or {}
            if p.get("kind") != "EOS_QUERY":
                continue
            if opened is not None:
                at = _parse_ts(p.get("asked_at"))
                if at < opened or (ends is not None
                                   and at >= ends):
                    continue
            for lane in p.get("lanes_selected") or []:
                if lane not in lanes:
                    lanes.append(lane)
        return lanes

    def _lane_segments(self, rec, window, in_window,
                       window_spent):
        """Bar 1 segmented by lane (§12), in the Grok
        specimen's form: each selected lane's share of the
        window spend, named with its amount. Lanes with no
        draw in the window are listed at zero, not omitted.
        Draws whose receipts name no lane stand as an
        unattributed segment, named as such — the segments
        always sum to the window spend they segment."""
        per_lane = {}
        unattributed = 0
        for d in in_window:
            if d.get("lane"):
                per_lane[d["lane"]] = (
                    per_lane.get(d["lane"], 0) + d["amount"])
            else:
                unattributed += d["amount"]
        selected = self._selected_lanes(rec, window)
        order = list(selected)
        for lane in per_lane:
            if lane not in order:
                order.append(lane)
        segments = []
        for lane in order:
            amt = per_lane.get(lane, 0)
            segments.append({
                "lane": lane, "amount": amt,
                "share": (amt / window_spent
                          if window_spent else 0)})
        if unattributed:
            segments.append({
                "lane": None,
                "label": "draws with no lane named on "
                         "their receipt",
                "amount": unattributed,
                "share": (unattributed / window_spent
                          if window_spent else 0)})
        total = sum(s["amount"] for s in segments)
        return {
            "window_spent": window_spent,
            "segments": segments,
            "sum_check": total == window_spent,
            "selected_lanes_basis": (
                "lanes named as selected on the asker's "
                "usage-chain query receipts in the window, "
                "with any further lanes named on the "
                "window's draws"
                if selected else
                "no usage-chain selections stand in the "
                "window; the lanes named on the window's "
                "draws only")}

    @staticmethod
    def _expiring_instruments(rec):
        """Any expiring instrument standing on the asker's
        record, found by scanning what the funding acts
        actually presented. The specimens carry resets as
        expiring inventory; this record carries none unless
        a funding act presented an expiry — and the face
        says which, plainly."""
        found = []
        for f in rec["spend"].get("funding") or []:
            expiry = (f.get("expires_at") or f.get("expiry")
                      or f.get("expires"))
            if expiry:
                found.append({"kind": "funding act",
                              "at": f.get("at"),
                              "source": f.get("source"),
                              "expires_at": expiry})
        return {
            "instruments": found,
            "statement": (
                "No expiring instruments stand on your "
                "record." if not found else
                f"{len(found)} expiring instrument(s) stand "
                f"on your record, named here."),
            "purchased_stegcoin_expires": False,
            "note": "the tier window's end resets the "
                    "window's allowance; it does not reach "
                    "purchased StegCoins, which do not "
                    "expire (§7)"}

    def _usage_face(self, rec, tier_bar, purchased_bar):
        """The usage face (§12): the verdict line, the
        window's terms, bar 1 segmented by lane, and the
        expiry standing — all derived at query time from
        the asker's record, in the consumer specimens'
        grammar with this record's content."""
        spend = rec["spend"]
        tier = spend.get("tier")
        window = spend.get("window")
        draws = spend.get("priced_draws") or []
        in_window, outside = self._window_draws(window, draws)
        window_spent = sum(d["amount"] for d in in_window)
        if window:
            window_face = {
                "state": "STANDING", "tier": tier,
                "opened_at": window.get("opened_at"),
                "ends_at": window.get("ends_at"),
                "ends_at_text": self._fmt_ts(
                    window.get("ends_at")),
                "bounds_source": window.get("bounds_source"),
                "past_windows": len(
                    spend.get("past_windows") or [])}
        else:
            window_face = {
                "state": "NO_WINDOW",
                "note": "no tier window stands on the "
                        "record"}
        return {
            "verdict": self._pace_verdict(
                tier, window, window_spent, len(in_window),
                outside),
            "window": window_face,
            "segments": self._lane_segments(
                rec, window, in_window, window_spent),
            "bar_total_drawn": tier_bar.get("drawn"),
            "expiring": self._expiring_instruments(rec),
            "purchased_terms": PURCHASED_STEGCOIN_TERMS}

    def record_priced_act(self, asker, amount, basis,
                          lane=None):
        """A priced act at a ratified price draws against the
        tier allotment (R-3 as reformulated in §7: selection
        and act together spend the envelope). Only ratified
        prices are recorded here — a service's own
        configuration figures are reported on their own face
        and never booked as envelope draws. The lane that
        performed the act is named on the draw when it is
        known, so the usage face can segment the window's
        spend by lane (§12); a draw whose lane is not named
        stands as unattributed on that face, never silently
        assigned. The draw dual-writes to the asker's usage
        chain when Save Locally stands (§4), so the user's
        own chain carries the same entry the face folds."""
        state = self._state()
        rec = self._asker(state, asker)
        draw = {"at": _now(), "amount": amount,
                "basis": basis, "lane": lane}
        rec["spend"]["priced_draws"].append(draw)
        self._save_state(state)
        self._receipt("priced_act_drawn", {
            "asker": asker, **draw})
        self.record_usage(asker, {"kind": "PRICED_ACT",
                                  **draw})

    # --------------------------------------------- vault hosting --

    def _connected_kv(self, rec, params):
        kv_id = (params.get("kv_id") or "").strip()
        if kv_id:
            return kv_id
        for cid in ("my-vault", "connect-kv"):
            detail = rec["unlocks"].get(cid) or {}
            if detail.get("kv_id"):
                return detail["kv_id"]
        return ""

    def vault_face_data(self, asker, kv_id):
        """The my-vault full-screen face, composed at query
        time from the vault's own service: standing, files,
        projections, posts, and the Assistant's rundown."""
        out = {"kv_id": kv_id}
        for key, path in (
                ("standing", "/api/kvs?viewer="
                 + urllib.parse.quote(asker)),
                ("files", "/api/files?kv_id="
                 + urllib.parse.quote(kv_id)),
                ("projections", "/api/projections?kv_id="
                 + urllib.parse.quote(kv_id)),
                ("posts", "/api/posts?kv_id="
                 + urllib.parse.quote(kv_id)),
                ("rundown", "/api/assistant/rundown?kv_id="
                 + urllib.parse.quote(kv_id))):
            res = _ws_call("GET", path)
            if key == "standing" and res["ok"]:
                out["standing"] = next(
                    (k for k in res["result"].get("kvs", [])
                     if k.get("kv_id") == kv_id),
                    {"kv_id": kv_id, "standing": "NOT_SEEN"})
            else:
                out[key] = (res["result"] if res["ok"] else
                            {"unavailable":
                             res["failed_predicate"]})
        return out

    def ws_express(self, act_id, asker, params):
        """Express a workspace necessity: the governed act
        behind the workspace card, performed by the workspace
        service and receipted here as a crossing."""
        res = _ws_call("POST", "/api/workspace/express",
                       params)
        if not res["ok"]:
            return {"ok": False, "standing": "REFUSED",
                    "failed_predicate": res["failed_predicate"]}
        self._receipt("workspace_expressed", {
            "act_id": act_id, "asker": asker, "at": _now()})
        self.record_usage(asker, {
            "kind": "WORKSPACE_EXPRESSED", "at": _now()})
        return {"ok": True, "standing": "EXPRESSED",
                "result": res["result"]}

    def ws_ask_across(self, act_id, asker, params):
        """Ask across several vaults at once; the ask receipts
        on each vault's chain at the service, and the crossing
        receipts here."""
        res = _ws_call("POST", "/api/ask_across", params)
        if not res["ok"]:
            return {"ok": False, "standing": "REFUSED",
                    "failed_predicate": res["failed_predicate"]}
        self._receipt("ask_across", {
            "act_id": act_id, "asker": asker, "at": _now()})
        self.record_usage(asker, {
            "kind": "ASK_ACROSS", "at": _now()})
        return {"ok": True, "standing": "ANSWERED",
                "result": res["result"]}

    # --------------------------------------------------- activity --

    def _chain_dir(self):
        return os.path.dirname(self.state_path)

    def _app_chain_entries(self):
        """The app chain's entries, read fresh from its file
        at query time — the same record every act of this app
        receipts onto (state/kv_assistant_chain.jsonl)."""
        path = os.path.join(self._chain_dir(),
                            "kv_assistant_chain.jsonl")
        if not os.path.exists(path):
            return []
        out = []
        with open(path) as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except Exception:
                        continue
        return out

    def _refusal_chain(self):
        """The query-refusal chain: refused queries receipt
        here, with their failed predicates (query_surface)."""
        return UsageChain(os.path.join(
            self._chain_dir(), "query_refusals.jsonl"))

    @staticmethod
    def _short_question(question):
        q = " ".join(str(question or "").split())
        if len(q) > 90:
            q = q[:87].rstrip() + "…"
        return q

    @classmethod
    def _question_line(cls, question, standing):
        q = cls._short_question(question)
        if standing == "DETERMINED":
            return (f'You asked "{q}" — answered from a '
                    f'determination standing on the chamber '
                    f'record.')
        if standing == "DEFINED":
            return (f'You asked "{q}" — answered from EOS\'s '
                    f'standing definitions.')
        if standing == "OPEN":
            return (f'You asked "{q}" — no determination '
                    f'stands on it yet; it stands as an open '
                    f'matter.')
        if standing == "OFF_RECORD":
            return (f'You asked "{q}" — answered with Hive '
                    f'off: fresh, with zero attribution to the '
                    f'shared record.')
        if standing == "NATIVE":
            return (f'You asked "{q}" — answered from EOS\'s '
                    f'own standing.')
        return f'You asked "{q}" — answered ({standing}).'

    @staticmethod
    def _card_title(card_id):
        card = CARD_BY_ID.get(card_id or "")
        return card["title"] if card else (card_id or "a card")

    @classmethod
    def _act_line(cls, kind, f):
        """One plain-language line for one act, from the
        act's own fields. An act kind with no rendering here
        still renders — named in plain words as standing on
        the record — never silently dropped."""
        if kind in ("ask_answered", "EOS_QUERY"):
            return cls._question_line(f.get("question"),
                                      f.get("standing"))
        if kind == "QUERY_REFUSAL":
            return (f'You asked '
                    f'"{cls._short_question(f.get("question"))}"'
                    f' — EOS refused, and the refusal itself '
                    f'stands on the record.')
        if kind == "card_declined":
            return (f'You were offered the '
                    f'{cls._card_title(f.get("card_id"))} card '
                    f'and chose not to proceed — nothing '
                    f'changed.')
        if kind in ("card_unlocked", "CARD_UNLOCKED"):
            if f.get("card_id") == "hive":
                return (f'You set your Hive preference to '
                        f'{f.get("mode", "on")} — your queries '
                        f'now run that way.')
            return (f'You proceeded on the '
                    f'{cls._card_title(f.get("card_id"))} card '
                    f'— it stands unlocked.')
        if kind in ("card_read", "CARD_READ"):
            return (f'You opened the '
                    f'{cls._card_title(f.get("card_id"))} card '
                    f'and read the standing of '
                    f'{f.get("kv_id", "your vault")} from its '
                    f'own record.')
        if kind in ("save_locally_configured",
                    "SAVE_LOCALLY_CONFIGURED"):
            door = ("your SKAP Vault" if f.get("door") == "skap"
                    else "your own credentials")
            return (f'You turned on Save Locally — your '
                    f'usage record now lives in your own '
                    f'storage, reached through {door}.')
        if kind == "standing_established":
            return ("Your standing in EOS was established — "
                    "the app knows you from the record now.")
        if kind in ("envelope_funded", "ENVELOPE_FUNDED"):
            return (f'Your envelope was funded: '
                    f'{f.get("price_paid")} '
                    f'{f.get("currency", "USD")} paid, '
                    f'{f.get("stegcoin_credited")} StegCoin '
                    f'credited.')
        if kind == "priced_act_drawn":
            return (f'A priced act drew {f.get("amount")} '
                    f'from your envelope — {f.get("basis")}.')
        if kind in ("vault_entered", "VAULT_ENTERED"):
            return (f'A new vault was stood up: '
                    f'{f.get("kv_id")} '
                    f'({f.get("kv_class", "MyKV")}).')
        if kind == "eos_connected":
            return (f'EOS connected to {f.get("kv_id")}, '
                    f'through the connection you already stand '
                    f'in.')
        if kind == "workspace_eos_enabled":
            return (f'EOS was enabled inside StegWS for '
                    f'{f.get("kv_id")}.')
        if kind in ("workspace_expressed",
                    "WORKSPACE_EXPRESSED"):
            return ("You expressed a workspace necessity — "
                    "EOS acted across your vaults.")
        if kind in ("ask_across", "ASK_ACROSS"):
            return ("You asked across several of your "
                    "vaults at once.")
        if kind == "act_through":
            return (f'Business was handled for '
                    f'{f.get("kv_id")} through your '
                    f'connection.')
        if kind == "install_capability":
            return ("EOS's own capability was installed — "
                    "the first entries on this app's record.")
        if kind in ("activity_dismissed", "ACTIVITY_DISMISSED"):
            return ("You dismissed the Activity card — it "
                    "stays out of your deck until something "
                    "new happens.")
        return f'An act stands on the record: {kind}.'

    def _activity_items(self, asker):
        """The recent acts, merged from the chains the app
        already keeps — the app chain, the query-refusal
        chain, and the asker's own usage chain when Save
        Locally stands — read fresh at query time. There is
        no activity store; this fold is the log. The app
        chain writes each act as a pair (assistant/member
        sides) plus a watch echo; the fold renders one line
        per act. An act dual-written to the user's usage
        chain collapses into one line carrying both sources
        as its evidence."""
        items = []

        def add(source, seq, hash_, ts, kind, fields):
            items.append({
                "source": source, "seq": seq, "hash": hash_,
                "ts": _parse_ts(ts), "at": ts, "kind": kind,
                "fields": fields,
                "key": (kind.lower(),
                        fields.get("card_id")
                        or fields.get("question")
                        or fields.get("kv_id") or "")})

        seen_pairs = set()
        for e in self._app_chain_entries():
            kind = e.get("kind") or ""
            if kind == "watch_event":
                continue  # the echo of an act, not the act
            if e.get("asker") and e["asker"] != asker:
                continue
            pair_key = (kind, e.get("act_id"))
            if e.get("act_id"):
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)
            elif e.get("side") == "member":
                continue  # the member side of a pair
            add("app_chain", e.get("seq"), e.get("hash"),
                e.get("at") or e.get("ts"), kind, e)

        for e in self._refusal_chain()._read_all():
            p = e.get("payload") or {}
            req = p.get("request") or {}
            if req.get("asker") and req["asker"] != asker:
                continue
            fields = {"question": req.get("question"),
                      "failed_predicate":
                          p.get("failed_predicate")}
            add("query_refusal_chain", e.get("seq"),
                e.get("hash"), p.get("refused_at"),
                p.get("kind") or "QUERY_REFUSAL", fields)

        state = self._state()
        cfg = self._asker(state, asker)["save_locally"]
        if cfg:
            for e in self._usage_chain(cfg)._read_all():
                p = e.get("payload") or {}
                add("usage_chain", e.get("seq"), e.get("hash"),
                    p.get("at") or p.get("asked_at"),
                    p.get("kind") or "", p)

        items.sort(key=lambda it: (it["ts"], it["seq"] or 0),
                   reverse=True)
        merged = []
        for it in items:
            twin = None
            for kept in merged:
                if kept["key"] == it["key"] and abs(
                        (kept["ts"] - it["ts"]).total_seconds()
                ) <= 10:
                    twin = kept
                    break
            if twin is None:
                merged.append(it)
            else:
                twin.setdefault("also_on", []).append(
                    {"source": it["source"], "seq": it["seq"],
                     "hash": it["hash"]})
        lines = []
        for it in merged[:ACTIVITY_LINE_CAP]:
            line = {"text": self._act_line(it["kind"],
                                           it["fields"]),
                    "at": it["at"],
                    "evidence": {"source": it["source"],
                                 "seq": it["seq"],
                                 "hash": it["hash"]}}
            if it["fields"].get("failed_predicate"):
                line["evidence"]["failed_predicate"] = \
                    it["fields"]["failed_predicate"]
            if it.get("also_on"):
                line["evidence"]["also_on"] = it["also_on"]
            lines.append(line)
        return lines, merged

    def _standing_items(self):
        """What stands, on the same face as what happened:
        the chamber's open matters, and the reopening
        conditions still waiting on evidence — each read at
        query time, and a leg that cannot be read is named
        unavailable on the face, never omitted."""
        items = []
        try:
            docket = self.app.docket()
            open_matters = [m for m in docket.get("matters", [])
                            if m.get("state") == "OPEN"]
            count = docket.get("open", len(open_matters))
            text = (f"{count} question"
                    f"{'' if count == 1 else 's'} "
                    f"{'is' if count == 1 else 'are'} still "
                    f"open in the Knowledge Chamber — no "
                    f"determination stands on "
                    f"{'it' if count == 1 else 'them'} yet."
                    if count else
                    "No questions stand open in the Knowledge "
                    "Chamber — everything asked stands "
                    "determined.")
            items.append({
                "kind": "open_matters", "state": "STANDING",
                "count": count, "text": text,
                "matters": [{"matter_id": m.get("matter_id"),
                             "question": m.get("question")}
                            for m in open_matters]})
        except Exception as exc:
            items.append({
                "kind": "open_matters", "state": "UNAVAILABLE",
                "failed_predicate":
                    "chamber_docket_unreadable:"
                    + type(exc).__name__,
                "text": "The Knowledge Chamber's docket could "
                        "not be read just now — that leg is "
                        "named unavailable here, not passed "
                        "over."})
        base = os.environ.get("EOS_CONTINUITY_SEARCH_URL",
                              CONTINUITY_SEARCH_URL)
        res = _http_get_json(base.rstrip("/")
                             + "/reopening/match")
        if not res["ok"]:
            items.append({
                "kind": "reopening_conditions",
                "state": "UNAVAILABLE",
                "failed_predicate": res["failed_predicate"],
                "text": "The reopening conditions standing "
                        "on the ecosystem's chains could not "
                        "be read just now — the search "
                        "service did not answer, and that leg "
                        "is named unavailable here, not passed "
                        "over."})
        else:
            result = res["result"]
            standing = result.get("standing") or []
            counts = result.get("counts") or {}
            conds = []
            for recd in standing:
                subj = recd.get("subject") or {}
                conds.append({
                    "text": (
                        f'A reopening condition still stands '
                        f'on the {subj.get("chain")} chain '
                        f'(entry {subj.get("seq")}): '
                        f'{recd.get("condition")}'),
                    "condition": recd.get("condition"),
                    "evidence": {
                        "chain": subj.get("chain"),
                        "seq": subj.get("seq"),
                        "hash": subj.get("hash")}})
            items.append({
                "kind": "reopening_conditions",
                "state": "STANDING",
                "count": len(standing),
                "matched_count": counts.get("matched"),
                "text": (
                    f"{len(standing)} reopening condition"
                    f"{'' if len(standing) == 1 else 's'} "
                    f"still "
                    f"{'stands' if len(standing) == 1 else 'stand'} "
                    f"unmatched — the evidence that would "
                    f"reopen "
                    f"{'it' if len(standing) == 1 else 'them'} "
                    f"has not landed yet."
                    if standing else
                    "No reopening conditions stand unmatched "
                    "on the ecosystem's chains."),
                "conditions": conds})
        return items

    def activity(self, asker):
        """The Activity face (GET /activity.json): the recent
        record in plain language, the standing items on the
        same face, the dismissal control with its record
        sentence, and the chains' evidence underneath —
        never as the headline."""
        state = self._state()
        rec = self._asker(state, asker)
        lines, _merged = self._activity_items(asker)
        evidence = {}
        try:
            rep = self.app.replay()
            evidence["app_chain"] = rep.get("app")
        except Exception as exc:
            evidence["app_chain"] = {
                "verdict": "UNREAD",
                "failed_predicate":
                    "app_chain_replay_unreadable:"
                    + type(exc).__name__}
        cfg = rec["save_locally"]
        if cfg:
            evidence["usage_chain"] = \
                self._usage_chain(cfg).replay()
        else:
            evidence["usage_chain"] = {"state": "UNCONFIGURED"}
        evidence["query_refusal_chain"] = \
            self._refusal_chain().replay()
        return {
            "asker": asker, "generated_at": _now(),
            "heading": "Recent",
            "lines": lines,
            "standing_items": self._standing_items(),
            "control": {
                "dismissed": self._activity_dismissed_now(
                    asker, rec),
                "action": "POST /cards/proceed "
                          "{card_id: activity, proceed: true} "
                          "dismisses this card from the deck "
                          "until new activity lands",
                "record_sentence": ACTIVITY_RECORD_SENTENCE},
            "evidence": evidence}

    # --------------------------------------- activity dismissal --

    def _activity_latest_marks(self, asker):
        """The newest act marks on each chain the dismissal
        is measured against. The dismissal's own entries and
        the watch echoes are not new activity — they are the
        dismissal itself."""
        app_seq = 0
        seen_pairs = set()
        for e in self._app_chain_entries():
            kind = e.get("kind") or ""
            if kind in ("watch_event", "activity_dismissed"):
                continue
            if e.get("asker") and e["asker"] != asker:
                continue
            if e.get("act_id"):
                if (kind, e["act_id"]) in seen_pairs:
                    continue
                seen_pairs.add((kind, e["act_id"]))
            elif e.get("side") == "member":
                continue
            app_seq = max(app_seq, e.get("seq") or 0)
        state = self._state()
        cfg = self._asker(state, asker)["save_locally"]
        usage_seq = 0
        if cfg:
            for e in self._usage_chain(cfg)._read_all():
                if (e.get("payload") or {}).get(
                        "kind") == "ACTIVITY_DISMISSED":
                    continue
                usage_seq = max(usage_seq, e.get("seq") or 0)
        return app_seq, usage_seq

    def _activity_dismissed_now(self, asker, rec=None):
        """Dismissed, and nothing newer has landed: the card
        stays out of the default deck view. Any act after
        the dismissal point — on the app chain or in the
        user's own usage chain — brings it back."""
        if rec is None:
            state = self._state()
            rec = self._asker(state, asker)
        d = rec.get("activity_dismissed")
        if not d:
            return False
        app_seq, usage_seq = self._activity_latest_marks(asker)
        return (app_seq <= (d.get("through_app_seq") or 0)
                and usage_seq <= (d.get("through_usage_seq")
                                  or 0))

    def _proceed_activity(self, act_id, asker):
        """Proceed on the Activity card is the dismissal: a
        governed act, receipted on the app chain and in the
        user's usage chain when Save Locally stands, which
        hides the card's presentation from the default deck
        view until new activity lands. It deletes nothing —
        the record is append-only, and this dismissal is
        itself an entry on it."""
        self._receipt("activity_dismissed", {
            "act_id": act_id, "asker": asker, "at": _now(),
            "effect": "presentation only: the Activity card "
                      "leaves the default deck view until new "
                      "activity lands; no entry is deleted"})
        self.record_usage(asker, {
            "kind": "ACTIVITY_DISMISSED", "at": _now()})
        app_seq, usage_seq = self._activity_latest_marks(asker)
        state = self._state()
        rec = self._asker(state, asker)
        rec["activity_dismissed"] = {
            "at": _now(), "through_app_seq": app_seq,
            "through_usage_seq": usage_seq}
        self._save_state(state)
        return {"ok": True, "standing": "DISMISSED",
                "card_id": "activity",
                "eos_message": (
                    "The Activity card is dismissed, and the "
                    "dismissal is receipted. It stays out of "
                    "your deck until something new happens. "
                    + ACTIVITY_RECORD_SENTENCE)}

    # ------------------------------------------------------ deck --

    def deck(self, asker):
        state = self._state()
        rec = self._asker(state, asker)
        unlocked = set(rec["unlocks"].keys())
        if rec["save_locally"]:
            unlocked.add("save-locally")
        cards = []
        dismissed_cards = []
        for card in CARDS:
            c = dict(card)
            missing = [r for r in card["requires"]
                       if r not in unlocked]
            if card["card_id"] == "save-locally":
                c.update(self.save_locally_card(asker))
            elif card["card_id"] == "activity":
                # The card's face is the record itself: the
                # recent lines and the standing items ride on
                # the card, not behind a further door. A
                # dismissed card with nothing newer stands
                # out of the default view — listed under
                # dismissed_cards, its state on the face of
                # the deck's answer, never silently gone.
                face = self.activity(asker)
                c["recent_lines"] = face["lines"]
                c["standing_items"] = face["standing_items"]
                c["record_sentence"] = \
                    ACTIVITY_RECORD_SENTENCE
                if self._activity_dismissed_now(asker, rec):
                    c["state"] = "DISMISSED"
                    c["dismissed"] = rec["activity_dismissed"]
                    dismissed_cards.append(c)
                    continue
                c["state"] = "STANDING"
            elif missing:
                c["state"] = "SEALED"
                c["sealed_by"] = missing
            elif card["card_id"] in unlocked:
                c["state"] = "STANDING"
            else:
                c["state"] = "AVAILABLE"
            detail = rec["unlocks"].get(card["card_id"]) or {}
            if detail.get("kv_id"):
                c["kv_id"] = detail["kv_id"]
            cards.append(c)
        return {"asker": asker, "cards": cards,
                "dismissed_cards": dismissed_cards,
                "standing": rec["standing"],
                "bars": self.bars(asker)}

    # ------------------------------------------------- selection --

    def select_card(self, asker, card_id):
        """Selecting a card executes nothing. It opens the EOS
        chat: the details EOS states, and the proceed question.
        The card's terms stand on its face before any consent."""
        card = CARD_BY_ID.get(card_id)
        if card is None:
            return {"ok": False, "error": "unknown_card",
                    "card_id": card_id}
        state = self._state()
        rec = self._asker(state, asker)
        unlocked = set(rec["unlocks"].keys())
        if rec["save_locally"]:
            unlocked.add("save-locally")
        missing = [r for r in card["requires"]
                   if r not in unlocked]
        if missing:
            return {"ok": False, "standing": "SEALED",
                    "card_id": card_id, "sealed_by": missing,
                    "eos_message": (
                        "That card is sealed until "
                        + ", ".join(missing)
                        + " stands. Its terms are on its face; "
                          "nothing about it is hidden, and "
                          "selecting what it depends on is the "
                          "way through.")}
        out = {"ok": True, "standing": "AWAITING_PROCEED",
               "card_id": card_id, "title": card["title"],
               "terms": card["terms"],
               "fields": card["fields"],
               "eos_message": card["details"],
               "question": "Proceed, or not?"}
        if card_id == "activity":
            # Selecting the Activity card shows the log
            # itself: proceed on it is the dismissal, so the
            # face it dismisses stands in front of the user
            # at the moment of the choice.
            out["activity"] = self.activity(asker)
            out["question"] = ("Dismiss this card until "
                               "something new happens, or not?")
        return out

    def proceed_card(self, act_id, asker, card_id, proceed,
                     params=None):
        """The user's answer is the governed act. Proceed:
        the unlock executes and receipts on the app chain and,
        when Save Locally stands, in the user's own usage
        chain. Not: nothing changes, and the decline receipts
        the same way — declining is free, and its record is
        part of the user's record too."""
        params = params or {}
        card = CARD_BY_ID.get(card_id)
        if card is None:
            return {"ok": False, "error": "unknown_card",
                    "card_id": card_id}
        if not proceed:
            self._receipt("card_declined", {
                "act_id": act_id, "asker": asker,
                "card_id": card_id, "at": _now()})
            self.record_usage(asker, {
                "kind": "CARD_DECLINED", "at": _now(),
                "card_id": card_id})
            return {"ok": True, "standing": "DECLINED",
                    "card_id": card_id,
                    "eos_message": "Noted, and receipted. "
                                   "Nothing has changed."}
        if card_id == "activity":
            return self._proceed_activity(act_id, asker)
        if card_id == "save-locally":
            return self._proceed_save_locally(act_id, asker,
                                              params)
        if card_id == "connect-kv":
            kv_id = (params.get("kv_id") or "").strip()
            if not kv_id:
                return {"ok": False, "standing": "REFUSED",
                        "card_id": card_id,
                        "failed_predicate":
                            "card_field_missing:kv_id"}
            res = self.app.connect(act_id, asker, kv_id)
            self._mark_unlocked(asker, card_id,
                                {"kv_id": kv_id})
            self.record_usage(asker, {
                "kind": "CARD_UNLOCKED", "at": _now(),
                "card_id": card_id, "kv_id": kv_id})
            return {"ok": True, "standing": "UNLOCKED",
                    "card_id": card_id, "result": res,
                    "eos_message": "Connected, and receipted "
                                   "on both chains."}
        if card_id == "usage-history":
            card_now = self.save_locally_card(asker)
            return {"ok": True, "standing": "READ",
                    "card_id": card_id, "usage": card_now,
                    "eos_message": "Your usage record, read "
                                   "from your storage at query "
                                   "time."}
        if card_id == "hive":
            mode = (params.get("mode") or "on").lower()
            if mode not in ("on", "off"):
                return {"ok": False, "standing": "REFUSED",
                        "card_id": card_id,
                        "failed_predicate":
                            "card_field_invalid:mode"}
            self._mark_unlocked(asker, card_id, {"mode": mode})
            self._receipt("card_unlocked", {
                "act_id": act_id, "asker": asker,
                "card_id": card_id, "mode": mode, "at": _now()})
            self.record_usage(asker, {
                "kind": "CARD_UNLOCKED", "at": _now(),
                "card_id": card_id, "mode": mode})
            return {"ok": True, "standing": "UNLOCKED",
                    "card_id": card_id, "mode": mode,
                    "eos_message": f"Hive preference recorded: "
                                   f"{mode}. The chat toggle "
                                   f"still sets each query as "
                                   f"you send it."}
        if card_id == "new-vault":
            handle = (params.get("handle") or "").strip()
            kv_class = (params.get("kv_class")
                        or "MyKV").strip()
            if not handle:
                return {"ok": False, "standing": "REFUSED",
                        "card_id": card_id,
                        "failed_predicate":
                            "card_field_missing:handle"}
            if kv_class not in KV_CLASSES:
                return {"ok": False, "standing": "REFUSED",
                        "card_id": card_id,
                        "failed_predicate":
                            "card_field_invalid:kv_class"}
            body = {"handle": handle, "kv_class": kv_class}
            if params.get("location_id"):
                body["location_id"] = params["location_id"]
            res = _ws_call("POST", "/api/enter", body)
            if not res["ok"]:
                return {"ok": False, "standing": "REFUSED",
                        "card_id": card_id,
                        "failed_predicate":
                            res["failed_predicate"]}
            result = res["result"]
            kv_id = result.get("kv_id") or ""
            self._mark_unlocked(asker, card_id,
                                {"kv_id": kv_id,
                                 "kv_class": kv_class})
            self._receipt("vault_entered", {
                "act_id": act_id, "asker": asker,
                "kv_id": kv_id, "kv_class": kv_class,
                "at": _now()})
            self.record_usage(asker, {
                "kind": "VAULT_ENTERED", "at": _now(),
                "kv_id": kv_id, "kv_class": kv_class})
            return {"ok": True, "standing": "UNLOCKED",
                    "card_id": card_id, "result": result,
                    "eos_message": (
                        "The vault stands as the service "
                        "answered; entering again opens it, "
                        "never installs a second. Its answer "
                        "rides with this receipt.")}
        if card_id in ("my-vault", "communications",
                       "workspace", "vault-storage"):
            state = self._state()
            rec = self._asker(state, asker)
            kv_id = self._connected_kv(rec, params)
            if not kv_id:
                return {"ok": False, "standing": "REFUSED",
                        "card_id": card_id,
                        "failed_predicate":
                            "card_field_missing:kv_id"}
            return self._proceed_hosted(act_id, asker, card_id,
                                        kv_id)
        return {"ok": False, "error": "unhandled_card",
                "card_id": card_id}

    def _proceed_hosted(self, act_id, asker, card_id, kv_id):
        """Proceed on a hosted card: the reads the card exists
        for, derived at query time from the vault's own
        service, receipted here and in the user's usage chain
        when Save Locally stands."""
        q = urllib.parse.quote(kv_id)
        qa = urllib.parse.quote(asker)
        reads = {}
        if card_id == "my-vault":
            reads["vault"] = self.vault_face_data(asker, kv_id)
        elif card_id == "communications":
            for key, path in (
                    ("knocks", f"/api/knocks?kv_id={q}"),
                    ("notifications",
                     f"/api/notifications?kv_id={q}"),
                    ("feed", f"/api/posts/all?viewer={q}")):
                res = _ws_call("GET", path)
                reads[key] = (res["result"] if res["ok"] else
                              {"unavailable":
                               res["failed_predicate"]})
        elif card_id == "workspace":
            res = _ws_call("GET", "/api/workspace")
            reads["workspace"] = (
                res["result"] if res["ok"] else
                {"unavailable": res["failed_predicate"]})
            res = _ws_call("GET", f"/api/kvs?viewer={qa}")
            reads["kvs"] = (
                res["result"] if res["ok"] else
                {"unavailable": res["failed_predicate"]})
        elif card_id == "vault-storage":
            res = _ws_call("GET", "/api/locations")
            reads["locations"] = (
                res["result"] if res["ok"] else
                {"unavailable": res["failed_predicate"]})
        self._mark_unlocked(asker, card_id, {"kv_id": kv_id})
        self._receipt("card_read", {
            "act_id": act_id, "asker": asker,
            "card_id": card_id, "kv_id": kv_id, "at": _now()})
        self.record_usage(asker, {
            "kind": "CARD_READ", "at": _now(),
            "card_id": card_id, "kv_id": kv_id})
        out = {"ok": True, "standing": "READ",
               "card_id": card_id, "kv_id": kv_id,
               "reads": reads,
               "eos_message": "Read at query time from the "
                              "record itself."}
        if card_id == "my-vault":
            out["face"] = (f"/vault?kv_id={q}&asker={qa}")
            out["eos_message"] = (
                "Your vault's standing, read from its own "
                "chain. Its full-screen face is at the face "
                "path with this answer.")
        return out

    def _mark_unlocked(self, asker, card_id, detail):
        state = self._state()
        rec = self._asker(state, asker)
        rec["unlocks"][card_id] = {"at": _now(), **detail}
        self._save_state(state)

    def _proceed_save_locally(self, act_id, asker, params):
        storage_path = (params.get("storage_path")
                        or "").strip()
        door = (params.get("door") or "").strip().lower()
        if not storage_path or not os.path.isabs(storage_path):
            return {"ok": False, "standing": "REFUSED",
                    "card_id": "save-locally",
                    "failed_predicate":
                        "card_field_invalid:storage_path_must_"
                        "be_absolute"}
        if door not in ("skap", "own_credentials"):
            return {"ok": False, "standing": "REFUSED",
                    "card_id": "save-locally",
                    "failed_predicate":
                        "card_field_invalid:door_must_be_skap_"
                        "or_own_credentials"}
        os.makedirs(storage_path, exist_ok=True)
        cfg = {"storage_path": storage_path, "door": door,
               "configured_at": _now(),
               "credential_handling": (
                   "SKAP Vault: the credential stands deposited "
                   "in the user's own SKAP Vault; EOS holds no "
                   "credential and accesses per act under "
                   "warrant"
                   if door == "skap" else
                   "own credentials: the user maintains their "
                   "own credentials and grants EOS scoped "
                   "access to this location; EOS holds no "
                   "credential")}
        # The first entry written to the user's storage is the
        # configuration itself: the feature proves itself in
        # the act of being turned on.
        chain = self._usage_chain(cfg)
        first = chain.append({
            "kind": "SAVE_LOCALLY_CONFIGURED", "at": _now(),
            "asker": asker, "storage_path": storage_path,
            "door": door,
            "credential_handling": cfg["credential_handling"],
            "terms": CARD_BY_ID["save-locally"]["terms"]})
        state = self._state()
        rec = self._asker(state, asker)
        rec["save_locally"] = cfg
        rec["unlocks"]["save-locally"] = {"at": _now()}
        self._save_state(state)
        self._receipt("save_locally_configured", {
            "act_id": act_id, "asker": asker, "door": door,
            "storage_path": storage_path,
            "first_usage_entry": {"seq": first["seq"],
                                  "hash": first["hash"]}})
        return {"ok": True, "standing": "UNLOCKED",
                "card_id": "save-locally",
                "usage_receipt": {"seq": first["seq"],
                                  "hash": first["hash"]},
                "eos_message": (
                    "Save Locally stands. The first entry in "
                    "your usage chain is this configuration "
                    "itself, and every interaction from here is "
                    "written there as it happens. "
                    + ("Under the SKAP door the credential "
                       "stands in your vault; I hold nothing "
                       "and reach the storage only per act "
                       "under warrant."
                       if door == "skap" else
                       "Under your own credentials the grant is "
                       "scoped to this location, and revoking "
                       "it ends my access with real effect."))}

    # ------------------------------------------------------ spend --

    @staticmethod
    def spend_block(paid_limit=None, declared_draw=None):
        """The query's spend envelope, on the answer's face:
        the limit is the amount the user has paid for; the
        draw is the priced acts the query performed. This
        surface performs no priced acts at its current grade,
        so its draw is zero and stated as such; the envelope
        binds priced deliberation at its admission (the
        query surface refuses a declared draw above the paid
        limit, receipted)."""
        return {
            "limit": paid_limit,
            "limit_basis": "the amount the user has paid for "
                           "(their tier amount for the "
                           "window), drawn at the ratified "
                           "metric",
            "declared_draw": declared_draw,
            "drawn": 0,
            "drawn_basis": "this surface performed no priced "
                           "acts at its current grade; priced "
                           "lane deliberation binds the "
                           "envelope when it is admitted",
            "standing": "WITHIN",
            "cap_behavior": "fail-closed and receipted: work "
                            "already landed stands, the "
                            "unexplored remainder is named, "
                            "nothing is silently truncated; "
                            "an envelope burned without a "
                            "determination grades the routing "
                            "layer, not the user"}
