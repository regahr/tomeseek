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

When the look-up compares two keys, it removes all spaces first. So a hyphen or a space inside a compound does not count: "Self-help" and "Self help" match. The space between two numbers stays, so the numbers "1 2" and "12" do not match.

## The list rule

The list rule decides if a catalogue entry is a list of chapters. The tool applies it to each record when the catalogue is loaded.

1. Join the label and the title of each entry. Remove spaces and dots at the end. Remove a page number at the end only after three or more dots or spaces. Remove a last `--`.
2. Split an entry at `--` when it holds more than one name. A part that is only the name of a writer of the record is removed. When the title of an entry is a writer of the record and the label has words, the label is the name.
3. A line that has only a number is the label of the next line. "Chapter 2", "Capítulo II", "Chapitre", "Capitolo", "Kapitel", "Hoofdstuk", "Rozdział", "Cap", "Module" with a number, and the Arabic "al-faṣl al-..." or "al-bāb al-..." count as such a line.
4. Give each line a mark:
   - `p` (part): the line starts with "Part", "Section", "Book" or "Volume", then a number. Only when the list also has chapter lines.
   - `x` (front or back matter): the line is a word such as "Preface", "Index", "Bibliography" or "Glossary", or "Appendix" with a letter or number. These lines are saved but not shown and not counted.
   - `c` (chapter): every other line.
5. A line that is a catalogue code ("880-04") or says only "vol. I" gets the mark `x`.
6. Names between the chapters (below) are taken out. Then the lines that are never a chapter (below).
7. The list is accepted only when all these are true:
   - It has 5 to 200 chapter lines, and at least 5 different names.
   - At least 4 of every 5 chapter names have two letters in a row.
   - Fewer than half of the lines are volume lines. A volume line is one of these:
     - a number in brackets, with or without a dot: "[2]" or "[2.]";
     - a range of numbers at the start, with a dot after it, where the end is higher than the start: "15-16. ...". A range of years is not one, and "1-1" is not one;
     - "Bd", "Vol" or "Tomo" (also after numbers, such as "1.-2. Bd.");
     - a word such as "Volume", "Band", "Semester", "Semestr", "Helek" or "Ḥeleḳ", and then a number;
     - Japanese "dai 2 satsu", "dai 2 kan" or "dai 2 hen", also a range such as "dai 1-9-kan", and "satsu 2";
     - Arabic "al-juzʼ 2" and "al-mujallad 2" ("juz" and "mujallad" with a number);
     - "Reel", "Disc", "Tape", "Cassette" or "CD", and then a number;
     - Korean "che 1 kwŏn" or "che 1 jip", and Chinese "di 1 juan" or "di 1 ce";
     - a line that starts with "d. ";
     - a year of copyright in brackets, such as "[Cop. 1883.]".
   - The pages of the book, divided by the number of chapter lines, are 90 or less. When the page count is not known, this check is skipped.
   - Less than half of the chapter names are the names of the record's writers.
   - The volumes of collected works are refused: half or more of the lines have the form "title / name", and half or more of these titles have only general words such as "essays", "studies" or "selected works" (the list is in `core/list.blood`).
   - At least half of the chapter names are different from each other.
   Before these checks: a list is refused when half or more of its entries have a label with words and a title that is only a number (a page number).
8. A list that is not accepted goes to the `refused` table with its reason. The load counts each reason.

### Names between the chapters

Some records put the writer of each chapter on the next line.

- A line can be a name when it has no label, no number and no `: ? ! " / = ( )`, it has 2 to 14 words, each word starts with a capital letter or is a word such as "van" or "and", and it has no title word such as "The" or "Of". A line that says "by" and a name counts too.
- The rule starts only when 3 or more lines can be names, they are a quarter to two thirds of the lines, and 8 of 10 of them follow a line that is not a name.
- Only a name that follows a title is taken out. The second of two name lines stays.
- The names are taken out when there is a "by" line, or two sure signs (an initial, "A B and C D", a writer of the record), or names and titles take turns through the list and the titles read as sentences. The lines are saved with the mark `x`.
- Without such proof, the list is refused when at least 4 lines and one line in three can be names and at least half of the other lines have a word with a small letter.

### Lines that are never a chapter

These lines are saved with the mark `x` and not shown:

- "by" and a name on its own line. With a capital "By", only when the list has two such lines, because a title can start with "By".
- A line that ends with "[et al.]" and has no " / " and no ":" (the writers of the line before).
- A line that is only "The" (a torn title). "A" and "An" too, except between single letters.

### Sets, music and kits

"Numbered from 1" below means: 8 of 10 lines or more have a number, and the first three are 1, 2 and 3.

A list is refused when one of these is true:

- It is numbered from 1 and one line covers more than one number, such as "5-6. ...".
- 4 lines or more, and half of the chapter names, are alphabet ranges such as "Abel-Carter", one range follows the other, and together they run over at least 4 letters.
- Half of the names are names of pieces of music ("Pavan", "Galliard in F", "Sonata no. 2 in D minor"). A name of more than 3 words counts only with "major", "minor", "op" or "bwv".
- 2 of 5 names are parts of a teaching kit: "... workbook", "answer key", "blackline", "reteach", "transparencies", "lesson planner", "resource book".
- It is numbered from 1 and the title or subtitle says it is the whole work of a writer, in volumes: words such as "Werke", "oeuvres", "obras", "dela", "zenshū" or 全集. "Works" and "writings" count only alone, before "of", or after "collected", "complete", "selected", "the", "dramatic", "poetical" or "prose". Not when the title says "introduction" or "essential".
- It is numbered from 1 and the book has no more pages than the list has lines, plus 2. The catalogue then has the count of volumes in place of the pages.

### Songbooks

A list is refused when the title or subtitle says "songbook", "song book" or "songster", and nothing shows real chapters. A title with "study", "history", "guide", "teaching", "how", "biography", "story" or "research" is not refused. A numbered line with 4 words or more, or a line that starts with "History", "Teaching", "Chapter" or "Origins", shows real chapters.

### Refusal reasons

These are the reason texts that the load writes, word for word:

| Reason | When |
|---|---|
| `too many chapter lines` | More than 2,000 entries, or more than 200 chapter lines. |
| `page numbers in place of names` | Half or more of the entries have a page number as the title and words in the label. |
| `volume numbers in place of chapters` | Half or more of the lines, not counting front and back matter, are volume lines. Or the list is numbered from 1 and has a range of numbers. |
| `letter ranges of volumes in place of chapters` | See "Sets, music and kits". |
| `tunes in place of chapters` | See "Sets, music and kits". |
| `parts of a teaching kit in place of chapters` | See "Sets, music and kits". |
| `too few pages for each name` | See "Sets, music and kits". |
| `too few chapter lines` | Fewer than 5 chapter lines. |
| `fewer than 5 different names` | Fewer than 5 different chapter names. |
| `lines without words` | Fewer than 4 of 5 chapter names have two letters in a row. |
| `writers' names between the chapters` | Lines that look like names of persons stand between the titles, and the tool is not sure which lines are chapters. |
| `a songbook: song names in place of chapters` | See "Songbooks". |
| `writer names in place of names` | Half or more of the chapter names are the names of the record's writers. |
| `volumes of collected works in place of chapters` | Lines of the form "title / name" whose titles say only the kind of writing, such as "Essays". Or numbered volumes of a writer's whole work. |
| `most names are repeats` | Less than half of the chapter names are different. |
| `too many pages for each name` | The pages of the book are more than 90 times the number of chapter lines. |

When a look-up finds only refused records for a title, the answer is: "The catalogue has a list for this edition, but it is not a list of chapters."

## Which record fits

A look-up asks for a title, and optionally a writer. Each record gets one of three levels.

| Level | Rule | Shown as |
|---|---|---|
| Same | The full keys match, or the main keys match and a writer was typed. The numbers in the titles are equal, and the writer fits. | The list. |
| Near | The writer fits, and either 8 of 10 typed words stand in the main title (the main title has at most twice as many words as the typed title), or the typed title has 3 words or more and is the exact start of the main title. The numbers are equal. | The list, with the title of the record in a note. |
| No | Any other record. | Nothing. |

A typed title of one or two words never matches by the start rule. For those, only the 8 of 10 rule counts.

Other rules:

- The writer fits when one typed surname is a word of the writer field of the record.
- When the record names no writer, only an equal `k_full` counts as the same title. The answer says that the record names no writer.
- A record about another book is never used when the typed title does not have its word. The words are: summary, workbook, study guide, exam prep, analysis, solutions, exercises, answer key, teacher, teachers, audio, cd.
- Each look-up reads a limited number of rows: at most 200 by title key, at most 200 near titles, at most 2,000 rows for each surname, and at most 5 surnames. No query reads the whole catalogue.

## Edition words in a typed title

Before the look-up, the tool takes the edition words out of the typed title. These are "3rd edition", "third ed.", "(2019)" and "2019 edition". A year with no brackets and no edition word stays in the title, as in "1984". The tool keeps the edition and the year that were taken out.

- A record that does not have the typed edition or year gets a note, and `same_title` is false in `--json`.
- When both the typed title and the record have a subtitle (the part after ":") and the two differ, the record gets a note, and `same_title` is false. A subtitle on one side only is not a difference.
- The answer shows the title, subtitle, year and edition of the record.

## Which edition

When more than one record fits, the tool picks one. It counts the differences from the typed title for each record: a near title counts 4, a different subtitle counts 2, and a different edition or year counts 1. The record with the fewest differences wins. When two records are equal, the tool uses this order:

1. An English record (language code `eng`).
2. The newest year.
3. A record with marked parts or numbers in its list.
4. The lowest record number.

## The choice without a writer

When no writer is typed and the matching records are about more than one book, the tool does not pick one. It shows up to 10 books, with their writers and years, and exits with code 4. The person then types the writer, or uses `--isbn`.

Records are one book when they share a work, or when they share a surname and the same main key.

## The export

`tomeseek export <file>` writes one SQLite file for a program. It holds one table, `book`, with these columns: `key`, `k_main`, `writer_words`, `title`, `subtitle`, `writer`, `edition`, `year`, `lang`, `chapters` and `address`. It has an index on `key` and one on `k_main`.

- A row is one book under one title key. A book is what the look-up calls one book (see "The choice without a writer"). The title key is `k_main`, with no spaces. A record with no writer, or a study guide or similar, keeps its full title as the key.
- The edition in the row is the one that the look-up shows for the typed title and writer: English first, then the newest year, then marked parts, then the lowest record number.
- `key` is `k_main`, then "|", then the surnames of the shown record.
- `writer_words` holds the words of every writer of the book's records. One typed surname must be one of them to match.
- `chapters` is a JSON list of `{label, name, mark}`. Front and back matter is not in it.
- The export needs a loaded catalogue. It takes `export.lock` in the data folder, so two exports never run at once.
- It writes a temporary file beside `<file>` and renames it when the check passes. An old file stays until then.
- It replaces only a file that is an export. Any other file of that name is not touched.
- On failure it exits with code 3 and leaves the old file as it was.

## Read one page

`tomeseek read <address>` opens one page and prints its list of chapters. The code is in `core/page.blood`, `core/address.blood`, `core/robots.blood` and `net/`.

### Which addresses

- Only https, with its usual port. An `http` address is read as `https`, thus nothing goes out in plain text.
- The host must be a public name. Numbers in place of a name, `localhost`, names with no dot, `.local`, `.internal` and `.home.arpa` are refused.
- No user name, no space, no control sign, no letter outside ASCII, and no `.` or `..` as a part of the path.
- The tool resolves the name and examines each number. One local, private, link-local or reserved number refuses the host. `curl` gets only the numbers that were examined.
- A redirect is a new address. It passes all these rules again. There are 5 redirects at most.

### A good guest

- The program name is `tomeseek/<version>`. No person and no address of a person goes out.
- `robots.txt` is read before the first page of a host and kept for one day. The longest rule that fits wins, with `*` and `$`. A 404 means no rule. A server error means the host stays closed.
- One request at a time for each host. The gap is the largest of one second, the `Crawl-delay` and 10 seconds for Open Library. A `Crawl-delay` of more than 60 seconds refuses the host.
- 20 requests at most for each command.
- 401 or 403 closes the host for one day. 429 or 503 closes it for the time that the answer asks, or one hour.
- A page stays saved for 30 days and a 404 for 7 days. After that the tool asks if the page changed. `--offline` opens nothing.
- A page of more than 5 MB is not read.

### Which list

- Markdown: each line. A notebook: the lines of its text cells. Code blocks do not count. HTML is not read in this version.
- A numbered line is "Chapter 3: Name" (also "Ch 3", "Ch. 3"), or "3. Name", as plain text, in a list, a heading or the first cell of a table row.
- A list starts at 1 and goes up, with steps of 3 at most. It has 5 lines or more. In a plain numbered list, a new heading ends the list unless the next number follows.
- A list whose numbers go on further down the page is only a part. A list under a numbered heading, or beside another list, each under its own heading, holds sections.
- "Chapter" lines count before plain numbered lists, then the longer list, then the first one. Lists are never mixed.
- The list must pass the list rule of the catalogue.
- A name is a cut of its line. The tool examines that before it prints.
- **Limit:** any ordered list of five or more lines can pass, for example the steps of an install guide. The answer says how the list was read. Check it.

### Signs of the book

With `--title`, `--by` and `--isbn` the answer says on which line the page has each one. They do not hide or change the list. When fewer than two are on the page, a note says so.

## The search for the writer's page

It runs when a title and a writer are typed, `--offline` is not given, and the catalogue has no list, or only a list whose title or subtitle differs from yours. In the second case the catalogue's list is shown when the search gives none. The code is in `core/owner.blood`, `core/finder.blood`, `core/html.blood`, `core/openstax.blood` and `app/find.blood`.

1. Two questions to GitHub's project search: the title and the surname in name, description and README, then the title alone, most stars first. Copies are removed. 6 projects at most are read.
2. A project counts only when all these hold:
   - Its README or description names the title as its own: not a longer title, and not a sentence that only cites it ("sequel", "also", "companion").
   - The account has the writer's surname and first name or initial in its public name. Or it is an organisation whose README says that it is the source or the official code, and it or its title page names the writer.
   - Nothing says that it is somebody else's work: unofficial, a translation, notes or a summary of the book, "all credit to". For an organisation also these words in the name or description.
3. Files, in this order: `SUMMARY.md`, `summary.md`, `ToC.md`, a file with "contents" in its name, `README.md`, `index.ipynb`. Then the home page that the project names, and one contents page that it links, when it names title and surname.
4. A list under a numbered heading, or one of several lists that each start at 1 under its own heading, holds sections and is never the list of chapters. An HTML list is numbered by its places only when it is an `ol`. Numbered headings from 1 with no gap can be the list. A list whose numbers go on further down the page is only a part, and gives no answer.
4a. A list is refused when its lines only point to chapters ("References for Chapter 3"), when it is in another script than the title, or when a plain numbered list has no heading that says contents or chapters.
5. If no project has a list, the writer's account is found with the user search, and its projects whose name or description have words of the title are read.
6. Two places with different lists give no list. A higher edition wins, and the answer names the other one.
7. 20 requests at most for each command, 10 searches a minute for all commands together. When GitHub says that the hour's limit is used, the tool waits for its time.

OpenStax: when its site map names the book, the first page gives the list. Its page forbids use in AI, thus `--json` has `"for_ai": false`.

### Closed doors

`substack.com` and `blog.bytebytego.com` are never opened, also by `read`: their terms forbid programs. The search does not open Manning, shops or social sites.

## Load safety

The load turns a pack file into `catalogue.db` in the data folder. It is built so that an old catalogue stays usable until the new one is ready.

1. The pack must match its manifest. The tool checks the SHA-256 hash before the load, and again after it reads the pack. The line count must match the manifest. More than 1 broken line in 100 stops the load.
2. A lock file, `load.lock`, is taken with an exclusive, non-blocking lock. A second load stops with "Another load is in progress." The operating system frees the lock when the process ends, also after a kill. No plain lock file is used.
3. The new data goes to `catalogue.new.db`. An old file of that name is removed first. Rows are committed every 10,000 lines.
4. The indexes are made after the rows. The tool then runs SQLite's `PRAGMA integrity_check`. The result must be `ok`.
5. Only then the new file is renamed over `catalogue.db`. A look-up that runs during the load reads the old file. When a look-up finds that the file was renamed under it, it tries again, up to 3 times.

When a load fails, the tool removes `catalogue.new.db`, prints the reason, and says that the catalogue did not change.

A catalogue loaded by an earlier version has not the new columns. Load the pack again with the new version before you use it.
