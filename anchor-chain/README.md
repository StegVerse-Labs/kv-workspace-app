# Anchor service

Append-only hash chain of digest anchors (`anchor_chain.py`), served by the
EOS app under `/anchor/*`.

## Refusal record (W-5, landed 2026-12-08)

The issuance chain (`state/chain.jsonl`) records issuances only. Since the
W-5 landing, every refusal `issue()` returns is first appended to a
companion refusal chain (`state/refusals.jsonl`, same canonical hashing,
`replay_refusals()`), under the issuance lock, before the refusal response
returns. Each refusal entry binds the request as presented, the exact
failed predicate returned to the caller, and the issuance head and entry
count the determination was made against; the refusal response carries
`refusal_receipt {seq, hash}` citing the entry. Public read surface:
`GET /anchor/refusals` (listing + replay verdict) and
`GET /anchor/refusals/replay` (verdict only).

The refusal chain begins at the landing. Refusals before the landing were
not receipted and are NOT backfilled; the historical record stands as it
was (the live seq-32 refusal's record remains the barrier fixture trace in
`fixture-race/`).

Attribution, recorded as part of the cure: gap located by external
examination — David Sheehan (MethodOS), by his question of 2026-12-08 on
anchor entry 32 (where the second request appended nothing, where is its
refusal receipt preserved). The same attribution rides in the first
refusal entry's payload as the `gap_attribution` field.

## Segment closes (W-7, landed 2026-12-10)

`issue_segment_close(segment_id, segment_head, span_first, span_last,
prev_close, purpose='', ...)` anchors the close of one segment of
another chain — the ephemeral segment-anchored build form (SDK Demo
Library #611; BYOC's build unit, #609). The close is an issuance whose
digest is the segment head, with the segment face (segment_id, span,
span_count, prev_close, purpose) bound into the entry. Well-formedness
is enforced at the door (a close missing a face field is refused, never
anchored malformed); prev_close continuity within a segment_id's close
sequence and one-close-per-head are enforced at the commit boundary,
inside the append lock. Refusals are receipted through the W-5 record
like every other refusal. Specimen: `fixture-segment/` — a two-segment
ephemeral build closed at anchor seq 65–66 (standing NONE, insider
specimen), its three refusal cases at refusal seq 2–4, and its evidence
package (segment receipts + both close anchors) replaying MATCH with
the build dissolved. The HTTP route for closes rides the EOS app's repo
carriage (the face-sync cure), not a local face edit.

## Fork-join (W-8, landed 2026-12-16)

The fork-join form: one anchored receipt that generates 2 or more
segments from the same act, receipted activity on all segments, and a
rejoining of those segments into one at the final receipt anchor.
`issue_fork(digest, segments, ...)` anchors the generating receipt
(kind SEGMENT_FORK); its face declares the whole expectation — 2 or
more distinct segment_ids with purposes. A fork of one segment is
refused at the door (FORK_SEGMENT_COUNT_LT_2). A segment close may
carry `generation_ref` naming its fork (`issue_segment_close(...,
generation_ref=...)`): the reference is determined at the commit
boundary (the fork stands and declared that segment_id, else
SEGMENT_GENERATION_ABSENT / SEGMENT_NOT_DECLARED_BY_FORK), rides on
the close's face, and the close's back_reference names the fork entry.
`issue_rejoin(fork_ref, closes)` anchors the final receipt (kind
SEGMENT_REJOIN): its digest is SHA-256 of the canonical form of
exactly {"fork_ref", "closes"}, recomputable from the closes alone,
and it names exactly the declared segments' closes — each segment's
latest close under the fork — in the fork's declaration order. An
unclosed declared segment is named by the refusal
(REJOIN_SEGMENT_UNCLOSED); there is no partial rejoin, and one rejoin
stands per fork. `verify_fork_join()` replays the structure over the
chain (generation references, declaration membership, rejoin digests,
the partition of closes). The declaration is exact and the rejoin
order is declaration order (the spec draft's defaults:
ANCHOR__FORK_JOIN__SPEC__DRAFT section 6). Specimen:
`fixture-fork-join/` — an ephemeral two-segment act forked at anchor
seq 81, closed at seq 82–83, rejoined at seq 84 (standing NONE,
insider specimen), its six refusal cases at refusal seq 6–11, the
evidence package replaying MATCH with the build dissolved. HTTP
routes for the fork and rejoin ride the EOS app's repo carriage, as
the segment-close route does — not a local face edit.
