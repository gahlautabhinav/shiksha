"""The checker as one page, served to this computer only."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import service

PAGE = Path(__file__).with_name("page.html")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Content-Security-Policy", "default-src 'self' 'unsafe-inline'; img-src data:")
        self.end_headers()
        self.wfile.write(body)

    def _local(self):
        """Only pages of this server may ask, not another site open in the same browser."""
        host = self.headers.get("Host", "").rsplit(":", 1)[0]
        origin = self.headers.get("Origin")
        return host in ("127.0.0.1", "localhost") and origin in (None, f"http://{self.headers.get('Host')}")

    def do_GET(self):
        if not self._local():
            return self._send(403, {"error": "local use only"})
        if self.path == "/":
            return self._send(200, PAGE.read_bytes(), "text/html")
        if self.path == "/pathas":
            return self._send(200, service.KINDS)
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", 0))
        except ValueError:
            size = -1
        if not self._local():
            return self._send(403, {"error": "local use only"})
        if not 0 <= size <= 8 * service.LIMIT:
            self.close_connection = True
            return self._send(413, {"error": "The text is too long."})
        try:
            q = json.loads(self.rfile.read(size))
            text = {k: str(q.get(k, "")) for k in ("patha", "text", "mantra", "pada", "padas")}
            padas = [int(x) for x in text["padas"].split(",")] if text["padas"].strip() else ()
            if self.path == "/say":
                return self._send(200, service.say(text["patha"], text["mantra"].strip(), text["pada"], padas))
            if self.path == "/check":
                return self._send(200, service.check(text["patha"], text["text"], text["mantra"].strip(), text["pada"], padas))
            return self._send(404, {"error": "not found"})
        except service.Problem as error:
            return self._send(400, {"error": str(error)})
        except (ValueError, AttributeError, RecursionError):
            return self._send(400, {"error": "The request could not be read."})

    def log_message(self, *args):
        pass


def serve(port):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"Open http://127.0.0.1:{httpd.server_port}/ in a browser. Ctrl+C stops it.", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
