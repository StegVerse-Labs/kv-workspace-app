# SPEC — The Governed Rejoin (W-9)

Assembly specification, 2026-12-17. This spec introduces no new
mathematics. Every part below already stands derived, demonstrated, or
running in the ecosystem; the spec fixes their seats and the
composition order. The build is an instantiation of this spec against
the existing anchor module (`anchor_chain.py`, W-8 fork-join form).

## 1. Parts and where each already stands

1. **The disposition alphabet** — NOT_ALLOW, ALLOW, NOT_DENY, DENY,
   NONCE, FAIL_CLOSED: the Transition Table's complete disposition
   space. FAIL_CLOSED already receipts on live chains (SKAP signing
   chain, router chain).
2. **The fork-join skeleton** — SEGMENT_FORK declaring segments,
   SEGMENT_CLOSE carrying generation_ref, SEGMENT_REJOIN recomputed
   from exactly the declared closes, no partial rejoin: W-8, live on
   the Anchor Chain at entries 81–84, independently recomputed.
3. **Keyed segment interiors** at a resolution specified on the
   segment's leading edge, SHA-256 and SHA-512 both demonstrated:
   keyed-segment runs 001 and 002, Anchor Chain entries 87–96. The
   key's own hash creation counts in the generation cost (principal's
   ruling, 2026-12-17).
4. **The counted-work accounting** — hash operations at the segment's
   resolution as the unit of cost: the measure both keyed runs used.
   Dissipation and exhaustion below are denominated in it.
5. **The manifest** — the wrapper that determines paths, allowances,
   and budgets (standing form from the interlacing determinations,
   2026-12-16). Exhaustion is derived from the manifest at the
   attempt, never declared as a static figure.
6. **The governor pattern** — one member metering the others' rate:
   EOS's seat over the Build Lanes, here at segment scale.
7. **Commitments and matching by recompute** — the chain's own
   construction; closes already prove interiors by it.
8. **Terminal receipts and the refusal grammar** — standing
   (failed_predicate, exact reason, refusals receipted on their own
   chain before the response).

## 2. Definitions

- **Disposition assignment.** At key generation, the fork deals the
  complete disposition space across its six segments, one member per
  segment, each segment sealed under its own ephemeral key. Six
  segments is the complete space and the highest form of compute;
  one segment is the minimum and the lowest form. This spec builds
  the complete form.
- **Disposition value.** For segment *i* with key *k*, act digest
  *A* (the fork's manifest digest), and depth *d*:
  `x1 = HMAC-SHA-512(k, canon{A, segment_id, disposition})`, then
  `x(j+1) = SHA-512(x(j) ‖ segment_id)`; the value is `x(d)`.
  The value is computed only by performing the *d* operations.
- **Depth.** `depth(i) = span(i) + 1`, where span is the segment's
  entry count and the +1 is the key's hash creation (part 3 above).
  At generation, span is the manifest's declared span; at the
  attempt, span is the span the segment's close actually carries.
- **Commitment.** `SHA-256(value at declared depth)` — the value at
  the chain's resolution, carried on the fork face. Values stay
  sealed under the keys until the solving; after the solving they
  are spent and stand in the clear on the terminal receipt.
- **Key dissipation.** The computation of the solution that reaches
  a key's assigned disposition. The dissipation is the energy
  (counted work) that calculation requires. All six dispositions
  are calculated simultaneously — one joint computation on one
  shared meter — and the attempt dissipates all six keys whatever
  its outcome. A key stands undissipated, its unknowns whole, until
  the solving; its lifetime ends at its dissipation by definition.
- **The governor.** The segment assigned FAIL_CLOSED regulates the
  budgeted energy for the other five calculations. Its budget is
  derived at generation from the manifest:
  `B = Σ depth(i)` over the five non-governor segments, at declared
  spans. The governor distributes compute to the five so that its
  budget is used exactly at the moment all five solve. NONCE is
  metered at the same cost as any other member; indeterminacy is
  not a discount.
- **Exhaustion.** At the attempt, each segment's required work is
  derived from its close as it stands. If the five's total required
  work exceeds the governor's budget, the meter reaches zero with
  a segment unsolved: exhaustion. Derived every time from the
  manifest and the closes; never a declared figure.
- **The carrier.** One segment, named on the fork face, carries the
  actual data package, sealed in its interior under its key. The
  rejoin's shape is characterized by the carrier's disposition: the
  package arrives standing as whatever carried it, because its
  release is the solving of that disposition. The fork face also
  declares whether the package is **sole-instance** (a failed
  attempt destroys the only copy) or a carriage copy.

## 3. Act forms

### 3.1 Governed fork (SEGMENT_FORK, fork.form = "governed")

Issued from a manifest `{task, resolution, segments[{segment_id,
disposition, declared_span}], carrier, sole_instance}`. The entry's
digest is `SHA-256(canon(manifest))` — the act digest the values
bind. The face carries, in the clear: per segment, its segment_id,
its disposition label, its declared span, its depth, its key_id
(SHA-256 of the key, a fingerprint — never the key), and its
commitment; the carrier's segment_id; the sole-instance
declaration; the package digest `SHA-256(package)` when a package
is carried; the governor's segment_id and derived budget with its
derivation rule. Keys are generated inside issuance and returned
to the caller once; the chain never sees them.

Face predicates: exactly six segments; the dispositions are
exactly the complete set, each once (so exactly one governor);
declared spans positive integers; the carrier names a declared
segment.

### 3.2 Closes (SEGMENT_CLOSE, unchanged W-8 form)

Each segment's interior is folded at SHA-512; the close binds
`SHA-256(SHA-512 head)` as its digest and carries generation_ref
naming the governed fork. Closes prove interiors, as in W-8.

### 3.3 The governed rejoin attempt

Presentation: the fork_ref, all six keys, and the recovered
package's digest when the fork carries a package. The solving
begins only when all six keys are presented; an attempt missing a
key is a malformed presentation, refused on the refusal grammar,
dissipating nothing, the fork unterminated.

The solving runs on the governor's meter, in declaration order
(the meter is joint; order fixes only which segment is named
unsolved at exhaustion, so an examiner replays the same name).
Each non-governor segment draws its required work from the
budget. The governor's own value is computed after the five,
its work counted separately, not metered.

### 3.4 Terminal dispositions — exactly one per fork

Every solving terminates in one main-chain SEGMENT_REJOIN entry
(form "governed"), carrying the closes, the spend record, and the
single joint dissipation record naming all six key_ids:

- **The set recovered** — all five solved within budget and all
  six values match their commitments, and the presented package
  digest matches the face: the rejoin stands. Its disposition is
  the carrier's disposition, which characterizes it. The entry
  carries the six values in the clear and the package marked
  recovered.
- **DENY** — all five solved within budget, and at least one
  presented value does not match its commitment (or the package
  digest does not match): a determination on presented values.
  The entry names each mismatched segment, the presented values'
  digests against the commitments, and the package marked not
  recovered. The keys are dissipated; there is no second attempt.
- **FAIL_CLOSED** — exhaustion: the meter reached zero with a
  segment unsolved. The entry names the unsolved segment, the
  spend per segment against the budget, and the derivation
  (required work from the closes, budget from the manifest).
  This is the control boundary of the rejoin, and the entry is
  the fork's final anchor.

A plain W-8 rejoin presented for a governed fork is refused:
REJOIN_GOVERNED_FORM — the commitments would otherwise be
decoration. A second governed attempt on a terminated fork is
refused: the terminal stands.

## 4. Verification

`verify_fork_join` extended: for governed forks, the face carries
the complete set exactly once; terminal uniqueness holds across
both rejoin forms; a success entry's values hash to the face's
commitments and its disposition is the carrier's; a DENY entry
presents at least one digest differing from its commitment; a
FAIL_CLOSED entry's spend replays against the closes' required
work and the face's budget to the same unsolved segment. All
recomputable from the record without the keys.

## 4a. Hardening amendments (2026-12-17, landed with the build's first review)

1. **Work bound.** No governed act may be made to perform
   unbounded counted work. A manifest declaring a span greater
   than GOVERNED_SPAN_MAX (100000) is outside the form and refused
   at issuance. A close carrying a span beyond the bound is not
   computed past it: for a metered segment the meter already
   bounds it; for the governor's own segment, whose computation is
   unmetered, the solving terminates FAIL_CLOSED at the bound
   (spend state `beyond_depth_bound`, the governor named
   unsolved), and verification accepts exactly that form.
2. **Authenticated package seal.** The demonstration sealed its
   packages with a SHA-512 keystream XOR, which carries no
   integrity tag. That is a demonstration form, not the standard.
   The standard seal is authenticated: the sealed bytes carry an
   HMAC-SHA-512 tag computed under a tag key derived from the
   carrier key, and the tag is verified before any plaintext is
   released. A package whose tag fails is not a recovered package
   under any disposition.

## 5. Demonstration (over the live Anchor Chain)

Three governed forks, SHA-512 interiors throughout:

- **Fork A** — carrier ALLOW, sole-instance package. A plain
  rejoin is attempted first and refused (REJOIN_GOVERNED_FORM);
  a key-missing attempt is refused, dissipating nothing. The
  governed attempt with all six keys: spent equals budget exactly
  at completion, the set recovers whole, the package is
  recovered, terminal disposition ALLOW. A second attempt is
  refused; the terminal stands.
- **Fork B** — carrier NONCE, one wrong key presented: all five
  solve within budget, one value mismatches, terminal DENY
  naming the segment; the package is not recovered.
- **Fork C** — carrier ALLOW, one segment closed longer than its
  declared span: required work exceeds the governor's budget,
  terminal FAIL_CLOSED at exhaustion naming the unsolved
  segment — the carrier itself solved, and its package is still
  not recovered, the set having failed around it.

Chain replay MATCH and fork-join verification clean after all
three, and no key material anywhere in the chain file.
