#!/usr/bin/env python3
"""HTTP carriage for the existing anchor_chain module."""

import json
import os
import subprocess
import sys
import threading
import time
import zipfile
from collections import OrderedDict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parents[1]
WITNESS = ROOT / "witness-gen02"
MAX_BODY_BYTES = 1_048_576
RATE_LIMIT = 30
RATE_WINDOW_SECONDS = 60
MAX_TRACKED_CALLERS = 10_000
MAX_REQUEST_NESTING_DEPTH = 256
PRICES = {"human": "3.00", "machine": "0.015", "segment": "0.0005"}
PACKAGE_FILES = (
    "WITNESS__MANIFEST.json",
    "chain.jsonl",
    "refusals.jsonl",
    "verify_witness.py",
    "SPEC__ADDENDUM__CURES__01.md",
    "SPEC__CUSTODY__ISSUANCE__01.md",
    "SPEC__DISTRIBUTED__SOLVING__01.md",
    "SPEC__GOVERNED__REJOIN__01.md",
    "SPEC__NESTED__GOVERNED__FORK__01.md",
    "SPEC__PACKAGE__COMPOSITION__01.md",
)

WRITE_ROUTES = {
    "/anchor/issue": "anchor",
    "/anchor/fork": "anchor",
    "/anchor/close": "anchor",
    "/anchor/rejoin": "anchor",
    "/anchor/governed/fork": "anchor",
    "/anchor/governed/rejoin": "anchor",
    "/anchor/segment-value": "segment",
    "/anchor/distributed-terminal": "anchor",
    "/anchor/nested-value": "segment",
    "/anchor/package-composition": "anchor",
}
READ_ROUTES = {
    "/anchor/chain",
    "/anchor/refusals",
    "/anchor/refusals/replay",
    "/anchor/verify",
    "/anchor/witness/verify",
    "/anchor/witness",
}


def _failure(status, predicate, error, **details):
    return status, {"ok": False, "error": error,
                    "failed_predicate": predicate, **details}


def _safe_payment_ref(value, fee_ref=False):
    if fee_ref:
        if isinstance(value, str) and 0 < len(value) <= 512:
            value = value.strip()
            return value or None
        return None
    if isinstance(value, str) and ":" in value and len(value) <= 512:
        value = value.strip()
        return value if value.split(":", 1)[0].strip() and \
            value.split(":", 1)[1].strip() else None
    if isinstance(value, dict):
        rail, pair_id = value.get("rail"), value.get("pair_id")
        if (isinstance(rail, str) and isinstance(pair_id, str)
                and len(rail) <= 32 and 0 < len(pair_id) <= 256):
            rail, pair_id = rail.strip(), pair_id.strip()
            if rail and pair_id:
                return {"rail": rail, "pair_id": pair_id}
    return None


def _walk_depth(value):
    stack = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        if depth > MAX_REQUEST_NESTING_DEPTH:
            return depth
        if isinstance(item, dict):
            stack.extend((v, depth + 1) for v in item.values())
        elif isinstance(item, list):
            stack.extend((v, depth + 1) for v in item)
    return 0


def content_length(headers):
    values = headers.get_all("Content-Length", [])
    if headers.get("Transfer-Encoding") is not None or len(values) > 1:
        return None
    try:
        length = int(values[0]) if values else 0
    except ValueError:
        return None
    return length if length >= 0 else None


class AnchorRoutes:
    def __init__(self, anchor, state_dir=None, identity_verifier=None,
                 payment_verifier=None, witness_dir=WITNESS,
                 ac14_reviewed=False, max_body_bytes=MAX_BODY_BYTES,
                 rate_limit=RATE_LIMIT, rate_window=RATE_WINDOW_SECONDS,
                 max_callers=MAX_TRACKED_CALLERS, clock=time.monotonic):
        self.anchor = anchor
        self.identity_verifier = identity_verifier
        self.payment_verifier = payment_verifier
        self.witness_dir = Path(witness_dir)
        self.ac14_reviewed = ac14_reviewed
        self.max_body_bytes = max_body_bytes
        self.rate_limit = rate_limit
        self.rate_window = rate_window
        self.max_callers = max_callers
        self.clock = clock
        self.attempts = OrderedDict()
        self.rate_lock = threading.Lock()
        if state_dir is not None:
            state = Path(state_dir).resolve()
            state.mkdir(parents=True, exist_ok=True)
            anchor.STATE = str(state)
            anchor.CHAIN = str(state / "chain.jsonl")
            anchor.REFUSALS = str(state / "refusals.jsonl")

    def _identity(self, headers):
        if self.identity_verifier is None:
            return None
        try:
            return self.identity_verifier(headers)
        except Exception:
            return None

    def _meter(self, caller):
        now = self.clock()
        with self.rate_lock:
            attempts = self.attempts.get(caller)
            if attempts is None:
                if len(self.attempts) >= self.max_callers:
                    oldest = next(iter(self.attempts))
                    old_attempts = self.attempts[oldest]
                    while (old_attempts and old_attempts[0] <=
                           now - self.rate_window):
                        old_attempts.popleft()
                    if old_attempts:
                        return "caller_capacity"
                    self.attempts.popitem(last=False)
                attempts = deque()
                self.attempts[caller] = attempts
            while attempts and attempts[0] <= now - self.rate_window:
                attempts.popleft()
            if len(attempts) >= self.rate_limit:
                return "rate_limit"
            attempts.append(now)
            self.attempts.move_to_end(caller)
            return None

    def _meter_refusal(self, result):
        if result == "caller_capacity":
            return _failure(429, "ROUTE_CALLER_CAPACITY_EXCEEDED",
                            "tracked caller limit reached",
                            bound=self.max_callers)
        return _failure(429, "ROUTE_RATE_LIMIT_EXCEEDED",
                        "per-caller write rate limit exceeded",
                        bound=self.rate_limit,
                        window_seconds=self.rate_window)

    def _payment(self, request, identity, route_class):
        category = route_class
        if route_class != "segment":
            category = ((identity or {}).get("route_class")
                        if isinstance(identity, dict) else None)
            if category not in ("human", "machine"):
                category = "human"
        amount = PRICES[category]
        if self.payment_verifier is None:
            return False, category, amount, None
        try:
            evidence = self.payment_verifier(request, identity, category,
                                             amount)
        except Exception:
            evidence = None
        if not isinstance(evidence, dict):
            evidence = None
        receipt_id = next(
            (value.strip() for value in
             ((evidence or {}).get("receipt_id"),
              (evidence or {}).get("reference"))
             if isinstance(value, str) and value.strip()), None)
        if receipt_id is None:
            evidence = None
        else:
            raw_evidence = evidence
            evidence = {
                key: raw_evidence[key] for key in
                ("receipt_id", "reference", "amount", "currency", "status")
                if key in raw_evidence
            }
            evidence["receipt_id"] = receipt_id
            for ref_name in ("payment_ref", "fee_ref"):
                if ref_name in raw_evidence:
                    safe_ref = _safe_payment_ref(
                        raw_evidence[ref_name], ref_name == "fee_ref")
                    if safe_ref is not None:
                        evidence[ref_name] = safe_ref
        return evidence is not None, category, amount, evidence

    def reject_large(self, headers, remote_addr):
        identity = self._identity(headers or {})
        caller = ((identity or {}).get("id")
                  if isinstance(identity, dict) else None)
        refusal = self._meter(str(caller or remote_addr or "unknown"))
        if refusal:
            return self._meter_refusal(refusal)
        return _failure(413, "REQUEST_BODY_TOO_LARGE",
                        "request exceeds MAX_BODY_BYTES",
                        bound=self.max_body_bytes)

    def reject_bad_length(self, headers, remote_addr):
        identity = self._identity(headers or {})
        caller = ((identity or {}).get("id")
                  if isinstance(identity, dict) else None)
        refusal = self._meter(str(caller or remote_addr or "unknown"))
        if refusal:
            return self._meter_refusal(refusal)
        return _failure(400, "CONTENT_LENGTH_MALFORMED",
                        "Content-Length must be a non-negative integer")

    def handle(self, method, target, headers=None, body=b"",
               remote_addr="unknown"):
        headers = headers or {}
        parsed = urlsplit(target)
        path = parsed.path
        if method == "GET":
            return self._get(path, parse_qs(parsed.query))
        if method != "POST" or path not in WRITE_ROUTES:
            return _failure(404, "ROUTE_NOT_FOUND", "route not found")
        route_class = WRITE_ROUTES[path]
        identity = self._identity(headers)
        caller = ((identity or {}).get("id")
                  if isinstance(identity, dict) else None)
        caller = str(caller or remote_addr or "unknown")
        refusal = self._meter(caller)
        if refusal:
            return self._meter_refusal(refusal)
        if len(body) > self.max_body_bytes:
            return _failure(413, "REQUEST_BODY_TOO_LARGE",
                            "request exceeds MAX_BODY_BYTES",
                            bound=self.max_body_bytes)
        try:
            request = json.loads(body or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError, TypeError):
            return _failure(400, "REQUEST_JSON_MALFORMED",
                            "request body must be valid JSON")
        if not isinstance(request, dict):
            return _failure(400, "REQUEST_OBJECT_REQUIRED",
                            "request body must be a JSON object")
        if _walk_depth(request) > MAX_REQUEST_NESTING_DEPTH:
            return _failure(413, "REQUEST_NESTING_LIMIT_EXCEEDED",
                            "request exceeds MAX_REQUEST_NESTING_DEPTH",
                            bound=MAX_REQUEST_NESTING_DEPTH)

        paid, category, amount, evidence = self._payment(
            self._payment_request(request), identity, route_class)
        if not paid:
            return 402, {
                "ok": False,
                "error": "payment standing required before receipt",
                "failed_predicate": "PAYMENT_STANDING",
                "challenge": "x402",
                "price": amount,
                "price_class": category,
            }
        try:
            result = self._write(path, request, evidence)
        except Exception:
            failure = _failure(500, "ANCHOR_WRITE_INTERRUPTED",
                               "anchor write was interrupted before response")
            if evidence:
                failure[1]["payment_receipt"] = evidence
            return failure
        if not isinstance(result, dict):
            failure = _failure(500, "ANCHOR_RESPONSE_INVALID",
                               "anchor module returned an invalid response")
            if evidence:
                failure[1]["payment_receipt"] = evidence
            return failure
        if evidence:
            result = dict(result)
            result["payment_receipt"] = evidence
        if result.get("ok"):
            status = 200
            result.pop("keys", None)
        else:
            status = 422
            if not result.get("failed_predicate"):
                result = dict(result)
                result["failed_predicate"] = "ANCHOR_FORM_REJECTED"
        return status, result

    def _payment_request(self, request):
        request = dict(request)
        if not request.get("fee_ref") and request.get("checkout_session"):
            request["fee_ref"] = "stripe:" + str(
                request["checkout_session"]).strip()
        return request

    def _write(self, path, body, payment=None):
        a = self.anchor
        label = body.get("label", "")
        payment = payment or {}
        payment_kwargs = {
            "payment_ref": payment.get("payment_ref"),
            "fee_ref": payment.get("fee_ref"),
        }
        if path == "/anchor/issue":
            return a.issue(body.get("digest", ""), label=label,
                           **payment_kwargs)
        if path == "/anchor/fork":
            return a.issue_fork(body.get("digest", ""),
                                body.get("segments"), label=label,
                                **payment_kwargs)
        if path == "/anchor/close":
            return a.issue_segment_close(
                body.get("segment_id"), body.get("segment_head"),
                body.get("span_first"), body.get("span_last"),
                body.get("prev_close"), body.get("purpose", ""),
                generation_ref=body.get("generation_ref"),
                **payment_kwargs)
        if path == "/anchor/rejoin":
            return a.issue_rejoin(body.get("fork_ref", ""),
                                  body.get("closes"), label=label)
        if path == "/anchor/governed/fork":
            return a.issue_governed_fork_from_contributions(
                body.get("manifest"), body.get("contributions"),
                label=label, package_digest=body.get("package_digest"))
        if path == "/anchor/governed/rejoin":
            return a.issue_governed_rejoin(
                body.get("fork_ref", ""), body.get("keys"),
                package_digest=body.get("package_digest"), label=label)
        if path == "/anchor/segment-value":
            return a.submit_segment_value(
                body.get("fork_ref", ""), body.get("segment_id"),
                body.get("value", ""),
                package_digest=body.get("package_digest"), label=label)
        if path == "/anchor/distributed-terminal":
            return a.issue_distributed_terminal(body.get("fork_ref", ""),
                                                label=label)
        if path == "/anchor/nested-value":
            return a.submit_nested_segment_value(
                body.get("fork_ref", ""), body.get("segment_id"),
                body.get("child_fork_ref", ""), label=label)
        if path == "/anchor/package-composition":
            return a.issue_package_composition(
                body.get("fork_ref", ""),
                body.get("composed_package_digest", ""), label=label)
        raise ValueError("unmapped route")

    def _get(self, path, query):
        a = self.anchor
        if path == "/anchor/chain":
            return 200, {"replay": a.replay(),
                         "fork_join": a.verify_fork_join(),
                         "entries": a._read_all()}
        if path == "/anchor/refusals":
            return 200, {"replay": a.replay_refusals(),
                         "entries": a._read_refusals()}
        if path == "/anchor/refusals/replay":
            return 200, {"replay": a.replay_refusals()}
        if path == "/anchor/verify":
            digest = (query.get("digest") or [""])[0]
            return 200, {"replay": a.replay(), "digest": digest,
                         "anchors": a.lookup(digest)}
        if path == "/anchor/witness/verify":
            return self._verify_witness()
        if path == "/anchor/witness":
            if not self.ac14_reviewed:
                return _failure(423, "AC14_REVIEW_OUTSTANDING",
                                "witness publication awaits AC-14 identifier review")
            return self._witness_package()
        return _failure(404, "ROUTE_NOT_FOUND", "route not found")

    def _verify_witness(self):
        chain = self.witness_dir / "chain.jsonl"
        refusals = self.witness_dir / "refusals.jsonl"
        verifier = self.witness_dir / "verify_witness.py"
        if not all(p.is_file() for p in (chain, refusals, verifier)):
            return _failure(503, "WITNESS_PACKAGE_UNAVAILABLE",
                            "witness verification files are unavailable")
        try:
            result = subprocess.run(
                [sys.executable, str(verifier), str(chain), str(refusals)],
                check=False, capture_output=True, text=True, timeout=15)
            report = json.loads(result.stdout)
        except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
            return _failure(503, "WITNESS_VERIFICATION_UNAVAILABLE",
                            "witness verification could not complete")
        return (200 if result.returncode == 0 else 503), report

    def _witness_package(self):
        buffer = BytesIO()
        try:
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as package:
                for name in PACKAGE_FILES:
                    path = self.witness_dir / name
                    if path.is_symlink() or not path.is_file():
                        return _failure(503, "WITNESS_PACKAGE_INCOMPLETE",
                                        "witness package is incomplete")
                    package.write(path, name)
        except OSError:
            return _failure(503, "WITNESS_PACKAGE_UNAVAILABLE",
                            "witness package is unavailable")
        return 200, buffer.getvalue(), "application/zip"


class AnchorHandler(BaseHTTPRequestHandler):
    routes = None

    def _send(self, status, payload, content_type="application/json"):
        if content_type == "application/json":
            data = json.dumps(payload, separators=(",", ":")).encode()
        else:
            data = payload
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if status == 402:
            self.send_header("WWW-Authenticate", "x402")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        result = self.routes.handle("GET", self.path)
        self._send(*result)

    def do_POST(self):
        length = content_length(self.headers)
        if length is None:
            self._send(*self.routes.reject_bad_length(
                self.headers, self.client_address[0]))
            return
        if length > self.routes.max_body_bytes:
            self.close_connection = True
            self._send(*self.routes.reject_large(
                self.headers, self.client_address[0]))
            return
        body = self.rfile.read(length)
        result = self.routes.handle("POST", self.path, self.headers, body,
                                    self.client_address[0])
        self._send(*result)

    def log_message(self, fmt, *args):
        return


def _load_host_integration():
    module_name = os.environ.get("ANCHOR_HTTP_INTEGRATION")
    if not module_name:
        return None, None
    integration = __import__(module_name, fromlist=["verify_identity",
                                                    "verify_payment"])
    return integration.verify_identity, integration.verify_payment


def host_routes(anchor, state_dir=None):
    identity_verifier, payment_verifier = _load_host_integration()
    return AnchorRoutes(
        anchor, state_dir=state_dir, identity_verifier=identity_verifier,
        payment_verifier=payment_verifier,
        ac14_reviewed=os.environ.get("ANCHOR_AC14_REVIEWED") == "1")


def main():
    state_dir = os.environ.get("ANCHOR_STATE_DIR")
    if not state_dir:
        raise SystemExit("ANCHOR_STATE_DIR must point to the host's live anchor state")
    sys.path.insert(0, str(ROOT))
    import anchor_chain

    routes = host_routes(anchor_chain, state_dir=state_dir)
    AnchorHandler.routes = routes
    host = os.environ.get("ANCHOR_HTTP_HOST", "127.0.0.1")
    port = int(os.environ.get("ANCHOR_HTTP_PORT", "8830"))
    ThreadingHTTPServer((host, port), AnchorHandler).serve_forever()


if __name__ == "__main__":
    main()
