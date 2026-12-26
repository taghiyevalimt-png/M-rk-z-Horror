#!/usr/bin/env python3
"""Проверка выкладки, отката и уборки на копии проекта с временным «сервером» git. Сеть и настоящий репозиторий не трогает.  python3 tests/release.py"""
import json,os,re,shutil,subprocess,sys,tempfile,time
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));T=tempfile.mkdtemp();W=T+'/w';O=T+'/o.git';BAD=[];N=0
os.makedirs(T+'/bin');open(T+'/bin/python3','w').write(f'#!/bin/sh\ncase "$1" in tests/*) exit 0;; esac\nexec "{sys.executable}" "$@"\n');os.chmod(T+'/bin/python3',0o755)
ENV={k:v for k,v in os.environ.items() if k not in('APK','REMOVE') and not k.startswith('GIT_')};ENV.update(PATH=T+'/bin:'+ENV['PATH'],GIT_CONFIG_GLOBAL='/dev/null',GIT_AUTHOR_NAME='t',GIT_AUTHOR_EMAIL='t@t',GIT_COMMITTER_NAME='t',GIT_COMMITTER_EMAIL='t@t')
def sh(*a,**e):r=subprocess.run(a,cwd=W,env={**ENV,**e},capture_output=True,text=True);return r.returncode,r.stdout+r.stderr
def ok(name,c,info=''):
    global N;N+=1
    if not c:BAD.append(name)
    print('ok  ' if c else 'FAIL',name,str(info)[-500:] if not c else '',flush=True)
rd=lambda f:open(W+'/'+f,encoding='utf-8').read()
def ed(f,*ab):
    s=rd(f)
    for a,b in ab:
        assert a in s,a;s=s.replace(a,b,1)
    open(W+'/'+f,'w',encoding='utf-8').write(s)
head=lambda:subprocess.run(['git','-C',O,'rev-parse','main'],capture_output=True,text=True).stdout
site=lambda f:subprocess.run(['git','-C',O,'show','main:'+f],capture_output=True,text=True).stdout
try:
    shutil.copytree(ROOT,W,ignore=lambda d,f:[x for x in f if x in('.git','voice','node_modules','__pycache__','.private-words') or os.path.basename(d) in('episodes','ep')])
    sys.path.insert(0,os.path.join(ROOT,'tests'));import fixture;fixture.put(W)
    if os.path.isdir(ROOT+'/tools/node_modules'):os.symlink(ROOT+'/tools/node_modules',W+'/tools/node_modules')
    subprocess.run(['git','init','-q','--bare','-b','main',O],check=True,env=ENV);sh('git','init','-q','-b','main');open(W+'/.private-words','w').write('zzsecretzz\nşifrə\n')
    subprocess.run([sys.executable,W+'/tools/pack.py'],check=True,capture_output=True);sh('git','add','-A');sh('git','commit','-qm','start');sh('git','remote','add','origin',O);sh('git','push','-qu','origin','main')
    note=re.search(r"note:'([^']+)'",rd('episodes/001/story.js'))[1];rev=re.search(r"rev:'([^']+)'",rd('episodes/001/story.js'))[1]
    c,o=sh('sh','publish.sh','one');h1=head();v1=site('version.txt').strip();ok('обычная выкладка проходит',c==0 and f"VER='{v1}'" in site('index.html'),o)
    # ошибка автора: ничего не выложено, следующая попытка работает, черновики не копятся
    ed('episodes/001/story.js',("note:'"+note,"note:'Yeni qeyd"))
    open(W+'/episodes/001/qaralama.txt','w').write('x');c,o=sh('sh','publish.sh','two');ok('черновик в папке серии останавливает',c and head()==h1 and 'qaralama' in o,o);os.remove(W+'/episodes/001/qaralama.txt')
    ed('publish.sh',('python3 tests/flow.py','false'));c,o=sh('sh','publish.sh','two');ok('проверка упала: на сайте прежнее и это сказано',c and head()==h1 and 'НЕ ВЫЛОЖЕНО' in o,o);ed('publish.sh',('\nfalse\n','\npython3 tests/flow.py\n'))
    ed('episodes/001/story.js',("note:'Yeni qeyd","note:'Başqa qeyd"));c,o=sh('sh','publish.sh','two');js=[x['js'] for x in json.loads(re.search(r'const LIST=(\[.*?\]),EPISODES',site('index.html'),re.S)[1])]
    tree=subprocess.run(['git','-C',O,'ls-tree','-r','--name-only','main'],capture_output=True,text=True).stdout.split('\n');ok('повтор после ошибки проходит, черновик ep/ не выложен',c==0 and js[0] in tree and not any('Yeni qeyd' in site(f) for f in tree if re.match(r'ep/.*\.js',f)),o)
    h2=head();old=json.loads(re.search(r'const LIST=(\[.*?\]),EPISODES',subprocess.run(['git','-C',O,'show',h1.strip()+':index.html'],capture_output=True,text=True).stdout,re.S)[1])[0]['js'];ok('файл прошлой версии остался для открытых страниц',old in tree and old!=js[0])
    for name,word in(('в файле','ZZsecretZZ'),('не латиницей','ŞİFRƏ şİfrə şifrə')):
        s=rd('README.md');open(W+'/README.md','w').write(s+word);c,o=sh('sh','publish.sh','x');ok('секретное слово '+name,c and head()==h2,o);open(W+'/README.md','w').write(s)
    c,o=sh('sh','publish.sh','zzsecretzz');ok('секретное слово в описании',c and head()==h2,o)
    s=rd('README.md');open(W+'/README.md','w').write(s+'zzsecretzz');sh('git','commit','-qm','hand','README.md');c,o=sh('sh','publish.sh','x');ok('секретное слово в своём коммите',c and head()==h2,o);sh('git','reset','-q','--hard','HEAD~1')
    ed('episodes/001/story.js',('amb:[.13,650]','amb:[.14,650]'));c,o=sh('sh','publish.sh','x');c,o=sh('sh','publish.sh','x');ok('план изменили, rev забыли: останавливает и во второй раз',c and head()==h2 and 'rev' in o,o)
    ed('episodes/001/story.js',(f"rev:'{rev}'","rev:'zz'"));os.makedirs(O+'/hooks',exist_ok=True);open(O+'/hooks/pre-receive','w').write('#!/bin/sh\nexit 1\n');os.chmod(O+'/hooks/pre-receive',0o755)
    c,o=sh('sh','publish.sh','three');ok('отправка не удалась: сказано',c and head()==h2 and 'НЕ ВЫЛОЖЕНО' in o,o);os.remove(O+'/hooks/pre-receive');c,o=sh('sh','publish.sh','three');ok('и повтор дошёл',c==0 and "rev:'zz'" in site('episodes/001/story.js'),o)
    v3=site('version.txt').strip();c,o=sh('sh','rollback.sh',h2.strip());v4=site('version.txt').strip();a=re.sub(r"const VER='\d+'|var OLDJS='[^']*'",'',site('index.html'));b=re.sub(r"const VER='\d+'|var OLDJS='[^']*'",'',subprocess.run(['git','-C',O,'show',h2.strip()+':index.html'],capture_output=True,text=True).stdout)
    ok('откат: страница прежняя, номер версии больше, файлы снятой версии остались',c==0 and a==b and v4>v3 and "rev:'zz'" not in site('episodes/001/story.js') and all(os.path.exists(W+'/'+f) for f in tree if f.startswith('ep/')),o)
    c,o=sh('sh','rollback.sh');ok('второй откат подряд не возвращает снятую',c and site('version.txt').strip()==v4,o)
    # уборка: история на 100 дней, считается день замены
    n0=set(os.listdir(W+'/ep'))
    def stamp(days,name,ref=None):
        f=f'ep/001-{name}.js';open(W+'/'+f,'w').write(f"EPISODE(1,{{audio:'ep/001-{name}.mp3'}})");open(W+f'/ep/001-{name}.mp3','w').write(name);s=rd('index.html');open(W+'/index.html','w').write(re.sub(r'"js": "ep/001-[0-9a-f]{8}\.js"',f'"js": "{f}"',s));d=f'{int(time.time()-days*86400)} +0000';sh('git','add','-A');return sh('git','commit','-qm',name,GIT_AUTHOR_DATE=d,GIT_COMMITTER_DATE=d)
    sh('git','checkout','-q','--orphan','x')
    for d,nm in((100,'aaaaaaaa'),(90,'bbbbbbbb'),(2,'cccccccc'),(1,'dddddddd')):stamp(d,nm)
    c,o=sh(sys.executable,'tools/clean.py');ok('уборка без --delete ничего не трогает',c==0 and n0<=set(os.listdir(W+'/ep')) and 'aaaaaaaa.js' in o,o);c,o=sh(sys.executable,'tools/clean.py','--delete');left={x[4:12] for x in os.listdir(W+'/ep')}
    ok('уборка: заменённое 90 дней назад удалено, заменённое позавчера осталось',left=={'bbbbbbbb','cccccccc','dddddddd'},(left,o))
    sh('git','commit','-qam','clean');sh('git','clone','-q','--depth','1','file://'+W,T+'/s');W=T+'/s';c,o=sh(sys.executable,'tools/clean.py','--delete');ok('уборка с неполной историей отказывается',c and 'неполная' in o,o)
finally:shutil.rmtree(T,ignore_errors=True)
print(f'\n{N-len(BAD)}/{N}');sys.exit(1 if BAD else 0)
