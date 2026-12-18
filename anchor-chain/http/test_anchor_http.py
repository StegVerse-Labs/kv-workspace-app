import hashlib
import io
import importlib.util
import json
import sys
import struct
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "http"))
spec = importlib.util.spec_from_file_location(
    "anchor_chain", ROOT / "anchor_chain.py")
anchor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(anchor)
import anchor_http


DISPOSITIONS = anchor.GOVERNED_DISPOSITIONS


class AnchorHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = Path(self.temp.name) / "scratch-state"
        self.payments = []
        self.routes = anchor_http.AnchorRoutes(
            anchor, state_dir=self.state,
            identity_verifier=lambda headers: {
                "id": "test-kv", "route_class": "machine"},
            payment_verifier=self._payment)

    def tearDown(self):
        self.temp.cleanup()

    def _payment(self, request, identity, price_class, amount):
        evidence = {"receipt_id": str(len(self.payments) + 1)}
        self.payments.append((price_class, amount, evidence))
        return evidence

    def post(self, path, body):
        return self.routes.handle(
            "POST", path, {}, json.dumps(body).encode(), "127.0.0.1")

    def manifest(self, solving="joint"):
        return {
            "resolution": "SHA-512",
            "segments": [
                {"segment_id": d.lower(), "disposition": d,
                 "declared_span": 1}
                for d in DISPOSITIONS
            ],
            "carrier": "allow",
            "solving": solving,
        }

    def contributions(self, manifest, nested=()):
        act_digest = hashlib.sha256(anchor._canon(manifest)).hexdigest()
        keys = {}
        contributions = []
        for segment in manifest["segments"]:
            sid = segment["segment_id"]
            if sid in nested:
                continue
            key = hashlib.sha256(("key:" + sid).encode()).digest()
            value, _ = anchor._disposition_value(
                key, act_digest, sid, segment["disposition"],
                segment["declared_span"] + 1)
            keys[sid] = key.hex()
            contributions.append({
                "segment_id": sid,
                "key_id": hashlib.sha256(key).hexdigest()[:16],
                "commitment": anchor._commitment(value),
            })
        return contributions, keys

    def close_manifest(self, manifest, fork_ref):
        closes = {}
        for segment in manifest["segments"]:
            sid = segment["segment_id"]
            status, response = self.post("/anchor/close", {
                "segment_id": sid,
                "segment_head": hashlib.sha256(
                    (fork_ref + sid).encode()).hexdigest(),
                "span_first": 1,
                "span_last": segment["declared_span"],
                "prev_close": anchor.SEGMENT_GENESIS,
                "generation_ref": fork_ref,
            })
            self.assertEqual(status, 200, response)
            closes[sid] = response["receipt"]["hash"]
        return closes

    def submit_values(self, manifest, fork_ref, keys, package_digest=None,
                      nested=()):
        act_digest = hashlib.sha256(anchor._canon(manifest)).hexdigest()
        for segment in manifest["segments"]:
            sid = segment["segment_id"]
            if sid in nested:
                continue
            key = bytes.fromhex(keys[sid])
            value, _ = anchor._disposition_value(
                key, act_digest, sid, segment["disposition"],
                segment["declared_span"] + 1)
            status, response = self.post("/anchor/segment-value", {
                "fork_ref": fork_ref,
                "segment_id": sid,
                "value": value,
                "package_digest": (package_digest
                                  if sid == manifest["carrier"] else None),
            })
            self.assertEqual(status, 200, response)

    def test_reads_are_free_and_scratch_chain_is_empty(self):
        status, response = self.routes.handle("GET", "/anchor/chain")
        self.assertEqual(status, 200)
        self.assertEqual(response["replay"]["verdict"], "MATCH")
        self.assertEqual(response["entries"], [])
        self.assertEqual(self.payments, [])

    def test_unpaid_write_challenges_without_appending_either_chain(self):
        routes = anchor_http.AnchorRoutes(anchor, state_dir=self.state)
        status, response = routes.handle(
            "POST", "/anchor/issue", {}, json.dumps(
                {"digest": "a" * 64}).encode(), "127.0.0.1")
        self.assertEqual(status, 402)
        self.assertEqual(response["challenge"], "x402")
        self.assertEqual(response["failed_predicate"], "PAYMENT_STANDING")
        self.assertEqual(anchor._read_all(), [])
        self.assertEqual(anchor._read_refusals(), [])

    def test_blank_payment_receipt_does_not_authorize_write(self):
        routes = anchor_http.AnchorRoutes(
            anchor, state_dir=self.state,
            payment_verifier=lambda *args: {"receipt_id": "   "})
        status, response = routes.handle(
            "POST", "/anchor/issue", {},
            json.dumps({"digest": "a" * 64}).encode(), "127.0.0.1")
        self.assertEqual(status, 402)
        self.assertEqual(response["failed_predicate"], "PAYMENT_STANDING")
        self.assertEqual(anchor._read_all(), [])
        self.assertEqual(anchor._read_refusals(), [])

    def test_verified_native_payment_reference_is_bound_in_issuance(self):
        routes = anchor_http.AnchorRoutes(
            anchor, state_dir=self.state,
            payment_verifier=lambda request, identity, price_class, amount: {
                "receipt_id": "route-payment",
                "payment_ref": request["payment_ref"],
            })
        native_evidence = {
            "rail": "4lph4", "pair_id": "scratch-payment",
            "tier": "anchor", "settlement_state": "SETTLED",
            "settlement_entry_hash": "1" * 64,
        }
        with patch.object(anchor, "verify_payment",
                          return_value=(native_evidence, None)):
            status, response = routes.handle(
                "POST", "/anchor/issue", {},
                json.dumps({"digest": "a" * 64,
                            "payment_ref": "4lph4:scratch-payment"}).encode(),
                "127.0.0.1")
        self.assertEqual(status, 200, response)
        self.assertEqual(response["receipt"]["payload"]["payment"]["standing"],
                         "PAID")
        self.assertEqual(response["payment_receipt"]["receipt_id"],
                         "route-payment")

    def test_http_handler_emits_x402_challenge_header(self):
        routes = anchor_http.AnchorRoutes(anchor, state_dir=self.state)
        handler = type("ScratchAnchorHandler", (anchor_http.AnchorHandler,),
                       {"routes": routes})
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            request = Request(
                f"http://127.0.0.1:{server.server_port}/anchor/issue",
                data=json.dumps({"digest": "a" * 64}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST")
            with self.assertRaises(HTTPError) as error:
                urlopen(request)
            self.assertEqual(error.exception.code, 402)
            self.assertEqual(error.exception.headers["WWW-Authenticate"],
                             "x402")
            self.assertEqual(anchor._read_all(), [])
            self.assertEqual(anchor._read_refusals(), [])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def test_junk_volume_and_rate_limit_refuse_before_chain(self):
        limited = anchor_http.AnchorRoutes(
            anchor, state_dir=self.state, payment_verifier=self._payment,
            max_body_bytes=8, rate_limit=2)
        status, response = limited.handle(
            "POST", "/anchor/issue", {}, b'{"digest":"too long"}',
            "127.0.0.1")
        self.assertEqual(status, 413)
        self.assertEqual(response["failed_predicate"],
                         "REQUEST_BODY_TOO_LARGE")
        status, response = limited.handle(
            "POST", "/anchor/issue", {}, b'{}', "127.0.0.1")
        self.assertEqual(status, 422)
        self.assertTrue(response["failed_predicate"])
        status, response = limited.handle(
            "POST", "/anchor/issue", {}, b'{}', "127.0.0.1")
        self.assertEqual(status, 429)
        self.assertEqual(response["failed_predicate"],
                         "ROUTE_RATE_LIMIT_EXCEEDED")
        self.assertEqual(len(anchor._read_refusals()), 1)

    def test_json_nesting_bound_refuses_before_chain(self):
        body = b'{"value":' + b"[" * 257 + b"0" + b"]" * 257 + b"}"
        status, response = self.routes.handle(
            "POST", "/anchor/issue", {}, body, "127.0.0.1")
        self.assertEqual(status, 413)
        self.assertEqual(response["failed_predicate"],
                         "REQUEST_NESTING_LIMIT_EXCEEDED")
        self.assertEqual(anchor._read_all(), [])
        self.assertEqual(anchor._read_refusals(), [])

    def test_caller_tracking_capacity_fails_closed(self):
        limited = anchor_http.AnchorRoutes(
            anchor, state_dir=self.state, payment_verifier=self._payment,
            max_callers=1)
        status, _ = limited.handle(
            "POST", "/anchor/issue", {}, b"{}", "192.0.2.1")
        self.assertEqual(status, 422)
        refusals = len(anchor._read_refusals())
        status, response = limited.handle(
            "POST", "/anchor/issue", {}, b"{}", "192.0.2.2")
        self.assertEqual(status, 429)
        self.assertEqual(response["failed_predicate"],
                         "ROUTE_CALLER_CAPACITY_EXCEEDED")
        self.assertEqual(len(anchor._read_refusals()), refusals)

    def test_w8_fork_close_rejoin_and_write_pricing(self):
        status, fork = self.post("/anchor/fork", {
            "digest": "a" * 64,
            "segments": [{"segment_id": "left"}, {"segment_id": "right"}],
        })
        self.assertEqual(status, 200)
        self.assertNotIn("keys", fork)
        closes = []
        for segment in ("left", "right"):
            status, close = self.post("/anchor/close", {
                "segment_id": segment,
                "segment_head": hashlib.sha256(segment.encode()).hexdigest(),
                "span_first": 1,
                "span_last": 1,
                "prev_close": anchor.SEGMENT_GENESIS,
                "generation_ref": fork["receipt"]["hash"],
            })
            self.assertEqual(status, 200)
            closes.append(close["receipt"]["hash"])
        status, rejoin = self.post("/anchor/rejoin", {
            "fork_ref": fork["receipt"]["hash"], "closes": closes,
        })
        self.assertEqual(status, 200)
        self.assertEqual(rejoin["receipt"]["payload"]["kind"],
                         "SEGMENT_REJOIN")
        self.assertEqual([x[:2] for x in self.payments],
                         [("machine", "0.015")] * 4)
        self.assertEqual(anchor.replay()["verdict"], "MATCH")

    def test_w9_governed_fork_and_w11_custody_issuance(self):
        status, issuer = self.post("/anchor/governed/fork", {
            "manifest": self.manifest(),
        })
        self.assertEqual(status, 422)
        self.assertNotIn("keys", issuer)
        self.assertTrue(issuer["failed_predicate"].startswith(
            "GOVERNED_CONTRIBUTIONS_MALFORMED"))
        contributions = [
            {"segment_id": d.lower(), "key_id": "1" * 16,
             "commitment": "2" * 64}
            for d in DISPOSITIONS
        ]
        status, custody = self.post("/anchor/governed/fork", {
            "manifest": self.manifest(), "contributions": contributions,
        })
        self.assertEqual(status, 200)
        self.assertEqual(custody["receipt"]["payload"]["fork"]["issuance"],
                         "custody_generated")
        self.assertEqual(anchor.replay()["verdict"], "MATCH")

    def test_w9_governor_exhaustion_is_derived_and_fails_closed(self):
        manifest = self.manifest()
        contributions, keys = self.contributions(manifest)
        status, fork = self.post("/anchor/governed/fork", {
            "manifest": manifest, "contributions": contributions,
        })
        self.assertEqual(status, 200, fork)
        fork_ref = fork["receipt"]["hash"]
        governor = next(
            segment["segment_id"] for segment in manifest["segments"]
            if segment["disposition"] == "FAIL_CLOSED")
        for segment in manifest["segments"]:
            sid = segment["segment_id"]
            span_last = (anchor.GOVERNED_SPAN_MAX + 1
                         if sid == governor else 1)
            status, response = self.post("/anchor/close", {
                "segment_id": sid,
                "segment_head": hashlib.sha256(
                    (fork_ref + sid).encode()).hexdigest(),
                "span_first": 1,
                "span_last": span_last,
                "prev_close": anchor.SEGMENT_GENESIS,
                "generation_ref": fork_ref,
            })
            self.assertEqual(status, 200, response)
        status, terminal = self.post("/anchor/governed/rejoin", {
            "fork_ref": fork_ref, "keys": keys,
        })
        self.assertEqual(status, 200, terminal)
        self.assertEqual(terminal["disposition"], "FAIL_CLOSED")
        self.assertEqual(terminal["receipt"]["payload"]["rejoin"]
                         ["disposition"], "FAIL_CLOSED")
        self.assertEqual(anchor.verify_fork_join()["verdict"], "MATCH")

    def test_w10_distributed_values_and_terminal(self):
        manifest = self.manifest(solving="distributed")
        keys = {d.lower(): bytes([n + 1]) * 32
                for n, d in enumerate(DISPOSITIONS)}
        act_digest = hashlib.sha256(anchor._canon(manifest)).hexdigest()
        contributions = []
        values = {}
        for disposition in DISPOSITIONS:
            sid = disposition.lower()
            key = keys[sid]
            value, _ = anchor._disposition_value(
                key, act_digest, sid, disposition, 2)
            values[sid] = value
            contributions.append({
                "segment_id": sid,
                "key_id": hashlib.sha256(key).hexdigest()[:16],
                "commitment": anchor._commitment(value),
            })
        status, fork = self.post("/anchor/governed/fork", {
            "manifest": manifest, "contributions": contributions,
        })
        self.assertEqual(status, 200)
        fork_ref = fork["receipt"]["hash"]
        for disposition in DISPOSITIONS:
            sid = disposition.lower()
            status, _ = self.post("/anchor/close", {
                "segment_id": sid,
                "segment_head": hashlib.sha256(sid.encode()).hexdigest(),
                "span_first": 1, "span_last": 1,
                "prev_close": anchor.SEGMENT_GENESIS,
                "generation_ref": fork_ref,
            })
            self.assertEqual(status, 200)
            status, submission = self.post("/anchor/segment-value", {
                "fork_ref": fork_ref, "segment_id": sid,
                "value": values[sid],
            })
            self.assertEqual(status, 200)
            self.assertEqual(submission["receipt"]["payload"]["kind"],
                             "SEGMENT_VALUE")
        status, terminal = self.post("/anchor/distributed-terminal", {
            "fork_ref": fork_ref,
        })
        self.assertEqual(status, 200)
        self.assertEqual(terminal["receipt"]["payload"]["kind"],
                         "SEGMENT_REJOIN")
        self.assertEqual(anchor.verify_fork_join()["verdict"], "MATCH")
        prices = [amount for _, amount, _ in self.payments]
        self.assertEqual(prices.count("0.0005"), 6)

    def test_w12_nested_submission_route_and_w13_composition_route(self):
        child_manifest = self.manifest()
        child_manifest["carrier"] = "not_allow"
        child_package = b"child-package"
        child_package_digest = hashlib.sha256(child_package).hexdigest()
        child_contribs, child_keys = self.contributions(child_manifest)
        status, child_fork = self.post("/anchor/governed/fork", {
            "manifest": child_manifest,
            "contributions": child_contribs,
            "package_digest": child_package_digest,
        })
        self.assertEqual(status, 200, child_fork)
        child_ref = child_fork["receipt"]["hash"]
        self.close_manifest(child_manifest, child_ref)
        status, child_terminal = self.post("/anchor/governed/rejoin", {
            "fork_ref": child_ref,
            "keys": child_keys,
            "package_digest": child_package_digest,
        })
        self.assertEqual(status, 200, child_terminal)
        self.assertEqual(child_terminal["disposition"], "NOT_ALLOW")
        for key in child_keys.values():
            self.assertNotIn(key, json.dumps(child_terminal))

        status, spent = self.post("/anchor/governed/rejoin", {
            "fork_ref": child_ref,
            "keys": child_keys,
            "package_digest": child_package_digest,
        })
        self.assertEqual(status, 422)
        self.assertTrue(spent["failed_predicate"].startswith(
            "GOVERNED_REJOIN_TERMINAL_STANDS"))

        parent_manifest = self.manifest(solving="distributed")
        parent_manifest["carrier"] = "parent-allow"
        for segment in parent_manifest["segments"]:
            segment["segment_id"] = "parent-" + segment["segment_id"]
        nested_sid = "parent-not_allow"
        for segment in parent_manifest["segments"]:
            if segment["segment_id"] == nested_sid:
                segment["nested"] = child_manifest
                segment["compose"] = True
                segment["declared_span"] = sum(
                    s["declared_span"] + 1
                    for s in child_manifest["segments"]) - 1
        parent_package = b"parent-package"
        parent_package_digest = hashlib.sha256(parent_package).hexdigest()
        parent_contribs, parent_keys = self.contributions(
            parent_manifest, nested=(nested_sid,))
        status, parent_fork = self.post("/anchor/governed/fork", {
            "manifest": parent_manifest,
            "contributions": parent_contribs,
            "package_digest": parent_package_digest,
        })
        self.assertEqual(status, 200, parent_fork)
        parent_ref = parent_fork["receipt"]["hash"]
        self.close_manifest(parent_manifest, parent_ref)
        status, nested_value = self.post("/anchor/nested-value", {
            "fork_ref": parent_ref, "segment_id": nested_sid,
            "child_fork_ref": child_ref,
        })
        self.assertEqual(status, 200, nested_value)
        self.submit_values(parent_manifest, parent_ref, parent_keys,
                           parent_package_digest, nested=(nested_sid,))
        status, parent_terminal = self.post(
            "/anchor/distributed-terminal", {"fork_ref": parent_ref})
        self.assertEqual(status, 200, parent_terminal)
        self.assertEqual(parent_terminal["disposition"], "ALLOW")

        composed_digest = hashlib.sha256(
            struct.pack(">Q", len(parent_package)) + parent_package +
            struct.pack(">Q", len(child_package)) + child_package
        ).hexdigest()
        before = anchor._read_all()
        original = anchor._composition_entry

        def interrupt_once(entries, fork_ref):
            anchor._composition_entry = original
            raise OSError("injected interruption before append")

        anchor._composition_entry = interrupt_once
        try:
            status, interrupted = self.post("/anchor/package-composition", {
                "fork_ref": parent_ref,
                "composed_package_digest": composed_digest,
            })
        finally:
            anchor._composition_entry = original
        self.assertEqual(status, 500)
        self.assertEqual(interrupted["failed_predicate"],
                         "ANCHOR_WRITE_INTERRUPTED")
        self.assertEqual(anchor._read_all(), before)
        self.assertFalse(any(
            entry["payload"].get("kind") == "PACKAGE_COMPOSITION"
            for entry in anchor._read_all()))

        status, composition = self.post("/anchor/package-composition", {
            "fork_ref": parent_ref,
            "composed_package_digest": composed_digest,
        })
        self.assertEqual(status, 200, composition)
        self.assertEqual(composition["receipt"]["payload"]["kind"],
                         "PACKAGE_COMPOSITION")
        self.assertNotIn(parent_package.decode(), json.dumps(composition))
        self.assertNotIn(child_package.decode(), json.dumps(composition))
        status, reused = self.post("/anchor/package-composition", {
            "fork_ref": parent_ref,
            "composed_package_digest": composed_digest,
        })
        self.assertEqual(status, 422)
        self.assertTrue(reused["failed_predicate"].startswith(
            "PACKAGE_COMPOSITION_STANDS"))
        self.assertEqual(anchor.replay()["verdict"], "MATCH")
        self.assertEqual(anchor.replay_refusals()["verdict"], "MATCH")
        self.assertEqual(anchor.verify_fork_join()["verdict"], "MATCH")

    def test_witness_is_verified_but_held_pending_ac14(self):
        status, report = self.routes.handle("GET", "/anchor/witness/verify")
        self.assertEqual(status, 200)
        self.assertEqual(report["verdict"], "MATCH")
        self.assertEqual(report["chain_entries"], 291)
        status, response = self.routes.handle("GET", "/anchor/witness")
        self.assertEqual(status, 423)
        self.assertEqual(response["failed_predicate"],
                         "AC14_REVIEW_OUTSTANDING")

    def test_review_gated_route_archive_replays_at_291_entry_head(self):
        reviewed = anchor_http.AnchorRoutes(
            anchor, state_dir=self.state, ac14_reviewed=True)
        status, archive_bytes, content_type = reviewed.handle(
            "GET", "/anchor/witness")
        self.assertEqual(status, 200)
        self.assertEqual(content_type, "application/zip")
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            self.assertIsNone(archive.testzip())
            with tempfile.TemporaryDirectory() as extracted:
                archive.extract("chain.jsonl", extracted)
                archive.extract("refusals.jsonl", extracted)
                archive.extract("verify_witness.py", extracted)
                report = subprocess.run(
                    [sys.executable,
                     str(Path(extracted) / "verify_witness.py"),
                     str(Path(extracted) / "chain.jsonl"),
                     str(Path(extracted) / "refusals.jsonl")],
                    check=True, capture_output=True, text=True, timeout=15)
        witness = json.loads(report.stdout)
        self.assertEqual(witness["verdict"], "MATCH")
        self.assertEqual(witness["chain_entries"], 291)
        self.assertEqual(
            witness["chain_head"],
            "f6b6bd376e5f7c0a947c9c05520d772d46779b3ddaa0693e7502d4b46b092a41")


if __name__ == "__main__":
    unittest.main()
