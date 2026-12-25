#!/bin/sh
# ждёт, пока сайт начнёт отдавать версию $1 (GitHub Pages собирается 1–3 минуты и держит кэш до 10 минут)
git -C "$(dirname "$0")/.." remote get-url origin | grep -q 'github\.com' || exit 0
S=https://taghiyevalimt-png.github.io/M-rk-z-Horror
n=0
while [ $n -lt 12 ]; do
  if [ "$(curl -fsm 15 "$S/version.txt" | tr -d '[:space:]')" = "$1" ] && curl -fsm 30 "$S/" | grep -q "const VER='$1'"; then echo "на сайте версия $1"; exit 0; fi
  n=$((n+1)); sleep 15
done
echo "Выложено, но сайт пока отдаёт старую версию (кэш до 10 минут). Проверить ещё раз: sh tools/live.sh $1. Если не появится, смотрите Actions → pages build and deployment"
