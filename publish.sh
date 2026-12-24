#!/bin/sh
# sh publish.sh "что изменилось": ставит новую версию и выкладывает. APK при этом не меняется.
set -e
cd "$(dirname "$0")"
V=$(date -u +%Y%m%d%H%M%S)
sed -i "s/const VER='[0-9a-z]*'/const VER='$V'/" index.html
grep -q "const VER='$V'" index.html
echo "$V" > version.txt
git add -A && git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "$1" && git push
echo "$V"
