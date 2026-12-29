"""Local-only dashboard for the bundled fixture runner."""
from __future__ import annotations
import argparse,json,threading,subprocess
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs,urlsplit
from .benchmark import scenarios,run_case
PACKAGE=Path(__file__).resolve().parent
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,port=8767):
        super().__init__(("127.0.0.1",port),Handler)
        self.run_lock=threading.Lock()
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,content,payload):
        self.send_response(status);self.send_header("Content-Type",content);self.send_header("Content-Length",str(len(payload)))
        self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY");self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers();self.wfile.write(payload)
    def js(self,status,data):
        self.reply(status,"application/json; charset=utf-8",json.dumps(data).encode())
    def do_GET(self):
        hosts={f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
        if self.headers.get("Sec-Fetch-Site")=="cross-site" or self.headers.get("Host") not in hosts or (self.headers.get("Origin") and self.headers.get("Origin") not in {"http://"+h for h in hosts}):
            self.js(403,{"error":"Only same-origin loopback requests are allowed."});return
        parsed=urlsplit(self.path)
        if parsed.path=="/" and not parsed.query:
            self.reply(200,"text/html; charset=utf-8",(PACKAGE/"dashboard.html").read_bytes());return
        if parsed.path=="/api/scenarios" and not parsed.query:
            self.js(200,{"scenarios":scenarios()});return
        if parsed.path=="/api/case":
            args=parse_qs(parsed.query)
            if set(args)!={"id"} or len(args["id"])!=1 or args["id"][0] not in {r["id"] for r in scenarios()}:
                self.js(400,{"error":"Choose one bundled scenario ID."});return
            if not self.server.run_lock.acquire(blocking=False):
                self.js(409,{"error":"Another fixture run is in progress."});return
            try:
                self.js(200,run_case(args["id"][0]))
            except (RuntimeError,ValueError,TimeoutError,subprocess.SubprocessError):
                self.js(500,{"error":"Trusted fixture runner did not complete."})
            finally:self.server.run_lock.release()
            return
        self.js(404,{"error":"Not found"})
def main():
    p=argparse.ArgumentParser();p.add_argument("--port",type=int,default=8767);args=p.parse_args()
    if not 1<=args.port<=65535:p.error("port must be between 1 and 65535")
    server=Server(args.port);print(f"PatchProof: http://127.0.0.1:{server.server_port}/",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":main()
