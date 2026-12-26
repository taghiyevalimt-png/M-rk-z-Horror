#!/usr/bin/env python3
"""Убирает из ep/ файлы, которые не нужны ни одной версии игры, выложенной за последние 30 дней.
python3 tools/clean.py            только показать
python3 tools/clean.py --delete   удалить на диске; затем sh publish.sh "Уборка старых файлов"
Срок считается от дня, когда файл ЗАМЕНИЛИ, а не от дня, когда его добавили. Нужна история git за 30 дней."""
import os,re,subprocess,sys,time
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));DAYS=30
def git(*a):
    r=subprocess.run(['git',*a],capture_output=True)
    if r.returncode:sys.exit('СТОП: git '+' '.join(a)+': '+r.stderr.decode()[:200])
    return r.stdout.decode()
if git('status','--porcelain','--','index.html','ep','old','episodes').strip():sys.exit('СТОП: есть невыложенные изменения. Сначала sh publish.sh')
log=[x.split() for x in git('log','--format=%H %ct','--','index.html').split('\n') if x];cut=time.time()-DAYS*864e2
new=[c for c,t in log if int(t)>=cut];before=[c for c,t in log if int(t)<cut]
if not before and git('rev-parse','--is-shallow-repository').strip()=='true':sys.exit('СТОП: история git неполная, неизвестно, что было выложено 30 дней назад. Выполните git fetch --unshallow')
keep=set()
for c in new+before[:1]:   # before[0] — версия, которая стояла на сайте 30 дней назад
    s=git('show',c+':index.html')
    keep|=set(re.findall(r"var OLDJS='([^']+)'",s))
    for f in re.findall(r'"js": ?"(ep/[^"]+)"',s):
        keep|={f,f.replace('ep/','old/')};r=subprocess.run(['git','show',c+':'+f],capture_output=True)
        t=r.stdout.decode() if r.returncode==0 else open(f,encoding='utf-8').read() if os.path.exists(f) else ''
        keep|=set(re.findall(r"ep/\d{3}-[0-9a-f]{8}\.mp[34]",t))
if not keep:sys.exit('СТОП: в истории не найден ни один файл серии, ничего не удалено')
old=[f for d in('ep','old') if os.path.isdir(d) for f in sorted(d+'/'+x for x in os.listdir(d)) if re.fullmatch(r'(ep|old)/(\d{3}|game)-[0-9a-f]{8}\.(js|mp3|mp4)',f) and f not in keep]
for f in old:
    print('удалён' if '--delete' in sys.argv else 'можно удалить',f,os.path.getsize(f)//1024,'КБ')
    if '--delete' in sys.argv:os.remove(f)
print(f'лишних файлов: {len(old)}, нужных: {len(keep)}')
