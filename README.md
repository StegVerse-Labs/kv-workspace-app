# KV WorkSpace — native iOS client

SwiftUI client for the KV WorkSpace service at https://mykv.stegverse.org/api.
The app reads standing from the member record, records receipted acts, asks EOS
over that record, verifies projections and coordinates across member KVs.
The service record remains the state; this client does not create a new ledger.

## Build and delivery

- `App/`: SwiftUI sources, Info.plist and asset catalogs.
- `project.yml`: XcodeGen project specification for org.stegverse.kvworkspace.
- `.github/workflows/testflight.yml`: macOS archive, export and TestFlight upload.
- `EOSApp/` and `WorkspaceApp/`: native targets delivered by
  `.github/workflows/testflight-eos.yml` and
  `.github/workflows/testflight-workspace.yml`, respectively.
- `WebApp/eos/`: EOS web source, compiled and packaged by
  `.github/workflows/web-eos.yml` as `web-eos-build-<run_number>`. The artifact
  includes a SHA-256 manifest and run metadata; runtime state remains on the host.
- `WebApp/stegws/`: filed StegWS web source. Its build and delivery workflow
  still require a deployment compatible with its server-side KV proxy.
- [Current build handoff](docs/KV_WORKSPACE_APP_TESTFLIGHT_MIRROR_HANDOFF.md).

The existing app record, bundle ID and App Store Connect API key are already
established. Build resolution is lane work; the principal does not need to
repeat account setup or hand-run failing build commands.

Each run uses the installed Xcode 26.3 / iOS 26.2 SDK, creates an isolated Python
environment for the existing Pillow icon generator, and generates the Xcode
project. It compiles for Simulator, checks export/upload configuration, and
prepares an unsigned arm64 device archive before requesting its GitHub OIDC warrant,
and presents it to the existing SKAP Vault `/ci-release` door with audience
`skap-vault-ci`. The vault binds the warrant to this repository, main and
testflight.yml before releasing the key for that run. The only credential
reference is `SKAP://ecosystem/apple-asc-api-key`, bound `@kv-workspace-ci`.
Key/issuer/team identifiers in the workflow are public identifiers.

Do not add the signing key or a component token to GitHub secrets, source,
artifacts or logs. The released key and temporary vault response are removed
by an always-run cleanup step. Build number uses the Actions run number.

## Current evidence

Runs [46374439233](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46374439233)
and [46412992032](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46412992032)
failed at icon generation because pip targeted externally managed Python.
Runner setup succeeded; signing, compilation and export were skipped.
Commit `862261712152d42beb629c5ad85fe341e3a87685` isolates Python, completes
the truncated export command, restores the upload step and adds credential-copy
cleanup. Local YAML, shell and embedded-Python syntax checks pass.
Run [46416751463](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46416751463)
compiled the app successfully for the iOS Simulator after the iOS16 empty-state
cure in commit `477c2b7d2db9888ec355b65732ca5ab602739597`.
The SKAP release step then refused with `REF_UNKNOWN`; signed archive,
export and upload were skipped, and credential cleanup passed.
GEN02 supersedes the earlier reference-reconciliation diagnosis: the existing
custody owner reports the configured reference and its deposit pair are absent.
The single named owner act is re-depositing the existing .p8 into the existing
vault with the unchanged reference/binding. Build debugging remains lane work.
P8 additionally fixes generated version metadata, checks unsigned device archives,
and selects the current Xcode toolchain and its supported upload options.
[Run 46455875497](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46455875497)
at source b955ae9a2067886e662f0b2e0772486b3ce9ef54 is the current verification run;
its final verdict is recorded in the current handoff after actual observation.
[Structured evidence](evidence/testflight-20261130/build-resolution.json).
No successful signed archive, TestFlight listing, release pair or distribution
is claimed.

Source task KV-WORKSPACE-APP-TESTFLIGHT-001 remains UNBOUND in the native Task
Registry at G353. Its existing registration proposal requires the Registry
owner's actual adoption; no native Goal/COSV, lease or completion is inferred.

GEN02 final observation: run46455875497 passes every pre-custody step, including
unsigned arm64 device archive/build11 and configuration checks. Vault REF_UNKNOWN
then stops signing; signed archive/export/upload are skipped and cleanup succeeds.
Overall run is FAILURE. Resume signing only after the actual existing-owner
deposit receipt; do not repeat successful pre-signing work or infer distribution.


Current continuation: later run46526761136 successfully obtained the existing SKAP warrant release and then failed automatic development archive signing. This supersedes the REF_UNKNOWN remainder above; do not request another key deposit or register a device. Commit3f69599182d62c48391eec24ef116508a97c7b1b archives unsigned and leaves App Store distribution signing to export, as directed by the coordinator. [Run46544191899](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46544191899) is in progress; its actual final outcome will be retained in the current handoff. Source identity remains UNBOUND and full delivery is not yet established.


Observed final outcome: [run46544191899](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46544191899) on exact3f69599182d62c48391eec24ef116508a97c7b1b completed **SUCCESS**. Archive, distribution IPA export, TestFlight upload and credential cleanup passed; org.stegverse.kvworkspace version1.0/build15, upload delivery e7b3d947-f7ee-4ee5-aa33-be2d30da972a. [Structured run evidence](evidence/testflight-20261130/archive-export-run15.json). Actual ASC/TestFlight listing and matching vault chain pair IDs still require the existing owner's readback; complete delivery acceptance is not yet asserted. No repeat upload or key redeposit is requested.


## WorkSpace target workflow placement — 2026-12-01

The supplied WorkSpace workflow is placed exactly at `.github/workflows/testflight-workspace.yml` (12630 bytes, SHA256025b88cf2cb7cfa34b5a9549267df0ec4cfc7ac6d0992dbec383a2da9516ee68). A native compile failure exposed shared App metadata/catalog inclusion; commit68a04d4960e3ab19829d4588a6701c36810631bd excludes those two resources only from StegWorkspace. The existing KVWorkspace target fields and all Swift files are unchanged.

[WorkSpace run46715422388](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46715422388) completed SUCCESS: simulator compile, archive product identity org.stegverse.workspace/version1.0/build2/arm64/iPhoneOS, IPA export, TestFlight upload and credential cleanup passed. Delivery c7b9609f-cf83-46f1-8a3a-507c9a39ae4a. The automatically triggered [first-app regression run46715422478](https://github.com/StegVerse-Labs/kv-workspace-app/actions/runs/46715422478), build22, also passed through upload/cleanup. [Structured evidence](evidence/workspace-workflow-placement-20261201/actual-run-evidence.json).

Both actual events are push. The original requested one-time workflow_dispatch remains for an existing Actions-capable lane, or explicit original-owner acceptance of the successful push evidence. Current connector has no dispatch action; CLI and browser provide no authenticated dispatch route. No user credential relay or repeated key deposit is required. Full source-contract discharge, native registration, independent ASC listing/vault-chain receipt and app runtime are not inferred. Source task WORKSPACE-WORKFLOW-PLACEMENT-001 remains a registration proposal at observedG353. See [the current placement handoff](docs/WORKSPACE_WORKFLOW_PLACEMENT_MIRROR_HANDOFF.md) for the exact remedy and claim release references.
