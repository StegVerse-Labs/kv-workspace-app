# SPEC__NESTED__GOVERNED__FORK__01

The nested form of the governed fork (W-12), assembled from parts
already on the Anchor Chain's record: the governed fork and rejoin
of SPEC__GOVERNED__REJOIN__01, the distributed solving of
SPEC__DISTRIBUTED__SOLVING__01, and the custody issuance of
SPEC__CUSTODY__ISSUANCE__01. No new mathematics. A segment of a
governed fork may itself be a governed fork: the subroutine form,
in which a routine is a child fork whose terminal disposition is
its return value, born when a crossing needs a disposition it
cannot produce flat, and closed when its rejoin closes.

Principal's framing, 2026-12-17 03:19-03:23 CST: the algorithm can
be as complex as needed, depending on the return; any combination
of the six segments could themselves generate a similarly anchored
fork; routines and subroutines and even programs are born out of
necessity and rejoin as a closed rejoin. This is the area where
Diathesis is meant to live.

## 1. The nested segment

A governed manifest's segment may carry, beside segment_id,
disposition, and declared_span, a `nested` member whose value is a
complete governed manifest (the child manifest), itself well-formed
under SPEC__GOVERNED__REJOIN__01 section 1, recursively: a child
segment may itself be nested, to a form bound of 32 levels
(GOVERNED_NESTING_TOO_DEEP past it).

Two segments may not be nested:

- the carrier (GOVERNED_NESTED_CARRIER) - the carrier's value
  unseals the fork's package; package composition across levels is
  a later form, not this one;
- the FAIL_CLOSED segment (GOVERNED_NESTED_GOVERNOR) - the
  governor meters its own level; its solving is never delegated.

A nested segment has no key. Its face assignment is derived from
the child manifest alone:

- commitment: the child manifest's digest (SHA-256 of its
  canonical form - the child's act digest, computable anywhere the
  manifest is held);
- key_id: the first 16 hex chars of that digest;
- depth: declared_span + 1, as for a flat segment.

## 2. The span identity

A child fork's full work is determined by its manifest: the sum of
its six depths (declared_span + 1 over all six segments, the
governor's solving included - unmetered at its own level, counted
by its parent). A nested segment's declared_span must equal the
child's full work minus one (GOVERNED_NESTED_SPAN_MISMATCH,
naming both figures). The parent's face commitment binds the whole
child manifest, so the child's declared spans cannot drift after
the parent is issued.

A nested segment's close declares, in its span_count, the child's
actual work minus one, read from the child terminal's spend record
once the child has terminated: the full work for a recovered or
denied child, exactly the child's budget for an exhausted one. The
parent's meter counts the nested segment's required work as
span_count + 1 from its close, exactly as for a flat segment: the
subroutine's dissipation is counted by its caller, in the same
units, on the same meter.

## 3. The return

The child fork is issued and terminated on the same chain, by the
ordinary forms (either issuance, either solving - the forms
compose per level). The segment's presented value at the parent's
solving is the child terminal entry's digest. The segment matches
when all three hold:

- the child terminal's fork carries the manifest digest the
  parent's face commitment names;
- the child terminal's disposition equals the segment's declared
  disposition - the subroutine's return, in the only vocabulary
  the form has;
- the child terminal's recorded work equals the segment's
  required work from its close.

A child that terminates FAIL_CLOSED therefore presents FAIL_CLOSED
to its parent's set: a disposition, not an error. Where the
segment declared another disposition, the parent's set does not
recover and the parent terminates DENY naming the segment. The
control boundary propagates as a value.

## 4. Solving

Joint form: no key is presented for a nested segment (a presented
key for one is refused, GOVERNED_NESTED_KEY_PRESENTED); the
solving resolves the segment from the record. If the meter
exhausts at or before the nested segment, the terminal is
FAIL_CLOSED and no child is needed - exhaustion is determined by
the closes alone, as in every form. If the meter reaches the
segment within budget and no terminated child stands, the solving
does not begin and nothing is dissipated
(GOVERNED_NESTED_CHILD_UNTERMINATED); if two terminated children
carry the same manifest digest, the solving likewise does not
begin (GOVERNED_NESTED_CHILD_AMBIGUOUS) - the distributed form,
whose submission names its child, has no such ambiguity.

Distributed form: a flat value submission for a nested segment is
refused (SUBMISSION_SEGMENT_NESTED). The nested submission
(submit_nested_segment_value) receipts a SEGMENT_VALUE entry
naming the child fork and its terminal; its digest is SHA-256 of
the canonical form of exactly {fork_ref, segment_id,
child_terminal}, and its commitment is the parent's face
commitment for the segment. The terminal act then reads the child
terminal from the record, as it reads every value.

Custody-generated issuance composes unchanged: contributions cover
exactly the flat segments (a contribution naming a nested segment
is refused, GOVERNED_CONTRIBUTION_NESTED); a nested segment's face
assignment is assembled from its child manifest, and no custody is
asked for a key that does not exist.

## 5. Verification

Verification is recomputation from the record, recursively. A
parent terminal's nested segment verifies by locating the child
terminal it names (in the recovered set, by its digest; in a DENY,
by the presented commitment of that digest; in a distributed
terminal, by the submission's named terminal) and checking the
three conditions of section 3, the span identity of section 2
wherever the segment solved, and the child terminal's own
verification, which verify_fork_join already performs for every
governed terminal on the chain. The nesting adds no trust: each
level's proof is its own subtree of receipts, and the fold that
checks the parent checks the child by the same rule.

## 6. Bounds named

- The carrier and the governor are never nested (section 1).
- A nested segment's package composition is not defined: a child
  fork may carry its own package under its own carrier, recovered
  at its own terminal; the parent's package rides only the
  parent's flat carrier.
- Nesting depth is bounded at 32 levels as a form bound, in the
  same spirit as GOVERNED_SPAN_MAX: a manifest is a finite object
  and the bound is far past any demonstrated need.
- The joint form's child resolution is by manifest digest; two
  live children with identical manifests make a joint solving
  ambiguous by design, and the refusal names it rather than
  choosing.
