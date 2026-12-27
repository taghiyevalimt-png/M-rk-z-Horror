#!/bin/sh
# sh publish.sh "что изменилось": собирает серии, проверяет игру, ставит новую версию и выкладывает. APK при этом не меняется.
# Если проверка нашла ошибку, ничего не публикуется. После любой остановки исправьте причину и запустите ту же команду ещё раз.
# Плохую версию снять с сайта: sh rollback.sh
set -e
: "${1:?напишите, что изменилось}"
cd "$(dirname "$0")"
DONE=''; P=''
trap 'c=$?; [ -z "$P" ] || rm -f "$P"; [ -n "$DONE" ] || echo "НЕ ВЫЛОЖЕНО (код $c). Исправьте причину выше и запустите publish.sh снова" >&2; exit $c' EXIT
trap 'exit 130' INT TERM HUP
if ! grep -q '[^[:space:]]' .private-words 2>/dev/null; then echo "СТОП: нет файла .private-words, проверить секретные слова нечем"; exit 1; fi
git pull -q --ff-only || { echo "СТОП: git pull не прошёл. Нет связи или на сайте есть версия, которой нет у вас"; exit 1; }
python3 tools/pack.py ${REMOVE:+--remove}
python3 - <<'PY'
import re,subprocess,sys
for c in re.findall(r'<script>(.*?)</script>',open('index.html').read(),re.S):
    r=subprocess.run(['node','--check','-'],input=c,text=True,capture_output=True)
    if r.returncode:sys.exit('ошибка в коде: '+r.stderr[:500])
PY
# версия всегда больше прошлой: телефоны обновляются только вперёд, даже если часы компьютера отстают
V=$(date -u +%Y%m%d%H%M%S)
O=$(git show HEAD:version.txt | tr -cd '0-9'); [ "$V" -gt "${O:-0}" ] || V=$((O+1))
sed -i "s/const VER='[0-9a-z]*'/const VER='$V'/" index.html
grep -q "const VER='$V'" index.html
echo "$V" > version.txt
python3 tools/old.py
python3 tests/release.py
python3 tests/check.py
python3 tests/flow.py
python3 tests/monkey.py
python3 tests/mini.py
python3 tests/empty.py
# только известные папки: посторонний файл не попадёт в открытый репозиторий
git add -u
git add index.html version.txt ep old fonts docs episodes tests/*.py tests/fixture tools/*.py tools/*.js tools/*.sh tools/package.json db/*.sql *.sh
if [ -n "$APK" ]; then git add android; fi
if [ -z "$APK" ] && git diff --cached --name-only | grep -E '^android/|\.apk$'; then git reset -q; echo "СТОП: изменены файлы приложения Android. Если владелец просил, запустите с APK=1"; exit 1; fi
# репозиторий открытый: слова из .private-words (код команды и т. п.) не должны в него попасть, в том числе через коммиты, сделанные руками
P=$(mktemp); grep '[^[:space:]]' .private-words > "$P"
U=$(git rev-parse '@{u}')
if { printf '%s\n' "$1"; git log -p -U0 --text "$U..HEAD" -- . ':!*.apk'; git diff --cached -U0 --text -- . ':!*.apk'; } | LC_ALL=C.UTF-8 grep -av '^-' | LC_ALL=C.UTF-8 grep -qaiE -f "$P"; then git reset -q; echo "СТОП: в файлах или в описании секретные слова, ничего не выложено"; exit 1; fi
if git status --porcelain | grep '^??'; then echo "Эти файлы не добавлены. Нужны они или нет?"; fi
git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "$1"
git push || { echo "СТОП: проверки прошли, но отправить не удалось. Запустите ту же команду ещё раз"; exit 1; }
DONE=1
echo "$V"
sh tools/live.sh "$V"
