# STEGWS entry face — behavior 01

Package for the Build Lanes. This document is the behavior of the StegWS entry face as built. The companion files in this same folder are the source of that face, copied byte for byte from the build. Deck, My KV, Assistant, and Projections are not in this package.

Service: `https://mykv.stegverse.org`. The name is a lookup, never a key. The record stays at the vault.

## Empty state

When this browser has no saved name, the name field is `Demo`. That literal is the only default. It is not a key and it is not written into the browser until a KV is actually opened.

## Automatic lookup

After the window boots, lookup runs once.

- Fresh visit (no saved name): the field is set to `Demo` and `Demo` is looked up without a press of Enter.
- The lookup is `POST /api/recognize` with `{ "handle": "<name>" }`.
- One connected KV, and no other KV in the answer: that KV opens.
- Any other answer: the face lists the KVs. Connected ones can be opened. A disconnected one cannot.

## Saved name wins

A name already saved in this browser wins over `Demo`.

The saved name is `localStorage` key `last_handle`, read at boot. If it is non-empty after trim, the field is set to that name and that name is looked up. `Demo` is not used.

`last_handle` is written only when a KV is opened, or when a first KV is downloaded for a name that has none. A lookup that only lists KVs does not save the name. Signing out clears the open KV and does not clear the saved name, so the saved name still wins on the next visit.

## What `Demo` resolves to

Recognized live on 2026-12-13 (America/Chicago), `recognized: true`, both storage-connected at location `ecosystem`:

| kv_id | kv_class | storage_connected | viewer |
|---|---|---|---|
| MyKV-DEMO | MyKV | true | Owner |
| DevKV-DEMO | DevKV | true | none |

Because the answer is two KVs, the face lists both and opens neither by itself. Tap MyKV-DEMO or DevKV-DEMO to enter.

## Face as built

Phone column, max width of the entry column, charcoal field, brass rule and type. Typefaces loaded by the document shell, not by the face module: Fraunces (display) and Outfit (text), from `https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,520;9..144,620&family=Outfit:wght@400;500;600&display=swap`. Tokens are in `styles.css`.

The face stays up until a KV is open. Before boot finishes, and whenever no KV is open, the entry face is what is shown.

## Companions

Same folder. Sizes and MD5 are of these bytes.

| file | workspace path | bytes | MD5 |
|---|---|---:|---|
| enter.tsx | src/components/workspace/enter.tsx | 9772 | 6444a050a115b05f8c88a6f13e2ad16e |
| app.tsx | src/components/workspace/app.tsx | 465 | 727206ce46fed059ef46cff46bf23f9a |
| ui.tsx | src/components/workspace/ui.tsx | 2258 | 65a9f74b456fa2a140562abf98a1e874 |
| store.ts | src/lib/kv/store.ts | 7266 | e32640ac4ff31c046d7364ff4a1161ad |
| api.ts | src/lib/kv/api.ts | 12722 | d234fd91fdca1ffb12aa0cbaa1180549 |
| types.ts | src/lib/kv/types.ts | 7322 | 3e96b301c47bb16df30c2b7ae092419a |
| styles.css | src/styles.css | 1157 | f5c9a8d424f06ae468817d6d19588df2 |
