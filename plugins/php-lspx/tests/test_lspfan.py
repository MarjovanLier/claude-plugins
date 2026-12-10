"""lspfan must hand intelephense its stub list, xhprof included.

Run: python3 -m unittest discover -s plugins/php-lspx/tests
"""
import json
import os
import queue
import shlex
import subprocess
import sys
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LSPFAN = os.path.join(HERE, "..", "bin", "lspfan")
FAKE = os.path.join(HERE, "fake_intelephense.py")


def send(proc, msg):
    body = json.dumps(msg).encode()
    proc.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
    proc.stdin.flush()


def read_frames(stream, out):
    while True:
        headers = {}
        while True:
            line = stream.readline()
            if not line:
                return
            line = line.strip()
            if not line:
                break
            key, _, value = line.decode().partition(":")
            headers[key.strip().lower()] = value.strip()
        out.put(json.loads(stream.read(int(headers["content-length"]))))


def settings_the_backend_got(client_capabilities):
    """Run lspfan over the fake backend and return the backend's report."""
    backend = "%s %s" % (shlex.quote(sys.executable), shlex.quote(FAKE))
    proc = subprocess.Popen([sys.executable, LSPFAN, "--lsp", backend],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    frames = queue.Queue()
    threading.Thread(target=read_frames, args=(proc.stdout, frames), daemon=True).start()
    try:
        send(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"processId": None, "rootUri": None,
                               "capabilities": client_capabilities}})
        send(proc, {"jsonrpc": "2.0", "method": "initialized", "params": {}})
        while True:
            msg = frames.get(timeout=10)
            if msg.get("method") == "textDocument/publishDiagnostics":
                return msg["params"]["diagnostics"][0]["message"]
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


class StubSettingsTest(unittest.TestCase):
    def test_intelephense_gets_its_default_stubs_plus_xhprof(self):
        # Claude Code may not offer workspace/configuration, so both shapes must work.
        for capabilities in ({}, {"workspace": {"configuration": True}}):
            with self.subTest(client_capabilities=capabilities):
                report = settings_the_backend_got(capabilities)
                self.assertNotEqual(report, "never asked")
                intelephense, other = json.loads(report)
                self.assertIn("xhprof", intelephense["stubs"])
                self.assertIn("standard", intelephense["stubs"])
                self.assertEqual(other, {})


if __name__ == "__main__":
    unittest.main()
