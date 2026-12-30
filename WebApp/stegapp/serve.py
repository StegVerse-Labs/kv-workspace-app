"""StegApp face origin: renders StegApp per request from the ledgers,
on 127.0.0.1:8836. GET / is the Messaging face (the correspondence
chain, with the Contacts margin); GET /contacts is the Contacts
service. POST /alias receipts a contact_alias act on the Contacts
chain - the alias stands from the record, so the list recomputes
with it. The public name binding (stegapp.stegverse.org) rides the
tunnel ingress + DNS, the same carriage as steglearn.stegverse.org."""
import sys, os, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
STATE_ROOT = os.environ.get("STEGAPP_STATE_ROOT",
                            os.path.join(HERE, "state"))
_kv_dir = os.environ.get("STEGAPP_KV_ASSISTANT_DIR")
if _kv_dir:
    sys.path.insert(0, _kv_dir)
try:
    import stegapp
    from kv_assistant import resident as R
except ImportError as _e:  # fail closed, naming the missing input
    raise SystemExit(
        "StegApp face requires the kv_assistant package (F01 KV package "
        "carriage) on the path: set STEGAPP_KV_ASSISTANT_DIR to its "
        "parent directory. Import failed: %s" % _e)
from http.server import BaseHTTPRequestHandler, HTTPServer

MSG_ROOT = os.path.join(STATE_ROOT, "correspondence-kv", "root")
CONTACTS_ROOT = os.path.join(STATE_ROOT, "contacts-kv", "root")

def render(root, service):
    fd, path = tempfile.mkstemp(suffix=".html"); os.close(fd)
    stegapp.render(root, service, path)
    body = open(path, "rb").read(); os.unlink(path)
    return body

# ------------------------------------------------------- terms --
# The terms bundle and the acceptance gate (owner decisions,
# 2026-12-16): the platform is flatly 18 AND UP; acceptance of the
# current terms - opened, read to the bottom, and attested - is
# receipted on the user's own node/KV chain, and must stand before
# the user may send or read messages or read/post commons posts
# under that identity. The gate binds product send/read acts only:
# chain replay, verification, and the public chain surfaces are
# never gated. The canonical bundle lives in TERMS_DIR; both doors
# (this face and the StegLearn face) serve the same files, so the
# binding hash - the SHA-256 of terms-of-service.md - matches by
# construction. STEGAPP_TERMS_DIR exists so a test instance can
# point the checker at a modified copy (a simulated version
# change) without touching the canonical bundle.

TERMS_DIR = os.environ.get(
    "STEGAPP_TERMS_DIR", os.path.join(HERE, "terms"))
TERMS_DOCS = {"terms": "terms-of-service.md",
              "privacy": "privacy-policy.md",
              "dmca": "dmca-policy.md"}
ATTESTATION_TEXT = ("I am 18 years of age or older and I accept "
                    "these Terms of Service.")
TERMS_DRAFT_STATUS = "DRAFT FOR COUNSEL REVIEW"


class _GateRefusal(Exception):
    """A send/read act refused by the acceptance gate; the text is
    the determination, naming the missing acceptance."""


def terms_bundle():
    """The canonical bundle as it stands now: the version (from
    the VERSION file) and the SHA-256 of each document, computed
    from the files at query time - so a new version re-gates by
    construction, with no second copy of the truth."""
    import hashlib as _hl
    out = {"version": None, "draft_status": TERMS_DRAFT_STATUS}
    try:
        for line in open(os.path.join(TERMS_DIR, "VERSION")):
            if line.startswith("version:"):
                out["version"] = line.split(":", 1)[1].strip()
    except Exception:
        pass
    for key, name in TERMS_DOCS.items():
        try:
            data = open(os.path.join(TERMS_DIR, name), "rb").read()
            out[key + "_sha256"] = _hl.sha256(data).hexdigest()
            out[key + "_bytes"] = len(data)
        except Exception:
            out[key + "_sha256"] = None
    return out


def terms_doc_text(key):
    with open(os.path.join(TERMS_DIR, TERMS_DOCS[key]),
              encoding="utf-8") as f:
        return f.read()


def _md_inline(t):
    import html as _h, re as _re
    t = _h.escape(t)
    t = _re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = _re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = _re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"<a href='\2'>\1</a>", t)
    return t


def _md_html(md):
    """The small markdown form the terms bundle is written in:
    headings, paragraphs, dash lists, blockquotes, rules, bold,
    code, links. Both doors render the canonical text with this
    same form."""
    out, para, in_list = [], [], False

    def flush():
        if para:
            out.append("<p>" + _md_inline(" ".join(para)) + "</p>")
            del para[:]

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for raw in md.split("\n"):
        s = raw.strip()
        if s.startswith("### "):
            flush(); close_list()
            out.append("<h3>" + _md_inline(s[4:]) + "</h3>")
        elif s.startswith("## "):
            flush(); close_list()
            out.append("<h2>" + _md_inline(s[3:]) + "</h2>")
        elif s.startswith("# "):
            flush(); close_list()
            out.append("<h1>" + _md_inline(s[2:]) + "</h1>")
        elif s.startswith("- "):
            flush()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>" + _md_inline(s[2:]) + "</li>")
        elif s.startswith("> "):
            flush(); close_list()
            out.append("<blockquote>" + _md_inline(s[2:]) + "</blockquote>")
        elif s == "---":
            flush(); close_list()
            out.append("<hr>")
        elif not s:
            flush(); close_list()
        else:
            para.append(s)
    flush(); close_list()
    return "\n".join(out)


def _acceptance_entries(res):
    """Every terms acceptance standing on this chain, oldest
    first: the assistant-side receipts of terms_acceptance acts."""
    out = []
    for e in res.chain.entries:
        if e.get("side") == "assistant" and e.get("kind") == "receipt" \
                and e.get("act_kind") == "terms_acceptance":
            out.append(e)
    return out


def standing_acceptance(res, bundle=None):
    """(standing, latest): the acceptance whose terms_sha256
    equals the CURRENT canonical hash - the gate's whole
    predicate - and the latest acceptance of any version, kept
    for disclosure on the gate screen."""
    bundle = bundle or terms_bundle()
    entries = _acceptance_entries(res)
    latest = entries[-1] if entries else None
    standing = None
    for e in entries:
        if (e.get("refs") or {}).get("terms_sha256") == \
                bundle.get("terms_sha256"):
            standing = e
    return standing, latest


def terms_refusal(res, bundle=None):
    """None if the gate stands open for this identity; otherwise
    the determination text naming the missing acceptance."""
    bundle = bundle or terms_bundle()
    standing, latest = standing_acceptance(res, bundle)
    if standing is not None:
        return None
    if latest is not None:
        lr = latest.get("refs") or {}
        return ("terms acceptance does not stand for %s: an acceptance of "
                "an earlier version stands on this chain (version %s), "
                "and the current terms (version %s) require re-acceptance "
                "before sending or reading. Open the terms, read to the "
                "bottom, and accept: the acceptance receipts on this chain."
                % (res.kv_id, lr.get("terms_version"), bundle.get("version")))
    return ("terms acceptance does not stand for %s: no acceptance of the "
            "current terms (version %s) stands on this chain. Open the "
            "terms, read to the bottom, attest that you are 18 years of "
            "age or older, and accept: the acceptance receipts on this "
            "chain, and sending and reading open."
            % (res.kv_id, bundle.get("version")))


def accept_terms_for(root):
    """The acceptance act: a terms_acceptance on this node's own
    chain, binding the current canonical terms hash, the
    18-and-over attestation the user affirmed, the time, and the
    draft status. Idempotent at the standing version: an
    acceptance that already stands is returned, not rewritten.
    After a version change the new acceptance carries a revision
    suffix, because act IDs are idempotency keys on the chain."""
    import datetime as _dt
    res = R.KVAssistantResident(root)
    bundle = terms_bundle()
    standing, _latest = standing_acceptance(res, bundle)
    if standing is not None:
        return {"already": True, "act_id": standing["act_id"],
                "receipt": standing["hash"],
                "terms_version": bundle["version"],
                "terms_sha256": bundle["terms_sha256"]}
    prior = len(_acceptance_entries(res))
    act_id = "TERMS-ACCEPT-01" if prior == 0 else \
        "TERMS-ACCEPT-01-R%d" % prior
    accepted_at = _dt.datetime.now(_dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    a = res.submit_act({
        "act_id": act_id, "kind": "terms_acceptance",
        "summary": "Terms acceptance: the holder of this identity opened "
                   "the StegApp Terms of Service (version %s), read to "
                   "the bottom, attested 18 years of age or older, and "
                   "accepted. The acceptance binds the terms text by its "
                   "SHA-256 and stands disclosed on this face as the "
                   "acceptance receipt. Status of the terms accepted: %s."
                   % (bundle["version"], TERMS_DRAFT_STATUS),
        "parties": [res.kv_id], "amount": 0,
        "refs": {"terms_version": bundle["version"],
                 "terms_sha256": bundle["terms_sha256"],
                 "attestation": ATTESTATION_TEXT,
                 "accepted_at": accepted_at,
                 "draft_status": TERMS_DRAFT_STATUS}})
    return {"already": False, "act_id": act_id,
            "receipt": a["pair"]["assistant"],
            "terms_version": bundle["version"],
            "terms_sha256": bundle["terms_sha256"],
            "accepted_at": accepted_at}


def acceptance_panel_html(res):
    """The standing acceptance receipt, disclosed on the face:
    version, hash, time, attestation, and the terms links."""
    esc = _html.escape
    standing, _latest = standing_acceptance(res)
    if standing is None:
        return ""
    r = standing.get("refs") or {}
    return ("<div class='card'><b>Your acceptance receipt</b> - your "
            "acceptance of the StegApp Terms of Service stands on this "
            "chain.<br>Version: <span class='mono'>%s</span>"
            "<br>Terms SHA-256: <span class='mono'>%s</span>"
            "<br>Accepted at: %s"
            "<br>Attestation: %s"
            "<br>Status of the terms accepted: %s"
            "<br>Act: <span class='mono'>%s</span> - receipt: "
            "<span class='mono'>%s</span>"
            "<br><a href='/terms'>Read the terms</a> - "
            "<a href='/terms/privacy'>Privacy Policy</a> - "
            "<a href='/terms/dmca'>DMCA Policy</a></div>"
            % (esc(r.get("terms_version") or ""),
               esc(r.get("terms_sha256") or ""),
               esc(r.get("accepted_at") or ""),
               esc(r.get("attestation") or ""),
               esc(r.get("draft_status") or ""),
               esc(standing.get("act_id") or ""), standing["hash"]))


def render_terms_gate(res, face_path):
    """The gate screen a node/KV face renders while no acceptance
    of the current terms stands: what is required, and the route
    to the terms. The chain itself is never gated - replay and
    verification stay open; this screen binds only the product's
    send/read acts."""
    esc = _html.escape
    bundle = terms_bundle()
    _standing, latest = standing_acceptance(res, bundle)
    prior = ""
    if latest is not None:
        lr = latest.get("refs") or {}
        prior = ("<div class='card'>An acceptance stands on this chain "
                 "for an earlier version (version %s, accepted at %s). "
                 "The terms have changed; the current version requires "
                 "re-acceptance.</div>"
                 % (esc(lr.get("terms_version") or ""),
                    esc(lr.get("accepted_at") or "")))
    body = (
        "<h1>Terms acceptance required</h1>"
        "<p class='sub'>Before this identity may send or read messages, "
        "or read or post commons posts, an acceptance of the StegApp "
        "Terms of Service must stand on this chain. StegApp is an 18 "
        "and over service.</p>"
        "<div class='card'><b>Your identity:</b> "
        "<span class='mono'>%s</span></div>"
        "%s"
        "<div class='card'><b>What is required</b><div>Open the terms, "
        "read them to the bottom, attest that you are 18 years of age "
        "or older, and accept. The acceptance is an act on this chain, "
        "binding the terms by their SHA-256 (version %s), and its "
        "receipt stands disclosed on this face from then on.</div>"
        "<p><a href='/terms?as=%s&return=%s'>Open the terms and "
        "accept</a></p></div>"
        "<p class='meta'>The record itself is never gated: this chain's "
        "replay and verification, and the public chain surfaces, stay "
        "open whether or not an acceptance stands. The gate binds only "
        "sending and reading on the product surfaces. Status of the "
        "terms: %s.</p>"
        % (esc(res.kv_id), prior, esc(bundle.get("version") or ""),
           esc(res.kv_id), esc(face_path), esc(TERMS_DRAFT_STATUS)))
    return stegapp._PAGE_SHELL % ("Terms acceptance required", body)


def render_terms_page(doc_key, as_id, return_path):
    """One terms document, served from the canonical bundle. The
    Terms of Service page carries the acceptance control when it
    is opened for an identity (?as=<node or KV id>): the control
    stays disabled until the reader scrolls to the bottom of the
    terms text and affirms the 18-and-over attestation, and the
    acceptance posts to that identity's own accept-terms route."""
    esc = _html.escape
    bundle = terms_bundle()
    titles = {"terms": "StegApp Terms of Service",
              "privacy": "StegApp Privacy Policy",
              "dmca": "StegApp DMCA Policy"}
    doc_html = _md_html(terms_doc_text(doc_key))
    ident_kind, root = None, None
    if as_id:
        if _node_root(as_id):
            ident_kind, root = "node", _node_root(as_id)
        elif _kv_root(as_id):
            ident_kind, root = "kv", _kv_root(as_id)
    banner = ("<div class='card' style='border:2px solid #b00'><b>DRAFT "
              "FOR COUNSEL REVIEW - NOT YET IN FORCE.</b> These terms "
              "are a draft. An acceptance taken under them receipts "
              "the draft status on the accepting chain.</div>")
    if doc_key == "terms":
        links = ("<p class='meta'>Version <span class='mono'>%s</span> - "
                 "Terms SHA-256: <span class='mono'>%s</span><br>"
                 "<a href='/terms/privacy'>Privacy Policy</a> - "
                 "<a href='/terms/dmca'>DMCA Policy</a></p>"
                 % (esc(bundle.get("version") or ""),
                    esc(bundle.get("terms_sha256") or "")))
        doc_block = ("<div id='terms-scroll' style='max-height:55vh;"
                     "overflow-y:auto;border:1px solid #ccc;"
                     "border-radius:8px;padding:12px 14px'>"
                     + doc_html + "</div>")
        accept_block = ""
        if ident_kind:
            res = R.KVAssistantResident(root)
            standing, _l = standing_acceptance(res, bundle)
            ret = return_path or ("/" + ident_kind + "/" + as_id)
            if standing is not None:
                accept_block = (
                    "<div class='card'><b>Your acceptance of this version "
                    "already stands</b> on this chain: act "
                    "<span class='mono'>%s</span>, receipt "
                    "<span class='mono'>%s</span>. "
                    "<a href='%s'>Return to your face</a></div>"
                    % (esc(standing["act_id"]), standing["hash"],
                       esc(ret)))
            else:
                accept_block = (
                    "<div class='card'><b>Accept the terms</b>"
                    "<div>Scroll to the bottom of the terms above; the "
                    "acceptance control opens when the bottom is "
                    "reached. Accepting receipts a terms_acceptance act "
                    "on this identity's own chain, binding version %s "
                    "by its SHA-256.</div>"
                    "<label><input type='checkbox' id='t-attest'> "
                    "%s</label><br>"
                    "<button id='t-accept' disabled>Accept the "
                    "terms</button>"
                    "<div id='t-note' class='meta'></div></div>"
                    "<script>(function(){"
                    " var sc = document.getElementById('terms-scroll');"
                    " var btn = document.getElementById('t-accept');"
                    " var box = document.getElementById('t-attest');"
                    " var bottom = false;"
                    " function upd(){ btn.disabled = !(bottom && box.checked); }"
                    " function check(){ if(sc.scrollTop + sc.clientHeight >= sc.scrollHeight - 8){ bottom = true; upd(); } }"
                    " sc.addEventListener('scroll', check);"
                    " box.addEventListener('change', upd); check();"
                    " btn.onclick = async function(){"
                    "   var note = document.getElementById('t-note');"
                    "   try {"
                    "     var r = await fetch('/%s/%s/accept-terms', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({attested: true})});"
                    "     var j = await r.json();"
                    "     if(!j.ok) throw new Error(j.error || 'origin refused');"
                    "     note.innerHTML = 'Acceptance receipted on your chain: <span class=mono>' + j.receipt + '</span> (act ' + j.act_id + ', version ' + j.terms_version + '). Returning to your face.';"
                    "     setTimeout(function(){ location.href = %s; }, 1400);"
                    "   } catch(err){ note.textContent = 'The acceptance was refused: ' + err.message; }"
                    " };"
                    "})();</script>"
                    % (esc(bundle.get("version") or ""),
                       esc(ATTESTATION_TEXT), ident_kind, as_id,
                       json.dumps(ret)))
        else:
            accept_block = ("<div class='card'>Acceptance happens from "
                            "your own node or KV face: open your face, "
                            "and its gate brings you here with your "
                            "identity named.</div>")
    else:
        others = " - ".join(
            "<a href='%s'>%s</a>" % (p, t) for p, t in
            [("/terms", "Terms of Service"),
             ("/terms/privacy", "Privacy Policy"),
             ("/terms/dmca", "DMCA Policy")] if t != titles[doc_key])
        links = ("<p class='meta'>Version <span class='mono'>%s</span> - "
                 "SHA-256: <span class='mono'>%s</span><br>%s</p>"
                 % (esc(bundle.get("version") or ""),
                    esc(bundle.get(doc_key + "_sha256") or ""), others))
        doc_block = doc_html
        accept_block = ""
    body = (banner + "<h1>" + titles[doc_key] + "</h1>" + links
            + doc_block + accept_block)
    return stegapp._PAGE_SHELL % (titles[doc_key], body)

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="text/html; charset=utf-8", headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)
    def _send_org_posts(self, org_id):
        """One org's commons as JSON: its standing, its membership
        roll, and its posts, folded from its chain at query time."""
        res = _org_resident(org_id)
        verdict = _verdict_dict(res)
        payload = {"org": org_id, "address": org_id,
                   "entries": verdict.get("entries"),
                   "head": verdict.get("terminal_anchor"),
                   "verdict": verdict.get("verdict"),
                   "members": _org_members(org_id, res),
                   "posts": _org_posts(org_id, res)}
        self._send(200, json.dumps(payload).encode(), "application/json",
                   {"Access-Control-Allow-Origin": "*"})
    def do_GET(self):
        _tpath = self.path.split("?")[0]
        if _tpath in ("/terms", "/terms/privacy", "/terms/dmca"):
            # The terms documents: public reads, never gated - the
            # gate binds send/read acts on the product surfaces,
            # not the reading of the terms themselves.
            import urllib.parse as _upt
            _q = _upt.parse_qs(_upt.urlparse(self.path).query)
            _doc = {"/terms": "terms", "/terms/privacy": "privacy",
                    "/terms/dmca": "dmca"}[_tpath]
            _as = (_q.get("as") or [""])[0]
            _ret = (_q.get("return") or [""])[0]
            self._send(200, render_terms_page(_doc, _as, _ret).encode())
            return
        if self.path.startswith("/contacts"):
            self._send(200, render(CONTACTS_ROOT, "contacts"))
        elif self.path.startswith("/messaging"):
            self._send(200, render(MSG_ROOT, "messaging"))
        elif self.path.strip("/") == "package":
            body = open(os.environ.get("STEGAPP_PACKAGE_PATH", os.path.join(STATE_ROOT, "packages", "PORTABLE__DEPLOYMENT__PACKAGE__GEN__03.zip")), "rb").read()
            self._send(200, body, "application/zip")
        elif self.path.strip("/") in ("media", "anchor", "rails"):
            fd, path = tempfile.mkstemp(suffix=".html"); os.close(fd)
            stegapp.render_service_page(self.path.strip("/"), path)
            body = open(path, "rb").read(); os.unlink(path)
            if self.path.strip("/") == "anchor":
                block = ("<section><h2>Portable deployment package</h2>"
                  "<p>PORTABLE__DEPLOYMENT__PACKAGE__GEN__03 &mdash; continuity search in portable form: "
                  "a receipted filing and retrieval layer that runs entirely on your own machine.</p>"
                  "<p><a href=\"/package\">Download the package (zip, 18,671 bytes)</a></p>"
                  "<p>SHA-256: b40a37d4aeeb9a309ad5b6c8bfe34a48bed16d999d119de2caac739a1f854616<br>"
                  "Anchored on this chain at entry 80, receipt 60d11357687af318c653a35e82e321b5727586ae0c43b0bd727e2107234f93f1. "
                  "Recompute the downloaded zip's SHA-256 and check it against the anchored digest before trusting it.</p>"
                  "<p>Run it, record your result with the package's results.py, and place your result digest "
                  "on this same chain from this page: your result stands beside the package, under your own act.</p></section>").encode()
                body = body.replace(b"</body>", block + b"</body>") if b"</body>" in body else body + block
            self._send(200, body)
        elif self.path == "/demo":
            # The StegLearn lesson placed the /demo address; it now
            # redirects to the canonical invitation link, so the
            # placed link stays true and lands on the live path.
            slug, _profile = resolve_profile(None)
            self.send_response(303)
            self.send_header("Location", "/m/" + slug)
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path.startswith("/m/"):
            slug = self.path[3:].strip("/")
            slug, profile = resolve_profile(slug or None)
            if profile is None:
                self._send(404, b"no such Messenger profile", "text/plain"); return
            node_id, _root = establish_node(slug, profile)
            self.send_response(303)
            self.send_header("Location", "/node/" + node_id)
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path.startswith("/demo/"):
            # A node address from the earlier demo build: redirect to
            # the node's live Messenger address, where its record
            # stands under the same node ID.
            node_id = self.path[len("/demo/"):].strip("/")
            if _node_root(node_id) is None:
                self._send(404, b"no such node", "text/plain"); return
            self.send_response(303)
            self.send_header("Location", "/node/" + node_id)
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif self.path.startswith("/node/"):
            root = _node_root(self.path[len("/node/"):].strip("/"))
            if root is None:
                self._send(404, b"no such node", "text/plain"); return
            _res = R.KVAssistantResident(root)
            if standing_acceptance(_res)[0] is None:
                # The acceptance gate: the node's message sections
                # (its conversation, its compose surface, its
                # record of messages) do not render until an
                # acceptance of the current terms stands on the
                # node's own chain.
                self._send(200, render_terms_gate(
                    _res, "/node/" + _res.kv_id).encode()); return
            self._send(200, render_node_face(root).encode())
        elif self.path.startswith("/onboarding/"):
            body = render_onboarding_projection(
                self.path[len("/onboarding/"):].strip("/"))
            if body is None:
                self._send(404, b"no such onboarding conversation", "text/plain"); return
            self._send(200, body.encode())
        elif self.path.split("?")[0] == "/org":
            self._send(200, render_org_face().encode())
        elif self.path.split("?")[0] == "/org/posts":
            self._send_org_posts(ORG_ID)
        elif self.path.split("?")[0].startswith("/orgs/"):
            seg = [s for s in self.path.split("?")[0].split("/") if s]
            oid = seg[1] if len(seg) > 1 else ""
            if oid not in ORGS:
                self._send(404, b"no such org", "text/plain")
            elif oid == FOUNDER_ORG:
                # The gated org: no public read. Only a verified
                # member identity - one whose membership stands on
                # the FounderKV chain - is served; every other
                # read is refused, naming the requirement.
                import urllib.parse as _upq
                _q = _upq.parse_qs(_upq.urlparse(self.path).query)
                _identity = (_q.get("as") or [""])[0]
                if not _founder_is_member(_identity):
                    if len(seg) == 3 and seg[2] == "posts":
                        self._send(403, json.dumps(
                            _founder_refusal()).encode(),
                            "application/json",
                            {"Access-Control-Allow-Origin": "*"})
                    else:
                        self._send(403,
                                   _founder_refusal_page().encode())
                elif len(seg) == 2:
                    self._send(200, render_org_face(oid).encode())
                elif len(seg) == 3 and seg[2] == "posts":
                    self._send_org_posts(oid)
                else:
                    self._send(404, b"not found", "text/plain")
            elif len(seg) == 2:
                self._send(200, render_org_face(oid).encode())
            elif len(seg) == 3 and seg[2] == "posts":
                self._send_org_posts(oid)
            else:
                self._send(404, b"not found", "text/plain")
        elif self.path.startswith("/kv/"):
            root = _kv_root(self.path[len("/kv/"):].strip("/"))
            if root is None:
                self._send(404, b"no such KV", "text/plain"); return
            _res = R.KVAssistantResident(root)
            if standing_acceptance(_res)[0] is None:
                # The acceptance gate, as on the node face: the
                # KV's message and commons sections stand behind
                # a standing acceptance on the KV's own chain.
                self._send(200, render_terms_gate(
                    _res, "/kv/" + _res.kv_id).encode()); return
            self._send(200, render_kv_face(root).encode())
        else:
            fd, path = tempfile.mkstemp(suffix=".html"); os.close(fd)
            stegapp.render_landing(path)
            body = open(path, "rb").read(); os.unlink(path)
            self._send(200, body)
    def do_OPTIONS(self):
        _p = self.path.split("?")[0]
        if _p in ("/org/post", "/org/posts") or (
                _p.startswith("/orgs/")
                and (_p.endswith("/post") or _p.endswith("/posts"))):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self._send(404, b"not found", "text/plain")
    def do_POST(self):
        _pp = self.path.split("?")[0]
        _seg = [s for s in _pp.split("/") if s]
        if len(_seg) == 3 and _seg[2] == "accept-terms" \
                and _seg[0] in ("node", "kv"):
            # The acceptance act for one identity: it lands on
            # that identity's own chain, and only there.
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                assert req.get("attested") is True, \
                    "the acceptance carries the 18-and-over attestation"
                root = _node_root(_seg[1]) if _seg[0] == "node" \
                    else _kv_root(_seg[1])
                assert root is not None, "unknown " + _seg[0]
                out = {"ok": True}
                out.update(accept_terms_for(root))
            except Exception as e:
                out = {"ok": False, "error": str(e)}
            self._send(200 if out.get("ok") else 400,
                       json.dumps(out).encode(), "application/json")
            return
        if _pp in ("/orgs/FounderKV/verify", "/orgs/FounderKV/admit",
                   "/orgs/FounderKV/invitation-for-attribution"):
            # The gated org's acts: the verification act, the
            # admission carriage (invitation + memberships), and
            # the invitation-at-attribution issuance - the callable
            # an attribution placement invokes at the moment an
            # attribution lands.
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                candidate = (req.get("candidate") or "").strip()
                assert candidate, "a candidate name is required"
                out = {"ok": True}
                if _pp.endswith("/verify"):
                    out.update(founder_verify(candidate))
                elif _pp.endswith("/admit"):
                    out.update(founder_admit(candidate))
                else:
                    out.update(issue_invitation_on_attribution(candidate))
            except Exception as e:
                out = {"ok": False, "error": str(e)}
            self._send(200 if out.get("ok") else 400,
                       json.dumps(out).encode(), "application/json")
            return
        _org_post_id = None
        if _pp == "/org/post":
            _org_post_id = ORG_ID
        elif _pp.startswith("/orgs/") and _pp.endswith("/post"):
            _cand = _pp[len("/orgs/"):-len("/post")].strip("/")
            if _cand in ORGS:
                _org_post_id = _cand
        if _org_post_id is not None:
            # A post to a commons from outside this face - the
            # StegLearn route's KV messaging surface posts here. The
            # post receipts on the org chain as the author's act;
            # the author's own KV stages the dual on confirmation.
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            try:
                if "application/json" in (self.headers.get("Content-Type") or ""):
                    req = json.loads(raw or b"{}")
                else:
                    import urllib.parse as _up
                    form = _up.parse_qs(raw.decode("utf-8", "replace"))
                    req = {k: v[0] for k, v in form.items()}
                if _org_post_id == FOUNDER_ORG and not _founder_is_member(
                        (req.get("author") or "").strip()):
                    raise ValueError(
                        "FounderKV is the gated org: posting requires "
                        "a verified member - access is by attribution "
                        "receipt verification only")
                # The acceptance gate composes with every other
                # gate: where the author is an identity of this
                # door (a Messenger node or an installed KV), its
                # own chain must carry a standing acceptance. An
                # author of the other door is bound by that door's
                # gate on its own chain, which this route cannot
                # fold - the StegLearn gate stands in kv-build.js.
                _aroot = _node_root((req.get("author") or "").strip()) \
                    or _kv_root((req.get("author") or "").strip())
                if _aroot is not None:
                    _ref = terms_refusal(R.KVAssistantResident(_aroot))
                    if _ref is not None:
                        raise _GateRefusal(_ref)
                # Carried labels ride as presented (the standing
                # bound of this route: the author is as given, and
                # the binding is the member-side record); each
                # label's verification is a read-time fold against
                # the record, never a display string trusted here.
                _labels = req.get("labels")
                if isinstance(_labels, str):
                    try:
                        _labels = json.loads(_labels)
                    except Exception:
                        _labels = None
                _extra = None
                if isinstance(_labels, list):
                    _clean = [lb for lb in _labels[:8]
                              if isinstance(lb, dict)
                              and lb.get("org") and lb.get("label")]
                    if _clean:
                        _extra = {"labels": _clean}
                out = {"ok": True}
                out.update(org_submit_post((req.get("author") or "").strip(),
                                           req.get("subject") or "",
                                           req.get("body") or "",
                                           _extra,
                                           org_id=_org_post_id))
            except Exception as e:
                out = {"ok": False, "error": str(e)}
                if isinstance(e, _GateRefusal):
                    out["determination"] = str(e)
                    out["failed_predicate"] = "terms_acceptance_standing"
            self._send(200 if out.get("ok") else 400, json.dumps(out).encode(),
                       "application/json", {"Access-Control-Allow-Origin": "*"})
            return
        if self.path == "/convert":
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                import base64 as _b64
                data = _b64.b64decode(req["b64"])
                digest = hashlib.sha256(data).hexdigest()
                res = R.KVAssistantResident(MSG_ROOT)
                open(os.path.join(MSG_ROOT, "content", digest), "wb").write(data)
                a = res.submit_act({"act_id": "MEDIA-CONVERT-%04d" % len(res.chain.entries),
                    "kind": "file_import",
                    "summary": "Media converter: %s entered the KV as content under its digest, in the form the KV uses - sendable by that digest from any service." % (req.get("name") or "file"),
                    "parties": ["CompanyKV-CORRESPONDENCE"], "amount": 0,
                    "refs": {"filename": req.get("name") or "file", "sha256": digest, "bytes": len(data)}})
                out = {"ok": True, "digest": digest, "bytes": len(data), "act_id": a["act_id"] if "act_id" in a else "MEDIA-CONVERT"}
            except Exception as e:
                out = {"ok": False, "error": str(e)}
            self._send(200 if out.get("ok") else 400, json.dumps(out).encode(), "application/json"); return
        if self.path == "/anchor-place":
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                digest = (req.get("digest") or "").strip().lower()
                assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest), "a SHA-256 digest is required"
                import importlib.util, fcntl
                spec = importlib.util.spec_from_file_location("anchor_chain", os.environ.get("STEGAPP_ANCHOR_CHAIN_PY", os.path.normpath(os.path.join(HERE, "..", "..", "anchor-chain", "anchor_chain.py"))))
                ac = importlib.util.module_from_spec(spec); spec.loader.exec_module(ac)
                lockp = os.path.join(STATE_ROOT, "anchor-state", ".issue.lock")
                lf = open(lockp, "w") if os.path.exists(os.path.dirname(lockp)) else None
                if lf: fcntl.flock(lf, fcntl.LOCK_EX)
                try:
                    entry = ac.issue(digest, label=(req.get("label") or "StegApp anchor page"))
                finally:
                    if lf: fcntl.flock(lf, fcntl.LOCK_UN); lf.close()
                rec = entry.get("receipt") or entry
                out = {"ok": True, "seq": rec.get("seq"), "hash": rec.get("hash")}
            except Exception as e:
                out = {"ok": False, "error": str(e)}
            self._send(200 if out.get("ok") else 400, json.dumps(out).encode(), "application/json"); return
        if self.path in ("/send", "/schedule"):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                act_id = compose_message(req, req.get("when") if self.path == "/schedule" else None)
            except Exception as e:
                self._send(400, json.dumps({"ok": False, "error": str(e)}).encode(), "application/json"); return
            self._send(200, json.dumps({"ok": True, "act_id": act_id}).encode(), "application/json"); return
        if self.path in ("/node/send", "/demo/send"):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                root = _node_root(req.get("node") or "")
                assert root is not None, "unknown node"
                _ref = terms_refusal(R.KVAssistantResident(root))
                if _ref is not None:
                    raise _GateRefusal(_ref)
                out = {"ok": True}
                out.update(compose_node_message(root, req))
            except Exception as e:
                out = {"ok": False, "error": str(e)}
                if isinstance(e, _GateRefusal):
                    out["determination"] = str(e)
                    out["failed_predicate"] = "terms_acceptance_standing"
            self._send(200 if out.get("ok") else 400, json.dumps(out).encode(), "application/json"); return
        if self.path == "/install/kv":
            # The KV package install act, from the landing page: a
            # form post. The install establishes the user's KV and
            # 303s to its own face, where the Assistant guides.
            n = int(self.headers.get("Content-Length") or 0)
            if n:
                self.rfile.read(n)
            node_id, _root = install_kv_package()
            self.send_response(303)
            self.send_header("Location", "/kv/" + node_id)
            self.send_header("Content-Length", "0")
            self.end_headers(); return
        if self.path in ("/kv/act", "/kv/content", "/kv/install-skap",
                         "/kv/stage-interlacing", "/kv/send", "/kv/post-org"):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
                root = _kv_root(req.get("node") or "")
                assert root is not None, "unknown KV"
                if self.path in ("/kv/send", "/kv/post-org"):
                    # Sending and commons posting are the gated
                    # acts; the guided setup acts (naming, content,
                    # SKAP, staging) are not message acts and are
                    # not gated.
                    _ref = terms_refusal(R.KVAssistantResident(root))
                    if _ref is not None:
                        raise _GateRefusal(_ref)
                out = {"ok": True}
                if self.path == "/kv/act":
                    out.update(kv_guided_act(root, req))
                elif self.path == "/kv/content":
                    out.update(kv_add_content(root, req))
                elif self.path == "/kv/install-skap":
                    out.update(kv_install_skap(root))
                elif self.path == "/kv/stage-interlacing":
                    out.update(kv_stage_interlacing(root))
                elif self.path == "/kv/post-org":
                    out.update(kv_post_org(root, req))
                else:
                    out.update(compose_kv_message(root, req))
            except Exception as e:
                out = {"ok": False, "error": str(e)}
                if isinstance(e, _GateRefusal):
                    out["determination"] = str(e)
                    out["failed_predicate"] = "terms_acceptance_standing"
            self._send(200 if out.get("ok") else 400, json.dumps(out).encode(), "application/json"); return
        if self.path != "/alias":
            self._send(404, b"not found", "text/plain"); return
        n = int(self.headers.get("Content-Length") or 0)
        try:
            req = json.loads(self.rfile.read(n) or b"{}")
            address, alias = req["address"], req["alias"].strip()
            assert address and alias
        except Exception:
            self._send(400, b'{"ok": false}', "application/json"); return
        res = R.KVAssistantResident(CONTACTS_ROOT)
        res.submit_act({
            "act_id": "ALIAS-" + address[:12] + "-" + str(len(res.chain.entries)),
            "kind": "contact_alias",
            "summary": "Alias laid over the contact entry for node ID %s: %s. The node ID is the identity; the alias is the name this list shows for it." % (address, alias),
            "parties": ["Contacts-RIGEL"], "amount": 0,
            "refs": {"address": address, "alias": alias}})
        self._send(200, json.dumps({"ok": True}).encode(), "application/json")
    def log_message(self, *a):
        pass


import hashlib, base64

CUSTODY_PATH = os.path.join(STATE_ROOT, "correspondence-kv", "escrow-custody.json")

def _custody_append(record):
    try:
        cust = json.load(open(CUSTODY_PATH))
    except Exception:
        cust = {"specimens": []}
    if "specimens" not in cust:
        cust = {"specimens": [cust]}
    cust["specimens"].append(record)
    open(CUSTODY_PATH, "w").write(json.dumps(cust, indent=2))
    os.chmod(CUSTODY_PATH, 0o600)

def compose_message(req, scheduled_for=None):
    """One message from the compose surface, as acts on the chain.
    Open custody: content stands in the store by digest. Escrow
    custody: body and attachment are locked, their plaintexts ride
    nothing, and no release issues - the segment stands locked for
    its members until the escrow releases a key."""
    res = R.KVAssistantResident(MSG_ROOT)
    to = [t for t in (req.get("to") or []) if t != "CompanyKV-CORRESPONDENCE"]
    parties = ["CompanyKV-CORRESPONDENCE"] + to
    custody = req.get("custody") or "open"
    subject = req.get("subject") or ""
    refs = {"subject": subject, "custody": custody}
    pending_locks = []
    body = (req.get("body") or "").encode()
    if body:
        if custody == "escrow":
            pd, ld, nonce, key = stegapp.escrow_lock_bytes(MSG_ROOT, body)
            refs["body_sha256"] = pd
            pending_locks.append((pd, ld, nonce, key))
        else:
            bd = hashlib.sha256(body).hexdigest()
            open(os.path.join(MSG_ROOT, "content", bd), "wb").write(body)
            refs["body_sha256"] = bd
    att = req.get("attachment")
    if att:
        data = base64.b64decode(att["b64"])
        refs["attachment_name"] = att.get("name") or "file"
        if custody == "escrow":
            pd, ld, nonce, key = stegapp.escrow_lock_bytes(MSG_ROOT, data)
            refs["attachment_sha256"] = pd
            pending_locks.append((pd, ld, nonce, key))
        else:
            ad = hashlib.sha256(data).hexdigest()
            open(os.path.join(MSG_ROOT, "content", ad), "wb").write(data)
            refs["attachment_sha256"] = ad
    if scheduled_for:
        refs["scheduled_for"] = scheduled_for
        refs["state"] = "held"
    n = len(res.chain.entries)
    act_id = ("MSG-APP-%04d" % n) if not scheduled_for else ("MSG-APP-SCHED-%04d" % n)
    summary = ("Scheduled message, held for %s: %s" % (scheduled_for, subject)) if scheduled_for \
        else ("Message sent from the StegApp compose surface: %s" % (subject or "(no subject)"))
    a = res.submit_act({"act_id": act_id, "kind": "message_send",
                        "summary": summary, "parties": parties,
                        "amount": 0, "refs": refs})
    for pd, ld, nonce, key in pending_locks:
        res.submit_act({"act_id": "ESCROW-LOCK-" + act_id, "kind": "escrow_lock",
                        "summary": "Compose under escrow custody: this content is locked at sending. Its digest stands on the chain; the key stands in the escrow's custody and no release has issued.",
                        "parties": parties, "amount": 0,
                        "refs": {"content_sha256": pd, "locked_sha256": ld, "nonce": nonce}})
        _custody_append({"content_sha256": pd, "key_hex": key, "nonce": nonce,
                         "release_act": None,
                         "note": "Locked at compose under escrow custody for act " + act_id + ". No release issued."})
    return act_id

# ------------------------------------------------------- messenger --
# The live Messenger invitation path. The general form is a standing
# invitation link - "StegVerse Messenger - <URL>" - where the URL is
# the profile owner's Messenger address. /m/<slug> is any owner's
# link; /demo is kept only as a redirect to the canonical link (the
# StegLearn lesson placed the /demo address; the redirect keeps that
# placed link true). Arrival at the link is the invitation accepted:
# it establishes an ephemeral node for the visitor at the healthy
# node the invitation names, and the establishment populates the
# visitor's contacts with the link owner's contact. WHICH contact is
# data, never code: messenger-profiles.json names the profiles. A
# new owner's link is a new data entry, not a code change.
#
# The node carries a SPECIFIED STORAGE LOCATION from its
# establishment act: its app container, an informal KV by default
# (standing EOS doctrine) - the node's own KV root and content
# store, named in the establishment act's refs. The visitor's
# messages and content live there, in their custody at the node.
#
# Sends PROJECT into the conversation on both sides. A send is
# receipted on the node's own chain; its dual receipt stands on the
# correspondence chain as a message_received act of the ONBOARDING
# conversation class - segregated by refs (conversation_class,
# origin_node) from the principal's own correspondence - naming the
# node receipt it answers, under the same act_id. Learner content is
# held by digest in the node's container and projected, never
# imported into the correspondence KV's content store. The
# establishment itself also stands on the correspondence side as an
# onboarding_establishment act: the new contact and its projected
# thread appear on the principal's messaging face, and the full
# thread is served as a projection view (/onboarding/<node>) folded
# from the two chains. The visitor is identified only by their
# generated node ID - no account, no sign-in, no personal
# information (Personal-Information Invariant).
#
# Legacy: nodes established by the earlier demo build (DemoNode-*)
# keep their records and their addresses; their duals stand on the
# retired demo inbox chain, which this live path no longer writes.
import secrets
import html as _html

NODES_DIR = os.path.join(STATE_ROOT, "messenger-nodes")
LEGACY_NODES_DIR = os.path.join(STATE_ROOT, "demo-nodes")
DEMO_INBOX_ROOT = os.path.join(STATE_ROOT, "demo-inbox", "root")
PROFILES_PATH = os.path.join(STATE_ROOT, "messenger-profiles.json")
MESSENGER_CUSTODY_PATH = os.path.join(STATE_ROOT, "messenger-escrow-custody.json")
DEMO_CUSTODY_PATH = os.path.join(STATE_ROOT, "demo-escrow-custody.json")


def resolve_profile(slug=None):
    """The invitation resolves its contact from data: the profile the
    link names. Returns (slug, profile) or (slug, None)."""
    with open(PROFILES_PATH) as f:
        data = json.load(f)
    slug = slug or data.get("default")
    return slug, (data.get("profiles") or {}).get(slug)


def _node_root(node_id):
    """A node's root, for nodes of the live path (MessengerNode-*)
    and of the retired demo build (DemoNode-*)."""
    for prefix, base in (("MessengerNode-", NODES_DIR),
                         ("DemoNode-", LEGACY_NODES_DIR)):
        if node_id.startswith(prefix):
            tail = node_id[len(prefix):]
            if not tail or any(c not in "0123456789ABCDEF" for c in tail):
                return None
            root = os.path.join(base, node_id)
            if not os.path.exists(os.path.join(root, "resident.json")):
                return None
            return root
    return None


def _custody_append_to(path, record):
    try:
        cust = json.load(open(path))
    except Exception:
        cust = {"specimens": []}
    if "specimens" not in cust:
        cust = {"specimens": [cust]}
    cust["specimens"].append(record)
    open(path, "w").write(json.dumps(cust, indent=2))
    os.chmod(path, 0o600)


def _node_custody_append(node_id, record):
    path = DEMO_CUSTODY_PATH if node_id.startswith("DemoNode-") \
        else MESSENGER_CUSTODY_PATH
    _custody_append_to(path, record)


def _verdict_dict(res):
    v = res.replay()
    return v[1] if isinstance(v, (list, tuple)) else v


def establish_node(slug, profile):
    """Arrival = invitation accepted. A fresh ephemeral node is
    installed for the visitor at the healthy node the invitation
    names. The establishment is receipted on the node's own chain -
    the establishment act, naming the node's specified storage
    location (its app container, an informal KV) in its refs, then
    the contact_add that populates the visitor's contacts with the
    inviter's node ID - and it stands on the inviter's side as an
    onboarding_establishment act on the correspondence chain: the
    new contact, in the onboarding conversation class."""
    node_id = "MessengerNode-" + secrets.token_hex(4).upper()
    root = os.path.join(NODES_DIR, node_id)
    res = R.KVAssistantResident.install(root, kv_id=node_id)
    os.makedirs(os.path.join(root, "content"), exist_ok=True)
    storage = {"location": "app container (informal KV) at this node",
               "kv_id": node_id, "root": root,
               "app_address": "/node/" + node_id,
               "content": "the node's content store, by digest, "
                          "in the node's custody"}
    est = res.submit_act({
        "act_id": "ESTABLISH-01", "kind": "node_establishment",
        "summary": "Ephemeral node established by arrival at a StegVerse Messenger invitation link. The link is %s's Messenger address; arrival is the invitation accepted, and this node is the healthy meeting point the invitation establishes. Its app container - an informal KV at this node - is its specified storage location: its messages and content live there, in its custody. The visitor is identified only by this node ID." % profile["name"],
        "parties": [node_id, profile["address"]], "amount": 0,
        "refs": {"invitation_profile": slug, "inviter_name": profile["name"],
                 "inviter_org": profile["org"],
                 "inviter_address": profile["address"],
                 "storage": storage}})
    res.submit_act({
        "act_id": "CONTACT-001", "kind": "contact_add",
        "summary": "%s entered as a contact on this node: the invitation came from his Messenger address, so his node ID stands in this node's contacts from the establishment." % profile["name"],
        "parties": [node_id], "amount": 0,
        "refs": {"name": profile["name"], "org": profile["org"],
                 "address": profile["address"],
                 "note": profile.get("note", "")}})
    msg = R.KVAssistantResident(MSG_ROOT)
    msg.submit_act({
        "act_id": "ONBOARD-" + node_id[len("MessengerNode-"):] + "-ESTABLISH",
        "kind": "onboarding_establishment",
        "summary": "New Messenger contact by invitation: node %s arrived at %s's Messenger address (/m/%s) and the connection established. The new contact stands in the onboarding conversation class; the conversation is projected in full at <a href='/onboarding/%s'>/onboarding/%s</a>. The node's content is held by digest in its own app container and projected - never imported into this KV's content store." % (
            node_id, profile["name"], slug, node_id, node_id),
        "parties": ["CompanyKV-CORRESPONDENCE", node_id], "amount": 0,
        "refs": {"conversation_class": "onboarding",
                 "origin_node": node_id,
                 "invitation_profile": slug,
                 "inviter_address": profile["address"],
                 "origin_receipt": est["pair"]["assistant"],
                 "projection": "/onboarding/" + node_id,
                 "storage_location": "the node's app container "
                                     "(informal KV)"}})
    return node_id, root


def _node_profile(res):
    """The profile this node was established by, read back from its
    own chain - the record, not the request, names the inviter."""
    for e in res.chain.entries:
        if e.get("act_kind") == "node_establishment":
            r = e.get("refs") or {}
            return {"slug": r.get("invitation_profile"),
                    "name": r.get("inviter_name"), "org": r.get("inviter_org"),
                    "address": r.get("inviter_address"),
                    "storage": r.get("storage")}
    return None


def _correspondence_receipts():
    """Dual receipts on the correspondence chain: act_id -> receipt
    hash, for onboarding message_received acts (the dual_of binding)."""
    if not os.path.exists(os.path.join(MSG_ROOT, "resident.json")):
        return {}
    res = R.KVAssistantResident(MSG_ROOT)
    out = {}
    for e in res.chain.entries:
        if e.get("side") != "assistant" or e.get("act_kind") != "message_received":
            continue
        r = e.get("refs") or {}
        if r.get("conversation_class") == "onboarding" and r.get("dual_of"):
            out[r["dual_of"]] = e["hash"]
    return out


def _inbox_receipts():
    """Dual receipts on the retired demo inbox chain (legacy nodes
    only): act_id -> receipt hash."""
    if not os.path.exists(os.path.join(DEMO_INBOX_ROOT, "resident.json")):
        return {}
    inbox = R.KVAssistantResident(DEMO_INBOX_ROOT)
    return {e["act_id"]: e["hash"] for e in inbox.chain.entries
            if e.get("side") == "assistant"
            and e.get("act_kind") == "message_received"}


def compose_node_message(node_root, req):
    """One message across the node boundary, in the compose form's
    own custody grammar. The send is receipted on the node's own
    chain, and the content lives in the node's app container by
    digest. The dual receipt stands on the correspondence chain as
    a message_received act of the onboarding class - the same
    act_id, the same digest, naming the node receipt it answers.
    No content is copied into the correspondence KV's store: the
    conversation projects from the node's custody."""
    res = R.KVAssistantResident(node_root)
    profile = _node_profile(res)
    if not profile:
        raise ValueError("this node carries no establishment")
    custody = req.get("custody") or "open"
    if custody not in ("open", "escrow"):
        raise ValueError("custody is open or escrow")
    subject = req.get("subject") or ""
    body = (req.get("body") or "").encode()
    if not body:
        raise ValueError("a message carries a body")
    tail = res.kv_id.split("-", 1)[1]
    refs = {"subject": subject, "custody": custody, "to": profile["address"],
            "conversation_class": "onboarding",
            "dual_counterpart": "CompanyKV-CORRESPONDENCE"}
    pending = []
    if custody == "escrow":
        pd, ld, nonce, key = stegapp.escrow_lock_bytes(node_root, body)
        refs["body_sha256"] = pd
        pending.append((pd, ld, nonce, key))
    else:
        bd = hashlib.sha256(body).hexdigest()
        open(os.path.join(node_root, "content", bd), "wb").write(body)
        refs["body_sha256"] = bd
    # The act_id carries the node ID: act_ids are idempotency keys on
    # BOTH chains, and two fresh nodes would otherwise mint the same
    # act_id and collide on the shared correspondence chain.
    act_id = "MSG-%s-%04d" % (tail, len(res.chain.entries))
    a = res.submit_act({"act_id": act_id, "kind": "message_send",
                        "summary": "Message sent from this node to %s (%s): %s" % (
                            profile["name"], profile["address"],
                            subject or "(no subject)"),
                        "parties": [res.kv_id, profile["address"]],
                        "amount": 0, "refs": refs})
    send_hash = a["pair"]["assistant"]
    for pd, ld, nonce, key in pending:
        res.submit_act({"act_id": "ESCROW-LOCK-" + act_id, "kind": "escrow_lock",
                        "summary": "Compose under escrow custody: this content is locked at sending. Its digest stands on the chain; the key stands in the escrow's custody and no release has issued.",
                        "parties": [res.kv_id, profile["address"]], "amount": 0,
                        "refs": {"content_sha256": pd, "locked_sha256": ld,
                                 "nonce": nonce}})
        _node_custody_append(res.kv_id,
                             {"content_sha256": pd, "key_hex": key,
                              "nonce": nonce, "release_act": None,
                              "note": "Locked at compose under escrow custody for act " + act_id + " on node " + res.kv_id + ". No release issued."})
    msg = R.KVAssistantResident(MSG_ROOT)
    b = msg.submit_act({"act_id": act_id, "kind": "message_received",
                        "summary": "Onboarding message received from node %s, for %s (%s): %s. Content held by digest in the node's app container and projected at /onboarding/%s - no content imported into this KV's content store." % (
                            res.kv_id, profile["name"], profile["address"],
                            subject or "(no subject)", res.kv_id),
                        "parties": [res.kv_id, "CompanyKV-CORRESPONDENCE"],
                        "amount": 0,
                        "refs": {"subject": subject, "custody": custody,
                                 "body_sha256": refs["body_sha256"],
                                 "conversation_class": "onboarding",
                                 "origin_node": res.kv_id,
                                 "origin_receipt": send_hash,
                                 "dual_of": act_id,
                                 "projection": "/onboarding/" + res.kv_id}})
    for pd, ld, nonce, key in pending:
        msg.submit_act({"act_id": "ESCROW-LOCK-" + act_id, "kind": "escrow_lock",
                        "summary": "Onboarding message arrived under escrow custody: its digest stands on this chain; the locked form stands in the node's own app container under its digest, and no release has issued.",
                        "parties": [res.kv_id, "CompanyKV-CORRESPONDENCE"],
                        "amount": 0,
                        "refs": {"content_sha256": pd, "locked_sha256": ld,
                                 "nonce": nonce,
                                 "conversation_class": "onboarding",
                                 "origin_node": res.kv_id}})
    return {"act_id": act_id, "learner_receipt": send_hash,
            "correspondence_receipt": b["pair"]["assistant"],
            "body_sha256": refs["body_sha256"]}


def _thread(node_root):
    """The conversation as a thread, folded from the node's own
    chain: the establishment that opened it, then each message_send
    with its content state (open body from the node's container, or
    the escrow lock it stands under) and its dual receipt, wherever
    the dual stands - the correspondence chain for the live path,
    the retired demo inbox for legacy nodes."""
    res = R.KVAssistantResident(node_root)
    corr = _correspondence_receipts()
    inbox = _inbox_receipts()
    locks = {}
    for e in res.chain.entries:
        if e.get("act_kind") == "escrow_lock":
            r = e.get("refs") or {}
            if r.get("content_sha256"):
                locks[r["content_sha256"]] = r
    items = []
    for e in res.chain.entries:
        if e.get("side") != "assistant" or e.get("kind") != "receipt":
            continue
        k = e.get("act_kind")
        if k == "node_establishment":
            items.append({"kind": "establishment", "entry": e})
        elif k == "message_send":
            r = e.get("refs") or {}
            d = r.get("body_sha256")
            body, locked = None, None
            if d and d in locks:
                locked = locks[d]
            elif d:
                p = os.path.join(node_root, "content", d)
                if os.path.exists(p):
                    body = open(p, encoding="utf-8").read()
            if e["act_id"] in corr:
                dual, dual_side = corr[e["act_id"]], "correspondence"
            elif e["act_id"] in inbox:
                dual, dual_side = inbox[e["act_id"]], "inbox"
            else:
                dual, dual_side = None, None
            items.append({"kind": "message", "entry": e, "body": body,
                          "locked": locked, "dual": dual,
                          "dual_side": dual_side})
    return res, items


_VERIFY_JS = r"""
<script>
function canon(o){
  if(o===null) return "null";
  if(Array.isArray(o)) return "["+o.map(canon).join(",")+"]";
  if(typeof o==="object"){
    return "{"+Object.keys(o).sort().map(function(k){return JSON.stringify(k)+":"+canon(o[k]);}).join(",")+"}";
  }
  return JSON.stringify(o);
}
async function sha256hex(text){
  var buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return Array.from(new Uint8Array(buf)).map(function(b){return b.toString(16).padStart(2,"0");}).join("");
}
async function verifyChain(entries){
  var prev = "GENESIS";
  for(var i=0;i<entries.length;i++){
    var e = entries[i];
    if(e.seq !== i+1 || e.prev_hash !== prev) return {verdict:"DIVERGED", at:i+1};
    var rest = {}; Object.keys(e).forEach(function(k){ if(k!=="hash") rest[k]=e[k]; });
    var h = await sha256hex(canon(rest));
    if(h !== e.hash) return {verdict:"DIVERGED", at:i+1};
    prev = e.hash;
  }
  return {verdict:"MATCH", entries:entries.length, terminal_anchor:prev};
}
</script>
"""


def _thread_cards(items, profile, esc, audience):
    """Conversation thread cards. audience 'node' renders the
    visitor's own view (You -> contact); audience 'projection'
    renders the inviter-side view (node -> the principal)."""
    cards = ""
    for it in items:
        e = it["entry"]
        if it["kind"] == "establishment":
            cards += ("<div class='card'><span class='kind' style='font-weight:600'>"
                      "connection established</span> <span class='meta'>%s</span>"
                      "<div class='meta'>%s stands in the contacts from this "
                      "establishment, because the invitation came from his "
                      "Messenger address.</div></div>"
                      % (esc(e.get("ts") or ""), esc(profile.get("name") or "")))
            continue
        r = e.get("refs") or {}
        head = "You" if audience == "node" else esc(e.get("parties", [""])[0])
        subj = esc(r.get("subject") or "(no subject)")
        if it["locked"]:
            content = ("<div class='meta'>Locked under escrow custody. Content "
                       "digest: <span class='mono'>%s</span><br>locked form: "
                       "<span class='mono'>%s</span> - the key stands in the "
                       "escrow's custody and no release has issued.</div>"
                       % (it["locked"].get("content_sha256", ""),
                          it["locked"].get("locked_sha256", "")))
        elif it["body"] is not None:
            content = "<div style='white-space:pre-wrap'>%s</div>" % esc(it["body"])
        else:
            content = ("<div class='meta'>Content held by digest "
                       "<span class='mono'>%s</span>; the bytes stand in the "
                       "node's app container.</div>" % (r.get("body_sha256") or ""))
        dual = ""
        if it["dual"]:
            where = "StegVerse correspondence record" if it["dual_side"] == "correspondence" \
                else "StegVerse demo inbox (the earlier form)"
            dual = ("<div class='meta'>receipt - this node: <span class='mono'>%s</span>"
                    "<br>dual receipt - %s: <span class='mono'>%s</span></div>"
                    % (e["hash"], where, it["dual"]))
        cards += ("<div class='card'><b>%s &rarr; %s</b> "
                  "<span class='meta'>%s</span><div><b>%s</b></div>%s%s</div>"
                  % (head, esc(profile.get("name") or ""), esc(e.get("ts") or ""),
                     subj, content, dual))
    return cards


def render_node_face(node_root):
    """The visitor's Messenger app surface at the node: their node,
    recomputed from its own chain at query time - node ID, chain
    health, the specified storage location, the contacts the
    establishment populated, the conversation as a thread, the
    compose surface, and the node's record with its dual receipts."""
    res = R.KVAssistantResident(node_root)
    profile = _node_profile(res) or {}
    contacts = stegapp.contacts_for(node_root)
    _, items = _thread(node_root)
    esc = _html.escape
    storage = profile.get("storage") or {}
    storage_line = storage.get("location") or \
        "app container (informal KV) at this node"
    contact_cards = ""
    for c in contacts:
        h = c.get("health") or {}
        health = ("healthy - the node's record replays MATCH, %s entries"
                  % h.get("entries")) if h.get("state") == "MATCH" \
            else (h.get("state") or "")
        contact_cards += (
            "<div class='card'><b>%s</b>%s<div>node ID: <span class='mono'>%s</span>"
            "<br>health: %s</div>%s</div>"
            % (esc(c.get("name") or ""), (" - " + esc(c["org"])) if c.get("org") else "",
               esc(c.get("address") or "not yet provided"), esc(str(health)),
               ("<div class='meta'>" + esc(c["note"]) + "</div>") if c.get("note") else ""))
    thread = _thread_cards(items, profile, esc, "node")
    segs = ""
    corr = _correspondence_receipts()
    inbox = _inbox_receipts()
    for e in res.chain.entries:
        if e.get("side") != "assistant" or e.get("kind") != "receipt":
            continue
        kind = (e.get("act_kind") or e.get("kind") or "").replace("_", " ")
        dual = ""
        if e.get("act_kind") == "message_send":
            dh, where = None, None
            if e.get("act_id") in corr:
                dh, where = corr[e["act_id"]], "StegVerse correspondence record"
            elif e.get("act_id") in inbox:
                dh, where = inbox[e["act_id"]], "StegVerse demo inbox (the earlier form)"
            if dh:
                dual = ("<div class='meta'>dual receipt - this node: <span class='mono'>%s</span>"
                        "<br>dual receipt - %s: <span class='mono'>%s</span></div>"
                        % (e["hash"], where, dh))
        segs += ("<div class='card'><span class='kind' style='font-weight:600'>%s</span> "
                 "<span class='mono'>%s</span><div class='meta'>%s</div>%s"
                 "<div class='meta'>receipt: <span class='mono'>%s</span></div></div>"
                 % (esc(kind), esc(e.get("act_id") or ""), esc(e.get("summary") or ""),
                    dual, e["hash"]))
    body = (
        "<h1>StegVerse Messenger - your node</h1>"
        "<p class='sub'>You arrived by an invitation link, and the arrival established "
        "this node: an ephemeral StegVerse node, summoned by your arrival, standing "
        "while you use it. You are identified only by your node ID - no account, no "
        "sign-in, and no personal information was asked or kept. This is StegVerse's "
        "own messaging: no external platform carries any of it.</p>"
        "<div class='card'><b>Your node ID:</b> <span class='mono'>%s</span>"
        "<br><b>Your Messenger address:</b> <span class='mono'>/node/%s</span> - return here "
        "to re-read your node's state; it is recomputed from the chain at query time."
        "<br><b>Your storage:</b> %s. Your messages and content live there, in your "
        "custody, held by digest in its content store."
        "<br><b>Established by the invitation of:</b> %s (%s), node ID "
        "<span class='mono'>%s</span></div>"
        "<div class='card' id='health'>Recomputing this node's chain in your browser...</div>"
        "<h2>Your contacts</h2><p class='meta'>The establishment populated your contacts "
        "with your inviter's contact, because the invitation came from his Messenger "
        "address.</p>%s"
        "<h2>Your conversation with %s</h2>"
        "<p class='meta'>Your messages as a thread. Each stands receipted on this "
        "node's chain, and its dual receipt stands on the StegVerse correspondence "
        "record, where this conversation is projected on %s's side.</p>%s"
        "<h2>Send a message</h2>"
        "<div class='card'><div>To: <b>%s</b> - <span class='mono'>%s</span> "
        "(the message projects into the conversation on his StegApp messaging face; "
        "its content stays in your node's container, held by digest)</div>"
        "<input id='m-subject' type='text' placeholder='Subject' style='width:100%%'>"
        "<textarea id='m-body' rows='5' placeholder='Your message' style='width:100%%'></textarea>"
        "<label>Custody: <select id='m-custody'>"
        "<option value='open'>Open - the content rides with the segment, readable by its members</option>"
        "<option value='escrow'>Escrow - the content is locked; the segment stands locked until the escrow releases the key</option>"
        "</select></label><br>"
        "<button id='m-send'>Send</button><div id='m-note' class='meta'></div></div>"
        "<h2>Your node's record</h2>%s"
        "<script>var NODE_ID = %s; var ENTRIES = %s;</script>"
        "%s"
        "<script>(async function(){"
        " var v = await verifyChain(ENTRIES);"
        " var h = document.getElementById('health');"
        " if(v.verdict === 'MATCH'){"
        "   h.innerHTML = '<b>Chain health: <span class=ok>MATCH</span></b> - recomputed in this browser, '"
        "     + v.entries + ' entries, no link departs.<br><span class=mono>terminal anchor: ' + v.terminal_anchor + '</span>';"
        " } else {"
        "   h.innerHTML = '<b>Chain health: <span class=bad>DIVERGED at entry ' + v.at + '</span></b>';"
        " }"
        "})();"
        "document.getElementById('m-send').onclick = async function(){"
        " var note = document.getElementById('m-note');"
        " var body = document.getElementById('m-body').value;"
        " if(!body){ note.textContent = 'Write the message first.'; return; }"
        " try {"
        "   var r = await fetch('/node/send', {method:'POST', headers:{'Content-Type':'application/json'},"
        "     body: JSON.stringify({node: NODE_ID,"
        "       subject: document.getElementById('m-subject').value,"
        "       body: body, custody: document.getElementById('m-custody').value})});"
        "   var j = await r.json();"
        "   if(!j.ok) throw new Error(j.error || 'origin refused');"
        "   note.innerHTML = 'Receipted on both chains. Dual receipt - this node: <span class=mono>' + j.learner_receipt"
        "     + '</span> - StegVerse correspondence record: <span class=mono>' + j.correspondence_receipt + '</span>.'"
        "     + ' Reloading so the conversation recomputes into the record.';"
        "   setTimeout(function(){ location.reload(); }, 1200);"
        " } catch(err){ note.textContent = 'The node refused: ' + err.message; }"
        "};"
        "</script>"
        % (res.kv_id, res.kv_id, esc(storage_line),
           esc(profile.get("name") or ""), esc(profile.get("org") or ""),
           esc(profile.get("address") or ""),
           contact_cards,
           esc(profile.get("name") or ""), esc(profile.get("name") or ""),
           thread,
           esc(profile.get("name") or ""), esc(profile.get("address") or ""),
           segs,
           json.dumps(res.kv_id), json.dumps(res.chain.entries),
           _VERIFY_JS))
    body = body.replace("<h2>Your contacts</h2>",
                        acceptance_panel_html(res)
                        + "<h2>Your contacts</h2>", 1)
    return stegapp._PAGE_SHELL % ("StegVerse Messenger - your node", body)


def render_onboarding_projection(node_id):
    """The inviter-side projection of an onboarding conversation,
    served from the two chains: the node's own chain (its app
    container holds the content by digest) and the correspondence
    chain's onboarding receipts (the establishment and the dual of
    each send). Nothing is imported into the correspondence KV's
    content store; this view is the projection, recomputed at query
    time. Returns None when the node does not stand."""
    node_root = _node_root(node_id)
    if node_root is None:
        return None
    res, items = _thread(node_root)
    profile = _node_profile(res) or {}
    nv = _verdict_dict(res)
    msg = R.KVAssistantResident(MSG_ROOT)
    cv = _verdict_dict(msg)
    esc = _html.escape
    tail = node_id.split("-", 1)[1]
    est_entry, onb = None, {}
    for e in msg.chain.entries:
        if e.get("side") != "assistant":
            continue
        r = e.get("refs") or {}
        if r.get("origin_node") != node_id or r.get("conversation_class") != "onboarding":
            continue
        if e.get("act_kind") == "onboarding_establishment":
            est_entry = e
        elif e.get("act_kind") == "message_received":
            onb[e.get("act_id")] = e
    if est_entry is not None:
        standing = ("<div class='card'><b>Standing on the correspondence record:</b> "
                    "onboarding establishment receipt <span class='mono'>%s</span> "
                    "(act <span class='mono'>%s</span>), and %d message dual "
                    "receipt(s) in the onboarding conversation class. The "
                    "correspondence chain replays %s, %s entries.</div>"
                    % (est_entry["hash"], est_entry.get("act_id") or "",
                       len(onb), cv.get("verdict"), cv.get("entries")))
    else:
        standing = ("<div class='card'><b>Standing on the correspondence record:</b> "
                    "this connection predates the onboarding record - its duals "
                    "stand on the retired demo inbox chain. The correspondence "
                    "chain replays %s, %s entries.</div>"
                    % (cv.get("verdict"), cv.get("entries")))
    thread = _thread_cards(items, profile, esc, "projection")
    body = (
        "<h1>StegVerse Messenger - onboarding conversation</h1>"
        "<p class='sub'>A conversation projected from two chains: the visitor "
        "node's own chain, whose app container holds the content by digest, and "
        "the correspondence chain's onboarding receipts. Nothing from the node "
        "is imported into the correspondence KV's content store; this view is "
        "the projection, recomputed at query time.</p>"
        "<div class='card'><b>Node:</b> <span class='mono'>%s</span>"
        "<br><b>Established by the invitation of:</b> %s (%s), node ID "
        "<span class='mono'>%s</span>"
        "<br><b>Storage:</b> the node's app container (informal KV) - its "
        "messages and content live there, in the node's custody."
        "<br><b>Node chain:</b> replays %s, %s entries, terminal anchor "
        "<span class='mono'>%s</span></div>"
        "%s"
        "<div class='card' id='health'>Recomputing the node's chain in your browser...</div>"
        "<h2>The conversation</h2>%s"
        "<script>var ENTRIES = %s;</script>"
        "%s"
        "<script>(async function(){"
        " var v = await verifyChain(ENTRIES);"
        " var h = document.getElementById('health');"
        " if(v.verdict === 'MATCH'){"
        "   h.innerHTML = '<b>Node chain health: <span class=ok>MATCH</span></b> - recomputed in this browser, '"
        "     + v.entries + ' entries.<br><span class=mono>terminal anchor: ' + v.terminal_anchor + '</span>';"
        " } else {"
        "   h.innerHTML = '<b>Node chain health: <span class=bad>DIVERGED at entry ' + v.at + '</span></b>';"
        " }"
        "})();"
        "</script>"
        % (esc(node_id),
           esc(profile.get("name") or ""), esc(profile.get("org") or ""),
           esc(profile.get("address") or ""),
           nv.get("verdict"), nv.get("entries"), nv.get("terminal_anchor"),
           standing, thread,
           json.dumps(res.chain.entries), _VERIFY_JS))
    return stegapp._PAGE_SHELL % (
        "StegVerse Messenger - onboarding conversation", body)



# ------------------------------------------------------ the orgs --
# The StegVerseKV org (Rigel, 2026-12-16): a standing org node of
# which every new KV user is automatically a member. It is a node
# like any other - a resident root with its own hash chain, the
# commons chain - and a contact identity like any other: its
# address is StegVerseKV. Its chain receipts memberships and posts.
# Posts and messages to the org are visible to all members
# (the commons form: a post is an act on the org's chain, its body
# held by digest in the org's content store, read by any member).
# Membership is automatic: the KV package install writes the org
# contact into the new KV and receipts the membership here, and on
# the StegLearn route the learner's KV carries the membership act
# from its creation. Individual contacts form the other way:
# anyone can share their NodeID and become a contact - the NodeID
# is the address and the introduction. The org is everyone's
# standing contact, the one contact no KV opens without.
#
# Two more orgs stand in the same form (Rigel, 2026-12-16, later):
# all are orgs from which the user accepted their App build, so
# membership follows the door and the act that built the user's KV.
# StegLearnKV is the org for all learners that build their KV
# install with Messenger: on the StegLearn route, the membership
# lands when the learner's KV build stages Messaging. DevKV is
# added automatically when any learner starts their first
# pay-as-you-go lesson, simply because the lessons are carried out
# in live environments: the membership lands at that start act, or
# at the KV's creation when the start came first. The machinery
# below is one machinery, parameterized by the org: each org is a
# resident root with its own commons chain, its own content store,
# and the same act forms (org_membership, org_post, and the
# member-side dual).

ORG_ID = "StegVerseKV"
ORG_ROOT = os.path.join(STATE_ROOT, "org-kv", "root")

ORGS = {
    "StegVerseKV": {
        "root": ORG_ROOT,
        "title": "StegVerseKV - the commons",
        "intro": "The standing org of the KV users: every new KV "
                 "user is a member from their install, and the org stands in "
                 "their contacts from the same act. Posts and messages to the "
                 "org are visible to all members. This page is folded from the "
                 "org's own chain at query time; the same fold is served as "
                 "JSON at <span class='mono'>/org/posts</span>.",
        "establish_summary": "The StegVerseKV org stands: a node whose chain is the commons. Every new KV user is a member of this org from their install - the membership is receipted on this chain, and the org stands in their contacts from the same act. Posts and messages to the org are visible to all members; the commons is read at /org and /org/posts.",
        "establish_refs": {"form": "commons org",
                           "membership": "automatic for KV users",
                           "read": "/org/posts"},
        "member_summary": "%s is a member of the StegVerseKV org: membership is automatic for KV users and stands from their install, and the org stands in their contacts from the same act.",
        "post_summary": "Post to the StegVerseKV commons by %s: %s. A commons post: visible to all members, its body held by digest in the org's content store.",
        "post_note": "Post to the org from your own KV: on the "
                     "StegApp door, from your KV's own face; on the StegLearn "
                     "route, from your KV's messaging surface. Anyone can share "
                     "their NodeID and become an individual contact; the org is "
                     "everyone's standing contact.",
    },
    "StegLearnKV": {
        "root": os.path.join(STATE_ROOT, "org-kv", "steglearnkv", "root"),
        "title": "StegLearnKV - the learners' commons",
        "intro": "The org for all learners that build their KV "
                 "install with Messenger: on the StegLearn route, when a "
                 "learner's KV build stages Messaging, they are a member of "
                 "this org, and it stands in their contacts from the same act. "
                 "Posts and messages to the org are visible to all members. "
                 "This page is folded from the org's own chain at query time; "
                 "the same fold is served as JSON at "
                 "<span class='mono'>/orgs/StegLearnKV/posts</span>.",
        "establish_summary": "The StegLearnKV org stands: the org for all learners that build their KV install with Messenger. When a learner's KV build stages Messaging, the membership receipts on this chain, and the org stands in their contacts from the same act. Posts and messages to the org are visible to all members; the commons is read at /orgs/StegLearnKV and /orgs/StegLearnKV/posts.",
        "establish_refs": {"form": "commons org",
                           "membership": "automatic when a learner's KV build stages Messaging",
                           "read": "/orgs/StegLearnKV/posts"},
        "member_summary": "%s is a member of the StegLearnKV org: their KV install stands with Messenger - Messaging is staged in their KV - and the membership stands from that act; the org stands in their contacts from the same act.",
        "post_summary": "Post to the StegLearnKV commons by %s: %s. A commons post: visible to all members, its body held by digest in the org's content store.",
        "post_note": "Post to the org from your own KV: on the "
                     "StegLearn route, from your KV's messaging surface, where "
                     "the org stands in your contacts once Messaging is staged. "
                     "Anyone can share their NodeID and become an individual "
                     "contact.",
    },
    "DevKV": {
        "root": os.path.join(STATE_ROOT, "org-kv", "devkv", "root"),
        "title": "DevKV - the pay-as-you-go commons",
        "intro": "The org a learner is added to automatically when "
                 "they start their first pay-as-you-go lesson, because the "
                 "pay-as-you-go lessons are carried out in live environments: "
                 "the membership stands from that start, and the org stands in "
                 "the learner's contacts from the same act. Posts and messages "
                 "to the org are visible to all members. This page is folded "
                 "from the org's own chain at query time; the same fold is "
                 "served as JSON at <span class='mono'>/orgs/DevKV/posts</span>.",
        "establish_summary": "The DevKV org stands: the org a learner is added to automatically when they start their first pay-as-you-go lesson, because the pay-as-you-go lessons are carried out in live environments. The membership receipts on this chain at that start - or at the KV's creation, when the start came before the KV - and the org stands in the learner's contacts from the same act. Posts and messages to the org are visible to all members; the commons is read at /orgs/DevKV and /orgs/DevKV/posts.",
        "establish_refs": {"form": "commons org",
                           "membership": "automatic at a learner's first pay-as-you-go lesson start",
                           "read": "/orgs/DevKV/posts"},
        "member_summary": "%s is a member of the DevKV org: added automatically at the start of their first pay-as-you-go lesson, because the pay-as-you-go lessons are carried out in live environments; the org stands in their contacts from the same act.",
        "post_summary": "Post to the DevKV commons by %s: %s. A commons post: visible to all members, its body held by digest in the org's content store.",
        "post_note": "Post to the org from your own KV: on the "
                     "StegLearn route, from your KV's messaging surface, where "
                     "the org stands in your contacts from your first "
                     "pay-as-you-go lesson. Anyone can share their NodeID and "
                     "become an individual contact.",
    },
    "FounderKV": {
        "root": os.path.join(STATE_ROOT, "org-kv", "founderkv", "root"),
        "gated": True,
        "title": "FounderKV - the founders' org",
        "intro": "The gated org: the founder cohort, deployed by "
                 "on-chain attribution receipt. An individual who has "
                 "contributed and is attributed at more than one location "
                 "holds their membership by those receipts - their genesis "
                 "anchors to them, and their groups start out at FounderKV "
                 "and DevKV. This commons is not public-read: it serves "
                 "only a verified member, and access without the "
                 "attribution receipt verification is refused.",
        "establish_summary": "The FounderKV org stands: the gated org of the founder cohort, deployed by on-chain attribution receipt under the standing rule CONTRIBUTOR_ATTRIBUTION_ON_CHAIN_STANDING_RULE. Its genesis anchors to the attribution basis as filed: the rule pairs and the founding census on the 8374 endpoint chain, and the contributor pins on the StegVerse anchor chain. Membership is by attribution receipt verification only - no verification, no access - and a founder's groups start out at FounderKV and DevKV.",
        "establish_refs": {"form": "gated org",
                           "membership": "by attribution receipt verification only",
                           "standing_rule": "CONTRIBUTOR_ATTRIBUTION_ON_CHAIN_STANDING_RULE",
                           "rule_pairs": ["PAIR-000238", "PAIR-000239"],
                           "census_pairs": "PAIR-000238..PAIR-000261",
                           "census_chains": ["8374 endpoint chain",
                                             "StegVerse anchor chain"]},
        "member_summary": "%s is a member of the FounderKV org: deployed by their on-chain attribution receipts, verified on this chain - attributed at more than one location - and their groups start out at FounderKV and DevKV.",
        "post_summary": "Post to the FounderKV commons by %s: %s. A commons post: visible to verified members, its body held by digest in the org's content store.",
        "post_note": "This commons serves verified members only. "
                     "Membership deploys by on-chain attribution receipt: "
                     "contribute, be attributed at more than one location, "
                     "and the verification on this chain is the door.",
    },
}


def _org_def(org_id):
    if org_id not in ORGS:
        raise ValueError("no such org: %s" % org_id)
    return ORGS[org_id]


def _org_resident(org_id=ORG_ID):
    """An org node, standing: a resident root in the same form as
    every node, kv_id the org's own ID, its chain the commons chain.
    It installs itself on first use and stands from its record
    after."""
    d = _org_def(org_id)
    root = d["root"]
    if not os.path.exists(os.path.join(root, "resident.json")):
        res = R.KVAssistantResident.install(root, kv_id=org_id)
        os.makedirs(os.path.join(root, "content"), exist_ok=True)
        refs = {"org": org_id}
        refs.update(d["establish_refs"])
        res.submit_act({
            "act_id": "ORG-ESTABLISH-01", "kind": "org_establishment",
            "summary": d["establish_summary"],
            "parties": [org_id], "amount": 0, "refs": refs})
    return R.KVAssistantResident(root)


def _org_posts(org_id=ORG_ID, res=None):
    """The commons as it stands: the org chain's posts, folded at
    query time, bodies read from the org's content store by the
    digest the receipt names."""
    d = _org_def(org_id)
    res = res or _org_resident(org_id)
    out = []
    for e in res.chain.entries:
        if e.get("side") != "assistant" or e.get("act_kind") != "org_post":
            continue
        r = e.get("refs") or {}
        body = ""
        digest = r.get("body_sha256") or ""
        p = os.path.join(d["root"], "content", digest)
        if digest and os.path.exists(p):
            body = open(p, encoding="utf-8").read()
        out.append({"act_id": e.get("act_id"), "author": r.get("author"),
                    "subject": r.get("subject") or "", "body": body,
                    "body_sha256": digest, "receipt": e["hash"],
                    "ts": e.get("ts"),
                    "labels": _labels_fold(r.get("labels"),
                                           r.get("author"))})
    return out


def _org_members(org_id=ORG_ID, res=None):
    """The membership roll as it stands on the org chain: the
    member node IDs, in the order their memberships receipted."""
    res = res or _org_resident(org_id)
    out = []
    for e in res.chain.entries:
        if e.get("side") == "assistant" \
                and e.get("act_kind") == "org_membership":
            m = (e.get("refs") or {}).get("member")
            if m and m not in out:
                out.append(m)
    return out


# ------------------------------------------------- labels --
# Membership labels (Rigel, 2026-12-16): for any group of which
# a user is a member, that group's label is AVAILABLE on any of
# their messages - available, never automatic; carrying it on a
# given message or post is the author's option, per message, and
# the default is none. A carried label rides in the act's refs,
# naming the membership act it rests on, so the label is
# verifiable from the record, not a display string. Until now
# attributions stood on chains for examiners to verify; the
# label is the first attribution a user can themselves display,
# and where a message or post displays attribution marks, the
# label renders FIRST, beside the author's name, ahead of any
# other attribution display. FounderKV's label text is
# 'Founder' (Rigel's word), and its membership rests on the
# attribution receipts themselves; every other group's label is
# the group's own name, unless the group carries a named mark
# in its record.

LABEL_TEXT = {"FounderKV": "Founder"}


def label_text(org_id):
    return LABEL_TEXT.get(org_id, org_id)


def _org_membership_entry(org_id, member, res=None):
    """The standing membership act for one member on one org's
    chain: the assistant-side org_membership entry naming them,
    or None."""
    res = res or _org_resident(org_id)
    for e in res.chain.entries:
        if e.get("side") == "assistant" \
                and e.get("act_kind") == "org_membership" \
                and (e.get("refs") or {}).get("member") == member:
            return e
    return None


def _label_verified(label, author):
    """Does the membership a label names stand in the record as
    presented to this face? A label rests on one of two bases.
    The group chain: its membership act stands on the org's own
    chain naming the author, with the act and receipt the label
    names - verifiable wherever that chain is read. The author's
    own chain: the membership act stands in the author's KV,
    verifiable only where that chain is presented, so on this
    face it does not verify. A label whose text is not the
    group's label text does not verify either."""
    if not isinstance(label, dict):
        return False
    org = label.get("org")
    if org not in ORGS:
        return False
    if label.get("label") != label_text(org):
        return False
    e = _org_membership_entry(org, author)
    if e is None:
        return False
    return label.get("membership_act") == e.get("act_id") \
        and label.get("membership_receipt") == e.get("hash")


def _labels_fold(raw, author):
    """Carried labels folded for display: each as carried, with
    its verification as it stands in the record this face can
    present."""
    out = []
    for lb in raw or []:
        if not isinstance(lb, dict) or not lb.get("org"):
            continue
        d = dict(lb)
        d["verified"] = _label_verified(lb, author)
        out.append(d)
    return out


def _labels_html(folded, esc):
    """Folded labels rendered beside the author's name, FIRST,
    ahead of any other attribution display. A verified label
    renders as the standing mark it is; one that does not verify
    in the record as presented renders named as unverified -
    never as standing."""
    out = ""
    for lb in folded or []:
        if lb.get("verified"):
            out += (" <span class='label' style='font-weight:700'>%s</span>"
                    % esc(lb.get("label") or ""))
        else:
            out += (" <span class='label unverified' style='opacity:.6'>%s "
                    "(unverified)</span>" % esc(lb.get("label") or ""))
    return out


def _kv_available_labels(res):
    """The labels available to one installed KV, derived from
    its standing alone: for each org, the membership stands for
    this KV when the org contact stands in this KV's chain (the
    member-side act) and the org chain's membership entry names
    this KV, naming that contact act's receipt - the pair is
    the membership. Each available label names the group-chain
    membership act it rests on. No membership, no label."""
    out = []
    contacts = {}
    for e in res.chain.entries:
        if e.get("side") == "assistant" \
                and e.get("act_kind") == "contact_add":
            r = e.get("refs") or {}
            if r.get("address"):
                contacts[r["address"]] = e
    for oid in ORGS:
        c = contacts.get(oid)
        if c is None:
            continue
        m = _org_membership_entry(oid, res.kv_id)
        if m is None:
            continue
        named = (m.get("refs") or {}).get("kv_contact_receipt")
        if named is not None and named != c["hash"]:
            continue
        out.append({"org": oid, "label": label_text(oid),
                    "basis": "group_chain",
                    "membership_act": m.get("act_id"),
                    "membership_receipt": m["hash"]})
    return out


def _derive_labels(res, chosen):
    """The label entries for the org IDs an author chose on this
    KV's own surfaces. A chosen org whose membership does not
    stand for this KV is refused by name: on this door the
    record is present, and a label is carried only on the
    membership it names."""
    avail = {l["org"]: l for l in _kv_available_labels(res)}
    out = []
    for oid in chosen or []:
        if oid not in avail:
            raise ValueError(
                "the %s label is not available to this KV: no "
                "membership in %s stands for it - a label is "
                "carried only on a standing membership"
                % (label_text(oid) if oid in ORGS else str(oid), oid))
        out.append(avail[oid])
    return out


def org_submit_post(author, subject, body, extra_refs=None, org_id=ORG_ID):
    """One post to a commons: the body enters the org's content
    store under its digest, and the post receipts on the org chain
    as the author's act."""
    d = _org_def(org_id)
    author = (author or "").strip()
    if not author:
        raise ValueError("a post names its author")
    if not body:
        raise ValueError("a post carries a body")
    res = _org_resident(org_id)
    data = body.encode()
    digest = hashlib.sha256(data).hexdigest()
    open(os.path.join(d["root"], "content", digest), "wb").write(data)
    tail = "".join(c for c in author if c.isalnum())[-12:] or "KV"
    act_id = "ORGPOST-%s-%04d" % (tail, len(res.chain.entries))
    refs = {"author": author, "subject": subject or "",
            "body_sha256": digest, "org": org_id}
    if extra_refs:
        refs.update(extra_refs)
    a = res.submit_act({
        "act_id": act_id, "kind": "org_post",
        "summary": d["post_summary"] % (author, subject or "(no subject)"),
        "parties": [author, org_id], "amount": 0, "refs": refs})
    return {"act_id": act_id, "receipt": a["pair"]["assistant"],
            "body_sha256": digest}


def org_receipt_membership(kv_id, door, kv_contact_receipt, org_id=ORG_ID):
    """A membership on the org chain: the member's install receipts
    it here, naming the contact act that stands in the member's own
    KV from the same install."""
    d = _org_def(org_id)
    res = _org_resident(org_id)
    a = res.submit_act({
        "act_id": "MEMBER-" + kv_id, "kind": "org_membership",
        "summary": d["member_summary"] % kv_id,
        "parties": [kv_id, org_id], "amount": 0,
        "refs": {"member": kv_id, "org": org_id, "door": door,
                 "kv_contact_receipt": kv_contact_receipt}})
    return a["pair"]["assistant"]


def kv_post_org(kv_root, req):
    """A post to the StegVerseKV commons from an installed KV. The
    org is a contact like any other, and posting to it is messaging
    from the KV: the interlacing-capability gate is the KV's own
    and does not change for the org. The post receipts on the org
    chain as the member's act, and its receipt stages into this
    KV's chain as an org_post act naming the org receipt it answers
    - the member-org dual."""
    res = R.KVAssistantResident(kv_root)
    st = _kv_standing(res)
    if not st["interlacing"]:
        raise ValueError("posting to the org is messaging from this KV, "
                         "and messaging requires the interlacing capability "
                         "staged in this KV - stage it from the guidance")
    subject = req.get("subject") or ""
    labels = _derive_labels(res, req.get("labels"))
    out = org_submit_post(res.kv_id, subject, req.get("body") or "",
                          {"labels": labels} if labels else None)
    dual_refs = {"org": ORG_ID, "org_act": out["act_id"],
                 "org_receipt": out["receipt"], "dual_of": out["act_id"],
                 "body_sha256": out["body_sha256"], "subject": subject}
    if labels:
        dual_refs["labels"] = labels
    a = res.submit_act({
        "act_id": "ORG-POST-%04d" % len(res.chain.entries),
        "kind": "org_post",
        "summary": "Post to the StegVerseKV commons from this KV: %s. The post stands on the org's chain under the org's own act; this entry is its dual in this KV, naming the org receipt it answers." % (subject or "(no subject)"),
        "parties": [res.kv_id, ORG_ID], "amount": 0,
        "refs": dual_refs})
    return {"act_id": a["act_id"], "receipt": a["pair"]["assistant"],
            "org_act": out["act_id"], "org_receipt": out["receipt"],
            "body_sha256": out["body_sha256"]}


def render_org_face(org_id=ORG_ID):
    """A commons face: the org's chain folded at query time -
    its standing, its membership roll, and its posts. Posting
    happens from a member's own KV, on either door."""
    d = _org_def(org_id)
    res = _org_resident(org_id)
    verdict = _verdict_dict(res)
    posts = _org_posts(org_id, res)
    members = _org_members(org_id, res)
    esc = _html.escape
    cards = ""
    for p in reversed(posts):
        cards += ("<div class='card'><b>%s</b> <span class='meta'>by %s%s "
                  "&middot; %s</span><div>%s</div>"
                  "<div class='meta'>receipt: <span class='mono'>%s</span></div></div>"
                  % (esc(p["subject"] or "(no subject)"),
                     esc(p["author"] or ""),
                     _labels_html(p.get("labels"), esc),
                     esc(p["ts"] or ""),
                     esc(p["body"]), esc(p["receipt"])))
    if not posts:
        cards = ("<div class='card'>No posts stand on the commons chain "
                 "yet. The first member's post stands here.</div>")
    member_line = ", ".join("<span class='mono'>%s</span>" % esc(m)
                            for m in members) or "none yet"
    body = ("<h1>" + d["title"] + "</h1>"
            "<p class='sub'>" + d["intro"] + "</p>"
            "<p class='meta'>A label beside an author's name is "
            "their displayed attribution: attributions stood on "
            "chains for examiners to verify, and the label is the "
            "first attribution a user can themselves display. It "
            "renders first, beside the name, ahead of any other "
            "attribution mark, and it rests on the membership "
            "receipt it names - for the Founder label, on the "
            "attribution receipts themselves. A label that does "
            "not verify in the record as read here is marked "
            "unverified, never shown as standing.</p>"
            "<div class='card'><b>Org node ID:</b> <span class='mono'>"
            + esc(org_id) + "</span>")
    body += ("<br><b>Members:</b> %d - %s"
             "<br><b>Chain:</b> %s entries, verdict %s, head "
             "<span class='mono'>%s</span></div>"
             "<h2>Posts to the org</h2>%s"
             % (len(members), member_line, verdict.get("entries"),
                verdict.get("verdict"), verdict.get("terminal_anchor") or "",
                cards))
    body += "<p class='meta'>" + d["post_note"] + "</p>"
    return stegapp._PAGE_SHELL % (d["title"], body)


# ------------------------------------------------- FounderKV --
# The gated org (Rigel, 2026-12-16): deployment is by the
# on-chain attribution receipt. For any individual who has
# contributed and is attributed at MORE THAN ONE location, their
# genesis chain anchors to those receipts, and their groups
# start out at FounderKV and DevKV. FounderKV cannot be accessed
# without the attribution receipt verification - unlike the
# commons orgs above, its read routes are NOT public: they serve
# only a verified member, and every other read is refused naming
# the requirement. An invitation issues at the moment of
# attribution: the issuance below is an invocable act in the
# attribution act's own carriage form (a callable the attribution
# placement invokes - no poller, no watcher; the structure is
# state-transition based). At this time the attributions stand on
# two chains, and the census reads both as they stand: the
# founding census (PAIR-000238..PAIR-000261, under the standing
# rule CONTRIBUTOR_ATTRIBUTION_ON_CHAIN_STANDING_RULE of
# PAIR-000238/000239) stands on the 8374 endpoint chain, and the
# StegVerse anchor chain carries pins of contributors' work
# under their names. A location is one attribution record: an
# attribution pair on the endpoint chain, an anchor entry
# pinning the individual's work under their name, or the
# endpoint receipt of an examination whose bundle the anchor
# chain pins (the anchor label itself names that receipt).

FOUNDER_ORG = "FounderKV"
FOUNDER_BAR = 2
FOUNDER_ENDPOINT_GLOB = os.path.join(STATE_ROOT, "mounted-record", "endpoint", "receipts", "segment-*.jsonl")
FOUNDER_ANCHOR_PATH = os.path.join(STATE_ROOT, "mounted-record", "anchor", "chain.jsonl")

# The census as filed: canonical name (as the attribution
# records name the person), the whole-token markers in the
# endpoint census change names, and the anchor-chain label
# patterns that pin the person's work under their name.
FOUNDER_CENSUS_PEOPLE = [
    ("Tim Zlomke", ["ZLOMKE"], ["Zlomke"]),
    ("Evelyne-Claudia Yantony", ["YANTONY"], []),
    ("David Sheehan", ["SHEEHAN"], []),
    ("Jeremy Bouedo", ["BOUEDO"], []),
    ("Gary Ko", ["KO"], ["Gary Ko"]),
    ("Richard Colimon", ["COLIMON"], []),
    ("Zhoran 'Kel", ["ZHORAN", "KEL"], []),
    ("Daniel Hatton", ["HATTON"], []),
    ("Amit Thakur", ["THAKUR"], []),
    ("Jon Beckman", ["BECKMAN"], []),
    ("George Linicomn", ["LINICOMN"], []),
    ("Alexander Sorrell", ["SORRELL"], []),
]


def _founder_canon(o):
    return json.dumps(o, sort_keys=True,
                      separators=(",", ":")).encode()


def _founder_endpoint_entries():
    import glob as _glob
    out = []
    for fn in sorted(_glob.glob(FOUNDER_ENDPOINT_GLOB)):
        for line in open(fn):
            out.append(json.loads(line))
    out.sort(key=lambda e: e["i"])
    return out


def _founder_anchor_entries():
    return [json.loads(l) for l in open(FOUNDER_ANCHOR_PATH)]


def _founder_recompute():
    """Recompute both attribution chains as they stand: every
    endpoint entry's hash from its prev and content, and the
    anchor chain's full replay. The verification acts cite this
    recompute; a receipt that does not recompute is not a
    receipt."""
    ep = _founder_endpoint_entries()
    ep_bad = [e["i"] for e in ep
              if hashlib.sha256(e["prev"].encode()
                                + _founder_canon(e["content"])
                                ).hexdigest() != e["hash"]]
    ac = _founder_anchor_entries()
    ac_bad = []
    prev = "GENESIS"
    for e in ac:
        h = hashlib.sha256(_founder_canon(
            {"seq": e["seq"], "prev": e["prev"],
             "payload": e["payload"]})).hexdigest()
        if h != e["hash"] or e["prev"] != prev:
            ac_bad.append(e["seq"])
        prev = e["hash"]
    return {"endpoint": {"entries": len(ep), "pairs": len(
                {e["content"].get("pair_id") for e in ep
                 if e["content"].get("pair_id")}),
                "hash_failures": ep_bad,
                "head": ep[-1]["hash"] if ep else None},
            "anchor": {"entries": len(ac), "replay_failures": ac_bad,
                       "verdict": "MATCH" if not ac_bad else "MISMATCH",
                       "head": ac[-1]["hash"] if ac else None},
            "_ep": ep, "_ac": ac}


def _attribution_locations(candidate, ep=None, ac=None):
    """The attribution locations of one individual, read from the
    chains as they stand. Census persons are read by the census
    rules (endpoint attribution pairs by change-name token;
    anchor pins by label); any other candidate is read by the
    general form (a record that names them in an attribution
    act). Returns the location refs, each carrying its chain,
    its record id, and its entry hash - the receipts a genesis
    anchors to."""
    ep = ep if ep is not None else _founder_endpoint_entries()
    ac = ac if ac is not None else _founder_anchor_entries()
    person = None
    for name, tokens, label_pats in FOUNDER_CENSUS_PEOPLE:
        if candidate == name:
            person = (name, tokens, label_pats)
            break
    locs = []

    def pair_refs(pid):
        pe = [e for e in ep if e["content"].get("pair_id") == pid]
        if not pe:
            return None
        return {"entry_hash": pe[0]["hash"],
                "parent_anchor_hash": pe[1]["hash"] if len(pe) > 1 else None}

    if person:
        name, tokens, label_pats = person
        for e in ep:
            c = e["content"]
            if c.get("kind") != "CHANGELOG_ENDPOINT_SIDE":
                continue
            ch = c.get("changelog", {})
            if "attribut" not in json.dumps(ch).lower():
                continue
            for change in ch.get("changes", []):
                parts = change["name"].split("_")
                if any(t in parts for t in tokens):
                    r = pair_refs(c["pair_id"])
                    locs.append({"chain": "8374 endpoint chain",
                                 "pair_id": c["pair_id"],
                                 "change": change["name"],
                                 "entry_hash": r["entry_hash"],
                                 "parent_anchor_hash":
                                     r["parent_anchor_hash"]})
                    break
        for e in ac:
            lab = e["payload"].get("label", "")
            if any(p in lab for p in label_pats):
                locs.append({"chain": "StegVerse anchor chain",
                             "seq": e["seq"], "entry_hash": e["hash"],
                             "label": lab[:160]})
        import re as _re
        for e in ac:
            lab = e["payload"].get("label", "")
            if any(p in lab for p in label_pats) and "PAIR-" in lab:
                m = _re.search(r"PAIR-\d+", lab)
                if m and not any(l.get("pair_id") == m.group(0)
                                 for l in locs):
                    r = pair_refs(m.group(0))
                    if r:
                        locs.append(
                            {"chain": "8374 endpoint chain "
                                      "(examination receipt)",
                             "pair_id": m.group(0),
                             "entry_hash": r["entry_hash"],
                             "parent_anchor_hash":
                                 r["parent_anchor_hash"],
                             "via_anchor_seq": e["seq"]})
    else:
        for e in ep:
            c = e["content"]
            if c.get("kind") != "CHANGELOG_ENDPOINT_SIDE":
                continue
            ch = c.get("changelog", {})
            txt = json.dumps(ch)
            if candidate in txt and "attribut" in txt.lower():
                r = pair_refs(c["pair_id"])
                locs.append({"chain": "8374 endpoint chain",
                             "pair_id": c["pair_id"],
                             "entry_hash": r["entry_hash"],
                             "parent_anchor_hash":
                                 r["parent_anchor_hash"]})
        for e in ac:
            lab = e["payload"].get("label", "")
            if candidate in lab and "attribut" in lab.lower():
                locs.append({"chain": "StegVerse anchor chain",
                             "seq": e["seq"], "entry_hash": e["hash"],
                             "label": lab[:160]})
    return locs


def _founder_acts(kind=None, candidate=None):
    res = _org_resident(FOUNDER_ORG)
    out = []
    for e in res.chain.entries:
        if e.get("side") != "assistant":
            continue
        if kind and e.get("act_kind") != kind:
            continue
        if candidate:
            r = e.get("refs") or {}
            if candidate not in (r.get("candidate"), r.get("member"),
                                 r.get("invitee")):
                continue
        out.append(e)
    return out


def founder_verify(candidate):
    """The verification act: recompute the candidate's
    attribution receipts from the chains as they stand, count
    distinct locations, and receipt the determination on the
    FounderKV chain - eligible at more than one location,
    refused below it, naming the count found."""
    candidate = (candidate or "").strip()
    if not candidate:
        raise ValueError("a candidate name is required")
    rec = _founder_recompute()
    if rec["endpoint"]["hash_failures"] or \
            rec["anchor"]["replay_failures"]:
        raise ValueError("an attribution chain does not recompute; "
                         "no verification can stand on it")
    locs = _attribution_locations(candidate, rec["_ep"], rec["_ac"])
    verdict = "ELIGIBLE" if len(locs) >= FOUNDER_BAR else "REFUSED"
    res = _org_resident(FOUNDER_ORG)
    prior = _founder_acts("founder_verification", candidate)
    act_id = "VERIFY-%s-%02d" % (candidate, len(prior) + 1)
    refs = {"candidate": candidate, "locations": locs,
            "location_count": len(locs), "bar": FOUNDER_BAR,
            "rule": "attributed at more than one location",
            "verdict": verdict,
            "recompute": {"endpoint_entries": rec["endpoint"]["entries"],
                          "endpoint_pairs": rec["endpoint"]["pairs"],
                          "endpoint_hash_failures": 0,
                          "endpoint_head": rec["endpoint"]["head"],
                          "anchor_entries": rec["anchor"]["entries"],
                          "anchor_replay": rec["anchor"]["verdict"],
                          "anchor_head": rec["anchor"]["head"]}}
    a = res.submit_act({
        "act_id": act_id, "kind": "founder_verification",
        "summary": "Attribution verification for %s: %d attribution "
                   "location(s) recomputed from the chains as they "
                   "stand (bar: more than one). Verdict: %s."
                   % (candidate, len(locs), verdict),
        "parties": [candidate, FOUNDER_ORG], "amount": 0, "refs": refs})
    return {"act_id": act_id, "receipt": a["pair"]["assistant"],
            "candidate": candidate, "location_count": len(locs),
            "locations": locs, "verdict": verdict}


def _founder_verification_standing(candidate):
    """The latest verification determination for a candidate, as
    it stands on the FounderKV chain."""
    acts = _founder_acts("founder_verification", candidate)
    if not acts:
        return None
    r = acts[-1].get("refs") or {}
    return {"act_id": acts[-1].get("act_id"),
            "receipt": acts[-1].get("hash"),
            "verdict": r.get("verdict"),
            "location_count": r.get("location_count"),
            "locations": r.get("locations") or []}


def founder_issue_invitation(candidate, verification, occasion):
    """An invitation on the FounderKV chain, naming the
    individual and anchoring to their verified attribution
    receipts - receivable when they arrive and their
    verification matches. One invitation stands per individual;
    a standing invitation is returned, not re-issued."""
    for e in _founder_acts("founder_invitation", candidate):
        return {"act_id": e.get("act_id"), "receipt": e.get("hash"),
                "standing": True}
    res = _org_resident(FOUNDER_ORG)
    act_id = "INVITE-" + candidate
    a = res.submit_act({
        "act_id": act_id, "kind": "founder_invitation",
        "summary": "Invitation to %s: the FounderKV org, deployed by "
                   "on-chain attribution receipt. Their attribution "
                   "stands verified at %d location(s); this invitation "
                   "anchors to those receipts and is receivable when "
                   "they arrive and their verification matches."
                   % (candidate, verification["location_count"]),
        "parties": [candidate, FOUNDER_ORG], "amount": 0,
        "refs": {"invitee": candidate, "org": FOUNDER_ORG,
                 "verification_act": verification["act_id"],
                 "attribution_receipts": verification["locations"],
                 "occasion": occasion}})
    return {"act_id": act_id, "receipt": a["pair"]["assistant"],
            "standing": False}


def founder_admit(candidate):
    """Membership on eligibility: the membership act on the
    FounderKV chain anchors to the member's verified attribution
    receipts (their genesis on this chain), the invitation
    stands beside it, and the member's second starting group -
    DevKV - receipts its membership in the same form. Groups
    start out at FounderKV and DevKV; there is no other door."""
    standing = _founder_verification_standing(candidate)
    if not standing:
        raise ValueError("no verification stands for %s - the "
                         "verification act comes first" % candidate)
    if standing["verdict"] != "ELIGIBLE":
        raise ValueError("%s does not meet the bar: %d attribution "
                         "location(s) found, more than one required"
                         % (candidate, standing["location_count"]))
    inv = founder_issue_invitation(candidate, standing, "census")
    if candidate in _org_members(FOUNDER_ORG):
        return {"candidate": candidate, "member": True,
                "standing": True, "invitation": inv}
    res = _org_resident(FOUNDER_ORG)
    a = res.submit_act({
        "act_id": "MEMBER-" + candidate, "kind": "org_membership",
        "summary": "Membership deployed by on-chain attribution "
                   "receipt: %s stands attributed at %d location(s), "
                   "verified on this chain; this membership is their "
                   "genesis here and anchors to those receipts. Their "
                   "groups start out at FounderKV and DevKV."
                   % (candidate, standing["location_count"]),
        "parties": [candidate, FOUNDER_ORG], "amount": 0,
        "refs": {"member": candidate, "org": FOUNDER_ORG,
                 "door": "attribution gate",
                 "verification_act": standing["act_id"],
                 "genesis_anchors": standing["locations"],
                 "attribution_receipts": standing["locations"],
                 "groups_start": [FOUNDER_ORG, "DevKV"]}})
    dev = _org_resident("DevKV")
    dev_member = None
    if candidate not in _org_members("DevKV", dev):
        da = dev.submit_act({
            "act_id": "MEMBER-" + candidate, "kind": "org_membership",
            "summary": "%s is a member of the DevKV org by the "
                       "FounderKV attribution gate: a founder's "
                       "groups start out at FounderKV and DevKV, and "
                       "this membership receipts that start on this "
                       "chain, anchored to the same verified "
                       "attribution receipts." % candidate,
            "parties": [candidate, "DevKV"], "amount": 0,
            "refs": {"member": candidate, "org": "DevKV",
                     "route": "FounderKV attribution gate",
                     "founderkv_verification": standing["act_id"],
                     "founderkv_membership": a["act_id"],
                     "attribution_receipts": standing["locations"]}})
        dev_member = da["pair"]["assistant"]
    return {"candidate": candidate, "member": True, "standing": False,
            "invitation": inv,
            "membership_act": a["act_id"],
            "membership_receipt": a["pair"]["assistant"],
            "devkv_membership_receipt": dev_member}


def issue_invitation_on_attribution(candidate):
    """The invitation at the moment of attribution, as an
    invocable act: the attribution act's own carriage calls this
    when a new attribution lands. It recomputes the candidate's
    locations from the chains as they now stand, receipts the
    verification, and - when the bar is newly met - issues the
    invitation anchored to the receipts. No poller, no watcher:
    the issuance is a state transition of the attribution act
    itself."""
    v = founder_verify(candidate)
    if v["verdict"] != "ELIGIBLE":
        return {"candidate": candidate, "invited": False,
                "verification": v,
                "reason": "%d attribution location(s) found; the "
                          "invitation issues at more than one"
                          % v["location_count"]}
    inv = founder_issue_invitation(
        candidate, _founder_verification_standing(candidate),
        "at attribution")
    return {"candidate": candidate, "invited": True,
            "verification": v, "invitation": inv}


def _founder_is_member(identity):
    """Access to FounderKV is a verified membership standing on
    its own chain - a membership that is only writable after a
    verification act. Nothing else opens this commons."""
    identity = (identity or "").strip()
    if not identity:
        return False
    return identity in _org_members(FOUNDER_ORG)


def _founder_refusal():
    return {"org": FOUNDER_ORG, "ok": False,
            "error": "attribution_verification_required",
            "statement": "FounderKV cannot be accessed without the "
                         "attribution receipt verification. This "
                         "commons serves only a verified member: an "
                         "identity whose membership stands on the "
                         "FounderKV chain, deployed by on-chain "
                         "attribution receipts at more than one "
                         "location and verified on that chain."}


def _founder_refusal_page():
    esc = _html.escape
    body = ("<h1>FounderKV - the founders' org</h1>"
            "<p class='sub'>The gated org: deployed by on-chain "
            "attribution receipt.</p>"
            "<div class='card'><b>Access refused.</b> FounderKV "
            "cannot be accessed without the attribution receipt "
            "verification. This commons is not public-read: it "
            "serves only a verified member - an identity whose "
            "membership stands on the FounderKV chain, deployed by "
            "on-chain attribution receipts at more than one "
            "location (the founding census stands under the rule "
            "CONTRIBUTOR_ATTRIBUTION_ON_CHAIN_STANDING_RULE) and "
            "verified on that chain. Present a verified member "
            "identity to read the commons.</div>")
    return stegapp._PAGE_SHELL % ("FounderKV - the founders' org",
                                  body)


# ------------------------------------------------- package door --
# The StegApp package door (Rigel, 2026-12-16): the same components
# the StegLearn route builds as lessons stand here as an installation
# package set on the landing page. A KV package installs from the
# landing page: the install act establishes the user's KV in the
# established node/container form - a resident root whose app
# container (an informal KV) is its specified storage location -
# and installing the resident IS installing the KV Assistant into
# it (the install ledgers INSTALL_CAPABILITY). The install is
# receipted on the KV's own chain. From its own face (/kv/<id>),
# the KV Assistant guides the usage in the product: what is
# installed, what each part is for, and the guided first acts,
# folded from this KV's chain alone - no lessons, no other KV, no
# other user's content. The other packages install by the same act
# form where their components stand: SKAP's package follows the KV
# package (it installs into an installed KV from the KV's face);
# Messaging stands as the Messenger, and inside an installed KV it
# stands when the interlacing capability is staged - the KV and
# its Assistant require that capability for messaging. EOS and
# StegWS stand in the set at their true state (named on the landing
# page; their install acts do not stand on this door yet). Nothing
# patented is built locally: the native applications (the StegVerse
# Anchor Chain, the payment rails) are reached across the bridge
# forms that already stand.

KV_NODES_DIR = os.path.join(STATE_ROOT, "kv-nodes")


def _kv_root(node_id):
    """An installed KV's root, for KV package nodes (KVNode-*)."""
    if not node_id.startswith("KVNode-"):
        return None
    tail = node_id[len("KVNode-"):]
    if not tail or any(c not in "0123456789ABCDEF" for c in tail):
        return None
    root = os.path.join(KV_NODES_DIR, node_id)
    if not os.path.exists(os.path.join(root, "resident.json")):
        return None
    return root


def install_kv_package():
    """The KV package install act. Establishes the user's KV as a
    fresh node in the established form: the resident install ledgers
    the KV Assistant capability into the root, the content store
    stands in the node's app container, and the package install act
    receipts the whole on the KV's own chain, naming the storage
    location the Messenger establishment form names."""
    node_id = "KVNode-" + secrets.token_hex(4).upper()
    root = os.path.join(KV_NODES_DIR, node_id)
    res = R.KVAssistantResident.install(root, kv_id=node_id)
    os.makedirs(os.path.join(root, "content"), exist_ok=True)
    storage = {"location": "app container (informal KV) at this node",
               "kv_id": node_id, "root": root,
               "app_address": "/kv/" + node_id,
               "content": "the KV's content store, by digest, "
                          "in the KV's custody"}
    inst = res.submit_act({
        "act_id": "INSTALL-KV-01", "kind": "package_install",
        "summary": "KV package installed from the StegApp landing page. The install established this KV at its own node; its app container - an informal KV at this node - is its specified storage location, and its record and content live there, in its custody. The KV Assistant stands installed in this KV: the install ledgered the capability, and the Assistant guides the usage from this KV's own face. The package stands on the native applications - the StegVerse Anchor Chain and the payment rails - reached across their bridges; nothing patented is built locally.",
        "parties": [node_id], "amount": 0,
        "refs": {"package": "KV", "door": "StegApp landing page",
                 "includes": ["KV Assistant"], "storage": storage}})
    contact = res.submit_act({
        "act_id": "CONTACT-ORG-01", "kind": "contact_add",
        "summary": "StegVerseKV entered as a contact in this KV: the standing org contact. Every KV user is a member of the org from their install; selecting the org shows the commons chain, and posts to it are visible to all members.",
        "parties": [node_id], "amount": 0,
        "refs": {"name": ORG_ID, "org": "StegVerseKV - the commons org",
                 "address": ORG_ID,
                 "note": "The org contact: automatic membership from install. Anyone can share their NodeID and become an individual contact; the org is everyone's standing contact."}})
    org_receipt_membership(node_id, "StegApp landing page",
                           contact["pair"]["assistant"])
    return node_id, root


def _kv_standing(res):
    """What stands in this KV, folded from its own chain alone: the
    installed packages, the staged capabilities, and the guided
    acts standing so far. The Assistant's guidance reads this fold
    and nothing else."""
    st = {"kv_package": None, "assistant": None, "skap": None,
          "interlacing": None, "identity": None, "content": [],
          "sends": []}
    for e in res.chain.entries:
        if e.get("kind") == "install_capability" and e.get("side") == "assistant":
            st["assistant"] = e
            continue
        if e.get("side") != "assistant" or e.get("kind") != "receipt":
            continue
        r = e.get("refs") or {}
        k = e.get("act_kind")
        if k == "package_install" and r.get("package") == "KV":
            st["kv_package"] = e
        elif k == "package_install" and r.get("package") == "SKAP":
            st["skap"] = e
        elif k == "interlacing_stage":
            st["interlacing"] = e
        elif k == "identity_alias":
            st["identity"] = e  # the latest naming stands
        elif k == "file_import":
            st["content"].append(e)
        elif k == "message_send":
            st["sends"].append(e)
    return st


def kv_guided_act(kv_root, req):
    """A guided first act on the KV's own chain, in the standing
    act forms: identity (a name laid over the node ID - the node ID
    is the identity; the alias is the name this KV shows for it) or
    a contact (a contact_add, the same form the Messenger
    establishment uses)."""
    res = R.KVAssistantResident(kv_root)
    kind = req.get("kind")
    n = len(res.chain.entries)
    if kind == "identity":
        alias = (req.get("alias") or "").strip()
        if not alias:
            raise ValueError("the naming carries a name")
        a = res.submit_act({
            "act_id": "IDENTITY-%04d" % n, "kind": "identity_alias",
            "summary": "Name laid over this KV's node ID: %s. The node ID is the identity; this name is what the KV shows for it, and it stands from this act." % alias,
            "parties": [res.kv_id], "amount": 0,
            "refs": {"address": res.kv_id, "alias": alias}})
        return {"act_id": a["act_id"], "receipt": a["pair"]["assistant"]}
    if kind == "contact":
        name = (req.get("name") or "").strip()
        address = (req.get("address") or "").strip()
        if not name or not address:
            raise ValueError("a contact carries a name and a node address")
        a = res.submit_act({
            "act_id": "CONTACT-%04d" % n, "kind": "contact_add",
            "summary": "%s entered as a contact in this KV, at node address %s. Selecting the contact is the connection: acts that follow name that address." % (name, address),
            "parties": [res.kv_id], "amount": 0,
            "refs": {"name": name, "org": req.get("org") or "",
                     "address": address, "note": req.get("note") or ""}})
        return {"act_id": a["act_id"], "receipt": a["pair"]["assistant"]}
    raise ValueError("unknown guided act: %s" % kind)


def kv_add_content(kv_root, req):
    """First content, in the converter's form: bytes enter the KV's
    content store under their own digest, receipted as a file_import
    act on the KV's chain."""
    res = R.KVAssistantResident(kv_root)
    if req.get("b64"):
        data = base64.b64decode(req["b64"])
    else:
        data = (req.get("text") or "").encode()
    if not data:
        raise ValueError("the content carries bytes")
    digest = hashlib.sha256(data).hexdigest()
    open(os.path.join(kv_root, "content", digest), "wb").write(data)
    name = req.get("name") or "content"
    a = res.submit_act({
        "act_id": "CONTENT-%04d" % len(res.chain.entries),
        "kind": "file_import",
        "summary": "Content entered this KV under its digest: %s. It stands in the KV's content store by that digest and can be sent by it." % name,
        "parties": [res.kv_id], "amount": 0,
        "refs": {"filename": name, "sha256": digest, "bytes": len(data)}})
    return {"act_id": a["act_id"], "receipt": a["pair"]["assistant"],
            "digest": digest, "bytes": len(data)}


def kv_install_skap(kv_root):
    """SKAP's package, following the KV package: it installs into
    an installed KV, receipted on the KV's chain. SKAP is the vault
    inside the KV; the ecosystem's SKAP service is a native
    application reached across its bridge, never rebuilt here."""
    res = R.KVAssistantResident(kv_root)
    st = _kv_standing(res)
    if not st["kv_package"]:
        raise ValueError("SKAP installs into an installed KV; this KV carries no KV package")
    if st["skap"]:
        return {"act_id": st["skap"]["act_id"], "already": True,
                "receipt": st["skap"]["hash"]}
    a = res.submit_act({
        "act_id": "INSTALL-SKAP-01", "kind": "package_install",
        "summary": "SKAP package installed into this KV. SKAP is the vault inside the KV: the place credentials are held under governed release, reached only as a governed release at the moment of use. The ecosystem's SKAP service is a native application, reached across its bridge from this KV; nothing of it is rebuilt locally.",
        "parties": [res.kv_id], "amount": 0,
        "refs": {"package": "SKAP", "door": "the KV's own face",
                 "requires": "KV package"}})
    return {"act_id": a["act_id"], "receipt": a["pair"]["assistant"]}


def kv_stage_interlacing(kv_root):
    """Stage the interlacing capability in this KV. The KV and its
    Assistant require this capability for messaging; with it staged,
    the KV's messages cross with dual receipts."""
    res = R.KVAssistantResident(kv_root)
    st = _kv_standing(res)
    if st["interlacing"]:
        return {"act_id": st["interlacing"]["act_id"], "already": True,
                "receipt": st["interlacing"]["hash"]}
    a = res.submit_act({
        "act_id": "INTERLACING-01", "kind": "interlacing_stage",
        "summary": "The interlacing capability staged in this KV. Messaging in this KV stands on this capability: the KV and its Assistant require it for messaging, and with it staged the KV's messages cross receipted on this chain, with the dual receipt standing on the recipient's record where the recipient resolves locally.",
        "parties": [res.kv_id], "amount": 0,
        "refs": {"capability": "interlacing", "enables": "messaging"}})
    return {"act_id": a["act_id"], "receipt": a["pair"]["assistant"]}


def _kv_duals(kv_id):
    """Dual receipts for this KV's sends, on the correspondence
    chain: act_id -> receipt hash, for message_received acts naming
    this KV as their origin (the dual_of binding)."""
    if not os.path.exists(os.path.join(MSG_ROOT, "resident.json")):
        return {}
    msg = R.KVAssistantResident(MSG_ROOT)
    out = {}
    for e in msg.chain.entries:
        if e.get("side") != "assistant" or e.get("act_kind") != "message_received":
            continue
        r = e.get("refs") or {}
        if r.get("conversation_class") == "kv_package" \
                and r.get("origin_node") == kv_id and r.get("dual_of"):
            out[r["dual_of"]] = e["hash"]
    return out


def compose_kv_message(kv_root, req):
    """One message from an installed KV, in the Messenger compose
    form's custody grammar. The capability gate is the KV's own:
    messaging requires the interlacing capability staged in this
    KV, and the refusal names it. The send is receipted on the KV's
    chain and the content lives in the KV's container by digest.
    Where the recipient resolves locally (the correspondence KV),
    the dual receipt stands on the correspondence chain under the
    same act_id, naming the KV receipt it answers; no content is
    copied into that KV's store - the conversation projects from
    this KV's custody."""
    res = R.KVAssistantResident(kv_root)
    st = _kv_standing(res)
    if not st["interlacing"]:
        raise ValueError("messaging requires the interlacing capability "
                         "staged in this KV - stage it from the guidance")
    to = (req.get("to") or "").strip()
    if not to:
        raise ValueError("a message names its recipient")
    custody = req.get("custody") or "open"
    if custody not in ("open", "escrow"):
        raise ValueError("custody is open or escrow")
    if to == ORG_ID and custody != "open":
        raise ValueError("a post to the StegVerseKV commons is visible to "
                         "all members by its form; escrow custody does not "
                         "apply to the commons - post it open, or send "
                         "under escrow to an individual contact")
    subject = req.get("subject") or ""
    body = (req.get("body") or "").encode()
    if not body:
        raise ValueError("a message carries a body")
    tail = res.kv_id.split("-", 1)[1]
    refs = {"subject": subject, "custody": custody, "to": to,
            "conversation_class": "kv_package"}
    # Carried labels: the author's option, per message, default
    # none. Each entry names the membership act it rests on, so
    # the label is verifiable from the record wherever the
    # message is read - including under escrow custody, where
    # the label is metadata on the act, visible as its refs are.
    labels = _derive_labels(res, req.get("labels"))
    if labels:
        refs["labels"] = labels
    pending = []
    if custody == "escrow":
        pd, ld, nonce, key = stegapp.escrow_lock_bytes(kv_root, body)
        refs["body_sha256"] = pd
        pending.append((pd, ld, nonce, key))
    else:
        bd = hashlib.sha256(body).hexdigest()
        open(os.path.join(kv_root, "content", bd), "wb").write(body)
        refs["body_sha256"] = bd
    act_id = "MSG-%s-%04d" % (tail, len(res.chain.entries))
    a = res.submit_act({"act_id": act_id, "kind": "message_send",
                        "summary": "Message sent from this KV to %s: %s" % (
                            to, subject or "(no subject)"),
                        "parties": [res.kv_id, to],
                        "amount": 0, "refs": refs})
    send_hash = a["pair"]["assistant"]
    for pd, ld, nonce, key in pending:
        res.submit_act({"act_id": "ESCROW-LOCK-" + act_id, "kind": "escrow_lock",
                        "summary": "Compose under escrow custody: this content is locked at sending. Its digest stands on the chain; the key stands in the escrow's custody and no release has issued.",
                        "parties": [res.kv_id, to], "amount": 0,
                        "refs": {"content_sha256": pd, "locked_sha256": ld,
                                 "nonce": nonce}})
        _custody_append_to(MESSENGER_CUSTODY_PATH,
                           {"content_sha256": pd, "key_hex": key,
                            "nonce": nonce, "release_act": None,
                            "note": "Locked at compose under escrow custody for act " + act_id + " in KV " + res.kv_id + ". No release issued."})
    dual_hash = None
    if to == ORG_ID:
        # A message to the org is a post to the commons: it receipts
        # on the org chain as the member's act, naming this KV's
        # receipt, and the org receipt is the dual standing here.
        _org_extra = {"origin_node": res.kv_id,
                      "origin_receipt": send_hash,
                      "dual_of": act_id,
                      "via": "the KV compose surface"}
        if labels:
            _org_extra["labels"] = labels
        out = org_submit_post(res.kv_id, subject,
                              body.decode("utf-8", "replace"),
                              _org_extra)
        dual_hash = out["receipt"]
    elif to in stegapp.ADDRESS_RESOLUTION:
        msg = R.KVAssistantResident(MSG_ROOT)
        _dual_refs = {"subject": subject, "custody": custody,
                      "body_sha256": refs["body_sha256"],
                      "conversation_class": "kv_package",
                      "origin_node": res.kv_id,
                      "origin_receipt": send_hash,
                      "dual_of": act_id,
                      "projection": "/kv/" + res.kv_id}
        if labels:
            _dual_refs["labels"] = labels
        b = msg.submit_act({"act_id": act_id, "kind": "message_received",
                            "summary": "Message received from KV %s, an installed StegApp KV package: %s. Content held by digest in that KV's app container and projected at /kv/%s - no content imported into this KV's content store." % (
                                res.kv_id, subject or "(no subject)", res.kv_id),
                            "parties": [res.kv_id, to],
                            "amount": 0,
                            "refs": _dual_refs})
        dual_hash = b["pair"]["assistant"]
        for pd, ld, nonce, key in pending:
            msg.submit_act({"act_id": "ESCROW-LOCK-" + act_id, "kind": "escrow_lock",
                            "summary": "Message arrived under escrow custody: its digest stands on this chain; the locked form stands in the sending KV's own app container under its digest, and no release has issued.",
                            "parties": [res.kv_id, to], "amount": 0,
                            "refs": {"content_sha256": pd, "locked_sha256": ld,
                                     "nonce": nonce,
                                     "conversation_class": "kv_package",
                                     "origin_node": res.kv_id}})
    return {"act_id": act_id, "kv_receipt": send_hash,
            "dual_receipt": dual_hash, "body_sha256": refs["body_sha256"]}


def render_kv_face(kv_root):
    """The installed KV's own face: the KV Assistant's guidance in
    the product. Everything on this page is folded from this KV's
    own chain at query time - what is installed, what each part is
    for, and the guided first acts, each standing or offered by its
    standing on this chain alone. No other KV is read; no other
    user's content stands here."""
    res = R.KVAssistantResident(kv_root)
    st = _kv_standing(res)
    esc = _html.escape
    kv_id = res.kv_id
    pkg = st["kv_package"]
    storage = (pkg.get("refs") or {}).get("storage") if pkg else None
    storage_line = (storage or {}).get("location") or \
        "app container (informal KV) at this node"
    identity = res.identity
    duals = _kv_duals(kv_id)
    avail_labels = _kv_available_labels(res)

    def label_choices(cls):
        """The label choices for one compose surface: exactly
        the labels of the groups whose membership stands for
        this KV, each unchecked - carrying a label is the
        author's option, per message, and the default is none."""
        if not avail_labels:
            return ""
        boxes = "".join(
            "<label><input type='checkbox' class='%s' value='%s'> "
            "%s</label> " % (cls, esc(l["org"]), esc(l["label"]))
            for l in avail_labels)
        return ("<div class='meta'>Labels - your displayed "
                "attribution. Attributions stood on chains for "
                "examiners to verify; a label is the first "
                "attribution you can yourself display, resting on "
                "the membership receipt it names - the Founder "
                "label rests on the attribution receipts "
                "themselves. These are the labels your standing "
                "memberships make available; carrying one is your "
                "option, per message, and the default is "
                "none.</div>" + boxes + "<br>")

    def receipt_line(e):
        return ("receipted on this KV's chain: <span class='mono'>%s</span>"
                % e["hash"]) if e else ""

    installed = ""
    installed += ("<div class='card'><b>KV package</b> - your own KV: its "
                  "record and its content store, in your custody at this "
                  "node.<br>%s</div>" % receipt_line(pkg))
    installed += ("<div class='card'><b>KV Assistant</b> - %s, %s, standing "
                  "in this KV. The install ledgered it; this page is its "
                  "guidance, folded from this KV's record alone.<br>%s</div>"
                  % (esc(identity.get("capability") or ""),
                     esc(identity.get("generation") or ""),
                     receipt_line(st["assistant"])))
    if st["skap"]:
        installed += ("<div class='card'><b>SKAP</b> - the vault inside "
                      "this KV, installed.<br>%s</div>"
                      % receipt_line(st["skap"]))
    else:
        installed += ("<div class='card'><b>SKAP</b> - the vault inside "
                      "the KV. Not installed in this KV yet; its package "
                      "follows the KV package and installs from the "
                      "guidance below.</div>")
    if st["interlacing"]:
        installed += ("<div class='card'><b>Messaging</b> - the "
                      "interlacing capability is staged in this KV, and "
                      "messaging stands. %d message(s) sent from this "
                      "KV.<br>%s</div>"
                      % (len(st["sends"]), receipt_line(st["interlacing"])))
    else:
        installed += ("<div class='card'><b>Messaging</b> - stands in "
                      "this KV when the interlacing capability is staged: "
                      "the KV and its Assistant require that capability "
                      "for messaging. Not staged yet.</div>")

    guide = ""
    # 1. identity / alias
    if st["identity"]:
        r = st["identity"].get("refs") or {}
        guide += ("<div class='card'><b>1. Name your node</b> - stands: "
                  "this KV shows the name <b>%s</b> over its node ID."
                  "<br><span class='meta'>%s</span></div>"
                  % (esc(r.get("alias") or ""), receipt_line(st["identity"])))
    else:
        guide += ("<div class='card'><b>1. Name your node</b><div>Your "
                  "node ID is your identity. Lay a name over it - the name "
                  "this KV shows for it. The naming is an act on this "
                  "chain.</div>"
                  "<input id='g-alias' type='text' placeholder='A name for this KV' style='width:100%'>"
                  "<button id='g-alias-btn'>Receipt the name</button>"
                  "<div id='g-alias-note' class='meta'></div></div>")
    # 2. first content by digest
    if st["content"]:
        latest = st["content"][-1]
        lr = latest.get("refs") or {}
        guide += ("<div class='card'><b>2. Content by digest</b> - %d "
                  "item(s) stand in this KV's content store; the latest "
                  "is <span class='mono'>%s</span> (%s). Add more the "
                  "same way.</div>"
                  % (len(st["content"]), esc(lr.get("sha256") or ""),
                     esc(lr.get("filename") or "content")))
    else:
        guide += ("<div class='card'><b>2. Put your first content "
                  "in</b><div>Content enters this KV under its own "
                  "digest and stands in the content store by that "
                  "digest, receipted as an act. From there it can be "
                  "sent by the digest the chain names.</div></div>")
    guide += ("<div class='card'><div class='meta'>Add content:</div>"
              "<input id='g-cname' type='text' placeholder='Name for the content' style='width:100%'>"
              "<textarea id='g-ctext' rows='4' placeholder='The content itself' style='width:100%'></textarea>"
              "<button id='g-content-btn'>Enter it into the KV</button>"
              "<div id='g-content-note' class='meta'></div></div>")
    # 3. contacts
    contacts = stegapp.contacts_for(kv_root)
    c_cards = ""
    for c in contacts:
        h = c.get("health") or {}
        health = ("healthy - the node's record replays MATCH, %s entries"
                  % h.get("entries")) if h.get("state") == "MATCH" \
            else (h.get("state") or "")
        c_cards += ("<div class='card'><b>%s</b>%s<div>node address: "
                    "<span class='mono'>%s</span><br>health: %s</div>%s</div>"
                    % (esc(c.get("name") or ""),
                       (" - " + esc(c["org"])) if c.get("org") else "",
                       esc(c.get("address") or "not yet provided"),
                       esc(str(health)),
                       ("<div class='meta'>" + esc(c["note"]) + "</div>")
                       if c.get("note") else ""))
    guide += ("<div class='card'><b>3. Contacts</b><div>A contact is a "
              "node address, entered on this chain. Selecting a contact "
              "is the connection: every act that follows names that "
              "address. Contacts form by shared NodeIDs: anyone can "
              "share their NodeID and become a contact - the NodeID is "
              "the address and the introduction. Your own NodeID is "
              "<span class='mono'>%s</span> - share it, and you stand "
              "as a contact in their KV the same way. StegVerseKV is "
              "everyone's standing contact: the org every KV user is "
              "a member of from install.</div>%s"
              "<input id='g-ct-name' type='text' placeholder='Contact name (optional)' style='width:100%%'>"
              "<input id='g-ct-address' type='text' placeholder='Their shared NodeID' style='width:100%%'>"
              "<button id='g-contact-btn'>Enter the contact</button>"
              "<div id='g-contact-note' class='meta'></div></div>"
              % (kv_id, c_cards or "<div class='meta'>No contacts stand in this KV yet.</div>"))
    # 4. SKAP
    if st["skap"]:
        guide += ("<div class='card'><b>4. SKAP</b> - installed in this "
                  "KV. SKAP is the vault inside the KV: credentials are "
                  "placed there under governed release and reach a "
                  "service only as a governed release at the moment of "
                  "use. The ecosystem's SKAP service is a native "
                  "application, reached across its bridge from this KV; "
                  "it is not rebuilt here.<br><span class='meta'>%s</span></div>"
                  % receipt_line(st["skap"]))
    else:
        guide += ("<div class='card'><b>4. Install SKAP</b><div>The "
                  "vault inside the KV, where credentials are placed "
                  "under governed release. Its package follows the KV "
                  "package: it installs into this KV, receipted on this "
                  "chain.</div>"
                  "<button id='g-skap-btn'>Install SKAP into this KV</button>"
                  "<div id='g-skap-note' class='meta'></div></div>")
    # 5. messaging
    if not st["interlacing"]:
        guide += ("<div class='card'><b>5. Messaging</b><div>Messaging "
                  "in this KV requires the interlacing capability "
                  "staged in it - that requirement is the KV's own, and "
                  "it is why the capability is a stage, not a setting. "
                  "Stage it, and the compose surface stands here.</div>"
                  "<button id='g-interlace-btn'>Stage the interlacing capability</button>"
                  "<div id='g-interlace-note' class='meta'></div></div>")
    else:
        opts = ""
        for c in contacts:
            if c.get("address"):
                opts += ("<option value='%s'>%s - %s</option>"
                         % (esc(c["address"]), esc(c.get("name") or ""),
                            esc(c["address"])))
        guide += ("<div class='card'><b>5. Messaging</b><div>The "
                  "interlacing capability is staged in this KV, and "
                  "messaging stands. A message is receipted on this "
                  "chain, its content held by digest in this KV's "
                  "container; where the recipient resolves locally, "
                  "its dual receipt stands on the recipient's record "
                  "under the same act.</div>"
                  "<label>To: <select id='g-m-to'>%s</select></label>"
                  "<input id='g-m-to-manual' type='text' placeholder='Or a node address' style='width:100%%'>"
                  "<input id='g-m-subject' type='text' placeholder='Subject' style='width:100%%'>"
                  "<textarea id='g-m-body' rows='5' placeholder='Your message' style='width:100%%'></textarea>"
                  "<label>Custody: <select id='g-m-custody'>"
                  "<option value='open'>Open - the content rides with the segment, readable by its members</option>"
                  "<option value='escrow'>Escrow - the content is locked; the segment stands locked until the escrow releases the key</option>"
                  "</select></label><br>"
                  "%s"
                  "<button id='g-send-btn'>Send</button>"
                  "<div id='g-send-note' class='meta'></div></div>"
                  % (opts, label_choices("g-msg-label")))

    # The commons section: stands when the org contact stands in
    # this KV (installs from the org build forward carry it; an
    # earlier KV's record is not rewritten to add it). The posts
    # fold from the org's chain at query time; the post surface
    # stands under the same interlacing gate as messaging.
    org_section = ""
    if any(c.get("address") == ORG_ID for c in contacts):
        org_res = _org_resident()
        org_posts = _org_posts(ORG_ID, org_res)
        org_members = _org_members(ORG_ID, org_res)
        ocards = ""
        for p in org_posts[-20:]:
            ocards += ("<div class='card'><b>%s</b> <span class='meta'>by "
                       "%s%s</span><div>%s</div>"
                       "<div class='meta'>org receipt: <span class='mono'>%s</span></div></div>"
                       % (esc(p["subject"] or "(no subject)"),
                          esc(p["author"] or ""),
                          _labels_html(p.get("labels"), esc),
                          esc(p["body"]),
                          esc(p["receipt"])))
        if not org_posts:
            ocards = ("<div class='meta'>No posts stand on the commons "
                      "chain yet. The first member's post stands here.</div>")
        if st["interlacing"]:
            org_form = ("<div class='card'><b>Post to the org</b>"
                        "<input id='g-org-subject' type='text' placeholder='Subject' style='width:100%'>"
                        "<textarea id='g-org-body' rows='4' placeholder='Your post - visible to all members' style='width:100%'></textarea>"
                        + label_choices("g-org-label") +
                        "<button id='g-org-btn'>Post to the org</button>"
                        "<div id='g-org-note' class='meta'></div></div>")
        else:
            org_form = ("<div class='card'><b>Post to the org</b>"
                        "<div class='meta'>Reading the commons stands "
                        "from membership. Posting to the org is messaging "
                        "from this KV, and requires the interlacing "
                        "capability staged - stage it at step 5 of the "
                        "guidance, and the post surface stands here.</div></div>")
        org_section = ("<h2>The StegVerseKV commons</h2>"
                       "<p class='meta'>The org stands in this KV's "
                       "contacts from install: this KV is a member, and "
                       "the membership is receipted on the org's chain. "
                       "What follows is folded from the org's chain at "
                       "query time - posts to the org are visible to "
                       "all %d member(s).</p>" % len(org_members)
                       + ocards + org_form)

    segs = ""
    for e in res.chain.entries:
        if e.get("side") != "assistant":
            continue
        if e.get("kind") == "install_capability":
            segs += ("<div class='card'><span class='kind' style='font-weight:600'>"
                     "KV Assistant installed</span> <span class='mono'>INSTALL_CAPABILITY</span>"
                     "<div class='meta'>The capability the KV package "
                     "install ledgers into this KV: %s, %s.</div>"
                     "<div class='meta'>receipt: <span class='mono'>%s</span></div></div>"
                     % (esc(identity.get("capability") or ""),
                        esc(identity.get("generation") or ""), e["hash"]))
            continue
        if e.get("kind") != "receipt":
            continue
        kind = (e.get("act_kind") or e.get("kind") or "").replace("_", " ")
        dual = ""
        if e.get("act_kind") == "message_send" and e.get("act_id") in duals:
            dual = ("<div class='meta'>dual receipt - this KV: <span class='mono'>%s</span>"
                    "<br>dual receipt - StegVerse correspondence record: "
                    "<span class='mono'>%s</span></div>"
                    % (e["hash"], duals[e["act_id"]]))
        seg_labels = ""
        if e.get("act_kind") in ("message_send", "org_post"):
            seg_labels = _labels_html(
                _labels_fold((e.get("refs") or {}).get("labels"),
                             kv_id), esc)
        segs += ("<div class='card'><span class='kind' style='font-weight:600'>%s</span> "
                 "<span class='mono'>%s</span>%s<div class='meta'>%s</div>%s"
                 "<div class='meta'>receipt: <span class='mono'>%s</span></div></div>"
                 % (esc(kind), esc(e.get("act_id") or ""), seg_labels,
                    esc(e.get("summary") or ""), dual, e["hash"]))

    js = ("<script>var KV_ID = " + json.dumps(kv_id) + ";"
          "var ENTRIES = " + json.dumps(res.chain.entries) + ";</script>"
          + _VERIFY_JS +
          "<script>(async function(){"
          " var v = await verifyChain(ENTRIES);"
          " var h = document.getElementById('health');"
          " if(v.verdict === 'MATCH'){"
          "   h.innerHTML = '<b>Chain health: <span class=ok>MATCH</span></b> - recomputed in this browser, '"
          "     + v.entries + ' entries, no link departs.<br><span class=mono>terminal anchor: ' + v.terminal_anchor + '</span>';"
          " } else {"
          "   h.innerHTML = '<b>Chain health: <span class=bad>DIVERGED at entry ' + v.at + '</span></b>';"
          " }"
          "})();"
          "async function kvPost(path, payload, note){"
          " try {"
          "   var r = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json'},"
          "     body: JSON.stringify(payload)});"
          "   var j = await r.json();"
          "   if(!j.ok) throw new Error(j.error || 'origin refused');"
          "   note.innerHTML = 'Receipted on this KV\\'s chain: <span class=mono>' + (j.receipt || j.kv_receipt || '') + '</span>.'"
          "     + (j.dual_receipt ? ' Dual receipt: <span class=mono>' + j.dual_receipt + '</span>.' : '')"
          "     + (j.org_receipt ? ' Receipt on the org chain: <span class=mono>' + j.org_receipt + '</span>.' : '')"
          "     + ' Reloading so the KV recomputes into the record.';"
          "   setTimeout(function(){ location.reload(); }, 1200);"
          " } catch(err){ note.textContent = 'The KV refused: ' + err.message; }"
          "}"
          "function wire(id, fn){ var b = document.getElementById(id); if(b) b.onclick = fn; }"
          "wire('g-alias-btn', function(){ kvPost('/kv/act', {node: KV_ID, kind: 'identity',"
          "  alias: document.getElementById('g-alias').value}, document.getElementById('g-alias-note')); });"
          "wire('g-content-btn', function(){ kvPost('/kv/content', {node: KV_ID,"
          "  name: document.getElementById('g-cname').value,"
          "  text: document.getElementById('g-ctext').value}, document.getElementById('g-content-note')); });"
          "wire('g-contact-btn', function(){ kvPost('/kv/act', {node: KV_ID, kind: 'contact',"
          "  name: document.getElementById('g-ct-name').value || document.getElementById('g-ct-address').value,"
          "  address: document.getElementById('g-ct-address').value}, document.getElementById('g-contact-note')); });"
          "wire('g-org-btn', function(){ kvPost('/kv/post-org', {node: KV_ID,"
          "  subject: document.getElementById('g-org-subject').value,"
          "  body: document.getElementById('g-org-body').value,"
          "  labels: Array.prototype.map.call(document.querySelectorAll('.g-org-label:checked'), function(b){ return b.value; })},"
          "   document.getElementById('g-org-note')); });"
          "wire('g-skap-btn', function(){ kvPost('/kv/install-skap', {node: KV_ID}, document.getElementById('g-skap-note')); });"
          "wire('g-interlace-btn', function(){ kvPost('/kv/stage-interlacing', {node: KV_ID}, document.getElementById('g-interlace-note')); });"
          "wire('g-send-btn', function(){"
          "  var manual = document.getElementById('g-m-to-manual').value.trim();"
          "  var sel = document.getElementById('g-m-to');"
          "  var to = manual || (sel ? sel.value : '');"
          "  kvPost('/kv/send', {node: KV_ID, to: to,"
          "    subject: document.getElementById('g-m-subject').value,"
          "    body: document.getElementById('g-m-body').value,"
          "    custody: document.getElementById('g-m-custody').value,"
          "    labels: Array.prototype.map.call(document.querySelectorAll('.g-msg-label:checked'), function(b){ return b.value; })},"
          "   document.getElementById('g-send-note')); });"
          "</script>")
    body = (
        "<h1>Your KV - installed from StegApp</h1>"
        "<p class='sub'>This KV was installed from the StegApp landing page as "
        "the KV package. It stands at its own node, in its own app container, "
        "in your custody; the KV Assistant stands installed in it and guides "
        "the usage on this page. Everything here is folded from this KV's own "
        "chain at query time - no other KV is read, and nothing from anywhere "
        "else stands here.</p>"
        "<div class='card'><b>KV node ID:</b> <span class='mono'>" + esc(kv_id) + "</span>"
        "<br><b>Your KV's address:</b> <span class='mono'>/kv/" + esc(kv_id) + "</span> - return here "
        "to re-read your KV's state; it is recomputed from the chain at query time."
        "<br><b>Storage:</b> " + esc(storage_line) + ". The KV's record and content live there, "
        "in its custody, content held by digest in its content store.</div>"
        "<div class='card' id='health'>Recomputing this KV's chain in your browser...</div>"
        "<h2>What is installed in this KV</h2>" + installed +
        "<h2>Your Assistant's guidance</h2>"
        "<p class='meta'>The guided first acts, in the order the Assistant "
        "presents them. Each is an act on this KV's chain; each stands here "
        "from the record once it is receipted.</p>" + guide +
        org_section +
        "<h2>This KV's record</h2>" + segs + js)
    body = body.replace("<h2>What is installed in this KV</h2>",
                        acceptance_panel_html(res)
                        + "<h2>What is installed in this KV</h2>", 1)
    return stegapp._PAGE_SHELL % ("Your KV - StegApp", body)


HTTPServer(("127.0.0.1", int(os.environ.get("STEGAPP_PORT", "8836"))),
           H).serve_forever()
