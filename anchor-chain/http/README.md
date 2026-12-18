# Anchor HTTP carriage

`anchor_http.py` exposes the anchor module's W-8–W-13 operations at
`/anchor/*`. `WebApp/eos/run.py` delegates its anchor read and write routes to
this module; when that service runs outside the repository checkout, set
`ANCHOR_HTTP_DIR` to the installed `anchor-chain/http` directory. The route
module can also run as a separate local service behind the existing TLS
reverse proxy:

```sh
ANCHOR_STATE_DIR=/absolute/path/to/the/host/anchor-service/state \
ANCHOR_HTTP_INTEGRATION=host_anchor_auth \
python3 anchor-chain/http/anchor_http.py
```

For the standalone service, `ANCHOR_STATE_DIR` is mandatory. It must name the
state directory used by the host's existing `anchor_chain` module, not this
repository's `anchor-chain` directory. The route layer rebinds that module's
`STATE`, `CHAIN`, and `REFUSALS` paths before serving requests. When mounted in
the EOS process, routes use the already-imported host module and its state
paths. Tests always set a temporary scratch directory.

The host integration module must export:

- `verify_identity(headers)`, returning a verified identity mapping with `id`
  and, when applicable, `route_class` equal to `human` or `machine`; return
  `None` when no standing KV identity is established.
- `verify_payment(request, identity, price_class, amount)`, which verifies and
  consumes the payment durably before returning a mapping containing a
  non-empty `receipt_id` (or `reference`). It must return `None` for unpaid,
  invalid, or reused payment standing. Only allow-listed receipt metadata is
  returned to callers. When the verified payment also has a native anchor
  `payment_ref` or `fee_ref`, return that field too; W-8 placement, fork, and
  close operations pass the verified reference to the anchor module, which
  independently validates and records its native payment standing. Legacy
  `/anchor/issue` references are presented to this verifier, and an existing
  `checkout_session` is normalized to `fee_ref: "stripe:<session>"`.

The W-9–W-13 module forms do not accept native payment fields. For those forms,
the HTTP layer verifies payment before invoking the unchanged form and returns
the sanitized payment receipt alongside the chain receipt (or anchored refusal
receipt). Likewise, if an external payment has no native reference accepted by
an issuance form, its receipt remains in the HTTP response rather than being
relabeled as chain `PAID` standing. A valid HTTP payment therefore cannot be
omitted or silently absorbed, while existing construction payloads and hashes
remain unchanged.

Writes fail closed with HTTP 402 and an `x402` challenge if payment standing
cannot be verified. Route prices are $3.00 for the human route, $0.015 for the
machine route, and $0.0005 for segment-value submissions. Reads require no
identity or payment. Write attempts are limited to 30 per caller per 60 seconds
per server process; request bodies are limited to 1 MiB. Keep a single server
process behind the reverse proxy or provide shared rate-limit storage before
running multiple workers. Caller tracking is capped at 10,000 live identities;
exceeding that cap refuses further new callers until entries expire.

Routes:

| Method | Path | Form |
| --- | --- | --- |
| GET | `/anchor/chain`, `/anchor/refusals`, `/anchor/refusals/replay`, `/anchor/verify?digest=...` | Free chain reads and replay |
| POST | `/anchor/issue`, `/anchor/fork`, `/anchor/close`, `/anchor/rejoin` | Anchor placement and W-8 |
| POST | `/anchor/governed/fork`, `/anchor/governed/rejoin` | W-9 governed construction using custody contributions (W-11 issuance) |
| POST | `/anchor/segment-value`, `/anchor/distributed-terminal` | W-10 distributed solving |
| POST | `/anchor/nested-value` | W-12 nested solving |
| POST | `/anchor/package-composition` | W-13 composition |
| GET | `/anchor/witness/verify` | Free standalone witness verification summary |
| GET | `/anchor/witness` | Witness archive, withheld until AC-14 review is recorded |

The HTTP surface requires contributions for governed issuance and does not
invoke the module's issuer-generated form, which returns segment keys. This
avoids generating and then discarding authority material or returning keys in
an HTTP response. Governed rejoin accepts holder-presented keys but returns
only the module's receipt/disposition form. Package bytes are never accepted as
composition data: only the module's digest, commitment, disposition, and
receipt forms cross those routes.

The carried AC-14 addendum says identifier review remains outstanding.
Accordingly, witness publication is disabled by default and the package
endpoint returns `AC14_REVIEW_OUTSTANDING`. Do not set
`ANCHOR_AC14_REVIEWED=1` until the holder-linked identifier review has actually
cleared the public export. The standalone verifier can be read without
publishing the package.

Run scratch-chain tests with:

```sh
python3 -m unittest discover -s anchor-chain/http -v
```
