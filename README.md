# tomeseek

[![ci](https://github.com/regahr/tomeseek/actions/workflows/ci.yml/badge.svg)](https://github.com/regahr/tomeseek/actions/workflows/ci.yml)
[![licence](https://img.shields.io/badge/licence-Apache--2.0-blue)](LICENSE)

Give it the title of a book, and it gives you the names of the chapters. If it doesn't have them, it says "Not found". It never makes one up.

![A terminal. tomeseek shows the chapters of The Hungry Brain and of Nonviolent Communication, then says Not found for Designing Data-Intensive Applications.](docs/demo.gif)

It reads a file on your own computer, so there is no server, no API key and no AI inside. It is written in [Blood](https://github.com/anomalyco/blood), a very young language that is still pre-alpha.

## Why I built it

I'm building Halve, a study planner. When someone wants to study a book, the plan has to say which chapter to read on which day. An AI that can't look the book up can make the chapters up, and the plan then sends people to a chapter that doesn't exist.

My first idea was my own search engine for the web. Then it turned out that [Open Library](https://openlibrary.org), a free library catalogue, lets you download all of its data, and some of its books already have their chapters in there. So I built the small thing first: one file, and a careful search on top of it.

All the chapter names come from Open Library. What tomeseek does on top of that:

- It refuses lists that are not chapters, like "Volume 1, Volume 2, Volume 3", page numbers or the names of the writers (it doesn't catch all of them yet).
- It finds the right book when you type the title a bit differently, so "non violent communication" still gives you "Nonviolent communication".
- It tells you when the list is from an older edition and the catalogue knows a newer one.
- When there is no list it says "Not found", and that has its own exit code, so another program can tell it from a real error.

## Try it in a minute

You don't need the big download to try it. Install the Blood compiler first, [docs/toolchain.md](docs/toolchain.md) shows how, then:

```
git clone https://github.com/regahr/tomeseek
cd tomeseek
blood pkg fetch
blood build tomeseek.main -o tomeseek
tools/try.sh
TOMESEEK_HOME=~/.tomeseek-try ./tomeseek chapters "Hedy's folly"
```

`tools/try.sh` loads the 200 real records that are in this repository, in a folder of their own. With so few books, nearly every other title is "Not found". Some that work: "The elements", "Oceans of wine", "Waveform", "The fairy of the snows".

## Get all the books

The full catalogue holds about 600,000 lists. You make it once. It needs Python 3 with the `duckdb` package, and it downloads several GB. What stays in the end is a bit under 1 GB.

```
python3 pack/recipe.py --work <folder> --out <folder>
./tomeseek load <folder>/catalogue-2026-02-v1.jsonl.gz
```

`--work` keeps the downloads. `--out` gets the pack and its `manifest.json`, and the two must stay in the same folder. Each step keeps its result, so a second run skips what is done. The load checks the pack against the manifest before it changes anything.

Did you update tomeseek? Load the pack again. A catalogue from an earlier version doesn't have the new columns.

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

### Use it from your own app

- For one book: `tomeseek chapters "<title>" --json`, and look at the exit code.
- For all books: `tomeseek export books.db` gives you one SQLite file with one row for each book. The columns are in [docs/rules.md](docs/rules.md).

## Exit codes

| Code | Meaning |
|---|---|
| 0 | A list was shown, a load finished, a sample was written, or the timing ran. |
| 1 | Not found. |
| 2 | Wrong use. An option is unknown, or a value is missing. |
| 3 | The catalogue is missing or damaged, a load failed, or a file could not be written. |
| 4 | More than one book has this title. Add `--by "<writer>"`, or use `--isbn`. |

## What it's bad at

- Most books give "Not found". The catalogue has no chapters for them.
- Some lists are wrong. In the check of version 0.2.0, 9 of 200 random lists were not the real contents of the book. That is the thing I want to get down, and [you can help](CONTRIBUTING.md).
- A list can be from another edition than yours. Read the note under the list.
- It doesn't repair anything, so a typing mistake in the record is also in the answer.
- It doesn't read web pages. I checked 15 books that it didn't have, and only 3 had their chapters on an open official page, so I left that out.
- Blood is pre-alpha, and so is tomeseek. Any version can break things, see the [changelog](CHANGELOG.md). Don't build anything important on it yet.

### What "stands on a line" means

The catalogue stores each list as lines of text. The tool cuts each chapter name out of its line. It can remove a number, spaces and dots at the ends of the name. It never changes a letter.

Before it prints a list, the tool checks that each name stands on its own line. If one name does not, the tool prints an error and no list.

This check does not prove that the list is the same as the list in the printed book. It only proves that the names come from the saved line.

Details are in [docs/rules.md](docs/rules.md).

## What's next

1. Halve uses it for real. It doesn't yet.
2. Fewer wrong lists.

## Help me find the wrong lists

Look up a book that you own. If the list is wrong, [send it to me](https://github.com/regahr/tomeseek/issues/new?template=wrong-list.yml). You need no Blood and no code for that, and right now it helps more than anything else. The rest is in [CONTRIBUTING.md](CONTRIBUTING.md).

The code is written with AI agents. I make the decisions.

## Data folder

tomeseek keeps its files in `~/.tomeseek`. Set the `TOMESEEK_HOME` variable to use another folder. The main file is `catalogue.db`. A load also uses `catalogue.new.db` and `load.lock` for a short time. An export uses `export.lock` for a short time, and writes a temporary file beside the export file.

## Licence

- The code is under the Apache License 2.0. See [LICENSE](LICENSE).
- Blood and its `bsqlite` package are under the MIT License. See [THIRD-PARTY.md](THIRD-PARTY.md).
- The catalogue data is from Open Library, under CC0 1.0. Only a sample of 200 records is in this repository. See [docs/sources.md](docs/sources.md).
