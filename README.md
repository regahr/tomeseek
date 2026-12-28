# tomeseek

[![ci](https://github.com/regahr/tomeseek/actions/workflows/ci.yml/badge.svg)](https://github.com/regahr/tomeseek/actions/workflows/ci.yml)
[![licence](https://img.shields.io/badge/licence-Apache--2.0-blue)](LICENSE)

Give it the title of a book, and it gives you the names of the chapters. If it doesn't have them, it says "Not found". It never makes one up.

![A terminal. tomeseek shows the chapters of The Hungry Brain and of Nonviolent Communication, then says Not found for Designing Data-Intensive Applications.](docs/demo.gif)

- Works offline, from one file on your computer. No server, no API key, no AI inside.
- All names come from [Open Library](https://openlibrary.org), a free library catalogue. Each answer links to its record.
- Refuses lists that are not chapters, such as volumes of a set, page numbers or names of writers. It doesn't catch all of them yet.
- Finds a title that is typed a bit differently: "non violent communication" gives "Nonviolent communication".
- Says so when the list is from an older edition and the catalogue knows a newer one.
- Prints JSON for one book, or exports all books to one SQLite file.

Status: pre-alpha, version 0.2.0. Any version can break things, see the [changelog](CHANGELOG.md). It is written in [Blood](https://github.com/anomalyco/blood), which is pre-alpha too.

## Quick start

Install the Blood compiler, see [docs/toolchain.md](docs/toolchain.md). Then:

```
git clone https://github.com/regahr/tomeseek
cd tomeseek
blood pkg fetch
blood build tomeseek.main -o tomeseek
tools/try.sh
TOMESEEK_HOME=~/.tomeseek-try ./tomeseek chapters "Hedy's folly"
```

`tools/try.sh` loads the 200 sample records of this repository into their own folder, so you can try the tool without the big download. Other titles in the sample: "The elements", "Oceans of wine", "Waveform", "The fairy of the snows".

## Full catalogue

About 600,000 lists. You build it once, with Python 3 and the `duckdb` package. It downloads several GB, and the result is a bit under 1 GB.

```
python3 pack/recipe.py --work <folder> --out <folder>
./tomeseek load <folder>/catalogue-2026-02-v1.jsonl.gz
```

`--work` keeps the downloads. `--out` gets the pack and its `manifest.json`, and the two must stay in the same folder. Each step keeps its result, so a second run skips what is done. The load checks the pack against the manifest before it changes anything.

After an update of tomeseek, load the pack again. A catalogue from an earlier version doesn't have the new columns.

## Commands

| Command | What it does |
|---|---|
| `tomeseek chapters "<title>" [--by "<writer>"]` | Shows the chapter names of one book. |
| `tomeseek chapters --isbn <number>` | Shows the list of one edition, by ISBN-10 or ISBN-13. |
| `tomeseek load <pack>` | Makes the catalogue file from a pack, and prints the counts. |
| `tomeseek sample <n> --seed <number>` | Writes `<n>` random lists (1 to 200) to `sample<n>.txt` in the current folder. A second run with the same `<n>` replaces that file. |
| `tomeseek time --look-ups <n>` | Runs `<n>` look-ups (1 to 200) and prints the times. |
| `tomeseek export <file>` | Writes one SQLite file with one row for each book, for a program. It replaces only an earlier export. Needs a loaded catalogue. The rules are in [docs/rules.md](docs/rules.md). |

Add `--json` to `chapters` to print the answer as JSON for a program.

## Use it from another program

- One book: `tomeseek chapters "<title>" --json`, then read the exit code.
- All books: `tomeseek export books.db`. The columns are in [docs/rules.md](docs/rules.md).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | A list was shown, a load finished, a sample was written, or the timing ran. |
| 1 | Not found. |
| 2 | Wrong use. An option is unknown, or a value is missing. |
| 3 | The catalogue is missing or damaged, a load failed, or a file could not be written. |
| 4 | More than one book has this title. Add `--by "<writer>"`, or use `--isbn`. |

## Limits

- Most books give "Not found", because the catalogue has no chapters for them.
- Some lists are wrong. In the check of version 0.2.0, 9 of 200 random lists were not the real contents of the book.
- A list can be from another edition than yours. The note under the list says which editions the catalogue knows.
- Names are copied as they stand in the record, with their typing mistakes.
- It doesn't read web pages.

Before it prints a list, the tool checks that each name stands in the saved record. This proves that the names come from the record, not that the record matches the printed book. See [docs/rules.md](docs/rules.md).

## Data folder

tomeseek keeps its files in `~/.tomeseek`. Set the `TOMESEEK_HOME` variable to use another folder. The main file is `catalogue.db`. A load also uses `catalogue.new.db` and `load.lock` for a short time. An export uses `export.lock` for a short time, and writes a temporary file beside the export file.

## Contributing

The most useful thing is a wrong list: look up a book that you own, and [report the list](https://github.com/regahr/tomeseek/issues/new?template=wrong-list.yml) if it is wrong. No code needed. For the rest, see [CONTRIBUTING.md](CONTRIBUTING.md).

The code is written with AI agents.

## Licence

- The code is under the Apache License 2.0. See [LICENSE](LICENSE).
- Blood and its `bsqlite` package are under the MIT License. See [THIRD-PARTY.md](THIRD-PARTY.md).
- The catalogue data is from Open Library, under CC0 1.0. Only a sample of 200 records is in this repository. See [docs/sources.md](docs/sources.md).
