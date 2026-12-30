#!/usr/bin/env python3
"""smoke_test.py — StegApp face carriage proof.

1. Both modules compile.
2. Neither module contains a machine-local absolute path
   ("/home/") — every root derives from STEGAPP_STATE_ROOT /
   STEGAPP_KV_ASSISTANT_DIR / the module's own directory.
3. With STEGAPP_KV_ASSISTANT_DIR set, the face is launched as a
   subprocess against a fixture state root (serve.py serves at
   module level, as in production) and answers the terms route
   and the contacts route — the contacts ledger empty, rendering
   its standing empty state.

Run: STEGAPP_KV_ASSISTANT_DIR=<parent of kv_assistant> \
       python3 smoke_test.py
"""

import os
import py_compile
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))

for mod in ("serve.py", "stegapp.py"):
    path = os.path.join(HERE, mod)
    py_compile.compile(path, doraise=True)
    src = open(path).read()
    assert "/home/" not in src, "%s still carries a machine path" % mod
print("smoke_test: compile + no machine-local paths PASS")

if not os.environ.get("STEGAPP_KV_ASSISTANT_DIR"):
    print("smoke_test: STEGAPP_KV_ASSISTANT_DIR unset — live-route "
          "stage skipped (the face names this input at startup)")
    sys.exit(0)

state = tempfile.mkdtemp()
for sub in ("correspondence-kv/root", "contacts-kv/root"):
    os.makedirs(os.path.join(state, sub), exist_ok=True)

# Initialize the fixture ledgers with the KV package's own
# install act, as an install on any host would.
setup = subprocess.run(
    [sys.executable, "-c",
     "import os, sys; sys.path.insert(0, os.environ["
     "'STEGAPP_KV_ASSISTANT_DIR']); "
     "from kv_assistant import resident as R; "
     "[R.KVAssistantResident.install(os.path.join("
     "os.environ['STEGAPP_STATE_ROOT'], s)) for s in "
     "('correspondence-kv/root', 'contacts-kv/root')]"],
    env=dict(os.environ, STEGAPP_STATE_ROOT=state),
    capture_output=True, text=True, timeout=60)
assert setup.returncode == 0, setup.stderr

sock = socket.socket()
sock.bind(("127.0.0.1", 0))
port = sock.getsockname()[1]
sock.close()

env = dict(os.environ, STEGAPP_STATE_ROOT=state,
           STEGAPP_PORT=str(port))
proc = subprocess.Popen(
    [sys.executable, os.path.join(HERE, "serve.py")],
    env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    text=True)
try:
    deadline = time.time() + 30
    body = None
    while time.time() < deadline:
        if proc.poll() is not None:
            raise SystemExit("face exited early:\n" + proc.stdout.read())
        try:
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/terms" % port,
                    timeout=5) as r:
                body = r.read().decode()
                assert r.status == 200
            break
        except Exception:
            time.sleep(0.5)
    assert body and "Terms" in body, (body or "")[:200]
    with urllib.request.urlopen(
            "http://127.0.0.1:%d/contacts" % port, timeout=10) as r:
        contacts = r.read().decode()
        assert r.status == 200 and "Contacts" in contacts, \
            contacts[:200]
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
print("smoke_test: live terms + contacts routes PASS")
