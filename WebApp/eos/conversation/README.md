# EOS conversational instance (F13 carriage)

The conversational proving instance of EOS, carried in the app
repo at Leg 9 so its source and install path no longer live only
on the coordinator VM.

Form: a thin dispatcher (`eos_service.py`) holding **no**
conversation state. Every turn is dispatched as a fresh
`eos.py turn` subprocess that replays the segment chain, appends
exactly one receipted transition, and dies. The conversation lives
only in the hash-chained segment records (`segments/`), replayable
by any holder. Factual answers come from the filed corpus
(`corpus.json`) only; a factual miss fails closed. Conversational
proposals come from the StegVerse AI seat (B4) when a seat answers
at `127.0.0.1:8791`; with no seat, the factual class still serves
and the conversational class names its absence.

Install: `install.sh` (also invoked by `WebApp/eos/install.sh`).
Only the socket is enabled; the service is demand-instantiated
and dismisses itself when idle.

Test: `test_gen07.py` (the generation-07 exercise set, carried
with the source).
