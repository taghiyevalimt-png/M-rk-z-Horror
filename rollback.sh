#!/bin/sh
# sh rollback.sh            снять с сайта последнюю версию и вернуть ту, что была перед ней
# sh rollback.sh <коммит>   вернуть указанную версию (список: git log --oneline -- version.txt)
# Возвращается только то, что уже было выложено и проходило проверки, поэтому тесты заново не идут: занимает секунды.
# ep/, база, проверки и Android не трогаются. Номер версии ставится новый, чтобы телефоны обновились.
set -e
cd "$(dirname "$0")"
stop(){ echo "СТОП: $1"; exit 1; }
[ -z "$(git status --porcelain --untracked-files=no)" ] || stop "есть невыложенные изменения. Уберите их: git stash"
git pull -q --ff-only || stop "git pull не прошёл"
BAD=$(git rev-parse HEAD)
[ -n "$1" ] || ! git log -1 --format=%s | grep -q '^Откат к' || stop "последняя версия уже откат, иначе вернулась бы снятая. Укажите коммит: git log --oneline -- version.txt"
C=${1:-$(git log -2 --format=%H -- version.txt | sed -n 2p)}
C=$(git rev-parse -q --verify "$C^{commit}") || stop "нет такого коммита"
[ "$C" != "$BAD" ] || stop "это и есть нынешняя версия"
git show "$C:index.html" | grep -q "const LIST=" || stop "эта версия слишком старая: серии в ней не отдельными файлами"
back(){ git reset -q --hard "$BAD"; }
trap 'c=$?; [ $c = 0 ] || { back; echo "откат не выложен, файлы как были"; }' EXIT
trap 'exit 130' INT TERM HUP
set -- . ':!ep' ':!old' ':!docs' ':!tests' ':!tools' ':!db' ':!android' ':!*.md' ':!*.sh' ':!*.apk' ':!.gitignore' ':!vo.mp3'
git diff --name-only -z --diff-filter=A "$C" HEAD -- "$@" | xargs -0 -r git rm -q --
git checkout -q "$C" -- "$@"
# файлы серий той версии могла убрать tools/clean.py
for f in $(git show "$C:index.html" | grep -o '"js": *"ep/[^"]*"' | grep -o 'ep/[^"]*'); do
  for x in "$f" $(git show "$C:$f" | grep -oE 'ep/[0-9]{3}-[0-9a-f]{8}\.mp[34]'); do [ -f "$x" ] || git checkout -q "$C" -- "$x"; done
done
V=$(date -u +%Y%m%d%H%M%S); O=$(git show "$BAD:version.txt" | tr -cd '0-9'); [ "$V" -gt "${O:-0}" ] || V=$((O+1))
sed -i "s/const VER='[0-9a-z]*'/const VER='$V'/" index.html; echo "$V" > version.txt
python3 tools/old.py
# кроме номера версии и имени копии для старых телефонов, страница обязана совпасть с проверенной
N="s/const VER='[0-9a-z]*'//;s/var OLDJS='[^']*'//"
[ "$(sed "$N" index.html | git hash-object --stdin)" = "$(git show "$C:index.html" | sed "$N" | git hash-object --stdin)" ] || stop "страница не совпала"
grep -q "const VER='$V'" index.html
git add -u; git add index.html version.txt old
git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "Откат к $(git log -1 --format='%h %s' "$C")"
git push || stop "отправить не удалось"
trap - EXIT
echo "$V"
echo "Снятая версия осталась в истории. Вернуть её файлы для исправления: git checkout $BAD -- index.html episodes"
sh tools/live.sh "$V"
