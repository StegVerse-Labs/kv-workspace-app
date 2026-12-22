# REVIEW — StegMessage standalone package

Entry point, from this directory:

```
node review.cjs --serve
```

`node review.cjs` alone verifies the payload against `manifest.json` (every file's bytes and SHA-256), then runs two suites against the package's own sources:

- **Replay suite** — the full arrival exercise: a prepared contact is minted (the specimen label is Kevin Flint, the first outside visitor), the visitor arrives on a new device NodeID, the genesis act lands, the owner confirms, both sides exchange dual-receipted messages, a projection interaction is receipted, and both chains replay MATCH with the Healthy Node Status derived HEALTHY.
- **Independent suite** — the refusal cases, each named in the exact grammar: a forged proof is refused (`PROOF_COMMITMENT`), a swapped projection is refused (`PROJECTION_DIGEST`), a spent proof is refused on the chain and again on owner confirmation (`PROOF_SPENT`), the removal exit works, and a tampered chain fails its replay at the tampered entry (`hash`).

With `--serve`, the package serves only its inventory files on a loopback URL. Open it with no fragment for the owner face (Contacts, the standing 'New' entry, the New Contact form). Open it with a minted link's `#arrive=…` fragment for the visitor face (arrival, genesis, the Messages Page).

What this review does not establish: live two-party transport (the standalone form exchanges the records themselves), anchor-chain anchoring of the contact chain (Grades Two and Three), serving on StegVerse.me, and the F01 absence test. Each is named in the README's bounds.
