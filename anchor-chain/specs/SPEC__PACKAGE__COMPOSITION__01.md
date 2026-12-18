# SPEC__PACKAGE__COMPOSITION__01 — Package Composition Across Levels (W-13)

The composition form of the governed fork, assembled from parts
already on the Anchor Chain's record: the governed fork and rejoin
of SPEC__GOVERNED__REJOIN__01, the distributed solving of
SPEC__DISTRIBUTED__SOLVING__01, the custody issuance and
authenticated seal of SPEC__CUSTODY__ISSUANCE__01, and the nested
form of SPEC__NESTED__GOVERNED__FORK__01. No new mathematics.

## 0. The gap this form closes

SPEC__NESTED__GOVERNED__FORK__01 named the bound twice. Section 1:
"the carrier's value unseals the package; package composition
across levels is a later form, not this one." Section 6: "A nested
segment's package composition is not defined: a child fork may
carry its own package under its own carrier, recovered at its own
terminal; the parent's package rides only the parent's flat
carrier."

Under W-12 a nested child's package and its parent's package are
two separate recoveries that never meet. This spec is the later
form: a parent fork's recovered package may be the composition of
its own flat package and the recovered packages of the child forks
its nested segments name, bound on the record by digests an
examiner recomputes from the record alone.

## 1. The declaration

Composition is opt-in, per nested segment, declared on the
parent's face at issuance — the face is where declarations live,
and nothing about composition is decided at solving or recovery
time that the face did not declare.

A governed manifest's nested segment may carry, beside `nested`,
the member `compose: true`. At issuance the segment's face
assignment carries `compose: true` beside `nested: true`. The
declaration is validated at the door, on both issuance paths
(issuer-generated and custody-generated, which share the face
check):

- `compose` on a segment that is not nested is refused:
  GOVERNED_COMPOSE_NOT_NESTED — composition is across levels; a
  flat segment has no child and no child package.
- `compose` present with any value other than true is refused:
  GOVERNED_COMPOSE_MALFORMED.
- The carrier and the governor are never nested (W-12 stands);
  a compose declaration does not change that, and the nested
  carrier / nested governor refusals fire first for those
  segments.

A fork whose face declares no compose segment behaves exactly as
under W-12. Composition changes no disposition, no meter, and no
terminal of any form.

## 2. The contribution rule

A child fork contributes its package to its parent's composition
exactly when the child's own terminal recovered its package —
the module's standing package-recovery predicate, no other:

- the child's governed terminal stands, and
- its rejoin's package record carries `recovered: true` — which
  the existing forms set exactly when the child's set recovered
  and the package digest presented at its solving matched the
  digest its fork face carries.

Every other child contributes nothing: a child that terminated
DENY (its package not recovered), a child that terminated
FAIL_CLOSED (its package not recovered), and a child that
carried no package at all. There is no partial composition
(section 3): a declared contribution that is absent at the
parent's recovery refuses the recovery and names the segment.

A contribution is bound by digests the parent's record recomputes:

- `package_digest` — the child's own package digest, as recorded
  on the child's terminal (the digest its fork face carries).
- `effective_digest` — the child's effective package digest
  (section 4): the child's composed package digest when a
  composition entry stands for the child, else its
  `package_digest`.
- `child_terminal` and `child_fork_ref` — the entries the
  contribution was read from.
- `composition_ref` — the hash of the child's composition entry
  when the effective digest is a composed one, else null.

## 3. The composition act

Composition is a separate act after the parent's terminal, as
disposition and payload recovery are separate in every existing
form: the terminal records the disposition; the composition act
records the composed recovery. Its entry kind is
PACKAGE_COMPOSITION. Presentation: the fork_ref and the
`composed_package_digest` — the SHA-256 of the composed package
bytes, assembled in the recovering custody (section 5). The
package bytes never cross, as no package bytes cross in any form.

The act reads the record, and refuses — on the refusals chain, in
the standing grammar, each refusal naming its failed predicate —
at the first of these that fails:

1. fork_ref malformed: PACKAGE_COMPOSITION_FORK_REF_MALFORMED.
2. fork_ref names no governed SEGMENT_FORK:
   PACKAGE_COMPOSITION_FORK_ABSENT.
3. No segment of the fork's face declares compose:
   PACKAGE_COMPOSITION_NOT_DECLARED.
4. A composition entry already stands for this fork:
   PACKAGE_COMPOSITION_STANDS — one composition per fork, as one
   terminal per fork.
5. The fork stands unterminated: PACKAGE_COMPOSITION_TERMINAL_
   ABSENT — composition reads the terminal; there is nothing to
   compose from yet.
6. The declared contributions, in declaration order (the W-8
   settlement: ordering is declaration order). Each compose
   segment's child is resolved from the record — in the
   distributed solving form, by the child terminal its standing
   submission names; in the joint form, by the child manifest
   digest its face commitment carries:
   - no terminated child stands: PACKAGE_COMPOSITION_CHILD_
     UNTERMINATED, naming the segment;
   - two terminated children carry the manifest digest (joint
     resolution): PACKAGE_COMPOSITION_CHILD_AMBIGUOUS, naming
     the segment;
   - the child's terminal did not recover its package:
     PACKAGE_COMPOSITION_CONTRIBUTION_ABSENT, naming the segment
     and the child terminal's disposition.
7. The parent's own package: the fork face carries none —
   PACKAGE_COMPOSITION_OWN_PACKAGE_ABSENT; the terminal did not
   recover it — PACKAGE_COMPOSITION_OWN_NOT_RECOVERED, naming
   the terminal's disposition.
8. composed_package_digest malformed:
   PACKAGE_COMPOSITION_DIGEST_MALFORMED.

On success the entry's composition body is exactly:

    {fork_ref, terminal_ref, own_package_digest,
     contributions: [{segment_id, child_fork_ref, child_terminal,
                      package_digest, effective_digest,
                      composition_ref} ...],
     composed_package_digest}

with the contributions in declaration order, and the entry's
digest is SHA-256 of the canonical form of that body.
`terminal_ref` is the parent terminal's entry hash;
`own_package_digest` is the parent terminal's recorded package
digest. The presented composed_package_digest is bound by
standing inside the digested body, exactly as a fork face's
package digest is bound by standing on the face: the record
proves which parts composed, in which order, under which
digests; an examiner holding the parts recomputes the composed
bytes and their digest (section 5).

## 4. Recursion

A fork's **effective package** is: its composed package, when a
composition entry stands for it; else the package its terminal
recovered. A parent's contribution from a child binds the
child's effective digest, so a composed child package is itself
the composition its own terminal's recovery produced, and depth
composes in the same rule, to the nesting bound.

Order of acts matters and the record keeps it: a parent's
composition binds the child's effective digest as it stands at
the parent's composition act. A child composition receipted
afterwards does not move the parent's recorded contribution —
the parent's entry stands as written, and a fork that wants the
composed child binds it by composing after the child does.

## 5. The composed bytes and their seal

The composed package is assembled in the recovering custody,
never on the chain. Its bytes are the framed concatenation, in
declaration order:

    frame(own package) || frame(child 1 effective package) ||
    frame(child 2 effective package) || ...

where frame(x) is the 8-byte big-endian length of x followed by
x. Framing makes the part boundaries unambiguous, so two
different partitions of the same bytes never compose to the same
package. composed_package_digest is SHA-256 of those bytes.

When a composed package is itself sealed for carriage, the seal
is the authenticated standard of SPEC__GOVERNED__REJOIN__01
section 4a (landed with SPEC__CUSTODY__ISSUANCE__01): an
HMAC-SHA-512 tag under a tag key derived from the carrier key,
verified before any plaintext is released. A composed package
whose tag fails is not a recovered package under any
disposition. Composition seals nothing on the chain; it records
digests only, as every form here does.

## 6. Composition of the forms

Both issuance paths and both solving forms compose, because the
declaration rides the manifest and the act reads only the
record:

- Issuer-generated and custody-generated faces are identical
  apart from the issuance record, and both carry the compose
  declaration from the manifest.
- A joint parent's contributions resolve from the record, as its
  nested segments solved. A distributed parent's contributions
  resolve by the child terminals its submissions name, as its
  terminal read them.
- A child of either issuance path and either solving form
  contributes under the same predicate (section 2): its own
  terminal's package record decides, nothing else.

## 7. Verification

verify_fork_join extended: every PACKAGE_COMPOSITION entry is
recomputed from the record — its digest from its body; its fork
a governed fork declaring compose on exactly the segments its
contributions name, in declaration order; its terminal_ref the
fork's governed terminal, whose package record recovered the
own_package_digest it names; each contribution's child fork
carrying its segment's face commitment (the child manifest
digest), its child terminal the child's governed terminal,
whose package record recovered the contribution's
package_digest; the effective digest equal to the named child
composition's composed_package_digest when composition_ref
stands, and to the package_digest when it does not; and at most
one composition entry per fork. The witness package's standalone
verifier carries the same checks. A tampered contribution —
an effective digest that is not the child's — is caught by
exactly these recomputations.

## 8. Bounds named

- Composition is a recovery act, not a disposition: it never
  changes a terminal, and a refused composition leaves every
  terminal standing as recorded.
- One composition per fork. A second act is refused, not
  appended.
- The carrier and the governor are never nested (W-12), so
  neither can declare composition; the parent's own package
  always rides its flat carrier, as under W-12 — composition
  adds the children's recovered packages to it, it does not
  move it.
- The joint form's child resolution inherits W-12's bound: two
  terminated children under one manifest digest are ambiguous,
  and the act refuses rather than choosing; the distributed
  form, whose submissions name their children, has no such
  ambiguity.
- No package bytes, composed or otherwise, stand on the chain —
  digests only, as in every form since W-9.

## 9. Demonstration (over the live Anchor Chain)

- A depth-2 composed parent: child C (carrier NONCE, its own
  package) terminates NONCE with its package recovered; parent P
  (carrier ALLOW, flat package, its NONCE segment nested on C
  with compose declared) terminates ALLOW; the composition act
  records P's recovered package as the composition of its own
  flat package and C's recovered package, and the composed bytes
  assembled in custody match the recorded digest.
- A named failure form: child F exhausts and terminates
  FAIL_CLOSED; parent PF, whose nested segment declares
  composition on F, terminates DENY naming the segment; the
  composition act is refused, PACKAGE_COMPOSITION_CONTRIBUTION_
  ABSENT naming the segment — the refusal receipted on the
  refusals chain, PF's terminal standing as recorded.
- Issuance refusals for the declaration's own failure forms
  (compose on a flat segment; a malformed compose value), and a
  second composition act on P refused (PACKAGE_COMPOSITION_
  STANDS).
- A REFUSALS_ANCHOR binding the refusals chain at its new head.
  Chain replay MATCH and fork-join verification clean after all
  of it, and no package plaintext anywhere in the chain file.
