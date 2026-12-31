#!/usr/bin/env python3
"""The EOS app — standing service (port 8828).

The inversion of StegWS: EOS is the tenant. The face renders, at
query time, the chamber's docket (determined + open), the
standing rundown, and the member vaults as cards in EOS's deck.
POST /ask is the ask door: an answer is served from a
determination or named OPEN with its matter.
"""

import json
import os
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

HOME = "/home/hatch"
PKG = (f"{HOME}/workspace/sdk-capability-build/stegverse/"
       "kv_assistant")
sys.path.insert(0, PKG)
sys.path.insert(0, f"{HOME}/workspace/sdk-capability-build/"
                   "stegverse")

from chamber import Chamber          # noqa: E402
from eos_app import EOSApp           # noqa: E402

sys.path.insert(0, f"{HOME}/workspace/anchor-service")
import anchor_chain as ANCHOR        # noqa: E402
ANCHOR_HTTP_DIR = os.environ.get(
    "ANCHOR_HTTP_DIR",
    str(Path(__file__).resolve().parents[2] / "anchor-chain" / "http"))
if not os.path.isdir(ANCHOR_HTTP_DIR):
    raise RuntimeError("ANCHOR_HTTP_DIR must point to the installed route module")
sys.path.insert(0, ANCHOR_HTTP_DIR)
from anchor_http import (READ_ROUTES, WRITE_ROUTES, content_length,
                         host_routes as create_anchor_routes)  # noqa: E402
ANCHOR_HTTP = create_anchor_routes(ANCHOR)

sys.path.insert(0, f"{HOME}/workspace/eos-app")
from query_surface import QuerySurface  # noqa: E402
import filing_gate as GATE            # noqa: E402
import v2_surface                     # noqa: E402
from v2_surface import V2Surface      # noqa: E402
from crossing import Crossings        # noqa: E402

sys.path.insert(0, f"{HOME}/workspace/media-poc")
import media_chain as MEDIA          # noqa: E402

MEDIA_HLS = f"{HOME}/workspace/media-poc/hls"
MEDIA_FRAMES = f"{HOME}/workspace/media-poc/frames"
MEDIA_SRC = f"{HOME}/workspace/media-poc/media-src"
MEDIA_PACKAGES = f"{HOME}/workspace/media-poc/packages"


def media_face():
    rep = MEDIA.replay()
    ready = rep.get("verdict") == "MATCH"
    state = ("READY - chain replay MATCH, " + str(rep.get("entries")) +
             " entries, head " +
             str(rep.get("terminal_anchor"))[:16] + "...") if ready else \
            ("NOT READY - chain replay " + str(rep.get("verdict")) +
             ": " + str(rep.get("problem")))
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            "<title>StegVerse Receipted Media - proof of concept</title>"
            "</head><body>"
            "<h1>Receipted Media - proof of concept</h1>"
            f"<p><strong>Readiness: {state}</strong></p>"
            "<p>Each work stands as a media entry: its content digest, "
            "a manifest of per-segment digests, an attribution set, and "
            "a posted view price. A play opens a receipt; every media "
            "segment is digest-verified at the destination and "
            "receipted; completion settles the view price across the "
            "attribution set by derivation. A play's payment standing "
            "is SETTLED only when a settled crossing on an ecosystem "
            "rail is bound to it (POST /media/settle); otherwise it "
            "stands at NONE, stated on its face. This is a proof of "
            "concept running at specimen scale.</p>"
            "<p><a href='/media/player'>Open the player</a></p>"
            "<h2>Doors</h2>"
            "<p>GET /media/entries - the registered works. "
            "GET /media/chain - the full chain for independent "
            "recomputation. GET /media/verify?digest=&lt;sha256&gt; - "
            "the entry carrying a work's digest. POST /media/play "
            "{entry_id, viewer_ref}; POST /media/segment {play_id, "
            "seg, sha256, bytes}; POST /media/complete {play_id}; "
            "POST /media/settle {play_id, payment_ref}.</p>"
            "<h2>Replay rule</h2>"
            "<p>Each entry's hash is SHA-256 over the canonical JSON "
            "of {seq, prev, payload}: keys sorted, separators "
            "(',',':'), UTF-8. The first entry's prev is the string "
            "GENESIS; every later entry's prev is the previous "
            "entry's hash.</p>"
            "</body></html>")


def anchor_face():
    rep = ANCHOR.replay()
    ready = rep.get("verdict") == "MATCH"
    state = ("READY - chain replay MATCH, " + str(rep.get("entries")) +
             " anchor(s), head " + str(rep.get("terminal_anchor"))[:16] + "...") if ready else \
            ("NOT READY - chain replay " + str(rep.get("verdict")) + ": " + str(rep.get("problem")))
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            "<title>StegVerse Anchor Service</title></head><body>"
            "<h1>Anchor Service</h1>"
            f"<p><strong>Readiness: {state}</strong></p>"
            "<p>Submit a SHA-256 digest. The service binds it into a public "
            "hash chain and returns a receipt: sequence, entry hash, issue "
            "time. Anyone can replay the chain and confirm the digest stood "
            "at that position at that time. The anchor proves position and "
            "time inside this chain. It does not prove what the digested "
            "content is, and it does not prove who authored it.</p>"
            "<h2>Issue an anchor</h2>"
            "<p>POST /anchor/issue with JSON {digest, label, payment_ref, "
            "fee_ref}. "
            "Price: $3.00 plus a settled crossing on an ecosystem rail "
            "(the anchor tier on 4LPH4, a settled full-evaluation crossing "
            "on 8374). To issue a PAID anchor, payment_ref names the "
            "crossing as {rail, pair_id} (or the string rail:pair_id). "
            "This service verifies at issue time, from the rail's own "
            "chain, that a settlement entry for that pair stands at the "
            "required tier; the evidence is printed in the receipt, and "
            "one settled crossing backs exactly one anchor. A payment "
            "reference that does not verify is refused and no entry is "
            "written; it never degrades to an unpaid anchor. The $3.00 "
            "fee leg collects through Stripe: fee_ref names a settled "
            "Stripe payment as {rail: stripe, ref: cs_... or pi_...} and "
            "the service verifies it at issue time from Stripe's own "
            "records, exactly $3.00. Secrets are handled by TV/TVC: the "
            "Stripe credential leaves the SKAP vault only under a "
            "signed, short-lived warrant bound to the issuance act. "
            "One settled fee payment backs exactly one "
            "anchor, a fee reference that does not verify is refused "
            "outright, and every receipt enumerates both legs as they "
            "stand. The warrant class for local service acts stands "
            "on the vault's record (@anchor-service-act): this service "
            "holds only a warrant request key, each fee act redeems "
            "one warrant naming the exact payment being verified, and "
            "issuance and release are receipted on the vault chain. "
            "The Stripe credential stands deposited under that "
            "binding (2026-12-06) and the first fee was collected "
            "the same day (anchor seq 26). "
            "PAID anchors issued before the fee "
            "leg stood carry the fee disclaimer of their day in their "
            "fee_leg "
            "field. Anchors issued without a payment reference stand "
            "with payment standing NONE.</p>"
            "<h2>Verify</h2>"
            "<p>GET /anchor/verify?digest=&lt;sha256&gt; returns the chain "
            "replay verdict and every anchor entry carrying that digest. "
            "GET /anchor/chain returns the full chain for independent "
            "recomputation. Refused issuances are receipted on a companion "
            "refusal chain: GET /anchor/refusals returns its entries and "
            "replay verdict, GET /anchor/refusals/replay the verdict "
            "alone. The refusal chain begins at its landing on 2026-12-08; "
            "earlier refusals were not receipted and are not "
            "backfilled.</p>"
            "<p>For a test a person can run without reading JSON: "
            "<a href=\"/anchor/test\">/anchor/test</a> recomputes the "
            "whole chain in your browser and reports the verdict in "
            "plain words, and checks any text or hash you give it "
            "against the chain.</p>"
            "<h2>Replay rule</h2>"
            "<p>Published so nobody has to guess it (an external verifier "
            "reverse-engineered it from about 30 candidates on 2026-12-05; "
            "it is stated here from that day forward). Each entry's hash is "
            "SHA-256 over the canonical JSON of {seq, prev, payload}: keys "
            "sorted, separators (',',':'), UTF-8. The first entry's prev is "
            "the string GENESIS; every later entry's prev is the previous "
            "entry's hash. Standard library only; the whole chain replays "
            "offline from the /anchor/chain output alone.</p>"
            "</body></html>")

CHAMBER_ROOT = f"{HOME}/workspace/knowledge-chamber/chamber-root"
APP_ROOT = f"{HOME}/workspace/eos-app/state"
STATE_BASE = f"{HOME}/workspace/kv-workspace-app/state"
VAULTS = [
    ("LaneEngine-V2", f"{HOME}/workspace/lane-engine-live/engine",
     "member"),
    ("LocalLane", f"{HOME}/workspace/local-lane-live", "member"),
]
_members_dir = os.path.join(STATE_BASE, "members")
if os.path.isdir(_members_dir):
    for _kv in sorted(os.listdir(_members_dir)):
        _root = os.path.join(_members_dir, _kv)
        if os.path.exists(os.path.join(
                _root, "kv_assistant_chain.jsonl")):
            VAULTS.append((_kv, _root, "member"))
PORT = 8828

OPAQUE_PREFIXES = ("PATENT-REVIEW",)
WITHHELD = ("[position text withheld on the public face: "
            "unfiled patent matter; the chamber record "
            "carries the text]")


def public_docket():
    """The public projection of the chamber docket. Matters for
    unfiled patent packets stand opaque: identity, question,
    standing and position metadata are public records; position
    bodies are not served (EOS-DOCKET-PATENT-TEXT-EXPOSURE-001,
    option (a), applied by the docket owner 2026-12-03)."""
    import copy
    docket = copy.deepcopy(APP.docket())
    for matter in docket["matters"]:
        if matter["matter_id"].startswith(OPAQUE_PREFIXES):
            for pos in matter.get("positions", []):
                pos["position"] = WITHHELD
            det = matter.get("determination")
            if det:
                det["outcome"] = WITHHELD
    return docket


import importlib.util as _ilu
_def_spec = _ilu.spec_from_file_location(
    "eos_definitions",
    os.path.join(os.path.dirname(os.path.abspath(__file__)),
                 "definitions.py"))
DEFINITIONS = _ilu.module_from_spec(_def_spec)
_def_spec.loader.exec_module(DEFINITIONS)


def definition_public(did):
    """One entry of the standing definitions register, served
    so a receipt's Definition citation can expand to the text
    it cites: the definition as registered, with its source."""
    for name in dir(DEFINITIONS):
        val = getattr(DEFINITIONS, name)
        if (isinstance(val, dict) and val.get("definition_id") == did
                and val.get("answer")):
            return {"definition_id": did,
                    "source": val.get("source"),
                    "answer": val.get("answer")}
    fp = DEFINITIONS.FILED_PATENTS
    if did == "filed-patents":
        return {"definition_id": did,
                "source": DEFINITIONS.FILED_PATENT_SOURCE,
                "answer": DEFINITIONS._all_patents_answer()}
    if did.startswith("filed-patent-"):
        key = did[len("filed-patent-"):].upper()
        if key in fp:
            return {"definition_id": did,
                    "source": DEFINITIONS.FILED_PATENT_SOURCE,
                    "answer": DEFINITIONS._patent_answer(fp[key])}
    return {"error": "no such definition stands on the register",
            "definition_id": did}


def _eos_withhold_check(matter):
    """The filing-status gate, injected into EOSApp so the
    withholding binds inside ask() itself, not only at the
    served doors (cure of the SDK direct-call bypass, applied
    2026-12-20 at Rigel's direction). Same predicate as
    QuerySurface._gate_withholds, read from the same register
    of record at query time: a patent-review matter whose
    bound patent does not stand FILED is withheld; a patent
    matter the register cannot bind fails closed."""
    if not matter["matter_id"].startswith("PATENT-REVIEW"):
        return False
    patent_id = GATE.patent_for_matter(matter["matter_id"])
    if patent_id is not None and GATE.is_filed(patent_id):
        return False
    return True



def node_probe(kv_id):
    """A StegWS node connection stands for a KV when the
    locations registry names a location for it and the KV's
    chain reads at that location. Anything less is reported as
    not connected, never assumed."""
    try:
        with open(os.path.join(STATE_BASE, "locations.json")) as fh:
            registry = json.load(fh)
    except Exception:
        return {"connected": False, "reason": "no_locations_registry"}
    loc_id = (registry.get("kv_locations") or {}).get(kv_id)
    if not loc_id:
        return {"connected": False, "reason": "no_location_stands"}
    loc = (registry.get("locations") or {}).get(loc_id) or {}
    root = loc.get("root")
    if not root:
        return {"connected": False, "reason": "location_has_no_root"}
    for candidate in (os.path.join(root, "members", kv_id),
                      root):
        if os.path.exists(os.path.join(
                candidate, "kv_assistant_chain.jsonl")):
            return {"connected": True, "location": loc_id}
    return {"connected": False, "reason": "chain_not_readable"}


PEOPLE = {"rigel": "MyKV-RIGEL"}
_friends_file = os.path.join(os.path.dirname(
    os.path.abspath(__file__)), "friends.json")
if os.path.exists(_friends_file):
    with open(_friends_file) as _fh:
        PEOPLE.update(json.load(_fh))

APP = EOSApp(APP_ROOT, Chamber(CHAMBER_ROOT, "Sandbox"),
             vaults=VAULTS, node_probe=node_probe, people=PEOPLE,
             withhold_check=_eos_withhold_check)
QS = QuerySurface(APP, APP_ROOT)
V2 = V2Surface(APP, APP_ROOT)
CROSSINGS = Crossings(os.path.join(APP_ROOT, "crossings"))


def vault_face(asker, kv_id):
    """The my-vault card opened full-screen: the vault's own
    interface hosted in EOS — standing, files, projections,
    posts, and the Assistant's rundown, composed at query time
    from the vault's own service. A card is a door, not a size
    limit."""
    import html as _h
    d = V2.vault_face_data(asker, kv_id)

    def esc(x):
        return _h.escape(str(x))

    def section(title, obj):
        return (f"<h2>{esc(title)}</h2><pre>"
                + esc(json.dumps(obj, indent=1, sort_keys=True,
                                 ensure_ascii=False)[:6000])
                + "</pre>")

    return ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>{esc(kv_id)} — hosted in EOS</title></head>"
            "<body>"
            f"<h1>{esc(kv_id)}</h1>"
            "<p>This vault's interface, hosted by EOS and read "
            "from the vault's own record at query time. Acts "
            "taken here receipt on the vault's own chain.</p>"
            + section("Standing", d.get("standing"))
            + section("Files", d.get("files"))
            + section("Projections", d.get("projections"))
            + section("Posts", d.get("posts"))
            + section("Assistant rundown", d.get("rundown"))
            + "</body></html>")

CONTRACT = {
    "service": "eos-app",
    "form": "The inversion of StegWS: the entity (EOS) is the "
            "application's principal tenant. Chamber determinations "
            "are the ground floor; open matters stand as a docket; "
            "member vaults are cards in the entity's deck.",
    "endpoints": {
        "GET /": "the conversational app face: a message "
                 "thread encompassing the page, the composer at "
                 "the bottom, answers as messages with their "
                 "citations, the Hive toggle and lane-rating "
                 "basis in the chrome, open matters and "
                 "refusals as first-class messages",
        "GET /health": "service health + chain verdicts",
        "POST /crossing": "{asker, prompt} -> a new flow "
                          "crossing record (EOS-COUPLING-001), "
                          "awaiting its assessment determination",
        "GET /crossing.json?id=<id>": "the crossing and its "
                                      "response window, folded from "
                                      "its record at query time",
        "POST /crossing/answer-now": "{crossing_id} -> the returned "
                                     "parts as they stand, labeled "
                                     "incomplete and receipted; the "
                                     "cycle stays open",
        "GET /api.json": "this contract",
        "GET /docket.json": "the chamber docket at query time "
                           "(public projection: unfiled patent "
                           "matter text withheld)",
        "GET /cards.json": "vault cards read at query time",
        "GET /rundown?viewer=<id>": "the rundown delta for a viewer",
        "POST /ask": "{asker, question} -> {answer, standing, "
                     "matter_id, ...}; standing is DETERMINED, "
                     "OPEN, NATIVE, or DEFINED (identity/scope "
                     "questions and filed-patent facts, answered "
                     "from the standing definitions register); "
                     "a question seeking an unfiled patent "
                     "matter's determination is REFUSED with the "
                     "withholding predicate, receipted on the "
                     "query-refusal chain, identically to "
                     "/query; a new question opens a matter",
        "GET /query": "the same conversational app face as GET "
                      "/ (the query surface in app form)",
        "POST /query": "{asker, question, hive, capability, "
                       "paid_limit, declared_draw} -> "
                       "the answer with its standing (DETERMINED "
                       "with citations / OPEN with its matter / "
                       "OFF_RECORD under Hive off / REFUSED with "
                       "a receipted failed predicate), the lane "
                       "selection folded from the chamber's "
                       "ratings, the query act's receipts, the "
                       "routing block (locator-first, named on "
                       "the receipt), and the spend envelope: "
                       "the limit is the amount the user has "
                       "paid for, and a declared draw above it "
                       "is refused fail-closed with the "
                       "remainder named. When the asker's Save "
                       "Locally stands, the act also receipts "
                       "into their own usage chain and the "
                       "result carries the usage receipt",
        "GET /lanes.json": "lane ratings folded from the "
                           "chamber's measured performance rows "
                           "at query time, with the K-ladder",
        "GET /query/refusals": "the query-refusal chain: "
                               "entries and replay verdict",
        "GET /query/refusals/replay": "the query-refusal "
                                      "chain's replay verdict "
                                      "alone",
        "GET /filing-gate.json": "the filing-status gate's "
                                 "state, read at query time: "
                                 "every registered patent with "
                                 "its status and (where FILED) "
                                 "its filing evidence, every "
                                 "bound component ENABLED or "
                                 "LOCKED (locked: patent "
                                 "awaiting filing, with the "
                                 "unlock condition named), and "
                                 "the gate-transition log's "
                                 "replay verdict. A status "
                                 "changes only by a recorded "
                                 "transition act carrying the "
                                 "filing evidence",
        "POST /connect": "{asker, kv_id} -> EOS's external "
                         "connection to a KV the user already "
                         "stands connected to (dual-receipted)",
        "POST /act": "{kv_id, act} -> handle one piece of app "
                     "business through the connection, on the "
                     "KV's own chain",
        "POST /cards/open": "{text} -> the cards a chat message "
                            "opens (a friend's Projection card, "
                            "named KVs, the workspace card)",
        "GET /deck.json": "the capability deck for an asker "
                          "(?asker=): every card with its state "
                          "(UNCONFIGURED / AVAILABLE / SEALED / "
                          "STANDING / BROKEN), its terms on its "
                          "face, and what seals it. Save Locally "
                          "is the root card. The Activity card's "
                          "face carries its recent lines and "
                          "standing items; a dismissed Activity "
                          "card with nothing newer stands out of "
                          "the default view under "
                          "dismissed_cards, its state on the "
                          "face of the answer",
        "GET /save-locally.json": "the Save Locally card for an "
                                  "asker (?asker=): its "
                                  "configuration and the usage "
                                  "chain's standing read from "
                                  "the user's own storage at "
                                  "query time",
        "GET /activity.json": "the Activity card's face for an "
                              "asker (?asker=): the app's own "
                              "recent record in plain language "
                              "(queries answered or refused, "
                              "cards proceeded or declined, "
                              "vaults stood up, priced acts), "
                              "folded at query time from the "
                              "app chain, the query-refusal "
                              "chain, and the asker's usage "
                              "chain when Save Locally stands — "
                              "there is no separate activity "
                              "store; standing items on the "
                              "same face (the chamber's open "
                              "matters; the reopening "
                              "conditions from the continuity-"
                              "search service, or that leg named "
                              "unavailable with its predicate "
                              "when it does not answer); the "
                              "dismissal control and its record "
                              "sentence; hashes and replay "
                              "verdicts ride underneath as "
                              "evidence, never as the headline",
        "POST /cards/select": "{asker, card_id} -> selecting a "
                              "card executes nothing: EOS's "
                              "details and the proceed question, "
                              "as a chat opening",
        "POST /cards/proceed": "{asker, card_id, proceed, "
                               "params} -> the user's answer is "
                               "the governed act: proceed "
                               "executes the unlock, receipted "
                               "on the app chain and in the "
                               "user's usage chain when Save "
                               "Locally stands; not, and nothing "
                               "changes, the decline receipted "
                               "the same way",
        "POST /app/open": "{asker, presented?} -> opening the "
                          "app establishes standing; a "
                          "presented purchase (price_paid, "
                          "stegcoin_credited, source, tier) is "
                          "recorded as the envelope's first "
                          "funding, both sides as presented, "
                          "and enables demo mode",
        "GET /costs.json": "estimated usage for common tasks, "
                           "enumerated from the ratified prices "
                           "of record, with the founder-class "
                           "pay-as-you-go form (actual usage plus "
                           "margin) stated on its face; a task "
                           "with no ratified price is named as "
                           "not yet estimable",
        "GET /bars.json": "the two spend bars for an asker "
                          "(?asker=): spend available on a "
                          "scale of 0 to the tier amount, and "
                          "purchased non-expiring StegCoins in "
                          "units of one full tier amount, "
                          "presented 2X to 5X, 5X the maximum; "
                          "with the usage face: a plain-"
                          "language pace verdict derived from "
                          "the window's spend against its "
                          "elapsed fraction (or the named "
                          "reason no pace can be read), the "
                          "tier bar segmented by lane from "
                          "the window's draws, the window's "
                          "end on the face, and the purchased "
                          "coins' term stated — purchased "
                          "StegCoins do not expire",
        "GET /vault": "the my-vault card opened full-screen "
                      "(?kv_id=&asker=): the vault's standing, "
                      "files, projections, posts, and "
                      "Assistant rundown, read from its own "
                      "record at query time",
        "POST /workspace/express": "{asker, params} -> express "
                                   "a workspace necessity "
                                   "through the workspace "
                                   "service; the crossing "
                                   "receipts on the app chain",
        "POST /workspace/ask-across": "{asker, params} -> ask "
                                      "across several vaults "
                                      "at once through the "
                                      "workspace service; the "
                                      "ask receipts on each "
                                      "vault's chain there and "
                                      "as a crossing here",
    },
    "receipting": "device scope receipts on each vault's own "
                  "chain; knowledge scope on the chamber chain; "
                  "asks receipt on the app chain",
}


def esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


BUY_OFFERS = [
    ("mykv", "MyKV — your own KnowledgeVault", "$0.99",
     "A personal vault whose record you own and can leave with, "
     "complete."),
    ("stegws", "StegWS — the workspace over your vaults", "$9.99",
     "The working surface over your vaults, with the chamber "
     "inside it."),
    ("k0", "Basic — $10 window · 1 knowledge lane · a single key",
     "$10", "The Assistant as it stands; the entry window."),
    ("k1", "K1 — $100 window · 3 knowledge lanes · a small number "
     "of keys", "$100", ""),
    ("k2", "K2 — $500 window · 5 knowledge lanes · more keys",
     "$500", ""),
    ("k3", "Developer — $2,500 window · 10 knowledge lanes · "
     "bridge access as the primary form", "$2,500", ""),
    ("k4", "The top tier — $10,000 window · up to 25 knowledge "
     "lanes · the widest key capacity", "$10,000", ""),
]


def buy_face():
    """The public purchase door (2026-12-10): the ratified offers,
    each paying through its own Stripe payment link. Links live in
    buy_links.json beside this file and slot in without a code
    change; an offer whose link is not yet connected says so on its
    face rather than presenting a dead button."""
    import json as _json
    import os as _os
    links = {}
    try:
        with open(_os.path.join(_os.path.dirname(
                _os.path.abspath(__file__)), "buy_links.json")) as fh:
            links = _json.load(fh)
    except Exception:
        links = {}
    cards = []
    for oid, name, price, blurb in BUY_OFFERS:
        url = links.get(oid)
        if url:
            action = ('<a class="buy" href="' + esc(url) + '">Buy — '
                      + esc(price) + '</a>')
        else:
            action = ('<span class="pending">Payment link being '
                      'connected</span>')
        cards.append(
            '<section class="offer"><h2>' + esc(name) + '</h2>'
            '<p class="price">' + esc(price) + '</p>'
            + ('<p>' + esc(blurb) + '</p>' if blurb else '')
            + action + '</section>')
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Get EOS</title>
<style>
:root{--bg:#ffffff;--panel:#f7f7f5;--line:#e3e3de;--ink:#1a1a18;
  --dim:#6b6b64;--accent:#7a5c1e}
body{margin:0;font-family:Georgia,serif;background:var(--bg);
  color:var(--ink)}
header{display:flex;align-items:baseline;gap:14px;
  padding:10px 18px;border-bottom:1px solid var(--line)}
header .mark{font-size:20px;font-weight:700;letter-spacing:.06em}
header .tag{color:var(--dim);font-size:13px}
main{max-width:760px;margin:24px auto;padding:0 18px}
.offer{border:1px solid var(--line);border-radius:12px;
  padding:16px 18px;margin:0 0 14px;background:var(--panel)}
.offer h2{margin:0 0 4px;font-size:19px}
.offer .price{margin:0 0 8px;font-size:17px;color:var(--accent)}
.offer p{margin:0 0 10px;line-height:1.45}
a.buy{display:inline-block;background:var(--accent);color:#fff;
  padding:8px 16px;border-radius:9px;text-decoration:none}
.pending{color:var(--dim);font-style:italic}
.note{color:var(--dim);font-size:13.5px;line-height:1.5}
</style></head>
<body>
<header><span class="mark">EOS</span>
<span class="tag">Get EOS — the ecosystem's offers, at the
ratified prices of record.</span></header>
<main>
<p class="note">The tiers govern limits, never capability: the
Assistant performs every StegVerse function at every tier. What
grows from tier to tier is room — the spend window, the key
capacity, and the knowledge lanes a question may draw on. A
knowledge lane is one provider-and-model line of inquiry.</p>
""" + "\n".join(cards) + """
<p class="note">Payment is by card through Stripe. Prices are the
ratified prices of record and do not change at this door.</p>
</main>
</body></html>"""


def app_face():
    """The conversational app face (2026-12-08): EOS at its
    dedicated URL as a full app in the presentation class of
    the major LLM apps — a message thread encompassing the
    page, the composer at the bottom, answers rendered as
    messages with their citations visible, the Hive toggle
    and the lane-rating basis in the chrome, and open matters
    and refusals rendered as first-class messages. The thread
    speaks POST /query. The thread renders the asker's own
    chat history with EOS (GET /history.json — the asker's
    asks and the answers served, recorded by this app at
    query time), so the scrollable page is the user's
    conversation, never the chamber docket."""
    return """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>EOS</title>
<style>
:root{
  --bg:#ffffff; --panel:#f7f7f5; --line:#e3e3de; --ink:#1a1a18;
  --dim:#6b6b64; --user:#eceae4; --accent:#7a5c1e;
  --refused:#8c2f1b; --open:#7a5c1e; --det:#2e5e2e;
}
@media (prefers-color-scheme: dark){
  :root{ --bg:#1c1c1a; --panel:#242422; --line:#3a3a36;
    --ink:#eceae4; --dim:#a3a39a; --user:#2e2e2a; --accent:#d8b25c;
    --refused:#e08a72; --open:#d8b25c; --det:#8fc48f; }
}
*{box-sizing:border-box}
html,body{height:100%}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,
  "Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:var(--bg);
  color:var(--ink);display:flex;flex-direction:column}
header{display:flex;align-items:baseline;gap:14px;padding:10px 18px;
  border-bottom:1px solid var(--line);flex-wrap:wrap}
header .mark{font-size:20px;font-weight:700;letter-spacing:.06em}
header .tag{color:var(--dim);font-size:13px}
header nav{margin-left:auto;font-size:13px}
header nav a{color:var(--dim);text-decoration:none;margin-left:14px}
header nav a:hover{color:var(--ink);text-decoration:underline}
.layout{flex:1;display:flex;min-height:0}
main{flex:1;display:flex;flex-direction:column;min-width:0}
#thread{flex:1;overflow-y:auto;padding:22px 16px 12px}
.col{max-width:760px;margin:0 auto}
.msg{margin:0 0 20px;line-height:1.55;font-size:15.5px}
.msg.user{display:flex;justify-content:flex-end}
.msg.user .bubble{background:var(--user);border-radius:16px;
  padding:10px 14px;max-width:85%;white-space:pre-wrap}
.msg.assistant .bubble{white-space:pre-wrap}
.chip{display:inline-block;font-size:11px;font-weight:700;
  letter-spacing:.08em;padding:2px 8px;border-radius:999px;
  border:1px solid var(--line);color:var(--dim);margin-bottom:6px}
.chip.DETERMINED{color:var(--det);border-color:var(--det)}
.chip.OPEN{color:var(--open);border-color:var(--open)}
.chip.REFUSED{color:var(--refused);border-color:var(--refused)}
.meta{margin-top:8px;font-size:12.5px;color:var(--dim);
  border-left:2px solid var(--line);padding-left:10px}
.meta div{margin:2px 0;word-break:break-word}
.meta .k{font-weight:600;color:var(--ink)}
#viewtabs{display:flex;gap:6px;padding:10px 16px 2px;
  max-width:760px;margin:0 auto;width:100%}
.vtab{font:inherit;font-size:13px;font-weight:600;padding:6px 14px;
  border-radius:999px;border:1px solid var(--line);
  background:var(--bg);color:var(--dim);cursor:pointer}
.vtab.active{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.rcpt{margin-top:8px;font-size:12.5px;color:var(--dim);
  border-left:2px solid var(--line);padding-left:10px}
.rcpt div{margin:2px 0;word-break:break-word}
.rcpt .k{font-weight:600;color:var(--ink)}
.rcpt-h{font-size:11px;font-weight:700;letter-spacing:.08em;
  text-transform:uppercase;color:var(--dim);margin-bottom:4px}
.rcpt-sub{max-width:85%;margin-left:auto;text-align:left}
.src{margin:2px 0 6px}
.src-toggle{font:inherit;font-size:12px;font-weight:600;
  color:var(--accent);background:none;border:none;cursor:pointer;
  padding:2px 0}
.src-body{display:none;white-space:pre-wrap;word-break:break-word;
  margin-top:4px;padding:8px 10px;border:1px solid var(--line);
  border-radius:8px;background:var(--panel);color:var(--ink);
  font-size:12.5px;line-height:1.5}
.src-body.open{display:block}
#thread.m-conversation .rcpt{display:none}
#thread.m-conversation .chip{display:none}
#thread.m-receipts .msg.user .bubble{display:none}
#thread.m-receipts .msg.assistant .answer-text{display:none}
#thread.m-receipts .msg.assistant .chip{display:none}
aside{width:300px;border-left:1px solid var(--line);
  background:var(--panel);padding:14px;overflow-y:auto;font-size:13px}
aside h3{margin:14px 0 6px;font-size:12px;letter-spacing:.08em;
  text-transform:uppercase;color:var(--dim)}
aside h3:first-child{margin-top:0}
aside .row{margin:4px 0;line-height:1.45}
aside ul{margin:4px 0;padding-left:16px}
aside li{margin:3px 0}
aside pre{white-space:pre-wrap;word-break:break-word;font-size:12px}
.switch{display:flex;align-items:center;gap:8px;cursor:pointer}
footer{border-top:1px solid var(--line);padding:12px 16px 16px;
  position:fixed;left:0;right:0;bottom:0;background:var(--bg);z-index:10}
#thread{padding-bottom:190px}
#composer{max-width:760px;margin:0 auto;display:flex;gap:8px;
  align-items:flex-end}
#asker{width:110px}
#q{flex:1;resize:none;min-height:44px;max-height:140px}
#q,#asker{font:inherit;font-size:15px;padding:10px 12px;
  border:1px solid var(--line);border-radius:12px;
  background:var(--bg);color:var(--ink)}
#send{font:inherit;font-weight:600;padding:10px 18px;border-radius:12px;
  border:1px solid var(--ink);background:var(--ink);
  color:var(--bg);cursor:pointer}
#send:disabled{opacity:.45;cursor:default}
.hint{max-width:760px;margin:8px auto 0;font-size:12px;color:var(--dim)}
.card{border:1px solid var(--line);border-radius:10px;
  padding:8px 10px;margin:6px 0;background:var(--bg)}
.barwrap{margin:6px 0 10px}
.bar{height:8px;border:1px solid var(--line);border-radius:5px;overflow:hidden;margin-top:3px}
.barfill{height:100%;background:var(--accent,#4a7dff)}
.card .t{font-weight:600;font-size:13.5px}
.card .s{color:var(--dim);font-size:12.5px;margin:3px 0;line-height:1.45}
.card button,.cbtn{font:inherit;font-size:13px;font-weight:600;
  padding:6px 12px;border-radius:9px;border:1px solid var(--ink);
  background:var(--ink);color:var(--bg);cursor:pointer;margin:6px 6px 0 0}
.cbtn.ghost{background:var(--bg);color:var(--ink);
  border-color:var(--line)}
.cform{margin-top:10px;display:flex;flex-direction:column;gap:6px}
.cform input,.cform select{font:inherit;font-size:14px;
  padding:8px 10px;border:1px solid var(--line);border-radius:9px;
  background:var(--bg);color:var(--ink)}
.cform label{font-size:12.5px;color:var(--dim)}
.controls{max-width:760px;margin:10px auto 0;display:flex;gap:18px;
  align-items:center;font-size:13px;color:var(--dim);flex-wrap:wrap}
.controls input[type="text"],.controls input:not([type]){font:inherit}
#capability{font:inherit;font-size:13px;padding:5px 8px;
  border:1px solid var(--line);border-radius:8px;
  background:var(--bg);color:var(--ink)}
@media (max-width:860px){ #asker{display:none}
  .layout{flex-direction:column}
  aside{width:auto;border-left:none;border-top:1px solid var(--line);
    max-height:34vh}
  #thread{padding-bottom:230px} }
</style></head>
<body>
<header>
  <span class="mark">EOS</span>
  <span class="tag">The StegVerse ecosystem's knowledge surface.
    Answers stand on the Knowledge Chamber's determinations and
    cite them; what is not determined is named open; what cannot
    be served is refused on the record.</span>
  <nav>
    <a href="/buy">Get EOS</a><a href="/anchor">Anchor</a><a href="/anchor/test">Verify a chain</a><a href="/filing-gate.json">Filing gate</a><a href="/query/refusals">Query refusals</a><a href="/api.json">API</a><a href="/health">Health</a>
  </nav>
</header>
<div class="layout">
<main>
  <div id="viewtabs" role="tablist" aria-label="Response view">
    <button type="button" class="vtab" data-mode="conversation">Conversation</button>
    <button type="button" class="vtab" data-mode="receipts">Receipts</button>
    <button type="button" class="vtab" data-mode="combined">Combined</button>
  </div>
  <div id="thread"><div class="col"><p class="hint">This thread
    is your own history with EOS: your asks and the answers you
    were served, recorded by this app as each was asked, under
    the name in the Asker field. It is not the chamber docket.</p>
    </div><div class="col" id="col"></div></div>
  <footer>
    <form id="composer">
      <input id="asker" value="guest" aria-label="Asker">
      <textarea id="q" rows="1" placeholder="Ask EOS — try &quot;What are you?&quot; or &quot;What can you reference?&quot;"></textarea>
      <button id="send" type="submit">Ask</button>
    </form>
    <div class="controls">
      <label class="switch"><input type="checkbox" id="hive" checked>
        Hive on</label>
      <span>Capability <input id="capability" value="answer"
        size="10"></span>
      <label class="switch"><input type="checkbox" id="flow">
        Flow crossing</label>
    </div>
    <p class="hint">Hive on: the query draws on the shared receipted
      history and joins it. Hive off: a fresh query, zero attribution
      to history, receipted only on this surface's own segment chain.
      Flow crossing: the prompt opens a crossing record that waits for
      its assessment determination; Refresh reads the record.</p>
  </footer>
</main>
</div>
<script>
const col = document.getElementById('col');
function el(tag, cls, text){
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
}
let currentTurn = null;
function addUser(text, sub){
  const turn = el('div','turn');
  const m = el('div','msg user'); const b = el('div','bubble',text);
  m.appendChild(b); turn.appendChild(m);
  const r = el('div','rcpt rcpt-sub');
  r.appendChild(el('div','rcpt-h','Submission receipt'));
  metaLine(r,'Question', text);
  (sub || []).forEach(([k,v]) => { if (v) metaLine(r,k,v); });
  turn.appendChild(r);
  col.appendChild(turn); currentTurn = turn; scroll();
}
function metaLine(parent, k, v){
  const d = el('div'); const s = el('span','k',k + ' ');
  d.appendChild(s); d.appendChild(document.createTextNode(v));
  parent.appendChild(d);
}
let docketCache = null, refusalsCache = null;
const NL = String.fromCharCode(10);
async function docketMatter(mid){
  if (!docketCache){
    const r = await fetch('/docket.json'); docketCache = await r.json();
  }
  return (docketCache.matters || []).find(m => m.matter_id === mid);
}
function expander(loadFn){
  const wrap = el('div','src');
  const btn = el('button','src-toggle','▸ Source');
  btn.type = 'button';
  const body = el('div','src-body');
  let loaded = false;
  btn.onclick = async () => {
    const open = body.classList.toggle('open');
    btn.textContent = (open ? '▾' : '▸') + ' Source';
    if (open && !loaded){
      loaded = true; body.textContent = 'Loading…';
      try{ body.textContent = await loadFn(); }
      catch(e){ body.textContent = 'The source did not load: ' + e; }
    }
  };
  wrap.appendChild(btn); wrap.appendChild(body);
  return wrap;
}
function addAnswer(d){
  const m = el('div','msg assistant'); const b = el('div','bubble');
  const standing = d.standing || (d.ok ? 'ANSWERED' : 'ERROR');
  b.appendChild(el('span','chip ' + standing, standing));
  b.appendChild(el('div','answer-text',d.answer || d.error || ''));
  const meta = el('div','rcpt rcpt-resp');
  meta.appendChild(el('div','rcpt-h','Response receipt'));
  metaLine(meta,'Standing', standing);
  let hasMeta = true;
  (d.citations || []).forEach(c => {
    hasMeta = true;
    if (c.definition_id){
      metaLine(meta,'Definition', c.definition_id + ' — ' + (c.source || ''));
      meta.appendChild(expander(async () => {
        const r = await fetch('/definition.json?id=' +
          encodeURIComponent(c.definition_id));
        const dd = await r.json();
        if (dd.error) return dd.error;
        return dd.answer + NL + NL + 'Source — ' + dd.source;
      }));
    } else {
      metaLine(meta,'Determination',
        'matter ' + c.matter_id + ' · seq ' + c.determination_seq +
        ' · determined by ' + c.determined_by);
      if (c.basis_refs && c.basis_refs.length)
        metaLine(meta,'Basis', c.basis_refs.join(', '));
      meta.appendChild(expander(async () => {
        const m = await docketMatter(c.matter_id);
        if (!m) return 'The matter is not on the public docket.';
        const det = m.determination || {};
        let out = det.outcome || '(no determination text stands)';
        out += NL + NL + 'Determined by — ' +
          (det.determined_by || '') + ' · seq ' + (det.seq ?? '');
        if (det.basis_refs && det.basis_refs.length)
          out += NL + 'Basis — ' + det.basis_refs.join(', ');
        return out;
      }));
    }
  });
  if (d.standing === 'OPEN' && d.matter_id){
    hasMeta = true;
    metaLine(meta,'Open matter', d.matter_id +
      (d.positions !== undefined ? ' · ' + d.positions + ' position(s)' : ''));
  }
  if (d.standing === 'REFUSED'){
    hasMeta = true;
    if (d.failed_predicate)
      metaLine(meta,'Failed predicate', d.failed_predicate);
    if (d.refusal_receipt){
      metaLine(meta,'Refusal receipt', 'seq ' + d.refusal_receipt.seq +
        ' · ' + d.refusal_receipt.hash);
      const rhash = d.refusal_receipt.hash;
      meta.appendChild(expander(async () => {
        if (!refusalsCache){
          const r = await fetch('/query/refusals');
          refusalsCache = await r.json();
        }
        const e = (refusalsCache.entries || []).find(
          x => x.hash === rhash);
        return e ? JSON.stringify(e, null, 1).slice(0, 4000)
                 : 'The refusal entry is not on the served chain.';
      }));
    }
  }
  if (d.standing === 'OFF_RECORD' && d.zero_attribution_proof){
    hasMeta = true; const p = d.zero_attribution_proof;
    metaLine(meta,'Zero attribution',
      'chamber unchanged across this act: ' + p.chamber_entries_before +
      ' → ' + p.chamber_entries_after + ' entries, head ' +
      String(p.chamber_head_after).slice(0,16) + '…');
  }
  if (d.lanes){
    hasMeta = true;
    if (d.lanes.selected && d.lanes.selected.length)
      metaLine(meta,'Lanes selected', d.lanes.selected.join(', '));
    else if (d.lanes.selection_basis)
      metaLine(meta,'Lanes', d.lanes.selection_basis);
  }
  if (d.receipts){
    const parts = [];
    if (d.receipts.chamber) parts.push('chamber ' + String(d.receipts.chamber.hash).slice(0,12) + '…');
    if (d.receipts.hive_off_segment) parts.push('hive-off segment seq ' + d.receipts.hive_off_segment.seq);
    if (parts.length){ hasMeta = true; metaLine(meta,'Receipts', parts.join(' · ')); }
  }
  if (d.spend){
    hasMeta = true;
    metaLine(meta,'Spend',
      'limit ' + (d.spend.limit === null || d.spend.limit === undefined
        ? 'none standing' : d.spend.limit) +
      ' (the amount paid for) · drawn ' + d.spend.drawn +
      ' · ' + d.spend.standing);
  }
  if (d.standing === 'REFUSED'){
    hasMeta = true;
    metaLine(meta,'Cost', '0 StegCoin — a refusal draws nothing');
  } else if (d.costing || d.spend){
    hasMeta = true;
    const c = d.costing || {};
    if (c.expected_cost !== null && c.expected_cost !== undefined)
      metaLine(meta,'Cost',
        'derived price ' + c.expected_cost +
        ' µUSD per unit at the derivation of record; the ' +
        'act settles against the envelope at that price');
    else if (d.spend)
      metaLine(meta,'Cost', d.spend.drawn +
        ' drawn for this act — ' + (d.spend.drawn_basis || ''));
    if (c.basis) metaLine(meta,'Pricing basis', c.basis);
  }
  if (d.usage_receipt){
    hasMeta = true;
    metaLine(meta,'Your usage chain',
      'seq ' + d.usage_receipt.seq + ' · ' +
      String(d.usage_receipt.hash).slice(0,12) + '… · in your storage');
  }
  if (hasMeta) b.appendChild(meta);
  m.appendChild(b);
  if (!currentTurn){ currentTurn = el('div','turn'); col.appendChild(currentTurn); }
  currentTurn.appendChild(m); scroll();
}
function scroll(){
  const t = document.getElementById('thread');
  t.scrollTop = t.scrollHeight;
}
async function loadLanes(){
  try{
    const cap = document.getElementById('capability').value || 'answer';
    const r = await fetch('/lanes.json?capability=' + encodeURIComponent(cap));
    const d = await r.json();
    const box = document.getElementById('lanes'); box.textContent = '';
    box.appendChild(el('div','row',
      'Measured performance rows on the chamber record: ' + d.measured_rows));
    box.appendChild(el('div','row',
      'Selected: ' + (d.selected.length ? d.selected.join(', ') : 'none')));
    box.appendChild(el('div','row', d.selection_basis));
    box.appendChild(el('div','row', d.ladder_note));
  }catch(e){ /* panel stays quiet; the thread is the surface */ }
}
async function loadDocket(){
  try{
    const r = await fetch('/docket.json'); const d = await r.json();
    const box = document.getElementById('docket'); box.textContent = '';
    box.appendChild(el('div','row',
      d.determined + ' determined · ' + d.open + ' open'));
    const open = (d.matters || []).filter(m => m.state === 'OPEN');
    if (open.length){
      const ul = el('ul');
      open.forEach(m => ul.appendChild(el('li',null,m.question)));
      box.appendChild(ul);
    }
  }catch(e){ /* as above */ }
}
async function loadGate(){
  try{
    const r = await fetch('/filing-gate.json'); const d = await r.json();
    const box = document.getElementById('gate'); box.textContent = '';
    box.appendChild(el('div','row',
      d.counts.filed + ' filed · ' + d.counts.awaiting_filing +
      ' awaiting filing · ' + d.counts.components_locked +
      ' component(s) locked'));
    (d.patents || []).forEach(p => {
      if (p.status === 'FILED'){
        const f = p.filing || {};
        box.appendChild(el('div','row',
          p.patent_id + ' — FILED · app. ' +
          (f.application_number || '') + ' · filed ' +
          (f.filing_date || '') + ' · ' +
          (f.standing || 'patent pending')));
      } else {
        box.appendChild(el('div','row',
          p.patent_id + ' — LOCKED · ' + (p.reason || '')));
      }
    });
    const locked = (d.components || []).filter(
      c => c.state === 'LOCKED');
    if (locked.length){
      box.appendChild(el('div','row',
        'Locked components: ' +
        locked.map(c => c.patent_id).join(', ') + '.'));
      box.appendChild(el('div','row',
        locked[0].unlock_condition || ''));
    }
    box.appendChild(el('div','row',
      'Gate transitions on record: ' +
      ((d.transitions || {}).entries || 0) + ' · replay ' +
      ((d.transitions || {}).verdict || '')));
  }catch(e){ /* panel stays quiet; the thread is the surface */ }
}
function askerName(){
  const a = document.getElementById('asker');
  return (a && a.value) || 'guest';
}
function barRow(label, frac, text){
  const wrap = el('div','barwrap');
  wrap.appendChild(el('div','s', label + ' — ' + text));
  const track = el('div','bar');
  const fill = el('div','barfill');
  fill.style.width = Math.round(100 * Math.max(0, Math.min(1, frac || 0))) + '%';
  track.appendChild(fill); wrap.appendChild(track);
  return wrap;
}
async function loadDeck(){
  try{
    fetch('/app/open', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({asker: askerName()})}).catch(()=>{});
    const r = await fetch('/deck.json?asker=' +
      encodeURIComponent(askerName()));
    const d = await r.json();
    const box = document.getElementById('deck'); box.textContent = '';
    if (d.bars){
      const tb = d.bars.tier_bar || {}, pb = d.bars.purchased_bar || {};
      const uf = d.bars.usage_face || {};
      if (uf.verdict && uf.verdict.line)
        box.appendChild(el('div','s', uf.verdict.line));
      if (tb.state === 'STANDING')
        box.appendChild(barRow('Spend available',
          tb.fraction_available,
          tb.available + ' of ' + tb.tier_amount + ' (' + tb.tier +
          ', ' + tb.lanes + ' lanes) · drawn ' + tb.drawn));
      else
        box.appendChild(el('div','s',
          'Spend available — no tier standing yet'));
      if (uf.window && uf.window.state === 'STANDING')
        box.appendChild(el('div','s',
          uf.window.ends_at_text
            ? 'Window ends ' + uf.window.ends_at_text
            : 'Window open — its end does not stand on the ' +
              'record'));
      ((uf.segments || {}).segments || []).forEach(sg => {
        box.appendChild(el('div','s',
          '· ' + (sg.lane || sg.label || 'unattributed') +
          ' — ' + sg.amount +
          (uf.segments.window_spent
            ? ' (' + Math.round(100 * (sg.share || 0)) +
              '% of window spend)'
            : '')));
      });
      if (pb.state === 'STANDING')
        box.appendChild(barRow('Purchased StegCoin (non-expiring)',
          pb.fraction_of_max,
          pb.balance_stegcoin + ' · ' +
          (pb.multiple || 0).toFixed(2) + 'X of one tier amount' +
          ' · bar presents up to 5X'));
      else
        box.appendChild(el('div','s',
          'Purchased StegCoin — none standing'));
      if (uf.purchased_terms)
        box.appendChild(el('div','s', uf.purchased_terms));
      if (uf.expiring && uf.expiring.statement)
        box.appendChild(el('div','s', uf.expiring.statement));
    }
    (d.cards || []).forEach(c => {
      const card = el('div','card');
      card.appendChild(el('div','t', c.title));
      card.appendChild(el('div','s',
        c.state + ' — ' + (c.summary || '')));
      if (c.card_id === 'activity'){
        (c.recent_lines || []).forEach((ln, i) => {
          card.appendChild(el('div','s',
            (i + 1) + '. ' + ln.text));
        });
        (c.standing_items || []).forEach(si => {
          card.appendChild(el('div','s', si.text));
        });
        if (c.record_sentence)
          card.appendChild(el('div','s', c.record_sentence));
      }
      if (c.state === 'STANDING' && c.usage_entries !== undefined)
        card.appendChild(el('div','s',
          'Usage chain: ' + c.usage_entries + ' entries · replay ' +
          (c.standing || '') + ' · door ' + (c.door || '')));
      if (c.state === 'SEALED')
        card.appendChild(el('div','s',
          'Sealed until ' + (c.sealed_by || []).join(', ') +
          ' stands. Terms: ' + (c.terms || '')));
      const b = el('button', null,
        c.state === 'UNCONFIGURED' || c.state === 'AVAILABLE'
          ? 'Select' : 'Open');
      b.onclick = () => selectCard(c.card_id);
      card.appendChild(b);
      if (c.card_id === 'my-vault' && c.kv_id){
        const a = document.createElement('a');
        a.href = '/vault?kv_id=' + encodeURIComponent(c.kv_id) +
          '&asker=' + encodeURIComponent(askerName());
        a.textContent = 'Open full-screen';
        a.style.marginLeft = '8px';
        card.appendChild(a);
      }
      box.appendChild(card);
    });
    (d.dismissed_cards || []).forEach(c => {
      const card = el('div','card');
      card.appendChild(el('div','t', c.title));
      card.appendChild(el('div','s',
        'DISMISSED — out of the default view until new ' +
        'activity lands. The record itself is untouched, ' +
        'and this dismissal stands on it.'));
      const b = el('button', null, 'Open');
      b.onclick = () => selectCard(c.card_id);
      card.appendChild(b);
      box.appendChild(card);
    });
  }catch(e){ /* panel stays quiet; the thread is the surface */ }
}
async function selectCard(cardId){
  try{
    const r = await fetch('/cards/select', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({asker: askerName(), card_id: cardId})});
    const d = await r.json();
    const m = el('div','msg assistant'); const b = el('div','bubble');
    b.appendChild(el('span','chip ' + (d.ok ? 'OPEN' : 'REFUSED'),
      d.title || cardId));
    b.appendChild(el('div', null, d.eos_message || d.error || ''));
    if (d.terms) b.appendChild(el('div','meta',
      'Terms: ' + d.terms));
    if (d.ok){
      const form = el('div','cform');
      const inputs = {};
      (d.fields || []).forEach(f => {
        if (f === 'door'){
          form.appendChild(el('label', null,
            'Credential door'));
          const sel = document.createElement('select');
          [['skap','My SKAP Vault (EOS never holds the credential)'],
           ['own_credentials','My own credentials, scoped grant']]
            .forEach(([v,t]) => {
              const o = document.createElement('option');
              o.value = v; o.textContent = t; sel.appendChild(o);
            });
          inputs[f] = sel; form.appendChild(sel);
        } else if (f === 'kv_class'){
          form.appendChild(el('label', null, 'Vault class'));
          const sel = document.createElement('select');
          ['MyKV','OrgKV','CompanyKV','GovKV','EDUKV','DevKV'].forEach(v => {
            const o = document.createElement('option');
            o.value = v; o.textContent = v; sel.appendChild(o);
          });
          inputs[f] = sel; form.appendChild(sel);
        } else if (f === 'mode'){
          form.appendChild(el('label', null, 'Hive preference'));
          const sel = document.createElement('select');
          ['on','off'].forEach(v => {
            const o = document.createElement('option');
            o.value = v; o.textContent = v; sel.appendChild(o);
          });
          inputs[f] = sel; form.appendChild(sel);
        } else {
          const inp = document.createElement('input');
          inp.placeholder = f === 'storage_path'
            ? 'Storage location (absolute path)' : f;
          inputs[f] = inp; form.appendChild(inp);
        }
      });
      const row = el('div');
      const yes = el('button','cbtn','Proceed');
      const no = el('button','cbtn ghost','Not now');
      yes.onclick = async () => {
        const params = {};
        Object.keys(inputs).forEach(k => params[k] = inputs[k].value);
        await proceedCard(cardId, true, params);
        form.remove();
      };
      no.onclick = async () => {
        await proceedCard(cardId, false, {});
        form.remove();
      };
      row.appendChild(yes); row.appendChild(no);
      form.appendChild(row);
      b.appendChild(form);
    }
    m.appendChild(b); col.appendChild(m); scroll();
  }catch(e){ /* the thread stays the surface */ }
}
async function proceedCard(cardId, proceed, params){
  try{
    const r = await fetch('/cards/proceed', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({asker: askerName(), card_id: cardId,
        proceed: proceed, params: params})});
    const d = await r.json();
    addAnswer({standing: d.standing || (d.ok ? 'ANSWERED' : 'ERROR'),
      answer: d.eos_message || d.failed_predicate || d.error || '',
      usage_receipt: d.usage_receipt});
  }catch(e){ /* as above */ }
  loadDeck();
}
addAnswer({standing:'DEFINED',
  answer:'I am EOS, the StegVerse ecosystem\\'s knowledge surface. ' +
    'Ask, and the answer carries its standing: determined, with the ' +
    'determination cited; open, with the matter named; or refused, ' +
    'with the refusal receipted. Ask "What are you?", "What is EOS?", ' +
    'or "What can you reference?" and I will answer from my standing ' +
    'definitions.',
  citations:[{definition_id:'what-is-eos',
    source:'Standing definitions register of the EOS app'}]});
async function loadHistory(){
  try{
    const r = await fetch('/history.json?asker=' +
      encodeURIComponent(askerName()));
    const d = await r.json();
    (d.entries || []).forEach(en => {
      addUser(en.question, [['Asker', askerName()],
        ['Asked', en.asked_at || '']]);
      addAnswer({standing: en.standing, answer: en.answer,
        citations: en.citations, matter_id: en.matter_id,
        positions: en.positions,
        failed_predicate: en.failed_predicate,
        refusal_receipt: en.refusal_receipt,
        spend: en.spend, costing: en.costing});
    });
  }catch(e){ /* history reloads on the next open; the composer
              below is the surface */ }
}
function setViewMode(mode){
  const t = document.getElementById('thread');
  t.classList.remove('m-conversation','m-receipts','m-combined');
  t.classList.add('m-' + mode);
  document.querySelectorAll('.vtab').forEach(b =>
    b.classList.toggle('active', b.dataset.mode === mode));
  try{ localStorage.setItem('eosViewMode', mode); }catch(e){}
}
document.querySelectorAll('.vtab').forEach(b =>
  b.onclick = () => setViewMode(b.dataset.mode));
let savedMode = 'conversation';
try{ savedMode = localStorage.getItem('eosViewMode') || 'conversation'; }
catch(e){}
if (!['conversation','receipts','combined'].includes(savedMode))
  savedMode = 'conversation';
setViewMode(savedMode);
loadHistory();
// Flow crossings: only ids are kept here; everything shown is read
// from the crossing record when the reader asks for it.
function crossingIds(){
  try{ return JSON.parse(localStorage.getItem('eosCrossings')) || []; }
  catch(e){ return []; }
}
async function crossingAct(box, url, body){
  try{
    const r = await fetch(url, body ? {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify(body)} : undefined);
    renderCrossing(box, await r.json());
  }catch(err){
    box.appendChild(el('div', null, 'The surface did not answer: ' + err));
  }
}
function renderCrossing(box, v){
  box.textContent = '';
  if (!v.ok){
    box.appendChild(el('div', null, v.failed_predicate || v.error || ''));
    return;
  }
  const w = v.window;
  box.appendChild(el('div','meta','Prompt: ' + v.prompt));
  box.appendChild(el('strong', null,
    (w.complete ? 'Complete' : 'Incomplete') + ' · integrity ' +
    w.integrity_percent + '% · ' + w.closed + ' of ' + w.addressed +
    ' closed'));
  const bar = el('div');
  bar.style.cssText = 'position:relative;height:8px;margin:6px 0;' +
    'background:var(--line)';
  const fill = el('div');
  fill.style.cssText = 'height:100%;background:var(--det);width:' +
    w.integrity_percent + '%';
  bar.appendChild(fill);
  if (w.addressed){
    const mark = el('div');
    mark.title = 'threshold';
    mark.style.cssText = 'position:absolute;top:-3px;height:14px;' +
      'width:2px;background:var(--ink);left:calc(' +
      (100 * w.threshold / w.addressed) + '% - 2px)';
    bar.appendChild(mark);
    box.appendChild(bar);
    box.appendChild(el('div', null, 'Threshold ' + w.threshold + ' of ' +
      w.addressed + (w.threshold_reached ? ': reached' : ': not reached')));
  }
  v.parts.forEach(p => box.appendChild(el('div', null,
    p.part_id + ' · ' + p.carrier + ' · ' + p.state)));
  if (!w.complete) box.appendChild(el('div', null,
    'Outstanding: ' + w.outstanding.join(', ')));
  const out = v.response || v.answer_now;
  if (out){
    box.appendChild(el('strong', null, v.response ? 'Response' :
      'Answer Now (incomplete, ' + out.integrity_percent + '%)'));
    out.segments.forEach(s => {
      box.appendChild(el('div', null, s.text));
      const d = el('details','meta');
      d.appendChild(el('summary', null,
        s.part_id + ' · receipt ' + s.cite.seq));
      d.appendChild(el('div', null, s.cite.hash));
      box.appendChild(d);
    });
    if (out.absent.length) box.appendChild(el('div', null,
      'Absent segments: ' + out.absent.join(', ')));
  }
  const receipts = el('div','rcpt');
  receipts.appendChild(el('div','rcpt-h','Crossing record ' +
    v.crossing_id));
  v.receipts.forEach(r => receipts.appendChild(el('div', null,
    r.seq + ' · ' + r.kind + ' · ' + r.hash)));
  box.appendChild(receipts);
  if (!w.complete){
    const again = el('button','cbtn ghost','Refresh');
    again.onclick = () => crossingAct(box,
      '/crossing.json?id=' + v.crossing_id);
    const now = el('button','cbtn','Answer Now');
    now.onclick = () => crossingAct(box, '/crossing/answer-now',
      {crossing_id: v.crossing_id});
    box.appendChild(again); box.appendChild(now);
  }
}
function crossingBox(){
  const m = el('div','msg assistant'); const b = el('div','bubble');
  m.appendChild(b); col.appendChild(m);
  return b;
}
crossingIds().forEach(id =>
  crossingAct(crossingBox(), '/crossing.json?id=' + id));
async function enterCrossing(asker, prompt){
  addUser(prompt, [['Asker', asker],
    ['Asked', new Date().toLocaleString()]]);
  const box = crossingBox();
  try{
    const r = await fetch('/crossing', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({asker: asker, prompt: prompt})});
    const v = await r.json();
    renderCrossing(box, v);
    if (v.ok) localStorage.setItem('eosCrossings',
      JSON.stringify(crossingIds().concat(v.crossing_id)));
  }catch(err){
    box.textContent = 'The surface did not answer: ' + err;
  }
  scroll();
}
document.getElementById('composer').onsubmit = async (e) => {
  e.preventDefault();
  const qbox = document.getElementById('q');
  const q = qbox.value.trim(); if (!q) return;
  const asker = document.getElementById('asker').value || 'guest';
  const hive = document.getElementById('hive').checked;
  const capability = document.getElementById('capability').value || 'answer';
  if (document.getElementById('flow').checked){
    qbox.value = '';
    await enterCrossing(asker, q);
    return;
  }
  addUser(q, [['Asker', asker], ['Asked', new Date().toLocaleString()],
    ['Hive', hive ? 'on' : 'off'], ['Capability', capability]]);
  qbox.value = '';
  const send = document.getElementById('send'); send.disabled = true;
  try{
    const r = await fetch('/query', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({asker: asker, question: q,
        hive: hive, capability: capability})});
    addAnswer(await r.json());
  }catch(err){
    addAnswer({standing:'ERROR', answer:'The surface did not answer: ' + err});
  }
  send.disabled = false; qbox.focus();
};
document.getElementById('q').addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey){
    e.preventDefault();
    document.getElementById('composer').requestSubmit();
  }
});
</script>
</body></html>"""


def face():
    return app_face()


def query_face():
    return app_face()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else (
            body if isinstance(body, str) else json.dumps(
                body, indent=1)).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_anchor(self, result):
        code, body, *extra = result
        ctype = extra[0] if extra else "application/json"
        data = body if isinstance(body, bytes) else json.dumps(
            body, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if code == 402:
            self.send_header("WWW-Authenticate", "x402")
        self.end_headers()
        self.wfile.write(data)

    def _send_cors(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else (
            body if isinstance(body, str) else json.dumps(
                body, indent=1)).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods",
                         "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self._send_cors(204, b"")

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/media/submit":
            from urllib.parse import parse_qs
            q = {k: v[0] for k, v in parse_qs(query).items()}
            res = MEDIA.record_result(
                q.get("entry_id") or "", q.get("format") or "",
                q.get("model") or "", q.get("poster_ref") or "",
                q.get("text") or "", q.get("access") or "")
            self._send_cors(200 if res.get("ok") else 400, res)
            return
        try:
            if path == "/":
                self._send(200, face(), "text/html; charset=utf-8")
            elif path == "/health":
                rep = APP.replay()
                self._send(200, {
                    "status": "ok", "service": "eos-app",
                    "port": PORT,
                    "app_chain": rep["app"].get("verdict"),
                    "chamber_chain": rep["chamber"].get("verdict")})
            elif path == "/api.json":
                self._send(200, CONTRACT)
            elif path == "/buy":
                self._send(200, buy_face(), "text/html; charset=utf-8")
            elif path == "/query":
                self._send(200, query_face(),
                           "text/html; charset=utf-8")
            elif path == "/crossing.json":
                from urllib.parse import parse_qs
                res = CROSSINGS.view(
                    parse_qs(query).get("id", [""])[0])
                self._send(200 if res["ok"] else 404, res)
            elif path == "/lanes.json":
                cap = "answer"
                for pair in query.split("&"):
                    if pair.startswith("capability="):
                        from urllib.parse import unquote
                        cap = unquote(pair.split("=", 1)[1]) or cap
                self._send(200, QS.lane_selection(cap))
            elif path == "/query/refusals":
                self._send(200, {
                    "replay": QS.refusal_chain.replay(),
                    "entries": QS.refusal_chain._read_all()})
            elif path == "/query/refusals/replay":
                self._send(200, {
                    "replay": QS.refusal_chain.replay()})
            elif path == "/filing-gate.json":
                self._send(200, GATE.gate_state())
            elif path == "/docket.json":
                self._send(200, public_docket())
            elif path == "/definition.json":
                did = ""
                for pair in query.split("&"):
                    if pair.startswith("id="):
                        from urllib.parse import unquote
                        did = unquote(pair.split("=", 1)[1])
                self._send(200, definition_public(did))
            elif path == "/history.json":
                asker = "guest"
                for pair in query.split("&"):
                    if pair.startswith("asker="):
                        from urllib.parse import unquote
                        asker = unquote(
                            pair.split("=", 1)[1]) or asker
                self._send(200, V2.history(asker))
            elif path == "/cards.json":
                connected = APP.connected_kvs()
                cards = [c | {"eos_connected":
                              c["kv_id"] in connected}
                         for c in APP.vault_cards()]
                self._send(200, {"cards": cards})
            elif path == "/deck.json":
                asker = "guest"
                for pair in query.split("&"):
                    if pair.startswith("asker="):
                        from urllib.parse import unquote
                        asker = unquote(
                            pair.split("=", 1)[1]) or asker
                self._send(200, V2.deck(asker))
            elif path == "/activity.json":
                asker = "guest"
                for pair in query.split("&"):
                    if pair.startswith("asker="):
                        from urllib.parse import unquote
                        asker = unquote(
                            pair.split("=", 1)[1]) or asker
                self._send(200, V2.activity(asker))
            elif path == "/save-locally.json":
                asker = "guest"
                for pair in query.split("&"):
                    if pair.startswith("asker="):
                        from urllib.parse import unquote
                        asker = unquote(
                            pair.split("=", 1)[1]) or asker
                self._send(200, V2.save_locally_card(asker))
            elif path == "/costs.json":
                self._send(200, v2_surface.cost_estimates())
            elif path == "/bars.json":
                asker = "guest"
                for pair in query.split("&"):
                    if pair.startswith("asker="):
                        from urllib.parse import unquote
                        asker = unquote(
                            pair.split("=", 1)[1]) or asker
                self._send(200, V2.bars(asker))
            elif path == "/vault":
                asker = "guest"
                kv_id = ""
                for pair in query.split("&"):
                    from urllib.parse import unquote
                    if pair.startswith("asker="):
                        asker = unquote(
                            pair.split("=", 1)[1]) or asker
                    elif pair.startswith("kv_id="):
                        kv_id = unquote(pair.split("=", 1)[1])
                if not kv_id:
                    self._send(400, {"error": "kv_id required"})
                else:
                    self._send(200, vault_face(asker, kv_id),
                               "text/html; charset=utf-8")
            elif path == "/papers/lunar-comms.pdf":
                with open("/home/hatch/workspace/lunar-comms-build/gen05/paper/PAPER__01.pdf", "rb") as fh:
                    self._send(200, fh.read(), "application/pdf")
            elif path == "/demos/agent-plan-spin-bundle.zip":
                with open("/home/hatch/workspace/agent-plan-build/demo/AGENT__PLAN__SPIN__VERIFY__BUNDLE.zip", "rb") as fh:
                    self._send(200, fh.read(), "application/zip")
            elif path == "/demos/agent-plan-spin.pdf":
                with open("/home/hatch/workspace/agent-plan-build/demo/AGENT__PLAN__DEMO__SPIN__01.pdf", "rb") as fh:
                    self._send(200, fh.read(), "application/pdf")
            elif path == "/anchor":
                self._send(200, anchor_face(), "text/html; charset=utf-8")
            elif path in READ_ROUTES:
                self._send_anchor(ANCHOR_HTTP.handle("GET", self.path))
            elif path == "/anchor/guide":
                with open(f"{HOME}/workspace/anchor-service/"
                          "guide.html", "rb") as fh:
                    self._send(200, fh.read(),
                               "text/html; charset=utf-8")
            elif path == "/anchor/test":
                with open(f"{HOME}/workspace/anchor-service/"
                          "test.html", "rb") as fh:
                    self._send(200, fh.read(),
                               "text/html; charset=utf-8")
            elif path == "/anchor/sample-client.py":
                with open(f"{HOME}/workspace/anchor-service/"
                          "sample_client.py", "rb") as fh:
                    self._send(200, fh.read(),
                               "text/plain; charset=utf-8")
            elif path == "/media":
                self._send(200, media_face(),
                           "text/html; charset=utf-8")
            elif path == "/media/entries":
                self._send_cors(200, {"replay": MEDIA.replay(),
                                      "entries": MEDIA.entries()})
            elif path == "/media/chain":
                self._send_cors(200, {"replay": MEDIA.replay(),
                                      "entries": MEDIA._read_all()})
            elif path == "/media/verify":
                digest = ""
                for pair in query.split("&"):
                    if pair.startswith("digest="):
                        digest = pair.split("=", 1)[1]
                self._send_cors(200, {"replay": MEDIA.replay(),
                                      "digest": digest,
                                      "media_entries":
                                      MEDIA.lookup_digest(digest)})
            elif path == "/media/player":
                with open(f"{HOME}/workspace/media-poc/page/"
                          "index.html", "rb") as fh:
                    self._send_cors(200, fh.read(),
                                    "text/html; charset=utf-8")
            elif path.startswith("/media/files/"):
                parts = path.split("/")
                clip = parts[3] if len(parts) > 3 else ""
                fname = parts[4] if len(parts) > 4 else ""
                known = {e["entry_id"] for e in MEDIA.entries()}
                fpath = os.path.join(MEDIA_HLS, clip, fname)
                if clip not in known or ".." in fname or \
                        not os.path.isfile(fpath):
                    self._send_cors(404, {"error": "not found"})
                else:
                    ctype = ("application/vnd.apple.mpegurl"
                             if fname.endswith(".m3u8")
                             else "video/mp2t")
                    with open(fpath, "rb") as fh:
                        self._send_cors(200, fh.read(), ctype)
            elif path.startswith("/media/frames/"):
                parts = path.split("/")
                clip = parts[3] if len(parts) > 3 else ""
                fname = parts[4] if len(parts) > 4 else ""
                known = {e["entry_id"] for e in MEDIA.entries()}
                fpath = os.path.join(MEDIA_FRAMES, clip, fname)
                if clip not in known or ".." in fname or \
                        not os.path.isfile(fpath):
                    self._send_cors(404, {"error": "not found"})
                else:
                    ctype = ("image/jpeg" if fname.endswith(".jpg")
                             else "text/csv; charset=utf-8")
                    with open(fpath, "rb") as fh:
                        self._send_cors(200, fh.read(), ctype)
            elif path.startswith("/media/source/"):
                clip = path.split("/")[3] if len(path.split("/")) > 3 else ""
                known = {e["entry_id"] for e in MEDIA.entries()}
                fpath = os.path.join(MEDIA_SRC, clip + ".mp4")
                if clip not in known or not os.path.isfile(fpath):
                    self._send_cors(404, {"error": "not found"})
                else:
                    with open(fpath, "rb") as fh:
                        self._send_cors(200, fh.read(), "video/mp4")
            elif path.startswith("/media/packages/"):
                fname = path.split("/")[3] if len(path.split("/")) > 3 else ""
                fpath = os.path.join(MEDIA_PACKAGES, fname)
                if ".." in fname or not fname.endswith(".zip") or \
                        not os.path.isfile(fpath):
                    self._send_cors(404, {"error": "not found"})
                else:
                    with open(fpath, "rb") as fh:
                        self._send_cors(200, fh.read(), "application/zip")
            elif path.startswith("/media/door/"):
                fmt = path.split("/")[3] if len(path.split("/")) > 3 else ""
                fname = ("door-frames.html" if fmt == "frames"
                         else "door-traditional.html")
                with open(f"{HOME}/workspace/media-poc/page/"
                          f"{fname}", "rb") as fh:
                    self._send_cors(200, fh.read(),
                                    "text/html; charset=utf-8")
            elif path == "/media/assess":
                with open(f"{HOME}/workspace/media-poc/page/"
                          "assess.html", "rb") as fh:
                    self._send_cors(200, fh.read(),
                                    "text/html; charset=utf-8")
            elif path == "/media/results":
                eid = "vid-001"
                for pair in query.split("&"):
                    if pair.startswith("entry_id="):
                        eid = pair.split("=", 1)[1] or eid
                self._send_cors(200, {"entry_id": eid,
                                      "results": MEDIA.results(eid)})
            elif path == "/rundown":
                viewer = "guest"
                for pair in query.split("&"):
                    if pair.startswith("viewer="):
                        viewer = pair.split("=", 1)[1] or "guest"
                self._send(200, APP.rundown(viewer))
            else:
                self._send(404, {"error": "not found"})
        except Exception as exc:
            self._send(500, {"error": type(exc).__name__})

    def do_POST(self):
        path = self.path.partition("?")[0]
        if path in WRITE_ROUTES:
            length = content_length(self.headers)
            if length is None:
                self._send_anchor(ANCHOR_HTTP.reject_bad_length(
                    self.headers, self.client_address[0]))
                return
            if length > ANCHOR_HTTP.max_body_bytes:
                self.close_connection = True
                self._send_anchor(ANCHOR_HTTP.reject_large(
                    self.headers, self.client_address[0]))
                return
            body = self.rfile.read(length)
            self._send_anchor(ANCHOR_HTTP.handle(
                "POST", self.path, self.headers, body,
                self.client_address[0]))
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            act_id = f"act-{os.urandom(4).hex()}"
            if self.path == "/ask":
                question = (body.get("question") or "").strip()
                if not question:
                    self._send(400, {"error": "question required"})
                    return
                asker = body.get("asker", "guest")
                # Identity/scope questions and filed-patent
                # facts answer from the standing definitions
                # register; a question seeking an unfiled patent
                # matter's determination is refused with the
                # withholding, receipted on the query-refusal
                # chain, identically to /query (cure of the
                # 5-day audit's R-1, 2026-12-08). Everything
                # else proceeds to EOSApp.ask() unchanged.
                dres = QS.definition_for_ask(act_id, asker,
                                             question)
                if dres is not None:
                    # A definitions answer carries no "ok" key
                    # and is served 200; the filing-status
                    # gate's refusal of a locked definition
                    # carries ok False and is served 400, like
                    # the withholding refusal below.
                    self._send(200 if dres.get("ok", True)
                               else 400, dres)
                    return
                refusal = QS.patent_refusal_for_ask(asker,
                                                    question)
                if refusal is not None:
                    self._send(400, refusal)
                    return
                result = APP.ask(act_id, asker, question)
                self._send(200, result)
            elif self.path == "/query":
                question = (body.get("question") or "").strip()
                if not question:
                    self._send(400, {"error": "question required"})
                    return
                result = QS.query(
                    act_id, body.get("asker", "guest"), question,
                    hive=bool(body.get("hive", True)),
                    capability=(body.get("capability")
                                or "answer"),
                    paid_limit=body.get("paid_limit"),
                    declared_draw=body.get("declared_draw"))
                if result.get("ok"):
                    result = V2.after_query(
                        body.get("asker", "guest"), question,
                        result)
                V2.record_history(body.get("asker", "guest"),
                                  question, result)
                self._send(200 if result.get("ok") else 400,
                           result)
            elif self.path == "/crossing":
                prompt = (body.get("prompt") or "").strip()
                if not prompt:
                    self._send(400, {"error": "prompt required"})
                    return
                res = CROSSINGS.enter(
                    body.get("asker", "guest"), prompt)
                self._send(200 if res["ok"] else 400, res)
            elif self.path == "/crossing/answer-now":
                res = CROSSINGS.answer_now(body.get("crossing_id"))
                self._send(200 if res["ok"] else 400, res)
            elif self.path == "/cards/select":
                card_id = (body.get("card_id") or "").strip()
                if not card_id:
                    self._send(400, {"error": "card_id required"})
                    return
                res = V2.select_card(
                    body.get("asker", "guest"), card_id)
                self._send(200 if res.get("ok") else 400, res)
            elif self.path == "/cards/proceed":
                card_id = (body.get("card_id") or "").strip()
                if not card_id:
                    self._send(400, {"error": "card_id required"})
                    return
                res = V2.proceed_card(
                    act_id, body.get("asker", "guest"), card_id,
                    bool(body.get("proceed")),
                    body.get("params") or {})
                self._send(200 if res.get("ok") else 400, res)
            elif self.path == "/app/open":
                res = V2.open_app(
                    body.get("asker", "guest"),
                    body.get("presented") or {})
                self._send(200, res)
            elif self.path == "/workspace/express":
                res = V2.ws_express(
                    act_id, body.get("asker", "guest"),
                    body.get("params") or {})
                self._send(200 if res.get("ok") else 400, res)
            elif self.path == "/workspace/ask-across":
                res = V2.ws_ask_across(
                    act_id, body.get("asker", "guest"),
                    body.get("params") or {})
                self._send(200 if res.get("ok") else 400, res)
            elif self.path == "/connect":
                kv_id = (body.get("kv_id") or "").strip()
                if not kv_id:
                    self._send(400, {"error": "kv_id required"})
                    return
                self._send(200, APP.connect(
                    act_id, body.get("asker", "guest"), kv_id))
            elif self.path == "/act":
                kv_id = (body.get("kv_id") or "").strip()
                act = body.get("act") or {}
                if not kv_id or not act.get("kind"):
                    self._send(400, {"error": "kv_id and act.kind "
                                               "required"})
                    return
                self._send(200, APP.act_through(act_id, kv_id, act))
            elif self.path == "/media/play":
                res = MEDIA.open_play(body.get("entry_id") or "",
                                      body.get("viewer_ref") or "",
                                      body.get("transport") or "")
                self._send_cors(200 if res.get("ok") else 400, res)
            elif self.path == "/media/segment":
                res = MEDIA.report_segment(
                    body.get("play_id") or "", body.get("seg"),
                    body.get("sha256") or "", body.get("bytes"))
                self._send_cors(200 if res.get("ok") else 400, res)
            elif self.path == "/media/complete":
                res = MEDIA.complete_play(body.get("play_id") or "")
                self._send_cors(200 if res.get("ok") else 400, res)
            elif self.path == "/media/settle":
                res = MEDIA.settle_play(body.get("play_id") or "",
                                        body.get("payment_ref"))
                self._send_cors(200 if res.get("ok") else 400, res)
            elif self.path == "/media/results":
                res = MEDIA.record_result(
                    body.get("entry_id") or "",
                    body.get("format") or "",
                    body.get("model") or "",
                    body.get("poster_ref") or "",
                    body.get("text") or "",
                    body.get("access") or "")
                self._send_cors(200 if res.get("ok") else 400, res)
            elif self.path == "/media/replay":
                res = MEDIA.record_frame_replay(
                    body.get("entry_id") or "",
                    body.get("viewer_ref") or "",
                    body.get("frames_verified"))
                self._send_cors(200 if res.get("ok") else 400, res)
            elif self.path == "/cards/open":
                text = body.get("text") or ""
                self._send(200, APP.open_cards(text))
            else:
                self._send(404, {"error": "not found"})
        except Exception as exc:
            self._send(500, {"error": type(exc).__name__})


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
