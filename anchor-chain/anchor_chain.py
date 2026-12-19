"""Anchor service core: append-only hash chain of digest anchors.
W-2 payment binding added 2026-12-05 (pre-W-2 form preserved as anchor_chain.py.pre-w2).
W-4 query-time fee resolution added 2026-12-08 (pre-resolution form preserved
as anchor_chain.py.pre-payment-resolution).
W-5 refusal record added 2026-12-08 (pre-refusal-record form preserved as
anchor_chain.py.pre-refusal-record): every refusal issue() returns is first
appended to a companion refusal chain (state/refusals.jsonl), so a refused
issuance leaves a receipted record bound to the request, the failed
predicate, and the issuance head the determination was made against. The
refusal chain begins at the W-5 landing: refusals before the landing were
not receipted and are NOT backfilled - the historical record stands as it
was (the live seq-32 refusal's record remains the barrier fixture trace).
W-6 ZK detail standard, prospective, added 2026-12-09 (pre-standard form
preserved as anchor_chain.py.pre-zk-prospective;
RECORD-SEARCHABILITY-CURES-001): every issuance entry and every refusal
entry minted from this landing carries, at writing time, back_reference
(the backing act the entry refers back to, or ABSENT_NO_REFERENT),
governing_rule, and reopening_condition (composed from the refusal's own
failed predicate; NOT_INDETERMINATE on issuances) - the same three fields,
in the same vocabulary, on both chains this service writes. See the ZK
section below for the governing-rule determination.
W-7 segment closes added 2026-12-10 (pre-close form preserved as
anchor_chain.py.pre-segment-close): an issuance may close a segment of
another chain - the ephemeral segment-anchored build form that entered
the SDK Demo Library the same day (StegVerse-org/StegVerse-SDK #611;
the build unit of BYOC, #609). A close is an issuance whose digest is
the segment's head, carrying the segment face (segment_id, span,
prev_close, purpose) in the same entry. Well-formedness is enforced at
the door: a close missing any face field is refused, never anchored
malformed. prev_close continuity (each close names the anchor entry
that closed the same segment_id's previous segment, or the genesis
marker for its first) and one-close-per-head are enforced at the commit
boundary, inside the append lock. Every refusal is receipted through
the W-5 record before its response returns.

An anchor entry binds a caller-supplied SHA-256 digest into the chain.
The chain proves the digest stood at a sequence position at an issue time;
it proves nothing about the digested content or its author (fences on the face).
"""
import hashlib, json, os, threading, time

STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'state')
CHAIN = os.path.join(STATE, 'chain.jsonl')
REFUSALS = os.path.join(STATE, 'refusals.jsonl')
LOCK = threading.RLock()

def _canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()

def _entry_hash(seq, prev, payload):
    return hashlib.sha256(_canon({'seq': seq, 'prev': prev, 'payload': payload})).hexdigest()

_TORN_TAILS = {}


def _read_jsonl(path):
    """Read a JSONL record with torn-tail tolerance (cure, 2026-12-19,
    Part 7 Test 1 finding). A torn final line -- a crash mid-append
    left a last line that is not newline-terminated and does not
    parse -- is not an entry and never was one: it is excluded and
    reported in _TORN_TAILS, never raised. A parse failure on any
    earlier line, or on a newline-terminated last line, is interior
    corruption and raises, exactly as before."""
    if not os.path.exists(path):
        _TORN_TAILS[path] = None
        return []
    with open(path, 'rb') as f:
        raw = f.read()
    _TORN_TAILS[path] = None
    if not raw:
        return []
    terminated = raw.endswith(b'\n')
    body = [l for l in raw.split(b'\n') if l.strip()]
    out = []
    for i, line in enumerate(body):
        try:
            out.append(json.loads(line))
        except ValueError:
            if i == len(body) - 1 and not terminated:
                _TORN_TAILS[path] = {'bytes': len(line),
                                     'after_entries': len(out)}
                break
            raise
    return out


def _read_all():
    return _read_jsonl(CHAIN)

def replay():
    entries = _read_all()
    torn = _TORN_TAILS.get(CHAIN)
    prev = 'GENESIS'
    for e in entries:
        if e.get('prev') != prev:
            return {'verdict': 'NON_MATCH', 'problem': f"prev link broken at seq {e.get('seq')}", 'entries': len(entries), 'torn_tail': torn}
        if e.get('hash') != _entry_hash(e['seq'], e['prev'], e['payload']):
            return {'verdict': 'NON_MATCH', 'problem': f"hash mismatch at seq {e.get('seq')}", 'entries': len(entries), 'torn_tail': torn}
        prev = e['hash']
    return {'verdict': 'MATCH', 'entries': len(entries), 'terminal_anchor': prev, 'torn_tail': torn}


# --- W-6 ZK detail standard, prospective (2026-12-09) ---------------------
# governing_rule determination (~/workspace/continuity-search/cure/
# WRITERS__PROSPECTIVE__01.md): ABSENT_NAMED. This service's record
# describes itself in its README and code comments (the $3.00 fee stands
# ratified in the build record; the custody law is cited in comments),
# but no dated rule artifact - identifier + date - stands in the
# service's record as a document this writer loads or names, and a
# settled payment instrument or a warrant is not a rule artifact (the
# same determination the landed cure entry for anchor seq 32 reached).
# The absence is named, not filled; a rule reference is never invented.

ZK_GOVERNING_RULE = 'ABSENT_NAMED'
ZK_GOVERNING_RULE_NOTE = ('No dated rule artifact is named in this '
                          "service's record as governing its entries. "
                          'The service describes itself in its README '
                          'and code comments; neither is a dated rule '
                          'artifact (identifier + date) that this writer '
                          'loads or names. The absence is named per '
                          'CURE-2, not filled.')
ZK_BACK_ABSENT = 'ABSENT_NO_REFERENT'

# --- CURE-2 landing (2026-12-18) ---------------------------------------
# The dated rule artifact now stands beside this writer:
# RULE__ARTIFACT__ANCHOR__WRITER__01.md (identifier
# ANCHOR__WRITER__RULE__01, dated 2026-12-18). The writer loads it at
# import and verifies its SHA-256 against the pin below. Verified: new
# entries name the artifact in governing_rule, superseding the
# ABSENT_NAMED form above for entries from the adoption entry forward
# (standing entries keep the form they were written under). Absent: the
# ABSENT_NAMED form stands. Present but not matching the pin: the
# writer fails closed at import and appends nothing - it does not
# write under a rule it cannot verify.
ZK_RULE_ARTIFACT_ID = 'ANCHOR__WRITER__RULE__01'
ZK_RULE_ARTIFACT_SHA256 = ('626b4959a9f953dbe728a7c1c0ac73f8a42f3e9d5'
                           'f4b18c8505e77c8144070a9')
ZK_RULE_ARTIFACT_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    'RULE__ARTIFACT__ANCHOR__WRITER__01.md')
if os.path.exists(ZK_RULE_ARTIFACT_PATH):
    with open(ZK_RULE_ARTIFACT_PATH, 'rb') as _zk_f:
        _zk_digest = hashlib.sha256(_zk_f.read()).hexdigest()
    if _zk_digest != ZK_RULE_ARTIFACT_SHA256:
        raise RuntimeError(
            'CURE-2 rule artifact digest mismatch: writer fails closed')
    ZK_GOVERNING_RULE = ZK_RULE_ARTIFACT_ID
    ZK_GOVERNING_RULE_NOTE = (
        'Dated rule artifact ANCHOR__WRITER__RULE__01 (2026-12-18) '
        'governs this entry. The writer loads the artifact from its '
        'own record and verifies its SHA-256 against its pin before '
        'naming it, per CURE-2.')
ZK_NOT_INDETERMINATE = 'NOT_INDETERMINATE'


def _zk_back_reference(payment):
    """The backing act an issuance refers back to, from its payment
    standing: the rail settlement entry a presented crossing binds, or
    the settled fee payment a fee-only issuance binds, or the absent
    marker when the issuance stands on no backing act."""
    ref = (payment or {}).get('ref')
    if ref:
        basis = payment.get('basis') or {}
        return {'rail': ref.get('rail'), 'pair_id': ref.get('pair_id'),
                'settlement_entry_hash': basis.get('settlement_entry_hash')}
    fee_leg = (payment or {}).get('fee_leg')
    if isinstance(fee_leg, dict):
        return {'fee_payment': {'rail': fee_leg.get('rail'),
                                'ref': fee_leg.get('ref'),
                                'kind': fee_leg.get('kind')}}
    return ZK_BACK_ABSENT


def _zk_refusal_reopening(failed_predicate):
    """The reopening condition for a refusal, composed from the
    refusal's own failed predicate."""
    return ('Reopens when the refused request is re-presented with the '
            'failed predicate cured - the determination that failed '
            'was: %r - and the re-presentation verifies against the '
            'issuance chain as it then stands.' % (failed_predicate,))


# --- W-5 refusal record (2026-12-08) --------------------------------------
# The issuance chain records issuances only, so until this landing a
# refused issuance left no receipted record on the live surface: prevention
# was demonstrable by replay, but the refusal itself was preserved only in
# the response returned at the time (and, for the seq-32 race, in the
# barrier fixture trace). Every refusal now appends exactly one entry to
# this companion chain BEFORE the refusal response returns, under the same
# lock that guards issuance, so the entry's issuance_head is the head the
# determination was actually made against. The refusal response carries
# refusal_receipt {seq, hash} citing the entry. This chain begins at the
# landing; earlier refusals are not backfilled (see the module docstring).

REFUSAL_GENESIS_NOTE = ('This refusal chain begins at its landing on 2026-12-08. '
                        'Refusals before the landing were not receipted and are NOT '
                        'backfilled; the historical record stands as it was (the live '
                        'seq-32 refusal\u2019s record remains the barrier fixture trace).')

GAP_ATTRIBUTION = ('gap located by external examination \u2014 David Sheehan (MethodOS), '
                   'by his question of 2026-12-08 on anchor entry 32 (where the second '
                   'request appended nothing, where is its refusal receipt preserved)')


def _read_refusals():
    return _read_jsonl(REFUSALS)


def replay_refusals():
    entries = _read_refusals()
    torn = _TORN_TAILS.get(REFUSALS)
    prev = 'GENESIS'
    for e in entries:
        if e.get('prev') != prev:
            return {'verdict': 'NON_MATCH', 'problem': f"prev link broken at refusal seq {e.get('seq')}", 'entries': len(entries), 'torn_tail': torn}
        if e.get('hash') != _entry_hash(e['seq'], e['prev'], e['payload']):
            return {'verdict': 'NON_MATCH', 'problem': f"hash mismatch at refusal seq {e.get('seq')}", 'entries': len(entries), 'torn_tail': torn}
        prev = e['hash']
    return {'verdict': 'MATCH', 'entries': len(entries), 'terminal_anchor': prev, 'torn_tail': torn}



_VALUE_BEARING_KEYS = ('value', 'key', 'seed', 'secret')


def _sanitize_refused_request(node):
    """Return a copy of a refused request with value-bearing fields
    replaced by their commitments (AC-13 cure generation, 2026-12-17).

    A refusal binds that a value was presented and rejected; it must
    never retain the value itself. The commitment is SHA-256 of the
    decoded bytes when the string is hex, else SHA-256 of the UTF-8
    string - exactly the check a verifier runs against the fork face.
    Digests and commitments already in a request are not value-bearing
    and pass through unchanged."""
    import copy
    if isinstance(node, dict):
        out = {}
        for k, v in node.items():
            if (k in _VALUE_BEARING_KEYS and isinstance(v, str)
                    and len(v) >= 32):
                try:
                    raw = bytes.fromhex(v)
                    commitment = hashlib.sha256(raw).hexdigest()
                    nbytes = len(raw)
                except ValueError:
                    commitment = hashlib.sha256(
                        v.encode('utf-8')).hexdigest()
                    nbytes = len(v.encode('utf-8'))
                out[k] = {'redacted': 'REJECTED_VALUE_WITHHELD',
                          'commitment': commitment,
                          'bytes': nbytes}
            else:
                out[k] = _sanitize_refused_request(v)
        return out
    if isinstance(node, list):
        return [_sanitize_refused_request(v) for v in node]
    return copy.deepcopy(node)


def _record_refusal(request, failed_predicate):
    """Append one refusal entry under the issuance lock and return it.
    The entry binds the request as presented, the exact failed predicate
    returned to the caller, and the issuance chain's head and count at the
    moment of the determination. Attribution for the gap this record
    covers is itself recorded, in the first entry's gap_attribution
    field (GAP_ATTRIBUTION)."""
    with LOCK:
        entries = _read_all()
        refusals = _read_refusals()
        prev = refusals[-1]['hash'] if refusals else 'GENESIS'
        seq = len(refusals) + 1
        payload = {'kind': 'REFUSAL',
                   'refused_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                   'request': _sanitize_refused_request(request),
                   'failed_predicate': failed_predicate,
                   'issuance_head': entries[-1]['hash'] if entries else 'GENESIS',
                   'issuance_entries': len(entries),
                   'back_reference': {
                       'issuance_head': (entries[-1]['hash']
                                         if entries else 'GENESIS'),
                       'issuance_entries': len(entries),
                       'relation': 'the issuance head this '
                                   'determination was made against'},
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition':
                       _zk_refusal_reopening(failed_predicate)}
        if seq == 1:
            payload['genesis_note'] = REFUSAL_GENESIS_NOTE
            payload['gap_attribution'] = GAP_ATTRIBUTION
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(REFUSALS, 'a') as f:
            f.write(json.dumps(rec) + '\n'); f.flush(); os.fsync(f.fileno())
        return rec


def _presented_payment_ref(payment_ref):
    ref = _normalize_ref(payment_ref)
    return ref if ref is not None else payment_ref


def _presented_fee_ref(fee_ref):
    ref = _normalize_fee_ref(fee_ref)
    return ref if ref is not None else fee_ref


def issue(digest, label='', payment_ref=None, fee_ref=None, resolve_fee=False,
          segment=None, fork=None):
    digest = (digest or '').strip().lower()
    if segment is not None:
        # W-7: normalize the presented segment face once, so the refusal
        # record, the face validation, and the anchored entry all bind
        # the same form.
        segment = dict(segment)
        if isinstance(segment.get('segment_id'), str):
            segment['segment_id'] = segment['segment_id'].strip()
        pc = segment.get('prev_close')
        if isinstance(pc, str) and pc != SEGMENT_GENESIS:
            segment['prev_close'] = pc.strip().lower()
        gr = segment.get('generation_ref')
        if isinstance(gr, str):
            segment['generation_ref'] = gr.strip().lower()
    if fork is not None:
        # W-8: normalize the presented fork face once, on the same
        # discipline as the segment face.
        fork = dict(fork)
        segs = fork.get('segments')
        if isinstance(segs, list):
            norm = []
            for s in segs:
                if isinstance(s, str):
                    norm.append({'segment_id': s.strip(), 'purpose': ''})
                elif isinstance(s, dict):
                    s = dict(s)
                    if isinstance(s.get('segment_id'), str):
                        s['segment_id'] = s['segment_id'].strip()
                    norm.append(s)
                else:
                    norm.append(s)
            fork['segments'] = norm
    request = {'digest': digest,
               'label': str(label)[:200],
               'payment_ref': _presented_payment_ref(payment_ref),
               'fee_ref': _presented_fee_ref(fee_ref),
               'resolve_fee': bool(resolve_fee),
               'segment': segment,
               'fork': fork}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        return _refuse({'ok': False, 'error': 'digest must be a 64-char lowercase hex sha256',
                        'failed_predicate': 'digest must be a 64-char lowercase hex sha256'})
    if digest == '0' * 64:
        return _refuse({'ok': False, 'error': 'null digest refused; no anchor issued',
                        'failed_predicate': 'DIGEST_IS_NULL - the all-zero digest denotes no content; issuance fails closed'})
    if segment is not None:
        # W-7: the segment face is checked before any payment gate - a
        # close that is not well-formed on its face is refused outright
        # and never reaches the chain malformed.
        failed = _segment_face_problem(segment)
        if failed:
            return _refuse({'ok': False, 'error': 'segment close is not well-formed; no anchor issued',
                            'failed_predicate': failed})
    if fork is not None:
        # W-8: the fork face is checked at the same door, before any
        # payment gate, on the same discipline.
        failed = _fork_face_problem(fork)
        if failed:
            return _refuse({'ok': False, 'error': 'fork is not well-formed; no anchor issued',
                            'failed_predicate': failed})
    payment = {'ref': None, 'standing': 'NONE'}
    fee_evidence = None
    resolution = None
    if not fee_ref and resolve_fee:
        # W-4: the payer says "paid" but presents no reference. The
        # service resolves the fee payment itself, at this moment only
        # (see resolve_fee_payment below); a refusal here writes nothing.
        fee_ref, resolution, failed = resolve_fee_payment()
        if failed:
            resp = {'ok': False, 'error': 'fee does not verify; no anchor issued',
                    'failed_predicate': failed}
            if resolution and resolution.get('candidates'):
                resp['candidates'] = resolution['candidates']
            return _refuse(resp)
        request['fee_ref'] = _presented_fee_ref(fee_ref)
    if fee_ref:
        fee_evidence, failed = verify_fee(fee_ref)
        if failed:
            return _refuse({'ok': False, 'error': 'fee does not verify; no anchor issued',
                            'failed_predicate': failed})
        if resolution is not None:
            fee_evidence['resolution'] = 'service_resolved_at_issue'
            fee_evidence['resolution_candidates'] = len(resolution['candidates'])
            fee_evidence['resolution_settled_examined'] = resolution['settled_examined']
        used = _fee_consumed(fee_evidence)
        if used is not None:
            return _refuse({'ok': False, 'error': 'fee does not verify; no anchor issued',
                            'failed_predicate': f'stripe payment {fee_evidence["ref"]} already backs anchor seq {used}'})
    if payment_ref:
        evidence, failed = verify_payment(payment_ref)
        if failed:
            return _refuse({'ok': False, 'error': 'payment does not verify; no anchor issued',
                            'failed_predicate': failed})
        ref = _normalize_ref(payment_ref)
        used = _consumed(ref)
        if used is not None:
            return _refuse({'ok': False, 'error': 'payment does not verify; no anchor issued',
                            'failed_predicate': f'crossing {ref["rail"]}:{ref["pair_id"]} already backs anchor seq {used}'})
        payment = {'ref': ref, 'standing': 'PAID', 'basis': evidence,
                   'fee_leg': fee_evidence if fee_evidence else FEE_LEG}
    elif fee_evidence:
        payment = {'ref': None, 'standing': 'PAID', 'basis': None,
                   'crossing_leg': 'NOT_PRESENTED', 'fee_leg': fee_evidence}
    with LOCK:
        entries = _read_all()
        # Commit-boundary recheck (2026-12-07, Zlomke clause 3): the
        # one-crossing-one-anchor determination re-runs here, inside the
        # append lock, against the entries this append extends - so the
        # determination stands at the commit boundary, not at the
        # validation snapshot taken before the lock.
        if fee_evidence:
            used = _fee_consumed(fee_evidence, entries)
            if used is not None:
                return _refuse({'ok': False, 'error': 'fee does not verify; no anchor issued',
                                'failed_predicate': f'stripe payment {fee_evidence["ref"]} already backs anchor seq {used} (commit-boundary recheck)'})
        if payment.get('ref'):
            used = _consumed(payment['ref'], entries)
            if used is not None:
                return _refuse({'ok': False, 'error': 'payment does not verify; no anchor issued',
                                'failed_predicate': f'crossing {payment["ref"]["rail"]}:{payment["ref"]["pair_id"]} already backs anchor seq {used} (commit-boundary recheck)'})
        if segment is not None:
            # W-7 commit-boundary recheck: prev_close continuity and
            # one-close-per-head are determined here, against the
            # entries this append extends - not at the presentation
            # snapshot taken before the lock.
            failed = _segment_close_problem(segment, digest, entries)
            if failed:
                return _refuse({'ok': False, 'error': 'segment close does not verify; no anchor issued',
                                'failed_predicate': failed})
            if segment.get('generation_ref'):
                # W-8 commit-boundary recheck: the generation reference
                # must name a standing fork that declared this segment.
                failed = _segment_generation_problem(segment, entries)
                if failed:
                    return _refuse({'ok': False, 'error': 'segment close does not verify; no anchor issued',
                                    'failed_predicate': failed})
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest, 'label': str(label)[:200],
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                   'payment': payment,
                   'back_reference': _zk_back_reference(payment),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE}
        if segment is not None:
            payload['kind'] = 'SEGMENT_CLOSE'
            payload['segment'] = {
                'segment_id': segment['segment_id'],
                'span_first': segment['span_first'],
                'span_last': segment['span_last'],
                'span_count': segment['span_last'] - segment['span_first'] + 1,
                'prev_close': segment['prev_close'],
                'purpose': str(segment.get('purpose', ''))[:200]}
            if segment.get('generation_ref'):
                # W-8: a fork-generated close carries its generation
                # reference on its face, and its back_reference names
                # the fork entry - the generating act is the backing
                # act this close refers back to.
                payload['segment']['generation_ref'] = segment['generation_ref']
                payload['back_reference'] = segment['generation_ref']
        if fork is not None:
            payload['kind'] = 'SEGMENT_FORK'
            payload['fork'] = {
                'segment_count': len(fork['segments']),
                'segments': [{'segment_id': s['segment_id'],
                              'purpose': str(s.get('purpose', ''))[:200]}
                             for s in fork['segments']]}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n'); f.flush(); os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec}


def lookup(digest):
    digest = (digest or '').strip().lower()
    hits = [e for e in _read_all() if e['payload'].get('digest') == digest]
    return hits


# --- W-7 segment closes (2026-12-10) --------------------------------------
# A segment close anchors the head of one segment of another chain -
# the ephemeral build form of the SDK Demo Library entry filed the same
# day (StegVerse-org/StegVerse-SDK #611), and the closing act of every
# BYOC build (#609). The presenting chain keeps its own receipts; this
# service anchors only the close: the segment head as the entry digest,
# with the segment face bound into the entry (segment_id, span,
# prev_close, purpose). Two disciplines bind the act:
#   Well-formedness at the door - the face must carry segment_id, an
#     integer span with 1 <= first <= last, and a prev_close that is
#     either the genesis marker or an anchor entry hash. A close
#     missing any of these is refused before any payment gate; it is
#     never anchored malformed.
#   Continuity at the commit boundary - inside the append lock, the
#     presented prev_close must name the anchor entry that closed the
#     same segment_id's previous segment (or the genesis marker when
#     none stands), and the same head may not be closed twice for the
#     same segment_id: a retry of an already-closed head is refused,
#     naming the closing seq, so one head carries exactly one close.
# Payment standing follows issuance exactly (a settled crossing or fee
# leg makes the close PAID; otherwise it stands NONE, named as such).
# Refusals return through the W-5 record, receipted before the response.

SEGMENT_GENESIS = 'GENESIS_SEGMENT'


def _segment_face_problem(segment):
    """None when the presented segment face is well-formed, else the
    exact failed predicate."""
    if not isinstance(segment, dict):
        return ('SEGMENT_FACE_MISSING - a segment close must present its face '
                '(segment_id, span_first, span_last, prev_close) as an object')
    sid = segment.get('segment_id')
    if not isinstance(sid, str) or not sid or len(sid) > 200:
        return ('SEGMENT_ID_MISSING - a segment close must name its segment_id '
                '(the chain and segment it closes), 1-200 chars')
    first, last = segment.get('span_first'), segment.get('span_last')
    if (not isinstance(first, int) or isinstance(first, bool)
            or not isinstance(last, int) or isinstance(last, bool)
            or first < 1 or last < first):
        return ('SEGMENT_SPAN_MALFORMED - a segment close must carry an integer '
                'span with 1 <= span_first <= span_last')
    prev = segment.get('prev_close')
    if prev != SEGMENT_GENESIS and not (
            isinstance(prev, str) and len(prev) == 64
            and all(c in '0123456789abcdef' for c in prev)):
        return ('SEGMENT_PREV_CLOSE_MALFORMED - prev_close must be GENESIS_SEGMENT '
                'for the first close of a segment_id, or the anchor entry hash '
                'that closed its previous segment')
    gr = segment.get('generation_ref')
    if gr is not None and not (
            isinstance(gr, str) and len(gr) == 64
            and all(c in '0123456789abcdef' for c in gr)):
        return ('SEGMENT_GENERATION_REF_MALFORMED - generation_ref, when '
                'presented, must be the 64-char lowercase hex hash of the '
                'SEGMENT_FORK entry that generated this segment')
    return None


def _segment_closes(entries, segment_id):
    out = []
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_CLOSE' and \
                (p.get('segment') or {}).get('segment_id') == segment_id:
            out.append(e)
    return out


def _segment_close_problem(segment, digest, entries):
    """Commit-boundary determination for a close, against the entries
    the append extends: one close per head, and prev_close continuity
    within the segment_id's own close sequence."""
    closes = _segment_closes(entries, segment['segment_id'])
    for e in closes:
        if e['payload'].get('digest') == digest:
            return (f"SEGMENT_CLOSE_ALREADY_ANCHORED - segment "
                    f"{segment['segment_id']} head already closed at anchor "
                    f"seq {e['seq']}; a retry does not close it twice")
    expected = closes[-1]['hash'] if closes else SEGMENT_GENESIS
    if segment['prev_close'] != expected:
        return (f"SEGMENT_CLOSE_PREV_MISMATCH - segment "
                f"{segment['segment_id']} prev_close must name {expected}, "
                f"presented {segment['prev_close']}")
    return None


def issue_segment_close(segment_id, segment_head, span_first, span_last,
                        prev_close, purpose='', payment_ref=None,
                        fee_ref=None, resolve_fee=False, generation_ref=None):
    """Anchor the close of one segment of another chain. segment_head
    is the segment chain's head hash; the close entry binds it as its
    digest with the segment face in the payload. generation_ref, when
    presented, names the SEGMENT_FORK entry that generated the segment
    (W-8). Returns exactly what issue() returns: {'ok': True,
    'receipt': entry} or a refusal carrying refusal_receipt."""
    segment = {'segment_id': segment_id, 'span_first': span_first,
               'span_last': span_last, 'prev_close': prev_close,
               'purpose': purpose}
    if generation_ref is not None:
        segment['generation_ref'] = generation_ref
    return issue(segment_head, label=(purpose or segment_id),
                 payment_ref=payment_ref, fee_ref=fee_ref,
                 resolve_fee=resolve_fee, segment=segment)


# --- W-8 fork-join (2026-12-16) -------------------------------------------
# The fork-join form, from the principal's statement of the shape the
# same morning: one anchored receipt that generates 2 or more segments
# from the same act, receipted activity on all segments, and a
# rejoining of those segments into one at the final receipt anchor.
# Entries 72-74 of this chain are the middle of that shape without its
# ends - sequential closes of one segment_id, each carrying
# back_reference ABSENT_NO_REFERENT, no generating anchor and no
# rejoin. W-8 adds the two ends on the existing issuance form:
#   SEGMENT_FORK - the generating anchor. Its face declares the whole
#     expectation: 2 or more distinct segment_ids, each with its
#     purpose. A fork of one segment is refused at the door - one
#     segment needs no fork. A segment not declared here cannot join
#     this fork later.
#   SEGMENT_CLOSE with segment.generation_ref - the fork's hash rides
#     on the close's face, determined at the commit boundary (the fork
#     stands and declared this segment_id), and the close's
#     back_reference names the fork entry.
#   SEGMENT_REJOIN - the final receipt anchor. Its digest is SHA-256
#     of the canonical form of exactly {"fork_ref", "closes"}, so the
#     rejoin recomputes from the closes alone. The rejoin names exactly
#     the declared segments' closes - each segment's latest close
#     under the fork - in the fork's declaration order: no more, no
#     fewer. A segment that never closes is named by the refusal; there
#     is no partial rejoin. One rejoin per fork.
# The fork's declaration is exact and the rejoin order is declaration
# order (the spec draft's defaults, ANCHOR__FORK_JOIN__SPEC__DRAFT
# section 6: exactness keeps the partition property, and declaration
# order preserves which segment was which). Refusals return through
# the W-5 record, receipted before the response, as every refusal here.

def _fork_face_problem(fork):
    """None when the presented fork face is well-formed, else the
    exact failed predicate."""
    if not isinstance(fork, dict):
        return ('FORK_FACE_MISSING - a fork must present its face '
                '(segments) as an object')
    segs = fork.get('segments')
    if not isinstance(segs, list) or len(segs) < 2:
        return ('FORK_SEGMENT_COUNT_LT_2 - a fork must declare 2 or more '
                'segments; one segment needs no fork')
    seen = set()
    for s in segs:
        if not isinstance(s, dict):
            return ('FORK_SEGMENT_ID_MISSING - each declared segment must '
                    'be an object naming its segment_id')
        sid = s.get('segment_id')
        if not isinstance(sid, str) or not sid or len(sid) > 200:
            return ('FORK_SEGMENT_ID_MISSING - each declared segment must '
                    'name its segment_id, 1-200 chars')
        if sid in seen:
            return (f'FORK_SEGMENT_DUPLICATE - segment_id {sid} is declared '
                    f'twice in one fork; the declaration must name distinct '
                    f'segments')
        seen.add(sid)
    return None


def _segment_generation_problem(segment, entries):
    """Commit-boundary determination for a fork-generated close: the
    generation_ref must name a standing SEGMENT_FORK entry, and that
    fork must have declared this segment_id."""
    ref = segment['generation_ref']
    fork_e = next((e for e in entries if e.get('hash') == ref), None)
    if fork_e is None or (fork_e.get('payload') or {}).get('kind') != 'SEGMENT_FORK':
        return ('SEGMENT_GENERATION_ABSENT - generation_ref names no '
                'standing SEGMENT_FORK entry on this chain')
    declared = [s.get('segment_id') for s in
                (fork_e['payload'].get('fork') or {}).get('segments', [])]
    if segment['segment_id'] not in declared:
        return (f"SEGMENT_NOT_DECLARED_BY_FORK - the fork at anchor seq "
                f"{fork_e['seq']} did not declare segment "
                f"{segment['segment_id']}; a segment not declared by the "
                f"fork cannot join it")
    return None


def issue_fork(digest, segments, label='', payment_ref=None,
               fee_ref=None, resolve_fee=False):
    """Anchor the generating receipt of one act that forks into 2 or
    more segments. segments is the declaration: a list of segment_id
    strings or {'segment_id', 'purpose'} objects, distinct, 2 or more.
    The returned receipt's hash is the generation reference every
    segment of this act carries from then on. Returns exactly what
    issue() returns."""
    fork = {'segments': segments}
    return issue(digest, label=label, payment_ref=payment_ref,
                 fee_ref=fee_ref, resolve_fee=resolve_fee, fork=fork)


def _fork_declared_closes(fork_entry, entries):
    """The closes a rejoin must name for this fork: for each declared
    segment_id, in declaration order, that segment's latest close
    carrying generation_ref equal to the fork's hash. A declared
    segment with no such close maps to None - it stands unclosed."""
    declared = [s.get('segment_id') for s in
                (fork_entry['payload'].get('fork') or {}).get('segments', [])]
    latest = {}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') != 'SEGMENT_CLOSE':
            continue
        seg = p.get('segment') or {}
        if seg.get('generation_ref') == fork_entry['hash']:
            latest[seg.get('segment_id')] = e
    return declared, [latest.get(sid) for sid in declared]


def _rejoin_problem(fork_ref, closes, entries):
    """Commit-boundary determination for a rejoin, against the entries
    the append extends. Predicates per the fork-join spec section 2.3,
    plus REJOIN_CLOSES_MISMATCH for the final exact-equality check."""
    by_hash = {e.get('hash'): e for e in entries}
    fork_e = by_hash.get(fork_ref)
    if fork_e is None or (fork_e.get('payload') or {}).get('kind') != 'SEGMENT_FORK':
        return ('REJOIN_FORK_ABSENT - fork_ref names no standing '
                'SEGMENT_FORK entry on this chain')
    if (fork_e['payload'].get('fork') or {}).get('form') == 'governed':
        # W-9: a governed fork carries disposition commitments dealt
        # at key generation; a plain rejoin would leave them as
        # decoration. The governed rejoin is the only rejoin it admits.
        return ('REJOIN_GOVERNED_FORM - this fork carries disposition '
                'commitments dealt at key generation; a plain rejoin '
                'does not discharge it - the governed rejoin, its '
                'dispositions solved from its keys under its governor, '
                'is the only rejoin this fork admits')
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_REJOIN' and \
                (p.get('rejoin') or {}).get('fork_ref') == fork_ref:
            return (f'REJOIN_ALREADY_ANCHORED - this fork already stands '
                    f'rejoined at anchor seq {e["seq"]}; one rejoin per fork')
    declared, expected = _fork_declared_closes(fork_e, entries)
    for sid, e in zip(declared, expected):
        if e is None:
            return (f'REJOIN_SEGMENT_UNCLOSED - segment {sid}, declared '
                    f'by the fork at anchor seq {fork_e["seq"]}, stands '
                    f'unclosed; there is no partial rejoin')
    seen = set()
    for h in closes:
        if h in seen:
            return (f'REJOIN_CLOSE_DUPLICATE - close {h} is presented '
                    f'twice; each declared close is named exactly once')
        seen.add(h)
        e = by_hash.get(h)
        if e is None or (e.get('payload') or {}).get('kind') != 'SEGMENT_CLOSE':
            return (f'REJOIN_CLOSE_NOT_DECLARED - presented close {h} is '
                    f'not a segment close standing on this chain')
        seg = e['payload'].get('segment') or {}
        if seg.get('generation_ref') != fork_ref:
            return (f"REJOIN_GENERATION_MISMATCH - the close at anchor "
                    f"seq {e['seq']} carries generation_ref "
                    f"{seg.get('generation_ref')}, not this fork")
        if seg.get('segment_id') not in declared:
            return (f"REJOIN_CLOSE_NOT_DECLARED - segment "
                    f"{seg.get('segment_id')} was not declared by this fork")
    expected_hashes = [e['hash'] for e in expected]
    if list(closes) != expected_hashes:
        return ('REJOIN_CLOSES_MISMATCH - the rejoin must name exactly '
                'the declared segments\' closes, in the fork\'s '
                'declaration order')
    return None


def issue_rejoin(fork_ref, closes, label=''):
    """Anchor the rejoining of one fork's segments into one at the
    final receipt anchor. closes names each declared segment's close
    entry hash, in the fork's declaration order. The entry's digest is
    SHA-256 of the canonical form of exactly {"fork_ref", "closes"},
    recomputable from the closes alone. Returns {'ok': True,
    'receipt': entry} or a refusal carrying refusal_receipt, on the
    W-5 discipline."""
    fork_ref = (fork_ref or '').strip().lower()
    if isinstance(closes, (list, tuple)):
        closes = [c.strip().lower() if isinstance(c, str) else c
                  for c in closes]
    request = {'rejoin': {'fork_ref': fork_ref, 'closes': closes},
               'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    def _is_hash(v):
        return isinstance(v, str) and len(v) == 64 and \
            all(c in '0123456789abcdef' for c in v)
    if not _is_hash(fork_ref):
        return _refuse({'ok': False, 'error': 'fork_ref must be a 64-char lowercase hex sha256',
                        'failed_predicate': 'REJOIN_FORK_REF_MALFORMED - fork_ref must be the 64-char lowercase hex hash of a SEGMENT_FORK entry'})
    if not isinstance(closes, list) or not closes or \
            any(not _is_hash(c) for c in closes):
        return _refuse({'ok': False, 'error': 'closes must be a non-empty list of 64-char lowercase hex entry hashes',
                        'failed_predicate': 'REJOIN_CLOSES_MALFORMED - closes must be a non-empty list of 64-char lowercase hex entry hashes'})
    digest = hashlib.sha256(
        _canon({'fork_ref': fork_ref, 'closes': list(closes)})).hexdigest()
    with LOCK:
        entries = _read_all()
        failed = _rejoin_problem(fork_ref, closes, entries)
        if failed:
            return _refuse({'ok': False, 'error': 'rejoin does not verify; no anchor issued',
                            'failed_predicate': failed})
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest,
                   'label': str(label)[:200] or 'SEGMENT_REJOIN',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'SEGMENT_REJOIN',
                   'rejoin': {'fork_ref': fork_ref,
                              'closes': list(closes)}}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n'); f.flush(); os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec}


def verify_fork_join(entries=None):
    """Replay the fork-join structure over the chain: every generated
    close names a standing fork that declared it; every rejoin's
    digest recomputes from its named closes, and those closes are
    exactly the declared segments' latest closes under the fork, in
    declaration order, one rejoin per fork. Returns a verdict dict;
    the hash-chain verdict itself is replay()'s."""
    if entries is None:
        entries = _read_all()
    problems = []
    forks = {}
    rejoins = {}
    submissions = {}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_FORK':
            forks[e['hash']] = e
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_FORK' and \
                (p.get('fork') or {}).get('form') == GOVERNED_FORM:
            face = p['fork']
            labels = [s.get('disposition') for s in
                      (face.get('segments') or [])]
            if sorted(labels) != sorted(GOVERNED_DISPOSITIONS):
                problems.append(
                    f'seq {e["seq"]}: governed fork does not deal the '
                    f'complete disposition set exactly once')
            if face.get('budget') != _governor_budget(
                    face.get('segments') or []):
                problems.append(
                    f'seq {e["seq"]}: governed fork budget does not '
                    f'derive from its declared spans')
        if p.get('kind') == 'SEGMENT_CLOSE':
            seg = p.get('segment') or {}
            ref = seg.get('generation_ref')
            if ref:
                fe = forks.get(ref)
                if fe is None:
                    problems.append(
                        f'seq {e["seq"]}: generation_ref names no fork')
                else:
                    declared = [s.get('segment_id') for s in
                                (fe['payload'].get('fork') or {}).get('segments', [])]
                    if seg.get('segment_id') not in declared:
                        problems.append(
                            f'seq {e["seq"]}: segment not declared by its fork')
                if p.get('back_reference') != ref:
                    problems.append(
                        f'seq {e["seq"]}: back_reference does not name its fork')
        if p.get('kind') == 'SEGMENT_VALUE':
            sub = p.get('submission') or {}
            ref = sub.get('fork_ref')
            sid = sub.get('segment_id')
            nested_sub = 'child_terminal' in sub
            if nested_sub:
                want = hashlib.sha256(_canon(
                    {'fork_ref': ref, 'segment_id': sid,
                     'child_terminal': sub.get('child_terminal')}
                    )).hexdigest()
            else:
                want = hashlib.sha256(_canon(
                    {'fork_ref': ref, 'segment_id': sid,
                     'value': sub.get('value')})).hexdigest()
            if p.get('digest') != want:
                problems.append(
                    f'seq {e["seq"]}: submission digest mismatch')
            if not nested_sub:
                try:
                    commit = _commitment(sub.get('value') or '')
                except Exception:
                    commit = None
                if sub.get('commitment') != commit:
                    problems.append(
                        f'seq {e["seq"]}: submission commitment does '
                        f'not hash from its value')
            fe = forks.get(ref)
            if fe is None:
                problems.append(
                    f'seq {e["seq"]}: submission names no fork')
            else:
                face = fe['payload'].get('fork') or {}
                if face.get('form') != GOVERNED_FORM or \
                        (face.get('solving') or 'joint') != 'distributed':
                    problems.append(
                        f'seq {e["seq"]}: submission to a fork that '
                        f'does not solve distributed')
                if sid not in [s.get('segment_id') for s in
                               (face.get('segments') or [])]:
                    problems.append(
                        f'seq {e["seq"]}: submission names a segment '
                        f'its fork did not declare')
                if nested_sub:
                    asg = next((s for s in
                                (face.get('segments') or [])
                                if s.get('segment_id') == sid), None)
                    if asg is None or not asg.get('nested'):
                        problems.append(
                            f'seq {e["seq"]}: nested submission '
                            f'to a segment that is not nested')
                    elif sub.get('commitment') != asg.get('commitment'):
                        problems.append(
                            f'seq {e["seq"]}: nested submission '
                            f'commitment is not its segment\'s face '
                            f'commitment')
                    cte = next((x for x in entries
                                if x['hash'] == sub.get(
                                    'child_terminal')), None)
                    if cte is None or \
                            (cte['payload'].get('rejoin') or {}).get(
                                'form') != GOVERNED_FORM:
                        problems.append(
                            f'seq {e["seq"]}: nested submission '
                            f'names no governed child terminal')
                    else:
                        crj = cte['payload']['rejoin']
                        if crj.get('fork_ref') != sub.get(
                                'child_fork_ref'):
                            problems.append(
                                f'seq {e["seq"]}: nested '
                                f'submission child fork does not '
                                f'match its child terminal')
                        cfe = forks.get(crj.get('fork_ref'))
                        if cfe is None or \
                                cfe['payload'].get('digest') != \
                                sub.get('commitment'):
                            problems.append(
                                f'seq {e["seq"]}: child fork '
                                f'manifest digest is not the '
                                f'segment\'s face commitment')
                if ref in rejoins:
                    problems.append(
                        f'seq {e["seq"]}: submission after its '
                        f'fork\'s terminal')
            key = (ref, sid)
            if key in submissions:
                problems.append(
                    f'seq {e["seq"]}: second submission for one '
                    f'segment of one fork')
            submissions[key] = e
        if p.get('kind') == 'SEGMENT_REJOIN':
            rj = p.get('rejoin') or {}
            ref = rj.get('fork_ref')
            if ref in rejoins:
                problems.append(f'seq {e["seq"]}: second rejoin for one fork')
            rejoins[ref] = e
            governed = rj.get('form') == GOVERNED_FORM
            if governed:
                want = _governed_terminal_digest(rj)
            else:
                want = hashlib.sha256(_canon(
                    {'fork_ref': ref, 'closes': rj.get('closes')})).hexdigest()
            if p.get('digest') != want:
                problems.append(f'seq {e["seq"]}: rejoin digest mismatch')
            fe = forks.get(ref)
            if fe is None:
                problems.append(f'seq {e["seq"]}: rejoin names no fork')
            else:
                fform = (fe['payload'].get('fork') or {}).get('form')
                if governed != (fform == GOVERNED_FORM):
                    problems.append(
                        f'seq {e["seq"]}: rejoin form does not match its fork')
                _, expected = _fork_declared_closes(fe, entries)
                if any(x is None for x in expected):
                    problems.append(
                        f'seq {e["seq"]}: rejoin over an unclosed segment')
                elif [x['hash'] for x in expected] != list(rj.get('closes') or []):
                    problems.append(
                        f'seq {e["seq"]}: rejoin closes are not exactly the '
                        f'declared closes in declaration order')
                if governed and fform == GOVERNED_FORM:
                    problems.extend(
                        _governed_terminal_problems(e, fe, entries))
    compositions = {}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'PACKAGE_COMPOSITION':
            ref = (p.get('composition') or {}).get('fork_ref')
            if ref in compositions:
                problems.append(
                    f'seq {e["seq"]}: second composition for one '
                    f'fork')
            compositions[ref] = e
            problems.extend(_composition_problems(e, entries))
    return {'verdict': 'NON_MATCH' if problems else 'MATCH',
            'forks': len(forks), 'rejoins': len(rejoins),
            'compositions': len(compositions),
            'problems': problems, 'entries': len(entries)}


# --- W-9 governed rejoin (2026-12-17) --------------------------------
# The governed form of the fork-join, assembled from parts already on
# this chain's record (SPEC__GOVERNED__REJOIN__01 in
# fixture-governed-rejoin): the Transition Table's complete
# disposition set dealt across six segments at key generation (the
# W-8 fork, extended), keyed interiors at SHA-512 (the keyed-segment
# runs at entries 87-96), the counted-work accounting those runs
# used, exhaustion derived from the manifest at the attempt, and the
# FAIL_CLOSED segment as governor of the solving's budgeted energy -
# the seat EOS holds over the Build Lanes, at segment scale. The
# fork face carries the intent in the clear (disposition labels, the
# carrier, the commitments); the values and the package stay under
# the keys until the solving spends them. A key's dissipation is the
# computation of the solution that reaches its assigned disposition;
# all six are calculated in one joint solving on the governor's
# meter, and the attempt dissipates all six keys whatever its
# outcome. Every solving terminates in exactly one governed
# SEGMENT_REJOIN entry: the set recovered (its disposition is the
# carrier's, which characterizes the rejoin), DENY (a determination
# on presented values), or FAIL_CLOSED at exhaustion (the control
# boundary, and the fork's final anchor). A plain W-8 rejoin of a
# governed fork is refused in _rejoin_problem (REJOIN_GOVERNED_FORM).

import hmac
import secrets

GOVERNED_DISPOSITIONS = ['NOT_ALLOW', 'ALLOW', 'NOT_DENY', 'DENY',
                         'NONCE', 'FAIL_CLOSED']
GOVERNOR_DISPOSITION = 'FAIL_CLOSED'
GOVERNED_FORM = 'governed'
# The bound on the counted work any single governed act can be made
# to perform: a manifest declaring a span beyond it is outside the
# form, and a close carrying a span beyond it terminates its
# solving FAIL_CLOSED at the bound rather than being computed.
GOVERNED_SPAN_MAX = 100000
# W-12: the form bound on nesting depth for governed manifests -
# a segment may itself be a governed fork, recursively, to this
# many levels (SPEC__NESTED__GOVERNED__FORK__01 section 6).
GOVERNED_NESTING_MAX = 32


def _disposition_value(key_bytes, act_digest, segment_id, disposition,
                       depth):
    """The value a key reaches at the given depth, and the counted
    work of reaching it: one HMAC-SHA-512 over the seed, then
    SHA-512 iterations - depth operations in total, with no
    shortcut; the value exists only by performing them."""
    x = hmac.new(key_bytes,
                 _canon({'act': act_digest, 'segment_id': segment_id,
                         'disposition': disposition}),
                 hashlib.sha512).digest()
    ops = 1
    while ops < depth:
        x = hashlib.sha512(x + segment_id.encode()).digest()
        ops += 1
    return x.hex(), ops


def _commitment(value_hex):
    """A disposition value presented at the chain's resolution."""
    return hashlib.sha256(bytes.fromhex(value_hex)).hexdigest()


def _governor_budget(assignments):
    """The governor's budget, derived at generation from the
    manifest's declared spans: the sum of the five non-governor
    depths (declared_span + 1; the +1 is the key's hash creation).
    The budget is used exactly at the moment all five solve."""
    return sum(a['declared_span'] + 1 for a in assignments
               if a['disposition'] != GOVERNOR_DISPOSITION)


def _governed_fork_face_problem(manifest, _depth=0):
    """None when the presented manifest is well-formed for a
    governed fork, else the exact failed predicate."""
    if _depth > GOVERNED_NESTING_MAX:
        return ('GOVERNED_NESTING_TOO_DEEP - a governed manifest '
                f'nests past the form bound of {GOVERNED_NESTING_MAX} '
                'levels')
    if not isinstance(manifest, dict):
        return ('GOVERNED_MANIFEST_MISSING - a governed fork is '
                'issued from a manifest object')
    if manifest.get('resolution') != 'SHA-512':
        return ('GOVERNED_RESOLUTION_UNSUPPORTED - the governed form '
                'specifies SHA-512 segment interiors')
    segs = manifest.get('segments')
    if not isinstance(segs, list) or len(segs) != 6:
        return ('GOVERNED_SEGMENT_COUNT_NOT_6 - the governed form '
                'deals the complete disposition space across exactly '
                '6 segments')
    labels = []
    seen = set()
    for s in segs:
        if not isinstance(s, dict):
            return ('GOVERNED_SEGMENT_MALFORMED - each declared '
                    'segment must be an object naming segment_id, '
                    'disposition, and declared_span')
        sid = s.get('segment_id')
        if not isinstance(sid, str) or not sid or len(sid) > 200:
            return ('GOVERNED_SEGMENT_ID_MISSING - each declared '
                    'segment must name its segment_id, 1-200 chars')
        if sid in seen:
            return (f'GOVERNED_SEGMENT_DUPLICATE - segment_id {sid} '
                    f'is declared twice in one manifest')
        seen.add(sid)
        if s.get('disposition') not in GOVERNED_DISPOSITIONS:
            return (f"GOVERNED_DISPOSITION_UNKNOWN - segment {sid} "
                    f"carries {s.get('disposition')!r}, not a member "
                    f"of the complete disposition set")
        labels.append(s['disposition'])
        span = s.get('declared_span')
        if not isinstance(span, int) or isinstance(span, bool) or \
                span < 1 or span > GOVERNED_SPAN_MAX:
            return (f'GOVERNED_SPAN_MALFORMED - segment {sid} '
                    f'declared_span must be a positive integer no '
                    f'greater than {GOVERNED_SPAN_MAX}')
        if 'nested' in s:
            # W-12: a segment that is itself a governed fork. The
            # child manifest must be well-formed under this same
            # check, recursively; the carrier and the governor are
            # never nested; and the segment's declared span must be
            # the child's full work minus one (the span identity,
            # SPEC__NESTED__GOVERNED__FORK__01 section 2).
            child = s['nested']
            if not isinstance(child, dict):
                return (f'GOVERNED_NESTED_MANIFEST_MALFORMED - '
                        f'segment {sid} nests a value that is not a '
                        f'governed manifest object')
            sub = _governed_fork_face_problem(child, _depth + 1)
            if sub:
                return (f'GOVERNED_NESTED_MANIFEST_MALFORMED - '
                        f'segment {sid} nests a manifest that is not '
                        f'well-formed: {sub}')
            if sid == manifest.get('carrier'):
                return (f'GOVERNED_NESTED_CARRIER - segment {sid} '
                        f'is the carrier; the carrier\'s value '
                        f'unseals the package and is never a nested '
                        f'fork in this form')
            if s['disposition'] == GOVERNOR_DISPOSITION:
                return (f'GOVERNED_NESTED_GOVERNOR - segment {sid} '
                        f'is the FAIL_CLOSED governor; the governor '
                        f'meters its own level and its solving is '
                        f'never delegated to a child fork')
            full = sum(cs['declared_span'] + 1
                       for cs in child['segments'])
            if span != full - 1:
                return (f'GOVERNED_NESTED_SPAN_MISMATCH - segment '
                        f'{sid} declares span {span}, but its child '
                        f'manifest\'s full work is {full}, so the '
                        f'span identity requires {full - 1}')
        if 'compose' in s:
            # W-13: package composition across levels is opt-in
            # per nested segment, declared on the face at issuance
            # (SPEC__PACKAGE__COMPOSITION__01 section 1). Only a
            # nested segment can declare it - a flat segment has
            # no child and no child package - and the declaration
            # is a marker, not a configuration.
            if s['compose'] is not True:
                return (f'GOVERNED_COMPOSE_MALFORMED - segment '
                        f'{sid} compose, when present, must be '
                        f'true; composition is declared on the '
                        f'face, not configured')
            if 'nested' not in s:
                return (f'GOVERNED_COMPOSE_NOT_NESTED - segment '
                        f'{sid} declares package composition but '
                        f'carries no child fork; composition is '
                        f'across levels and only a nested segment '
                        f'(W-12) can declare it')
    if sorted(labels) != sorted(GOVERNED_DISPOSITIONS):
        return ('GOVERNED_SET_INCOMPLETE - the six segments must '
                'carry exactly the complete disposition set, each '
                'member once')
    if manifest.get('carrier') not in seen:
        return ('GOVERNED_CARRIER_UNDECLARED - the carrier must name '
                'one of the declared segments')
    if manifest.get('solving') not in (None, 'joint', 'distributed'):
        return ('GOVERNED_SOLVING_FORM_UNKNOWN - solving, when '
                'named, must be joint or distributed')
    return None


def _is_hash(v):
    return isinstance(v, str) and len(v) == 64 and \
        all(c in '0123456789abcdef' for c in v)


def issue_governed_fork(manifest, label='', package_digest=None):
    """Anchor the generating receipt of a governed fork: six
    segments dealt the complete disposition set at key generation,
    one ephemeral key per segment, generated here and returned to
    the caller once - the chain carries key_ids and commitments
    only, never key material. The entry's digest is SHA-256 of the
    canonical manifest: the act digest the disposition values bind.
    A segment declared nested (W-12) has no key: its face
    assignment derives from its child manifest, and it is absent
    from the returned keys.
    Returns {'ok': True, 'receipt': entry, 'keys': {segment_id: hex}}
    or a refusal carrying refusal_receipt, on the W-5 discipline."""
    request = {'governed_fork': {'manifest': manifest,
                                 'package_digest': package_digest},
               'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    failed = _governed_fork_face_problem(manifest)
    if failed:
        return _refuse({'ok': False,
                        'error': 'governed fork is not well-formed; '
                                 'no anchor issued',
                        'failed_predicate': failed})
    if package_digest is not None and not _is_hash(package_digest):
        return _refuse({'ok': False,
                        'error': 'package_digest must be a 64-char '
                                 'lowercase hex sha256',
                        'failed_predicate': 'GOVERNED_PACKAGE_DIGEST_'
                        'MALFORMED - package_digest, when presented, '
                        'must be the 64-char lowercase hex SHA-256 of '
                        'the carried package'})
    act_digest = hashlib.sha256(_canon(manifest)).hexdigest()
    keys = {}
    assignments = []
    for s in manifest['segments']:
        if 'nested' in s:
            assignments.append(_nested_face_assignment(s))
            continue
        key = secrets.token_bytes(32)
        keys[s['segment_id']] = key.hex()
        depth = s['declared_span'] + 1
        value, _ = _disposition_value(key, act_digest, s['segment_id'],
                                      s['disposition'], depth)
        assignments.append({
            'segment_id': s['segment_id'],
            'disposition': s['disposition'],
            'declared_span': s['declared_span'],
            'depth': depth,
            'key_id': hashlib.sha256(key).hexdigest()[:16],
            'commitment': _commitment(value)})
    governor = next(a['segment_id'] for a in assignments
                    if a['disposition'] == GOVERNOR_DISPOSITION)
    fork_face = {'form': GOVERNED_FORM,
                 'segment_count': 6,
                 'segments': assignments,
                 'carrier': manifest['carrier'],
                 'solving': manifest.get('solving') or 'joint',
                 'issuance': 'issuer_generated',
                 'sole_instance': bool(manifest.get('sole_instance')),
                 'governor': governor,
                 'budget': _governor_budget(assignments),
                 'budget_rule': 'sum of the five non-governor depths '
                                '(declared_span + 1), derived from '
                                'the manifest at generation',
                 'manifest_digest': act_digest}
    if package_digest is not None:
        fork_face['package'] = {'segment_id': manifest['carrier'],
                                'digest': package_digest}
    with LOCK:
        entries = _read_all()
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': act_digest,
                   'label': str(label)[:200] or 'SEGMENT_FORK',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'SEGMENT_FORK',
                   'fork': fork_face}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec, 'keys': keys}


def _governed_terminal_digest(rj):
    """The terminal entry's digest, recomputable from the record
    alone, per its outcome: the recovered values, the presented
    values' digests, or the exhaustion spend against the budget."""
    if rj.get('disposition') == GOVERNOR_DISPOSITION and \
            'spend' in rj:
        body = {'fork_ref': rj['fork_ref'], 'closes': rj['closes'],
                'spend': rj['spend'], 'budget': rj['budget']}
    elif 'dispositions' in rj:
        body = {'fork_ref': rj['fork_ref'], 'closes': rj['closes'],
                'dispositions': [d['value'] for d in rj['dispositions']]}
    else:
        body = {'fork_ref': rj['fork_ref'], 'closes': rj['closes'],
                'presented': rj['presented']}
    if 'submissions' in rj:
        body['submissions'] = rj['submissions']
    return hashlib.sha256(_canon(body)).hexdigest()


def issue_governed_rejoin(fork_ref, keys, package_digest=None,
                          label=''):
    """Attempt the governed rejoin of one fork: the simultaneous
    solving of all six dispositions from their keys, metered by the
    FAIL_CLOSED governor's budget. The solving begins only when all
    six keys are presented; a lesser presentation is refused and
    dissipates nothing. A solving terminates in exactly one
    governed SEGMENT_REJOIN entry - the set recovered (disposition:
    the carrier's), DENY, or FAIL_CLOSED at exhaustion - carrying
    the joint dissipation record. Returns {'ok': True, 'receipt':
    entry, 'disposition': ...} for a solving, or a refusal carrying
    refusal_receipt for a presentation that never reaches one."""
    fork_ref = (fork_ref or '').strip().lower()
    presented_ids = {}
    if isinstance(keys, dict):
        for sid, k in keys.items():
            try:
                kb = bytes.fromhex(k)
                presented_ids[sid] = (hashlib.sha256(kb).hexdigest()[:16]
                                      if len(kb) == 32 else 'MALFORMED')
            except Exception:
                presented_ids[sid] = 'MALFORMED'
    request = {'governed_rejoin': {'fork_ref': fork_ref,
                                   'presented_key_ids': presented_ids,
                                   'package_digest': package_digest},
               'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    if not _is_hash(fork_ref):
        return _refuse({'ok': False,
                        'error': 'fork_ref must be a 64-char lowercase '
                                 'hex sha256',
                        'failed_predicate': 'GOVERNED_REJOIN_FORK_REF_'
                        'MALFORMED - fork_ref must be the 64-char '
                        'lowercase hex hash of a governed SEGMENT_FORK '
                        'entry'})
    with LOCK:
        entries = _read_all()
        by_hash = {e.get('hash'): e for e in entries}
        fork_e = by_hash.get(fork_ref)
        if fork_e is None or \
                (fork_e.get('payload') or {}).get('kind') != 'SEGMENT_FORK':
            return _refuse({'ok': False,
                            'error': 'governed rejoin names no fork; '
                                     'no anchor issued',
                            'failed_predicate': 'GOVERNED_REJOIN_FORK_'
                            'ABSENT - fork_ref names no standing '
                            'SEGMENT_FORK entry on this chain'})
        face = fork_e['payload'].get('fork') or {}
        if face.get('form') != GOVERNED_FORM:
            return _refuse({'ok': False,
                            'error': 'this fork is not a governed '
                                     'fork; no anchor issued',
                            'failed_predicate': 'GOVERNED_REJOIN_NOT_'
                            'GOVERNED - the fork at anchor seq '
                            f"{fork_e['seq']} carries no disposition "
                            f'commitments; its rejoin is the plain '
                            f'W-8 rejoin'})
        if (face.get('solving') or 'joint') == 'distributed':
            return _refuse({'ok': False,
                            'error': 'this fork solves in the '
                                     'distributed form; no anchor '
                                     'issued',
                            'failed_predicate': 'REJOIN_SOLVING_FORM_'
                            'DISTRIBUTED - the fork at anchor seq '
                            f"{fork_e['seq']} declares the distributed "
                            f'solving form; its values arrive as '
                            f'segment submissions and terminate '
                            f'through issue_distributed_terminal'})
        for e in entries:
            p = e.get('payload') or {}
            if p.get('kind') == 'SEGMENT_REJOIN' and \
                    (p.get('rejoin') or {}).get('form') == GOVERNED_FORM \
                    and (p.get('rejoin') or {}).get('fork_ref') == fork_ref:
                return _refuse({'ok': False,
                                'error': 'this fork already stands '
                                         'terminated; no anchor issued',
                                'failed_predicate': 'GOVERNED_REJOIN_'
                                'TERMINAL_STANDS - this fork\'s solving '
                                f"already terminated at anchor seq "
                                f"{e['seq']} with disposition "
                                f"{(p.get('rejoin') or {}).get('disposition')}; "
                                f'the attempt dissipated its keys and '
                                f'there is no second attempt'})
        assignments = face['segments']
        declared = [a['segment_id'] for a in assignments]
        nested_ids = [a['segment_id'] for a in assignments
                      if a.get('nested')]
        flat_declared = [sid for sid in declared
                         if sid not in nested_ids]
        if isinstance(keys, dict) and \
                any(sid in keys for sid in nested_ids):
            bad = [sid for sid in nested_ids if sid in keys]
            return _refuse({'ok': False,
                            'error': 'a key was presented for a '
                                     'nested segment, which has '
                                     'none; no anchor issued',
                            'failed_predicate': 'GOVERNED_NESTED_'
                            'KEY_PRESENTED - segment(s) '
                            f"{', '.join(bad)} are nested forks "
                            f'(W-12); they solve from their child '
                            f'terminals on the record and take no '
                            f'key'})
        if not isinstance(keys, dict) or \
                any(sid not in keys for sid in flat_declared) or \
                any(presented_ids.get(sid) in (None, 'MALFORMED')
                    for sid in flat_declared):
            missing = [sid for sid in flat_declared
                       if presented_ids.get(sid) in (None, 'MALFORMED')]
            return _refuse({'ok': False,
                            'error': 'the solving begins only when '
                                     'all flat segment keys are '
                                     'presented; no anchor issued',
                            'failed_predicate': 'GOVERNED_KEYS_'
                            'INCOMPLETE - the solving begins only '
                            'when all flat segment keys are '
                            'presented (nested segments solve from '
                            'their child terminals); segment keys '
                            f"missing or malformed: "
                            f"{', '.join(missing)}; nothing was "
                            f'dissipated and the fork stands '
                            f'unterminated'})
        _, closes = _fork_declared_closes(fork_e, entries)
        close_by_sid = {}
        for sid, e in zip(declared, closes):
            if e is None:
                return _refuse({'ok': False,
                                'error': 'governed rejoin over an '
                                         'unclosed segment; no anchor '
                                         'issued',
                                'failed_predicate': 'REJOIN_SEGMENT_'
                                f'UNCLOSED - segment {sid}, declared '
                                f"by the fork at anchor seq "
                                f"{fork_e['seq']}, stands unclosed; "
                                f'there is no partial rejoin'})
            close_by_sid[sid] = e
        act_digest = fork_e['payload']['digest']
        gov_sid = face['governor']
        budget = face['budget']
        required = {sid: close_by_sid[sid]['payload']['segment']
                    ['span_count'] + 1 for sid in declared}
        # The solving: one joint computation on the governor's
        # meter, in declaration order (the meter is joint; the
        # order fixes only which segment is named unsolved at
        # exhaustion, so an examiner replays the same name).
        spent = 0
        spend = {}
        values = {}
        unsolved = None
        nested_bad = []
        for a in assignments:
            sid = a['segment_id']
            if sid == gov_sid:
                continue
            req = required[sid]
            if unsolved is not None:
                spend[sid] = {'required': req, 'spent': 0,
                              'state': 'not_reached'}
                continue
            if spent + req > budget:
                part = budget - spent
                spend[sid] = {'required': req, 'spent': part,
                              'state': 'incomplete_at_exhaustion'}
                spent += part
                unsolved = sid
                continue
            if a.get('nested'):
                # W-12: the segment solves from the record - its
                # child fork's terminal is its presented value. The
                # meter has already admitted the segment within
                # budget; exhaustion at or before it needs no child.
                cfe, cte = _find_child_terminal(entries,
                                                a['commitment'])
                if cfe == 'AMBIGUOUS':
                    return _refuse({'ok': False,
                                    'error': 'two terminated child '
                                             'forks carry this '
                                             'segment\'s manifest '
                                             'digest; no anchor '
                                             'issued',
                                    'failed_predicate': 'GOVERNED_'
                                    'NESTED_CHILD_AMBIGUOUS - '
                                    f'segment {sid} names a child '
                                    f'manifest under which two '
                                    f'terminated forks stand; the '
                                    f'joint solving does not choose '
                                    f'between them - the distributed '
                                    f'form, whose submission names '
                                    f'its child, has no such '
                                    f'ambiguity; nothing was '
                                    f'dissipated'})
                if cte is None:
                    return _refuse({'ok': False,
                                    'error': 'the child fork of a '
                                             'nested segment stands '
                                             'unterminated; no anchor '
                                             'issued',
                                    'failed_predicate': 'GOVERNED_'
                                    'NESTED_CHILD_UNTERMINATED - '
                                    f'segment {sid} is a nested fork '
                                    f'whose child stands unterminated '
                                    f'on the record; the solving does '
                                    f'not begin and nothing was '
                                    f'dissipated'})
                values[sid] = cte['payload']['digest']
                if (cte['payload'].get('rejoin') or {}).get(
                        'disposition') != a['disposition'] or \
                        _child_terminal_work(cte) != req:
                    nested_bad.append(sid)
                spent += req
                spend[sid] = {'required': req, 'spent': req,
                              'state': 'solved',
                              'child_terminal': cte['hash']}
                continue
            v, ops = _disposition_value(
                bytes.fromhex(keys[sid]), act_digest, sid,
                a['disposition'], req)
            values[sid] = v
            spent += ops
            spend[sid] = {'required': req, 'spent': ops,
                          'state': 'solved'}
        dissipation = {
            'event': 'simultaneous_solving',
            'key_ids': [a['key_id'] for a in assignments],
            'dissipated': True}
        closes_hashes = [close_by_sid[sid]['hash'] for sid in declared]
        package_face = face.get('package')
        if unsolved is not None:
            rj = {'fork_ref': fork_ref, 'closes': closes_hashes,
                  'form': GOVERNED_FORM,
                  'disposition': GOVERNOR_DISPOSITION,
                  'governor': gov_sid, 'budget': budget,
                  'required_total': sum(required[s] for s in declared
                                        if s != gov_sid),
                  'spend': spend, 'unsolved_segment': unsolved,
                  'dissipation': dissipation}
            if package_face:
                rj['package'] = {'segment_id': face['carrier'],
                                 'recovered': False}
            digest = _governed_terminal_digest(rj)
            disposition = GOVERNOR_DISPOSITION
        elif required[gov_sid] > GOVERNED_SPAN_MAX + 1:
            # The governor's own close carries a span beyond the
            # form's bound: the solving is not computed past the
            # bound and terminates at it, the boundary disposition
            # doing its work in its own segment.
            spend[gov_sid] = {'required': required[gov_sid],
                              'spent': 0,
                              'state': 'beyond_depth_bound',
                              'metered': False}
            rj = {'fork_ref': fork_ref, 'closes': closes_hashes,
                  'form': GOVERNED_FORM,
                  'disposition': GOVERNOR_DISPOSITION,
                  'governor': gov_sid, 'budget': budget,
                  'required_total': sum(required[s] for s in declared
                                        if s != gov_sid),
                  'spend': spend, 'unsolved_segment': gov_sid,
                  'dissipation': dissipation}
            if package_face:
                rj['package'] = {'segment_id': face['carrier'],
                                 'recovered': False}
            digest = _governed_terminal_digest(rj)
            disposition = GOVERNOR_DISPOSITION
        else:
            gv, gops = _disposition_value(
                bytes.fromhex(keys[gov_sid]), act_digest, gov_sid,
                GOVERNOR_DISPOSITION, required[gov_sid])
            values[gov_sid] = gv
            spend[gov_sid] = {'required': required[gov_sid],
                              'spent': gops, 'state': 'solved',
                              'metered': False}
            mismatched = [a['segment_id'] for a in assignments
                          if not a.get('nested')
                          and _commitment(values[a['segment_id']])
                          != a['commitment']]
            mismatched += [sid for sid in nested_bad
                           if sid not in mismatched]
            mismatched = [sid for sid in declared
                          if sid in mismatched]
            package_match = None
            if package_face:
                package_match = (package_digest
                                 == package_face['digest'])
            if mismatched or package_match is False:
                rj = {'fork_ref': fork_ref, 'closes': closes_hashes,
                      'form': GOVERNED_FORM, 'disposition': 'DENY',
                      'governor': gov_sid, 'budget': budget,
                      'spend': spend,
                      'presented': [_commitment(values[sid])
                                    for sid in declared],
                      'mismatched_segments': mismatched,
                      'dissipation': dissipation}
                if package_face:
                    rj['package'] = {'segment_id': face['carrier'],
                                     'recovered': False,
                                     'digest_match': package_match}
                digest = _governed_terminal_digest(rj)
                disposition = 'DENY'
            else:
                carrier_disp = next(
                    a['disposition'] for a in assignments
                    if a['segment_id'] == face['carrier'])
                rj = {'fork_ref': fork_ref, 'closes': closes_hashes,
                      'form': GOVERNED_FORM,
                      'disposition': carrier_disp,
                      'governor': gov_sid, 'budget': budget,
                      'spend': spend,
                      'dispositions': [
                          {'segment_id': a['segment_id'],
                           'disposition': a['disposition'],
                           'value': values[a['segment_id']]}
                          for a in assignments],
                      'dissipation': dissipation}
                if package_face:
                    rj['package'] = {'segment_id': face['carrier'],
                                     'digest': package_face['digest'],
                                     'recovered': True}
                digest = _governed_terminal_digest(rj)
                disposition = carrier_disp
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest,
                   'label': str(label)[:200] or 'SEGMENT_REJOIN',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'SEGMENT_REJOIN',
                   'rejoin': rj}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec, 'disposition': disposition,
                'rejoin': rj}


def _governed_terminal_problems(entry, fork_entry, entries):
    """Verification of one governed terminal entry against its
    fork's face and closes, recomputable from the record without
    the keys: the joint dissipation record, the recovered set
    against the commitments, the DENY's presented digests, and the
    exhaustion meter replayed to the same unsolved segment."""
    problems = []
    p = entry.get('payload') or {}
    rj = p.get('rejoin') or {}
    face = fork_entry['payload'].get('fork') or {}
    assignments = face.get('segments') or []
    by_sid = {a['segment_id']: a for a in assignments}
    diss = rj.get('dissipation') or {}
    if diss.get('dissipated') is not True or \
            diss.get('key_ids') != [a['key_id'] for a in assignments]:
        problems.append(
            f'seq {entry["seq"]}: governed terminal carries no joint '
            f'dissipation record for its fork\'s keys')
    if rj.get('solving') == 'distributed':
        standing = {}
        for x in entries:
            xp = x.get('payload') or {}
            if xp.get('kind') == 'SEGMENT_VALUE' and \
                    (xp.get('submission') or {}).get('fork_ref') == \
                    rj.get('fork_ref'):
                standing[(xp['submission']).get('segment_id')] = x
        recorded = rj.get('submissions') or []
        expected = [standing[a['segment_id']]['hash']
                    for a in assignments
                    if a['segment_id'] in standing]
        if recorded != expected:
            problems.append(
                f'seq {entry["seq"]}: terminal submissions are not '
                f'exactly the standing submissions in declaration '
                f'order')
        if 'dispositions' in rj or \
                (rj.get('disposition') not in (None, GOVERNOR_DISPOSITION)):
            if len(standing) != len(assignments):
                problems.append(
                    f'seq {entry["seq"]}: non-exhaustion terminal '
                    f'over an incomplete submission set')
        if 'dispositions' in rj:
            for d in rj['dispositions']:
                sx = standing.get(d['segment_id'])
                sub = (sx['payload'].get('submission') or {}) \
                    if sx is not None else {}
                if 'child_terminal' in sub:
                    cte = next((x for x in entries
                                if x['hash'] == sub['child_terminal']),
                               None)
                    if cte is None or \
                            cte['payload'].get('digest') != d['value']:
                        problems.append(
                            f'seq {entry["seq"]}: recovered value '
                            f'is not the digest of the child '
                            f'terminal its submission names for '
                            f"segment {d['segment_id']}")
                elif sx is None or sub.get('value') != d['value']:
                    problems.append(
                        f'seq {entry["seq"]}: recovered value is '
                        f'not the submitted value for segment '
                        f"{d['segment_id']}")
    _, closes = _fork_declared_closes(fork_entry, entries)
    close_by_sid = {}
    for a, c in zip(assignments, closes):
        if c is not None:
            close_by_sid[a['segment_id']] = c
    disp = rj.get('disposition')
    if disp == GOVERNOR_DISPOSITION and 'spend' in rj:
        budget = face.get('budget')
        if rj.get('budget') != budget:
            problems.append(
                f'seq {entry["seq"]}: FAIL_CLOSED budget does not '
                f'match its fork face')
        spent = 0
        unsolved = None
        for a in assignments:
            sid = a['segment_id']
            if sid == face.get('governor'):
                continue
            req = close_by_sid[sid]['payload']['segment'][
                'span_count'] + 1
            rec = (rj.get('spend') or {}).get(sid) or {}
            if unsolved is not None:
                if rec.get('spent') != 0:
                    problems.append(
                        f'seq {entry["seq"]}: spend recorded past '
                        f'the exhaustion point for segment {sid}')
                continue
            if spent + req <= budget:
                if rec.get('spent') != req or \
                        rec.get('state') != 'solved':
                    problems.append(
                        f'seq {entry["seq"]}: spend does not replay '
                        f'for segment {sid}')
                elif a.get('nested'):
                    cfe, cte = _find_child_terminal(
                        entries, a['commitment'])
                    if cfe == 'AMBIGUOUS' or cte is None:
                        problems.append(
                            f'seq {entry["seq"]}: nested segment '
                            f'{sid} recorded solved but no single '
                            f'child terminal stands under its '
                            f'manifest commitment')
                    elif _child_terminal_work(cte) != req:
                        problems.append(
                            f'seq {entry["seq"]}: child terminal '
                            f'work does not equal the required '
                            f'work for nested segment {sid}')
                spent += req
            else:
                if rec.get('spent') != budget - spent:
                    problems.append(
                        f'seq {entry["seq"]}: exhaustion spend does '
                        f'not replay for segment {sid}')
                unsolved = sid
        if unsolved is None:
            gov_sid = face.get('governor')
            grec = (rj.get('spend') or {}).get(gov_sid) or {}
            greq = close_by_sid[gov_sid]['payload']['segment'][
                'span_count'] + 1 if gov_sid in close_by_sid else 0
            if not (rj.get('unsolved_segment') == gov_sid and
                    grec.get('state') == 'beyond_depth_bound' and
                    greq > GOVERNED_SPAN_MAX + 1):
                problems.append(
                    f'seq {entry["seq"]}: FAIL_CLOSED recorded but '
                    f'the meter replays to completion')
        elif rj.get('unsolved_segment') != unsolved:
            problems.append(
                f'seq {entry["seq"]}: unsolved segment does not '
                f'replay')
    elif 'dispositions' in rj:
        carrier = face.get('carrier')
        if disp != by_sid.get(carrier, {}).get('disposition'):
            problems.append(
                f'seq {entry["seq"]}: rejoin disposition is not its '
                f'carrier\'s')
        seen = {}
        for d in rj['dispositions']:
            seen[d['segment_id']] = d
            a = by_sid.get(d['segment_id'])
            if a is None or d.get('disposition') != a['disposition']:
                problems.append(
                    f'seq {entry["seq"]}: disposition assignment '
                    f'does not match its fork face')
            elif a.get('nested'):
                cfe, cte = _child_terminal_by_digest(
                    entries, a['commitment'], d['value'])
                if cfe is None:
                    problems.append(
                        f'seq {entry["seq"]}: nested value names '
                        f'no child terminal under its manifest '
                        f'commitment for segment '
                        f"{d['segment_id']}")
                elif (cte['payload'].get('rejoin') or {}).get(
                        'disposition') != a['disposition']:
                    problems.append(
                        f'seq {entry["seq"]}: child terminal '
                        f'disposition is not the declared '
                        f'disposition for nested segment '
                        f"{d['segment_id']}")
                else:
                    creq = close_by_sid[d['segment_id']]['payload'][
                        'segment']['span_count'] + 1 \
                        if d['segment_id'] in close_by_sid else None
                    if _child_terminal_work(cte) != creq:
                        problems.append(
                            f'seq {entry["seq"]}: child terminal '
                            f'work does not equal the required '
                            f'work from its close for nested '
                            f"segment {d['segment_id']}")
            elif _commitment(d['value']) != a['commitment']:
                problems.append(
                    f'seq {entry["seq"]}: disposition value does '
                    f'not hash to its commitment')
        if set(seen) != set(by_sid):
            problems.append(
                f'seq {entry["seq"]}: recovered set is not the '
                f'complete set')
    else:
        presented = rj.get('presented') or []
        commits = [a['commitment'] for a in assignments]
        if len(presented) != len(commits):
            problems.append(
                f'seq {entry["seq"]}: DENY presents the wrong number '
                f'of values')
        else:
            all_match = True
            for a, pres in zip(assignments, presented):
                if a.get('nested'):
                    cfe, cte = _find_child_terminal(
                        entries, a['commitment'])
                    creq = close_by_sid[a['segment_id']]['payload'][
                        'segment']['span_count'] + 1 \
                        if a['segment_id'] in close_by_sid else None
                    if cfe == 'AMBIGUOUS' or cte is None or \
                            _commitment(cte['payload']['digest']) \
                            != pres or \
                            (cte['payload'].get('rejoin') or {}).get(
                                'disposition') != a['disposition'] or \
                            _child_terminal_work(cte) != creq:
                        all_match = False
                elif pres != a['commitment']:
                    all_match = False
            if all_match and \
                    (rj.get('package') or {}).get('digest_match') \
                    is not False:
                problems.append(
                    f'seq {entry["seq"]}: DENY recorded but nothing '
                    f'presented mismatches')
    return problems


# --- W-10 distributed solving (2026-12-17) ---------------------------
# The distributed form of the governed rejoin (SPEC__DISTRIBUTED__
# SOLVING__01 in fixture-distributed-solving): the cure for the one
# co-location the joint form leaves - issue_governed_rejoin takes
# all six keys in one call, so at the solving the keys stand
# together on one endpoint. Here no key is ever presented anywhere.
# Each segment's value is computed inside its own custody and
# submitted on its own receipt (SEGMENT_VALUE); the terminal act
# reads only the record - the fork face's commitments, the closes,
# the submissions - exactly as verification does, because the
# checker never needed custody in the first place. A submission is
# final for its segment: the key was spent producing the value, and
# a second submission is refused. The meter replays over the closes
# in declaration order whatever the arrival order, so FAIL_CLOSED
# at exhaustion is determined by the closes and may be receipted as
# soon as it is determined, naming the segments never submitted;
# success and DENY wait on the complete submission set. Terminal
# entries are the governed SEGMENT_REJOIN with solving:
# 'distributed' and the submission hashes carried in the digest.


def _fork_submissions(entries, fork_ref):
    """The standing submissions of one fork: {segment_id: entry}."""
    out = {}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_VALUE':
            sub = p.get('submission') or {}
            if sub.get('fork_ref') == fork_ref:
                out[sub.get('segment_id')] = e
    return out


def _governed_terminal_entry(entries, fork_ref):
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_REJOIN' and \
                (p.get('rejoin') or {}).get('form') == GOVERNED_FORM \
                and (p.get('rejoin') or {}).get('fork_ref') == fork_ref:
            return e
    return None


def submit_segment_value(fork_ref, segment_id, value_hex,
                         package_digest=None, label=''):
    """Receipt one segment's solved value, computed in the
    segment's own custody from its key at the depth its close
    declares (span_count + 1). The key is never presented; the
    value crosses, and it is public from this receipt on, its key
    spent. The carrier's submission also presents the digest of the
    package it unsealed in its custody. Returns {'ok': True,
    'receipt': entry} or a refusal carrying refusal_receipt."""
    fork_ref = (fork_ref or '').strip().lower()
    value_hex = (value_hex or '').strip().lower()
    request = {'segment_value': {'fork_ref': fork_ref,
                                 'segment_id': segment_id,
                                 'value': value_hex,
                                 'package_digest': package_digest},
               'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    if not _is_hash(fork_ref):
        return _refuse({'ok': False,
                        'error': 'fork_ref must be a 64-char lowercase '
                                 'hex sha256',
                        'failed_predicate': 'SUBMISSION_FORK_REF_'
                        'MALFORMED - fork_ref must be the 64-char '
                        'lowercase hex hash of a governed SEGMENT_FORK '
                        'entry'})
    if len(value_hex) != 128 or \
            any(c not in '0123456789abcdef' for c in value_hex):
        return _refuse({'ok': False,
                        'error': 'value must be the 128-char '
                                 'lowercase hex of a SHA-512 output',
                        'failed_predicate': 'SUBMISSION_VALUE_'
                        'MALFORMED - a disposition value is a SHA-512 '
                        'output, 128 lowercase hex chars'})
    with LOCK:
        entries = _read_all()
        by_hash = {e.get('hash'): e for e in entries}
        fork_e = by_hash.get(fork_ref)
        if fork_e is None or \
                (fork_e.get('payload') or {}).get('kind') != 'SEGMENT_FORK':
            return _refuse({'ok': False,
                            'error': 'submission names no fork; no '
                                     'anchor issued',
                            'failed_predicate': 'SUBMISSION_FORK_'
                            'ABSENT - fork_ref names no standing '
                            'SEGMENT_FORK entry on this chain'})
        face = fork_e['payload'].get('fork') or {}
        if face.get('form') != GOVERNED_FORM or \
                (face.get('solving') or 'joint') != 'distributed':
            return _refuse({'ok': False,
                            'error': 'this fork does not solve in '
                                     'the distributed form; no anchor '
                                     'issued',
                            'failed_predicate': 'SUBMISSION_SOLVING_'
                            'FORM - the fork at anchor seq '
                            f"{fork_e['seq']} does not declare the "
                            f'distributed solving form; its values '
                            f'are not received as submissions'})
        term = _governed_terminal_entry(entries, fork_ref)
        if term is not None:
            return _refuse({'ok': False,
                            'error': 'this fork already stands '
                                     'terminated; no anchor issued',
                            'failed_predicate': 'SUBMISSION_TERMINAL_'
                            'STANDS - this fork\'s solving already '
                            f"terminated at anchor seq {term['seq']}; "
                            f'no submission is received after the '
                            f'terminal'})
        assignments = face['segments']
        declared = [a['segment_id'] for a in assignments]
        if segment_id not in declared:
            return _refuse({'ok': False,
                            'error': 'submission names a segment '
                                     'the fork did not declare; no '
                                     'anchor issued',
                            'failed_predicate': 'SUBMISSION_SEGMENT_'
                            f'UNDECLARED - segment {segment_id} is '
                            f'not declared by the fork at anchor seq '
                            f"{fork_e['seq']}"})
        _asg = next(a for a in assignments
                    if a['segment_id'] == segment_id)
        if _asg.get('nested'):
            return _refuse({'ok': False,
                            'error': 'this segment is a nested '
                                     'fork; a flat value cannot '
                                     'satisfy it; no anchor issued',
                            'failed_predicate': 'SUBMISSION_'
                            'SEGMENT_NESTED - segment '
                            f'{segment_id} is a nested fork (W-12); '
                            f'its value is its child fork\'s '
                            f'terminal, received through '
                            f'submit_nested_segment_value, not as a '
                            f'flat value'})
        subs = _fork_submissions(entries, fork_ref)
        if segment_id in subs:
            return _refuse({'ok': False,
                            'error': 'this segment already stands '
                                     'submitted; no anchor issued',
                            'failed_predicate': 'SUBMISSION_SEGMENT_'
                            'ALREADY_SUBMITTED - segment '
                            f"{segment_id} already stands submitted "
                            f"at anchor seq "
                            f"{subs[segment_id]['seq']}; a "
                            f'submission is final, its key spent '
                            f'producing the value'})
        _, closes = _fork_declared_closes(fork_e, entries)
        close_by_sid = dict(zip(declared, closes))
        if close_by_sid.get(segment_id) is None:
            return _refuse({'ok': False,
                            'error': 'submission for an unclosed '
                                     'segment; no anchor issued',
                            'failed_predicate': 'SUBMISSION_SEGMENT_'
                            f'UNCLOSED - segment {segment_id} stands '
                            f'unclosed; a value\'s depth is declared '
                            f'by its close, so no value can be '
                            f'received for it yet'})
        package_face = face.get('package')
        is_carrier = segment_id == face.get('carrier')
        if package_face and is_carrier:
            if not _is_hash(package_digest or ''):
                return _refuse({'ok': False,
                                'error': 'the carrier\'s submission '
                                         'must present the package '
                                         'digest; no anchor issued',
                                'failed_predicate': 'SUBMISSION_'
                                'PACKAGE_DIGEST_MISSING - the carrier '
                                'segment carries the package; its '
                                'submission must present the SHA-256 '
                                'of the package unsealed in its '
                                'custody'})
        elif package_digest is not None:
            return _refuse({'ok': False,
                            'error': 'only the carrier presents a '
                                     'package digest; no anchor '
                                     'issued',
                            'failed_predicate': 'SUBMISSION_PACKAGE_'
                            'UNEXPECTED - only the carrier segment '
                            'carries the package; a package digest '
                            'from another segment is not received'})
        submission = {'fork_ref': fork_ref, 'segment_id': segment_id,
                      'value': value_hex,
                      'commitment': _commitment(value_hex)}
        if package_face and is_carrier:
            submission['package_digest'] = package_digest
        digest = hashlib.sha256(_canon(
            {'fork_ref': fork_ref, 'segment_id': segment_id,
             'value': value_hex})).hexdigest()
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest,
                   'label': str(label)[:200] or 'SEGMENT_VALUE',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'SEGMENT_VALUE',
                   'submission': submission}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec}


def issue_distributed_terminal(fork_ref, label=''):
    """Terminate a distributed solving from the record alone: no
    key and no value is presented to this act. The governor's meter
    replays over the closes in declaration order; if the closes
    determine exhaustion, the terminal is FAIL_CLOSED, receipted
    with the submissions standing and the segments never submitted
    named. Otherwise the complete submission set is required, and
    the terminal is the set recovered (disposition: the carrier's)
    or DENY on the presented values. Returns {'ok': True, 'receipt':
    entry, 'disposition': ...} or a refusal."""
    fork_ref = (fork_ref or '').strip().lower()
    request = {'distributed_terminal': {'fork_ref': fork_ref},
               'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    if not _is_hash(fork_ref):
        return _refuse({'ok': False,
                        'error': 'fork_ref must be a 64-char lowercase '
                                 'hex sha256',
                        'failed_predicate': 'DISTRIBUTED_FORK_REF_'
                        'MALFORMED - fork_ref must be the 64-char '
                        'lowercase hex hash of a governed SEGMENT_FORK '
                        'entry'})
    with LOCK:
        entries = _read_all()
        by_hash = {e.get('hash'): e for e in entries}
        fork_e = by_hash.get(fork_ref)
        if fork_e is None or \
                (fork_e.get('payload') or {}).get('kind') != 'SEGMENT_FORK':
            return _refuse({'ok': False,
                            'error': 'terminal names no fork; no '
                                     'anchor issued',
                            'failed_predicate': 'DISTRIBUTED_FORK_'
                            'ABSENT - fork_ref names no standing '
                            'SEGMENT_FORK entry on this chain'})
        face = fork_e['payload'].get('fork') or {}
        if face.get('form') != GOVERNED_FORM or \
                (face.get('solving') or 'joint') != 'distributed':
            return _refuse({'ok': False,
                            'error': 'this fork does not solve in '
                                     'the distributed form; no anchor '
                                     'issued',
                            'failed_predicate': 'DISTRIBUTED_SOLVING_'
                            'FORM - the fork at anchor seq '
                            f"{fork_e['seq']} does not declare the "
                            f'distributed solving form'})
        term = _governed_terminal_entry(entries, fork_ref)
        if term is not None:
            return _refuse({'ok': False,
                            'error': 'this fork already stands '
                                     'terminated; no anchor issued',
                            'failed_predicate': 'GOVERNED_REJOIN_'
                            'TERMINAL_STANDS - this fork\'s solving '
                            f"already terminated at anchor seq "
                            f"{term['seq']}"})
        assignments = face['segments']
        declared = [a['segment_id'] for a in assignments]
        _, closes = _fork_declared_closes(fork_e, entries)
        close_by_sid = {}
        for sid, e in zip(declared, closes):
            if e is None:
                return _refuse({'ok': False,
                                'error': 'terminal over an unclosed '
                                         'segment; no anchor issued',
                                'failed_predicate': 'DISTRIBUTED_'
                                f'SEGMENT_UNCLOSED - segment {sid}, '
                                f"declared by the fork at anchor seq "
                                f"{fork_e['seq']}, stands unclosed; "
                                f'the meter is computed from the '
                                f'closes, so no terminal can be '
                                f'reached'})
            close_by_sid[sid] = e
        subs = _fork_submissions(entries, fork_ref)
        gov_sid = face['governor']
        budget = face['budget']
        required = {sid: close_by_sid[sid]['payload']['segment']
                    ['span_count'] + 1 for sid in declared}
        sub_hashes = [subs[sid]['hash'] for sid in declared
                      if sid in subs]
        dissipation = {
            'event': 'simultaneous_solving',
            'key_ids': [a['key_id'] for a in assignments],
            'dissipated': True}
        closes_hashes = [close_by_sid[sid]['hash'] for sid in declared]
        package_face = face.get('package')
        spent = 0
        spend = {}
        unsolved = None
        for a in assignments:
            sid = a['segment_id']
            if sid == gov_sid:
                continue
            req = required[sid]
            if unsolved is not None:
                spend[sid] = {'required': req, 'spent': 0,
                              'state': 'not_reached',
                              'submitted': sid in subs}
                continue
            if spent + req <= budget:
                spent += req
                spend[sid] = {'required': req, 'spent': req,
                              'state': 'solved',
                              'submitted': sid in subs}
            else:
                spend[sid] = {'required': req,
                              'spent': budget - spent,
                              'state': 'incomplete_at_exhaustion',
                              'submitted': sid in subs}
                spent = budget
                unsolved = sid
        if unsolved is not None:
            rj = {'fork_ref': fork_ref, 'closes': closes_hashes,
                  'form': GOVERNED_FORM, 'solving': 'distributed',
                  'disposition': GOVERNOR_DISPOSITION,
                  'governor': gov_sid, 'budget': budget,
                  'required_total': sum(required[s] for s in declared
                                        if s != gov_sid),
                  'spend': spend, 'unsolved_segment': unsolved,
                  'submissions': sub_hashes,
                  'not_submitted': [sid for sid in declared
                                    if sid not in subs],
                  'dissipation': dissipation}
            if package_face:
                rj['package'] = {'segment_id': face['carrier'],
                                 'recovered': False}
            digest = _governed_terminal_digest(rj)
            disposition = GOVERNOR_DISPOSITION
        else:
            missing = [sid for sid in declared if sid not in subs]
            if missing:
                return _refuse({'ok': False,
                                'error': 'the solving is not '
                                         'complete; no anchor issued',
                                'failed_predicate': 'DISTRIBUTED_'
                                'SOLVING_INCOMPLETE - the closes do '
                                'not determine exhaustion, so the '
                                'terminal waits on the complete '
                                'submission set; segments not yet '
                                f"submitted: {', '.join(missing)}"})
            values = {}
            mismatched = []
            for a in assignments:
                sid = a['segment_id']
                sub = subs[sid]['payload']['submission']
                if a.get('nested'):
                    cte = by_hash.get(sub.get('child_terminal'))
                    if cte is None:
                        mismatched.append(sid)
                        values[sid] = ''
                        continue
                    values[sid] = cte['payload']['digest']
                    if (cte['payload'].get('rejoin') or {}).get(
                            'disposition') != a['disposition'] or \
                            _child_terminal_work(cte) != required[sid]:
                        mismatched.append(sid)
                else:
                    values[sid] = sub['value']
                    if _commitment(values[sid]) != a['commitment']:
                        mismatched.append(sid)
            spend[gov_sid] = {'required': required[gov_sid],
                              'spent': required[gov_sid],
                              'state': 'solved', 'metered': False,
                              'submitted': True}
            package_match = None
            if package_face:
                carrier_sub = subs[face['carrier']]['payload'][
                    'submission']
                package_match = (carrier_sub.get('package_digest')
                                 == package_face['digest'])
            if mismatched or package_match is False:
                rj = {'fork_ref': fork_ref, 'closes': closes_hashes,
                      'form': GOVERNED_FORM, 'solving': 'distributed',
                      'disposition': 'DENY',
                      'governor': gov_sid, 'budget': budget,
                      'spend': spend,
                      'presented': [_commitment(values[sid])
                                    for sid in declared],
                      'mismatched_segments': mismatched,
                      'submissions': sub_hashes,
                      'dissipation': dissipation}
                if package_face:
                    rj['package'] = {'segment_id': face['carrier'],
                                     'recovered': False,
                                     'digest_match': package_match}
                digest = _governed_terminal_digest(rj)
                disposition = 'DENY'
            else:
                carrier_disp = next(
                    a['disposition'] for a in assignments
                    if a['segment_id'] == face['carrier'])
                rj = {'fork_ref': fork_ref, 'closes': closes_hashes,
                      'form': GOVERNED_FORM, 'solving': 'distributed',
                      'disposition': carrier_disp,
                      'governor': gov_sid, 'budget': budget,
                      'spend': spend,
                      'dispositions': [
                          {'segment_id': a['segment_id'],
                           'disposition': a['disposition'],
                           'value': values[a['segment_id']]}
                          for a in assignments],
                      'submissions': sub_hashes,
                      'dissipation': dissipation}
                if package_face:
                    rj['package'] = {'segment_id': face['carrier'],
                                     'digest': package_face['digest'],
                                     'recovered': True}
                digest = _governed_terminal_digest(rj)
                disposition = carrier_disp
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest,
                   'label': str(label)[:200] or 'SEGMENT_REJOIN',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'SEGMENT_REJOIN',
                   'rejoin': rj}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec, 'disposition': disposition,
                'rejoin': rj}


# --- W-11 custody-generated issuance + refusals binding (2026-12-17) --
# The governed fork's remaining concentration was at its birth:
# issue_governed_fork generates all six keys in the issuing service
# and returns them, so the issuer momentarily holds every key of
# the fork. Under custody-generated issuance the issuer never
# touches key material at any point in the fork's life. Each
# custody generates its own segment's key locally and computes its
# contribution - key_id and commitment - from the manifest alone
# (the act digest is the manifest's canonical hash, computable
# anywhere); the issuer assembles the face from the six
# contributions and receipts it. The face records its issuance
# form; the two forms' faces are otherwise identical, and the
# solving forms compose with either.
#
# The same section binds the refusals chain to the main chain: a
# REFUSALS_ANCHOR entry carries the refusals chain's entry count
# and head hash at its moment. The refusals chain is append-only
# and hash-linked, so the anchor pins its prefix: any rewrite of
# the first n refusals breaks the anchor, checkable forever from
# the two records.


def custody_contribution(manifest, segment_id, key_bytes=None):
    """A custody's half of custody-generated issuance: generate
    (or accept) the segment's key, compute its contribution to the
    fork face, and return (contribution, key_hex). The key never
    leaves the caller; the contribution carries only the key_id
    and the commitment, both derivable from the manifest and the
    key. Raises ValueError on a malformed manifest or an
    undeclared segment - a local helper, not a chain act."""
    failed = _governed_fork_face_problem(manifest)
    if failed:
        raise ValueError(failed)
    decl = None
    for s in manifest['segments']:
        if s['segment_id'] == segment_id:
            decl = s
    if decl is None:
        raise ValueError(f'segment {segment_id} is not declared by '
                         f'the manifest')
    if 'nested' in decl:
        raise ValueError(f'segment {segment_id} is a nested fork '
                         f'(W-12); it has no key and takes no '
                         f'contribution - its face assignment '
                         f'derives from its child manifest')
    act_digest = hashlib.sha256(_canon(manifest)).hexdigest()
    key = key_bytes if key_bytes is not None else \
        secrets.token_bytes(32)
    value, _ = _disposition_value(key, act_digest, segment_id,
                                  decl['disposition'],
                                  decl['declared_span'] + 1)
    contribution = {
        'segment_id': segment_id,
        'key_id': hashlib.sha256(key).hexdigest()[:16],
        'commitment': _commitment(value)}
    return contribution, key.hex()


def issue_governed_fork_from_contributions(manifest, contributions,
                                           label='',
                                           package_digest=None):
    """Anchor the generating receipt of a governed fork whose keys
    were generated in their custodies: the issuer receives only
    the six contributions (segment_id, key_id, commitment) and
    assembles the same face issue_governed_fork writes, recording
    issuance: 'custody_generated'. No key material is presented to
    this act and none is returned. Returns {'ok': True, 'receipt':
    entry} or a refusal carrying refusal_receipt."""
    request = {'governed_fork_contributions': {
        'manifest': manifest, 'contributions': contributions,
        'package_digest': package_digest},
        'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    failed = _governed_fork_face_problem(manifest)
    if failed:
        return _refuse({'ok': False,
                        'error': 'governed fork is not well-formed; '
                                 'no anchor issued',
                        'failed_predicate': failed})
    if package_digest is not None and not _is_hash(package_digest):
        return _refuse({'ok': False,
                        'error': 'package_digest must be a 64-char '
                                 'lowercase hex sha256',
                        'failed_predicate': 'GOVERNED_PACKAGE_DIGEST_'
                        'MALFORMED - package_digest, when presented, '
                        'must be the 64-char lowercase hex SHA-256 of '
                        'the carried package'})
    declared = [s['segment_id'] for s in manifest['segments']]
    nested_ids = [s['segment_id'] for s in manifest['segments']
                  if 'nested' in s]
    flat_declared = [sid for sid in declared if sid not in nested_ids]
    if not isinstance(contributions, list) or \
            len(contributions) != len(flat_declared):
        return _refuse({'ok': False,
                        'error': 'the contributions must be a list '
                                 'with one contribution per flat '
                                 'declared segment (nested segments '
                                 'take none); no anchor issued',
                        'failed_predicate': 'GOVERNED_CONTRIBUTIONS_'
                        'MALFORMED - custody-generated issuance '
                        'takes exactly one contribution per flat '
                        'declared segment; a nested segment (W-12) '
                        'has no key and takes no contribution'})
    by_sid = {}
    for c in contributions:
        if not isinstance(c, dict) or \
                not isinstance(c.get('segment_id'), str):
            return _refuse({'ok': False,
                            'error': 'each contribution must name '
                                     'its segment; no anchor issued',
                            'failed_predicate': 'GOVERNED_'
                            'CONTRIBUTIONS_MALFORMED - each '
                            'contribution must be an object naming '
                            'segment_id, key_id, and commitment'})
        sid = c['segment_id']
        if sid not in declared:
            return _refuse({'ok': False,
                            'error': 'a contribution names a '
                                     'segment the manifest did not '
                                     'declare; no anchor issued',
                            'failed_predicate': 'GOVERNED_'
                            f'CONTRIBUTION_UNDECLARED - segment '
                            f'{sid} is not declared by the manifest'})
        if sid in nested_ids:
            return _refuse({'ok': False,
                            'error': 'a contribution names a '
                                     'nested segment, which has no '
                                     'key; no anchor issued',
                            'failed_predicate': 'GOVERNED_'
                            f'CONTRIBUTION_NESTED - segment {sid} '
                            f'is a nested fork (W-12); it has no key '
                            f'and takes no contribution'})
        if sid in by_sid:
            return _refuse({'ok': False,
                            'error': 'a segment contributed twice; '
                                     'no anchor issued',
                            'failed_predicate': 'GOVERNED_'
                            f'CONTRIBUTION_DUPLICATE - segment '
                            f'{sid} contributed twice'})
        kid = c.get('key_id')
        if not isinstance(kid, str) or len(kid) != 16 or \
                any(ch not in '0123456789abcdef' for ch in kid):
            return _refuse({'ok': False,
                            'error': 'a contribution key_id is '
                                     'malformed; no anchor issued',
                            'failed_predicate': 'GOVERNED_'
                            f'CONTRIBUTION_KEY_ID_MALFORMED - '
                            f'segment {sid} key_id must be 16 '
                            f'lowercase hex chars, the head of the '
                            f'SHA-256 of its key'})
        if not _is_hash(c.get('commitment')):
            return _refuse({'ok': False,
                            'error': 'a contribution commitment is '
                                     'malformed; no anchor issued',
                            'failed_predicate': 'GOVERNED_'
                            f'CONTRIBUTION_COMMITMENT_MALFORMED - '
                            f'segment {sid} commitment must be the '
                            f'64-char lowercase hex SHA-256 of its '
                            f'disposition value'})
        by_sid[sid] = c
    act_digest = hashlib.sha256(_canon(manifest)).hexdigest()
    assignments = []
    for s in manifest['segments']:
        if 'nested' in s:
            assignments.append(_nested_face_assignment(s))
            continue
        c = by_sid[s['segment_id']]
        assignments.append({
            'segment_id': s['segment_id'],
            'disposition': s['disposition'],
            'declared_span': s['declared_span'],
            'depth': s['declared_span'] + 1,
            'key_id': c['key_id'],
            'commitment': c['commitment']})
    governor = next(a['segment_id'] for a in assignments
                    if a['disposition'] == GOVERNOR_DISPOSITION)
    fork_face = {'form': GOVERNED_FORM,
                 'segment_count': 6,
                 'segments': assignments,
                 'carrier': manifest['carrier'],
                 'solving': manifest.get('solving') or 'joint',
                 'issuance': 'custody_generated',
                 'sole_instance': bool(manifest.get('sole_instance')),
                 'governor': governor,
                 'budget': _governor_budget(assignments),
                 'budget_rule': 'sum of the five non-governor depths '
                                '(declared_span + 1), derived from '
                                'the manifest at generation',
                 'manifest_digest': act_digest}
    if package_digest is not None:
        fork_face['package'] = {'segment_id': manifest['carrier'],
                                'digest': package_digest}
    with LOCK:
        entries = _read_all()
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': act_digest,
                   'label': str(label)[:200] or 'SEGMENT_FORK',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'SEGMENT_FORK',
                   'fork': fork_face}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec}


def issue_refusals_anchor(label=''):
    """Bind the refusals chain's standing state into the main
    chain: an entry carrying its entry count and head hash at this
    moment. Because the refusals chain is append-only and
    hash-linked, the anchor pins its prefix permanently."""
    with LOCK:
        refusals = _read_refusals()
        head = refusals[-1]['hash'] if refusals else 'GENESIS'
        body = {'refusals_entries': len(refusals),
                'refusals_head': head}
        digest = hashlib.sha256(_canon(body)).hexdigest()
        entries = _read_all()
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest,
                   'label': str(label)[:200] or 'REFUSALS_ANCHOR',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'REFUSALS_ANCHOR',
                   'refusals': body}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec, 'refusals': body}


def verify_refusals_anchors(entries=None):
    """Check every REFUSALS_ANCHOR against the refusals chain: the
    recorded head must be the hash of the refusals entry at the
    recorded count (the pinned prefix), and the recorded digest
    must recompute."""
    if entries is None:
        entries = _read_all()
    refusals = _read_refusals()
    problems = []
    anchors = 0
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') != 'REFUSALS_ANCHOR':
            continue
        anchors += 1
        body = p.get('refusals') or {}
        n = body.get('refusals_entries')
        want = hashlib.sha256(_canon(body)).hexdigest()
        if p.get('digest') != want:
            problems.append(
                f'seq {e["seq"]}: refusals anchor digest mismatch')
        if not isinstance(n, int) or n < 0 or n > len(refusals):
            problems.append(
                f'seq {e["seq"]}: refusals anchor names a count '
                f'the refusals chain does not reach')
        elif n == 0:
            if body.get('refusals_head') != 'GENESIS':
                problems.append(
                    f'seq {e["seq"]}: refusals anchor head mismatch '
                    f'at count 0')
        elif refusals[n - 1]['hash'] != body.get('refusals_head'):
            problems.append(
                f'seq {e["seq"]}: refusals anchor head does not '
                f'match the refusals entry at its count - the '
                f'refusals prefix it pinned has been rewritten')
    return {'verdict': 'NON_MATCH' if problems else 'MATCH',
            'anchors': anchors, 'problems': problems}


# --- W-12 nested governed forks (2026-12-17) ------------------------------
# The subroutine form (SPEC__NESTED__GOVERNED__FORK__01 in
# fixture-nested-forks): a segment of a governed fork may itself be
# a governed fork. The nested segment has no key; its face
# assignment derives from its child manifest alone - commitment is
# the child manifest's digest, key_id its head - so the parent's
# face binds the whole child manifest, and the child's declared
# spans cannot drift. The segment's declared span is the child's
# full work minus one (the span identity); its close declares the
# child's actual work minus one, read from the child terminal's
# spend record, so the parent's meter counts the subroutine's
# dissipation in the same units on the same meter. The segment's
# presented value is the child terminal entry's digest, and it
# matches when the child terminal's disposition equals the
# segment's declared disposition: the subroutine's return, in the
# only vocabulary the form has. A child that terminates FAIL_CLOSED
# presents FAIL_CLOSED to the parent's set - a disposition, not an
# error - and the parent terminates DENY naming the segment. The
# carrier and the governor are never nested. Verification is
# recomputation from the record, recursively: each level's proof
# is its own subtree of receipts.


def _nested_face_assignment(seg):
    """The fork-face assignment of a nested segment, derived from
    its child manifest alone: no key exists, so the commitment is
    the child manifest's digest and the key_id its head."""
    d = hashlib.sha256(_canon(seg['nested'])).hexdigest()
    out = {'segment_id': seg['segment_id'],
           'disposition': seg['disposition'],
           'declared_span': seg['declared_span'],
           'depth': seg['declared_span'] + 1,
           'key_id': d[:16],
           'commitment': d,
           'nested': True,
           'child_manifest_digest': d}
    if seg.get('compose') is True:
        # W-13: the segment declares package composition across
        # levels (SPEC__PACKAGE__COMPOSITION__01 section 1); the
        # declaration rides the face, as every declaration does.
        out['compose'] = True
    return out


def _child_terminal_work(term_entry):
    """The metered work a child fork's terminal records: the sum
    of its spend record's spent counts, the governor's included
    where it solved. For a recovered or denied child this is its
    full work; for an exhausted child, exactly its budget."""
    rj = (term_entry.get('payload') or {}).get('rejoin') or {}
    return sum(v.get('spent', 0)
               for v in (rj.get('spend') or {}).values())


def _find_child_terminal(entries, commitment):
    """Locate the child fork a nested segment names, by the child
    manifest digest its face commitment carries, together with its
    governed terminal. Returns (fork_entry, terminal_entry) with
    either possibly None, or ('AMBIGUOUS', None) when two
    terminated forks carry the same manifest digest."""
    forks = [e for e in entries
             if (e.get('payload') or {}).get('kind') == 'SEGMENT_FORK'
             and ((e['payload'].get('fork') or {}).get('form')
                  == GOVERNED_FORM)
             and e['payload'].get('digest') == commitment]
    if not forks:
        return None, None
    terms = []
    for f in forks:
        t = _governed_terminal_entry(entries, f['hash'])
        if t is not None:
            terms.append((f, t))
    if len(terms) > 1:
        return 'AMBIGUOUS', None
    if terms:
        return terms[0]
    return forks[0], None


def _child_terminal_by_digest(entries, commitment, term_digest):
    """Locate a child terminal by its own entry digest, under a
    parent segment's manifest commitment: (fork_entry,
    terminal_entry) or (None, None)."""
    by_hash = {e.get('hash'): e for e in entries}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_REJOIN' and \
                p.get('digest') == term_digest:
            fe = by_hash.get((p.get('rejoin') or {}).get('fork_ref'))
            if fe is not None and \
                    fe['payload'].get('digest') == commitment:
                return fe, e
    return None, None


def submit_nested_segment_value(fork_ref, segment_id, child_fork_ref,
                                label=''):
    """Receipt one nested segment's solved value in the
    distributed form: the value is the segment's child fork
    terminal, named here - no key and no computed value crosses,
    because the segment's solving was the child fork's whole life.
    The submission's commitment is the parent's face commitment
    for the segment (the child manifest's digest). Returns
    {'ok': True, 'receipt': entry} or a refusal carrying
    refusal_receipt."""
    fork_ref = (fork_ref or '').strip().lower()
    child_fork_ref = (child_fork_ref or '').strip().lower()
    request = {'nested_segment_value': {'fork_ref': fork_ref,
                                        'segment_id': segment_id,
                                        'child_fork_ref':
                                        child_fork_ref},
               'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'], 'hash': rec['hash']}
        return resp

    if not _is_hash(fork_ref) or not _is_hash(child_fork_ref):
        return _refuse({'ok': False,
                        'error': 'fork_ref and child_fork_ref must '
                                 'be 64-char lowercase hex sha256',
                        'failed_predicate': 'SUBMISSION_FORK_REF_'
                        'MALFORMED - fork_ref and child_fork_ref '
                        'must be the 64-char lowercase hex hashes of '
                        'SEGMENT_FORK entries'})
    with LOCK:
        entries = _read_all()
        by_hash = {e.get('hash'): e for e in entries}
        fork_e = by_hash.get(fork_ref)
        if fork_e is None or \
                (fork_e.get('payload') or {}).get('kind') != 'SEGMENT_FORK':
            return _refuse({'ok': False,
                            'error': 'submission names no fork; no '
                                     'anchor issued',
                            'failed_predicate': 'SUBMISSION_FORK_'
                            'ABSENT - fork_ref names no standing '
                            'SEGMENT_FORK entry on this chain'})
        face = fork_e['payload'].get('fork') or {}
        if face.get('form') != GOVERNED_FORM or \
                (face.get('solving') or 'joint') != 'distributed':
            return _refuse({'ok': False,
                            'error': 'this fork does not solve in '
                                     'the distributed form; no anchor '
                                     'issued',
                            'failed_predicate': 'SUBMISSION_SOLVING_'
                            'FORM - the fork at anchor seq '
                            f"{fork_e['seq']} does not declare the "
                            f'distributed solving form; its values '
                            f'are not received as submissions'})
        term = _governed_terminal_entry(entries, fork_ref)
        if term is not None:
            return _refuse({'ok': False,
                            'error': 'this fork already stands '
                                     'terminated; no anchor issued',
                            'failed_predicate': 'SUBMISSION_TERMINAL_'
                            'STANDS - this fork\'s solving already '
                            f"terminated at anchor seq {term['seq']}; "
                            f'no submission is received after the '
                            f'terminal'})
        assignments = face['segments']
        declared = [a['segment_id'] for a in assignments]
        if segment_id not in declared:
            return _refuse({'ok': False,
                            'error': 'submission names a segment '
                                     'the fork did not declare; no '
                                     'anchor issued',
                            'failed_predicate': 'SUBMISSION_SEGMENT_'
                            f'UNDECLARED - segment {segment_id} is '
                            f'not declared by the fork at anchor seq '
                            f"{fork_e['seq']}"})
        asg = next(a for a in assignments
                   if a['segment_id'] == segment_id)
        if not asg.get('nested'):
            return _refuse({'ok': False,
                            'error': 'this segment is not a nested '
                                     'fork; no anchor issued',
                            'failed_predicate': 'SUBMISSION_SEGMENT_'
                            'NOT_NESTED - segment '
                            f'{segment_id} is a flat segment; its '
                            f'value is received through '
                            f'submit_segment_value'})
        subs = _fork_submissions(entries, fork_ref)
        if segment_id in subs:
            return _refuse({'ok': False,
                            'error': 'this segment already stands '
                                     'submitted; no anchor issued',
                            'failed_predicate': 'SUBMISSION_SEGMENT_'
                            'ALREADY_SUBMITTED - segment '
                            f"{segment_id} already stands submitted "
                            f"at anchor seq "
                            f"{subs[segment_id]['seq']}; a "
                            f'submission is final'})
        _, closes = _fork_declared_closes(fork_e, entries)
        close_by_sid = dict(zip(declared, closes))
        if close_by_sid.get(segment_id) is None:
            return _refuse({'ok': False,
                            'error': 'submission for an unclosed '
                                     'segment; no anchor issued',
                            'failed_predicate': 'SUBMISSION_SEGMENT_'
                            f'UNCLOSED - segment {segment_id} stands '
                            f'unclosed; a value\'s depth is declared '
                            f'by its close, so no value can be '
                            f'received for it yet'})
        child_e = by_hash.get(child_fork_ref)
        if child_e is None or \
                (child_e.get('payload') or {}).get('kind') != \
                'SEGMENT_FORK' or \
                (child_e['payload'].get('fork') or {}).get(
                    'form') != GOVERNED_FORM or \
                child_e['payload'].get('digest') != asg['commitment']:
            return _refuse({'ok': False,
                            'error': 'the named child fork does not '
                                     'carry this segment\'s manifest '
                                     'commitment; no anchor issued',
                            'failed_predicate': 'SUBMISSION_CHILD_'
                            'MISMATCH - child_fork_ref must name a '
                            'governed SEGMENT_FORK whose manifest '
                            'digest equals the segment\'s face '
                            'commitment (the child manifest it '
                            'nested)'})
        cterm = _governed_terminal_entry(entries, child_fork_ref)
        if cterm is None:
            return _refuse({'ok': False,
                            'error': 'the child fork stands '
                                     'unterminated; no anchor issued',
                            'failed_predicate': 'SUBMISSION_CHILD_'
                            'UNTERMINATED - the child fork at '
                            f"anchor seq {child_e['seq']} has no "
                            f'governed terminal; a nested segment\'s '
                            f'value is its child\'s terminal, which '
                            f'does not stand yet'})
        submission = {'fork_ref': fork_ref, 'segment_id': segment_id,
                      'child_fork_ref': child_fork_ref,
                      'child_terminal': cterm['hash'],
                      'commitment': asg['commitment']}
        digest = hashlib.sha256(_canon(
            {'fork_ref': fork_ref, 'segment_id': segment_id,
             'child_terminal': cterm['hash']})).hexdigest()
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest,
                   'label': str(label)[:200] or 'SEGMENT_VALUE',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'SEGMENT_VALUE',
                   'submission': submission}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec}


# --- W-13 package composition across levels (2026-12-17) -------------------
# The later form SPEC__NESTED__GOVERNED__FORK__01 deferred
# (SPEC__PACKAGE__COMPOSITION__01 in fixture-package-composition):
# a nested segment may declare, on its parent's face at issuance,
# that its child fork's recovered package composes into the
# parent's. A child contributes exactly when its own terminal
# recovered its package - the standing package record of the
# existing forms, no other predicate - and each contribution is
# bound by the digests the parent's record recomputes: the child's
# own package digest from its terminal, and its effective digest,
# which is its composed package digest when a composition entry
# stands for the child, so depth composes in the same rule.
# Composition is a separate act after the parent's terminal
# (PACKAGE_COMPOSITION), as disposition and payload recovery are
# separate in every form: the terminal records the disposition;
# this act records the composed recovery, in declaration order,
# with no partial composition - a declared contribution absent at
# the recovery refuses the act and names the segment, and the
# parent terminal stands as recorded. The composed bytes are
# assembled in the recovering custody (framed concatenation,
# spec section 5) and never cross; the act presents only their
# digest, bound inside the entry's digested body.


def _composition_entry(entries, fork_ref):
    """The standing PACKAGE_COMPOSITION entry of one fork, or
    None: at most one stands per fork."""
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'PACKAGE_COMPOSITION' and \
                (p.get('composition') or {}).get('fork_ref') == \
                fork_ref:
            return e
    return None


def _package_recovered(rj):
    """The module's package-recovery predicate, as the governed
    forms record it: the terminal's package record carries
    recovered true, set exactly when the set recovered and the
    package digest presented at the solving matched the face."""
    return (rj.get('package') or {}).get('recovered') is True


def _effective_package_digest(entries, fork_e):
    """A fork's effective package digest: its composed package
    digest when a composition entry stands for it, else the
    package digest its terminal recovered; None when the fork
    recovered no package."""
    term = _governed_terminal_entry(entries, fork_e['hash'])
    if term is None:
        return None
    rj = (term['payload'] or {}).get('rejoin') or {}
    if not _package_recovered(rj):
        return None
    comp = _composition_entry(entries, fork_e['hash'])
    if comp is not None:
        return (comp['payload'].get('composition') or {}).get(
            'composed_package_digest')
    return (rj.get('package') or {}).get('digest')


def _composition_child_terminal(entries, fork_e, asg):
    """Resolve a compose segment's child terminal for the
    composition act: in the distributed form, the child terminal
    its standing submission names; in the joint form, the child
    located by the manifest digest its face commitment carries.
    Returns (child_fork_entry, child_terminal_entry) with either
    possibly None, or ('AMBIGUOUS', None)."""
    face = fork_e['payload'].get('fork') or {}
    if (face.get('solving') or 'joint') == 'distributed':
        subs = _fork_submissions(entries, fork_e['hash'])
        sub = (subs.get(asg['segment_id']) or {}).get(
            'payload', {}).get('submission') or {}
        cth = sub.get('child_terminal')
        if cth:
            by_hash = {e.get('hash'): e for e in entries}
            cte = by_hash.get(cth)
            if cte is not None:
                crj = (cte.get('payload') or {}).get('rejoin') or {}
                return by_hash.get(crj.get('fork_ref')), cte
    return _find_child_terminal(entries, asg['commitment'])


def issue_package_composition(fork_ref, composed_package_digest,
                              label=''):
    """Record the composed package recovery of one governed fork:
    its own flat package, recovered at its terminal, composed
    with the recovered packages of the child forks its
    compose-declared nested segments name, in declaration order.
    The caller presents the SHA-256 of the composed bytes,
    assembled in its custody under the spec's framing rule; the
    bytes never cross. The act reads the record and refuses - no
    partial composition, no entry - at the first failed
    predicate, naming it. Returns {'ok': True, 'receipt': entry,
    'composition': body} or a refusal carrying refusal_receipt."""
    fork_ref = (fork_ref or '').strip().lower()
    if isinstance(composed_package_digest, str):
        composed_package_digest = composed_package_digest.strip(
            ).lower()
    request = {'package_composition': {
        'fork_ref': fork_ref,
        'composed_package_digest': composed_package_digest},
        'label': str(label)[:200]}

    def _refuse(resp):
        rec = _record_refusal(request, resp.get('failed_predicate'))
        resp['refusal_receipt'] = {'seq': rec['seq'],
                                   'hash': rec['hash']}
        return resp

    if not _is_hash(fork_ref):
        return _refuse({'ok': False,
                        'error': 'fork_ref must be a 64-char '
                                 'lowercase hex sha256',
                        'failed_predicate': 'PACKAGE_COMPOSITION_'
                        'FORK_REF_MALFORMED - fork_ref must be the '
                        '64-char lowercase hex hash of a governed '
                        'SEGMENT_FORK entry'})
    with LOCK:
        entries = _read_all()
        by_hash = {e.get('hash'): e for e in entries}
        fork_e = by_hash.get(fork_ref)
        if fork_e is None or \
                (fork_e.get('payload') or {}).get('kind') != \
                'SEGMENT_FORK' or \
                ((fork_e['payload'].get('fork') or {}).get('form')
                 != GOVERNED_FORM):
            return _refuse({'ok': False,
                            'error': 'composition names no '
                                     'governed fork; no anchor '
                                     'issued',
                            'failed_predicate': 'PACKAGE_'
                            'COMPOSITION_FORK_ABSENT - fork_ref '
                            'names no standing governed SEGMENT_FORK '
                            'entry on this chain'})
        face = fork_e['payload'].get('fork') or {}
        assignments = face.get('segments') or []
        declared = [a for a in assignments if a.get('compose')]
        if not declared:
            return _refuse({'ok': False,
                            'error': 'this fork declares no '
                                     'package composition; no '
                                     'anchor issued',
                            'failed_predicate': 'PACKAGE_'
                            'COMPOSITION_NOT_DECLARED - no segment '
                            'of the fork at anchor seq '
                            f"{fork_e['seq']} declares compose on "
                            f'its face; composition is opt-in at '
                            f'issuance and is not decided at '
                            f'recovery time'})
        if _composition_entry(entries, fork_ref) is not None:
            standing = _composition_entry(entries, fork_ref)
            return _refuse({'ok': False,
                            'error': 'this fork already stands '
                                     'composed; no anchor issued',
                            'failed_predicate': 'PACKAGE_'
                            'COMPOSITION_STANDS - this fork\'s '
                            'composed package recovery already '
                            f"stands at anchor seq "
                            f"{standing['seq']}; one composition "
                            f'per fork, as one terminal per fork'})
        term = _governed_terminal_entry(entries, fork_ref)
        if term is None:
            return _refuse({'ok': False,
                            'error': 'this fork stands '
                                     'unterminated; no anchor '
                                     'issued',
                            'failed_predicate': 'PACKAGE_'
                            'COMPOSITION_TERMINAL_ABSENT - the '
                            'fork at anchor seq '
                            f"{fork_e['seq']} has no governed "
                            f'terminal; composition reads the '
                            f'terminal and there is nothing to '
                            f'compose from yet'})
        contributions = []
        for a in declared:
            sid = a['segment_id']
            cfe, cte = _composition_child_terminal(entries, fork_e,
                                                   a)
            if cfe == 'AMBIGUOUS':
                return _refuse({'ok': False,
                                'error': 'two terminated child '
                                         'forks carry this '
                                         'segment\'s manifest '
                                         'digest; no anchor issued',
                                'failed_predicate': 'PACKAGE_'
                                'COMPOSITION_CHILD_AMBIGUOUS - '
                                f'segment {sid} names a child '
                                f'manifest under which two '
                                f'terminated forks stand; the '
                                f'composition act does not choose '
                                f'between them - the distributed '
                                f'form, whose submission names its '
                                f'child, has no such ambiguity'})
            if cte is None:
                return _refuse({'ok': False,
                                'error': 'the child fork of a '
                                         'compose segment stands '
                                         'unterminated; no anchor '
                                         'issued',
                                'failed_predicate': 'PACKAGE_'
                                'COMPOSITION_CHILD_UNTERMINATED - '
                                f'segment {sid} is a nested fork '
                                f'declaring composition whose child '
                                f'stands unterminated on the '
                                f'record; there is no contribution '
                                f'to compose'})
            crj = (cte.get('payload') or {}).get('rejoin') or {}
            if not _package_recovered(crj):
                return _refuse({'ok': False,
                                'error': 'a declared contribution '
                                         'is absent; no anchor '
                                         'issued',
                                'failed_predicate': 'PACKAGE_'
                                'COMPOSITION_CONTRIBUTION_ABSENT - '
                                f'segment {sid} declares '
                                f'composition, but its child fork '
                                f"terminated "
                                f"{crj.get('disposition')} at "
                                f"anchor seq {cte['seq']} and its "
                                f'package was not recovered; a '
                                f'child contributes exactly when '
                                f'its own terminal recovered its '
                                f'package, and there is no partial '
                                f'composition - the parent '
                                f'terminal stands as recorded'})
            contributions.append({
                'segment_id': sid,
                'child_fork_ref': cfe['hash'],
                'child_terminal': cte['hash'],
                'package_digest':
                    (crj.get('package') or {}).get('digest'),
                'effective_digest': _effective_package_digest(
                    entries, cfe),
                'composition_ref': (
                    _composition_entry(entries,
                                       cfe['hash']) or {}).get(
                                           'hash')})
        rj = (term.get('payload') or {}).get('rejoin') or {}
        package_face = face.get('package')
        if not package_face:
            return _refuse({'ok': False,
                            'error': 'this fork carries no '
                                     'package of its own; no '
                                     'anchor issued',
                            'failed_predicate': 'PACKAGE_'
                            'COMPOSITION_OWN_PACKAGE_ABSENT - the '
                            'fork at anchor seq '
                            f"{fork_e['seq']} carries no package "
                            f'on its face; the composed package is '
                            f'the composition of its own flat '
                            f'package and its declared '
                            f'contributions, and it has no flat '
                            f'package'})
        if not _package_recovered(rj):
            return _refuse({'ok': False,
                            'error': 'this fork\'s own package '
                                     'was not recovered at its '
                                     'terminal; no anchor issued',
                            'failed_predicate': 'PACKAGE_'
                            'COMPOSITION_OWN_NOT_RECOVERED - the '
                            'fork\'s terminal at anchor seq '
                            f"{term['seq']} stands "
                            f"{rj.get('disposition')} with its "
                            f'package not recovered; composition '
                            f'composes recovered packages only'})
        if not _is_hash(composed_package_digest or ''):
            return _refuse({'ok': False,
                            'error': 'composed_package_digest '
                                     'must be a 64-char lowercase '
                                     'hex sha256',
                            'failed_predicate': 'PACKAGE_'
                            'COMPOSITION_DIGEST_MALFORMED - '
                            'composed_package_digest must be the '
                            '64-char lowercase hex SHA-256 of the '
                            'composed package bytes, assembled '
                            'in the recovering custody under the '
                            'spec\'s framing rule'})
        body = {'fork_ref': fork_ref, 'terminal_ref': term['hash'],
                'own_package_digest':
                    (rj.get('package') or {}).get('digest'),
                'contributions': contributions,
                'composed_package_digest': composed_package_digest}
        digest = hashlib.sha256(_canon(body)).hexdigest()
        prev = entries[-1]['hash'] if entries else 'GENESIS'
        seq = len(entries) + 1
        payload = {'digest': digest,
                   'label': str(label)[:200] or 'PACKAGE_COMPOSITION',
                   'issued_at': time.strftime('%Y-%m-%dT%H:%M:%SZ',
                                              time.gmtime()),
                   'payment': {'ref': None, 'standing': 'NONE'},
                   'back_reference': _zk_back_reference(None),
                   'governing_rule': ZK_GOVERNING_RULE,
                   'governing_rule_note': ZK_GOVERNING_RULE_NOTE,
                   'reopening_condition': ZK_NOT_INDETERMINATE,
                   'kind': 'PACKAGE_COMPOSITION',
                   'composition': body}
        h = _entry_hash(seq, prev, payload)
        rec = {'seq': seq, 'prev': prev, 'hash': h, 'payload': payload}
        with open(CHAIN, 'a') as f:
            f.write(json.dumps(rec) + '\n')
            f.flush()
            os.fsync(f.fileno())
        return {'ok': True, 'receipt': rec, 'composition': body}


def _composition_problems(entry, entries):
    """Verification of one PACKAGE_COMPOSITION entry against the
    record, recomputable without any package bytes: the digest
    from the body, the declared set and its order, the parent
    terminal's own recovery, and each contribution's child
    terminal recovery and effective digest, recursively."""
    problems = []
    p = entry.get('payload') or {}
    comp = p.get('composition') or {}
    if p.get('digest') != hashlib.sha256(_canon(comp)).hexdigest():
        problems.append(
            f'seq {entry["seq"]}: composition digest does not '
            f'recompute from its body')
    by_hash = {e.get('hash'): e for e in entries}
    fork_e = by_hash.get(comp.get('fork_ref'))
    if fork_e is None or \
            (fork_e.get('payload') or {}).get('kind') != \
            'SEGMENT_FORK' or \
            ((fork_e['payload'].get('fork') or {}).get('form')
             != GOVERNED_FORM):
        problems.append(
            f'seq {entry["seq"]}: composition names no governed '
            f'fork')
        return problems
    face = fork_e['payload'].get('fork') or {}
    declared = [a for a in (face.get('segments') or [])
                if a.get('compose')]
    contribs = comp.get('contributions') or []
    if [c.get('segment_id') for c in contribs] != \
            [a['segment_id'] for a in declared]:
        problems.append(
            f'seq {entry["seq"]}: contributions are not exactly '
            f'the compose-declared segments in declaration order')
    term = _governed_terminal_entry(entries, fork_e['hash'])
    if term is None or comp.get('terminal_ref') != term['hash']:
        problems.append(
            f'seq {entry["seq"]}: composition terminal_ref is '
            f'not its fork\'s governed terminal')
    else:
        rj = (term['payload'] or {}).get('rejoin') or {}
        if not _package_recovered(rj) or \
                comp.get('own_package_digest') != \
                (rj.get('package') or {}).get('digest'):
            problems.append(
                f'seq {entry["seq"]}: own package digest is not '
                f'the parent terminal\'s recovered package digest')
    by_sid = {a['segment_id']: a for a in
              (face.get('segments') or [])}
    for c in contribs:
        a = by_sid.get(c.get('segment_id')) or {}
        cfe = by_hash.get(c.get('child_fork_ref'))
        cte = by_hash.get(c.get('child_terminal'))
        if cfe is None or cte is None:
            problems.append(
                f'seq {entry["seq"]}: contribution for segment '
                f"{c.get('segment_id')} names no standing child "
                f'fork or terminal')
            continue
        if cfe['payload'].get('digest') != a.get('commitment'):
            problems.append(
                f'seq {entry["seq"]}: child fork manifest digest '
                f'is not its segment\'s face commitment for '
                f"segment {c.get('segment_id')}")
        if _governed_terminal_entry(entries, cfe['hash']) is not \
                cte:
            problems.append(
                f'seq {entry["seq"]}: child terminal is not the '
                f"child fork's governed terminal for segment "
                f"{c.get('segment_id')}")
            continue
        crj = (cte['payload'] or {}).get('rejoin') or {}
        if not _package_recovered(crj) or \
                c.get('package_digest') != \
                (crj.get('package') or {}).get('digest'):
            problems.append(
                f'seq {entry["seq"]}: contribution package '
                f'digest is not the child terminal\'s recovered '
                f"package digest for segment "
                f"{c.get('segment_id')}")
        child_comp = _composition_entry(entries, cfe['hash'])
        if c.get('composition_ref') is not None:
            if child_comp is None or \
                    child_comp['hash'] != c.get('composition_ref'):
                problems.append(
                    f'seq {entry["seq"]}: composition_ref names '
                    f'no standing composition of the child for '
                    f"segment {c.get('segment_id')}")
            elif c.get('effective_digest') != \
                    (child_comp['payload'].get('composition')
                     or {}).get('composed_package_digest'):
                problems.append(
                    f'seq {entry["seq"]}: effective digest is '
                    f'not the child composition\'s composed '
                    f"package digest for segment "
                    f"{c.get('segment_id')}")
        elif child_comp is not None and \
                child_comp['seq'] < entry['seq']:
            # A composition receipted for the child BEFORE this
            # act was the child's effective package at this act;
            # one receipted after does not move this entry (spec
            # section 4: the record keeps the order of acts).
            problems.append(
                f'seq {entry["seq"]}: a composition stood for '
                f'the child before this act but the contribution '
                f'binds its flat package for segment '
                f"{c.get('segment_id')}")
        elif c.get('effective_digest') != c.get('package_digest'):
            problems.append(
                f'seq {entry["seq"]}: effective digest is not '
                f'the child\'s package digest for segment '
                f"{c.get('segment_id')}")
    return problems


# --- W-2 payment binding (2026-12-05) -------------------------------------
# An anchor entry may carry payment standing PAID only against a settled
# crossing on one of the two rails, verified by this service at issue time
# from the rail's own chain. Verification semantics follow each rail's own
# settlement form:
#   4LPH4 (Tron): transfer-then-present - a SETTLEMENT entry for the pair,
#     state SETTLED or SETTLED_AT_PRESENTATION, at the anchor tier.
#   8374 (Base): the pair issues unconditionally and settlement is an
#     eventual leg - a SETTLEMENT_ENDPOINT_SIDE entry naming the pair in
#     settles_pair_id, settlement.status SETTLED, with a tx hash, at the
#     full-evaluation tier.
# One settled crossing backs exactly one anchor: a consumed pair is
# refused. A payment reference that does not verify is refused outright -
# it never degrades silently to NONE. The ratified price is $3.00 plus
# the settlement crossing. Entries issued before W-3 carry the fee_leg
# disclaimer of their day; the W-3 fee leg below collects the $3.00.
import glob as _glob

RAIL_DIRS = {
    '4lph4': '/home/hatch/workspace/4lph4-build/chain',
    '8374': '/home/hatch/workspace/machine-economy-endpoint/receipts',
}
TIER_MIN = {'4lph4': 15000, '8374': 15000}  # base units USDT / micro-USDC
FEE_LEG = 'NOT_COLLECTED - the $3.00 convenience fee has no collection rail yet; PAID binds the settled crossing leg only'


def _rail_entries(rail):
    out = []
    for path in sorted(_glob.glob(os.path.join(RAIL_DIRS[rail], 'segment-*.jsonl'))):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out


def _normalize_ref(payment_ref):
    if isinstance(payment_ref, str) and ':' in payment_ref:
        rail, pair_id = payment_ref.split(':', 1)
        return {'rail': rail.strip().lower(), 'pair_id': pair_id.strip()}
    if isinstance(payment_ref, dict):
        return {'rail': str(payment_ref.get('rail', '')).strip().lower(),
                'pair_id': str(payment_ref.get('pair_id', '')).strip()}
    return None


def verify_payment(payment_ref):
    """Return (evidence, None) when the named crossing stands settled on
    its rail's chain, else (None, failed_predicate)."""
    ref = _normalize_ref(payment_ref)
    if not ref or ref['rail'] not in RAIL_DIRS or not ref['pair_id']:
        return None, 'payment_ref must name rail (4lph4|8374) and pair_id'
    rail, pair_id = ref['rail'], ref['pair_id']
    entries = _rail_entries(rail)
    if rail == '4lph4':
        for e in entries:
            b = e.get('body') or {}
            if e.get('kind') == 'SETTLEMENT' and e.get('pair_id') == pair_id:
                if b.get('state') not in ('SETTLED', 'SETTLED_AT_PRESENTATION'):
                    return None, f"4LPH4 pair {pair_id} settlement state is {b.get('state')}, not SETTLED"
                if b.get('tier') != 'anchor':
                    return None, f"4LPH4 pair {pair_id} settled at tier {b.get('tier')}, not the anchor tier"
                if int(b.get('amount_base_units') or 0) < TIER_MIN['4lph4']:
                    return None, f"4LPH4 pair {pair_id} settled amount below the anchor tier minimum"
                if not b.get('txid'):
                    return None, f"4LPH4 pair {pair_id} settlement carries no txid"
                return {'rail': '4lph4', 'pair_id': pair_id, 'tier': 'anchor',
                        'amount_base_units': b['amount_base_units'], 'asset': 'USDT (TRC-20)',
                        'settlement_state': b['state'], 'txid': b['txid'],
                        'settlement_entry_hash': e.get('hash')}, None
        return None, f'no SETTLEMENT entry for pair {pair_id} on the 4LPH4 chain'
    # 8374
    tiers = {}
    for e in entries:
        c = e.get('content') or {}
        if c.get('kind') == 'RECEIPT_ENDPOINT_SIDE':
            tiers[c.get('pair_id')] = (c.get('crossing') or {}).get('tier')
    # A pair may carry several settlement attempts (resubmissions); the
    # binding stands if any one of them stands SETTLED.
    last_fail = None
    for e in entries:
        c = e.get('content') or {}
        s = c.get('settlement') or {}
        if c.get('kind') == 'SETTLEMENT_ENDPOINT_SIDE' and c.get('settles_pair_id') == pair_id:
            if s.get('status') != 'SETTLED' or not s.get('tx_hash'):
                last_fail = f"8374 pair {pair_id} settlement status is {s.get('status')}, not SETTLED with a tx hash"
                continue
            if tiers.get(pair_id) != 'full-evaluation':
                last_fail = f"8374 pair {pair_id} crossed at tier {tiers.get(pair_id)}, not full-evaluation"
                continue
            if int(s.get('value_micro_usdc') or 0) < TIER_MIN['8374']:
                last_fail = f"8374 pair {pair_id} settled value below the full-evaluation minimum"
                continue
            return {'rail': '8374', 'pair_id': pair_id, 'tier': 'full-evaluation',
                    'value_micro_usdc': s['value_micro_usdc'], 'asset': 'USDC (Base)',
                    'tx_hash': s['tx_hash'], 'settlement_entry_hash': e.get('hash')}, None
    if last_fail:
        return None, last_fail
    return None, f'no SETTLEMENT entry settling pair {pair_id} on the 8374 chain'


def _consumed(ref, entries=None):
    for e in (entries if entries is not None else _read_all()):
        p = (e.get('payload') or {}).get('payment') or {}
        r = p.get('ref') or {}
        if p.get('standing') == 'PAID' and r.get('rail') == ref['rail'] and r.get('pair_id') == ref['pair_id']:
            return e.get('seq')
    return None


# --- W-3 fee leg (2026-12-06) ----------------------------------------------
# The $3.00 fee leg collects through Stripe, verified by this service at
# issue time in pull form: the payer presents a Stripe reference (a
# Checkout Session cs_... or a PaymentIntent pi_...), the service reads
# its settled state from Stripe's API and checks amount and currency
# exactly. One settled fee payment backs exactly one anchor. A fee
# reference that does not verify is refused outright - it never degrades
# to an anchor whose fee standing is silently absent.
#
# Custody (corrected 2026-12-06, the principal's standing law since
# 2026-10-29): secrets are handled by TV/TVC. A credential leaves the
# SKAP vault only under a signed, short-lived warrant bound to the act;
# components hold at most observation/evidence references, never stored
# keys, and no standing component token may release a secret. The class
# for local service acts stands on the vault's record as
# @anchor-service-act: this service holds only a warrant REQUEST key
# (it can ask the desk for an act-bound warrant; it cannot release
# anything), each verification act redeems one warrant naming the exact
# Stripe payment being verified, and the key lives in memory only for
# that read. (The first build of this leg wired a component-token
# release; the enrollment was revoked and the token destroyed the same
# day, on the principal's correction.)
import urllib.request as _urllib_request
import urllib.error as _urllib_error

FEE_AMOUNT_CENTS = 300
FEE_CURRENCY = 'usd'
FEE_STRIPE_REF = 'SKAP://ecosystem/stripe-secret-key'
FEE_BINDING = '@anchor-service-act'
_STRIPE_API = os.environ.get('ANCHOR_STRIPE_API_BASE', 'https://api.stripe.com/v1')
_SKAP_URL = os.environ.get('ANCHOR_SKAP_URL', 'http://127.0.0.1:8812')
_REQUEST_KEY_PATH = os.path.join(STATE, 'warrant_request_key.txt')


_DIRECT = _urllib_request.build_opener(_urllib_request.ProxyHandler({}))


def _vault_post(path, body, headers):
    req = _urllib_request.Request(_SKAP_URL + path,
        data=json.dumps(body).encode(), method='POST',
        headers={'Content-Type': 'application/json', **headers})
    try:
        with _DIRECT.open(req, timeout=30) as r:
            return json.loads(r.read())
    except _urllib_error.HTTPError as e:
        try:
            detail = json.loads(e.read() or b'{}')
        except Exception:
            detail = {}
        code = detail.get('failure_code') or ('HTTP_%d' % e.code)
        raise RuntimeError(code)


def _warrant_jti_sha256(token):
    """The digest form in which the vault chain publishes a warrant's
    identifier on its issue and release entries: sha256 of the raw jti.
    Read from the warrant's own claims segment; the token is not
    verified here (the vault verifies it at release) - this only names
    the authority this act is about to redeem, so the anchor entry the
    act produces can cite it by the same digest."""
    import base64 as _b64
    seg = token.split('.')[1]
    claims = json.loads(_b64.urlsafe_b64decode(seg + '=' * (-len(seg) % 4)))
    return hashlib.sha256(claims['jti'].encode()).hexdigest()


def _warrant_released_key(ref, act):
    """Acquire the fee leg's credential under TV/TVC authority: the
    service requests a warrant from the vault desk naming this exact act,
    then redeems it once at the warrant door. The key exists in this
    process's memory only for the Stripe read that follows. Returns the
    key and the redeemed warrant's jti digest, so the issuance that the
    read backs cites the authority it redeemed. Raises RuntimeError
    carrying the vault's failure_code; verify_fee turns it into the
    named refusal."""
    with open(_REQUEST_KEY_PATH) as f:
        req_key = f.read().strip()
    w = _vault_post('/warrant',
                    {'service': 'anchor-service', 'binding': FEE_BINDING,
                     'credential_ref': ref, 'act': act},
                    {'X-Warrant-Request-Key': req_key})
    jti_sha256 = _warrant_jti_sha256(w['warrant'])
    rel = _vault_post('/warrant-release', {'credential_ref': ref},
                      {'Authorization': 'Bearer ' + w['warrant']})
    return (rel['value'], jti_sha256, rel.get('release_entry_hash'),
            rel.get('chain_head'))


def _proxy_candidates():
    """Egress CONNECT proxy candidates, discovered at call time and
    never stored (the facilitator client's established pattern): this
    process's env, then a /proc scan for a live process carrying the
    proxy env, then the bare proxy address. The credentialed form
    rotates with the runtime, so it is read fresh at every call and
    never copied to a file. (The first build of this leg read only the
    process env; the systemd service carries none, its direct fallback
    cannot leave the node, and the first live fee read failed on
    exactly that - cured 2026-12-06 to the full pattern.)"""
    out = []
    for k in ('https_proxy', 'HTTPS_PROXY', 'http_proxy', 'HTTP_PROXY'):
        v = os.environ.get(k)
        if v and 'hatch-egress-proxy' in v:
            out.append(v)
    try:
        for pid in os.listdir('/proc'):
            if not pid.isdigit():
                continue
            try:
                with open(f'/proc/{pid}/environ', 'rb') as f:
                    env = f.read().decode(errors='replace')
                for kv in env.split('\0'):
                    key, _, val = kv.partition('=')
                    if key in ('https_proxy', 'HTTPS_PROXY') \
                            and 'hatch-egress-proxy' in val:
                        out.append(val)
            except OSError:
                continue
    except OSError:
        pass
    out.append('http://hatch-egress-proxy:3128')
    freq = {}
    for v in out:
        freq[v] = freq.get(v, 0) + 1
    return sorted(freq, key=lambda v: (v == 'http://hatch-egress-proxy:3128',
                                       -freq[v]))


def _stripe_get(path, key):
    req = _urllib_request.Request(_STRIPE_API + path,
        headers={'Authorization': 'Bearer ' + key})
    last = None
    for cand in _proxy_candidates():
        opener = _urllib_request.build_opener(
            _urllib_request.ProxyHandler({'https': cand, 'http': cand}))
        try:
            with opener.open(req, timeout=20) as r:
                return json.loads(r.read())
        except _urllib_error.HTTPError:
            raise  # an HTTP status from Stripe is the answer
        except Exception as ex:
            last = ex
            continue
    raise RuntimeError('EGRESS_UNREACHABLE')


def _normalize_fee_ref(fee_ref):
    if isinstance(fee_ref, str) and ':' in fee_ref:
        rail, ref = fee_ref.split(':', 1)
        return {'rail': rail.strip().lower(), 'ref': ref.strip()}
    if isinstance(fee_ref, dict):
        return {'rail': str(fee_ref.get('rail', '')).strip().lower(),
                'ref': str(fee_ref.get('ref', '')).strip()}
    return None


def verify_fee(fee_ref):
    """Return (evidence, None) when the named Stripe payment stands
    settled at exactly the ratified fee, else (None, failed_predicate)."""
    ref = _normalize_fee_ref(fee_ref)
    if not ref or ref['rail'] != 'stripe' or not ref['ref']:
        return None, 'fee_ref must name rail stripe and a payment reference (cs_... or pi_...)'
    pay_id = ref['ref']
    if pay_id.startswith('cs_'):
        path, kind = '/checkout/sessions/' + pay_id, 'checkout_session'
    elif pay_id.startswith('pi_'):
        path, kind = '/payment_intents/' + pay_id, 'payment_intent'
    else:
        return None, 'stripe reference must be a Checkout Session (cs_...) or PaymentIntent (pi_...)'
    try:
        (key, warrant_jti_sha256, authority_release_hash,
         authority_chain_head) = _warrant_released_key(
            FEE_STRIPE_REF, {'kind': 'anchor_fee_verify', 'fee_ref': pay_id})
    except RuntimeError as ex:
        code = str(ex)
        if code == 'REF_UNKNOWN':
            return None, ('the Stripe credential does not stand deposited under '
                          + FEE_STRIPE_REF + ' under the ' + FEE_BINDING + ' binding yet')
        if code in ('NOT_FOUND', 'HTTP_404'):
            return None, ('TVC_WARRANT_CLASS_MISSING - secrets are handled by TV/TVC; no warrant '
                          'class on record governs a service-act release for the anchor fee leg, '
                          'so the Stripe credential cannot lawfully reach this service yet')
        return None, f'TVC warrant refused the fee act: {code}'
    except Exception:
        return None, 'the SKAP vault could not be reached for the fee act warrant'
    try:
        obj = _stripe_get(path, key)
    except RuntimeError as ex:
        if str(ex) == 'EGRESS_UNREACHABLE':
            return None, ('the service could not reach Stripe through any egress '
                          'candidate at issue time; the payment itself was not read')
        return None, f'stripe payment {pay_id} could not be read from Stripe at issue time'
    except Exception:
        return None, f'stripe payment {pay_id} could not be read from Stripe at issue time'
    if kind == 'checkout_session':
        settled = obj.get('payment_status') == 'paid'
        amount = obj.get('amount_total')
    else:
        settled = obj.get('status') == 'succeeded'
        amount = obj.get('amount_received', obj.get('amount'))
    if not settled:
        return None, f'stripe payment {pay_id} is not settled'
    if obj.get('currency') != FEE_CURRENCY or amount != FEE_AMOUNT_CENTS:
        return None, (f'stripe payment {pay_id} stands at {amount} {obj.get("currency")}, '
                      f'not the ratified fee of {FEE_AMOUNT_CENTS} {FEE_CURRENCY}')
    return {'rail': 'stripe', 'ref': pay_id, 'kind': kind,
            'amount_cents': FEE_AMOUNT_CENTS, 'currency': FEE_CURRENCY,
            'status': 'settled', 'warrant_jti_sha256': warrant_jti_sha256,
            'authority_release_hash': authority_release_hash,
            'authority_chain_head': authority_chain_head}, None


def _fee_consumed(fee, entries=None):
    for e in (entries if entries is not None else _read_all()):
        p = (e.get('payload') or {}).get('payment') or {}
        fl = p.get('fee_leg')
        if isinstance(fl, dict) and fl.get('rail') == fee['rail'] and fl.get('ref') == fee['ref']:
            return e.get('seq')
    return None


# --- W-4 query-time fee resolution (2026-12-08) ---------------------------
# A payer who used the payment link may say "paid" without presenting the
# Stripe reference by hand. On such a request - and only then, at issue
# time; there is no poller, watcher, or standing scan - the service
# resolves the fee payment itself: under the same TV/TVC warrant machinery
# as verify_fee, it lists recent PaymentIntents from Stripe, keeps the
# settled ones standing at exactly the ratified fee, and sets aside any
# already consumed as an anchor's fee leg. The ambiguity rule is exact:
# zero unconsumed candidates refuses and writes nothing; more than one
# refuses, names every candidate, and writes nothing (the caller presents
# one explicitly as fee_ref); exactly one proceeds exactly as if that
# PaymentIntent had been presented as fee_ref, through verify_fee and
# every downstream gate unchanged, and the issued entry's fee evidence
# records the resolution on its face.

RESOLUTION_LIST_LIMIT = 100


def resolve_fee_payment():
    """Resolve the fee payment at issue time. Returns (fee_ref, info,
    failed_predicate): on success fee_ref names the single unconsumed
    settled payment in explicit form and info carries the candidate list
    and the count of settled fee payments examined; on refusal fee_ref is
    None and failed_predicate names why."""
    try:
        (key, _jti, _rel, _head) = _warrant_released_key(
            FEE_STRIPE_REF, {'kind': 'anchor_fee_resolve',
                             'resolution': 'list_recent_payment_intents'})
    except RuntimeError as ex:
        code = str(ex)
        if code == 'REF_UNKNOWN':
            return None, None, ('the Stripe credential does not stand deposited under '
                                + FEE_STRIPE_REF + ' under the ' + FEE_BINDING + ' binding yet')
        if code in ('NOT_FOUND', 'HTTP_404'):
            return None, None, ('TVC_WARRANT_CLASS_MISSING - secrets are handled by TV/TVC; no warrant '
                                'class on record governs a service-act release for the anchor fee leg, '
                                'so the Stripe credential cannot lawfully reach this service yet')
        return None, None, f'TVC warrant refused the fee resolution act: {code}'
    except Exception:
        return None, None, 'the SKAP vault could not be reached for the fee resolution act warrant'
    try:
        page = _stripe_get('/payment_intents?limit=%d' % RESOLUTION_LIST_LIMIT, key)
    except RuntimeError as ex:
        if str(ex) == 'EGRESS_UNREACHABLE':
            return None, None, ('the service could not reach Stripe through any egress '
                                'candidate at issue time; recent payments were not read')
        return None, None, 'recent stripe payments could not be listed from Stripe at issue time'
    except Exception:
        return None, None, 'recent stripe payments could not be listed from Stripe at issue time'
    settled = []
    for obj in (page.get('data') or []):
        if obj.get('status') != 'succeeded':
            continue
        amount = obj.get('amount_received', obj.get('amount'))
        if obj.get('currency') != FEE_CURRENCY or amount != FEE_AMOUNT_CENTS:
            continue
        pid = obj.get('id') or ''
        if not pid.startswith('pi_'):
            continue
        settled.append(pid)
    candidates = [pid for pid in settled
                  if _fee_consumed({'rail': 'stripe', 'ref': pid}) is None]
    info = {'candidates': candidates, 'settled_examined': len(settled)}
    if not candidates:
        return None, info, ('no unconsumed settled $3.00 stripe payment was found at issue time; '
                            'the fee cannot be resolved by the service and no anchor is issued')
    if len(candidates) > 1:
        return None, info, ('more than one unconsumed settled $3.00 stripe payment stands at issue time ('
                            + ', '.join(candidates) + '); the service does not guess - '
                            'present one explicitly as fee_ref')
    return 'stripe:' + candidates[0], info, None
