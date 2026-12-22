# StegMessage — the Messaging WebApp, standalone

StegMessage is the StegVerse Messaging WebApp as a standalone, self-contained package, built in the KV Assistant V3 package structure (manifest-bound inventory, hash-verified payload, activation by replay, its own serve-and-test entry point) and integrated with that structure's discipline: the same review entry (`node review.cjs --serve`) verifies this package the way it verifies V3.

It implements the visitor-arrival specification of record (SPEC — Messaging visitor arrival, 2026-12-22):

- **Prepared contact (sender side).** Contacts carries a standing 'New' entry opening the 'New Contact' form. Completing the form in one act provides the visitor link and defines exactly what the arriving NodeID sees on the projection. The label is editable at form time. A prepared contact has exactly two exits: confirmation by the visitor's arrival, or removal by the owner. It is pre-chain.
- **The minted replay.** At form completion a projection proof is minted for one-time use. The visitor arrives at the link, establishes a healthy NodeID for their device, and replays the proof; the replay binds to that NodeID and consumes the proof. A token can be presented again; the minted proof cannot. The replay is the genesis act of the contact's receipt chain, and the same act populates the sender's Contacts with the NodeID, confirming the prepared contact.
- **The Messages Page.** First page after the replay: conversation interface, input at the bottom, projected files at their stated capability (read, or read/write), and the header the specification names: the Healthy Node Status frame on one side, "Generate your Messaging Center" opposite it, carrying the adapter JSON for a visitor's own harness. The harness is an option, never a condition.
- **Dual receipts.** A message is a pair: a send act on the sender's chain and a receive act on the receiver's chain naming the send's hash. Each side leaves holding a receipt the other cannot rewrite.
- **Healthy Node Status** is derived at query time by replaying the local chain and checking the genesis binding. It consumes the front-door mechanism; it creates no second access process beside it.

## Grades

The contact chain stands at Grade One: kept by both parties, each side holding its own chain in its own storage (the package kept locally is the visitor's side; the portable self-contained app is the download that enables it). Grade Two (anchored to the AC) and Grade Three (anchored to the AC and the DCAC, enabling transfers) are the named extensions and are not claimed by this package.

## Bounds

- Transport between two live parties in this standalone form is the records themselves: a send act is presented to the other side and applied as its receive half. Live serving of the projection at the node host is the deployment act that follows this package, not part of it.
- Nothing here passes the F01 absence test or moves serving onto StegVerse.me; those remain the standing offload work.
- NodeID standing in this package is the genesis binding plus chain replay. The anchor-chain recompute of NodeID standing (the 2026-12-22 determination) is the validation act at DCAC anchoring, Grade Three, and is not claimed here.

## Verify

```
node review.cjs            # payload integrity + both suites
node review.cjs --serve    # serve the app face on loopback
```

The manifest's SHA-256 is pinned externally in the filing record for this build; `MANIFEST_SHA256` may be set to check it.
