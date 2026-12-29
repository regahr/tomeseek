#!/usr/bin/env python3
"""Runs `tomeseek read` as separate processes against a small server on 127.0.0.1.

The shipped program refuses this address. So this script uses a second build whose entry point,
`tomeseek.local_test_main`, takes the port of the test server as its first word:

    blood build tomeseek.main -o tomeseek
    blood build tomeseek.local_test_main -o tomeseek-localtest
    tools/local_server_test.py ./tomeseek ./tomeseek-localtest
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LIST = ("# Growing a Small Garden\n\nby Ann Strider\n\n"
        "1. Small Seeds\n2. Wet Soil\n3. Long Roots\n4. Green \x1b[31mLeaves\n5. Ripe Fruit\n")
MD = "text/markdown; charset=utf-8"
LOG = []
ROUTES = {}


def page(body=LIST, status=200, kind=MD, headers=()):
    return (status, kind, body, headers)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        began = time.time()
        entry = {"path": self.path, "began": began, "agent": self.headers.get("User-Agent"),
                 "if_none_match": self.headers.get("If-None-Match")}
        LOG.append(entry)
        status, kind, body, headers = ROUTES.get(self.path, page("gone", 404))
        if entry["if_none_match"] and ("ETag", entry["if_none_match"]) in headers:
            status, body = 304, ""
        time.sleep(0.3)
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        entry["ended"] = time.time()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


failed = []
folders = []


def check(name, ok, detail=""):
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "  " + detail))
    if not ok:
        failed.append(name)


def main():
    shipped, local = (os.path.abspath(p) for p in sys.argv[1:3])
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    def command(home, *words, program=None):
        env = dict(os.environ, TOMESEEK_HOME=home, http_proxy="http://127.0.0.1:1", ALL_PROXY="http://127.0.0.1:1")
        args = [program] if program else [local, str(port)]
        return subprocess.Popen(args + list(words), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def run(home, *words, program=None):
        process = command(home, *words, program=program)
        out, err = process.communicate(timeout=120)
        return process.returncode, out + err

    def reset(routes):
        LOG.clear()
        ROUTES.clear()
        ROUTES.update(routes)
        folders.append(tempfile.mkdtemp(prefix="tomeseek-local-"))
        return folders[-1]

    def asked():
        return [e["path"] for e in LOG]

    # A list, with its lines, its signs, our name, and no control sign.
    home = reset({"/list.md": page()})
    code, out = run(home, "read", base + "/list.md", "--title", "Growing a small garden", "--by", "Strider")
    check("a list is printed", code == 0 and "Small Seeds" in out and "line 5" in out and "line 9" in out, out)
    check("the signs are named", "title on line 1" in out and "surname on line 3" in out, out)
    check("control signs are not printed", "\x1b" not in out and "Green  [31mLeaves" in out, repr(out))
    check("robots.txt is read first", asked() == ["/robots.txt", "/list.md"], str(asked()))
    check("the name of the program", all((e["agent"] or "").startswith("tomeseek/") and "@" not in e["agent"] for e in LOG),
          str([e["agent"] for e in LOG]))
    code, out = run(home, "read", base + "/list.md", "--json")
    answer = json.loads(out) if code == 0 else {}
    check("--json", answer.get("found") is True and [x["line"] for x in answer.get("lines", [])] == [5, 6, 7, 8, 9], out)
    check("a saved page is not opened again", asked() == ["/robots.txt", "/list.md"], str(asked()))

    # --offline opens nothing.
    code, out = run(home, "read", base + "/list.md", "--offline")
    check("--offline shows a saved page", code == 0 and "Small Seeds" in out, out)
    home = reset({"/list.md": page()})
    code, out = run(home, "read", base + "/list.md", "--offline")
    check("--offline opens nothing", code == 1 and "Not found" in out and not LOG, out + str(asked()))

    # The shipped program refuses the address of the test server.
    home = reset({"/list.md": page()})
    code, out = run(home, "read", base + "/list.md", program=shipped)
    check("the shipped program refuses 127.0.0.1", code != 0 and not LOG, out + str(asked()))

    # A forbidden path is not opened.
    home = reset({"/robots.txt": page("User-agent: *\nDisallow: /closed/\n", kind="text/plain"), "/closed/list.md": page()})
    code, out = run(home, "read", base + "/closed/list.md")
    check("a forbidden path is not opened", code == 1 and asked() == ["/robots.txt"] and "robots.txt" in out, out + str(asked()))

    # A robots.txt with a server error keeps the host closed.
    home = reset({"/robots.txt": page("x", 500), "/list.md": page()})
    code, out = run(home, "read", base + "/list.md")
    check("robots.txt with a server error", code == 1 and asked() == ["/robots.txt"], out + str(asked()))

    # The gap between two commands, one after the other.
    home = reset({"/a.md": page(), "/b.md": page()})
    run(home, "read", base + "/a.md")
    run(home, "read", base + "/b.md")
    gaps = [b["began"] - a["ended"] for a, b in zip(LOG, LOG[1:])]
    check("the gap stays between two commands", len(LOG) == 3 and min(gaps) >= 0.95, str(gaps))

    # Two commands that start together.
    home = reset({"/a.md": page(), "/b.md": page(), "/c.md": page()})
    together = [command(home, "read", base + p) for p in ("/a.md", "/b.md", "/c.md")]
    outs = [p.communicate(timeout=120)[0] for p in together]
    began = sorted(LOG, key=lambda e: e["began"])
    gaps = [b["began"] - a["ended"] for a, b in zip(began, began[1:])]
    check("the gap stays when commands start together",
          all(p.returncode == 0 for p in together) and len(LOG) >= 4 and min(gaps) >= 0.95, str(gaps) + str(outs))
    check("one robots.txt for three commands", asked().count("/robots.txt") == 1, str(asked()))

    # Crawl-delay.
    home = reset({"/robots.txt": page("User-agent: *\nCrawl-delay: 3\n", kind="text/plain"), "/a.md": page()})
    run(home, "read", base + "/a.md")
    check("Crawl-delay is kept", len(LOG) == 2 and LOG[1]["began"] - LOG[0]["ended"] >= 2.95,
          str([e["began"] for e in LOG]))

    # Redirects.
    home = reset({"/a": page("", 302, headers=[("Location", "/list.md")]), "/list.md": page()})
    code, out = run(home, "read", base + "/a")
    check("a redirect is followed", code == 0 and asked() == ["/robots.txt", "/a", "/list.md"], out + str(asked()))
    for target in ("http://10.0.0.1/x", "https://localhost/x", f"http://127.0.0.2:{port}/x", "file:///etc/passwd"):
        home = reset({"/a": page("", 302, headers=[("Location", target)])})
        code, out = run(home, "read", base + "/a")
        check("redirect refused: " + target, code == 1 and asked() == ["/robots.txt", "/a"] and "root:" not in out, out + str(asked()))
    routes = {f"/r{i}": page("", 302, headers=[("Location", f"/r{i + 1}")]) for i in range(8)}
    home = reset(routes)
    code, out = run(home, "read", base + "/r0")
    check("five redirects at most", code == 1 and asked() == ["/robots.txt"] + [f"/r{i}" for i in range(6)], out + str(asked()))

    # Refusals close the host.
    for status, headers in ((401, []), (403, []), (429, [("Retry-After", "600")]), (503, [])):
        home = reset({"/no.md": page("no", status, headers=headers), "/list.md": page()})
        first, _ = run(home, "read", base + "/no.md")
        code, out = run(home, "read", base + "/list.md")
        check(f"{status} closes the host", first == 1 and code == 1 and asked() == ["/robots.txt", "/no.md"], out + str(asked()))

    # A missing page is remembered.
    home = reset({})
    run(home, "read", base + "/gone.md")
    code, out = run(home, "read", base + "/gone.md")
    check("a 404 is saved", code == 1 and asked() == ["/robots.txt", "/gone.md"], out + str(asked()))

    # After 30 days the tool asks if the page changed.
    home = reset({"/e.md": page(headers=[("ETag", '"v1"')])})
    run(home, "read", base + "/e.md")
    db = sqlite3.connect(os.path.join(home, "pages.db"))
    try:
        db.execute("UPDATE page SET at_ms = at_ms - 2678400000")
        db.commit()
    except sqlite3.OperationalError as error:
        check("a page was saved", False, str(error))
    db.close()
    code, out = run(home, "read", base + "/e.md")
    check("an old page is asked for again", code == 0 and "Small Seeds" in out and bool(LOG) and LOG[-1]["if_none_match"] == '"v1"', out + str(LOG))

    # Size, page type, no list.
    home = reset({"/big.md": page("x" * (6 * 1024 * 1024))})
    code, out = run(home, "read", base + "/big.md")
    check("a page over 5 MB is refused", code == 1 and "5 MB" in out, out[:300])
    home = reset({"/h.html": page("<html><ol><li>a</li></ol>", kind="text/html")})
    code, out = run(home, "read", base + "/h.html")
    check("HTML is not read", code == 1 and "HTML" in out, out)
    home = reset({"/n.md": page("# Nothing\n\nNo list here.\n")})
    code, out = run(home, "read", base + "/n.md")
    check("no list says why", code == 1 and "Not found" in out and "chapter" in out, out)

    server.shutdown()
    for folder in folders:
        shutil.rmtree(folder, ignore_errors=True)
    print(f"{len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
