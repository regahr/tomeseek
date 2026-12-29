# Helping with tomeseek

Thank you for looking. There are three ways to help, and the first one needs no code.

## 1. Send me a wrong list

This helps the most. Look up books that you own, and compare the answer with the contents page.

- The answer is not a list of chapters, for example the volumes of a set, a list of pictures or a list of writers.
- The answer is the list of another book.
- One chapter is cut in two, or two are glued together. You can see one in the sample: `chapters "The elements"` cuts chapters 4, 5 and 6 in two.

Then [open a "wrong list" issue](https://github.com/regahr/tomeseek/issues/new?template=wrong-list.yml). Paste the full answer, because it holds the number of the record, and that is what I need to find it.

You don't have a book at hand? `tomeseek sample 20 --seed 5` writes 20 random lists to a file. Any seed works. Read them and send me the odd ones.

"Not found" is not a fault. The catalogue has no chapters for most books.

## 2. Fix the book at Open Library

All the names come from [Open Library](https://openlibrary.org), and anyone can edit it. If the record itself is wrong, or the chapters are missing, the best place to fix it is there. Then every project that uses the data gets it, not only this one. tomeseek sees the change when it moves to a newer copy of the catalogue. The copy of today is from February 2026.

## 3. Send code

For anything bigger than a small fix, open an issue first, so that you don't build something I won't take.

Set up the compiler with [docs/toolchain.md](docs/toolchain.md). Then:

```
blood pkg fetch
blood test
blood build tomeseek.main -o tomeseek
tools/guard.sh
```

When you change `net/` or `read`, also run the test against a local server (Python 3):

```
blood build tomeseek.localtest.main -o tomeseek-localtest
tools/local_server_test.py ./tomeseek tomeseek-localtest
```

`blood test` must pass. `tools/guard.sh` looks for passwords, e-mail addresses and private paths in the files and in the Git history. It also runs on each pull request, on a Mac and on Linux.

Where things are:

| Folder | What is in it |
|---|---|
| `core/` | The rules: what is a list, which record fits, which edition. No files, no database. |
| `store/` | The load, the look-up and the export, on SQLite. |
| `net/` | The gate and the fetch: address rule, `robots.txt`, one request at a time, `curl`. |
| `app/` | The commands and the printed answers. |
| `pack/` | The recipe that makes the catalogue, and 200 real records. |
| `docs/rules.md` | Every rule in words. When you change a rule, change this page too. |

What I look at:

- **It never makes up a name.** A name is copied from the record or it is not shown. I can't take a change that breaks this.
- **A new rule comes with two tests:** a wrong list that it refuses, and a real list that looks like it and still passes. Good lists are easy to lose.
- **Small changes.** They are easier to check, and they keep the tool small.
- No key and no AI inside the tool. Only `net/` opens a connection, and only for `read`.

By sending code you agree that it is under the [Apache License 2.0](LICENSE), like the rest.
