#!/usr/bin/env python3
"""episodes/NNN/{story.js,vo.json,vo.mp3} -> ep/NNN-<hash>.js и .mp3, список LIST в index.html.
vo.mp3 переезжает в ep/, в папке серии остаётся vo.txt с его именем: звук лежит на сайте один раз.
Имя файла зависит от содержимого, поэтому старые открытые страницы не получат чужой звук. Старые файлы убирает только tools/clean.py.
Черновики, оставшиеся в ep/ от неудачных запусков (ни разу не выложенные), удаляются сами."""
import hashlib,json,os,re,subprocess,sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
h=lambda b:hashlib.sha256(b).hexdigest()[:8];L=[];os.makedirs('ep',exist_ok=True)
rd=lambda f:open(f,encoding='utf-8').read()
def stop(m):sys.exit('СТОП: '+m)
def put(f,b):   # целиком или никак: прерванная запись не оставит обрезанный файл с правильным именем
    if os.path.exists(f) and open(f,'rb').read()==b:return
    open(f+'.tmp','wb').write(b);os.replace(f+'.tmp',f)
def git(*a):
    if not os.path.exists('.git'):return None
    r=subprocess.run(['git',*a],capture_output=True);return r.stdout if r.returncode==0 else None
def pub(f):b=git('show','HEAD:./'+f);return b and b.decode()   # как это выложено сейчас
LST=lambda s:json.loads(re.search(r'const LIST=(\[.*?\]),EPISODES',s,re.S)[1])
index=rd('index.html');p0=pub('index.html');OLD={x['id'] for x in LST(p0)} if p0 and 'const LIST=' in p0 else set()
def story(p,s):
    """то, от чего зависит сохранённое место: планы, но не тексты перед VO"""
    m=re.search(r"rev:'([^']+)'",s);m or stop(f"{p}story.js: нет rev:'1'");return m[1],s[s.find('VO:'):]
for f in os.listdir('ep'):
    if f=='.gitkeep':continue   # папка остаётся в git и без серий
    if f.endswith('.tmp'):os.remove('ep/'+f)
    elif not re.fullmatch(r'\d{3}-[0-9a-f]{8}\.(js|mp3|mp4)',f):stop('посторонний файл ep/'+f+': всё из ep/ попадает на открытый сайт')
dirs=sorted(x for x in os.listdir('episodes') if x!='.gitkeep')
gone=[i for i in OLD if f'{i:03d}' not in dirs]
if gone and '--remove' not in sys.argv:stop(f'в episodes/ нет уже вышедших серий {gone}. Игроки потеряют их. Если так и надо: REMOVE=1 sh publish.sh "…"')
for d in dirs:
    if not re.fullmatch(r'\d{3}',d) or not 1<=int(d)<=500:stop('episodes/'+d+': имя папки должно быть 001…500 (черновики держать вне episodes/)')
    p=f'episodes/{d}/';extra=sorted(set(os.listdir(p))-{'story.js','vo.json','vo.mp3','vo.txt','video.mp4','video.txt'})
    if extra:stop(f'{p}: лишние файлы {extra}. Всё из episodes/ попадает на открытый сайт, черновики и дубли держать в voice/ или вне папки')
    for f in('story.js','vo.json','vo.txt' if os.path.exists(p+'vo.txt') else 'vo.mp3'):
        if not os.path.exists(p+f):stop(p+f+' нет'+('' if f=='story.js' else f': запустите python3 tools/voices.py {d}'))
    new=os.path.exists(p+'vo.mp3');a=None if new else rd(p+'vo.txt').strip()
    if a and not(re.fullmatch(d+r'-[0-9a-f]{8}\.mp3',a[3:]) and os.path.exists(a)):stop(f'{p}vo.txt указывает на {a}, такого файла нет: верните его из git или запустите python3 tools/voices.py {d}')
    mp3=open(p+'vo.mp3' if new else a,'rb').read()
    if a and a!=f'ep/{d}-{h(mp3)}.mp3':stop(a+': файл повреждён, верните его из git')
    a=f'ep/{d}-{h(mp3)}.mp3'
    if new:put(a,mp3);put(p+'vo.txt',(a+'\n').encode());os.remove(p+'vo.mp3')
    # серия-видео: картинка готовым файлом, модели и сцены на сайт не попадают
    mv=None
    if "video:'@VIDEO@'" in rd(p+'story.js'):
        if os.path.exists(p+'video.mp4'):mp4=open(p+'video.mp4','rb').read();mv=f'ep/{d}-{h(mp4)}.mp4';put(mv,mp4);put(p+'video.txt',(mv+'\n').encode());os.remove(p+'video.mp4')
        elif os.path.exists(p+'video.txt'):
            mv=rd(p+'video.txt').strip()
            if not(re.fullmatch('ep/'+d+r'-[0-9a-f]{8}\.mp4',mv) and os.path.exists(mv) and mv==f"ep/{d}-{h(open(mv,'rb').read())}.mp4"):stop(f'{p}video.txt указывает на {mv}: файла нет или он повреждён, верните его из git')
        else:stop(p+'video.mp4 нет')
        if os.path.getsize(mv)>60e6:stop(f'{mv}: {os.path.getsize(mv)/1e6:.0f} МБ, для телефонов слишком много (до 60)')
    VO=json.loads(rd(p+'vo.json'));vo=json.dumps(VO,ensure_ascii=False,separators=(',',':')).replace('},"','},\n"')
    js=src=rd(p+'story.js')
    if not js.startswith(f'EPISODE({int(d)},'):stop(f'{p}story.js должен начинаться с EPISODE({int(d)},{{ — номер как у папки, перед ним ничего')
    for k in('@AUDIO@','@VO@'):
        if js.count(k)!=1:stop(f"{p}story.js: {k} должно встречаться один раз (audio:'@AUDIO@', VO:@VO@)")
    # тексты поправили в voice/, а voices.py не запустили
    if os.path.exists(f'voice/{d}/script.json'):
        for l in json.loads(rd(f'voice/{d}/script.json')):
            if 'skip' in l:continue
            want=' '.join(re.sub(r'=\d+$','',x) for x in l['text'].split() if x!='|');have=' '.join(w[1] for w in VO.get(l['id'],{'w':[]})['w'])
            if want!=have:stop(f"{d}: реплика {l['id']} в voice/{d}/script.json другая, чем в vo.json. Запустите python3 tools/voices.py {d}")
    js=(js.replace('@VIDEO@',mv).replace('@SIZE@',str(os.path.getsize(mv))) if mv else js).replace('@AUDIO@',a).replace('@VO@',vo).encode();f=f'ep/{d}-{h(js)}.js';put(f,js)
    old=pub(p+'story.js');rev,body=story(p,src)
    if old and story(p,old)[0]==rev and (story(p,old)[1]!=body or json.loads(pub(p+'vo.json'))!=VO):stop(f'серия {d} уже вышла, её планы или голоса изменились, а rev прежний ({rev}). Поднимите rev в story.js: иначе «Davam et» откроет не то место')
    def get(k):
        m=re.search(rf"[,{{\s]{k}:'([^'\\]+)'",src)
        if not m:stop(f"{d}: {k}:'…' не найден (одинарные кавычки, без апострофа внутри, вместо него ’)")
        return m[1]
    L.append(dict(id=int(d),title=get('title'),note=get('note'),js=f))
    if [x for x in L[:-1] if x['title']==L[-1]['title']]:stop(f"{d}: название «{L[-1]['title']}» уже есть у другой серии")
miss=[i for i in range(1,len(L)) if i not in[x['id'] for x in L]]
if miss:print('ВНИМАНИЕ: пропущены номера',miss)
s,k=re.subn(r"const LIST=\[.*?\],EPISODES",lambda m:'const LIST='+json.dumps(L,ensure_ascii=False)+',EPISODES',index,flags=re.S)
if k!=1:stop('в index.html не найден список LIST')
if s!=index:put('index.html',s.encode())
# остатки неудачных запусков: в git их нет и игре они не нужны
t=git('ls-files','-z','ep')
if t is not None:
    keep=set(t.decode().split('\0'))|{'ep/.gitkeep'}|{x['js'] for x in L}|{f for x in L for f in re.findall(r"(?:audio|video):'([^']+)'",rd(x['js']))}
    for f in sorted(os.listdir('ep')):
        if 'ep/'+f not in keep:os.remove('ep/'+f);print('удалён невыложенный черновик ep/'+f)
print('серий:',len(L),'новое:',[x['js'] for x in L][-3:])
