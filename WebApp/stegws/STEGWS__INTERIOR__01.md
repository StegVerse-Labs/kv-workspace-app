# STEGWS interior — behavior 01

Companion to STEGWS__ENTRY__FACE__01. This document is the interior that package excludes: the deck after a KV is open, and the panels behind its cards. Companion files in this folder are that source, byte for byte, plus one service read that is not source.

The build source does not name or seed the eleven KVs, and it does not store their chain states. The coordination panel renders whatever `GET https://mykv.stegverse.org/api/workspace` returns.

## Deck order

Nine cards, in this order. Nothing sits between Communications and StegWS. KV Assistant and Projections sit between My KV and Communications. Favs cannot be pinned. KV App Store and Settings & More are fixed and cannot be pinned. Every other card can. Favs has no Open button. Every other card's button reads `Open`.

| # | title | blurb |
|---|---|---|
| 01 | Favs | The apps you live in, pinned by you. |
| 02 | My KV | Your vault's standing, and recording what happens. |
| 03 | KV Assistant | Your vault's own assistant, as an app: off, free, or upgraded, on your terms. |
| 04 | Projections | Views of your record that stand while they replay to it. |
| 05 | Communications | Texts, phone, video, and the acts of other viewers on your projections. |
| 06 | StegWS | Coordination across your KVs: necessity, EOS, and the fee split across branches. |
| 07 | StegBrowser | The native browser. Its open pages are its working set. |
| 08 | KV App Store | Where apps join your deck. The store sells apps, and nothing else. |
| 09 | Settings & More | Settings, terms, and answers — the same for every vault. |

Favs, when nothing is pinned: `Pin any app card, and it stands here.`
Favs panel, when nothing is pinned: `Nothing pinned yet. Pin any app card to keep it here.`
From My KV, pinned containers are labeled `From My KV`.

## My KV

The grid, in order: My Info, Contacts, Photos, Music, Videos, Documents, Files, Transfer, MyVA.

`Long-press an app to pin it to Favs. The container itself is never pinned.`

## Communications

Reach people:

- StegChat — Texts with other KV users
- StegTalk — Voice connections with other KV users
- StegVid — Video connections with other KV users

Projection notifications. Footer, verbatim: `These are exactly the acts of other viewers on your projections, read from the record. There is no separate notification system to sync or clear.`

Empty: `Nothing yet. When other viewers act on your projections, their acts appear here.`

## StegWS — coordination panel

Footer, verbatim: `A question spanning two or more KVs submits a coordination request. The workspace evaluates the necessity from the record, the Assistant expresses it, EOS is born by the expression, and the crossing fee is charged once and split across the branches.`

The panel prints `KVs: ` plus the names joined by comma, `EOS: standing` or `EOS: not born`, and `Chains: interface {interface}, workspace {workspace}`. Uncovered necessity with an empty list: `Necessity uncovered: none standing`. Ask across needs two or more KVs. Tiers offered: E0, E1, E2. Placeholder: `A question no single KV can answer alone`. Buttons: `Ask across`, `Express standing necessity`.

### The eleven, as the service stood

Read 2026-12-13 (America/Chicago) from `GET /api/workspace`. EOS standing. Necessities: none. Fee tiers, microUSD: E0 0, E1 10000, E2 25000. Interface chain MATCH. Workspace chain MATCH. Each KV's replay chain MATCH. Names in the order the panel joins them:

1. CompanyKV-DEMO-STRANGER
2. DevKV-DEMO
3. MyKV-DEMO
4. MyKV-DEMO-DEVICE
5. MyKV-DEMO-LOCATED
6. MyKV-DEMO-MULTI
7. MyKV-DEMO-PORCH
8. MyKV-DEMO-REMOTE
9. MyKV-RIGEL
10. OrgKV-DEMO-MULTI
11. OrgKV-DEMO-ORG

The bytes of that answer are the companion `WORKSPACE__AS__IT__STANDS__2026-12-13.json`. That file is a read of the service, not a file of the build.

## KV App Store

In your deck — this list is not the deck order. It is My KV, KV Assistant, Projections, Communications, StegBrowser.

Coming to the store. Footer, verbatim: `These apps join the store when the capability behind them stands in the SDK. An app appears here as available only when it is real.`

- StegChat — Messaging with other KV users
- StegTalk — Voice connections with other KV users
- StegVid — Video connections with other KV users

These create and use your KV files. Footer: `Files can also be brought into your KV from any other location — that option lives in the My KV app.`

- StegWord — Documents
- StegExcel — Sheets

Settings & More, terms, the same rule in other words: `Apps join your deck only through the KV App Store, and only when the capability behind them is real.`

## Companions

| file | workspace path | bytes | MD5 |
|---|---|---:|---|
| home.tsx | src/components/workspace/home.tsx | 12037 | ed2a3b8b91d81c8c8688f4f28f97ff7f |
| mykv.tsx | src/components/workspace/mykv.tsx | 15094 | 2dd88341dc5013a0f537234ae2d39684 |
| other.tsx | src/components/workspace/other.tsx | 16236 | 6752168479ec728dbf82b67e6fe5b213 |
| projections.tsx | src/components/workspace/projections.tsx | 12403 | 66cf738b192fa9c5619eb01b3cdb74c9 |
| assistant.tsx | src/components/workspace/assistant.tsx | 7231 | fe8f04c8c48897404cafc039431cf7cd |
| types.ts | src/lib/kv/types.ts | 7322 | 3e96b301c47bb16df30c2b7ae092419a |
| WORKSPACE__AS__IT__STANDS__2026-12-13.json | service read, not source | 683 | edd7991fae8ad86371fc3e89d3b68e1f |

`types.ts` is the same bytes as the companion of that name in STEGWS__ENTRY__FACE__01. Deck titles and blurbs live there. `ui.tsx`, `store.ts`, and `api.ts` are the interior's calls and controls; those bytes are already in STEGWS__ENTRY__FACE__01 and are not copied again.
