# EOS — Build Lanes v2.0 design decisions landed in the app

Decided by Rigel Randolph in conversation, 2026-12-08 evening
(CST), and landed in this app the same evening. The implementing
module is `v2_surface.py`; the query-side enforcement and
receipt blocks are in `query_surface.py`; the definitions EOS
speaks for these decisions are in `definitions.py`; the doors
are in `run.py` (`/deck.json`, `/save-locally.json`,
`/cards/select`, `/cards/proceed`, and the spend fields on
`/query`).

## 1. Routing is grammar, not conversation

A capability boundary produces its standard output — the
predicate named, the work re-issued to the capability that
holds it — never an escalation to the principal. There is no
transition in the work lifecycle that ends at the principal.
Selection is a lookup against standing records (eligibility at
the item's head; the chamber's measured performance rows), not
a deliberation per incident. Specimen of the old shape,
2026-12-08: a coordinator presenting its own surface limit as
a gate on fleet work, with the principal as the key; the cure
was the standing rule (RETURN-TO-LANES-001) applied by filing,
not a new rule.

## 2. Locator first — §14 applied to questions

A query is first asked at the cheapest resolution: where does
the answer stand. The keyless layer (StegVerse AI and the
local models) runs the locator pass wide and examines the
arbitrators — the lanes' ratings folded from measured
performance rows. Metered lanes are called only at the
located surface, at the resolution the act requires; answers
assemble as positions under the matter; disagreement descends
into the mismatching segment alone (the second effort), never
re-running the whole query. Every query answer carries its
routing block on its face.

## 3. The query spend limit is what the user has paid for

Each user's query has a spend limit being the amount they
have paid for (the tier amount for the window, drawn at the
ratified metric). It should rarely bind in one query, because
the locator pass runs at keyless cost; deep metered spend in
one query is the rare case the money exists for. When the cap
binds it binds fail-closed and receipted: landed work stands,
the unexplored remainder is named, nothing is silently
truncated. A query that burns its whole envelope without a
determination is a drain specimen against the routing layer —
it grades the scoping, not the person who paid. Enforcement
sits at the admission of a priced act: a declared draw above
the paid limit is refused on the query-refusal chain
(`query_spend_exceeds_paid_limit`, remainder named). This
surface performs no priced acts at its current grade, so its
own draw is zero and stated as such; binding settled payments
to the envelope is the standing audit remainder R-3.

## 4. Save Locally

A simple card in the EOS deck. Selecting it prompts EOS to
explain, in chat, using a KnowledgeVault on the user's
preferred storage: EOS maintains its memory of all
interactions within the storage location the user chooses —
their data on their storage. By the user's choice this is the
first use of the SKAP Vault to access that storage location,
spelled out clearly for the user before they proceed; the
user may instead elect to maintain their own credentials and
provide EOS access. EOS holds no credential under either
door. The election, the grant, and any revocation are
receipted; the consent dialogue itself is usage and lands in
the user's chain. Disconnect the vault and EOS is amnesiac
about the user by construction. Query and spend receipts
dual-write into the user's usage chain, so the spend cap is
verifiable from the user's side. The first entry written to
the user's storage is the configuration act itself.

## 5. Cards unlock capabilities

Perplexity's card picture, as discussed: any KV capability
can be unlocked through the deck simply by selecting its
card. Selection is ingress — free, unconditional, executing
nothing. It opens the EOS chat, where EOS responds with the
details (what the capability does, its price and terms, what
credential it needs and through which door, what will be
written and where) and asks the user to proceed or not. The
answer is the governed act: proceed executes and receipts;
not changes nothing, the decline receipted. An unlock reveals
the cards the capability makes possible. A card the user's
standing cannot open yet stays visible and sealed with its
terms on its face. Save Locally is the root card.

## 6. One awareness, tailored primary screens

Landed by Rigel 2026-12-08 20:07 CST, on the containment
census (CENSUS__KV__STEGWS__CONTAINMENT__01.md): each app —
the browser apps included — reflects nearly the same
awareness and capability for the user, whichever app they
are physically engaged in. Awareness (the user's standing,
derived at query time from the one record) and capability
(the same governed acts) belong to the record, not to the
app. The difference between apps is the primary interface
screen: each surface puts first what its purpose is, and
the rest of the capability stands behind it. Effect on the
census remainders: RM-1, RM-2, RM-6, and RM-7 are not
exclusions — the standalone shells, the native client,
StegBrowser, and per-surface presentation options are
presentations over the same record, each with its own
primary screen; the install question dissolves (every door
opens onto the same record, primary screen forward), and
per-surface pins/options are presentation state, not
capability differences. The cards in EOS are one surface's
form of the same rule: EOS's primary screen is the
conversation, so capability arrives there as unlockable
cards.

## 7. The remainders settled in principle

Landed by Rigel 2026-12-08 20:23 CST, walking the census
remainders and the standing items:

- Device-signal door: settled by §6. Each app initiates the
  acts of the other two within its own framework — initiation
  is mutual across the surfaces, so a device signal enters
  through whichever app is engaged. No separate ingress door
  is built; the act door every surface already holds is the
  door.
- Demo-first entry: there is no unstanding demo. Standing is
  established upon opening the app. Each download has a price
  (MyKV and StegWS carry their ratified prices), and the
  purchase price converts at the standing rate into native
  StegCoins, which enable demo mode and stand as the user's
  balance for all receipted acts. The purchase is the first
  funding of the envelope; demo mode spends from it like any
  other act.
- The API-lanes parameters are derivations, not named
  constants. The operative price is the established average
  price per unit across the lanes actually selected — the
  fleet-wide average stands as the base, a selection of only
  expensive lanes derives a higher average — and the derived
  average must include margin. Census and suspension read
  from that derived price.
- R-3 reformulated: lane selection by expectation of cost is
  itself part of how the allotted StegCoin is spent. Each
  tier already contains its established number of lanes
  (1 / 3 / 5 / 10 / up to 25 across K0–K4); the tier's
  allotment depletes by the selected lanes' receipted acts at
  the derived average price, and expensive lanes spend the
  allotment faster. The envelope is therefore spent by
  selection and act together, not by declaration alone.
- Spend visibility, in the same display grammar as the
  StegNeuro signal bars: a bar at the top of all lanes shows
  actual spend available, scaled 0 to the tier's amount. A
  second bar shows purchased, non-expiring StegCoins held as
  additional capability, measured in units of one full tier
  amount and presented in multiples from 2X to 5X, with 5X
  the tier amount as the maximum the bar presents.

## 8. Nothing hidden

Landed by Rigel 2026-12-08 20:24 CST, as the test every
surface in this design is graded against: everything clear —
nothing hidden, and nothing behind a litany of menu choices.
Standing, spend, terms, and seals read from the face: the
price before the act, the bars at the top, the terms on the
card, the refusal with its predicate. A surface that makes
the user dig through menus to learn their own standing has
failed the design, whatever else it does.

## 11. Notifs — the Activity card

Landed 2026-12-09, on the specimen Rigel supplied the same
night: three screenshots of Mistral's Knowledge onboarding,
whose centerpiece is an "Activity log" card. The pattern is
adopted as a three-card mapping, in EOS terms:

- **What happened.** The Activity card's face is the app's
  own recent record in plain language — a "Recent" list,
  newest first, capped at a readable count: a query asked
  and how it stood (answered from a determination, answered
  from the definitions, still open, answered off-record), a
  query refused (the refusal itself on the record, its
  predicate underneath as evidence), a card proceeded on or
  declined, a vault stood up or connected, a priced act
  with its price. Hashes, sequences, and replay verdicts
  ride underneath as evidence fields in the JSON, never as
  the headline text — the §8 test applied to the log
  itself, and the same ruling as the continuity-search UX:
  plain language leads, evidence underneath.
- **What stands.** Standing items ride the same face, not
  buried behind a further door: the count of open matters
  in the Knowledge Chamber, and the standing reopening
  conditions carried by the continuity-search service
  (GET /reopening/match, the standing bucket) — the
  questions and conditions that are waiting, stated while
  the user is looking at what already happened. A leg that
  does not answer is named unavailable on the face with its
  failed predicate (continuity_search_unreachable:<class>),
  never silently omitted.
- **Control.** The user can dismiss the card — Mistral's
  second card ("You're in control") translated into a
  governed act. Proceeding on the Activity card receipts
  the dismissal on the app chain (and in the user's usage
  chain when Save Locally stands) and removes the card
  from the default deck view until new activity lands on
  either chain; the deck's answer still names it under
  dismissed_cards, so the dismissal itself is on the face.
  Declining the dismissal changes nothing, receipted as
  every decline is.

**The no-separate-store rule.** The activity log is the
chain read at query time. The fold reads the app chain,
the query-refusal chain, and the asker's own usage chain
(the chains the app already keeps), renders one line per
act — the app chain's pair sides and watch echoes fold to
the act they receipt, and an act dual-written to the
user's usage chain collapses to one line carrying both
sources as evidence. No activity store is kept, no watcher
polls, no background process maintains the list: state is
readable at query time, recognized by relative change,
which is the structure every surface here is graded
against. Dismissal state is the one presentation fact
kept in the v2 state file (the dismissal point on each
chain), and it is itself derived from a receipted act.

**The one deliberate difference from the Mistral
example.** Their control card promises deletion and
non-retention: "You can update, delete and turn off
Knowledge at any time. We never save any sensitive
information about you." Ours is the inverse, stated in one
plain sentence on the card's face: everything here is
saved — as receipts, on chains that replay, in the user's
own vault when Save Locally stands — and dismissing the
card only hides the card; the record itself is
append-only and is never deleted by this surface. The
control the user holds is over presentation, not over the
record's existence — because the record is theirs, and
its completeness is the product.

Implemented in `v2_surface.py` (the activity card in the
deck; `activity()`, `_activity_items()`,
`_standing_items()`, `_proceed_activity()`), served at
GET /activity.json, rendered in the deck panel of the app
face. Exercised on scratch state (stub resident, stub
continuity-search service): 59/59, including the
dismissal flow, the reappearance on new activity, the
unavailable-leg naming, and a regression pass over the
prior deck behavior.

## 12. App-pattern adoptions 2026-12-09

From the app-UX example batches Rigel supplied on 2026-12-09 (Claude and Grok
usage faces, Grok Skills, Grok Kids Mode, the Grok Widget carousel, and the
Mistral Notifs screens recorded in §11). Each pattern is graded against §8 —
everything clear, nothing hidden — and given a disposition.

**(a) The usage face — ADOPTED, built this run.** Three elements, one face:
a **verdict line** at the top — one plain-language sentence derived from the
usage record at query time stating the pace of spend against the current tier
window (ahead / on track / at risk of exhausting before the window ends), with
the numbers underneath as evidence; a **per-source segmented bar** — bar 1
(tier spend, §7) segmented by lane, each selected lane's share of the window
spend named with its amount, lanes with zero draw listed at zero rather than
omitted; and the **window terms on the face** — the tier window's end (the
reset moment) shown as a date and time. The verdict is honest about its own
basis: pace is spent ÷ the window's elapsed fraction, stated as such in the
evidence block, and when the record cannot support a pace (no window bounds,
no draw in the window, no tier standing) the line says exactly that and names
the missing leg instead of printing a canned sentence. Window bounds are
recorded exactly as the funding act presents them; EOS invents no term —
where no end was presented, the face says the window stands open and why.

**(a′) Resets as expiring inventory — NOT adopted.** The Claude/Grok pattern
treats quota as an inventory that expires at the reset; the window's end
reaches the balance and zeroes it. EOS's contrast is deliberate and is stated
on the face: **purchased StegCoins do not expire** — they are not a reset
inventory; no window end reaches them, and they stand until spent (the §7
settlement). The tier window governs the tier allowance only; the face names
which instruments actually expire on this record — where none stand, it says
"no expiring instruments stand" rather than inventing one.

**(b) Skills list — ADOPTED as a rendering rule, no build in this run.**
Capabilities presented as rows: icon, name, one-line description, with the
built-in set and the user's own set split into separate groups. This is the
deck-list rendering rule for the EOS capability faces at their presentation
pass; the Grok Skills screen is the reference form.

**(c) Single-toggle mode card — ALREADY CONFORMANT; standing rule.** A mode
is one card carrying one toggle and nothing else. The Hive card (§3) already
has this form. Stated as the rule for any future mode: a mode card never
accumulates settings, explanations, or secondary acts.

**(d) One-instruction-per-card carousel — ADOPTED as a presentation rule, no
build in this run.** First-run and how-to flows present one instruction per
card, advanced in sequence (the Grok Widget carousel form). This is the
presentation rule for the Save Locally and SKAP first-run flows at their
presentation pass.

**(e) The Notifs mapping — cross-reference.** The Mistral Notifs example is
recorded in §11 (the Activity card): what happened / what stands / control,
read from the chain at query time, with the deliberate difference that EOS
saves everything as receipts in the user's own vault.

## 13. Gemini-batch patterns

From the Gemini app example batch Rigel supplied on 2026-12-09. Recording
only; no build in this run. Pattern — source surface — disposition — EOS
consequence.

1. **Permissions as a standing setting.** Gemini Browser settings: a
   "Permissions — Always allow" posture dropdown on the face, never a prompt
   per act. **ADOPTED** as a standing EOS rule: permission posture is set
   once, on the face, and governs; EOS never interrupts an act to ask. The
   pattern converges with the ecosystem's own law that work never waits on
   per-call approvals.
2. **Delegation preference as a radio choice with consequences stated.**
   Gemini Browser preferences: "Let Gemini decide — uses the best browser
   for each task" vs "Remote browser only — works while you're away or your
   device isn't available." **ADOPTED** as the rule for EOS surface- and
   lane-selection faces: every option carries what it means, in plain
   language, on the face — a choice is never a bare label.
3. **Data residence named on the face.** Gemini Shopping cart: "Cart and
   order data will be saved in Google Wallet — Manage settings."
   **CONFIRMED** — already EOS practice via Save Locally and SKAP; stated
   as the rule for every surface that stores anything: where the data lives
   is named on the face, with the settings act beside it.
4. **Migration notice card.** Gemini Gems: "Your Gems are now skills — some
   files may not have transferred automatically; check your skills to
   confirm which files transferred; save any remaining files by [date],"
   with the verify act on the card. **ADOPTED** as the rule for KV and
   suite generation transitions in EOS: a generation change is announced on
   a card naming what may not have transferred, carrying the verify act,
   and stating the deadline date.
5. **Channels as cards.** Gemini Channels: each channel a card with its
   purpose, its state as an act (Set up / Turn off), and its honest limits
   in plain fine print ("Texts with Gemini are not end-to-end-encrypted…").
   **CONFIRMED** for the communications card from the containment census:
   every channel's purpose, state, and limits stand on its card's face.
6. **Consent before capture.** Gemini avatar verification: purposes bulleted
   on the face before the act ("We'll use this data to: …"), control and
   deletion stated ("You can delete your recording anytime"), decline at
   equal weight ("No thanks"), and the avatar face carrying the who-can-use
   roster with its count ("Who can use your avatar — 0 people").
   **ADOPTED** as the rule for SKAP sealing and any identity or credential
   capture in EOS: purposes first, before the act; control and deletion
   stated on the face; decline free and at equal weight; the sharing roster
   and its count visible.

## Standing remainders

## 10. Founder-class pricing (Rigel, 2026-12-08 21:17 CST)

The developer tier of record stands as discussed — the K3
form: a spend window governing limits (never capability,
never the unit price), programmatic access primary. That is
the shape for developers generally. The FOUNDER class is
priced differently, by Rigel's settlement: founder-class
DevKV invitations are PAY AS YOU GO — actual usage at the
ratified prices, plus margin (the pricing book's developed
margin, $0.05 per priced act) — with a table of estimated
usage for common tasks that EOS enumerates when a developer
asks about estimated costs. Built the same evening:
`cost_estimates()` in v2_surface.py (nine rows, ratified
prices only; a task with no ratified price is named not yet
estimable), served at GET /costs.json, answered in chat by
the query surface's cost-intent branch at definition grade,
and stated in the definitions register (founder-pricing) and
on the new-vault card's face. Estimates explain expected
usage; actuals settle at the receipted prices.

- R-3 (as reformulated in §7): BUILT 2026-12-08 evening —
  the containment build. The deck now carries all nine
  cards (the census's five new cards wired to the workspace
  service at 127.0.0.1:8826 and to EOS's own doors);
  standing is established at open (POST /app/open) with a
  presented download conversion recorded as the envelope's
  first funding; the two bars stand on the deck's face
  (GET /bars.json); selection-time costing rides every
  query answer (query_surface.derived_price folds the
  chamber's measured cost rows across the selected lanes —
  where no cost rows stand it asserts no price and names
  the R-2 basis on the face; the margin leg reads
  state/pricing.json when a rate stands ratified there).
  Priced acts at ratified prices draw the tier bar through
  record_priced_act; the workspace service's own fee
  figures are reported on their face and never booked as
  envelope draws (containment does not ratify prices).
  Scratch exercise 29/29.
- Real SKAP warrant release for storage access (the election
  and its terms are recorded now; the warrant redemption is
  the vault service's act when a user's storage door is
  exercised from a remote surface).
- The native app faces (MyKV / StegWS) carry the same deck
  when their passes come.
