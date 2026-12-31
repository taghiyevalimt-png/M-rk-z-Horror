#!/usr/bin/env python3
"""Mərkəz Horror: automatic check, run before every publish.   python3 tests/check.py [folder with index.html]
Exit code 0 = may be published, 1 = something is broken. Never touches the live database: every server reply is a stub.
FAIL blocks publishing, WARN is only shown. Needs: pip install playwright && playwright install chromium"""
import asyncio, http.server, itertools, json, os, re, signal, subprocess, sys, tempfile, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(next((a for a in sys.argv[1:] if a[0] != '-'), None) or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
T0 = time.time()
FAILS, WARNS = [], []
def fail(m): FAILS.append(m) if m not in FAILS else None
def warn(m): WARNS.append(m) if m not in WARNS else None
BEAT = [time.time(), 'start']
def stage(m): BEAT[:] = time.time(), m; print(f'[{time.time() - T0:5.1f}s] {m}', flush=True)
def watchdog(limit=300):   # an endless loop in an episode would hang the browser and this check for ever
    while True:
        time.sleep(2)
        if time.time() - BEAT[0] > limit:
            print(f'FAIL nothing happens for {limit} s after "{BEAT[1]}": probably an endless loop in the newest episode', flush=True)
            kids, todo = [], [os.getpid()]
            while todo:
                k = [int(x) for x in subprocess.run(['pgrep', '-P', str(todo.pop())], capture_output=True, text=True).stdout.split()]; kids += k; todo += k
            for k in kids:
                try: os.kill(k, signal.SIGKILL)
                except OSError: pass
            os._exit(1)
threading.Thread(target=watchdog, daemon=True).start()

SIZES = [(320, 568), (390, 844), (820, 1180), (1366, 768), (1920, 1080)]
# text rules: Azerbaijani letters only (Cyrillic look-alikes are caught), words that must never appear
LETTERS = re.compile(r"[A-Za-zÇçƏəĞğIıİiÖöŞşÜü0-9\s.,:;!?…«»()\-–—/|+'’’%]*$")
FORBIDDEN = re.compile(r'pasi[ye]*nt|xəstə|musiqi', re.I)

# Puts the game's private variables on window.__T. A future EPISODES list is used when it exists, else today's single episode.
HOOK = r"""
window.__T={
 eps:()=>typeof EPISODES!=='undefined'?EPISODES.sort((a,b)=>a.id-b.id):[{id:EP,audio:'vo.mp3?v='+VER,VO,seq:SEQ,ask:'n7',vote:['a','b']}],
 load:async()=>{if(typeof loadAll!=='undefined')await loadAll()},use:async e=>{if(typeof useEpisode!=='undefined')await useEpisode(e.id)},
 S,VER,C,g,show,shot,step,draw,captions,hush,say,spot,setSeq(q){seq=q},setMe(n){me=n},setPaused(p){paused=p},setPick(p){pick=p},setPK(o){PK=o;hs=ha=0},pk:()=>PK,setHD(x){HD=x},shotOf:()=>seq[i],
 st:()=>({mode,i,t,paused,pick,tl,V:V&&V.id,q:Object.keys(SEQ).find(k=>SEQ[k]===seq)}),TAG,audio,voices};
/* what the story asks for: past(n), talk(k), at(id,n), chat messages. Mistakes there are silent in the game */
{const USE=window.__USE={past:new Set,bad:new Set};if(typeof EPISODES!=='undefined'){const seen=new WeakSet;
 const wrap=e=>{if(seen.has(e))return;seen.add(e);const st=e.story,F=USE.bad,kinds=()=>new Set(Object.values(e.VO).map(v=>v.k));
  e.story=L=>st({...L,past:n=>{USE.past.add(n);return L.past(n)},
   at:(k,n)=>{if(!(n>=0&&n<e.VO[k].w.length))F.add(`at('${k}',${n}): the line has only words 0…${e.VO[k].w.length-1}`);return L.at(k,n)},
   talk:k=>{if(k&&!kinds().has(k))F.add(`talk('${k}'): nobody speaks with this letter, the mouth will not move`);return L.talk(k)},
   chat:(t,o)=>{let h=0;for(const[,ls]of o.m||[]){h+=24+ls.length*36+16;for(const s of ls){g.save();g.font='600 27px "Golos Text",sans-serif';const w=g.measureText(s).width;g.restore();if(w>394)F.add(`chat: "${s}" is ${Math.round(w)} wide, the phone has room for 394: split it into two lines`)}}if(h>620)F.add('chat: too many messages for the phone screen');return L.chat(t,o)}})};
 const use0=__T.use;__T.use=async e=>{wrap(e);await use0(e)};__T.list=()=>LIST;__T.load1=id=>loadEpisode(id)}}
"""
PROBE = r"""window.SOLO=1; /* here every episode is looked at alone; the way into the next one is checked in tests/flow.py */
(()=>{ // catches numbers that canvas swallows silently (NaN) and texts painted on the canvas
 const P=CanvasRenderingContext2D.prototype,X=window.__X={bad:[],texts:new Set(),depth:0,on:false};
 for(const k of Object.getOwnPropertyNames(P)){const d=Object.getOwnPropertyDescriptor(P,k);
  if(typeof d.value==='function'&&k!=='constructor'){P[k]=function(...a){if(X.on){
    for(const v of a)if(typeof v==='number'&&!Number.isFinite(v)||v===undefined)X.bad.push(k+'('+a.map(String).join().slice(0,70)+')');
    if(k==='save')X.depth++;if(k==='restore')X.depth--;if(k==='fillText')X.texts.add(String(a[0]))}return d.value.apply(this,a)}}
  else if(d.set&&/Style$|^lineWidth$|^globalAlpha$|^font$/.test(k))Object.defineProperty(P,k,{...d,set(v){if(X.on&&(typeof v==='number'&&!Number.isFinite(v)||v===undefined||/NaN|undefined|Infinity/.test(String(v))))X.bad.push(k+'='+v);d.set.call(this,v)}})}
})()"""

DATA = r"""async([e0,sound])=>{ // integrity of one episode: voices, words, shots, chain of voices, sound file
 const T=__T,e=T.eps()[e0],F=[],W=[],VO=e.VO,n=x=>typeof x==='number'&&Number.isFinite(x);await T.use(e);
 for(const k of['rev','title','note','question','ask'])if(typeof e[k]!=='string'||!e[k])F.push(k+' is missing');
 for(const[k,x,m]of[['title',e.title,40],['note',e.note,90],['question',e.question,60],['choices.a',e.choices?.a,60],['choices.b',e.choices?.b,60],['ends.a',e.ends?.a,90],['ends.b',e.ends?.b,90]])if(typeof x!=='string'||!x)F.push(k+' is missing');else if(x.length>m)F.push(k+` has ${x.length} letters, the limit is ${m}`);
 if(!/^[ab]$/.test(e.timeout))F.push('timeout must be a or b');if(e.wrong&&e.wrong===e.timeout)F.push('when the time is out the story must go on with the right choice');if(e.wrong!==undefined){if(!/^[ab]$/.test(e.wrong))F.push('wrong must be a or b');else{const L=(e.seq[e.wrong]||[]).reduce((a,s)=>a+s.d,0);if(!L)F.push('the wrong choice has no scare');else if(L<8||L>13)F.push('the scare lasts '+L.toFixed(1)+' s, the rule is about 10');const RS=e.seq[e.wrong==='a'?'b':'a'],sum=a=>a.reduce((x,s)=>x+s.d,0);if(e.video&&RS.length&&!e.good)F.push('the right choice of a film must have no shots: the story goes on in the next episode');if(e.good){/* the last episode has its own ending after the right choice */if(!e.last)F.push('good is only for the last episode');if(!RS.length||sum(RS)>60)F.push('the ending of the right choice lasts '+sum(RS).toFixed(1)+' s');if(Math.abs(e.scare+sum(e.seq[e.wrong])-e.good)>.05)F.push('good must begin where the scare ends')}}}const film=!!e.video;/* a film: the picture and the sound are ready files, the story ends with the choice */if(film&&T.list&&!e.video.startsWith('ep/'+String(e.id).padStart(3,'0')+'-'))F.push('video file of another episode: '+e.video);for(const q of['i','a','b'])if(!e.seq[q])F.push('sequence '+q+' is missing');
 const me0=e.choices||{},en=e.ends||{};if(me0.a&&me0.a===me0.b)F.push('both choices have the same text');for(const q of['a','b'])if(en[q]&&!en[q].startsWith(q.toUpperCase()+': '))F.push(`ends.${q} must start with "${q.toUpperCase()}: "`);
 const pic=q=>JSON.stringify((e.seq[q]||[]).map(s=>[s.d,s.vo,String(s.draw)]));if(e.seq.a&&(e.seq.a.length||e.seq.b?.length||!film)&&pic('a')===pic('b'))F.push('both endings are the same');
 for(const k in e.chars||{})if(/^[nrux]$/.test(k))F.push(`chars.${k}: the letters n, r, u, x are taken, give the new character another one`);
 if(VO[e.ask]&&VO[e.ask].d>11)F.push('the question is read for '+VO[e.ask].d+' s, but there are only 12 s to choose');
 const li=T.list&&T.list().find(x=>x.id===e.id);if(li&&(li.title!==e.title||li.note!==e.note))F.push('title or note in LIST is not the one in the story');
 if(T.list&&!e.audio.startsWith('ep/'+String(e.id).padStart(3,'0')+'-'))F.push('sound file of another episode: '+e.audio);
 const len1=JSON.stringify(Object.values(e.seq).map(s=>s.map(x=>x.d)));e.build();if(len1!==JSON.stringify(Object.values(e.seq).map(s=>s.map(x=>x.d))))F.push('shots change their length by themselves (Math.random?): the saved place would be lost');await T.use(e);
 for(const x of __USE.past)if(!Number.isInteger(x)||x<1||x>=e.id)F.push(`past(${x}): only episodes before this one can be asked`);
 for(const x of __USE.bad)F.push(x);
 {const O={};for(const s of e.seq.i||[]){if(s.pick){const m=s.pick,o=Object.keys(m.o||{});if(o.length<2||o.length>3)F.push('pick '+m.id+' needs 2 or 3 options');if(!o.includes(m.def))F.push('pick '+m.id+': def is not one of the options');for(const x of Object.values(m.o))if(x.length>18)F.push('pick '+m.id+': "'+x+'" is longer than 18 letters');if(m.q.length>34)F.push('pick '+m.id+': the question is too long');if(s.d<5||s.d>12)F.push('pick '+m.id+': '+s.d+' s to choose, 5–12 are needed');if(O[m.id])F.push('pick '+m.id+' twice');O[m.id]=o}if(s.hold)O[s.hold.id]=['y','n'];for(const k in s.if||{}){const v=[].concat(s.if[k]);if(!O[k])F.push('if:'+k+' stands before this choice');else if(v.some(x=>!O[k].includes(x)))F.push('if:'+k+': '+v+' is not an option')}}}
 const say={};let prev=null;
 for(const[id,v]of Object.entries(VO)){const p='voice '+id+': ';
  if(!/^[ux]?$/.test(v.fx||''))F.push(p+'fx "'+v.fx+'" is unknown ("", u or x)');
  if(!T.TAG[v.k]&&!(e.chars||{})[v.k]&&v.k!=='n')F.push(p+'speaker "'+v.k+'" has no name in TAG');
  if(!n(v.o)||!n(v.d)||v.d<=0)F.push(p+'bad o/d');if(prev&&v.o<prev.o+prev.d-.001)F.push(p+'overlaps the line before it in the sound file');prev=v;
  if(!v.w?.length)F.push(p+'no words');v.w.forEach((w,j)=>{if(!n(w[0])||w[0]<0||w[0]>=v.d)F.push(p+'word "'+w[1]+'" starts outside the line');if(j&&(w[0]<=v.w[j-1][0]))F.push(p+'word "'+w[1]+'" is not later than the word before');if(j&&(w[2]<v.w[j-1][2]||w[2]>v.w[j-1][2]+1))F.push(p+'caption numbers jump at "'+w[1]+'"')});
  if(!/^[0-9]*$/.test(v.e)||Math.abs(v.e.length-v.d*25)>2)F.push(p+'loudness row does not match the length')}
 const late={};for(const q in e.seq)if(!/^[iab]$/.test(q))F.push('unknown sequence '+q);
 for(const[q,seq]of Object.entries(e.seq)){if(film&&q!=='i'&&Array.isArray(seq)&&!seq.length)continue;if(!Array.isArray(seq)||!seq.length){F.push('sequence '+q+' is empty');continue}
  let at0=0;const line=[];
  seq.forEach((s,k)=>{const p=`shot ${q}${k}: `;
   if(!n(s.d)||s.d<=0)F.push(p+'length is '+s.d);if(typeof s.draw!=='function')F.push(p+'no draw()');
   if(!Array.isArray(s.amb)||s.amb.length!==2||!s.amb.every(n))F.push(p+'amb must be [volume, frequency]');else if(s.amb[0]<0||s.amb[0]>1||s.amb[1]<20||s.amb[1]>20000)F.push(p+`amb [${s.amb}]: volume is 0…1, frequency 20…20000`);
   for(const x of s.snd||[]){if(!n(x[0]))F.push(p+'sound time is '+x[0]);if(typeof T.S[x[1]]!=='function')F.push(p+'unknown sound "'+x[1]+'"');if(x[0]>s.d)late[p]=(late[p]||0)+1}
   for(const x of s.vo||[]){if(!VO[x[1]]){F.push(p+'unknown voice "'+x[1]+'"');continue}if(!n(x[0])||x[0]>=s.d)F.push(p+'voice '+x[1]+' starts after the shot has ended');line.push([at0+x[0],x[1],q+k]);say[x[1]]=1}
   if(s.d>(s.pick?12:7.5)||s.d<1)F.push(p+s.d.toFixed(2)+' s: a picture changes every 2–5 s');else if(s.d>5.05&&!s.pick)W.push(p+s.d.toFixed(2)+' s, the rule is 2–5 s');if(s.d<1.95)W.push(p+s.d.toFixed(2)+' s, the rule is 2–5 s');at0+=s.d});
  line.forEach((l,k)=>{const end=l[0]+VO[l[1]].d,stop=k+1<line.length?line[k+1][0]:at0;if(end>stop+.02)F.push(`voice ${l[1]} (shot ${l[2]}) is cut ${(end-stop).toFixed(2)} s before its end`)})}
 for(const p in late)W.push(p+late[p]+' sound(s) start after the shot has ended and are never heard');
 for(const q of['a','b']){const c={};for(const s of[...e.seq.i||[],...e.seq[q]||[]])for(const v of s.vo||[])c[v[1]]=(c[v[1]]||0)+1;for(const id in c)if(c[id]>1)F.push(`voice ${id} is said ${c[id]} times on the way ${q}`)}
 say[e.ask]=1;for(const id in VO)if(!say[id])F.push('voice '+id+' is never used: a line is lost (or ask names the wrong one)');if(!VO[e.ask])F.push('voice of the question is missing');
 // sound file against VO
 if(sound)try{const r=await fetch(e.audio);if(!r.ok)throw Error('HTTP '+r.status);const raw=await r.arrayBuffer(),mb=raw.byteLength/1048576,b=await new OfflineAudioContext(1,1,16000).decodeAudioData(raw),y=b.getChannelData(0),sr=b.sampleRate;
  if(mb>(film?4:2))W.push('sound file is '+mb.toFixed(1)+' MB');W.info=`${mb.toFixed(2)} MB, ${b.duration.toFixed(1)} s, ${(b.duration*48000*4*b.numberOfChannels/1048576).toFixed(1)} MB in memory`;
  const rms=(a,z)=>{let s=0;a=a|0;z=Math.min(z|0,y.length);for(let i=a;i<z;i++)s+=y[i]*y[i];return Math.sqrt(s/Math.max(1,z-a))};
  for(const[id,v]of Object.entries(VO)){if(v.o+v.d>b.duration+.02){F.push(`voice ${id} ends at ${(v.o+v.d).toFixed(2)} s, the sound file has ${b.duration.toFixed(2)} s`);continue}
   const E=[...v.e].map(Number),R=E.map((_,i)=>rms((v.o+i/25)*sr,(v.o+(i+1)/25)*sr)),m=a=>a.reduce((x,z)=>x+z,0)/a.length,me=m(E),mr=m(R);let c=0,p=0,q=0;E.forEach((x,i)=>{c+=(x-me)*(R[i]-mr);p+=(x-me)**2;q+=(R[i]-mr)**2});const k=c/Math.sqrt(p*q||1);
   if(!(k>.85))F.push(`voice ${id} is not at its place in the sound file (match ${k.toFixed(2)}, must be over 0.85): vo.mp3 and VO are from different builds`);
   else if(v.k==='n'){ // the narrator whispers: no steady pitch
    const mx=Math.max(...R),sc=[],L=sr*.04|0;R.forEach((x,i)=>{if(x<.3*mx)return;const a=(v.o+i/25)*sr|0;if(a+2*L>y.length)return;let best=0;for(let l=sr/400|0;l<sr/80;l+=2){let u=0,w=0,z=0;for(let j=0;j<L;j+=2){const g=y[a+j],h=y[a+j+l];u+=g*h;w+=g*g;z+=h*h}best=Math.max(best,u/Math.sqrt(w*z+1e-12))}sc.push(best)});sc.sort((a,b)=>a-b);const med=sc[sc.length>>1];if(med>.85)F.push(`voice ${id}: the narrator is not whispering (steadiness of pitch ${med.toFixed(2)}, a whisper is under 0.65)`);else if(med>.65)W.push(`voice ${id}: listen to it, the narrator whispers only partly (${med.toFixed(2)}, a whisper is under 0.65)`)}}
 }catch(x){F.push('sound file '+e.audio+': '+x.message)}
 return{F:[...new Set(F)],W,info:W.info,len:Object.fromEntries(Object.entries(e.seq).map(([k,s])=>[k,+s.reduce((a,x)=>a+x.d,0).toFixed(1)])),n:Object.values(e.seq).reduce((a,s)=>a+s.length,0)}}"""

RENDER = r"""async([e0,dense])=>{ // every shot at many moments, no exception, no NaN, save/restore in balance
 const T=__T,X=__X,e=T.eps()[e0],F=[];await T.use(e);let c=0;const hc=Object.assign(document.createElement('canvas'),{width:24,height:40}).getContext('2d',{willReadFrequently:true});T.setMe('Wwwwwwwwwwwwwwww');T.setPaused(true);
 for(const[q,seq]of Object.entries(e.seq)){T.setSeq(seq);T.show('play');
  for(let k=0;k<seq.length;k++){const s=seq[k],d=s.d,ts=dense?[0,.001,.05,.2,.41,.9,1.3,2.05,2.6,3.35,4.3,d*.5,d*.8,d-.02,d,d+.5]:[0,d*.5,d];
   for(const t of ts){X.on=true;X.bad.length=0;X.depth=0;try{T.hush();T.shot(k);const v=(s.vo||[]).find(v=>v[0]<=t);if(v)T.say(v[1],t-v[0]);
     if(t<=d){const hole=t===d*.5&&hc;if(hole){T.g.save();T.g.setTransform(1,0,0,1,0,0);T.g.clearRect(0,0,T.C.width,T.C.height);T.g.restore()}T.draw();
      if(hole){hc.clearRect(0,0,24,40);hc.drawImage(T.C,0,0,24,40);const y=hc.getImageData(0,0,24,40).data;let z=0;for(let j=3;j<y.length;j+=4)if(y[j]<200)z++;if(z)F.push(`shot ${q}${k}: ${Math.round(z/9.6)} % of the picture is not painted, the shot before shines through`)}}s.draw(t);c++;if(X.bad.length)F.push(`shot ${q}${k} t=${t.toFixed(2)}: bad number in ${X.bad[0]}`);if(X.depth)F.push(`shot ${q}${k} t=${t.toFixed(2)}: ${X.depth} save() without restore()`)}
    catch(x){F.push(`shot ${q}${k} t=${t.toFixed(2)}: ${x.name}: ${x.message}`)}X.on=false}}
   await new Promise(r=>setTimeout(r))}
 for(const m of['start','end']){X.on=true;X.bad.length=0;T.show(m);try{T.draw();if(X.bad.length)F.push(m+' screen: '+X.bad[0])}catch(x){F.push(m+' screen: '+x.message)}X.on=false}
 T.hush();for(const x of __USE.bad)F.push(x);return{F:[...new Set(F)],c,texts:[...X.texts]}}"""

WATCH = r"""async e0=>{ // watches the whole episode with a fast clock: every word must light up once
 const T=__T,e=T.eps()[e0],F=[];await T.use(e);const cap=document.getElementById('cap'),lit={};T.setPaused(true);T.setMe('Test');
 for(const[q,seq]of Object.entries(e.seq)){if(!seq.length&&e.video)continue;
 /* small choices inside: every option is taken once, the hold button is kept pressed and is not */
 const runs=Math.max(1,...seq.map(s=>s.pick?Object.keys(s.pick.o).length:s.hold?2:1));for(let run=0;run<runs;run++){T.setSeq(seq);T.setPK({});T.show('play');T.shot(0);T.setPick(q);let n=0,sum=0,lim=seq.reduce((a,s)=>a+s.d,0)+20;
  try{while(T.st().mode==='play'&&n++<lim*50){const z=T.shotOf();if(z.pick&&!(z.pick.id in T.pk())&&T.st().t>1){const o=Object.keys(z.pick.o);T.pk()[z.pick.id]=o[run%o.length]}T.setHD(run%2?0:1);T.step(1/50);const id=T.st().V,o=cap.querySelector('.on');if(id&&o)(lit[id]??=new Set).add(+o.id.slice(1))}}catch(x){F.push(`playing ${q}, shot ${T.st().i}: ${x.message}`)}
  if(T.st().mode==='play')F.push('sequence '+q+' never ends');const want=q==='i'?'ask':'end';if(T.st().mode!==want)F.push(`after ${q} the screen is ${T.st().mode}, not ${want}`);if(q==='i'&&runs>1){const L=n/50;if(L<60||L>200)F.push(`way ${run} lasts ${L.toFixed(0)} s`);const K=T.pk();for(const s of seq)for(const k of['pick','hold'])if(s[k]&&!(s[k].id in K))F.push(k+' '+s[k].id+' was never decided');for(const s of seq)if(s.hold&&K[s.hold.id]!==(run%2?'n':'y'))F.push(`hold ${s.hold.id}: way ${run} gives ${K[s.hold.id]}`)}}
  if(q==='i')for(let k=0;k<250&&T.st().mode==='ask';k++){T.step(1/50);const id=T.st().V,o=cap.querySelector('.on');if(id&&o)(lit[id]??=new Set).add(+o.id.slice(1))}
  if(q==='i'&&T.st().mode==='ask'){let k=0;T.setPaused(false);for(;k<1800&&T.st().mode==='ask';k++)T.step(1/50);k=k/50+5;if(k<29.5||k>30.5)F.push('time to choose is '+k.toFixed(1)+' s, not 30');if(T.st().q!==e.timeout)F.push('when the time is out the story goes to '+T.st().q+', timeout says '+e.timeout);T.hush();T.setPaused(true)}}
 for(const q in e.seq)for(const s of e.seq[q])for(const[,id]of s.vo||[])e.VO[id]?.w.forEach((w,j)=>{if(!lit[id]?.has(j))F.push(`voice ${id}: the word "${w[1]}" never lights up`)});
 T.hush();T.show('start');return F}"""

LAYOUT = r"""([e0,W,H])=>{ // captions of all voices plus the open menu at the present window size
 const T=__T,e=T.eps()[e0],F=[],$=i=>document.getElementById(i),p=`${W}x${H} `,cap=$('cap'),st=$('stage').getBoundingClientRect();T.shot(0);T.show('play');T.setPaused(true);
 const bar=Math.max($('bar').getBoundingClientRect().bottom,$('menu').getBoundingClientRect().bottom);
 for(const[id,v]of Object.entries(e.VO))for(const gi of new Set(v.w.map(w=>w[2]))){T.say(id,0);const V0=v.w.find(w=>w[2]===gi)[0];T.captions(V0+.001);const r=cap.getBoundingClientRect(),cw=cap.clientWidth;
  const sp=[...cap.querySelectorAll('span')],lines=new Set(sp.map(s=>s.offsetTop)).size,big=sp.find(s=>s.offsetWidth*1.13>cw-20);
  if(big)F.push(p+`caption ${id}/${gi}: the word "${big.textContent}" is wider than the line`);if(lines>3)F.push(p+`caption ${id}/${gi}: ${lines} lines`);if(r.top<bar)F.push(p+`caption ${id}/${gi} runs under the buttons`);T.hush()}
 return F}"""
PANEL = r"""([name,W,H])=>{const F=[],p=`${W}x${H} ${name}: `,pan=[...document.querySelectorAll('.pan')].find(x=>!x.hidden);if(document.documentElement.scrollWidth>innerWidth)F.push(p+'page is wider than the screen');if(!pan)return[p+'no open panel'];
 const scroll=/auto|scroll/.test(getComputedStyle(pan).overflowY),pr=pan.getBoundingClientRect();
 for(const el of pan.querySelectorAll('h1,h2,p,label,button,select,input,#res div')){const r=el.getBoundingClientRect();if(!r.width||!r.height)continue;const n=el.id||el.textContent.trim().slice(0,25);
  if(r.left<-.5||r.right>innerWidth+.5)F.push(p+`"${n}" sticks out sideways`);if(!scroll&&(r.top<-.5||r.bottom>innerHeight+.5))F.push(p+`"${n}" is outside the screen and the panel does not scroll`);if(el.scrollWidth>el.clientWidth+1&&!/SELECT|INPUT/.test(el.tagName))F.push(p+`text of "${n}" does not fit`)}
 if(scroll&&pan.scrollHeight>pan.clientHeight){pan.scrollTop=0;const f=[...pan.children].find(c=>c.offsetHeight);if(f&&f.getBoundingClientRect().top<pr.top-.5)F.push(p+'top cannot be reached by scrolling')}
 return F}"""

def static_checks():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    m = re.search(r"const VER='([0-9a-z]+)'", s); v = open(os.path.join(ROOT, 'version.txt')).read().strip()
    if not m or m[1] != v: fail(f'version.txt ({v}) and VER in index.html ({m and m[1]}) differ: installed apps would reload for nothing')
    o = re.search(r"var OLDJS='([^']*)'", s); of = os.path.join(ROOT, o[1]) if o and o[1] else ''
    if not os.path.isfile(of): fail('no copy for old phones: run python3 tools/old.py')
    else:
        t = open(of, encoding='utf-8').read(); q = re.search(r'LIST=(\[.*?\])', t, re.S)
        if not re.search(r"VER\w*\s*=\s*['\"]" + v + r"['\"]", t): fail('the copy for old phones has another version: run python3 tools/old.py')
        for f in re.findall(r'"js": ?"ep/([^"]+)"', s):
            if f not in t or not os.path.isfile(os.path.join(ROOT, 'old', f)): fail(f'old phones have no episode file old/{f}: run python3 tools/old.py')
    if re.search(r'<audio|<video', s): fail('an <audio>/<video> tag: the game has effects and voices only, no music')
    listed = set(re.findall(r"[\w./-]+\.(?:mp3|m4a|ogg|wav|opus)", s)); total = 0
    for d, ds, fs in os.walk(ROOT):
        ds[:] = [x for x in ds if x not in ('.git', 'android', 'tests', 'proto', 'node_modules', 'voice')]
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, ROOT); total += os.path.getsize(p)
            if re.search(r'\.(mp3|m4a|ogg|wav|opus)$', f) and rel not in listed and rel != 'vo.mp3' and not re.match(r'(ep|episodes|voice)/', rel): fail(f'sound file {rel} belongs to no episode (music is not allowed)')
            if re.search(r'\.(jks|keystore)$|^pass\.txt$', f): fail(f'secret file {rel} in the site folder')
            if f.endswith('.js'): s += open(p, encoding='utf-8').read()
    for x in json.loads(re.search(r'const LIST=(\[.*?\]),EPISODES', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read(), re.S)[1]):
        t = open(os.path.join(ROOT, x['js']), encoding='utf-8').read(); q = re.search(r"video:'([^']+)'", t)
        if not q: continue
        if not os.path.isfile(os.path.join(ROOT, q[1])): fail(f"episode {x['id']}: video file {q[1]} is missing"); continue
        i = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,codec_type,pix_fmt,width,height,duration,profile', '-of', 'json', os.path.join(ROOT, q[1])], capture_output=True, text=True).stdout or '{}').get('streams', []); w = f"episode {x['id']}: video "
        if len(i) != 1 or i[0].get('codec_name') != 'h264' or i[0].get('pix_fmt') != 'yuv420p': fail(w + f'must be one H.264 yuv420p picture without sound, it has {i}'); continue
        sc = re.search(r"wrong:'([ab])',scare:([\d.]+),", t); sm = lambda x: sum(float(d) for d in re.findall(r'\{d:([\d.]+),', x)); tm, tb = re.split(r'\],a:\[', t[t.index('return{i:['):], maxsplit=1)
        if not sc: fail(f"episode {x['id']}: no wrong choice (wrong:'b',scare:seconds): the rule since 26.12.2026")
        elif float(sc[2]) < sm(tm) + 12.5: fail(f"episode {x['id']}: the scare begins at {sc[2]} s, inside the film or the question (they need {sm(tm) + 12.5:.1f} s)")
        ln = float(sc[2]) + sm(tb) if sc else sm(tm)
        if abs(float(i[0]['duration']) - ln) > .2: fail(w + f"lasts {i[0]['duration']} s, the shots {ln:.2f} s")
        h = open(os.path.join(ROOT, q[1]), 'rb').read(2 ** 20)
        if h.find(b'moov') < 0 or 0 < h.find(b'mdat') < h.find(b'moov'): fail(w + 'the index is at the end of the file: encode with -movflags +faststart')
        if os.path.getsize(os.path.join(ROOT, q[1])) > 60e6: fail(w + 'is over 60 MB')
    if total > 700e6: fail(f'the site is {total / 1e6:.0f} MB, GitHub Pages allows 1 GB')
    return s

def words_ok(where, text):
    if not LETTERS.match(text): fail(f'{where}: letters that are not Azerbaijani in "{text}": ' + ' '.join(sorted({f"{c}(U+{ord(c):04X})" for c in text if not LETTERS.match(c)})))
    if FORBIDDEN.search(text): fail(f'{where}: forbidden word in "{text}"')

async def main():
    static_checks(); stage('files checked')
    class Q(http.server.ThreadingHTTPServer): daemon_threads = True
    class HH(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
        def log_message(self, *a): pass
    srv = Q(('127.0.0.1', 0), HH); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = f'http://127.0.0.1:{srv.server_port}/'
    votes, asked, now = [], [], [0]
    names = ['Test Bir', 'Test İki'] + [f'Uzunadlı Əməkdaş{k}'[:16] for k in range(10, 34)]
    async def server(r):
        fn = r.request.url.rsplit('/', 1)[-1].split('?')[0]; b = json.loads(r.request.post_data or '{}'); asked.append(fn)
        if fn == 'save_vote': votes.append(b)
        rep = {'team_list': [{'name': n, 'taken': n == 'Test Bir'} for n in names] if b.get('p_code') == 'test' else None, 'claim_player': {'token': 'x'} if b.get('p_pin') == '1234' else {'error': 'pin'},
               'register_player': {'error': 'exists'}, 'save_vote': True, 'episode_results': {'a': names[:14], 'b': names[14:]} if b.get('p_episode') == now[0] else {'a': ['BAŞQA SERİYA'], 'b': []}, 'my_votes': {}}.get(fn, None)
        await r.fulfill(status=200, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*'}, content_type='application/json', body=json.dumps(rep))
    async def page_(r):
        s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        if 'window.otaq=' not in s: fail('window.otaq= not found in index.html: the check cannot look inside'); 
        await r.fulfill(body=s.replace('nextEp=()=>LIST', 'nextEp=()=>window.SOLO?undefined:LIST', 1).replace('window.otaq=', HOOK + 'window.otaq=', 1), content_type='text/html; charset=utf-8')
    async def outside(r):
        h = r.request.url
        if h.startswith(U): await r.fallback()
        elif re.match(r'https://fonts\.(googleapis|gstatic)\.com/', h): await r.continue_()
        else: fail('the page asks a foreign address: ' + h[:90]); await r.abort()
    n = 0; deep = []; small = {}   # the test browser has no H.264: the same picture, small, in VP9, made beforehand
    for f in sorted(os.listdir(os.path.join(ROOT, 'ep')), reverse=True):
        if f.endswith('.mp4') and len(small) < 6:
            o = tempfile.mkdtemp() + '/v.mp4'; BEAT[0] = time.time(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(ROOT, 'ep', f), '-vf', 'scale=144:-2,fps=12', '-c:v', 'libvpx-vp9', '-deadline', 'realtime', '-cpu-used', '8', '-b:v', '150k', o], check=True); small[f] = open(o, 'rb').read()
    if small: stage(f'{len(small)} films prepared for the test browser')
    async def film(r):
        f = r.request.url.rsplit('/', 1)[-1].split('?')[0]
        if f not in small: return await r.fulfill(body=next(iter(small.values()), b''), content_type='video/mp4')
        await r.fulfill(body=small[f], content_type='video/mp4')
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])
        async def new(w, h):
            c = await b.new_context(viewport={'width': w, 'height': h}); BEAT[0] = time.time(); await c.add_init_script(PROBE); g = await c.new_page()
            await g.route('**/*', outside); await g.route(re.compile(r'/ep/.*\.mp4'), film); await g.route(re.compile(r'supabase\.co/'), server); await g.route(re.compile(re.escape(U) + r'(index\.html)?(\?.*)?$'), page_)
            g.on('pageerror', lambda e: fail('page error: ' + str(e)[:200])); g.on('console', lambda m: fail('console error: ' + m.text[:200]) if m.type == 'error' and 'fonts.g' not in (m.location or {}).get('url', '') else None)
            await g.goto(U)
            try: await g.wait_for_function('window.__T', timeout=25000)
            except Exception: fail('the game did not start (script error on load)'); return None
            return g
        g = await new(390, 844)
        if g:
            own = await g.evaluate("()=>{const f=document.createElement('iframe');document.body.append(f);const k=Object.keys(f.contentWindow);f.remove();return[...k,'otaq','EPISODE','OLDJS','OLD','appAway']}") + re.findall(r'function (\w+)\(', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())   # functions of the engine are visible too
            for x in await g.evaluate("async()=>{const r=[];for(const x of __T.list())try{await __T.load1(x.id)}catch(e){r.push(x.id)}return r}"): fail(f'episode {x} does not load: a mistake in story.js, see the page error')
            if FAILS: raise Exception('an episode is broken')
            await g.evaluate('__T.load()'); n = await g.evaluate('__T.eps().length'); texts = set(); ids = await g.evaluate('__T.eps().map(e=>e.id)')
            # over 30 episodes: the first, the newest three, every one that is not published yet and 25 others, different ones each time
            pubd = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:index.html'], capture_output=True, text=True).stdout if os.path.exists(os.path.join(ROOT, '.git')) else ''
            js = {x['id']: x['js'] for x in await g.evaluate('__T.list()')}
            deep = list(range(n)) if n <= 30 or '--all' in sys.argv else sorted({0, n - 3, n - 2, n - 1} | {k for k in range(n) if pubd and js[ids[k]] not in pubd} | {(int(time.time()) + m * n // 25) % n for m in range(25)})
            if len(deep) < n: print(f'{len(deep)} of {n} episodes are looked at closely, all of them: python3 tests/check.py --all')
            for k in deep:
                e = await g.evaluate('k=>{const e=__T.eps()[k];return e.id}', k); tag = f'episode {e}: '
                await g.evaluate("k=>{const e=__T.eps()[k];window.__txt=[e.title,e.note,e.question,...Object.values(e.choices||{}),...Object.values(e.ends||{}),...Object.values(e.chars||{})].map(String)}", k); [words_ok(tag + 'text', x) for x in await g.evaluate('__txt')]
                full = '--all' in sys.argv or n - k <= 3   # the newest three in full, older ones without the slow drawing
                await g.evaluate("k=>{__USE.past.clear();__USE.bad.clear();__T.setMe('Test');localStorage.removeItem('mh-done');return __T.use(__T.eps()[k])}", k)
                asks = sorted(x for x in await g.evaluate('[...__USE.past]') if isinstance(x, int)); combos = [()]
                if asks: combos = list(itertools.product((None, 'a', 'b'), repeat=len(asks)))
                if len(combos) > 27: combos = [tuple(x if j == m else None for j in range(len(asks))) for m in range(len(asks)) for x in 'ab'] + [(x,) * len(asks) for x in 'ab']
                for co in combos:   # the story after every earlier choice; "never chose" is the main pass below
                    if not any(co): continue
                    how = ', '.join(f'past({m})={v}' for m, v in zip(asks, co)) + ': '
                    await g.evaluate("d=>{__T.setMe('Test');localStorage.setItem('mh-done',JSON.stringify({Test:d}))}", {str(m): v for m, v in zip(asks, co) if v})
                    try:
                        d = await g.evaluate(DATA, [k, False]); [fail(tag + how + x) for x in d['F']]
                        for x in await g.evaluate(WATCH, k): fail(tag + how + x)
                        r = await g.evaluate(RENDER, [k, False]); [fail(tag + how + x) for x in r['F'][:6]]; texts |= {(tag + how + 'picture', x) for x in r['texts']}
                        BEAT[0] = time.time()
                    except Exception as x: fail(tag + how + str(x).split(chr(10))[0][:200])
                if len(combos) > 1: stage(f'{tag}{len(combos) - 1} other pasts checked, past{asks}')
                await g.evaluate("localStorage.removeItem('mh-done')")
                await g.evaluate("__T.setMe('Test')"); d = await g.evaluate(DATA, [k, True]); [fail(tag + x) for x in d['F']]; [warn(tag + x) for x in d['W'] if n - k == 1 or '--all' in sys.argv]
                stage(f"{tag}{d['n']} shots, seconds {d['len']}, sound {d['info']}")
                broken = any('unknown' in x or 'length is' in x or 'amb must' in x for x in d['F'])
                for x in await g.evaluate(WATCH, k): fail(tag + x)
                stage(tag + 'watched with a fast clock')
                r = await g.evaluate(RENDER, [k, full]); [fail(tag + x) for x in r['F'][:12]]; texts |= {(tag + 'picture', x) for x in r['texts']}; stage(f"{tag}{r['c']} pictures drawn")
                vo = await g.evaluate("k=>Object.entries(__T.eps()[k].VO).map(([i,v])=>[i,v.w.map(w=>w[1]).join(' ')])", k); texts |= {(f'{tag}voice {i}', x) for i, x in vo}
            for x in await g.evaluate("o=>Object.keys(window).filter(k=>!o.includes(k)&&!/^__/.test(k))", own): fail(f'a story makes the global variable "{x}": const or let is missing')
            html = await g.evaluate("[...document.querySelectorAll('#stage *')].flatMap(e=>[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data.trim()).concat(e.getAttribute('aria-label')||[])).filter(x=>x&&!x.startsWith('Test'))")
            texts |= {('page', x) for x in html}
            for w, x in sorted(texts):
                if x != 'Wwwwwwwwwwwwwwww': words_ok(w, x)
            # sounds really run
            bad = await g.evaluate("async()=>{const T=__T,F=[];T.audio();await new Promise(r=>setTimeout(r,500));let c=0;const P=AudioScheduledSourceNode.prototype,B=AudioBufferSourceNode.prototype,p0=P.start,b0=B.start;P.start=function(...a){c++;return p0.apply(this,a)};B.start=function(...a){c++;return b0.apply(this,a)};for(const k in T.S)try{c=0;T.S[k]();if(!c)F.push('sound '+k+' is silent')}catch(x){F.push('sound '+k+': '+x.message)}return F}"); [fail(x) for x in bad]; stage('sounds and texts checked')
            await g.context.close()
        g = await new(1366, 768) if n else None
        if g:
            await g.evaluate('__T.load()')
            for k in range(max(0, n - 3), n): r = await g.evaluate(RENDER, [k, False]); [fail(f'wide screen, episode {ids[k]}: {x}') for x in r['F'][:6]]
            await g.context.close(); stage('wide screen drawn')
        # a person plays: code, wrong PIN, PIN, start, menu, resume, A, end, other choice, end, menu, reload
        for k in sorted({0, n - 1}) if n else []:
          g = await new(390, 844); votes.clear()
          if not g: break
          now[0] = await g.evaluate('k=>__T.load().then(()=>__T.eps()[k].id)', k)
          try:
            J = lambda q, i, x: g.evaluate('([q,i,x])=>{otaq.at(q,i,x);__T.setPaused(false)}', [q, i, x]); st = lambda: g.evaluate('__T.st()'); g.set_default_timeout(25000)
            await g.fill('#code', 'wrong'); await g.click('#enter'); await g.wait_for_function("err.textContent!==''")
            await g.fill('#code', ' TƏST '); await g.click('#enter'); await g.wait_for_selector('#who'); await g.evaluate('k=>__T.load().then(()=>__T.use(__T.eps()[k]))', k); await g.select_option('#who', 'Test Bir')
            if await g.is_visible('#ep'): await g.select_option('#ep', str(await g.evaluate('k=>__T.eps()[k].id', k)))
            await g.fill('#pin', '0000'); await g.click('#go'); await g.wait_for_function("err2.textContent.includes('PIN')")
            await g.fill('#pin', '1234'); await g.click('#go'); await g.wait_for_selector('#menu', state='visible')
            try: await g.wait_for_function("__T.st().t>.2")
            except Exception: pass
            a = await st()
            if a['mode'] != 'play' or not a['t'] > .2: fail(f'the episode does not run after «Başla»: {a}')
            ln = await g.evaluate('k=>__T.eps()[k].seq.i.length', k); mid = ln // 2
            await J('i', mid, .7); await g.wait_for_timeout(250); await g.click('#menu'); s = await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))")
            if not await g.is_visible('#cont'): fail('no «Davam et» after leaving to the menu')
            a = await g.evaluate("new Promise((y,n)=>{cont.click();setTimeout(()=>n(Error('«Davam et» does nothing')),30000);const f=()=>__T.st().mode==='play'?y(__T.st()):requestAnimationFrame(f);f()})")   # read at the first frame: a slow computer must not look like a jump
            if a['i'] != mid or abs(a['t'] - s['t']) > .6: fail(f"resumed at shot {a['i']} t={a['t']:.2f}, left at {s['i']} t={s['t']:.2f}")
            await g.click('#pause'); await g.wait_for_selector('#hold', state='visible'); await g.click('#hold')
            await J('i', ln - 1, .1); await g.evaluate('k=>{const s=__T.eps()[k].seq.i.at(-1);__T.step(s.d)}', k); await g.wait_for_selector('#ask', state='visible'); await g.wait_for_timeout(450)
            if not await g.evaluate("k=>{const c=__T.eps()[k];return a.textContent.includes(c.choices.a)&&b.textContent.includes(c.choices.b)&&document.querySelector('#ask h2').textContent===c.question}", k): fail('the question screen shows texts of another episode')
            await g.click('#a')
            await g.wait_for_timeout(200); a = await st()
            if a['q'] != 'a': fail(f'choice A leads to {a}')
            if a['V'] and a['V'] == await g.evaluate('k=>__T.eps()[k].ask', k): fail('the voice of the question goes on after the choice')
            wr = await g.evaluate('k=>__T.eps()[k].wrong||""', k)
            async def good(q):   # the last episode: the ending of the right choice is played before the end screen
                if await g.evaluate('([k,q])=>!!__T.eps()[k].seq[q].length', [k, q]):
                    await g.wait_for_timeout(300); z = await st()
                    if z['mode'] != 'play' or z['q'] != q: fail(f'the ending of the right choice does not start: {z}')
                    await g.evaluate('([k,q])=>{const s=__T.eps()[k].seq[q];otaq.at(q,s.length-1,.1);__T.setPaused(false);__T.step(s.at(-1).d)}', [k, q])
            async def lost(q):   # the wrong choice: scare, lose screen with the right choice, then the story goes on
                await g.evaluate('([k,q])=>{const s=__T.eps()[k].seq[q];otaq.at(q,s.length-1,.1);__T.setPaused(false);__T.step(s.at(-1).d)}', [k, q]); await g.wait_for_selector('#fix', state='visible'); tx = await g.inner_text('#end')
                if 'Uduzdunuz, başqa seçimlə davam edin:' not in ' '.join(tx.split()) or not await g.evaluate("([k,q])=>fix.lastChild.data===__T.eps()[k].choices[q==='a'?'b':'a']&&fix.firstChild.textContent===(q==='a'?'B':'A')", [k, q]): fail(f'lose screen shows: {tx}')
                for z in ('#res', '#other', '#again', '#menu'):
                    if await g.is_visible(z): fail(f'{z} on the lose screen')
                await g.click('#fix'); await good('b' if q == 'a' else 'a'); await g.wait_for_selector('#end', state='visible'); await g.wait_for_selector('#res', state='visible')
                if await g.is_visible('#fix') or not (await g.inner_text('#ch')).startswith('B:' if q == 'a' else 'A:'): fail('after the lose screen the story does not go on with the right choice')
            if wr == 'a': await lost('a')
            elif wr or await g.evaluate('k=>!__T.eps()[k].seq.a.length', k):   # a film: the end screen at once (or after its own ending)
                await good('a')
                await g.wait_for_selector('#end', state='visible'); await g.wait_for_selector('#res', state='visible')
                if await g.is_visible('#other'): fail('«Digər seçimə bax» is offered, but there is nothing to see')
                if 'BAŞQA' in await g.inner_text('#res'): fail('results of another episode are shown')
                if wr == 'b': await lost('b')
            for q, nxt in () if wr or await g.evaluate('k=>!__T.eps()[k].seq.a.length', k) else (('a', '#other'), ('b', None)):
                await g.evaluate('([k,q])=>{const s=__T.eps()[k].seq[q];otaq.at(q,s.length-1,.1);__T.setPaused(false);__T.step(s.at(-1).d)}', [k, q]); await g.wait_for_selector('#end', state='visible'); await g.wait_for_selector('#res', state='visible')
                if 'BAŞQA' in await g.inner_text('#res'): fail('results of another episode are shown')
                if nxt: await g.click(nxt); await g.wait_for_timeout(200); a = await st(); a['q'] == 'b' or fail(f'«Digər seçimə bax» leads to {a}')
            if len(votes) != 1 or votes[0].get('p_choice') != 'a' or votes[0].get('p_token') != 'x' or votes[0].get('p_episode') != await g.evaluate('k=>__T.eps()[k].id', k): fail(f'votes sent: {votes}')
            await g.click('#again'); await g.wait_for_selector('#start', state='visible')
            if await g.is_visible('#ep'): await g.select_option('#ep', str(await g.evaluate('k=>__T.eps()[k].id', k)))
            await g.click('#go'); await g.wait_for_selector('#menu', state='visible'); await J('i', mid, .5); await g.wait_for_timeout(150); await g.reload(); await g.wait_for_selector('#cont', state='visible')
            stage(f'episode {ids[k]} played like a person')
          except Exception as x: fail(f'episode {ids[k]}: playing through stopped: ' + str(x).split('\n')[0][:200] + ' | state ' + str(await g.evaluate('__T.st()')))
          await g.context.close()
        g = await new(390, 844) if n else None
        if g:
          await g.evaluate('__T.load()')
          for w, h in SIZES:
            await g.set_viewport_size({'width': w, 'height': h})
            for k in deep:
                await g.evaluate('k=>{const e=__T.eps()[k];return __T.use(e).then(()=>__T.setSeq(e.seq.i))}', k)
                for x in await g.evaluate(LAYOUT, [k, w, h]): fail(f'episode {ids[k]}: {x}')
            async def pan(name, js):
                await g.evaluate(js); [fail(x) for x in await g.evaluate(PANEL, [name, w, h])]
            await pan('code screen', "()=>{__T.hush();__T.show('start');pickme.hidden=true;gate.hidden=false;err.textContent='İnternet bağlantısı yoxdur. Yenidən cəhd et.'}")
            await pan('name screen', "()=>{gate.hidden=true;pickme.hidden=false;newbox.hidden=pinbox.hidden=cont.hidden=inst.hidden=false;pint.textContent='Özün üçün 4 rəqəmli PIN yarat və yadda saxla';err2.textContent='Çox səhv cəhd oldu. 10 dəqiqə sonra yenidən yoxla.';inst.textContent='iPhone-a quraşdır: Safari-də «Paylaş» düyməsinə bas, sonra «Ana ekrana əlavə et» seç.'}")
            await pan('question', "()=>__T.show('ask')")
            await pan('end screen', "n=>{__T.show('end');ch.textContent='A: Nərmin telefonu götürdü.';res.hidden=false;ra.lastElementChild.textContent=rb.lastElementChild.textContent='%s'}" % ', '.join(names[:15]))
          stage('layout checked on 5 screens'); await g.context.close()
        await b.close()
    srv.shutdown()

try: asyncio.run(main())
except Exception as x: fail(f'the check itself stopped: {type(x).__name__}: {str(x)[:300]}')
for w in WARNS: print('WARN', w)
for f in FAILS: print('FAIL', f)
print(f'{"BROKEN, do not publish" if FAILS else "OK"}: {len(FAILS)} failures, {len(WARNS)} warnings, {time.time() - T0:.0f} s')
sys.exit(1 if FAILS else 0)
