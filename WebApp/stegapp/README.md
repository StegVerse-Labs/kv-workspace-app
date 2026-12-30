# StegApp face (F07 carriage)

The StegApp face origin, carried in the app repo at Leg 9 so its
source and install path no longer live only on the coordinator VM.

- `serve.py` — the face origin: renders StegApp per request from
  the ledgers (Messaging face at `/`, Contacts service at
  `/contacts`, terms bundle and acceptance gate, the org-KV faces,
  the founder attribution surface). Binds 127.0.0.1:8836
  (`STEGAPP_PORT`); the public name (stegapp.stegverse.org) rides
  tunnel ingress + DNS, the same carriage as the other faces.
- `stegapp.py` — the rendering layer inside any KV: replay and
  reconstruction from the KV's ledger alone; a service is a
  registry entry, never a new engine.
- `terms/` — the canonical terms bundle (draft for counsel
  review, as its face states); the binding hash is computed from
  these files at query time.
- `landing.html` — the standing landing page.

**Configuration, no VM paths.** Every root the face reads is
derived from two inputs only: `STEGAPP_STATE_ROOT` (default
`./state`, created by `install.sh`) and
`STEGAPP_KV_ASSISTANT_DIR`, the parent directory of the
`kv_assistant` package — the F01 KV package carriage (repo home
SV-011/knowledge-chamber, Leg 7). Without that package the face
fails closed at startup and names the missing input. No KV
content, custody file, profile, or node record is carried in this
repository; state roots are mounted at install from each holder's
own KV record. The `/anchor-place` act loads the anchor writer
from this repo's own `anchor-chain/anchor_chain.py`
(`STEGAPP_ANCHOR_CHAIN_PY` overrides). The deployment-package
route serves the file at `STEGAPP_PACKAGE_PATH` when one is
mounted under the state root.

**Smoke test:** `python3 smoke_test.py` — compiles both modules,
asserts no machine-local absolute path survives in either, and
(with `STEGAPP_KV_ASSISTANT_DIR` set) starts the face against a
fixture state root and answers the terms and contacts routes.
