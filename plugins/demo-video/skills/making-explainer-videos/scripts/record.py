#!/usr/bin/env python3
"""Open a page in the browser that shows the lines one by one and records them with the microphone.

usage: python3 record.py [--film folder] [--port 8765] [--no-open]

The recordings go to voice/raw/<id>.wav and nowhere else: the page talks only to this program, and this program only to this computer.
An earlier take is kept in voice/raw/takes/. Stop with Ctrl+C. Afterwards: voice.py, align.py, timing.py. Nothing to install.
"""
import argparse, errno, http.server, json, os, re, subprocess, sys, time, urllib.parse, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
SPEED = 7.9


def make_handler(film, lines, port):
    raw = os.path.join(film, "voice", "raw")
    known = {l["id"] for l in lines}
    os.makedirs(os.path.join(raw, "takes"), exist_ok=True)
    take = lambda i: os.path.join(raw, i + ".wav")

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def own_page(self):      # another website open in the same browser gets nothing
            return self.headers.get("Host", "") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def answer(self, code, body=b"", kind="application/json; charset=utf-8"):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            for name, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urllib.parse.unquote(self.path.split("?")[0])
            if not self.own_page():
                return self.answer(403)
            if path == "/":
                return self.answer(200, open(os.path.join(HERE, "record.html"), "rb").read(), "text/html; charset=utf-8")
            if path == "/lines":
                spoken = lambda l: l.get("spoken") or l["text"]
                return self.answer(200, [{"id": l["id"], "scene": l["scene"], "text": l["text"], "spoken": spoken(l), "seconds": round(len(spoken(l)) / SPEED, 1),
                                          "done": os.path.exists(take(l["id"]))} for l in lines])
            m = re.fullmatch(r"/take/(.+)\.wav", path)      # only the ids of lines.json lead to a file
            if m and m[1] in known and os.path.exists(take(m[1])):
                return self.answer(200, open(take(m[1]), "rb").read(), "audio/wav")
            self.answer(404)

        def do_POST(self):
            m, size = re.fullmatch(r"/take/(.+)", urllib.parse.unquote(self.path)), int(self.headers.get("Content-Length") or 0)
            if not self.own_page() or self.headers.get("Origin") not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}") or not m or m[1] not in known:
                return self.answer(403)
            if not 44 < size < 60_000_000:
                return self.answer(413)
            body = self.rfile.read(size)
            if body[:4] != b"RIFF" or body[8:12] != b"WAVE":
                return self.answer(400)
            path = take(m[1])
            if os.path.exists(path):
                stamp = time.strftime("%Y%m%d-%H%M%S", time.localtime(os.path.getmtime(path)))
                os.replace(path, os.path.join(raw, "takes", f"{m[1]}_{stamp}.wav"))
            with open(path + ".part", "wb") as f:
                f.write(body)
            os.replace(path + ".part", path)
            print(f"saved {m[1]}, {sum(os.path.exists(take(i)) for i in known)} of {len(known)}", flush=True)
            self.answer(200, {"saved": m[1]})

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--film", default=".")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-open", action="store_true")
    a = ap.parse_args()
    try:
        lines = json.load(open(os.path.join(a.film, "lines.json"), encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"there is no lines.json in {os.path.abspath(a.film)}: write the script first, or name the folder with --film")
    for port in range(a.port, a.port + 10):      # the next free one when a port is taken
        try:
            server = http.server.ThreadingHTTPServer(("127.0.0.1", port), make_handler(a.film, lines, port))
            break
        except PermissionError:
            sys.exit("a sandbox forbids the page on 127.0.0.1: run this command outside of the sandbox")
        except OSError as e:
            if e.errno != errno.EADDRINUSE:
                raise
    else:
        sys.exit("no free port; is another recording page still open?")
    url = f"http://127.0.0.1:{port}"
    print(f"recording page: {url}\nrecordings: {os.path.abspath(os.path.join(a.film, 'voice', 'raw'))}\nstop: Ctrl+C", flush=True)
    if not a.no_open and (sys.platform != "darwin" or subprocess.run(["open", "-a", "Google Chrome", url], capture_output=True).returncode):
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")


if __name__ == "__main__":
    main()
