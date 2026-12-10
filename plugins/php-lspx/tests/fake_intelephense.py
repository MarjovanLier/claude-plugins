"""A stand-in for intelephense in lspfan tests.

Like intelephense, it asks for its settings with workspace/configuration only
when the initialize it receives says the client supports that request. It
reports what it got back as the message of one diagnostic on file:///report.
"""
import json
import sys


def read():
    headers = {}
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        line = line.strip()
        if not line:
            break
        key, _, value = line.decode().partition(":")
        headers[key.strip().lower()] = value.strip()
    return json.loads(sys.stdin.buffer.read(int(headers["content-length"])))


def send(msg):
    body = json.dumps(msg).encode()
    sys.stdout.buffer.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    sys.stdout.buffer.flush()


def report(text):
    start = {"line": 0, "character": 0}
    send({"jsonrpc": "2.0", "method": "textDocument/publishDiagnostics",
          "params": {"uri": "file:///report",
                     "diagnostics": [{"range": {"start": start, "end": start}, "message": text}]}})


may_ask = False
while (msg := read()) is not None:
    method = msg.get("method")
    if method == "initialize":
        capabilities = msg["params"].get("capabilities") or {}
        may_ask = (capabilities.get("workspace") or {}).get("configuration") is True
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {"capabilities": {}}})
    elif method == "initialized":
        if may_ask:
            send({"jsonrpc": "2.0", "id": "settings", "method": "workspace/configuration",
                  "params": {"items": [{"section": "intelephense"}, {"section": "other"}]}})
        else:
            report("never asked")
    elif method is None and msg.get("id") == "settings":
        report(json.dumps(msg.get("result")))
