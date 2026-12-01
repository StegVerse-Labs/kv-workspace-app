#!/usr/bin/env python3
"""Mirror conformance check: does the browser instance present the same
deck, in the same order, as the native app defined in App/Deck.swift?

The expectation is derived from Deck.swift itself (the title switch and
deckOrder), never from a copied list, so the check tracks the app as it
changes. The mirror page is fetched live; each deck title must appear,
in strictly increasing position. Verdict is printed in plain words,
then as JSON. Exit 0 = conformant, 1 = not conformant, 2 = unparseable.
"""
import json, re, sys, urllib.request

def expected_titles(deck_path):
    src = open(deck_path, encoding="utf-8").read()
    titles = {}
    for case, title in re.findall(r'case \.(\w+): return "([^"]+)"', src):
        titles.setdefault(case, title)  # first switch in the file is title
    m = re.search(r"static var deckOrder: \[DeckApp\] \{\s*\[([^\]]+)\]", src)
    if not m:
        return None
    order = re.findall(r"\.(\w+)", m.group(1))
    if any(c not in titles for c in order):
        return None
    return [titles[c] for c in order]

def main():
    deck = sys.argv[1] if len(sys.argv) > 1 else "App/Deck.swift"
    url = sys.argv[2] if len(sys.argv) > 2 else "https://mykv.stegverse.org/app"
    expected = expected_titles(deck)
    if expected is None:
        print("UNPARSEABLE: could not derive the deck from", deck)
        return 2
    req = urllib.request.Request(url, headers={"User-Agent": "mirror-check/1"})
    with urllib.request.urlopen(req, timeout=15) as r:
        page = r.read().decode("utf-8", errors="replace")
        status = r.status
    positions = [page.find(t) for t in expected]
    present = [t for t, p in zip(expected, positions) if p >= 0]
    in_order = all(a < b for a, b in zip(positions, positions[1:])
                   if a >= 0 and b >= 0) and len(present) == len(expected)
    conformant = status == 200 and in_order
    print(f"Mirror check against {url} (HTTP {status})")
    print(f"Deck expected, in order: {', '.join(expected)}")
    print(f"Found on the mirror: {len(present)} of {len(expected)}"
          + ("" if len(present) == len(expected)
             else f" — missing: {', '.join(t for t in expected if t not in present)}"))
    print("Verdict:", "CONFORMANT — the mirror presents the app's deck in order."
          if conformant else
          "NOT CONFORMANT — the mirror does not yet present the app's deck in order.")
    print(json.dumps({"conformant": conformant, "http": status,
                      "expected": expected, "found": present}))
    return 0 if conformant else 1

if __name__ == "__main__":
    sys.exit(main())
