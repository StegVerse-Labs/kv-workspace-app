# LEG 9 BUILD RECORD — F13 EOS + F07 StegApp faces (kv-workspace-app)

Built directly in-repo by the coordinator seat after the Copilot
branch stood at 0 files for ~3 hours past the supply comment
(precedent: the ecosystem NodeID build, 2026-12-29). This record
states what the build carries, the evidence it stands on, and
exactly what each function's absence window still needs. The
window itself is run by the coordinator seat against the merged
result; nothing in this record claims a predicate discharged.

## F13 EOS — predicates (census §6)

> EOS answers a member act (docket read, vault card, ask) served
> from the app-repo workflow build, VM down.

Built here:

- `WebApp/eos/` already carried the app face's sources; this leg
  brings them current and gives them a repo install path:
  - `run.py` — merged forward: the repo's anchor-route carriage
    (repo-relative `anchor-chain/http`) **plus** the 2026-12-20
    filing-gate cure (`_eos_withhold_check`, injected into `ask()`
    itself) that stood only on the VM copy. Compiles clean.
  - `records.py` — the published-record derivation layer: EOS's
    projections derive from the filed records (chain8374
    manifest/export, SKAP custody projection, chamber docket
    face), each head graded VERIFIED only when its anchor-form
    fold recomputes MATCH against the record's own stated head,
    otherwise REPORTED, with OPEN named where no record stands.
    Mirror mode (`EOS_RECORDS_DIR`, `--sync`) is the
    demoted-mirror form. `records_test.py` proves the fold on a
    fixture: VERIFIED on the true chain, MISMATCH on a tampered
    payload, docket partition, vault card without values. PASS.
  - `conversation/` — the conversational proving instance carried
    whole (`eos_service.py`, `eos.py`, `corpus.json`,
    `test_gen07.py`): per-turn process dispatch over hash-chained
    segments, no state in the service. Verified from the carried
    files in this build: health ok, segment opened, a factual turn
    ADMITTED as RECORD_FACT with its receipt hash, replay CHAIN
    VALID. Its conversational class draws on the B4 seat when one
    answers; the factual class is self-contained.
  - `install.sh` — installs both faces from the checkout; no unit
    path points at a coordinator workspace.

Window still needs: eos + eos-app verifiably down on the VM while
a member act (docket read, vault card, ask) is answered by an
install from this repo on a non-VM surface (or this VM with the
resident units masked, per the standing bracket form), the
records mirror synced from the published records by that install,
and the answer read back from the face's own path.

## F07 StegApp / org chains — predicate (census §6)

> The StegApp face serves from StegVerse infrastructure (repo +
> workflow carriage), VM down, at visitor grade.

Built here — `WebApp/stegapp/`:

- `serve.py` + `stegapp.py` carried whole from the production
  source, with every machine-local absolute path replaced by the
  two install inputs: `STEGAPP_STATE_ROOT` (state layout created
  by `install.sh`; no KV content, custody file, profile, or node
  record is carried in this repo — roots mount at install from
  each holder's own KV record) and `STEGAPP_KV_ASSISTANT_DIR`,
  the parent of the `kv_assistant` package. The anchor act loads
  this repo's own `anchor-chain/anchor_chain.py`. The face fails
  closed at startup, naming the input, when the package is
  absent. `terms/` (the canonical bundle) and `landing.html`
  carried.
- Evidence: `smoke_test.py` — both modules compile; a scan finds
  no `/home/` path in either; launched as a subprocess against a
  fixture state root whose ledgers were initialized by the KV
  package's own install act, the carried face answered the terms
  route and the contacts route. PASS (run 2026-12-29 in this
  build, with the VM's package mounted as the install input).

Window still needs: stegapp-face verifiably down on the VM while
the face serves at visitor grade from an install of this repo on
StegVerse infrastructure, with the production KV roots mounted
from their holders' records (not copied from this VM's disk by
hand — the mount is an install act of the participation surface),
and the org faces read back from the public name.

Named dependency: the `kv_assistant` package itself is F01's
carriage (repo home SV-011/knowledge-chamber, Leg 7). This leg
declares it as an install input rather than vendoring a second
copy that would drift from the chamber's.

## SKAP Vault door (Site #1917 / PR #1918) — where it lands

Not in this repo. The door's surfaces are the stegverse.org front
page and the NodeID page at stegverse.me — Site-repo faces — and
the build already stands there: Site PR #1918 (branch
`copilot/build-skapp-vault-door`, 8 files, +814) carries the
front-page button, the browser-local vault (keys generated and
held on the visitor's device, the vault record replayable from
its genesis receipt), and the KV reflection with the owner's
landing setting per the determination on #1917. Its remaining
acts are Site-side: review/merge of #1918, then the fresh-visitor
verification run the issue names as its discharge. Folding it
into kv-workspace-app would split one surface across two repos;
the app faces here reach the vault through the NodeID page it
stands on.

## Boundaries kept

ST-002: no workflow file added or edited (the repo's three
testflight workflows stand as they were; consolidation is the
owner's deferred item). No private keys, no personal information,
no KV content in the repo. Face-sync: web face and native shell
remain one surface — these directories are the web faces the
shells bind to, changed only through this repo.
