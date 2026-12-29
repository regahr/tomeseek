#!/bin/sh
# Run before each push. It searches the files and the full Git history for things that
# must never be published. It prints each finding and ends with 1 if there is one.
# Private words, one for each line, can stand in ~/.tomeseek/private-words.txt.
set -u
cd "$(dirname "$0")/.." || exit 2
words="${TOMESEEK_HOME:-$HOME/.tomeseek}/private-words.txt"
bad=0

# Each pattern is written so that it does not find itself.
patterns='/Users/[A-Za-z]|/home/[a-z][a-z0-9_-]*/|[s]lack\.com/archives|[C]o-Authored-By|[G]enerated with .*(Claude|GPT|Copilot)|[A]KIA[0-9A-Z]{16}|[g]hp_[A-Za-z0-9]{30}|[g]ithub_pat_|[x]ox[abprs]-|[s]k-[A-Za-z0-9]{20}|BEGIN [A-Z ]*[P]RIVATE KEY'
mail='[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'

report() { printf 'guard: %s\n' "$1"; bad=1; }

history=$(git log --all -p --no-color --format='commit %H%nauthor %an <%ae>%ncommitter %cn <%ce>%n%B' 2>/dev/null)
files=$(git ls-files -co --exclude-standard)

for f in $files; do
    case "$f" in
        *.db | *.sqlite | *.parquet | *.html | *.pem | .env*) report "a file of this kind is not permitted: $f" ;;
    esac
    grep -IEn -e "$patterns" -- "$f" | sed "s|^|guard: $f:|" | grep . && bad=1
    grep -IEon -e "$mail" -- "$f" | grep -v 'users\.noreply\.github\.com' | sed "s|^|guard: e-mail address in $f:|" | grep . && bad=1
done
printf '%s\n' "$history" | grep -En -e "$patterns" | sed 's|^|guard: history:|' | grep . && bad=1
printf '%s\n' "$history" | grep -Eo -e "$mail" | grep -v 'users\.noreply\.github\.com' | sort -u | sed 's|^|guard: e-mail address in history: |' | grep . && bad=1

if [ -f "$words" ]; then
    # -F: the words are plain text. -f reads the list from the file, so no word is printed here.
    for f in $files; do grep -IiFl -f "$words" -- "$f" | sed 's|^|guard: a private word in |' | grep . && bad=1; done
    printf '%s\n' "$history" | grep -iqF -f "$words" && report "a private word in the history"
else
    echo "guard: no private word list at $words (only the general patterns were used)"
fi

# Only `net` opens a connection, and `app` carries it to the command. No other package may list .Net.
for f in */package.blood; do
    case "$f" in
        net/package.blood | app/package.blood) ;;
        *) grep -Hn '\.Net' -- "$f" && report "$f lists .Net" ;;
    esac
done

[ "$bad" -eq 0 ] && echo "guard: ok"
exit "$bad"
