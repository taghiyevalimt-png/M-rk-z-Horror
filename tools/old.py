#!/usr/bin/env python3
"""Копия игры для старых телефонов (Android 5+, iPhone с iOS 10): тот же код index.html и серий, переведённый в ES5, папка old/.
Запускает publish.sh после смены версии. Нужен node; TypeScript ставится сам в tools/node_modules (в репозиторий не попадает)."""
import hashlib,json,os,re,shutil,subprocess,sys,tempfile
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));os.makedirs('old',exist_ok=True)
rd=lambda f:open(f,encoding='utf-8').read();s=rd('index.html')
if "var OLDJS='" not in s:sys.exit(0)   # откат на версию без копии для старых телефонов
if not os.path.exists('tools/node_modules/typescript'):subprocess.run(['npm','install','--no-audit','--no-fund','--silent','--prefix','tools'],check=True)
def es5(code,*a):
    t=tempfile.mkdtemp()
    try:
        open(t+'/i.js','w',encoding='utf-8').write(code);r=subprocess.run(['node','tools/old.js',t+'/i.js',t+'/o.js',*a])
        if r.returncode:sys.exit('СТОП: код не переводится для старых телефонов, причина выше')
        return open(t+'/o.js','rb').read()
    finally:shutil.rmtree(t)
def put(f,b):open(f+'.tmp','wb').write(b);os.replace(f+'.tmp',f)
keep=set()
for x in json.loads(re.search(r'const LIST=(\[.*?\]),EPISODES',s,re.S)[1]):
    f=x['js'].replace('ep/','old/');keep.add(f)
    if not os.path.exists(f):put(f,es5(rd(x['js'])))
main=re.findall(r'<script>(\{.*?)</script>',s,re.S)
if len(main)!=1:sys.exit('СТОП: в index.html не найден основной код')
b=es5('(function(){'+main[0]+'})()','game');f='old/game-'+hashlib.sha256(b).hexdigest()[:8]+'.js';put(f,b);keep.add(f)
put('index.html',re.sub(r"var OLDJS='[^']*'",f"var OLDJS='{f}'",s).encode())
if os.path.exists('.git'):   # остатки неудачных запусков
    r=subprocess.run(['git','ls-files','old'],capture_output=True,text=True);keep|=set(r.stdout.split())
    if r.returncode==0:
        for x in os.listdir('old'):
            if 'old/'+x not in keep:os.remove('old/'+x)
print('для старых телефонов:',f,len(b)//1024,'КБ')
