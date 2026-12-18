#!/usr/bin/env python3
"""Standalone verifier for the StegVerse Anchor Chain witness
package. Standard library only; no StegVerse code required.

Checks, from the two exported records alone:
  1. the main chain's hash fold, genesis to head;
  2. the refusals chain's hash fold;
  3. every REFUSALS_ANCHOR: the refusals prefix it pins (count +
     head) still stands - a rewrite of the pinned refusals breaks
     it;
  4. the fork-join structure: every rejoin's closes are exactly
     its fork's declared segments' closes in declaration order,
     and every plain rejoin's digest recomputes;
  5. every governed fork and terminal (joint and distributed
     solving, either issuance form): the complete disposition set
     dealt exactly once, the budget derived from the declared
     spans, terminal digests recomputed per outcome, recovered
     values against their face commitments, DENY against its
     presented digests, FAIL_CLOSED against the governor's meter
     replayed from the closes, distributed submissions exact;
  6. every nested segment (W-12): its value is its child fork's
     terminal - located under the manifest digest its face
     commitment carries - and the child's terminal disposition
     must equal the segment's declared disposition, and the
     child's recorded work must equal the segment's required work
     from its close, recursively down the nesting;
  7. every package composition (W-13): its digest recomputes
     from its body; its contributions are exactly its fork's
     compose-declared segments in declaration order; its own
     package digest is its terminal's recovered package digest;
     each contribution's child terminal recovered the package
     digest it binds, and its effective digest is the child's
     composed package digest when a composition of the child
     stood before it, else the child's own package digest -
     recursively down the levels.

Usage: python3 verify_witness.py [chain.jsonl] [refusals.jsonl]
Exit code 0 and verdict MATCH when every check passes."""
import hashlib
import json
import sys

DISPOSITIONS = ['NOT_ALLOW', 'ALLOW', 'NOT_DENY', 'DENY', 'NONCE',
                'FAIL_CLOSED']
GOVERNOR = 'FAIL_CLOSED'
SPAN_MAX = 100000


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(',', ':')).encode()


def entry_hash(seq, prev, payload):
    return hashlib.sha256(canon({'seq': seq, 'prev': prev,
                                 'payload': payload})).hexdigest()


def commitment(value_hex):
    return hashlib.sha256(bytes.fromhex(value_hex)).hexdigest()


def terminal_digest(rj):
    if rj.get('disposition') == GOVERNOR and 'spend' in rj:
        body = {'fork_ref': rj['fork_ref'], 'closes': rj['closes'],
                'spend': rj['spend'], 'budget': rj['budget']}
    elif 'dispositions' in rj:
        body = {'fork_ref': rj['fork_ref'], 'closes': rj['closes'],
                'dispositions': [d['value']
                                 for d in rj['dispositions']]}
    else:
        body = {'fork_ref': rj['fork_ref'], 'closes': rj['closes'],
                'presented': rj['presented']}
    if 'submissions' in rj:
        body['submissions'] = rj['submissions']
    return hashlib.sha256(canon(body)).hexdigest()


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def fold(entries, problems, name):
    prev = 'GENESIS'
    for e in entries:
        if e.get('prev') != prev:
            problems.append(f'{name} seq {e.get("seq")}: prev link '
                            f'broken')
            return None
        if e.get('hash') != entry_hash(e['seq'], e['prev'],
                                       e['payload']):
            problems.append(f'{name} seq {e.get("seq")}: hash '
                            f'mismatch')
            return None
        prev = e['hash']
    return prev


def declared_closes(fork_entry, entries):
    face = fork_entry['payload'].get('fork') or {}
    declared = [s['segment_id'] for s in face.get('segments', [])]
    latest = {}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') != 'SEGMENT_CLOSE':
            continue
        seg = p.get('segment') or {}
        if seg.get('generation_ref') == fork_entry['hash'] and \
                seg.get('segment_id') in declared:
            latest[seg['segment_id']] = e
    return declared, [latest.get(sid) for sid in declared]


def child_work(term_entry):
    """The metered work a child fork's terminal records: the sum
    of its spend record's spent counts."""
    rj = (term_entry.get('payload') or {}).get('rejoin') or {}
    return sum(v.get('spent', 0)
               for v in (rj.get('spend') or {}).values())


def governed_terminal_of(entries, fork_hash):
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_REJOIN' and \
                (p.get('rejoin') or {}).get('form') == 'governed' \
                and (p.get('rejoin') or {}).get('fork_ref') == \
                fork_hash:
            return e
    return None


def find_child(entries, commitment):
    """(fork, terminal) for the child a nested segment names, by
    its manifest digest; ('AMBIGUOUS', None) if two terminated
    forks carry it."""
    cands = [e for e in entries
             if (e.get('payload') or {}).get('kind') == 'SEGMENT_FORK'
             and ((e['payload'].get('fork') or {}).get('form')
                  == 'governed')
             and e['payload'].get('digest') == commitment]
    if not cands:
        return None, None
    terms = []
    for f in cands:
        t = governed_terminal_of(entries, f['hash'])
        if t is not None:
            terms.append((f, t))
    if len(terms) > 1:
        return 'AMBIGUOUS', None
    if terms:
        return terms[0]
    return cands[0], None


def child_by_digest(entries, commitment, term_digest):
    """A child terminal located by its own entry digest, under a
    parent segment's manifest commitment."""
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


def main():
    chain_path = sys.argv[1] if len(sys.argv) > 1 else 'chain.jsonl'
    ref_path = sys.argv[2] if len(sys.argv) > 2 else 'refusals.jsonl'
    entries = load(chain_path)
    refusals = load(ref_path)
    problems = []
    head = fold(entries, problems, 'chain')

    # GEN 02 redacted export form (AC-13 cure): a refusal whose recorded
    # request carried a rejected value holds a commitment object instead
    # of the value. Such entries are verified structurally (commitment
    # shape, byte count, sequence continuity, prev linkage on recorded
    # hashes); their entry hashes stand as recorded and are not
    # recomputed from the redacted payload. Every other entry is
    # recomputed in full, and the refusals anchors still pin the
    # recorded prefix hashes.
    def _redacted(e):
        v = ((e.get('payload') or {}).get('request') or {}).get(
            'segment_value', {}).get('value')
        return isinstance(v, dict) and 'redacted' in v

    redacted_seqs = [e['seq'] for e in refusals if _redacted(e)]
    if redacted_seqs:
        prev = 'GENESIS'
        for e in refusals:
            if e.get('prev') != prev:
                problems.append(f'refusals seq {e["seq"]}: prev link '
                                f'broken')
            if _redacted(e):
                v = e['payload']['request']['segment_value']['value']
                c = v.get('commitment') or ''
                if not (isinstance(c, str) and len(c) == 64 and
                        all(ch in '0123456789abcdef' for ch in c)):
                    problems.append(f'refusals seq {e["seq"]}: '
                                    f'redaction commitment malformed')
                if not (isinstance(v.get('bytes'), int) and
                        v['bytes'] > 0):
                    problems.append(f'refusals seq {e["seq"]}: '
                                    f'redaction byte count malformed')
            elif e.get('hash') != entry_hash(e['seq'], e['prev'],
                                              e['payload']):
                problems.append(f'refusals seq {e["seq"]}: hash '
                                f'mismatch')
            prev = e['hash']
        ref_head = prev
    else:
        ref_head = fold(refusals, problems, 'refusals')

    # Refusals anchors pin refusals prefixes.
    anchors = 0
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') != 'REFUSALS_ANCHOR':
            continue
        anchors += 1
        body = p.get('refusals') or {}
        if p.get('digest') != hashlib.sha256(canon(body)).hexdigest():
            problems.append(f'seq {e["seq"]}: refusals anchor '
                            f'digest mismatch')
        n = body.get('refusals_entries')
        if not isinstance(n, int) or n > len(refusals):
            problems.append(f'seq {e["seq"]}: refusals anchor '
                            f'count out of range')
        elif n == 0:
            if body.get('refusals_head') != 'GENESIS':
                problems.append(f'seq {e["seq"]}: refusals anchor '
                                f'head mismatch at count 0')
        elif refusals[n - 1]['hash'] != body.get('refusals_head'):
            problems.append(f'seq {e["seq"]}: refusals prefix '
                            f'rewritten since the anchor')

    forks = {}
    rejoins = {}
    submissions = {}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_FORK':
            forks[e['hash']] = e
        elif p.get('kind') == 'SEGMENT_VALUE':
            sub = p.get('submission') or {}
            if 'child_terminal' in sub:
                want = hashlib.sha256(canon(
                    {'fork_ref': sub.get('fork_ref'),
                     'segment_id': sub.get('segment_id'),
                     'child_terminal': sub.get('child_terminal')}
                    )).hexdigest()
                if p.get('digest') != want:
                    problems.append(f'seq {e["seq"]}: nested '
                                    f'submission digest mismatch')
                fe = forks.get(sub.get('fork_ref'))
                asg = None
                if fe is not None:
                    asg = next((s for s in (fe['payload'].get(
                        'fork') or {}).get('segments', [])
                        if s.get('segment_id') == sub.get(
                            'segment_id')), None)
                if asg is None or not asg.get('nested') or \
                        sub.get('commitment') != asg.get('commitment'):
                    problems.append(f'seq {e["seq"]}: nested '
                                    f'submission commitment is not '
                                    f'its segment\'s face commitment')
                cte = next((x for x in entries
                            if x['hash'] == sub.get('child_terminal')),
                           None)
                if cte is None or (cte['payload'].get('rejoin')
                                   or {}).get('form') != 'governed':
                    problems.append(f'seq {e["seq"]}: nested '
                                    f'submission names no governed '
                                    f'child terminal')
                else:
                    crj = cte['payload']['rejoin']
                    cfe = forks.get(crj.get('fork_ref'))
                    if crj.get('fork_ref') != sub.get(
                            'child_fork_ref') or cfe is None or \
                            cfe['payload'].get('digest') != \
                            sub.get('commitment'):
                        problems.append(
                            f'seq {e["seq"]}: nested submission '
                            f'child fork does not carry the '
                            f'segment\'s manifest commitment')
            else:
                want = hashlib.sha256(canon(
                    {'fork_ref': sub.get('fork_ref'),
                     'segment_id': sub.get('segment_id'),
                     'value': sub.get('value')})).hexdigest()
                if p.get('digest') != want:
                    problems.append(f'seq {e["seq"]}: submission '
                                    f'digest mismatch')
                try:
                    c = commitment(sub.get('value') or '')
                except Exception:
                    c = None
                if sub.get('commitment') != c:
                    problems.append(f'seq {e["seq"]}: submission '
                                    f'commitment mismatch')
            key = (sub.get('fork_ref'), sub.get('segment_id'))
            if key in submissions:
                problems.append(f'seq {e["seq"]}: duplicate '
                                f'submission')
            submissions[key] = e

    governed = 0
    nested_segments = 0
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') == 'SEGMENT_FORK' and \
                (p.get('fork') or {}).get('form') == 'governed':
            governed += 1
            nested_segments += sum(
                1 for s in p['fork'].get('segments', [])
                if s.get('nested'))
            face = p['fork']
            labels = [s.get('disposition')
                      for s in face.get('segments', [])]
            if sorted(labels) != sorted(DISPOSITIONS):
                problems.append(f'seq {e["seq"]}: governed fork '
                                f'does not deal the complete set '
                                f'exactly once')
            budget = sum(s['declared_span'] + 1
                         for s in face.get('segments', [])
                         if s['disposition'] != GOVERNOR)
            if face.get('budget') != budget:
                problems.append(f'seq {e["seq"]}: governed fork '
                                f'budget does not derive')

    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') != 'SEGMENT_REJOIN':
            continue
        rj = p.get('rejoin') or {}
        ref = rj.get('fork_ref')
        if ref in rejoins:
            problems.append(f'seq {e["seq"]}: second rejoin for '
                            f'one fork')
        rejoins[ref] = e
        fe = forks.get(ref)
        if fe is None:
            problems.append(f'seq {e["seq"]}: rejoin names no fork')
            continue
        declared, closes = declared_closes(fe, entries)
        if any(c is None for c in closes):
            problems.append(f'seq {e["seq"]}: rejoin over an '
                            f'unclosed segment')
            continue
        if [c['hash'] for c in closes] != list(rj.get('closes')
                                               or []):
            problems.append(f'seq {e["seq"]}: closes are not '
                            f'exactly the declared closes in order')
            continue
        face = fe['payload'].get('fork') or {}
        if face.get('form') != 'governed':
            want = hashlib.sha256(canon(
                {'fork_ref': ref, 'closes': rj.get('closes')}
            )).hexdigest()
            if p.get('digest') != want:
                problems.append(f'seq {e["seq"]}: plain rejoin '
                                f'digest mismatch')
            continue
        if p.get('digest') != terminal_digest(rj):
            problems.append(f'seq {e["seq"]}: governed terminal '
                            f'digest mismatch')
        assignments = face.get('segments') or []
        by_sid = {a['segment_id']: a for a in assignments}
        diss = rj.get('dissipation') or {}
        if diss.get('dissipated') is not True or \
                diss.get('key_ids') != [a['key_id']
                                        for a in assignments]:
            problems.append(f'seq {e["seq"]}: no joint dissipation '
                            f'record')
        if rj.get('solving') == 'distributed':
            standing = {sid: x for (f2, sid), x in submissions.items()
                        if f2 == ref}
            expected = [standing[a['segment_id']]['hash']
                        for a in assignments
                        if a['segment_id'] in standing]
            if (rj.get('submissions') or []) != expected:
                problems.append(f'seq {e["seq"]}: submissions are '
                                f'not exactly the standing ones in '
                                f'declaration order')
            if 'dispositions' in rj:
                for d in rj['dispositions']:
                    sx = standing.get(d['segment_id'])
                    sub = (sx['payload'].get('submission') or {}) \
                        if sx is not None else {}
                    if 'child_terminal' in sub:
                        cte = next((x for x in entries
                                    if x['hash'] == sub[
                                        'child_terminal']), None)
                        if cte is None or cte['payload'].get(
                                'digest') != d['value']:
                            problems.append(
                                f'seq {e["seq"]}: recovered value '
                                f'is not the digest of the child '
                                f'terminal its submission names')
                    elif sx is None or sub.get('value') != d['value']:
                        problems.append(
                            f'seq {e["seq"]}: recovered value is '
                            f'not the submitted value')
        close_by_sid = dict(zip(declared, closes))
        disp = rj.get('disposition')
        if disp == GOVERNOR and 'spend' in rj:
            if rj.get('budget') != face.get('budget'):
                problems.append(f'seq {e["seq"]}: FAIL_CLOSED '
                                f'budget mismatch')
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
                            f'seq {e["seq"]}: spend past '
                            f'exhaustion for {sid}')
                    continue
                if spent + req <= face['budget']:
                    if rec.get('spent') != req or \
                            rec.get('state') != 'solved':
                        problems.append(
                            f'seq {e["seq"]}: spend does not '
                            f'replay for {sid}')
                    elif a.get('nested'):
                        cfe, cte = find_child(entries,
                                              a['commitment'])
                        if cfe == 'AMBIGUOUS' or cte is None:
                            problems.append(
                                f'seq {e["seq"]}: nested segment '
                                f'{sid} recorded solved but no '
                                f'single child terminal stands')
                        elif child_work(cte) != req:
                            problems.append(
                                f'seq {e["seq"]}: child terminal '
                                f'work does not equal the required '
                                f'work for nested segment {sid}')
                    spent += req
                else:
                    if rec.get('spent') != face['budget'] - spent:
                        problems.append(
                            f'seq {e["seq"]}: exhaustion spend '
                            f'does not replay for {sid}')
                    unsolved = sid
            if unsolved is None:
                gov = face.get('governor')
                grec = (rj.get('spend') or {}).get(gov) or {}
                greq = close_by_sid[gov]['payload']['segment'][
                    'span_count'] + 1
                if not (rj.get('unsolved_segment') == gov and
                        grec.get('state') == 'beyond_depth_bound'
                        and greq > SPAN_MAX + 1):
                    problems.append(
                        f'seq {e["seq"]}: FAIL_CLOSED but the '
                        f'meter replays to completion')
            elif rj.get('unsolved_segment') != unsolved:
                problems.append(f'seq {e["seq"]}: unsolved '
                                f'segment does not replay')
        elif 'dispositions' in rj:
            carrier = face.get('carrier')
            if disp != by_sid.get(carrier, {}).get('disposition'):
                problems.append(f'seq {e["seq"]}: disposition is '
                                f'not the carrier\'s')
            seen = {}
            for d in rj['dispositions']:
                seen[d['segment_id']] = d
                a = by_sid.get(d['segment_id'])
                if a is None or \
                        d.get('disposition') != a['disposition']:
                    problems.append(
                        f'seq {e["seq"]}: assignment does not '
                        f'match the face')
                elif a.get('nested'):
                    cfe, cte = child_by_digest(entries,
                                               a['commitment'],
                                               d['value'])
                    if cfe is None:
                        problems.append(
                            f'seq {e["seq"]}: nested value '
                            f'names no child terminal under its '
                            f'manifest commitment')
                    elif (cte['payload'].get('rejoin') or {}).get(
                            'disposition') != a['disposition']:
                        problems.append(
                            f'seq {e["seq"]}: child terminal '
                            f'disposition is not the declared '
                            f'disposition for nested segment '
                            f"{d['segment_id']}")
                    else:
                        creq = close_by_sid[d['segment_id']][
                            'payload']['segment']['span_count'] + 1
                        if child_work(cte) != creq:
                            problems.append(
                                f'seq {e["seq"]}: child '
                                f'terminal work does not equal '
                                f'the required work from its '
                                f'close for nested segment '
                                f"{d['segment_id']}")
                elif commitment(d['value']) != a['commitment']:
                    problems.append(
                        f'seq {e["seq"]}: value does not hash to '
                        f'its commitment')
            if set(seen) != set(by_sid):
                problems.append(f'seq {e["seq"]}: recovered set '
                                f'incomplete')
        else:
            presented = rj.get('presented') or []
            commits = [a['commitment'] for a in assignments]
            if len(presented) != len(commits):
                problems.append(f'seq {e["seq"]}: DENY presents '
                                f'the wrong number of values')
            else:
                all_match = True
                for a, pres in zip(assignments, presented):
                    if a.get('nested'):
                        cfe, cte = find_child(entries,
                                              a['commitment'])
                        creq = close_by_sid[a['segment_id']][
                            'payload']['segment']['span_count'] + 1
                        if cfe == 'AMBIGUOUS' or cte is None or \
                                commitment(cte['payload'][
                                    'digest']) != pres or \
                                (cte['payload'].get('rejoin')
                                 or {}).get('disposition') != \
                                a['disposition'] or \
                                child_work(cte) != creq:
                            all_match = False
                    elif pres != a['commitment']:
                        all_match = False
                if all_match and (rj.get('package') or {}).get(
                        'digest_match') is not False:
                    problems.append(f'seq {e["seq"]}: DENY but '
                                    f'nothing mismatches')

    # Package compositions (W-13): each entry recomputed from
    # the record, in chain order, so a child's composition stands
    # in the map before any parent that binds it.
    compositions = {}
    for e in entries:
        p = e.get('payload') or {}
        if p.get('kind') != 'PACKAGE_COMPOSITION':
            continue
        comp = p.get('composition') or {}
        ref = comp.get('fork_ref')
        if ref in compositions:
            problems.append(f'seq {e["seq"]}: second composition '
                            f'for one fork')
        compositions[ref] = e
        if p.get('digest') != hashlib.sha256(
                canon(comp)).hexdigest():
            problems.append(f'seq {e["seq"]}: composition '
                            f'digest does not recompute from '
                            f'its body')
        fe = forks.get(ref)
        if fe is None or (fe['payload'].get('fork') or {}).get(
                'form') != 'governed':
            problems.append(f'seq {e["seq"]}: composition '
                            f'names no governed fork')
            continue
        face = fe['payload'].get('fork') or {}
        declared = [a for a in face.get('segments', [])
                    if a.get('compose')]
        contribs = comp.get('contributions') or []
        if [c.get('segment_id') for c in contribs] != \
                [a['segment_id'] for a in declared]:
            problems.append(
                f'seq {e["seq"]}: contributions are not '
                f'exactly the compose-declared segments in '
                f'declaration order')
        term = governed_terminal_of(entries, ref)
        if term is None or comp.get('terminal_ref') != \
                term['hash']:
            problems.append(f'seq {e["seq"]}: composition '
                            f'terminal_ref is not its fork\'s '
                            f'governed terminal')
        else:
            trj = term['payload'].get('rejoin') or {}
            tpkg = trj.get('package') or {}
            if tpkg.get('recovered') is not True or \
                    comp.get('own_package_digest') != \
                    tpkg.get('digest'):
                problems.append(
                    f'seq {e["seq"]}: own package digest is '
                    f'not the parent terminal\'s recovered '
                    f'package digest')
        by_sid = {a['segment_id']: a
                  for a in face.get('segments', [])}
        by_hash = {x['hash']: x for x in entries}
        for c in contribs:
            a = by_sid.get(c.get('segment_id')) or {}
            cfe = by_hash.get(c.get('child_fork_ref'))
            cte = by_hash.get(c.get('child_terminal'))
            if cfe is None or cte is None:
                problems.append(
                    f'seq {e["seq"]}: contribution for '
                    f"segment {c.get('segment_id')} names no "
                    f'standing child fork or terminal')
                continue
            if cfe['payload'].get('digest') != a.get(
                    'commitment'):
                problems.append(
                    f'seq {e["seq"]}: child fork manifest '
                    f'digest is not its segment\'s face '
                    f"commitment for segment "
                    f"{c.get('segment_id')}")
            if governed_terminal_of(entries, cfe['hash']) is \
                    not cte:
                problems.append(
                    f'seq {e["seq"]}: child terminal is not '
                    f"the child fork's governed terminal for "
                    f"segment {c.get('segment_id')}")
                continue
            crj = cte['payload'].get('rejoin') or {}
            cpkg = crj.get('package') or {}
            if cpkg.get('recovered') is not True or \
                    c.get('package_digest') != cpkg.get(
                        'digest'):
                problems.append(
                    f'seq {e["seq"]}: contribution package '
                    f'digest is not the child terminal\'s '
                    f'recovered package digest for segment '
                    f"{c.get('segment_id')}")
            child_comp = compositions.get(cfe['hash'])
            if c.get('composition_ref') is not None:
                if child_comp is None or \
                        child_comp['hash'] != c.get(
                            'composition_ref'):
                    problems.append(
                        f'seq {e["seq"]}: composition_ref '
                        f'names no standing composition of '
                        f"the child for segment "
                        f"{c.get('segment_id')}")
                elif c.get('effective_digest') != \
                        (child_comp['payload'].get(
                            'composition') or {}).get(
                                'composed_package_digest'):
                    problems.append(
                        f'seq {e["seq"]}: effective digest '
                        f'is not the child composition\'s '
                        f'composed package digest for segment '
                        f"{c.get('segment_id')}")
            elif child_comp is not None and \
                    child_comp['seq'] < e['seq']:
                problems.append(
                    f'seq {e["seq"]}: a composition stood '
                    f'for the child before this act but the '
                    f'contribution binds its flat package '
                    f"for segment {c.get('segment_id')}")
            elif c.get('effective_digest') != \
                    c.get('package_digest'):
                problems.append(
                    f'seq {e["seq"]}: effective digest is '
                    f'not the child\'s package digest for '
                    f"segment {c.get('segment_id')}")

    verdict = 'NON_MATCH' if problems else 'MATCH'
    print(json.dumps({'verdict': verdict,
                      'chain_entries': len(entries),
                      'chain_head': head,
                      'refusals_entries': len(refusals),
                      'refusals_head': ref_head,
                      'refusals_export': ('REDACTED' if redacted_seqs
                                          else 'FULL'),
                      'refusals_redacted': redacted_seqs,
                      'refusals_anchors': anchors,
                      'governed_forks': governed,
                      'nested_segments': nested_segments,
                      'rejoins': len(rejoins),
                      'compositions': len(compositions),
                      'problems': problems}, indent=2))
    return 0 if verdict == 'MATCH' else 1


if __name__ == '__main__':
    sys.exit(main())
