# Changelog

Each work session that changes the tool gets its own version, its own tag and its own entry here. Before 1.0, any version can break things.

## 0.5.0 (2027-01-01)

More kinds of wrong lists are refused. Load the pack again after this update.

- A set of books, shown as one list of chapters, is now refused: numbered volumes of a writer's whole work, alphabet ranges of a reference work, Japanese and Arabic volume numbers, and lists where one line covers two volumes.
- A numbered list is refused when the catalogue has about as many pages as lines. That number is then the count of volumes.
- Lists of music pieces and lists of the parts of a teaching kit are refused.
- A writer's name after "by", a line of writers ending in "et al." and a lone "The" or "A" are no longer shown.
- "Capítulo 2", "Chapitre II" and the like are shown as the number of the next chapter, not as a chapter of their own.
- About 2,900 lists are refused that 0.4.0 accepted. Of 60 of them, up to 5 were good lists.
- Quality check: 12 of 200 new random lists are wrong, and 2 more are doubtful. Version 0.4.0 had 10 wrong in another 200, so this check shows no gain. The kinds that are left are rare, or look the same as good lists.

## 0.4.0 (2026-12-31)

Fewer odd chapter lists. Load the pack again after this update.

- Writers' names that stand on their own lines between the chapters are saved and not shown. When the tool is not sure, the list is refused.
- A songbook with song names in place of chapters is refused.
- More lines count as volume lines: reels, discs, tapes, and Korean and Chinese volume numbers.
- A catalogue code such as "880-04" and a line that says only "vol. I" are not shown.
- Quality check, stricter than before: names of people alone, volumes, songs, maps and torn lines now count as errors. The lists were drawn from those with 5 to 60 chapters. Before this version 26 of 200 random lists were wrong. Now 10 of 200 other lists are wrong, and 3 more are doubtful.

## 0.3.0 (2026-12-30)

- `chapters` with `--by` looks for the writer's own page when the catalogue has no list: GitHub's search, the home page of the project, and OpenStax. `--offline` turns it off. The title and writer then go to GitHub.
- A reader for numbered lists in HTML pages. Lists of sections are not taken for chapters, and a cut list gives no answer.
- A link mark after a name is taken off, and a `catalogue.db` that is a symbolic link is read.
- Substack pages are not opened.
- New command: `tomeseek read <address>` opens one page (Markdown or a Jupyter notebook) and prints its numbered chapter names, each with its line.
- It asks `robots.txt` first, keeps a gap between requests to a host, leaves a host that refuses, and saves pages in `pages.db`.
- It opens only public https addresses. It needs `curl`.
- Quality check of the web search: 40 technical books that the tool had not seen, in two rounds. Round one gave 5 lists from the web, and 2 were wrong. After the fix, round two gave 7 lists from the web, all right, and 13 times "Not found".

## 0.2.0 (2026-12-28)

- Fewer odd lists. The list rule refuses more kinds of volume sets.
- Title search copes with hyphens and with the short form of a long title.
- An answer says when the subtitle, the edition or the year differs from the question.
- New command: `tomeseek export <file>` writes one row for each book to a SQLite file.
- Quality check: 9 of 200 random lists were not real contents. The limit is 10.
- Load the catalogue pack again after this update.

## 0.1.0 (2026-12-26)

- First version: `load`, `chapters`, `sample` and `time`, on an offline copy of the Open Library catalogue.
- Quality check failed: 13 of 200 random lists were not real contents. The limit is 10. Version 0.2.0 fixes this.
