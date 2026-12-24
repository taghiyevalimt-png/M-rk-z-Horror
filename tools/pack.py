#!/usr/bin/env python3
"""episodes/NNN/{story.js,vo.json,vo.mp3} -> ep/NNN-<hash>.js и .mp3, список LIST в index.html.
Имя файла зависит от содержимого, поэтому старые открытые страницы не получат чужой звук. Старые файлы не удалять 30 дней."""
import hashlib,json,os,re,shutil
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
h=lambda b:hashlib.sha256(b).hexdigest()[:8];L=[];os.makedirs('ep',exist_ok=True)
def put(f,b):
    if not os.path.exists(f):open(f,'wb').write(b)
for d in sorted(os.listdir('episodes')):
    p=f'episodes/{d}/';mp3=open(p+'vo.mp3','rb').read();a=f'ep/{d}-{h(mp3)}.mp3';put(a,mp3)
    vo=json.dumps(json.load(open(p+'vo.json')),ensure_ascii=False,separators=(',',':')).replace('},"','},\n"')
    js=open(p+'story.js').read()
    assert js.startswith(f'EPISODE({int(d)},'),d+': номер серии в story.js не совпадает с папкой'
    js=js.replace('@AUDIO@',a).replace('@VO@',vo).encode();f=f'ep/{d}-{h(js)}.js';put(f,js)
    get=lambda k:re.search(rf"\b{k}:'([^']*)'",js.decode())[1]
    L.append(dict(id=int(d),title=get('title'),note=get('note'),js=f))
s=open('index.html').read();n=re.subn(r"const LIST=\[.*?\],EPISODES",lambda m:'const LIST='+json.dumps(L,ensure_ascii=False)+',EPISODES',s,flags=re.S);assert n[1]==1
open('index.html','w').write(n[0]);print('серий:',len(L),[x['js'] for x in L])
