# tomeseek

tomeseek gives the chapter names of a book. It reads a free book catalogue that is stored on your own computer, so it works offline. It never makes up a name. If the catalogue has no list for a book, the answer is "Not found".

tomeseek is pre-alpha. Expect changes that break things. What changed in each version is in [CHANGELOG.md](CHANGELOG.md).

## Example

```
$ tomeseek chapters "Advanced Marathoning" --by "Pete Pfitzinger"

Advanced marathoning. Pete Pfitzinger. 2009, 2nd ed.

  Elements of training
  Nutrition and hydration
  Balancing training and recovery
  Supplementary training
  Tapering for peak marathon performance
  Race-day strategy
  Following the schedules
  Marathon training on up to 55 miles (90 km) per week
  Marathon training on 55 to 70 miles (85 to 110 km) per week
  Marathon training on 70-85miles (110-135 km) per week
  More than 85 miles per week
  Multiple marathoning

12 names. The record does not number them.
From:  Open Library record OL22560458M, catalogue file of February 2026
       https://openlibrary.org/books/OL22560458M
Seen:  in the file. The web page was not opened.
Note:  the catalogue also names editions of 2019 and 2025. This list is not from them.
```

The names are copied from the catalogue record as they stand. The tool does not repair a name. In this example, "70-85miles" is a fault of the record.

## What it does not do

- Most books give "Not found". This is the normal answer. The catalogue has no list for many books, and the tool refuses any record that does not pass its list rule.
- The first version opens no network connection. It reads only the local catalogue file.
- It does not read web pages yet.
- A found list is not a promise that the list matches the printed book. See the next section.

## What "stands on a line" means

The catalogue stores each list as lines of text. The tool cuts each chapter name out of its line. It can remove a number, spaces and dots at the ends of the name. It never changes a letter.

Before it prints a list, the tool checks that each name stands on its own line. If one name does not, the tool prints an error and no list.

This check does not prove that the list is the same as the list in the printed book. It only proves that the names come from the saved line.

Details are in [docs/rules.md](docs/rules.md).

## Install

Build the tool with the Blood compiler. The version is pinned. Follow [docs/toolchain.md](docs/toolchain.md).

## Make the catalogue pack (optional, needs Python)

The pack is built from a public copy of the Open Library catalogue. The build needs Python 3 and the `duckdb` package. The download is several GB.

```
python3 pack/recipe.py --work <folder> --out <folder>
```

`--work` keeps the downloads. `--out` gets the pack and its `manifest.json`. Each step keeps its result. A second run skips the steps that are done.

The source is described in [docs/sources.md](docs/sources.md).

## Load the catalogue

```
tomeseek load <folder>/catalogue-2026-02-v1.jsonl.gz
```

The manifest must sit beside the pack, as `manifest.json` in the same folder. The load checks the file against the manifest before it changes anything. The rules for a safe load are in [docs/rules.md](docs/rules.md).

A catalogue loaded by an earlier version has not the new columns. Load the pack again after you update tomeseek.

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

## Exit codes

| Code | Meaning |
|---|---|
| 0 | A list was shown, a load finished, a sample was written, or the timing ran. |
| 1 | Not found. |
| 2 | Wrong use. An option is unknown, or a value is missing. |
| 3 | The catalogue is missing or damaged, a load failed, or a file could not be written. |
| 4 | More than one book has this title. Add `--by "<writer>"`, or use `--isbn`. |

## Data folder

tomeseek keeps its files in `~/.tomeseek`. Set the `TOMESEEK_HOME` variable to use another folder. The main file is `catalogue.db`. A load also uses `catalogue.new.db` and `load.lock` for a short time. An export uses `export.lock` for a short time, and writes a temporary file beside the export file.

## Warning

Blood, the language that tomeseek is written in, is pre-alpha. Its compiler and standard library change often. Do not rely on tomeseek for anything important yet.

## Licence

- The code is under the Apache License 2.0. See [LICENSE](LICENSE).
- Blood and its `bsqlite` package are under the MIT License. See [THIRD-PARTY.md](THIRD-PARTY.md).
- The catalogue data is from Open Library, under CC0 1.0. Only a sample of 200 records is in this repository. See [docs/sources.md](docs/sources.md).
