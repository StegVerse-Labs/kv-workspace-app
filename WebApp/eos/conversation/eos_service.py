#!/usr/bin/env python3
"""EOS conversational service — the finished proving form of EOS.

A thin dispatcher, deliberately not a runtime: the service holds NO
conversation state. Every turn is dispatched as a fresh `eos.py turn`
subprocess that replays the segment chain, appends exactly one receipted
transition, and dies. The conversation lives only in the hash-chained
segment on disk — any client, in any later process, can replay it.

Endpoints (localhost only):
  GET  /health     -> service + seat + corpus pin status
  POST /eos/open   {segment}            -> open a segment (genesis receipt)
  POST /eos/turn   {segment, message}   -> one governed turn (fresh process)
  POST /eos/close  {segment}            -> seal the segment (SEGMENT_CLOSE)
  POST /eos/replay {segment}            -> verify chain + project transcript

Grammar (in eos.py): propose -> project -> evaluate -> admit -> project.
FACTUAL answers come from the filed corpus only; a factual miss FAILS
CLOSED. CONVERSATIONAL proposals come from the StegVerse AI seat and are
admitted only as class CONVERSATION, never as fact.

Stdlib only. Proving grade, on the coordinator node; production binding
is a transport change (ECOCHAT-BIND-001 / Q3), not a rebuild.
"""
import hashlib, json, os, re, socket, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
EOS_PY = os.path.join(HERE, "eos.py")
CORPUS = os.path.join(HERE, "corpus.json")
PORT = int(os.environ.get("EOS_PORT", "8793"))
SEAT_HEALTH = "http://127.0.0.1:8791/health"
SEGMENT_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
TURN_LOCK = threading.Lock()  # serialize chain appends; the chain is the state


def sha256_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def run_eos(args, timeout=180):
    r = subprocess.run([sys.executable, EOS_PY] + args,
                       capture_output=True, text=True, timeout=timeout, cwd=HERE)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def seat_ok():
    try:
        with urllib.request.urlopen(SEAT_HEALTH, timeout=3) as resp:
            return json.loads(resp.read()).get("status") == "ok"
    except Exception:
        return False


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # keep the log clean; receipts are the record
        pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "service": "eos",
                             "seat": "ok" if seat_ok() else "unreachable",
                             "corpus_sha256": sha256_file(CORPUS),
                             "state": "segments on disk; service holds none"})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            req = self._body()
        except Exception:
            return self._send(400, {"error": "invalid JSON body"})
        segment = str(req.get("segment", ""))
        if not SEGMENT_RE.match(segment):
            return self._send(400, {"error": "invalid segment id"})
        if self.path == "/eos/open":
            with TURN_LOCK:
                code, out, err = run_eos(["open", segment], timeout=30)
            if code != 0:
                return self._send(500, {"error": err or out})
            return self._send(200, {"segment": segment, "opened": out})
        if self.path == "/eos/turn":
            message = str(req.get("message", ""))
            if not message.strip():
                return self._send(400, {"error": "empty message"})
            with TURN_LOCK:
                code, out, err = run_eos(["turn", segment, message])
            if code != 0:
                if "SEGMENT_CLOSED" in err:
                    return self._send(409, {"error": "SEGMENT_CLOSED",
                                            "detail": err})
                return self._send(500, {"error": err or out})
            try:
                return self._send(200, json.loads(out.splitlines()[-1]))
            except Exception:
                return self._send(500, {"error": "unparseable turn output", "raw": out})
        if self.path == "/eos/close":
            with TURN_LOCK:
                code, out, err = run_eos(["close", segment], timeout=60)
            if code != 0:
                return self._send(409, {"error": err or out})
            try:
                return self._send(200, json.loads(out.splitlines()[-1]))
            except Exception:
                return self._send(500, {"error": "unparseable close output", "raw": out})
        if self.path == "/eos/replay":
            code, out, err = run_eos(["replay", segment], timeout=60)
            return self._send(200 if code == 0 else 409,
                              {"segment": segment, "chain_valid": code == 0,
                               "replay": out, "error": err or None})
        return self._send(404, {"error": "not found"})


class StampedServer(ThreadingHTTPServer):
    """Server that stamps every act it serves and counts in-flight acts.

    In demand-instantiated mode the idle watchdog reads these stamps:
    the instance dismisses itself only when no act is in flight and
    none has arrived for the idle window. Conversation state lives in
    segment records on disk, worked by the run_eos subprocess per
    turn; this service is a thin projection over them and holds
    nothing between acts but a lock.
    """

    daemon_threads = True
    last_activity = 0.0
    busy = 0

    def process_request(self, request, client_address):
        self.last_activity = time.time()
        self.busy += 1
        try:
            super().process_request(request, client_address)
        except Exception:
            self.busy -= 1
            raise

    def shutdown_request(self, request):
        self.last_activity = time.time()
        self.busy = max(0, self.busy - 1)
        super().shutdown_request(request)


def _idle_watchdog(server, idle_secs):
    while True:
        time.sleep(2)
        if server.busy == 0 and \
                time.time() - server.last_activity > idle_secs:
            print("eos idle exit: %ds without an act"
                  % idle_secs, flush=True)
            threading.Thread(target=server.shutdown, daemon=True).start()
            time.sleep(1)
            os._exit(0)


def main():
    idle_secs = int(os.environ.get("EOS_IDLE_EXIT_SECONDS", "0"))
    activated = int(os.environ.get("LISTEN_FDS", "0")) >= 1 and \
        int(os.environ.get("LISTEN_PID", "0")) == os.getpid()
    if activated:
        # Demand instantiation: systemd holds the listening socket and
        # started this process BECAUSE an act arrived on it.
        server = StampedServer(("127.0.0.1", PORT), Handler,
                               bind_and_activate=False)
        server.socket = socket.socket(fileno=3)
        server.server_address = server.socket.getsockname()
        server.last_activity = time.time()
        print(f"eos instantiated by an act on {server.server_address}",
              flush=True)
    else:
        server = StampedServer(("127.0.0.1", PORT), Handler)
        server.last_activity = time.time()
        print(f"eos on 127.0.0.1:{PORT}", flush=True)
    if idle_secs > 0:
        threading.Thread(target=_idle_watchdog,
                         args=(server, idle_secs), daemon=True).start()
    server.serve_forever()


if __name__ == "__main__":
    main()
