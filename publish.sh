#!/bin/sh
# sh publish.sh "что изменилось": собирает серии, проверяет игру, ставит новую версию и выкладывает. APK при этом не меняется.
# Если проверка нашла ошибку, ничего не публикуется.
set -e
: "${1:?напишите, что изменилось}"
cd "$(dirname "$0")"
git pull -q --ff-only
python3 tools/pack.py
python3 - <<'PY'
import re,subprocess,sys
for c in re.findall(r'<script>(.*?)</script>',open('index.html').read(),re.S):
    r=subprocess.run(['node','--check','-'],input=c,text=True,capture_output=True)
    if r.returncode:sys.exit('ошибка в коде: '+r.stderr[:500])
PY
V=$(date -u +%Y%m%d%H%M%S)
sed -i "s/const VER='[0-9a-z]*'/const VER='$V'/" index.html
grep -q "const VER='$V'" index.html
echo "$V" > version.txt
python3 tests/check.py
python3 tests/flow.py
# только известные папки: посторонний файл не попадёт в открытый репозиторий
git add -u
git add index.html version.txt vo.mp3 ep episodes tests/*.py tools/*.py db/*.sql
# репозиторий открытый: слова из .private-words (код команды и т. п.) не должны в него попасть
if [ -f .private-words ] && git diff --cached -U0 | grep '^+' | grep -nE -f .private-words; then git reset -q; echo "СТОП: в файлах секретные слова, ничего не выложено"; exit 1; fi
if git status --porcelain | grep '^??'; then echo "Эти файлы не добавлены. Нужны они или нет?"; fi
git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "$1"
git push
echo "$V"
