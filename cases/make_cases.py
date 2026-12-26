# Makes two made-up "broken lines" test packs. Same bytes on every run:
# gzip with mtime=0 and no file name in the header, fixed JSON key order.
import gzip
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

TOC_NAMES = [
    "Morning song", "River stone", "Quiet harbour", "Paper lantern",
    "Winter orchard", "Glass bridge",
]
BROKEN = "{ this is not a record"


def record(i):
    rec = {
        "key": "/books/OL%dM" % (5000 + i),
        "work": "",
        "title": "Made up book %d" % i,
        "subtitle": "",
        "writer": "Writer Number%d" % i,
        "year": 2000,
        "edition": "",
        "lang": "eng",
        "pages": 0,
        "isbn": [],
        "years": [],
        "editions": 1,
        "toc": [
            {"label": "", "title": TOC_NAMES[(i + k) % len(TOC_NAMES)], "level": 0}
            for k in range(5)
        ],
    }
    return json.dumps(rec, separators=(",", ":"), ensure_ascii=False)


def build(total, broken_positions, name):
    lines = []
    n = 0
    for pos in range(total):
        if pos in broken_positions:
            lines.append(BROKEN)
        else:
            lines.append(record(n))
            n += 1
    assert len(lines) == 200 and n == total - len(broken_positions)
    data = ("\n".join(lines) + "\n").encode("utf-8")
    gz = gzip.compress(data, compresslevel=9, mtime=0)
    gz_path = os.path.join(HERE, name + ".jsonl.gz")
    with open(gz_path, "wb") as f:
        f.write(gz)
    manifest = {
        "source": "made-up-file",
        "date": "2026-02",
        "pack": name + ".jsonl.gz",
        "lines": 200,
        "sha256": hashlib.sha256(gz).hexdigest(),
    }
    with open(os.path.join(HERE, name + ".manifest.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(manifest, indent=2) + "\n")


# One broken line in the middle (position 100), 199 good records.
build(200, {100}, "pack-one-broken")
# Ten broken lines spread out (positions 9, 29, ..., 189), 190 good records.
build(200, {9 + 20 * k for k in range(10)}, "pack-many-broken")
