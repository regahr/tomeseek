#!/usr/bin/env python3
"""Runs `tomeseek read` and the web search of `tomeseek chapters` as separate processes against a small server on 127.0.0.1.

The shipped program refuses this address. So this script uses a second build whose entry point,
`tomeseek.localtest.main`, takes the port of the test server as its first word:

    blood build tomeseek.main -o tomeseek
    blood build tomeseek.localtest.main -o tomeseek-localtest
    tools/local_server_test.py ./tomeseek ./tomeseek-localtest
"""
import gzip
import hashlib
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
        route = self.path
        if route.startswith("/api.github.com/search/"):
            route = route.split("?")[0] + ("?stars" if "sort=stars" in route else "")
        status, kind, body, headers = ROUTES.get(route, page("gone", 404))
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


API = "/api.github.com"
RAW = "/raw.githubusercontent.com"
NAMES = ["Small Seeds", "Wet Soil", "Long Roots", "Green Leaves", "Ripe Fruit"]
BOOK = "Deep Gardens"


def numbered(names=NAMES):
    return "## Contents\n\n" + "".join(f"{i}. {n}\n" for i, n in enumerate(names, 1))


def readme(head=f"# {BOOK}\n\nby Ann Strider\n", names=NAMES):
    return head + "\n" + numbered(names)


def as_json(value):
    return page(json.dumps(value), kind="application/json")


def project(full, kind="User", description="", homepage="", fork=False):
    return {"full_name": full, "owner": {"login": full.split("/")[0], "type": kind}, "description": description,
            "homepage": homepage, "default_branch": "main", "fork": fork}


def github(projects, accounts, files, found_by_name=(), extra=None):
    """Routes of a made-up GitHub. `files` is {full_name: {file name: text}}."""
    routes = {API + "/search/repositories": as_json({"items": projects}),
              API + "/search/repositories?stars": as_json({"items": projects}),
              API + "/search/users": as_json({"items": [{"login": x} for x in found_by_name]})}
    for login, name in accounts.items():
        routes[f"{API}/users/{login}"] = as_json({"login": login, "name": name})
    for full, content in files.items():
        routes[f"{API}/repos/{full}/contents/?ref=main"] = as_json([{"name": n, "type": "file"} for n in content])
        for name, text in content.items():
            routes[f"{RAW}/{full}/main/{name}"] = page(text, kind="text/plain; charset=utf-8")
    routes.update(extra or {})
    return routes


def web_search_tests(shipped, run, reset):
    record = {"key": "/books/OL1M", "title": "Another book", "writer": "Bob Moss", "year": 2001,
              "toc": [{"label": "", "title": n, "level": 0} for n in NAMES]}

    def loaded(routes):
        home = reset(routes)
        pack = os.path.join(home, "p.jsonl.gz")
        data = gzip.compress((json.dumps(record) + "\n").encode())
        with open(pack, "wb") as f:
            f.write(data)
        with open(os.path.join(home, "p.manifest.json"), "w") as f:
            json.dump({"source": "made-up", "date": "2026-02", "pack": "p.jsonl.gz", "lines": 1,
                       "sha256": hashlib.sha256(data).hexdigest()}, f)
        code, out = run(home, "load", pack, program=shipped)
        assert code == 0, out
        return home

    def ask(home, *more, writer="Ann Strider", title=BOOK):
        words = ["chapters", title] + (["--by", writer] if writer else [])
        return run(home, *words, *more)

    def refused(name, routes, writer="Ann Strider", title=BOOK):
        home = loaded(routes)
        code, out = ask(home, writer=writer, title=title)
        check(name, code == 1 and "Not found" in out and "Small Seeds" not in out and "Wet Soil" not in out, out + str([e["path"][:60] for e in LOG]))

    own = github([project("ann/gardens")], {"ann": "Ann Strider"}, {"ann/gardens": {"README.md": readme()}})
    home = loaded(own)
    code, out = ask(home)
    check("web: the writer's own project", code == 0 and "Small Seeds" in out and "line 7" in out and "GitHub" in out, out)
    check("web: no more than 20 requests", len(LOG) <= 20, str(len(LOG)))
    asked_first = len(LOG)
    ask(home)
    check("web: the answers are saved", len(LOG) == asked_first, str(len(LOG) - asked_first))
    home = loaded(own)
    code, out = ask(home, "--offline")
    check("web: --offline sends nothing", code == 1 and not LOG, out + str(LOG))
    home = loaded(own)
    code, out = ask(home, writer="")
    check("web: no writer, no search", code == 1 and not LOG and "--by" in out, out + str(LOG))
    home = loaded(own)
    code, out = ask(home, "--json")
    answer = json.loads(out) if code == 0 else {}
    check("web: --json", answer.get("found") is True and answer.get("for_ai") is True and len(answer.get("lines", [])) == 5, out)
    home = loaded(own)
    code, out = run(home, "chapters", "Another book", "--by", "Moss")
    check("web: the catalogue comes first", code == 0 and not LOG, out + str(LOG))

    # Contents file before the README, and the file's surname on the start page.
    refused("web: another first name", github([project("x/gardens")], {"x": "Bob Strider"}, {"x/gardens": {"README.md": readme()}}))
    refused("web: a copy", github([project("ann/gardens", fork=True)], {"ann": "Ann Strider"}, {"ann/gardens": {"README.md": readme()}}))
    home = loaded(github([project("ann/g")], {"ann": "A. Strider"},
                         {"ann/g": {"README.md": f"# {BOOK}\n", "summary.md": numbered()}}))
    code, out = ask(home)
    check("web: a contents file, surname from the account", code == 0 and "summary.md" in out, out)

    org = f"# {BOOK}\n\nThis repository contains the source of the book by Ann Strider.\n\n"
    home = loaded(github([project("press/g", "Organization")], {}, {"press/g": {"README.md": org + numbered()}}))
    code, out = ask(home)
    check("web: an organisation that says it is the source", code == 0 and "Small Seeds" in out, out)
    refused("web: an organisation that does not say so",
            github([project("press/g", "Organization")], {}, {"press/g": {"README.md": readme()}}))

    # The shapes of the five traps. All text is made up.
    refused("trap: a translation by an organisation", github(
        [project("club/gardens-pt", "Organization", "Tradução do livro Deep Gardens de Ann Strider")], {},
        {"club/gardens-pt": {"README.md": f"# {BOOK}\n\nTradução em Português do livro {BOOK} de Ann Strider.\n\n" + numbered()}}))
    refused("trap: a translation in another script", github(
        [project("li/Gardens-CN", description="中文翻译")], {"li": "Li Wei"},
        {"li/Gardens-CN": {"README.md": f"# {BOOK} CN(ZH)\n\nAnn Strider, 中文翻译\n\n" + numbered(["第一章 种子", "第二章 土壤", "第三章 根系", "第四章 绿叶", "第五章 果实"])}}))
    refused("trap: a translation with the writer's site", github(
        [project("yu/gardens-in-japanese", homepage="")], {"yu": "Yu Sato"},
        {"yu/gardens-in-japanese": {"README.md": f"# {BOOK}\n\n\"{BOOK}\"の日本語翻訳 https://x.example/~strider\n\n" + numbered()}}))
    refused("trap: notes that credit the writer", github(
        [project("sam/gardens-summary")], {"sam": "Sam Rod"},
        {"sam/gardens-summary": {"README.md": f"# Summary of {BOOK}\n\nBy Ann Strider. All credit to her and the press.\n\n" + numbered()}}))
    refused("trap: study notes", github(
        [project("lib/gardens_2nd", description="Note for Ann Strider's book Deep Gardens")], {"lib": "Lib In"},
        {"lib/gardens_2nd": {"README.md": readme()}}))
    refused("trap: the writer's next book that cites this one", github(
        [project("ann/fields")], {"ann": "Ann Strider"},
        {"ann/fields": {"README.md": f"# Wild Fields\n\nThe sequel to my book {BOOK}. Ann Strider\n\n" + numbered()}}))
    refused("web: two places with different lists", github(
        [project("ann/one"), project("ann/two")], {"ann": "Ann Strider"},
        {"ann/one": {"README.md": readme()}, "ann/two": {"README.md": readme(names=NAMES[:4] + ["Sweet Jam"])}}))
    home = loaded(github(
        [project("ann/one"), project("ann/two")], {"ann": "Ann Strider"},
        {"ann/one": {"README.md": readme(f"# {BOOK}, 2nd edition\n\nAnn Strider\n", NAMES[:4] + ["Old Jam"])},
         "ann/two": {"README.md": readme(f"# {BOOK}, 3rd edition\n\nAnn Strider\n")}}))
    code, out = ask(home)
    check("web: the higher edition wins and the other is named", code == 0 and "Ripe Fruit" in out and "Old Jam" not in out and "ann/one" in out, out)

    refused("web: numbered steps under another heading", github([project("ann/g")], {"ann": "Ann Strider"},
            {"ann/g": {"README.md": f"# {BOOK}\n\nAnn Strider\n\n## Setup\n\n" + numbered().replace("## Contents\n\n", "")}}))
    refused("web: lines that only point to chapters", github([project("ann/g")], {"ann": "Ann Strider"},
            {"ann/g": {"README.md": readme(names=[f"References for Chapter {i} Small Seeds" for i in range(1, 6)])}}))

    # The user search finds the writer when no question does.
    routes = github([], {"ann": "Ann Strider"}, {"ann/deep-gardens-code": {"README.md": readme()}}, found_by_name=["ann"])
    routes[API + "/users/ann/repos?per_page=100"] = as_json([project("ann/deep-gardens-code", description="Code of my gardens book")])
    home = loaded(routes)
    code, out = ask(home)
    check("web: found through the writer's account", code == 0 and "Small Seeds" in out, out + str([e["path"][:60] for e in LOG]))

    # The home page that the project names, and one contents page it links.
    home_html = f"<h1>{BOOK}</h1><p>by Ann Strider</p><a href=contents.html>Contents</a>"  # no list here
    list_html = "<ol>" + "".join(f"<li><a href={i}.html>{n}</a>" for i, n in enumerate(NAMES, 1)) + "</ol>"
    home = loaded(github([project("ann/site", homepage="https://gardens.example.org/")], {"ann": "Ann Strider"},
                         {"ann/site": {"README.md": f"# {BOOK}\n"}},
                         extra={"/gardens.example.org/": page(home_html, kind="text/html"),
                                "/gardens.example.org/contents.html": page(list_html, kind="text/html")}))
    code, out = ask(home)
    check("web: the list on the writer's site", code == 0 and "Small Seeds" in out and "contents.html" in out, out + str([e["path"][:60] for e in LOG]))

    # The catalogue has only a record with another title: the writer's page is searched too.
    record.update({"title": "Deep Gardens: Ponds and Pots", "writer": "Ann Strider"})
    near = github([project("ann/gardens")], {"ann": "Ann Strider"},
                  {"ann/gardens": {"README.md": readme("# Deep Gardens: Ponds and Stone Pots\n\nby Ann Strider\n")}})
    home = loaded(near)
    code, out = ask(home, title="Deep Gardens: Ponds and Stone Pots")
    check("web: another title in the catalogue, the writer's page wins", code == 0 and "raw.githubusercontent.com" in out, out)
    home = loaded(github([], {"ann": "Ann Strider"}, {}))
    code, out = ask(home, title="Deep Gardens: Ponds and Stone Pots")
    check("web: another title in the catalogue, no page: the catalogue answers", code == 0 and "record OL1M" in out and LOG, out)
    home = loaded(near)
    code, out = ask(home, "--offline", title="Deep Gardens: Ponds and Stone Pots")
    check("web: another title, --offline sends nothing", code == 0 and "record OL1M" in out and not LOG, out)
    record.update({"title": "Another book", "writer": "Bob Moss"})

    # A book of OpenStax.
    tree = {"title": BOOK, "contents": [{"title": f"{i} {n}", "toc_type": "chapter"} for i, n in enumerate(NAMES, 1)]}
    stax = (f"<meta name=\"citation_book_title\" content=\"{BOOK}\"><meta name=\"citation_author\" content=\"Ann Strider\">\n"
            "<script>x = {\"tree\":" + json.dumps(tree) + "}</script>\n")
    routes = github([], {}, {}, extra={
        "/openstax.org/rex/sitemaps/index.xml": page("<loc>https://openstax.org/rex/sitemaps/deep-gardens.xml</loc>", kind="application/xml"),
        "/openstax.org/books/deep-gardens/pages/1-introduction": page(stax, kind="text/html")})
    home = loaded(routes)
    code, out = ask(home, "--json")
    answer = json.loads(out) if code == 0 else {}
    check("web: a book of OpenStax, not for AI", answer.get("for_ai") is False and len(answer.get("lines", [])) == 5, out)

    # GitHub says that the limit of the hour is used.
    limited = {API + "/search/repositories": page("{}", 403, "application/json",
               [("x-ratelimit-remaining", "0"), ("x-ratelimit-reset", str(int(time.time()) + 900))])}
    home = loaded(limited)
    code, out = ask(home)
    code2, out2 = ask(home, title="Other Gardens")
    check("web: a used limit closes GitHub until its time", code == 1 and code2 == 1 and len([e for e in LOG if "search" in e["path"]]) == 1, out2)

    # Closed doors.
    home = reset({})
    code, out = run(home, "read", "https://blog.bytebytego.com/p/x")
    check("read: a closed door is not opened", code == 1 and not LOG and "Crawls" in out, out)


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

    # ONLY=web runs only the tests of the web search.
    if os.environ.get("ONLY") == "web":
        web_search_tests(shipped, run, reset)
        return finish(server)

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

    web_search_tests(shipped, run, reset)
    return finish(server)


def finish(server):
    server.shutdown()
    for folder in folders:
        shutil.rmtree(folder, ignore_errors=True)
    print(f"{len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
