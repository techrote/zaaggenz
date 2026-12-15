"""Loopback-only USB gesture receiver. Python 3.9+, no third-party packages."""
import argparse
import json
import os
import re
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

PAGE = Path(__file__).with_name('gesture.html').read_text(encoding='utf-8')
MAX_BODY = 65536
FIELDS = {
    'pulse': (), 'arm': ('bytes', 'duration_ms'), 'disarm': (), 'begin': (), 'end': ('reason',),
    'sample': ('groove', 'enjoyment', 'impact', 'contacts'), 'marker': ('tag',),
}

def validate(e):
    if not isinstance(e, dict) or not isinstance(e.get('type'), str) or e['type'] not in FIELDS:
        return False
    kind = e['type']
    if set(e) != {'v', 'session', 'seq', 'take', 't_ms', 'type', *FIELDS[kind]}:
        return False
    def integer(k, lower=0, upper=2**53-1):
        return type(e[k]) is int and lower <= e[k] <= upper
    if not (integer('v', 1, 1) and integer('seq', 1) and integer('take', 1) and
            integer('t_ms') and re.fullmatch('[0-9a-f]{32}', str(e['session'])) and
            isinstance(e['session'], str)):
        return False
    if kind == 'sample':
        def unit(k):
            return type(e[k]) in (float, int) and 0 <= e[k] <= 1
        return (integer('contacts', 1, 2) and unit('groove') and unit('enjoyment') and
                (unit('impact') if e['contacts'] == 2 else e['impact'] is None))
    if kind == 'arm':
        return integer('bytes', 1) and (e['duration_ms'] is None or integer('duration_ms'))
    if kind == 'end':
        return e['reason'] in ('lift','cancel','pause','ended','seek','hidden','blur','track','disarm','buffer')
    if kind == 'marker':
        return e['tag'] in ('fakeout','return','texture')
    return True

def handler(port, out, token):
    seen = {}
    host = f'127.0.0.1:{port}'
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(3)
        def log_message(self, *_):
            pass
        def reply(self, code, data=b'', content='text/plain', policy="default-src 'none'"):
            self.send_response(code)
            self.send_header('Content-Type', content)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', policy)
            self.end_headers()
            if data:
                self.wfile.write(data)
        def do_GET(self):
            if self.headers.get('Host') != host or urlsplit(self.path).path != '/':
                return self.reply(404)
            if self.headers.get('Sec-Fetch-Site') == 'cross-site':
                return self.reply(403)
            nonce = secrets.token_urlsafe(20)
            payload = PAGE.replace('__TOKEN__', token).replace('__NONCE__', nonce).encode()
            self.reply(200, payload, 'text/html; charset=utf-8',
                       f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; "
                       "media-src blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        def do_POST(self):
            if self.path != '/events':
                return self.reply(404)
            if (self.headers.get('Host') != host or self.headers.get('Origin') != f'http://{host}' or
                    not secrets.compare_digest(self.headers.get('X-Feel-Token','').encode(), token.encode())):
                return self.reply(403)
            if self.headers.get_content_type() != 'application/json':
                return self.reply(415)
            try:
                size = int(self.headers.get('Content-Length','0'))
                if not 0 < size <= MAX_BODY:
                    return self.reply(413)
                batch = json.loads(self.rfile.read(size))
                if not isinstance(batch, list) or not 1 <= len(batch) <= 80 or not all(map(validate, batch)):
                    return self.reply(400)
            except (ValueError, RecursionError):
                return self.reply(400)
            for event in batch:
                sid, seq = event['session'], event['seq']
                last = seen.get(sid, 0)
                if seq <= last:
                    continue
                line = json.dumps(event, separators=(',', ':'), allow_nan=False)
                out.write(line + '\n')
                out.flush()
                seen[sid] = seq
            return self.reply(204)
    return Handler

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', default=8766, type=int)
    p.add_argument('--out', default='feel-pad.jsonl', type=Path)
    args = p.parse_args()
    if not 1024 <= args.port <= 65535:
        p.error('port must be 1024–65535')
    # Separate file per receiver lifetime; prevents confusing old takes with a live stream.
    with HTTPServer(('127.0.0.1',args.port), BaseHTTPRequestHandler) as server:
        fd = os.open(args.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as out:
            server.RequestHandlerClass = handler(args.port, out, secrets.token_urlsafe(32))
            print(f'Feel Pad ready: http://127.0.0.1:{args.port}/ • {args.out}', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass

if __name__ == '__main__':
    main()
