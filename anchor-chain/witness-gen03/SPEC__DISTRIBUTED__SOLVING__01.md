# SPEC__DISTRIBUTED__SOLVING__01 — The Distributed Solving Form

Extension of SPEC__GOVERNED__REJOIN__01 (2026-12-17). Rigel's
direction, 2026-12-17 02:51 CST: of the three remainders named at
the governed build's close, start with the distributed solving
form.

## The gap it cures

The joint form (W-9) takes all six keys in one call. At the moment
of solving, the keys therefore stand together on one endpoint, and
a compromise of that endpoint at that moment reaches all six. The
chain at rest carries no key material (verified byte-wise at the
W-9 run); the co-location at the solving is the remaining exposure.

## The form

A governed fork declares its solving form on its face: `joint`
(the W-9 form) or `distributed`. The forms do not mix: the joint
rejoin refuses a distributed fork, and submissions are received
only by a distributed fork.

Under the distributed form, no key is ever presented anywhere.

1. **Submission.** Each segment's value is computed inside its own
   custody, from its key, at the depth its close declares
   (span_count + 1), and submitted on its own receipt: a
   SEGMENT_VALUE entry carrying the fork reference, the segment_id,
   the value, and the value's commitment (SHA-256 of the value).
   The value is public from its receipt on; its key is spent
   producing it. The carrier's submission additionally presents
   the digest of the package it unsealed in its custody.
2. **Finality.** A submission is final for its segment. A second
   submission for the same segment of the same fork is refused
   (SUBMISSION_SEGMENT_ALREADY_SUBMITTED): a resubmission would
   mean the key was used twice.
3. **Order.** Submissions arrive in any order. The governor's
   meter does not run on arrival; it replays over the closes in
   declaration order at the terminal, so arrival order cannot
   change the outcome.
4. **Terminal.** `issue_distributed_terminal` reads only the
   record: the face, the closes, the submissions. No key and no
   value is presented to it.
   - If the closes determine exhaustion (their required work
     exceeds the derived budget), the terminal is FAIL_CLOSED,
     receipted as soon as it is determined, carrying the standing
     submissions and naming the segments never submitted.
   - Otherwise the terminal waits on the complete submission set;
     an early call is refused, naming the missing segments, and
     changes nothing.
   - With the set complete: every value against its face
     commitment, the carrier's package digest against the face
     digest. All match: the set is recovered, the disposition is
     the carrier's, the package recovered. Any mismatch: DENY,
     naming the mismatched segments, the package not recovered.
5. **Terminality.** After the terminal stands, submissions are
   refused (SUBMISSION_TERMINAL_STANDS) and a second terminal is
   refused, as in the joint form.

## What a compromise now reaches

One custody holds one segment's key. A compromised custody yields
at most its segment's value before the act, and producing that
value is itself the dissipation: the act receipts whatever was
done. The terminal act and the verifier hold no keys at any point;
verification of a distributed terminal checks the submissions
against the face, the closes, and the meter, from the record
alone.

## What it does not change

The disposition set, the value construction, the commitments, the
governor and its derived budget, the carrier, the three terminal
dispositions, and the refusal discipline are the W-9 forms,
unchanged. The terminal entry is the governed SEGMENT_REJOIN,
carrying `solving: 'distributed'` and the submission hashes inside
its digest.

## Demonstration (fixture-distributed-solving/run_demo.py)

Three distributed forks over the live Anchor Chain. Custodies are
separate holders in the script; each key is destroyed at its
submission.

- **Fork D** (carrier ALLOW, sole-instance package): submissions
  in scrambled arrival order; a terminal call made after three of
  six submissions refused, naming the three still missing; the set
  completes; terminal ALLOW, package recovered.
- **Fork E** (carrier NONCE, package): one segment submits a value
  computed from a wrong key; a duplicate submission refused first;
  terminal DENY naming that segment, package not recovered.
- **Fork F** (carrier ALLOW, one segment closed at span 7 against
  a declared 3): the closes alone determine exhaustion; two
  submissions stand; the terminal is FAIL_CLOSED naming the
  unsolved segment and the four never submitted; a late submission
  refused, the terminal standing.
