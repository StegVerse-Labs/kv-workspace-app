'use strict';
/* StegMessage face: thin DOM wiring over dist/chain.js + dist/messaging.js.
   All protocol logic lives in those modules and is exercised by the
   package's node review suites; this file only renders and persists. */
(function () {
  const $ = (id) => document.getElementById(id);
  const view = $('view');
  function load(key, fallback) {
    try { const v = localStorage.getItem(key); return v ? JSON.parse(v) : fallback; }
    catch (e) { return fallback; }
  }
  function save(key, v) { localStorage.setItem(key, JSON.stringify(v)); }
  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  /* Device identity: one seed per device, held locally. The NodeID is
     derived from it and bound at the genesis act of each arrival. */
  let seed = load('stegmessage.device-seed', null);
  if (!seed) {
    seed = 'device-' + Math.random().toString(16).slice(2) + Date.now().toString(16);
    save('stegmessage.device-seed', seed);
  }
  const myNodeId = nodeIdFor(seed);
  function renderHealth(chain) {
    $('health-node').textContent = myNodeId;
    if (!chain) { $('health-status').textContent = 'NO CHAIN'; return; }
    const h = healthyNodeStatus(chain, myNodeId);
    $('health-status').textContent = h.status + ' · ' + h.entries + ' entries · replay ' + (replayChain(chain).ok ? 'MATCH' : 'MISMATCH');
  }
  $('btn-messaging-center').addEventListener('click', () => {
    const panel = $('adapter-panel');
    panel.hidden = !panel.hidden;
    if (!panel.hidden) {
      const chain = currentChain || createChain();
      $('adapter-json').textContent = JSON.stringify(adapterJSON(myNodeId, chain), null, 2);
    }
  });
  let currentChain = null;

  /* ---------------- Visitor mode ---------------- */
  const arrival = parseLinkFragment(location.hash);
  if (arrival) { visitorMode(arrival); return; }
  ownerMode();

  function visitorMode(payload) {
    const key = 'stegmessage.visitor.' + payload.contact_id;
    let state = load(key, null);
    if (!state) {
      const res = visitorArrive(payload, seed);
      if (!res.ok) {
        view.innerHTML = '<h2>Arrival refused</h2><p>' + esc(res.failure_code) + ': ' + esc(res.failed_predicate) + '</p>';
        renderHealth(null);
        return;
      }
      state = { chain: res.chain, nodeId: res.nodeId, label: payload.label, projection: payload.projection, genesis: res.genesis };
      save(key, state);
    }
    currentChain = state.chain;
    renderHealth(state.chain);
    renderMessages({
      title: state.label,
      chain: state.chain,
      projection: state.projection,
      persist: () => save(key, state),
      genesis: state.genesis
    });
  }

  /* ---------------- Owner mode ---------------- */
  function ownerMode() {
    const bookKey = 'stegmessage.owner-book';
    const book = load(bookKey, null) || createOwnerBook('Rigel Randolph');
    save(bookKey, book);
    renderHealth(null);
    $('health-status').textContent = 'OWNER BOOK · ' + book.contacts.length + ' contacts';
    let html = '<h2>Contacts</h2><div class="contact-list">';
    html += '<button class="contact new" id="c-new" type="button">New</button>';
    for (const c of book.contacts) {
      html += '<button class="contact" data-open="' + esc(c.contact_id) + '" type="button">' + esc(c.label) +
        ' <span class="state">' + esc(c.status) + (c.node_id ? ' · ' + esc(c.node_id) : '') + '</span></button>';
    }
    html += '</div><div id="owner-detail"></div>';
    view.innerHTML = html;
    $('c-new').addEventListener('click', () => renderNewContact(book, bookKey));
    view.querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => renderContact(book, bookKey, b.getAttribute('data-open'))));
  }

  function renderNewContact(book, bookKey) {
    const d = $('owner-detail');
    d.innerHTML = '<h3>New Contact</h3>' +
      '<label>Label <input id="nc-label" type="text" placeholder="Name for this contact"></label>' +
      '<label>Projected file (name | read or read/write | text), one per line' +
      '<textarea id="nc-proj" rows="4" placeholder="CROSSING__TERMS.md | read | The crossing terms, as published."></textarea></label>' +
      '<button id="nc-mint" type="button">Complete: mint the proof and the link</button><div id="nc-out"></div>';
    $('nc-mint').addEventListener('click', () => {
      const label = $('nc-label').value.trim() || 'Visitor';
      const projection = $('nc-proj').value.split('\n').filter((l) => l.trim()).map((l) => {
        const parts = l.split('|').map((s) => s.trim());
        return { name: parts[0] || 'FILE.md', capability: parts[1] === 'read/write' ? 'read/write' : 'read', body: parts[2] || '' };
      });
      const minted = mintPreparedContact(book, { label: label, pageType: 'default', projection: projection });
      save(bookKey, book);
      const link = location.origin + location.pathname + '#' + minted.linkFragment;
      $('nc-out').innerHTML = '<p>Prepared contact stands. Send this link to the visitor:</p><pre class="copybox">' + esc(link) + '</pre>' +
        '<p>The link carries the one-time minted proof. It is spent by the visitor\'s replay.</p>';
      ownerModeRefresh(book, bookKey);
    });
  }
  function ownerModeRefresh(book, bookKey) { save(bookKey, book); }

  function renderContact(book, bookKey, contactId) {
    const c = book.contacts.find((x) => x.contact_id === contactId);
    const d = $('owner-detail');
    if (!c) return;
    if (c.status === 'prepared') {
      d.innerHTML = '<h3>' + esc(c.label) + ' · prepared</h3>' +
        '<p>Awaiting the visitor\'s arrival, or removal.</p>' +
        '<label>Present the visitor\'s genesis record to confirm<textarea id="cf-genesis" rows="4"></textarea></label>' +
        '<button id="cf-confirm" type="button">Confirm prepared contact</button> ' +
        '<button id="cf-remove" type="button">Remove prepared contact</button><div id="cf-out"></div>';
      $('cf-remove').addEventListener('click', () => { removePreparedContact(book, contactId); save(bookKey, book); ownerMode(); });
      $('cf-confirm').addEventListener('click', () => {
        try {
          const genesis = JSON.parse($('cf-genesis').value);
          const r = confirmPreparedContact(book, genesis);
          $('cf-out').textContent = r.ok ? 'Confirmed: ' + c.node_id : r.failure_code + ': ' + (r.failed_predicate || '');
          save(bookKey, book);
          if (r.ok) ownerMode();
        } catch (e) { $('cf-out').textContent = 'The presented record does not parse.'; }
      });
      return;
    }
    const chainKey = 'stegmessage.owner-chain.' + contactId;
    const chain = load(chainKey, null) || createChain();
    if (chain.entries.length === 0) appendAct(chain, 'contact_confirmed', { contact_id: contactId, node_id: c.node_id });
    currentChain = chain;
    renderMessages({
      title: c.label + ' · ' + c.node_id,
      chain: chain,
      projection: c.projection,
      persist: () => save(chainKey, chain),
      peerNode: c.node_id
    });
  }

  /* ---------------- Messages Page (spec section 3) ---------------- */
  function renderMessages(opts) {
    const chain = opts.chain;
    let html = '<h2>' + esc(opts.title) + '</h2>';
    if (opts.genesis) {
      html += '<details><summary>Your genesis record: present it to the contact owner to confirm your arrival</summary><pre class="copybox">' + esc(JSON.stringify(opts.genesis)) + '</pre></details>';
    }
    if (opts.projection && opts.projection.length) {
      html += '<div class="projection"><h3>Projected files</h3>';
      for (const f of opts.projection) {
        html += '<div class="pfile"><button type="button" data-file="' + esc(f.name) + '">' + esc(f.name) + '</button> <span class="state">' + esc(f.capability) + '</span><div class="pbody" hidden></div></div>';
      }
      html += '</div>';
    }
    html += '<div id="msgs" class="msgs"></div>';
    html += '<div class="compose"><input id="msg-input" type="text" placeholder="Message"><button id="msg-send" type="button">Send</button></div>';
    html += '<details><summary>Present a message record from the other side</summary><textarea id="msg-import" rows="3"></textarea><button id="msg-apply" type="button">Apply as received</button><div id="msg-out"></div></details>';
    view.innerHTML = html;
    const msgs = $('msgs');
    function draw() {
      msgs.innerHTML = chain.entries.filter((e) => e.kind === 'message_send' || e.kind === 'message_received').map((e) => {
        const mine = e.kind === 'message_send';
        const body = mine ? e.payload.body : '(received · send ' + e.payload.send_hash.slice(0, 12) + ' · body digest ' + e.payload.body_digest.slice(0, 12) + ')';
        return '<div class="msg ' + (mine ? 'mine' : 'theirs') + '">' + esc(body) + '</div>';
      }).join('');
      renderHealth(chain);
    }
    draw();
    view.querySelectorAll('[data-file]').forEach((b) => b.addEventListener('click', () => {
      const f = opts.projection.find((x) => x.name === b.getAttribute('data-file'));
      const body = b.parentElement.querySelector('.pbody');
      body.hidden = !body.hidden;
      body.innerHTML = '<pre>' + esc(f.body || '') + '</pre>' + (f.capability === 'read/write' ? '<input class="pnote" type="text" placeholder="Note (receipted as a projection interaction)">' : '');
      const note = body.querySelector('.pnote');
      if (note) note.addEventListener('change', () => {
        projectionInteract(chain, myNodeId, f.name, f.capability, note.value);
        opts.persist(); draw();
      });
    }));
    $('msg-send').addEventListener('click', () => {
      const body = $('msg-input').value.trim();
      if (!body) return;
      const entry = sendMessage(chain, myNodeId, opts.peerNode || 'peer', body);
      opts.persist();
      $('msg-input').value = '';
      draw();
      $('msg-out').innerHTML = 'Send act receipted on your chain. Present this record to the other side:<pre class="copybox">' + esc(JSON.stringify(entry)) + '</pre>';
    });
    $('msg-apply').addEventListener('click', () => {
      try {
        const sendEntry = JSON.parse($('msg-import').value);
        if (sendEntry.kind !== 'message_send') { $('msg-out').textContent = 'That record is not a message_send act.'; return; }
        if (chain.entries.some((e) => e.kind === 'message_received' && e.payload.send_hash === sendEntry.hash)) {
          $('msg-out').textContent = 'Already received on this chain.'; return;
        }
        receiveMessage(chain, sendEntry);
        opts.persist(); draw();
        $('msg-out').textContent = 'Received: the pair stands on both chains.';
      } catch (e) { $('msg-out').textContent = 'The presented record does not parse.'; }
    });
  }
})();
