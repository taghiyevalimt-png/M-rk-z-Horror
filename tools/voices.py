#!/usr/bin/env python3
"""Голоса серии: voice/NNN/script.json + дубли ElevenLabs -> episodes/NNN/vo.mp3 и vo.json. index.html не трогает.
python3 tools/voices.py 001        нужны numpy, scipy, soundfile, ffmpeg
Дубль: voice/NNN/<дубль>.mp3 и <дубль>.json (слова со временем, поле words из ElevenLabs).
script.json: [{"id":"n1","k":"n","fx":"","take":"narrator","text":"Saat 23:40.=3 | Mərkəzdə qəbul | çoxdan bitib."}, …]
  text — как в субтитрах; | начинает новую строку; «слово=3» значит, что вслух это три слова.
  Реплики одного дубля идут в script.json в том же порядке, что и в записи; "skip" в дубле не нужен: лишние слова помечаются {"take":…,"skip":N}."""
import sys,os,re,json,subprocess,tempfile,numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
n=sys.argv[1];D=f'voice/{n}/';E=f'episodes/{n}/';SR=24000;S=json.load(open(D+'script.json'));T={};pos={}
def take(t):
    if t in T:return T[t]
    w=tempfile.mktemp('.wav');subprocess.run(['ffmpeg','-v','error','-y','-i',D+t+'.mp3','-ac','1','-ar',str(SR),w],check=True);Y,_=sf.read(w);os.remove(w);ws=[];tag=False
    for x in json.load(open(D+t+'.json')):
        s=x['text'].strip()
        if x.get('type')!='word' or not s:continue
        if s[0]=='[':tag=True
        if tag:
            tag=s[-1]!=']';continue
        if re.search(r'\w',s):ws.append(x)
    T[t]=(Y,ws);pos[t]=0;return T[t]
C={};WARN=[]
for l in S:
    assert 'skip' in l or l['id'] not in C,l['id']+': такая реплика уже есть'
    Y,ws=take(l['take']);disp=[];g=0
    if 'skip' in l:pos[l['take']]+=l['skip'];continue
    for tok in l['text'].split():
        if tok=='|':g+=1;continue
        if not re.search(r'\w',tok):
            assert disp,l['id']+': строка начинается со знака '+tok
            disp[-1][0]+=' '+tok;continue
        m=re.match(r'(.*)=(\d+)$',tok);disp.append([m[1] if m else tok,int(m[2]) if m else 1,g])
    c=pos[l['take']];N=sum(d[1] for d in disp);q=ws[c:c+N];assert len(q)==N,f"{l['id']}: в дубле {l['take']} не хватает слов";pos[l['take']]=c+N
    if len(disp)==N:
        say=lambda s:re.sub(r'\W','',re.sub('[İIı]','i',s).lower());bad=[(d[0],x['text']) for d,x in zip(disp,q) if say(d[0])!=say(x['text'])]
        if bad:WARN.append(l['id']);print('ВНИМАНИЕ',l['id'],'в записи другие слова:',bad)
    pr=ws[c-1]['end'] if c else 0;nx=ws[c+N]['start'] if c+N<len(ws) else len(Y)/SR;a=max(pr+.02,q[0]['start']-.12,0);b=min(nx-.12 if c+N<len(ws) else nx,q[-1]['end']+.35)
    y=sosfilt(butter(2,70,'hp',fs=SR,output='sos'),Y[int(a*SR):int(b*SR)]).astype('f4');act=np.abs(y)>.15*np.abs(y).max();y=y*(.096/np.sqrt((y[act]**2).mean()));y=np.tanh(y*1.2)/1.2;y[:360]*=np.linspace(0,1,360);y[-2400:]*=np.linspace(1,0,2400)
    w=[];i=0
    for d in disp:w.append([round(float(max(0,q[i]['start']-a)),2),d[0],d[2]]);i+=d[1]
    h=SR//25;C[l['id']]=(l,y,w,''.join(str(int(min(9,np.sqrt((y[k:k+h]**2).mean())/.14*9))) for k in range(0,len(y),h)))
for t,(Y,ws) in T.items():
    if pos[t]!=len(ws):WARN.append(t);print('ВНИМАНИЕ в дубле',t,'не использовано слов:',len(ws)-pos[t])
if WARN and '--force' not in sys.argv:sys.exit('Файлы не изменены. Исправьте script.json или, если так и надо, добавьте --force')
VO={};pcm=[];o=0
for k,(l,y,w,e) in C.items():VO[k]=dict(k=l['k'],fx=l.get('fx',''),o=round(o/SR,3),d=round(len(y)/SR,2),w=w,e=e);pcm+=[y,np.zeros(SR//4)];o+=len(y)+SR//4
os.makedirs(E,exist_ok=True);w=tempfile.mktemp('.wav');sf.write(w,np.concatenate(pcm),SR);subprocess.run(['ffmpeg','-v','error','-y','-i',w,'-ar','44100','-b:a','96k',E+'vo.mp3'],check=True);os.remove(w)
json.dump(VO,open(E+'vo.json','w'),ensure_ascii=False,indent=0);print(len(VO),'реплик',round(o/SR,1),'с')
