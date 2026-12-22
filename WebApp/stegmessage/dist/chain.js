'use strict';
/* StegMessage chain core: canonical JSON, SHA-256, and the receipt chain.
   Pure logic, no DOM: the same file runs in the browser face and in the
   package's own node review suites (the V3 package discipline). */
function canonicalJSON(v) {
  if (v === null || typeof v !== 'object') return JSON.stringify(v);
  if (Array.isArray(v)) return '[' + v.map(canonicalJSON).join(',') + ']';
  const keys = Object.keys(v).sort();
  return '{' + keys.map(k => JSON.stringify(k) + ':' + canonicalJSON(v[k])).join(',') + '}';
}
/* Compact standard SHA-256 (FIPS 180-4), synchronous, UTF-8 input, hex out. */
function sha256hex(ascii) {
  function rr(v, a) { return (v >>> a) | (v << (32 - a)); }
  const mathPow = Math.pow, maxWord = mathPow(2, 32);
  let i, j, result = '';
  const words = [], asciiBitLength = ascii.length * 8;
  let hash = sha256hex.h = sha256hex.h || [], k = sha256hex.k = sha256hex.k || [];
  let primeCounter = k.length, isComposite = {};
  for (let candidate = 2; primeCounter < 64; candidate++) {
    if (!isComposite[candidate]) {
      for (i = 0; i < 313; i += candidate) isComposite[i] = candidate;
      hash[primeCounter] = (mathPow(candidate, .5) * maxWord) | 0;
      k[primeCounter++] = (mathPow(candidate, 1 / 3) * maxWord) | 0;
    }
  }
  ascii += '\x80';
  while (ascii.length % 64 - 56) ascii += '\x00';
  for (i = 0; i < ascii.length; i++) {
    j = ascii.charCodeAt(i);
    if (j >> 8) throw new Error('ASCII only');
    words[i >> 2] |= j << ((3 - i) % 4) * 8;
  }
  words[words.length] = ((asciiBitLength / maxWord) | 0);
  words[words.length] = (asciiBitLength);
  for (j = 0; j < words.length;) {
    const w = words.slice(j, j += 16), oldHash = hash;
    hash = hash.slice(0, 8);
    for (i = 0; i < 64; i++) {
      const w15 = w[i - 15], w2 = w[i - 2];
      const a = hash[0], e = hash[4];
      const temp1 = hash[7]
        + (rr(e, 6) ^ rr(e, 11) ^ rr(e, 25))
        + ((e & hash[5]) ^ ((~e) & hash[6]))
        + k[i]
        + (w[i] = (i < 16) ? w[i] : (
            w[i - 16]
            + (rr(w15, 7) ^ rr(w15, 18) ^ (w15 >>> 3))
            + w[i - 7]
            + (rr(w2, 17) ^ rr(w2, 19) ^ (w2 >>> 10))
          ) | 0);
      const temp2 = (rr(a, 2) ^ rr(a, 13) ^ rr(a, 22))
        + ((a & hash[1]) ^ (a & hash[2]) ^ (hash[1] & hash[2]));
      hash = [(temp1 + temp2) | 0].concat(hash);
      hash[4] = (hash[4] + temp1) | 0;
    }
    for (i = 0; i < 8; i++) hash[i] = (hash[i] + oldHash[i]) | 0;
  }
  for (i = 0; i < 8; i++) {
    for (j = 3; j + 1; j--) {
      const b = (hash[i] >> (j * 8)) & 255;
      result += ((b < 16) ? '0' : '') + b.toString(16);
    }
  }
  return result;
}
function sha256utf8(text) {
  return sha256hex(unescape(encodeURIComponent(text)));
}
function digestOf(obj) { return sha256utf8(canonicalJSON(obj)); }
const GENESIS_PREV = '0'.repeat(64);
function createChain() { return { entries: [] }; }
function appendAct(chain, kind, payload) {
  const seq = chain.entries.length;
  const prev = seq === 0 ? GENESIS_PREV : chain.entries[seq - 1].hash;
  const entry = { seq, prev, kind, payload };
  entry.hash = digestOf(entry);
  chain.entries.push(entry);
  return entry;
}
function replayChain(chain) {
  let prev = GENESIS_PREV;
  for (let i = 0; i < chain.entries.length; i++) {
    const e = chain.entries[i];
    if (e.seq !== i) return { ok: false, at: i, why: 'seq' };
    if (e.prev !== prev) return { ok: false, at: i, why: 'prev' };
    const body = { seq: e.seq, prev: e.prev, kind: e.kind, payload: e.payload };
    if (digestOf(body) !== e.hash) return { ok: false, at: i, why: 'hash' };
    prev = e.hash;
  }
  return { ok: true, entries: chain.entries.length, terminal: prev };
}
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { canonicalJSON, sha256utf8, digestOf, createChain, appendAct, replayChain, GENESIS_PREV };
}
