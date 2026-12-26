#!/usr/bin/env python3
"""Makes the catalogue pack from the public Open Library copy on Hugging Face.

    python recipe.py --work <folder> --out <folder>

Each step keeps its result in the work folder and is not done again.
The only package that it needs is duckdb. The download is several GB.
"""
import argparse
import datetime
import gzip
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.request

import duckdb

DATASET = "open-index/open-library"
TREE = "https://huggingface.co/api/datasets/%s/tree/main/data/%s"
FILE = "https://huggingface.co/datasets/%s/resolve/main/%s"
AGENT = "generic-client/1.0"
SOURCE = "openlibrary-file-2026-02"
SOURCE_DATE = "2026-02"
PACK_NAME = "catalogue-2026-02-v1.jsonl.gz"

# A list entry that only says "chapter 3" or "volume 2" is not a name.
NUMBER_WORDS = (
    r"\b(chapter|chap|ch|part|pt|volume|vol|v|book|section|unit|lesson|page|pages|p|pp|"
    r"t|bd|band|tome|teil|tomo|no|disc|cd|[ivxl]+|[0-9]+)\b"
)
# A recording or a film is no book. Three fields of the record itself can say so. Publisher and
# subject fields are not used: a book about rap or a publisher of records is no recording.
# 1: the format of the record ("audio cd", "[sound recording]", "dvd"), when it names no paper form.
AV_FORMAT = (r"(sound ?recording|video ?recording|videocassette|videodisc|phonodisc|phonocassette|filmstrip|"
             r"audio|\bdvd\b|\bvhs\b|compact disc|\blp\b|\bmp3\b|^\W*cd\W*$|^\W*cassette)")
PAPER_FORMAT = r"(paper|hard|soft|spiral|binding|bound)"
# 2: the extent starts with a count of discs or cassettes ("1 audio disc"). "250 p. + 1 disc" is a book.
AV_EXTENT = (r"^\W*([0-9]+|one|two|three)?\s*(audio ?discs?|sound ?discs?|video ?discs?|compact discs?|"
             r"audio ?cassettes?|sound ?cassettes?|video ?cassettes?|videorecording)")
# 3: the title, the subtitle or the edition name carries the library mark for a recording.
AV_TITLE = r"\[\s*(sound|video) ?recording"
NOT_A_BOOK = r"(?i)\b(audio|audiobook|audiocd|cd|mp3|cassette|compact disc|sound recording)\b"


def log(*parts):
    print(time.strftime("%H:%M:%S"), *parts, flush=True)


def urls(work, coll):
    path = os.path.join(work, "tree_%s.json" % coll)
    if not os.path.exists(path):
        req = urllib.request.Request(TREE % (DATASET, coll), headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=60) as res:
            body = res.read()
        with open(path, "wb") as out:
            out.write(body)
    with open(path) as f:
        return [FILE % (DATASET, e["path"]) for e in json.load(f) if e["path"].endswith(".parquet")]


def connect(work):
    ext = os.path.join(work, "duckdb-ext")
    tmp = os.path.join(work, "duckdb-tmp")
    os.makedirs(ext, exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    c = duckdb.connect(config={"extension_directory": ext, "custom_user_agent": AGENT, "threads": 3})
    c.execute("INSTALL httpfs; LOAD httpfs")
    c.execute("SET temp_directory='%s'" % tmp)
    c.execute("SET memory_limit='4GB'")
    c.execute("SET http_retries=4; SET enable_progress_bar=false")
    # The same rule as the key of the tool, near enough to group editions of one book.
    c.execute(r"""create or replace temp macro k_main(t) as
        regexp_replace(trim(regexp_replace(
            replace(replace(replace(lower(strip_accents(
                regexp_replace(coalesce(t,''), '[:(;].*$', ''))), '&', ' and '), '''', ''), '’', ''),
            '[^\p{L}\p{N}]+', ' ', 'g')), '^(the|a|an) ', '')""")
    c.execute(r"""create or replace temp macro surname(n) as
        list_extract(string_split(trim(regexp_replace(lower(strip_accents(
            case when contains(coalesce(n,''), ',') then split_part(n, ',', 1) else coalesce(n,'') end)),
            '[^\p{L}]+', ' ', 'g')), ' '), -1)""")
    return c


def keys_of(column):
    return "from_json(coalesce(nullif(%s,''),'[]'), '[\"VARCHAR\"]')" % column


def per_shard(c, work, coll, folder, select_sql):
    """Runs select_sql over each remote file and keeps one local file for each."""
    out = os.path.join(work, folder)
    os.makedirs(out, exist_ok=True)
    for i, url in enumerate(urls(work, coll)):
        done = os.path.join(out, "%05d.done" % i)
        if os.path.exists(done):
            continue
        t = time.time()
        part = os.path.join(out, "%05d.parquet" % i)
        c.execute("copy (%s) to '%s' (compression zstd)" % (select_sql % ("read_parquet('%s')" % url), part))
        open(done, "w").close()
        log(folder, i, round(time.time() - t, 1), "s")


def step_toc(c, work):
    per_shard(c, work, "editions", "toc", """
        select key,title,subtitle,author_keys,work_keys,isbn_10,isbn_13,languages,publish_date,table_of_contents
        from %s where table_of_contents is not null and trim(table_of_contents) not in ('','[]','null')""")


def step_names(c, work):
    works = os.path.join(work, "works_needed.parquet")
    if not os.path.exists(works):
        c.execute("create or replace temp table need_w as select distinct unnest(%s) k from '%s/toc/*.parquet'"
                  % (keys_of("work_keys"), work))
        c.execute("copy (select key,title,subtitle,author_keys from read_parquet(%r) "
                  "where key in (select k from need_w)) to '%s' (compression zstd)" % (urls(work, "works"), works))
        log("works done")
    authors = os.path.join(work, "authors_needed.parquet")
    if not os.path.exists(authors):
        c.execute("""create or replace temp table need_a as select distinct unnest(%s) k from
            (select author_keys from '%s/toc/*.parquet' union all select author_keys from '%s')"""
                  % (keys_of("author_keys"), work, works))
        c.execute("copy (select key,name,alternate_names,personal_name from read_parquet(%r) "
                  "where key in (select k from need_a)) to '%s' (compression zstd)" % (urls(work, "authors"), authors))
        log("authors done")


def step_siblings(c, work):
    """All editions that can be the same book as a record with a list: for the years and the count."""
    c.execute("create or replace temp table toc_keys as select key k from '%s/toc/*.parquet'" % work)
    c.execute("create or replace temp table toc_works as select distinct unnest(%s) k from '%s/toc/*.parquet'"
              % (keys_of("work_keys"), work))
    c.execute("create or replace temp table toc_titles as select distinct k_main(title) k from '%s/toc/*.parquet' "
              "where k_main(title) <> ''" % work)
    per_shard(c, work, "editions", "sib", """
        select key,title,author_keys,work_keys,publish_date,physical_format,edition_name,number_of_pages
        from %s where key in (select k from toc_keys)
           or json_extract_string(nullif(work_keys,''), '$[0]') in (select k from toc_works)
           or k_main(title) in (select k from toc_titles)""")


def step_formats(c, work):
    """What kind of thing each record with a list is, from the record itself."""
    c.execute("create or replace temp table toc_keys as select key k from '%s/toc/*.parquet'" % work)
    per_shard(c, work, "editions", "fmt", """
        select key,physical_format,pagination,physical_dimensions,publishers,subjects,genres
        from %s where key in (select k from toc_keys)""")


def step_sibling_names(c, work):
    """Writers of sibling editions that the first two name files do not have."""
    extra_w = os.path.join(work, "sib_works.parquet")
    if not os.path.exists(extra_w):
        c.execute("""create or replace temp table need_w as
            select distinct json_extract_string(nullif(work_keys,''), '$[0]') k from '%s/sib/*.parquet'
            where coalesce(author_keys,'') in ('','[]')""" % work)
        c.execute("delete from need_w where k is null or k in (select key from '%s/works_needed.parquet')" % work)
        c.execute("copy (select key,author_keys from read_parquet(%r) where key in (select k from need_w)) "
                  "to '%s' (compression zstd)" % (urls(work, "works"), extra_w))
        log("sibling works done")
    extra_a = os.path.join(work, "sib_authors.parquet")
    if not os.path.exists(extra_a):
        c.execute("""create or replace temp table need_a as select distinct unnest(%s) k from
            (select author_keys from '%s/sib/*.parquet' union all select author_keys from '%s')"""
                  % (keys_of("author_keys"), work, extra_w))
        c.execute("delete from need_a where k in (select key from '%s/authors_needed.parquet')" % work)
        c.execute("copy (select key,name from read_parquet(%r) where key in (select k from need_a)) "
                  "to '%s' (compression zstd)" % (urls(work, "authors"), extra_a))
        log("sibling authors done")


def writers_table(c, work, name, source_sql):
    """name(key, writer, sur): the writers of each edition of source_sql, its own or those of its work."""
    c.execute("""create or replace temp table ek as
        with e as (%s),
        w as (select key, author_keys from '%s/works_needed.parquet'
              union all select key, author_keys from '%s/sib_works.parquet')
        select e.key, case when coalesce(e.author_keys,'') not in ('','[]') then %s else %s end ak
        from e left join w on w.key = json_extract_string(nullif(e.work_keys,''), '$[0]')"""
              % (source_sql, work, work, keys_of("e.author_keys"), keys_of("w.author_keys")))
    c.execute("""create or replace temp table %s as
        select p.key, a.name writer, surname(a.name) sur, p.pos
        from (select key, unnest(ak) a_k, generate_subscripts(ak, 1) pos from ek) p
        join names a on a.key = p.a_k where a.name is not null""" % name)


def step_pack(c, work, out_dir):
    c.execute("""create or replace temp table names as
        select key, any_value(name) as name from
            (select key,name from '%s/authors_needed.parquet' union all select key,name from '%s/sib_authors.parquet')
        group by key""" % (work, work))
    log("good records")
    c.execute(r"""create or replace temp table good as
        with j as (select *, from_json(table_of_contents,
                     '[{"title":"VARCHAR","label":"VARCHAR","pagenum":"VARCHAR"}]') l from '%s/toc/*.parquet'),
        s as (select *, coalesce(len(l),0) n,
          coalesce(len(list_distinct(list_filter(list_transform(l, lambda x:
              regexp_replace(lower(trim(coalesce(x.label,'')||' '||coalesce(x.title,''))), '%s', '', 'g')),
              lambda y: regexp_matches(y, '\p{L}')))), 0) m,
          coalesce(len(list_filter(l, lambda x: regexp_matches(lower(trim(coalesce(x.label,'')||' '||coalesce(x.title,''))),
              '^\W*(v|vol|volume|bd|band|t|tome|pt|kn|teil|tomo|cz|deel|del)\b\.?\s*[0-9ivx]'))), 0) nv
          from j)
        select key, title, subtitle, author_keys, work_keys, isbn_10, isbn_13, languages, publish_date,
               table_of_contents, k_main(title) km, json_extract_string(nullif(work_keys,''), '$[0]') wk
        from s where m >= 5 and nv * 2 < n
        qualify row_number() over (partition by key order by publish_date desc nulls last) = 1
        """ % (work, NUMBER_WORDS))
    log("good", c.execute("select count(*) from good").fetchone()[0])
    remove_recordings(c, work)
    writers_table(c, work, "gw", "select key,author_keys,work_keys from good")

    log("sibling editions")
    c.execute("""create or replace temp table sib as
        select key, any_value(k_main(title)) km,
               any_value(json_extract_string(nullif(work_keys,''), '$[0]')) wk,
               any_value(try_cast(nullif(regexp_extract(publish_date, '(1[5-9]|20)[0-9][0-9]'), '') as int)) yr,
               any_value(edition_name) edition_name, any_value(number_of_pages) pages,
               any_value(author_keys) author_keys, any_value(work_keys) work_keys,
               bool_or(regexp_matches(coalesce(physical_format,'')||' '||coalesce(edition_name,'')||' '||coalesce(title,''), '%s')) audio
        from '%s/sib/*.parquet' group by key""" % (NOT_A_BOOK, work))
    writers_table(c, work, "sw", "select key,author_keys,work_keys from sib")

    log("years")
    c.execute("""create or replace temp table pairs as
        select g.key, s.key sk, s.yr from good g join sib s on s.wk = g.wk where g.wk is not null and not s.audio
        union
        select g.key, s.key sk, s.yr
        from (select distinct g.key, g.km, w.sur from good g join gw w on w.key = g.key where g.km <> '') g
        join (select distinct s.key, s.km, w.sur, s.yr from sib s join sw w on w.key = s.key where not s.audio) s
          on s.km = g.km and s.sur = g.sur""")
    c.execute("""create or replace temp table years as
        select key, count(distinct sk) as editions, list_sort(list_distinct(list(yr) filter (where yr is not null))) as years
        from pairs group by key""")

    log("rank")
    c.execute("""create or replace temp table ranked as
        select g.key, g.wk, g.title, g.subtitle, w.writer,
          try_cast(nullif(regexp_extract(g.publish_date, '(1[5-9]|20)[0-9][0-9]'), '') as int) as yr,
          s.edition_name, json_extract_string(nullif(g.languages,''), '$[0]') as lang, s.pages,
          list_concat(%s, %s) as isbn, coalesce(y.years, []) as years, coalesce(y.editions, 1) as editions,
          g.table_of_contents as toc
        from good g
        left join (select key, string_agg(writer, '; ' order by pos) as writer from gw group by key) w on w.key = g.key
        left join sib s on s.key = g.key
        left join years y on y.key = g.key
        """ % (keys_of("g.isbn_13"), keys_of("g.isbn_10")))
    cur = c.execute("""select key, wk, title, subtitle, writer, yr, edition_name, lang, pages, isbn, years, editions, toc
        from ranked order by case when lang = 'eng' then 0 when lang is null then 1 else 2 end,
          case when len(isbn) > 0 then 0 else 1 end, editions desc, yr desc nulls last, key""")

    log("write")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, PACK_NAME)
    lines = 0
    with open(path + ".new", "wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", compresslevel=6, mtime=0) as gz:
        text = io.TextIOWrapper(gz, encoding="utf-8", newline="\n")
        while True:
            rows = cur.fetchmany(5000)
            if not rows:
                break
            for r in rows:
                text.write(json.dumps(record(r), ensure_ascii=False, separators=(",", ":")) + "\n")
                lines += 1
        text.flush()
        text.detach()
    os.replace(path + ".new", path)
    write_manifest(path, lines)
    log("pack", lines, "lines")


def remove_recordings(c, work):
    """Takes recordings and films out of the records. Keeps what it removed for a check by hand."""
    c.execute("""create or replace temp table kind as
        select key,
          bool_or(regexp_matches(lower(coalesce(physical_format,'')), '%s')
                  and not regexp_matches(lower(coalesce(physical_format,'')), '%s')) as by_format,
          bool_or(regexp_matches(lower(coalesce(pagination,'')), '%s')) as by_extent,
          any_value(physical_format) as physical_format, any_value(pagination) as pagination
        from '%s/fmt/*.parquet' group by key""" % (AV_FORMAT, PAPER_FORMAT, AV_EXTENT, work))
    c.execute("""create or replace temp table removed as
        select g.key, g.title, g.table_of_contents as toc, k.physical_format, k.pagination,
          coalesce(k.by_format, false) as by_format, coalesce(k.by_extent, false) as by_extent,
          regexp_matches(lower(coalesce(g.title,'')||' '||coalesce(g.subtitle,'')), '%s') as by_title
        from good g left join kind k on k.key = g.key""" % AV_TITLE)
    c.execute("delete from removed where not (by_format or by_extent or by_title)")
    for signal in ("by_format", "by_extent", "by_title"):
        log("recordings", signal, c.execute("select count(*) from removed where %s" % signal).fetchone()[0])
    log("recordings removed", c.execute("select count(*) from removed").fetchone()[0])
    c.execute("copy removed to '%s/removed_recordings.parquet' (compression zstd)" % work)
    c.execute("delete from good where key in (select key from removed)")


def clean(value):
    """A text field with no control characters and no broken code points."""
    if value is None:
        return ""
    text = str(value).encode("utf-8", "replace").decode("utf-8")
    return re.sub(r"[\x00-\x1f\x7f]+", " ", text).strip()


def record(row):
    key, wk, title, subtitle, writer, yr, edition, lang, pages, isbn, years, editions, toc = row
    entries = []
    try:
        items = json.loads(toc)
    except ValueError:
        items = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict):
            level = item.get("level")
            entries.append({"label": clean(item.get("label")), "title": clean(item.get("title")),
                            "level": level if isinstance(level, int) and 0 <= level < 100 else 0})
        elif isinstance(item, str):
            entries.append({"label": "", "title": clean(item), "level": 0})
    return {"key": clean(key), "work": clean(wk), "title": clean(title), "subtitle": clean(subtitle),
            "writer": clean(writer), "year": yr or 0, "edition": clean(edition), "lang": clean(lang),
            "pages": pages if pages and pages > 0 else 0, "isbn": [clean(i) for i in isbn or [] if i],
            "years": years or [], "editions": editions, "toc": entries}


def write_manifest(path, lines):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    manifest = {"source": SOURCE, "date": SOURCE_DATE, "pack": os.path.basename(path), "lines": lines,
                "sha256": digest.hexdigest(), "made_on": datetime.date.today().isoformat()}
    with open(os.path.join(os.path.dirname(path), "manifest.json"), "w") as out:
        json.dump(manifest, out, indent=1)
        out.write("\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True, help="folder for the downloads")
    ap.add_argument("--out", required=True, help="folder for the pack")
    ap.add_argument("--steps", default="toc,names,siblings,sibnames,formats,pack")
    args = ap.parse_args()
    work = os.path.abspath(args.work)
    if "'" in work + args.out:
        sys.exit("The folder names must not contain a quote mark.")
    os.makedirs(work, exist_ok=True)
    c = connect(work)
    steps = {"toc": step_toc, "names": step_names, "siblings": step_siblings, "sibnames": step_sibling_names, "formats": step_formats}
    for name in args.steps.split(","):
        log("step", name)
        if name == "pack":
            step_pack(c, work, os.path.abspath(args.out))
        else:
            steps[name](c, work)
    log("DONE")


if __name__ == "__main__":
    main()
