# Rules

This page describes what the code does. The code in `core/`, `store/` and `app/` is the reference.

## The key rule

A key is the form of a text that the tool compares. Two texts match when their keys are equal.

1. Small letters only.
2. Letters with accents become plain letters, by a fixed table for Latin letters. For example, "é" becomes "e" and "ß" becomes "ss".
3. "&" becomes "and".
4. Apostrophes are removed with no space.
5. All other signs become one space. Letters and digits of other scripts are kept.
6. A first "the", "a" or "an" is removed. The text must have more than one word.

Two keys are kept for each record:

- `k_full`: the key of the title and the subtitle.
- `k_main`: the key of the title before the first `:`, `(` or `;`.

## The list rule

The list rule decides if a catalogue entry is a list of chapters. The tool applies it to each record when the catalogue is loaded.

1. Join the label and the title of each entry. Remove spaces and dots at the end. Remove a page number at the end only after three or more dots or spaces. Remove a last `--`.
2. Split an entry at `--` when it holds more than one name. A part that is only the name of a writer of the record is removed. When the title of an entry is a writer of the record and the label has words, the label is the name.
3. A line that has only a number is the label of the next line.
4. Give each line a mark:
   - `p` (part): the line starts with "Part", "Section", "Book" or "Volume", then a number. Only when the list also has chapter lines.
   - `x` (front or back matter): the line is a word such as "Preface", "Index", "Bibliography" or "Glossary", or "Appendix" with a letter or number. These lines are saved but not shown and not counted.
   - `c` (chapter): every other line.
5. The list is accepted only when all these are true:
   - It has 5 to 200 chapter lines, and at least 5 different names.
   - At least 4 of every 5 chapter names have two letters in a row.
   - Fewer than half of the lines are volume lines. A volume line starts with a number in brackets ("[2]"), or with "Bd", "Vol" or "Tomo" (also after numbers, such as "1.-2. Bd."), or with a word such as "Volume" or "Band" and then a number.
   - The pages of the book, divided by the number of chapter lines, are 90 or less. When the page count is not known, this check is skipped.
   - Less than half of the chapter names are the names of the record's writers.
   - The volumes of collected works are refused: half or more of the lines have the form "title / name", and half or more of these titles have only general words such as "essays", "studies" or "selected works" (the list is in `core/list.blood`).
   - At least half of the chapter names are different from each other.
   Before these checks: a list is refused when half or more of its entries have a label with words and a title that is only a number (a page number).
6. A list that is not accepted goes to the `refused` table with its reason. The load counts each reason.

### Refusal reasons

These are the reason texts that the load writes, word for word:

| Reason | When |
|---|---|
| `too many chapter lines` | More than 2,000 entries, or more than 200 chapter lines. |
| `page numbers in place of names` | Half or more of the entries have a page number as the title and words in the label. |
| `volume numbers in place of chapters` | Half or more of the lines, not counting front and back matter, are volume lines. |
| `too few chapter lines` | Fewer than 5 chapter lines. |
| `fewer than 5 different names` | Fewer than 5 different chapter names. |
| `lines without words` | Fewer than 4 of 5 chapter names have two letters in a row. |
| `writer names in place of names` | Half or more of the chapter names are the names of the record's writers. |
| `volumes of collected works in place of chapters` | Lines of the form "title / name" whose titles say only the kind of writing, such as "Essays". |
| `most names are repeats` | Less than half of the chapter names are different. |
| `too many pages for each name` | The pages of the book are more than 90 times the number of chapter lines. |

When a look-up finds only refused records for a title, the answer is: "The catalogue has a list for this edition, but it is not a list of chapters."

## Which record fits

A look-up asks for a title, and optionally a writer. Each record gets one of three levels.

| Level | Rule | Shown as |
|---|---|---|
| Same | The full keys match, or the main keys match and a writer was typed. The numbers in the titles are equal, and the writer fits. | The list. |
| Near | The writer fits, and 8 of 10 typed words stand in the main title. The main title has at most twice as many words as the typed title. The numbers are equal. | The list, with the title of the record in a note. |
| No | Any other record. | Nothing. |

Other rules:

- The writer fits when one typed surname is a word of the writer field of the record.
- When the record names no writer, only an equal `k_full` counts as the same title. The answer says that the record names no writer.
- A record about another book is never used when the typed title does not have its word. The words are: summary, workbook, study guide, exam prep, analysis, solutions, exercises, answer key, teacher, teachers, audio, cd.
- Each look-up reads a limited number of rows: at most 200 by title key, at most 200 near titles, at most 2,000 rows for each surname, and at most 5 surnames. No query reads the whole catalogue.

## Which edition

When more than one record fits, the tool picks one in this order:

1. A record of the same title before a near title.
2. An English record (language code `eng`).
3. The newest year.
4. A record with marked parts or numbers in its list.
5. The lowest record number.

## The choice without a writer

When no writer is typed and the matching records are about more than one book, the tool does not pick one. It shows up to 10 books, with their writers and years, and exits with code 4. The person then types the writer, or uses `--isbn`.

Records are one book when they share a work, or when they share a surname and the same main key.

## Load safety

The load turns a pack file into `catalogue.db` in the data folder. It is built so that an old catalogue stays usable until the new one is ready.

1. The pack must match its manifest. The tool checks the SHA-256 hash before the load, and again after it reads the pack. The line count must match the manifest. More than 1 broken line in 100 stops the load.
2. A lock file, `load.lock`, is taken with an exclusive, non-blocking lock. A second load stops with "Another load is in progress." The operating system frees the lock when the process ends, also after a kill. No plain lock file is used.
3. The new data goes to `catalogue.new.db`. An old file of that name is removed first. Rows are committed every 10,000 lines.
4. The indexes are made after the rows. The tool then runs SQLite's `PRAGMA integrity_check`. The result must be `ok`.
5. Only then the new file is renamed over `catalogue.db`. A look-up that runs during the load reads the old file. When a look-up finds that the file was renamed under it, it tries again, up to 3 times.

When a load fails, the tool removes `catalogue.new.db`, prints the reason, and says that the catalogue did not change.
