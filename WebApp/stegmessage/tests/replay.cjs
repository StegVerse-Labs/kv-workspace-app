'use strict';
/* Replay suite: the full arrival exercise, end to end.
   Owner mints a prepared contact (the Flint specimen: a first outside
   visitor), the visitor arrives on a new device NodeID, the proof is
   spent by its replay, the owner confirms, and both sides exchange
   dual-receipted messages. Every chain replays MATCH. */
const owner = createOwnerBook('Rigel Randolph');
const projection = [
  { name: 'CROSSING__TERMS.md', capability: 'read', body: 'The crossing terms, as published.' },
  { name: 'NOTES.md', capability: 'read/write', body: 'Visitor notes, kept on the visitor side.' }
];
const minted = mintPreparedContact(owner, { label: 'Kevin Flint', pageType: 'default', projection }, 'flint-specimen-secret-0001');
assert.equal(owner.contacts.length, 1);
assert.equal(owner.contacts[0].status, 'prepared');
const parsed = parseLinkFragment('#' + minted.linkFragment);
assert.equal(parsed.contact_id, minted.contact.contact_id);
const arrival = visitorArrive(parsed, 'flint-device-seed-A');
assert.equal(arrival.ok, true);
assert.match(arrival.nodeId, /^SV-NODE-[0-9a-f]{20}$/);
assert.equal(arrival.chain.entries.length, 1);
assert.equal(arrival.chain.entries[0].kind, 'arrival_genesis');
const conf = confirmPreparedContact(owner, arrival.genesis);
assert.equal(conf.ok, true);
assert.equal(owner.contacts[0].status, 'confirmed');
assert.equal(owner.contacts[0].node_id, arrival.nodeId);
/* Dual-receipted exchange: owner chain and visitor chain, pairs by hash. */
const ownerChain = createChain();
appendAct(ownerChain, 'contact_confirmed', { contact_id: minted.contact.contact_id, node_id: arrival.nodeId });
const s1 = sendMessage(ownerChain, 'SV-NODE-owner', arrival.nodeId, 'Welcome. The record of this act issues here, to both sides.');
const r1 = receiveMessage(arrival.chain, s1);
assert.equal(r1.payload.send_hash, s1.hash);
const s2 = sendMessage(arrival.chain, arrival.nodeId, 'SV-NODE-owner', 'Received, and my side holds its half.');
const r2 = receiveMessage(ownerChain, s2);
assert.equal(r2.payload.send_hash, s2.hash);
const pi = projectionInteract(arrival.chain, arrival.nodeId, 'NOTES.md', 'read/write', 'first note');
assert.equal(pi.ok, true);
const vReplay = replayChain(arrival.chain);
const oReplay = replayChain(ownerChain);
assert.equal(vReplay.ok, true);
assert.equal(oReplay.ok, true);
const health = healthyNodeStatus(arrival.chain, arrival.nodeId);
assert.equal(health.status, 'HEALTHY');
const adapter = adapterJSON(arrival.nodeId, arrival.chain);
assert.equal(adapter.node_id, arrival.nodeId);
assert.equal(adapter.chain.replay, 'MATCH');
console.log('PASS replay suite: mint -> arrive -> confirm -> dual-receipted exchange -> projection interaction; visitor chain', vReplay.entries, 'entries @', vReplay.terminal.slice(0, 12), '; owner chain', oReplay.entries, 'entries @', oReplay.terminal.slice(0, 12));
