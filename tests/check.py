#!/usr/bin/env python3
"""Mərkəz Horror: automatic check, run before every publish.   python3 tests/check.py [folder with index.html]
Exit code 0 = may be published, 1 = something is broken. Never touches the live database: every server reply is a stub.
FAIL blocks publishing, WARN is only shown. Needs: pip install playwright && playwright install chromium"""
import asyncio, http.server, json, os, re, sys, threading, time
from playwright.async_api import async_playwright

ROOT = os.path.abspath(next((a for a in sys.argv[1:] if a[0] != '-'), None) or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
T0 = time.time()
FAILS, WARNS = [], []
def fail(m): FAILS.append(m) if m not in FAILS else None
def warn(m): WARNS.append(m) if m not in WARNS else None
def stage(m): print(f'[{time.time() - T0:5.1f}s] {m}', flush=True)

SIZES = [(320, 568), (390, 844), (820, 1180), (1366, 768), (1920, 1080)]
# text rules: Azerbaijani letters only (Cyrillic look-alikes are caught), words that must never appear
LETTERS = re.compile(r"[A-Za-zÇçƏəĞğIıİiÖöŞşÜü0-9\s.,:;!?…«»()\-–—/|+'’’%]*$")
FORBIDDEN = re.compile(r'pasi[ye]*nt|xəstə|musiqi', re.I)

# Puts the game's private variables on window.__T. A future EPISODES list is used when it exists, else today's single episode.
HOOK = r"""
window.__T={
 eps:()=>typeof EPISODES!=='undefined'?EPISODES.sort((a,b)=>a.id-b.id):[{id:EP,audio:'vo.mp3?v='+VER,VO,seq:SEQ,ask:'n7',vote:['a','b']}],
 load:async()=>{if(typeof loadAll!=='undefined')await loadAll()},use:async e=>{if(typeof useEpisode!=='undefined')await useEpisode(e.id)},
 S,VER,show,shot,step,draw,captions,hush,say,spot,setSeq(q){seq=q},setMe(n){me=n},setPaused(p){paused=p},setPick(p){pick=p},
 st:()=>({mode,i,t,paused,pick,tl,V:V&&V.id,q:Object.keys(SEQ).find(k=>SEQ[k]===seq)}),TAG,audio,voices};
"""
PROBE = r"""(()=>{ // catches numbers that canvas swallows silently (NaN) and texts painted on the canvas
 const P=CanvasRenderingContext2D.prototype,X=window.__X={bad:[],texts:new Set(),depth:0,on:false};
 for(const k of Object.getOwnPropertyNames(P)){const d=Object.getOwnPropertyDescriptor(P,k);
  if(typeof d.value==='function'&&k!=='constructor'){P[k]=function(...a){if(X.on){
    for(const v of a)if(typeof v==='number'&&!Number.isFinite(v)||v===undefined)X.bad.push(k+'('+a.map(String).join().slice(0,70)+')');
    if(k==='save')X.depth++;if(k==='restore')X.depth--;if(k==='fillText')X.texts.add(String(a[0]))}return d.value.apply(this,a)}}
  else if(d.set&&/Style$|^lineWidth$|^globalAlpha$|^font$/.test(k))Object.defineProperty(P,k,{...d,set(v){if(X.on&&(typeof v==='number'&&!Number.isFinite(v)||v===undefined||/NaN|undefined|Infinity/.test(String(v))))X.bad.push(k+'='+v);d.set.call(this,v)}})}
})()"""

DATA = r"""async e0=>{ // integrity of one episode: voices, words, shots, chain of voices, sound file
 const T=__T,e=T.eps()[e0],F=[],W=[],VO=e.VO,n=x=>typeof x==='number'&&Number.isFinite(x);await T.use(e);
 for(const k of['rev','title','note','question','ask'])if(typeof e[k]!=='string'||!e[k])F.push(k+' is missing');
 for(const[k,x,m]of[['title',e.title,40],['note',e.note,90],['question',e.question,60],['choices.a',e.choices?.a,60],['choices.b',e.choices?.b,60],['ends.a',e.ends?.a,90],['ends.b',e.ends?.b,90]])if(typeof x!=='string'||!x)F.push(k+' is missing');else if(x.length>m)F.push(k+` has ${x.length} letters, the limit is ${m}`);
 if(!/^[ab]$/.test(e.timeout))F.push('timeout must be a or b');for(const q of['i','a','b'])if(!e.seq[q])F.push('sequence '+q+' is missing');
 const say={};let prev=null;
 for(const[id,v]of Object.entries(VO)){const p='voice '+id+': ';
  if(!T.TAG[v.k]&&!(e.chars||{})[v.k]&&v.k!=='n')F.push(p+'speaker "'+v.k+'" has no name in TAG');
  if(!n(v.o)||!n(v.d)||v.d<=0)F.push(p+'bad o/d');if(prev&&v.o<prev.o+prev.d-.001)F.push(p+'overlaps the line before it in the sound file');prev=v;
  if(!v.w?.length)F.push(p+'no words');v.w.forEach((w,j)=>{if(!n(w[0])||w[0]<0||w[0]>=v.d)F.push(p+'word "'+w[1]+'" starts outside the line');if(j&&(w[0]<=v.w[j-1][0]))F.push(p+'word "'+w[1]+'" is not later than the word before');if(j&&(w[2]<v.w[j-1][2]||w[2]>v.w[j-1][2]+1))F.push(p+'caption numbers jump at "'+w[1]+'"')});
  if(!/^[0-9]*$/.test(v.e)||Math.abs(v.e.length-v.d*25)>2)F.push(p+'loudness row does not match the length')}
 for(const[q,seq]of Object.entries(e.seq)){if(!Array.isArray(seq)||!seq.length){F.push('sequence '+q+' is empty');continue}
  let at0=0;const line=[];
  seq.forEach((s,k)=>{const p=`shot ${q}${k}: `;
   if(!n(s.d)||s.d<=0)F.push(p+'length is '+s.d);if(typeof s.draw!=='function')F.push(p+'no draw()');
   if(!Array.isArray(s.amb)||s.amb.length!==2||!s.amb.every(n))F.push(p+'amb must be [volume, frequency]');
   for(const x of s.snd||[]){if(!n(x[0]))F.push(p+'sound time is '+x[0]);if(typeof T.S[x[1]]!=='function')F.push(p+'unknown sound "'+x[1]+'"')}
   for(const x of s.vo||[]){if(!VO[x[1]]){F.push(p+'unknown voice "'+x[1]+'"');continue}if(!n(x[0])||x[0]>=s.d)F.push(p+'voice '+x[1]+' starts after the shot has ended');line.push([at0+x[0],x[1],q+k]);say[x[1]]=1}
   if(s.d>5.05)W.push(p+s.d.toFixed(2)+' s, the rule is 2–5 s');if(s.d<1.95)W.push(p+s.d.toFixed(2)+' s, the rule is 2–5 s');at0+=s.d});
  line.forEach((l,k)=>{const end=l[0]+VO[l[1]].d,stop=k+1<line.length?line[k+1][0]:at0;if(end>stop+.02)F.push(`voice ${l[1]} (shot ${l[2]}) is cut ${(end-stop).toFixed(2)} s before its end`)})}
 say[e.ask]=1;for(const id in VO)if(!say[id])W.push('voice '+id+' is never used');if(!VO[e.ask])F.push('voice of the question is missing');
 // sound file against VO
 try{const r=await fetch(e.audio);if(!r.ok)throw Error('HTTP '+r.status);const raw=await r.arrayBuffer(),mb=raw.byteLength/1048576,b=await new OfflineAudioContext(1,1,16000).decodeAudioData(raw),y=b.getChannelData(0),sr=b.sampleRate;
  if(mb>2)W.push('sound file is '+mb.toFixed(1)+' MB');W.info=`${mb.toFixed(2)} MB, ${b.duration.toFixed(1)} s, ${(b.duration*48000*4*b.numberOfChannels/1048576).toFixed(1)} MB in memory`;
  const rms=(a,z)=>{let s=0;a=a|0;z=Math.min(z|0,y.length);for(let i=a;i<z;i++)s+=y[i]*y[i];return Math.sqrt(s/Math.max(1,z-a))};
  for(const[id,v]of Object.entries(VO)){if(v.o+v.d>b.duration+.02){F.push(`voice ${id} ends at ${(v.o+v.d).toFixed(2)} s, the sound file has ${b.duration.toFixed(2)} s`);continue}
   const E=[...v.e].map(Number),R=E.map((_,i)=>rms((v.o+i/25)*sr,(v.o+(i+1)/25)*sr)),m=a=>a.reduce((x,z)=>x+z,0)/a.length,me=m(E),mr=m(R);let c=0,p=0,q=0;E.forEach((x,i)=>{c+=(x-me)*(R[i]-mr);p+=(x-me)**2;q+=(R[i]-mr)**2});const k=c/Math.sqrt(p*q||1);
   if(!(k>.85))F.push(`voice ${id} is not at its place in the sound file (match ${k.toFixed(2)}, must be over 0.85): vo.mp3 and VO are from different builds`);
   else if(v.k==='n'){ // the narrator whispers: no steady pitch
    const mx=Math.max(...R),sc=[],L=sr*.04|0;R.forEach((x,i)=>{if(x<.3*mx)return;const a=(v.o+i/25)*sr|0;if(a+2*L>y.length)return;let best=0;for(let l=sr/400|0;l<sr/80;l+=2){let u=0,w=0,z=0;for(let j=0;j<L;j+=2){const g=y[a+j],h=y[a+j+l];u+=g*h;w+=g*g;z+=h*h}best=Math.max(best,u/Math.sqrt(w*z+1e-12))}sc.push(best)});sc.sort((a,b)=>a-b);const med=sc[sc.length>>1];if(med>.85)F.push(`voice ${id}: the narrator is not whispering (steadiness of pitch ${med.toFixed(2)}, a whisper is under 0.65)`);else if(med>.65)W.push(`voice ${id}: listen to it, the narrator whispers only partly (${med.toFixed(2)}, a whisper is under 0.65)`)}}
 }catch(x){F.push('sound file '+e.audio+': '+x.message)}
 return{F,W,info:W.info,len:Object.fromEntries(Object.entries(e.seq).map(([k,s])=>[k,+s.reduce((a,x)=>a+x.d,0).toFixed(1)])),n:Object.values(e.seq).reduce((a,s)=>a+s.length,0)}}"""

RENDER = r"""async([e0,dense])=>{ // every shot at many moments, no exception, no NaN, save/restore in balance
 const T=__T,X=__X,e=T.eps()[e0],F=[];await T.use(e);let c=0;T.setMe('Wwwwwwwwwwwwwwww');T.setPaused(true);
 for(const[q,seq]of Object.entries(e.seq)){T.setSeq(seq);T.show('play');
  for(let k=0;k<seq.length;k++){const s=seq[k],d=s.d,ts=dense?[0,.001,.05,.2,.41,.9,1.3,2.05,2.6,3.35,4.3,d*.5,d*.8,d-.02,d,d+.5]:[0,d*.5,d];
   for(const t of ts){X.on=true;X.bad.length=0;X.depth=0;try{T.hush();T.shot(k);const v=(s.vo||[]).find(v=>v[0]<=t);if(v)T.say(v[1],t-v[0]);
     if(t<=d)T.draw();s.draw(t);c++;if(X.bad.length)F.push(`shot ${q}${k} t=${t.toFixed(2)}: bad number in ${X.bad[0]}`);if(X.depth)F.push(`shot ${q}${k} t=${t.toFixed(2)}: ${X.depth} save() without restore()`)}
    catch(x){F.push(`shot ${q}${k} t=${t.toFixed(2)}: ${x.name}: ${x.message}`)}X.on=false}}
   await new Promise(r=>setTimeout(r))}
 for(const m of['start','end']){X.on=true;X.bad.length=0;T.show(m);try{T.draw();if(X.bad.length)F.push(m+' screen: '+X.bad[0])}catch(x){F.push(m+' screen: '+x.message)}X.on=false}
 T.hush();return{F:[...new Set(F)],c,texts:[...X.texts]}}"""

WATCH = r"""async e0=>{ // watches the whole episode with a fast clock: every word must light up once
 const T=__T,e=T.eps()[e0],F=[];await T.use(e);const cap=document.getElementById('cap'),lit={};T.setPaused(true);T.setMe('Test');
 for(const[q,seq]of Object.entries(e.seq)){T.setSeq(seq);T.show('play');T.shot(0);T.setPick(q);let n=0,lim=seq.reduce((a,s)=>a+s.d,0)+20;
  try{while(T.st().mode==='play'&&n++<lim*50){T.step(1/50);const id=T.st().V,o=cap.querySelector('.on');if(id&&o)(lit[id]??=new Set).add(+o.id.slice(1))}}catch(x){F.push(`playing ${q}, shot ${T.st().i}: ${x.message}`)}
  if(T.st().mode==='play')F.push('sequence '+q+' never ends');const want=q==='i'?'ask':'end';if(T.st().mode!==want)F.push(`after ${q} the screen is ${T.st().mode}, not ${want}`);
  if(q==='i')for(let k=0;k<250&&T.st().mode==='ask';k++){T.step(1/50);const id=T.st().V,o=cap.querySelector('.on');if(id&&o)(lit[id]??=new Set).add(+o.id.slice(1))}}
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
    if re.search(r'<audio|<video', s): fail('an <audio>/<video> tag: the game has effects and voices only, no music')
    listed = set(re.findall(r"[\w./-]+\.(?:mp3|m4a|ogg|wav|opus)", s)); total = 0
    for d, ds, fs in os.walk(ROOT):
        ds[:] = [x for x in ds if x not in ('.git', 'android', 'tests', 'proto', 'node_modules', 'voice')]
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, ROOT); total += os.path.getsize(p)
            if re.search(r'\.(mp3|m4a|ogg|wav|opus)$', f) and rel not in listed and rel != 'vo.mp3' and not re.match(r'(ep|episodes|voice)/', rel): fail(f'sound file {rel} belongs to no episode (music is not allowed)')
            if re.search(r'\.(jks|keystore)$|^pass\.txt$', f): fail(f'secret file {rel} in the site folder')
            if f.endswith('.js'): s += open(p, encoding='utf-8').read()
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
    votes, asked = [], []
    names = ['Test Bir', 'Test İki'] + [f'Uzunadlı Əməkdaş{k}'[:16] for k in range(10, 34)]
    async def server(r):
        fn = r.request.url.rsplit('/', 1)[-1].split('?')[0]; b = json.loads(r.request.post_data or '{}'); asked.append(fn)
        if fn == 'save_vote': votes.append(b)
        rep = {'team_list': [{'name': n, 'taken': n == 'Test Bir'} for n in names] if b.get('p_code') == 'test' else None, 'claim_player': {'token': 'x'} if b.get('p_pin') == '1234' else {'error': 'pin'},
               'register_player': {'error': 'exists'}, 'save_vote': True, 'episode_results': {'a': names[:14], 'b': names[14:]}, 'my_votes': {}}.get(fn, None)
        await r.fulfill(status=200, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*'}, content_type='application/json', body=json.dumps(rep))
    async def page_(r):
        s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
        if 'window.otaq=' not in s: fail('window.otaq= not found in index.html: the check cannot look inside'); 
        await r.fulfill(body=s.replace('window.otaq=', HOOK + 'window.otaq=', 1), content_type='text/html; charset=utf-8')
    async def outside(r):
        h = r.request.url
        if h.startswith(U): await r.fallback()
        elif re.match(r'https://fonts\.(googleapis|gstatic)\.com/', h): await r.continue_()
        else: fail('the page asks a foreign address: ' + h[:90]); await r.abort()
    n = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])
        async def new(w, h):
            c = await b.new_context(viewport={'width': w, 'height': h}); await c.add_init_script(PROBE); g = await c.new_page()
            await g.route('**/*', outside); await g.route(re.compile(r'supabase\.co/'), server); await g.route(re.compile(re.escape(U) + r'(index\.html)?(\?.*)?$'), page_)
            g.on('pageerror', lambda e: fail('page error: ' + str(e)[:200])); g.on('console', lambda m: fail('console error: ' + m.text[:200]) if m.type == 'error' and 'fonts.g' not in (m.location or {}).get('url', '') else None)
            await g.goto(U)
            try: await g.wait_for_function('window.__T', timeout=8000)
            except Exception: fail('the game did not start (script error on load)'); return None
            return g
        g = await new(390, 844)
        if g:
            await g.evaluate('__T.load()'); n = await g.evaluate('__T.eps().length'); texts = set()
            for k in range(n):
                full = '--all' in sys.argv or n - k <= 3   # the newest three in full, older ones without the slow drawing
                e = await g.evaluate('k=>{const e=__T.eps()[k];return e.id}', k); tag = f'episode {e}: '
                await g.evaluate("k=>{const e=__T.eps()[k];window.__txt=[e.title,e.note,e.question,...Object.values(e.choices||{}),...Object.values(e.ends||{}),...Object.values(e.chars||{})].map(String)}", k); [words_ok(tag + 'text', x) for x in await g.evaluate('__txt')]
                for p in 'ab':   # the story after every earlier choice; the last pass below is "never chose"
                    await g.evaluate("p=>{__T.setMe('Test');localStorage.setItem('mh-done',JSON.stringify({Test:Object.fromEntries(Array.from({length:500},(_,i)=>[i+1,p]))}))}", p)
                    try:
                        d = await g.evaluate(DATA, k); [fail(f'{tag}after choice {p}: {x}') for x in d['F']]
                        for x in await g.evaluate(WATCH, k): fail(f'{tag}after choice {p}: {x}')
                    except Exception as x: fail(f'{tag}after choice {p}: ' + str(x).split(chr(10))[0][:200])
                await g.evaluate("localStorage.removeItem('mh-done')")
                d = await g.evaluate(DATA, k); [fail(tag + x) for x in d['F']]; [warn(tag + x) for x in d['W']]
                stage(f"{tag}{d['n']} shots, seconds {d['len']}, sound {d['info']}")
                broken = any('unknown' in x or 'length is' in x or 'amb must' in x for x in d['F'])
                for x in await g.evaluate(WATCH, k): fail(tag + x)
                stage(tag + 'watched with a fast clock')
                r = await g.evaluate(RENDER, [k, full]); [fail(tag + x) for x in r['F'][:12]]; texts |= {(tag + 'picture', x) for x in r['texts']}; stage(f"{tag}{r['c']} pictures drawn")
                vo = await g.evaluate("k=>Object.entries(__T.eps()[k].VO).map(([i,v])=>[i,v.w.map(w=>w[1]).join(' ')])", k); texts |= {(f'{tag}voice {i}', x) for i, x in vo}
            html = await g.evaluate("[...document.querySelectorAll('#stage *')].flatMap(e=>[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data.trim()).concat(e.getAttribute('aria-label')||[])).filter(x=>x&&!x.startsWith('Test'))")
            texts |= {('page', x) for x in html}
            for w, x in sorted(texts):
                if x != 'Wwwwwwwwwwwwwwww': words_ok(w, x)
            # sounds really run
            bad = await g.evaluate("async()=>{const T=__T,F=[];T.audio();for(const k in T.S)try{T.S[k]()}catch(x){F.push('sound '+k+': '+x.message)}return F}"); [fail(x) for x in bad]; stage('sounds and texts checked')
            await g.context.close()
        g = await new(1366, 768) if n else None
        if g:
            await g.evaluate('__T.load()')
            for k in range(max(0, n - 3), n): r = await g.evaluate(RENDER, [k, False]); [fail(f'wide screen, episode {k + 1}: {x}') for x in r['F'][:6]]
            await g.context.close(); stage('wide screen drawn')
        # a person plays: code, wrong PIN, PIN, start, menu, resume, A, end, other choice, end, menu, reload
        for k in sorted({0, n - 1}) if n else []:
          g = await new(390, 844); votes.clear()
          if not g: break
          try:
            J = lambda q, i, x: g.evaluate('([q,i,x])=>{otaq.at(q,i,x);__T.setPaused(false)}', [q, i, x]); st = lambda: g.evaluate('__T.st()'); g.set_default_timeout(9000)
            await g.fill('#code', 'wrong'); await g.click('#enter'); await g.wait_for_function("err.textContent!==''")
            await g.fill('#code', ' TƏST '); await g.click('#enter'); await g.wait_for_selector('#who'); await g.evaluate('k=>__T.load().then(()=>__T.use(__T.eps()[k]))', k); await g.select_option('#who', 'Test Bir')
            if await g.is_visible('#ep'): await g.select_option('#ep', str(await g.evaluate('k=>__T.eps()[k].id', k)))
            await g.fill('#pin', '0000'); await g.click('#go'); await g.wait_for_function("err2.textContent.includes('PIN')")
            await g.fill('#pin', '1234'); await g.click('#go'); await g.wait_for_selector('#menu', state='visible'); await g.wait_for_timeout(900); a = await st()
            if a['mode'] != 'play' or not a['t'] > .2: fail(f'the episode does not run after «Başla»: {a}')
            ln = await g.evaluate('k=>__T.eps()[k].seq.i.length', k); mid = ln // 2
            await J('i', mid, .7); await g.wait_for_timeout(250); await g.click('#menu'); s = await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))")
            if not await g.is_visible('#cont'): fail('no «Davam et» after leaving to the menu')
            await g.click('#cont'); await g.wait_for_selector('#menu', state='visible'); a = await st()
            if a['i'] != mid or abs(a['t'] - s['t']) > .6: fail(f"resumed at shot {a['i']} t={a['t']:.2f}, left at {s['i']} t={s['t']:.2f}")
            await g.click('#pause'); await g.wait_for_selector('#hold', state='visible'); await g.click('#hold')
            await J('i', ln - 1, .1); await g.evaluate('k=>{const s=__T.eps()[k].seq.i.at(-1);__T.step(s.d)}', k); await g.wait_for_selector('#ask', state='visible'); await g.wait_for_timeout(450); await g.click('#a')
            await g.wait_for_timeout(200); a = await st()
            if a['q'] != 'a': fail(f'choice A leads to {a}')
            for q, nxt in (('a', '#other'), ('b', None)):
                await g.evaluate('([k,q])=>{const s=__T.eps()[k].seq[q];otaq.at(q,s.length-1,.1);__T.setPaused(false);__T.step(s.at(-1).d)}', [k, q]); await g.wait_for_selector('#end', state='visible'); await g.wait_for_selector('#res', state='visible')
                if nxt: await g.click(nxt); await g.wait_for_timeout(200); a = await st(); a['q'] == 'b' or fail(f'«Digər seçimə bax» leads to {a}')
            if len(votes) != 1 or votes[0].get('p_choice') != 'a' or votes[0].get('p_token') != 'x' or votes[0].get('p_episode') != await g.evaluate('k=>__T.eps()[k].id', k): fail(f'votes sent: {votes}')
            await g.click('#again'); await g.wait_for_selector('#start', state='visible')
            if await g.is_visible('#ep'): await g.select_option('#ep', str(await g.evaluate('k=>__T.eps()[k].id', k)))
            await g.click('#go'); await g.wait_for_selector('#menu', state='visible'); await J('i', mid, .5); await g.wait_for_timeout(150); await g.reload(); await g.wait_for_selector('#cont', state='visible')
            stage(f'episode {k + 1} played like a person')
          except Exception as x: fail(f'episode {k + 1}: playing through stopped: ' + str(x).split('\n')[0][:200] + ' | state ' + str(await g.evaluate('__T.st()')))
          await g.context.close()
        g = await new(390, 844) if n else None
        if g:
          await g.evaluate('__T.load()')
          for w, h in SIZES:
            await g.set_viewport_size({'width': w, 'height': h})
            for k in range(n):
                await g.evaluate('k=>{const e=__T.eps()[k];return __T.use(e).then(()=>__T.setSeq(e.seq.i))}', k)
                for x in await g.evaluate(LAYOUT, [k, w, h]): fail(f'episode {k + 1}: {x}')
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
