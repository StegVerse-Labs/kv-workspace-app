'use strict';
/* Independent suite: the refusal cases, each in the exact grammar.
   A tampered proof is refused; a spent proof cannot be replayed or
   confirmed twice; a tampered chain fails its replay. */
const owner = createOwnerBook('Rigel Randolph');
const minted = mintPreparedContact(owner, { label: 'Kevin Flint', projection: [] }, 'flint-specimen-secret-0002');
const parsed = parseLinkFragment('#' + minted.linkFragment);
/* Tampered secret: commitment mismatch. */
const forged = Object.assign({}, parsed, { secret: 'forged-secret' });
const bad = visitorArrive(forged, 'device-X');
assert.equal(bad.ok, false);
assert.equal(bad.failure_code, 'PROOF_COMMITMENT');
/* Tampered projection: digest mismatch. */
const tamperedProj = Object.assign({}, parsed, { projection: [{ name: 'X.md', capability: 'read/write', body: 'swapped' }] });
const bad2 = visitorArrive(tamperedProj, 'device-X');
assert.equal(bad2.ok, false);
assert.equal(bad2.failure_code, 'PROJECTION_DIGEST');
/* Good arrival, then the spend rules. */
const arrival = visitorArrive(parsed, 'flint-device-seed-B');
assert.equal(arrival.ok, true);
const again = replayProofOnChain(arrival.chain, parsed, 'flint-device-seed-B');
assert.equal(again.ok, false);
assert.equal(again.failure_code, 'PROOF_SPENT');
assert.equal(confirmPreparedContact(owner, arrival.genesis).ok, true);
const twice = confirmPreparedContact(owner, arrival.genesis);
assert.equal(twice.ok, false);
assert.equal(twice.failure_code, 'PROOF_SPENT');
/* Removal is the prepared contact's other exit. */
const m2 = mintPreparedContact(owner, { label: 'Spare', projection: [] }, 'spare-secret');
assert.equal(removePreparedContact(owner, m2.contact.contact_id).ok, true);
assert.equal(owner.contacts.some(c => c.contact_id === m2.contact.contact_id), false);
/* Tampered chain fails replay at the tampered entry. */
const c = createChain();
appendAct(c, 'arrival_genesis', { contact_id: 'x', node_id: 'SV-NODE-x', commitment: 'y', projection_digest: 'z', page_type: 'default' });
c.entries[0].payload.node_id = 'SV-NODE-forged';
const rep = replayChain(c);
assert.equal(rep.ok, false);
assert.equal(rep.why, 'hash');
console.log('PASS independent suite: forged proof refused (PROOF_COMMITMENT); swapped projection refused (PROJECTION_DIGEST); spent proof refused on chain and on confirmation (PROOF_SPENT); removal exit works; tampered chain fails replay (hash)');
