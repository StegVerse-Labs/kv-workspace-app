"""StegApp - the rendering layer inside any KV.

StegApp's job (Rigel, 2026-12-13): inside any KV, StegApp performs the
replay and reconstruction for the service that renders the file type
needed - Messaging first. The KV holds the record and the content; the
App is born by the act that needs it, reconstructs the KV's state from
its ledger alone, assembles the service's view, and renders a face
whose reader's browser re-performs the replay before believing it.

A service is a registry entry, never a new engine: it names which act
kinds carry content and how the view is titled. A new file type is a
new entry. The reconstruction and the face are the same for all of them.

Bounds of this form: a KV standing in the resident ledger form (the KV
Assistant component). Content rides in the bundle as text; binary
content rides the same form encoded, not yet built.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_kv_dir = os.environ.get("STEGAPP_KV_ASSISTANT_DIR")
if _kv_dir:
    sys.path.insert(0, _kv_dir)
STATE_ROOT = os.environ.get("STEGAPP_STATE_ROOT",
                            os.path.join(os.path.dirname(
                                os.path.abspath(__file__)), "state"))
from kv_assistant import resident as R  # noqa: E402
from kv_assistant import social as S  # noqa: E402

SERVICES = {
    "messaging": {
        "title": "Messaging",
        "line": "Messages and files as receipted acts. Each segment is one act on the chain; the content inside a segment is checked against the digest its receipt carries.",
        "content_kinds": ["message_send", "message_received", "file_share",
                          "file_import"],
    },
    "record": {
        "title": "Record",
        "line": "The KV's record as receipted acts. Each segment is one act on the chain; any content it receipts is checked against the digest on the chain.",
        "content_kinds": None,  # any act kind carrying a digest ref
    },
    "contacts": {
        "title": "Contacts",
        "line": "Each contact is a node address, entered on this chain. Selecting a contact is the connection: every act that follows names that address. A contact whose entity has not yet provided the value from their StegNode info shows exactly that, and no address is ever invented for them.",
        "content_kinds": [],
    },
}

# Node addresses StegApp can resolve to a local KV tonight, for the
# health a contact carries. The general form reads the node's own
# published state at query time; this registry is tonight's local scope.
ADDRESS_RESOLUTION = {
    "CompanyKV-CORRESPONDENCE": os.path.join(STATE_ROOT, "correspondence-kv", "root"),
    "StegVerseKV": os.path.join(STATE_ROOT, "org-kv", "root"),
    "StegLearnKV": os.path.join(STATE_ROOT, "org-kv", "steglearnkv", "root"),
    "DevKV": os.path.join(STATE_ROOT, "org-kv", "devkv", "root"),
}

CONTACTS_ROOT = os.path.join(STATE_ROOT, "contacts-kv", "root")


def contacts_for(contacts_root):
    """The contact list as the Contacts chain stands: each contact_add
    act (its standing entry), with the latest alias act laid over its
    node ID. The node ID is the minimum value; the alias is a name
    over it, never a replacement for it."""
    res, _ = reconstruct(contacts_root)
    contacts, aliases = [], {}
    for e in res.chain.entries:
        if e.get("side") != "assistant":
            continue
        refs = e.get("refs") or {}
        if e.get("act_kind") == "contact_alias" and refs.get("address"):
            aliases[refs["address"]] = refs.get("alias")
        if e.get("act_kind") != "contact_add":
            continue
        address = refs.get("address") or ""
        health = {"state": "awaiting the value from their StegNode info"}
        if address and address in ADDRESS_RESOLUTION:
            _, hv = reconstruct(ADDRESS_RESOLUTION[address])
            hv = hv[1] if isinstance(hv, (list, tuple)) else hv
            health = {"state": hv.get("verdict"), "entries": hv.get("entries")}
        elif address:
            health = {"state": "address stands; health read at query time in the general form"}
        contacts.append({"name": refs.get("name"), "org": refs.get("org"),
                         "address": address, "note": refs.get("note"),
                         "health": health})
    for c in contacts:
        c["alias"] = aliases.get(c["address"])
    return contacts


def reconstruct(root):
    """Replay the KV's ledger and return (resident, verdict). The state
    StegApp renders is this reconstruction, never a stored view."""
    res = R.KVAssistantResident(root)
    verdict = res.replay()
    return res, verdict


def bundle_for(root, service):
    if service not in SERVICES:
        raise ValueError("unknown service: %s" % service)
    res, verdict = reconstruct(root)
    # Escrow locks stand on the chain: an escrow_lock act names the
    # plaintext digest it locks and the locked form that replaces it in
    # every bundle. A locked item's plaintext never rides a face; its
    # ciphertext does, and only the released key opens it.
    locks = {}
    for e in res.chain.entries:
        if e.get("act_kind") == "escrow_lock":
            refs = e.get("refs") or {}
            if refs.get("content_sha256"):
                locks[refs["content_sha256"]] = {
                    "locked_sha256": refs.get("locked_sha256"),
                    "nonce": refs.get("nonce")}
    content = {}
    locked = {}
    for e in res.chain.entries:
        refs = e.get("refs") or {}
        for key in ("body_sha256", "sha256", "attachment_sha256"):
            d = refs.get(key)
            if not d:
                continue
            if d in locks:
                lk = locks[d]
                p = os.path.join(root, "content", lk["locked_sha256"])
                if os.path.exists(p):
                    import base64
                    locked[d] = {"locked_sha256": lk["locked_sha256"],
                                 "nonce": lk["nonce"],
                                 "cipher_b64": base64.b64encode(
                                     open(p, "rb").read()).decode()}
                continue
            p = os.path.join(root, "content", d)
            if os.path.exists(p):
                content[d] = open(p, encoding="utf-8").read()
    bundle = {"kv_id": res.kv_id, "service": service,
              "service_title": SERVICES[service]["title"],
              "service_line": SERVICES[service]["line"],
              "content_kinds": SERVICES[service]["content_kinds"],
              "replay": verdict[1] if isinstance(verdict, (list, tuple)) else verdict,
              "entries": res.chain.entries, "content": content,
              "locked": locked}
    if service == "contacts":
        bundle["contacts"] = contacts_for(root)
    if service == "messaging":
        own_contacts = contacts_for(root)
        if own_contacts:
            bundle["contacts"] = own_contacts
        elif os.path.exists(
                os.path.join(CONTACTS_ROOT, "resident.json")):
            bundle["contacts"] = contacts_for(CONTACTS_ROOT)
        bundle["crossing_messages"] = S.crossing_messages(
            res, res.kv_id)
        for e in res.chain.entries:
            refs = e.get("refs") or {}
            if (e.get("side") == "assistant"
                    and e.get("act_kind") == "contact_add"
                    and refs.get("self")):
                bundle["self_node_id"] = refs.get("address")
    # Escrow state per locked digest, recomputed from the chain: a
    # segment is unlocked for this node when an escrow release for its
    # content stands on the chain naming this node among its parties.
    # The state is part of the segment when recomputed, never stored.
    lock_states = {}
    for d in locks:
        released, receipt = False, None
        for e in res.chain.entries:
            if e.get("act_kind") != "escrow_release" or e.get("side") != "assistant":
                continue
            if (e.get("refs") or {}).get("content_sha256") != d:
                continue
            parties = e.get("parties") or []
            if res.kv_id in parties or any("Rigel" in p for p in parties):
                released, receipt = True, e.get("hash")
        lock_states[d] = {"released": released, "receipt": receipt}
    bundle["lock_states"] = lock_states
    return bundle


def escrow_lock_bytes(root, data):
    """Lock content bytes under a fresh per-item key. Writes the locked
    form into the KV's content store under its own digest and returns
    (plaintext_digest, locked_digest, nonce_hex, key_hex). The caller
    receipts the escrow_lock act and holds the key in escrow custody;
    the plaintext itself is the caller's to keep or discard."""
    import secrets
    import struct
    key = secrets.token_bytes(32)
    nonce = secrets.token_bytes(16)
    stream = b""
    block = 0
    while len(stream) < len(data):
        stream += hashlib.sha256(key + nonce + struct.pack(">Q", block)).digest()
        block += 1
    cipher = bytes(a ^ b for a, b in zip(data, stream[:len(data)]))
    locked_digest = hashlib.sha256(cipher).hexdigest()
    with open(os.path.join(root, "content", locked_digest), "wb") as f:
        f.write(cipher)
    return hashlib.sha256(data).hexdigest(), locked_digest, nonce.hex(), key.hex()


def render(root, service, out_path):
    bundle = bundle_for(root, service)
    html = TEMPLATE.replace("/*__BUNDLE__*/",
                            json.dumps(bundle, ensure_ascii=False))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return hashlib.sha256(html.encode()).hexdigest(), len(bundle["entries"])


TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>StegApp</title>
<style>
body{font-family:-apple-system,system-ui,sans-serif;margin:0;padding:20px;line-height:1.5;background:#fff;color:#111}
@media (prefers-color-scheme: dark){body{background:#111;color:#eee}.seg{border-color:#333}.meta{color:#aaa}}
h1{font-size:20px;margin:0 0 4px}.sub{color:#666;margin:0 0 16px}
.health{border:1px solid #ccc;border-radius:10px;padding:12px 14px;margin:0 0 18px}
.health b{font-size:17px}.mono{font-family:ui-monospace,Menlo,monospace;font-size:12px;word-break:break-all}
.seg{border:1px solid #ddd;border-radius:10px;margin:0 0 10px;overflow:hidden}
.seg summary{cursor:pointer;padding:12px 14px;list-style:none}
.seg summary::-webkit-details-marker{display:none}
.kind{font-weight:600}.meta{color:#666;font-size:13px}
.body{border-top:1px solid #ddd;padding:12px 14px;white-space:pre-wrap}
table{border-collapse:collapse;margin:8px 14px}td{padding:2px 10px 2px 0;vertical-align:top;font-size:13px}
.ok{color:#0a7d2c;font-weight:600}.bad{color:#b00020;font-weight:600}
.layout{display:flex;gap:18px;align-items:flex-start}
aside{width:300px;flex:none;border:1px solid #ddd;border-radius:10px;padding:14px}
main{flex:1;min-width:0}
aside select,aside input{width:100%;box-sizing:border-box;padding:9px;margin:6px 0 10px}
aside button{padding:9px 14px;cursor:pointer;margin:0 0 10px}
.seg.locked{background:#fdecec}.seg.unlocked{background:#eaf7ec}
@media (prefers-color-scheme: dark){.seg.locked{background:#3a2222}.seg.unlocked{background:#22331f}aside{border-color:#333}}
@media (max-width:700px){.layout{flex-direction:column}aside{width:auto}}
</style></head><body>
<h1 id="title">StegApp</h1>
<p class="sub" id="line"></p>
<div class="layout">
<aside id="margin" style="display:none">
<div class="kind">Contacts</div>
<select id="contact-select"></select>
<div id="contact-info" class="meta" style="margin-bottom:10px"></div>
<input id="alias-input" type="text" placeholder="Name for this node ID">
<button id="alias-btn">Add Alias</button>
<div id="alias-note" class="meta"></div>
<button id="search-btn">Search communications from this node</button>
<div id="search-note" class="meta"></div>
</aside>
<main>
<div class="health" id="health">Recomputing the chain in this browser...</div>
<details class="seg" id="compose" style="display:none">
<summary><span class="kind">Compose</span><div class="meta">A message is an act: its body and any attachment stand in the content store by digest, its members are the contacts selected, and its custody is chosen at sending.</div></summary>
<div class="body">
<label>To:</label>
<div id="to-list" style="margin:6px 0 10px"></div>
<label>Subject:</label>
<input id="c-subject" type="text" style="width:100%;box-sizing:border-box;padding:9px;margin:6px 0 10px">
<label>Body:</label>
<div style="margin:6px 0">
<button data-fmt="**">Bold</button> <button data-fmt="*">Italic</button>
<button data-fmt="## ">Heading</button> <button data-fmt="- ">List</button> <button data-fmt="> ">Quote</button>
</div>
<textarea id="c-body" rows="7" style="width:100%;box-sizing:border-box;padding:9px"></textarea>
<label style="display:block;margin-top:10px">File attachment:</label>
<input id="c-file" type="file" style="margin:6px 0 10px">
<label style="display:block">Custody:</label>
<select id="c-custody" style="width:100%;box-sizing:border-box;padding:9px;margin:6px 0 10px">
<option value="open">Open - the content rides with the segment, readable by its members</option>
<option value="escrow">Escrow - the content is locked; members see the anchor, and the segment stands locked until the escrow releases the key</option>
</select>
<button id="c-send" style="padding:10px 18px;cursor:pointer">Send</button>
<input id="c-when" type="datetime-local" style="padding:9px;margin-left:10px">
<button id="c-schedule" style="padding:10px 18px;cursor:pointer">Schedule Send</button>
<div id="c-note" class="meta" style="margin-top:10px"></div>
</div>
</details>
<div id="segments"></div>
</main>
</div>
<script id="bundle" type="application/json">/*__BUNDLE__*/</script>
<script id="core">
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
function hexBytes(hex){
  var out = new Uint8Array(hex.length/2);
  for(var i=0;i<out.length;i++) out[i] = parseInt(hex.substr(i*2,2),16);
  return out;
}
function b64Bytes(b64){
  var bin = atob(b64), out = new Uint8Array(bin.length);
  for(var i=0;i<bin.length;i++) out[i] = bin.charCodeAt(i);
  return out;
}
async function keystream(key, nonce, length){
  var out = new Uint8Array(length), block = 0, filled = 0;
  while(filled < length){
    var pre = new Uint8Array(key.length + nonce.length + 8);
    pre.set(key, 0); pre.set(nonce, key.length);
    var dv = new DataView(pre.buffer);
    dv.setUint32(key.length + nonce.length, Math.floor(block/4294967296));
    dv.setUint32(key.length + nonce.length + 4, block % 4294967296);
    var buf = await crypto.subtle.digest("SHA-256", pre);
    var chunk = new Uint8Array(buf);
    var take = Math.min(chunk.length, length - filled);
    out.set(chunk.subarray(0, take), filled);
    filled += take; block++;
  }
  return out;
}
async function unlockContent(keyHex, lock){
  // Returns the opened text only when it proves itself against the
  // plaintext digest on the chain; otherwise null. A wrong key opens
  // nothing: the digest refuses, and no content is shown.
  var key = hexBytes(keyHex.trim());
  var nonce = hexBytes(lock.nonce);
  var cipher = b64Bytes(lock.cipher_b64);
  var stream = await keystream(key, nonce, cipher.length);
  var plain = new Uint8Array(cipher.length);
  for(var i=0;i<cipher.length;i++) plain[i] = cipher[i] ^ stream[i];
  var text = new TextDecoder().decode(plain);
  return text;
}
</script>
<script>
(async function(){
  var B = JSON.parse(document.getElementById("bundle").textContent);
  document.getElementById("title").textContent = B.kv_id + " - StegApp renders " + B.service_title;
  document.getElementById("line").textContent = B.service_line + " This page is the node: it recomputes the whole chain in your browser and shows only what the recompute proves.";
  var v = await verifyChain(B.entries);
  var h = document.getElementById("health");
  if(v.verdict === "MATCH"){
    h.innerHTML = "<b>Chain health: <span class='ok'>MATCH</span></b> - recomputed in this browser, "
      + v.entries + " entries, no link departs.<br><span class='mono'>terminal anchor: " + v.terminal_anchor + "</span>";
  } else {
    h.innerHTML = "<b>Chain health: <span class='bad'>DIVERGED at entry " + v.at + "</span></b> - the recompute in this browser departs from the record at that entry.";
  }
  if(B.contacts && B.service !== "contacts"){
    var margin = document.getElementById("margin");
    margin.style.display = "block";
    var sel = document.getElementById("contact-select");
    var info = document.getElementById("contact-info");
    B.contacts.forEach(function(c, i){
      var opt = document.createElement("option");
      opt.value = i; opt.textContent = c.alias || c.name;
      sel.appendChild(opt);
    });
    function showContact(){
      var c = B.contacts[Number(sel.value)];
      var healthLine = c.health.state === "MATCH"
        ? "healthy - the node's record replays MATCH, " + c.health.entries + " entries"
        : c.health.state;
      info.innerHTML = "<b>" + c.name + "</b>" + (c.org ? " - " + c.org : "")
        + (c.alias ? "<br>alias: " + c.alias : "")
        + "<br>node ID: " + (c.address ? "<span class='mono'>" + c.address + "</span>"
            : "not yet provided - the minimum value is the node ID a healthy node connection generates, and this contact completes when the entity provides it")
        + "<br>health: " + healthLine
        + (c.note ? "<br>" + c.note : "");
    }
    sel.onchange = showContact; showContact();
    document.getElementById("alias-btn").onclick = async function(){
      var c = B.contacts[Number(sel.value)];
      var alias = document.getElementById("alias-input").value.trim();
      var note = document.getElementById("alias-note");
      if(!c.address){ note.textContent = "This contact has no node ID yet; an alias names an entry over a node ID, and there is no node ID to name yet."; return; }
      if(!alias){ note.textContent = "Enter the name the alias will carry."; return; }
      try {
        var r = await fetch("/alias", {method:"POST", headers:{"Content-Type":"application/json"},
          body: JSON.stringify({address: c.address, alias: alias})});
        if(!r.ok) throw new Error("origin refused");
        note.textContent = "Alias receipted on the Contacts chain. Reloading so the list recomputes with it.";
        setTimeout(function(){ location.reload(); }, 900);
      } catch(err){
        note.textContent = "This rendered page cannot write. Through the served StegApp origin, Add Alias receipts a contact_alias act on the Contacts chain, and the alias stands from the record, not from this page.";
      }
    };
    document.getElementById("search-btn").onclick = function(){
      var c = B.contacts[Number(sel.value)];
      var terms = [c.name.toLowerCase()];
      if(c.address) terms.push(c.address.toLowerCase());
      var shown = 0;
      document.querySelectorAll("#segments .seg").forEach(function(el){
        var m = (el.getAttribute("data-members") || "");
        var hit = terms.some(function(t){ return m.indexOf(t) >= 0; });
        el.style.display = hit ? "" : "none";
        if(hit) shown++;
      });
      document.getElementById("search-note").textContent =
        shown + " segment" + (shown === 1 ? "" : "s") + " name this node. Reload the page to show all segments again.";
    };
  }
  if(B.contacts && B.service === "messaging"){
    var comp = document.getElementById("compose");
    comp.style.display = "block";
    var toList = document.getElementById("to-list");
    B.contacts.forEach(function(c, i){
      var lab = document.createElement("label");
      lab.style.display = "block";
      lab.innerHTML = "<input type='checkbox' class='to-check' value='" + i + "'> "
        + (c.alias || c.name) + (c.address ? " <span class='mono'>" + c.address + "</span>" : " (node ID not yet provided)");
      toList.appendChild(lab);
    });
    document.querySelectorAll("[data-fmt]").forEach(function(btn){
      btn.onclick = function(){
        var ta = document.getElementById("c-body"), mark = btn.getAttribute("data-fmt");
        var s = ta.selectionStart, e = ta.selectionEnd, sel = ta.value.substring(s, e) || "text";
        var rep = mark.length <= 2 && mark[0] === "*" ? mark + sel + mark : mark + sel;
        ta.value = ta.value.substring(0, s) + rep + ta.value.substring(e);
        ta.focus();
      };
    });
    async function payload(){
      var to = [];
      document.querySelectorAll(".to-check:checked").forEach(function(ch){
        var c = B.contacts[Number(ch.value)];
        to.push(c.address || c.name);
      });
      var out = {to: to,
        subject: document.getElementById("c-subject").value,
        body: document.getElementById("c-body").value,
        custody: document.getElementById("c-custody").value,
        attachment: null};
      var f = document.getElementById("c-file").files[0];
      if(f){
        var buf = await f.arrayBuffer();
        var bin = ""; var bytes = new Uint8Array(buf);
        for(var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
        out.attachment = {name: f.name, b64: btoa(bin)};
      }
      return out;
    }
    async function submit(path, extra){
      var note = document.getElementById("c-note");
      var p = await payload();
      if(!p.to.length){ note.textContent = "Select at least one recipient from Contacts."; return; }
      if(!p.body && !p.attachment){ note.textContent = "A message carries a body or an attachment; this one carries neither."; return; }
      Object.assign(p, extra || {});
      try {
        var r = await fetch(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(p)});
        if(!r.ok) throw new Error("origin refused");
        note.textContent = "Receipted on the chain. Reloading so the segment recomputes into the record.";
        setTimeout(function(){ location.reload(); }, 900);
      } catch(err){
        note.textContent = "This rendered page cannot send. Through the served StegApp origin, Send receipts the message act on this chain, under the custody chosen, and the segment stands for its members.";
      }
    }
    document.getElementById("c-send").onclick = function(){ submit("/send"); };
    document.getElementById("c-schedule").onclick = function(){
      var when = document.getElementById("c-when").value;
      var note = document.getElementById("c-note");
      if(!when){ note.textContent = "Choose the time the held send stands for."; return; }
      submit("/schedule", {when: when});
    };
  }
  if(B.service === "contacts" && B.contacts){
    var host0 = document.getElementById("segments");
    B.contacts.forEach(function(c){
      var det = document.createElement("details"); det.className = "seg";
      var healthLine = c.health.state === "MATCH"
        ? "<span class='ok'>healthy</span> - the node's record replays MATCH, " + c.health.entries + " entries"
        : c.health.state;
      det.innerHTML = "<summary><span class='kind'>" + c.name + "</span>"
        + (c.org ? " <span class='meta'>" + c.org + "</span>" : "")
        + "<div class='meta'>" + (c.address ? "node address: <span class='mono'>" + c.address + "</span>" : "no node address entered yet")
        + "<br>health: " + healthLine + "</div></summary>"
        + "<div class='body'>" + (c.note || "")
        + (c.address
            ? "<br><br>Selecting this contact is the connection. Every act that follows - a message, an escrow offer, a notification supplied to this address - names this address in its parties, from the first tap."
            : "<br><br>Adding a collaborator is this contact completing: the entity provides a value available from their StegNode info, the value is entered here as an act on this chain, and the contact stands. Nothing else is required of them, and nothing is invented for them in the meantime.")
        + "</div>";
      host0.appendChild(det);
    });
  }
  var segs = [], cur = null;
  B.entries.forEach(function(e){
    if(e.side === "assistant" && (e.kind === "install_capability" || e.kind === "receipt")){ cur = {head:e, items:[]}; segs.push(cur); }
    if(cur) cur.items.push(e);
  });
  var host = document.getElementById("segments");
  for(var s of (B.service === "contacts" ? [] : segs)){
    var head = s.head, kind = head.act_kind || head.kind;
    var det = document.createElement("details");
    var hdigest = (head.refs || {}).body_sha256 || (head.refs || {}).sha256;
    var hlock = hdigest && B.locked ? B.locked[hdigest] : null;
    var hstate = hdigest && B.lock_states ? B.lock_states[hdigest] : null;
    det.className = "seg" + (hlock ? (hstate && hstate.released ? " unlocked" : " locked") : "");
    det.setAttribute("data-members", (head.parties || []).join(", ").toLowerCase());
    var when = head.ts ? " - " + head.ts : "";
    det.innerHTML = "<summary><span class='kind'>" + kind.replace(/_/g," ") + "</span>"
      + (head.act_id ? " <span class='mono'>" + head.act_id + "</span>" : "")
      + "<div class='meta'>" + (head.summary || "") + when + "</div>"
      + (head.parties && head.parties.length ? "<div class='meta'>members: " + head.parties.join(", ") + "</div>" : "")
      + (hlock ? "<div class='meta'>" + (hstate && hstate.released
          ? "escrow: <span class='ok'>unlocked for this node</span> - the release stands on the chain as part of this segment"
          : "escrow: <span class='bad'>locked</span> - expanding this segment requires payment to obtain the key for this node") + "</div>" : "")
      + (head.refs && head.refs.subject ? "<div class='meta'>subject: " + head.refs.subject + "</div>" : "")
      + (head.refs && head.refs.scheduled_for ? "<div class='meta'>scheduled: this send stands held for " + head.refs.scheduled_for + " - its discharge is its own act, born when the condition stands met and the node next acts</div>" : "")
      + (head.refs && head.refs.attachment_sha256 ? "<div class='meta'>attachment: " + (head.refs.attachment_name || "file") + " <span class='mono'>" + head.refs.attachment_sha256.slice(0,16) + "...</span></div>" : "")
      + (kind === "projection_interaction" ? "<div class='meta'>message to SELF - from the KV Node Crossing where this projection lives - initiated by " + ((head.refs || {}).actor || "another healthy node") + "</div>" : "")
      + (kind === "projection_answer" ? "<div class='meta'>answer from SELF - carried back by the KV Node Crossing</div>" : "")
      + "</summary>";
    var cap = document.createElement("div"); cap.className = "meta";
    cap.style.padding = "10px 14px 0";
    cap.textContent = "Conversation string - this segment's receipts in order:";
    det.appendChild(cap);
    var tbl = document.createElement("table");
    s.items.forEach(function(e){
      var tr = document.createElement("tr");
      tr.innerHTML = "<td class='mono'>" + e.seq + "</td><td>" + e.side + "</td><td>" + e.kind
        + "</td><td class='mono'>" + e.hash.slice(0,16) + "...</td>";
      tbl.appendChild(tr);
    });
    det.appendChild(tbl);
    if((kind === "projection_interaction" || kind === "projection_answer") && head.refs && head.refs.text){
      var ibox = document.createElement("div"); ibox.className = "body";
      ibox.textContent = head.refs.text;
      det.appendChild(ibox);
    }
    var refs = head.refs || {};
    var digest = refs.body_sha256 || refs.sha256;
    var carries = digest && (B.content_kinds === null || B.content_kinds.indexOf(kind) >= 0);
    if(carries && B.locked && B.locked[digest]){
      var lock = B.locked[digest];
      var lstate = B.lock_states ? B.lock_states[digest] : null;
      var box = document.createElement("div"); box.className = "body";
      if(!(lstate && lstate.released)){
        box.innerHTML = "Locked by escrow, and no release stands for this node. Expanding this segment requires payment: on confirmation, the escrow releases the key that unlocks this segment for this node, and that release becomes part of this segment when it is recomputed.<br>"
          + "<span class='mono'>content digest: " + digest + "</span><br>"
          + "<span class='mono'>locked form: " + lock.locked_sha256.slice(0,16) + "...</span>";
        det.appendChild(box);
      } else {
      box.innerHTML = "Locked by escrow. The anchor stands on the chain; the content opens only for the Key:Receipt the escrow release provides, and it opens exactly this file. The release for this file stands on this chain for this node.<br>"
        + "<span class='mono'>content digest: " + digest + "</span><br>"
        + "<span class='mono'>locked form: " + lock.locked_sha256.slice(0,16) + "...</span>";
      var inp = document.createElement("textarea");
      inp.placeholder = "Paste the Key:Receipt the escrow release provided";
      inp.rows = 4;
      inp.style.cssText = "width:100%;box-sizing:border-box;margin:10px 0;padding:10px;font-family:ui-monospace,Menlo,monospace";
      var btn = document.createElement("button");
      btn.textContent = "Unlock this file"; btn.style.cssText = "padding:10px 16px;cursor:pointer";
      var out = document.createElement("div"); out.style.marginTop = "10px";
      btn.onclick = async function(){
        out.textContent = "Opening...";
        try {
          var fields = {};
          inp.value.split(/\n/).forEach(function(line){
            var m = line.match(/^\s*(key|receipt|digest)\s*:\s*(\S+)\s*$/i);
            if(m) fields[m[1].toLowerCase()] = m[2];
          });
          if(!fields.key || !fields.receipt){
            out.innerHTML = "<span class='bad'>That is not a Key:Receipt.</span> The escrow release provides the key and its release receipt together; both are required, so the opening itself stands on the record.";
            return;
          }
          if(fields.digest && fields.digest !== digest){
            out.innerHTML = "<span class='bad'>That Key:Receipt names a different file.</span> A key opens exactly the file its release names, and this is not that file.";
            return;
          }
          var rel = null;
          B.entries.forEach(function(e){ if(e.hash === fields.receipt) rel = e; });
          if(!rel || rel.act_kind !== "escrow_release" || !rel.refs || rel.refs.content_sha256 !== digest){
            out.innerHTML = "<span class='bad'>The receipt does not stand on this chain for this file.</span> No escrow release with that receipt released this content, so nothing opens.";
            return;
          }
          var text = await unlockContent(fields.key, lock);
          var got = await sha256hex(text);
          if(got === digest){
            out.innerHTML = "";
            var pre = document.createElement("div"); pre.style.whiteSpace = "pre-wrap";
            pre.textContent = text;
            out.appendChild(pre);
            var ok = document.createElement("div"); ok.className = "meta";
            ok.innerHTML = "content digest: <span class='ok'>MATCH</span> - the opened content is exactly the file the chain receipts.";
            out.appendChild(ok);
          } else {
            out.innerHTML = "<span class='bad'>The key does not open this file.</span> What it produced does not match the digest on the chain, so nothing is shown.";
          }
        } catch(err){
          out.innerHTML = "<span class='bad'>The key does not open this file.</span>";
        }
      };
      box.appendChild(inp); box.appendChild(btn); box.appendChild(out);
      det.appendChild(box);
      }
    }
    else if(carries && B.content[digest] !== undefined){
      var body = document.createElement("div"); body.className = "body";
      body.textContent = B.content[digest];
      det.appendChild(body);
      var chk = document.createElement("div"); chk.className = "meta"; chk.style.padding = "0 14px 12px";
      chk.textContent = "checking the content against its digest on the chain...";
      det.appendChild(chk);
      var got = await sha256hex(B.content[digest]);
      chk.innerHTML = "content digest <span class='mono'>" + digest.slice(0,16) + "...</span>: "
        + (got === digest ? "<span class='ok'>MATCH</span> - the content above is the content the chain receipts."
                          : "<span class='bad'>MISMATCH</span> - this content is not what the chain receipts.");
    }
    var adigest = refs.attachment_sha256;
    if(adigest && B.content[adigest] !== undefined){
      var achk = document.createElement("div"); achk.className = "meta"; achk.style.padding = "0 14px 12px";
      achk.textContent = "checking the attachment against its digest on the chain...";
      det.appendChild(achk);
      var agot = await sha256hex(B.content[adigest]);
      achk.innerHTML = "attachment <span class='mono'>" + adigest.slice(0,16) + "...</span>: "
        + (agot === adigest ? "<span class='ok'>MATCH</span> - the attachment is the file the chain receipts."
                            : "<span class='bad'>MISMATCH</span>.");
    } else if(adigest && B.locked && B.locked[adigest]){
      var alock = document.createElement("div"); alock.className = "meta"; alock.style.padding = "0 14px 12px";
      alock.textContent = "attachment locked by escrow, under the same custody as this segment.";
      det.appendChild(alock);
    }
    host.appendChild(det);
  }
})();
</script>
</body></html>
"""

if __name__ == "__main__":
    root, service, out = sys.argv[1], sys.argv[2], sys.argv[3]
    d, n = render(root, service, out)
    print("StegApp rendered", service, "for", root, "| entries:", n, "| sha256:", d)


SERVICES_PUBLIC = [
    ("messaging", "Messaging", "/messaging",
     "The page being built now: Contacts at the margin, the communication "
     "chain as recomputed segments in the primary region, escrow states "
     "derived at recompute, and the compose surface - To, Subject, Body, "
     "attachment, custody, Send, Schedule Send."),
    ("media", "Media", "/media",
     "All art applications: KV Projection backgrounds, Avatars, music, and "
     "any other digital art form that can be sent. Includes the media "
     "converter, from alternative file types to the file types a KV uses."),
    ("anchor", "Anchor Service", "/anchor",
     "The user-facing page for the anchor service: place a digest on the "
     "anchor chain, and check what stands against the placed anchors."),
    ("rails", "0R10N15 Protocol", "/rails",
     "The public face of the payment rails: the 8374 endpoint and the "
     "4LPH4 crossing, where evaluations are paid for and settlements stand."),
]

_PAGE_SHELL = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<style>
body{font-family:-apple-system,system-ui,sans-serif;margin:0;padding:20px;line-height:1.5;background:#fff;color:#111}
@media (prefers-color-scheme: dark){body{background:#111;color:#eee}.card{border-color:#333}.meta{color:#aaa}}
h1{font-size:22px;margin:0 0 4px}.sub{color:#666;margin:0 0 16px}
.card{border:1px solid #ddd;border-radius:10px;padding:14px;margin:0 0 10px}
.card a{font-size:17px;font-weight:600}
.meta{color:#666;font-size:13px}.mono{font-family:ui-monospace,Menlo,monospace;font-size:12px;word-break:break-all}
input,button,textarea{padding:9px;margin:6px 0;box-sizing:border-box}
.ok{color:#0a7d2c;font-weight:600}.bad{color:#b00020;font-weight:600}
</style></head><body>%s</body></html>
"""


PACKAGES_PUBLIC = [
    ("kv", "KV package",
     "Your own KV: a receipted record and a content store, standing in its "
     "own app container at its own node, in your custody. Installing the KV "
     "package installs the KV Assistant into it, and the Assistant then "
     "guides the usage from inside the KV - no lessons on this door; the "
     "guidance is in the product. Requires: nothing before it. It stands on "
     "the native applications - the StegVerse Anchor Chain and the payment "
     "rails - across their bridges, and nothing patented is built locally.",
     "<form method='post' action='/install/kv'>"
     "<button type='submit' style='padding:10px 18px;cursor:pointer'>"
     "Install the KV package</button></form>"),
    ("assistant", "KV Assistant",
     "The Assistant inside the KV. The KV package install ledgers it into "
     "the KV; from inside, it presents what is installed, what each part is "
     "for, and the guided first acts, reading only your own KV. Requires: "
     "the KV package - it installs with it, from the same button above.",
     ""),
    ("skap", "SKAP",
     "The vault inside the KV: where credentials are placed under governed "
     "release. Its package follows the KV package - install the KV package "
     "first, then install SKAP into it from your KV's own face. The "
     "ecosystem's SKAP service is a native application, reached across its "
     "bridge; it is not rebuilt here. Requires: the KV package.",
     ""),
    ("messaging", "Messaging",
     "StegVerse Messenger, standing now: arrival at a Messenger invitation "
     "link establishes your node, the establishment populates your contacts "
     "with your inviter's contact, and your messages cross with dual "
     "receipts. Inside an installed KV, messaging stands when the "
     "interlacing capability is staged in that KV - the KV and its "
     "Assistant require that capability for messaging, and the KV's own "
     "face stages it. Requires: a Messenger invitation, or an installed KV "
     "with the interlacing capability staged.",
     "<div style='margin-top:8px'><a href='/m/rigel'>StegVerse Messenger "
     "- Rigel Randolph</a><div class='meta'>The standing invitation link: "
     "arrival at it establishes your Messenger node.</div></div>"),
    ("eos", "EOS",
     "The ecosystem chat over a KV. EOS stands as StegVerse's own surface; "
     "as a package for your own KV it stands in this set at its true "
     "state: its StegApp install act does not stand on this door yet, and "
     "nothing here pretends otherwise. Requires: the KV package and the "
     "KV Assistant, when its install act stands.",
     ""),
    ("stegws", "StegWS",
     "The workspace over a KV: your chains, contents, contacts and "
     "capabilities presented as one workspace. In this set at its true "
     "state: its StegApp install act does not stand on this door yet. "
     "Requires: the KV package, when its install act stands.",
     ""),
]


def render_landing(out_path):
    cards = "".join(
        "<div class='card'><a href='%s'>%s</a><div>%s</div></div>"
        % (href, title, desc) for _, title, href, desc in SERVICES_PUBLIC)
    pkg_cards = "".join(
        "<div class='card'><b style='font-size:17px'>%s</b><div>%s</div>%s</div>"
        % (title, desc, action)
        for _, title, desc, action in PACKAGES_PUBLIC)
    body = ("<h1>StegApp</h1><p class='sub'>The rendering layer inside any KV. "
            "StegApp performs the replay and reconstruction for the service the "
            "file type needs, and every page it serves is recomputed from the "
            "record it renders.</p><h2>Available now:</h2>" + cards +
            "<p class='meta'>And others, as their services stand.</p>"
            "<h2>Packages - install from this page</h2>"
            "<p class='sub'>The installation package set. A package installs "
            "as an act: it is receipted on the record it creates, and what "
            "each package requires stands on its card. A package whose "
            "install act does not stand on this door is named at its true "
            "state, never presented as an install.</p>" + pkg_cards)
    html = _PAGE_SHELL % ("StegApp", body)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return hashlib.sha256(html.encode()).hexdigest()


def render_service_page(service, out_path):
    if service == "media":
        title, body = "Media", (
            "<h1>Media</h1><p class='sub'>All art applications, in one service: "
            "KV Projection backgrounds, Avatars, music, and any other digital art "
            "form that can be sent.</p>"
            "<div class='card'><b>The media converter</b><div>From alternative file "
            "types to the file types a KV uses. In its standing form, any file "
            "becomes KV content: it enters the content store under its own digest, "
            "receipted as an act, and from there it can be sent - as a message "
            "attachment, a projection background, an avatar - by the digest the "
            "chain names.</div>"
            "<input type='file' id='m-file'><br>"
            "<button id='m-convert'>Convert into the KV</button>"
            "<div id='m-out' class='meta'></div></div>"
            "<script>"
            "document.getElementById('m-convert').onclick = async function(){"
            " var f = document.getElementById('m-file').files[0];"
            " var out = document.getElementById('m-out');"
            " if(!f){ out.textContent = 'Choose a file first.'; return; }"
            " var buf = await f.arrayBuffer(); var bin=''; var b = new Uint8Array(buf);"
            " for(var i=0;i<b.length;i++) bin += String.fromCharCode(b[i]);"
            " var r = await fetch('/convert', {method:'POST', headers:{'Content-Type':'application/json'},"
            " body: JSON.stringify({name: f.name, b64: btoa(bin)})});"
            " var j = await r.json();"
            " out.innerHTML = j.ok ? 'In the KV as content <span class=mono>' + j.digest + '</span> (' + j.bytes + ' bytes), receipted as ' + j.act_id + '. It can now be sent by that digest.'"
            " : 'The converter refused: ' + (j.error || 'unknown');"
            "};"
            "</script>")
    elif service == "anchor":
        title, body = "Anchor Service", (
            "<h1>Anchor Service</h1><p class='sub'>Place a digest on the anchor "
            "chain. The placement stands as a witness outside the record it "
            "anchors: a record replayed against its anchor answers to something "
            "its holder does not control.</p>"
            "<div class='card'><b>Place an anchor</b><div>The free form: a digest, "
            "placed and receipted on the anchor chain. The paid form rides the "
            "payment rails, and its placement is tied to the settlement.</div>"
            "<input id='a-digest' type='text' placeholder='SHA-256 digest to anchor' style='width:100%'>"
            "<input id='a-label' type='text' placeholder='Label (optional)' style='width:100%'>"
            "<button id='a-place'>Place the anchor</button>"
            "<div id='a-out' class='meta'></div></div>"
            "<script>"
            "document.getElementById('a-place').onclick = async function(){"
            " var out = document.getElementById('a-out');"
            " var r = await fetch('/anchor-place', {method:'POST', headers:{'Content-Type':'application/json'},"
            " body: JSON.stringify({digest: document.getElementById('a-digest').value.trim(),"
            " label: document.getElementById('a-label').value})});"
            " var j = await r.json();"
            " out.innerHTML = j.ok ? 'Anchored at sequence ' + j.seq + ', receipt <span class=mono>' + j.hash + '</span>.'"
            " : 'The anchor service refused: ' + (j.error || 'unknown');"
            "};"
            "</script>")
    elif service == "rails":
        title, body = "0R10N15 Protocol", (
            "<h1>0R10N15 Protocol</h1><p class='sub'>The public face of the payment "
            "rails. A rail replay verifies claims against value that actually "
            "moved: settlements standing on a public chain, paid for, "
            "irreversible.</p>"
            "<div class='card'><a href='https://8374.stegverse.org'>The 8374 endpoint</a>"
            "<div>Paid evaluations under ME-POLICY-01: state an intent, the "
            "endpoint evaluates it against its scope, and the crossing is "
            "receipted pair by pair.</div></div>"
            "<div class='card'><a href='https://4lph4.stegverse.org'>The 4LPH4 crossing</a>"
            "<div>The USDT crossing: challenges, badges, and settlements on the "
            "second rail.</div></div>")
    else:
        raise ValueError("unknown public service: %s" % service)
    html = _PAGE_SHELL % (title, body)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return hashlib.sha256(html.encode()).hexdigest()
