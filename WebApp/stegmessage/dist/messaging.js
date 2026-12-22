'use strict';
/* StegMessage protocol: prepared contacts, the minted one-time replay,
   visitor arrival, dual-receipted messaging, and the adapter JSON.
   Implements SPEC — Messaging visitor arrival (2026-12-22) sections 1-5.
   Pure logic over chain.js; runs in the browser and in node review suites. */
function b64urlEncode(text) {
  const raw = (typeof Buffer !== 'undefined')
    ? Buffer.from(text, 'utf8').toString('base64')
    : btoa(unescape(encodeURIComponent(text)));
  return raw.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
function b64urlDecode(s) {
  const b = s.replace(/-/g, '+').replace(/_/g, '/');
  if (typeof Buffer !== 'undefined') return Buffer.from(b, 'base64').toString('utf8');
  return decodeURIComponent(escape(atob(b)));
}
function randomHex(n) {
  let s = '';
  const chars = '0123456789abcdef';
  for (let i = 0; i < n; i++) s += chars[Math.floor(Math.random() * 16)];
  return s;
}
function nodeIdFor(deviceSeed) {
  return 'SV-NODE-' + sha256utf8('stegmessage-node:' + deviceSeed).slice(0, 20);
}
/* Owner side. The contacts book is the owner's own record; a prepared
   contact is pre-chain (spec section 1): no receipt chain exists for it
   until the visitor's arrival mints the genesis act. */
function createOwnerBook(ownerLabel) {
  return { owner: ownerLabel, contacts: [] };
}
function mintPreparedContact(book, spec, secretOverride) {
  const contactId = 'contact-' + sha256utf8(book.owner + ':' + book.contacts.length + ':' + spec.label).slice(0, 12);
  const secret = secretOverride || randomHex(48);
  const commitment = sha256utf8('stegmessage-proof:' + secret + ':' + contactId);
  const projection = spec.projection || [];
  const contact = {
    contact_id: contactId,
    label: spec.label,
    page_type: spec.pageType || 'default',
    projection: projection,
    projection_digest: digestOf(projection),
    commitment: commitment,
    status: 'prepared',
    node_id: null
  };
  book.contacts.push(contact);
  const linkPayload = {
    v: 1,
    kind: 'stegmessage-arrival',
    contact_id: contactId,
    label: spec.label,
    page_type: contact.page_type,
    projection: projection,
    projection_digest: contact.projection_digest,
    commitment: commitment,
    secret: secret
  };
  return { contact, linkPayload, linkFragment: 'arrive=' + b64urlEncode(canonicalJSON(linkPayload)) };
}
function parseLinkFragment(fragment) {
  const m = /(?:^#|&)arrive=([^&]+)/.exec(fragment || '');
  if (!m) return null;
  const payload = JSON.parse(b64urlDecode(m[1]));
  if (payload.kind !== 'stegmessage-arrival' || payload.v !== 1) return null;
  return payload;
}
/* Visitor side: arrival. Establishes the healthy NodeID for the device,
   replays the minted proof exactly once, and writes the genesis act of
   the contact's receipt chain (spec section 2). */
function visitorArrive(linkPayload, deviceSeed) {
  const expect = sha256utf8('stegmessage-proof:' + linkPayload.secret + ':' + linkPayload.contact_id);
  if (expect !== linkPayload.commitment) {
    return { ok: false, failure_code: 'PROOF_COMMITMENT', failed_predicate: 'presented secret does not recompute to the minted commitment' };
  }
  if (digestOf(linkPayload.projection) !== linkPayload.projection_digest) {
    return { ok: false, failure_code: 'PROJECTION_DIGEST', failed_predicate: 'projection in the link does not recompute to its digest' };
  }
  const nodeId = nodeIdFor(deviceSeed);
  const chain = createChain();
  const genesis = appendAct(chain, 'arrival_genesis', {
    contact_id: linkPayload.contact_id,
    node_id: nodeId,
    commitment: linkPayload.commitment,
    projection_digest: linkPayload.projection_digest,
    page_type: linkPayload.page_type
  });
  return { ok: true, nodeId, chain, genesis };
}
/* A proof is consumed by its own replay: a chain that already carries a
   genesis for the commitment refuses a second one (spec section 2). */
function replayProofOnChain(chain, linkPayload, deviceSeed) {
  const spent = chain.entries.some(e => e.kind === 'arrival_genesis' && e.payload.commitment === linkPayload.commitment);
  if (spent) {
    return { ok: false, failure_code: 'PROOF_SPENT', failed_predicate: 'this chain already carries a genesis act for the minted commitment' };
  }
  return visitorArrive(linkPayload, deviceSeed);
}
/* Owner confirmation: the visitor's genesis record, presented to the
   owner, populates the prepared contact with the NodeID. A second
   confirmation of the same contact is refused: the proof is spent. */
function confirmPreparedContact(book, genesisEntry) {
  const contact = book.contacts.find(c => c.contact_id === genesisEntry.payload.contact_id);
  if (!contact) return { ok: false, failure_code: 'CONTACT_UNKNOWN', failed_predicate: 'no prepared contact carries this contact_id' };
  if (genesisEntry.payload.commitment !== contact.commitment) {
    return { ok: false, failure_code: 'PROOF_COMMITMENT', failed_predicate: 'genesis commitment does not match the prepared contact' };
  }
  if (contact.status === 'confirmed') {
    return { ok: false, failure_code: 'PROOF_SPENT', failed_predicate: 'prepared contact already confirmed; the minted proof is consumed' };
  }
  contact.status = 'confirmed';
  contact.node_id = genesisEntry.payload.node_id;
  return { ok: true, contact };
}
function removePreparedContact(book, contactId) {
  const i = book.contacts.findIndex(c => c.contact_id === contactId);
  if (i < 0) return { ok: false, failure_code: 'CONTACT_UNKNOWN' };
  book.contacts.splice(i, 1);
  return { ok: true };
}
/* Dual-receipted messaging (spec section 3): a send act on the sender's
   chain, a receive act on the receiver's chain naming the send's hash.
   The pair is the receipt; neither side can rewrite the other's half. */
function sendMessage(chain, fromNode, toNode, body) {
  return appendAct(chain, 'message_send', { from: fromNode, to: toNode, body: body });
}
function receiveMessage(chain, sendEntry) {
  return appendAct(chain, 'message_received', {
    send_hash: sendEntry.hash,
    from: sendEntry.payload.from,
    to: sendEntry.payload.to,
    body_digest: sha256utf8(sendEntry.payload.body)
  });
}
function projectionInteract(chain, nodeId, fileName, capability, note) {
  if (capability !== 'read' && capability !== 'read/write') {
    return { ok: false, failure_code: 'CAPABILITY', failed_predicate: 'projection capability is read or read/write only' };
  }
  const entry = appendAct(chain, 'projection_interaction', {
    node_id: nodeId, file: fileName, capability: capability, note: note || ''
  });
  return { ok: true, entry };
}
/* Healthy Node Status: derived at query time by replaying the local
   chain (spec section 3 header; the front-door mechanism consumed, not
   replaced). Healthy means the chain recomputes and the NodeID matches
   the genesis binding. */
function healthyNodeStatus(chain, nodeId) {
  const r = replayChain(chain);
  if (!r.ok) return { status: 'UNHEALTHY', node_id: nodeId, replay: r };
  const g = chain.entries.find(e => e.kind === 'arrival_genesis');
  const bound = g && g.payload.node_id === nodeId;
  return { status: bound ? 'HEALTHY' : 'UNBOUND', node_id: nodeId, entries: r.entries, terminal: r.terminal };
}
/* The adapter / harness JSON (spec sections 3 and 5): displayed on the
   Messages Page for a visitor setting up their own adapter. An option,
   never a condition of the crossing. */
function adapterJSON(nodeId, chain) {
  const r = replayChain(chain);
  return {
    schema: 'stegmessage.adapter/v1',
    node_id: nodeId,
    storage: 'visitor-local',
    chain: { entries: r.entries, terminal: r.terminal, replay: r.ok ? 'MATCH' : 'MISMATCH' },
    terms: 'set by the visitor on the visitor side of the NodeID',
    download: 'the StegMessage package itself is the portable self-contained app; keeping it keeps the visitor side of the chain'
  };
}
if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    b64urlEncode, b64urlDecode, nodeIdFor, createOwnerBook, mintPreparedContact,
    parseLinkFragment, visitorArrive, replayProofOnChain, confirmPreparedContact,
    removePreparedContact, sendMessage, receiveMessage, projectionInteract,
    healthyNodeStatus, adapterJSON
  };
}
