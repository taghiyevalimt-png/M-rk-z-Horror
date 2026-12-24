#!/usr/bin/env python3
"""episodes/NNN/{story.js,vo.json,vo.mp3} -> ep/NNN-<hash>.js и .mp3, список LIST в index.html.
Имя файла зависит от содержимого, поэтому старые открытые страницы не получат чужой звук. Старые файлы не удалять 30 дней."""
import hashlib,json,os,re,shutil
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
h=lambda b:hashlib.sha256(b).hexdigest()[:8];L=[];os.makedirs('ep',exist_ok=True)
def put(f,b):
    if not os.path.exists(f):open(f,'wb').write(b)
OLD={x['id']:x['js'] for x in json.loads(re.search(r'const LIST=(\[.*?\]),EPISODES',open('index.html').read(),re.S)[1])}
rev=lambda j:re.search(r"rev:'([^']*)'",j)[1]
for d in sorted(os.listdir('episodes')):
    assert re.fullmatch(r'\d{3}',d) and 1<=int(d)<=500,'episodes/'+d+': имя папки должно быть 001…500 (черновики держать вне episodes/)'
    p=f'episodes/{d}/';mp3=open(p+'vo.mp3','rb').read();a=f'ep/{d}-{h(mp3)}.mp3';put(a,mp3)
    vo=json.dumps(json.load(open(p+'vo.json')),ensure_ascii=False,separators=(',',':')).replace('},"','},\n"')
    js=open(p+'story.js').read()
    assert js.startswith(f'EPISODE({int(d)},'),d+': номер серии в story.js не совпадает с папкой'
    js=js.replace('@AUDIO@',a).replace('@VO@',vo).encode();f=f'ep/{d}-{h(js)}.js';put(f,js)
    o=OLD.get(int(d))
    if o and o!=f and os.path.exists(o) and rev(open(o).read())==rev(js.decode()):print(f'ВНИМАНИЕ: серия {d} изменилась, а rev прежний. Если менялись планы, голоса или длительность, поднимите rev.')
    def get(k):
        m=re.search(rf"[,{{\s]{k}:'([^'\\]+)'",js.decode());assert m,f"{d}: {k}:'…' не найден (одинарные кавычки, без апострофа внутри, вместо него ’)";return m[1]
    L.append(dict(id=int(d),title=get('title'),note=get('note'),js=f))
s=open('index.html').read();n=re.subn(r"const LIST=\[.*?\],EPISODES",lambda m:'const LIST='+json.dumps(L,ensure_ascii=False)+',EPISODES',s,flags=re.S);assert n[1]==1
open('index.html','w').write(n[0]);print('серий:',len(L),[x['js'] for x in L])
