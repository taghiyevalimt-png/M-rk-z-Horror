#!/usr/bin/env python3
"""Каждая ошибка из проверки 25.12.2026 воспроизводится и должна оставаться исправленной. Живая база не используется.  python3 tests/flow.py"""
import asyncio,http.server,json,os,re,sys,threading,functools
from playwright.async_api import async_playwright
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT));threading.Thread(target=srv.serve_forever,daemon=True).start()
U=f'http://127.0.0.1:{srv.server_port}/';BAD=[];N=0
def ok(name,c,info=''):
    global N;N+=1
    if not c:BAD.append(name)
    print('ok  ' if c else 'FAIL',name,info if not c else '',flush=True)
class Server:
    """Имитация базы: down, limit, dead — как она ломается"""
    def __init__(s):s.names={'Test Bir':'1234','Test İki':None,'constructor':'1111'};s.tok={};s.votes={};s.calls=[];s.down=0;s.limit=0;s.code='test-kod';s.lose=None;s.old=0;s.slow=None;s.gone=set();s.bad={}
    fold=staticmethod(lambda n:re.sub("[ .'-]",'',re.sub('[İIı]','i',n).lower()))
    async def __call__(s,r):
        f=r.request.url.split('/')[-1];b=json.loads(r.request.post_data or '{}');s.calls.append((f,b))
        cors={'access-control-allow-origin':'*','access-control-allow-headers':'*'}
        if r.request.method=='OPTIONS':return await r.fulfill(status=200,headers=cors)
        if s.down=='net':return await r.abort()
        if s.down:return await r.fulfill(status=int(s.down),headers=cors,body='{}')
        good=str(b.get('p_code')).strip().lower()==s.code
        if s.limit and f!='save_vote' and f!='my_votes':return await r.fulfill(status=429,headers=cors,body='{}')
        if s.slow==f:s.slow=None;await asyncio.sleep(1.2)
        o=None
        if f=='team_list':o=[{'name':n,'taken':p is not None} for n,p in s.names.items() if n not in s.gone] if good else None
        elif f in('claim_player','register_player') and not good:o={'error':'code'}
        elif f=='claim_player':
            n,p=b['p_player'],b['p_pin']
            if not re.fullmatch('[0-9]{4}',p):o={'error':'format'}
            elif n not in s.names or n in s.gone:o={'error':'player'}
            elif s.names[n] is not None and s.bad.get(n,0)>=5:o={'error':'locked'}
            elif s.names[n] in(None,p):s.names[n]=p;s.bad.pop(n,0);s.tok[f't{len(s.tok)}']=n;o={'token':f't{len(s.tok)-1}'}
            else:s.bad[n]=s.bad.get(n,0)+1;o={'error':'pin'}
        elif f=='register_player':
            n=re.sub(r'\s+',' ',b['p_name']).strip()
            if not re.fullmatch(r"[^\W\d_][\w .'-]{1,15}",n) or s.fold(n)=='qonaq':o={'error':'name'}
            elif not re.fullmatch('[0-9]{4}',b['p_pin']):o={'error':'format'}
            elif any(s.fold(x)==s.fold(n) for x in s.names):o={'error':'exists'}
            else:s.names[n]=b['p_pin'];s.tok[f't{len(s.tok)}']=n;o={'token':f't{len(s.tok)-1}','name':n}
        elif f=='save_vote':
            n=s.tok.get(b['p_token']);n=None if n in s.gone else n;o=n is not None
            if n:s.votes.setdefault((n,b['p_episode']),b['p_choice'])
        elif f=='my_votes':
            if s.old:return await r.fulfill(status=404,headers=cors,body='{}')
            n=s.tok.get(b['p_token']);o=None if n is None or n in s.gone else {str(e):c for (x,e),c in s.votes.items() if x==n}
        elif f=='episode_results':o={k:[n for (n,e),c in s.votes.items() if e==b['p_episode'] and c==k and n not in s.gone] for k in 'ab'} if good else None
        if s.lose==f:s.lose=None;return await r.abort()
        await r.fulfill(status=200,headers=cors,content_type='application/json',body=json.dumps(o))
HIDE="v=>{Object.defineProperty(document,'hidden',{value:v,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}"
import shutil,subprocess,tempfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import fixture
def one():
    """копия игры с одной тестовой серией (tests/fixture): проверки не зависят от того, какие серии вышли"""
    c=tempfile.mkdtemp()+'/x';shutil.copytree(ROOT,c,ignore=lambda d,f:[x for x in f if x in('.git','android','voice','node_modules') or x.endswith('.apk') or os.path.basename(d) in('episodes','ep')])
    fixture.put(c)
    if os.path.isdir(ROOT+'/tools/node_modules'):os.symlink(os.path.abspath(ROOT+'/tools/node_modules'),c+'/tools/node_modules')
    subprocess.run([sys.executable,c+'/tools/old.py'],check=True,stdout=subprocess.DEVNULL);return c
def two():
    d=tempfile.mkdtemp();c=d+'/x';shutil.copytree(ONE,c,symlinks=True);V=json.load(open(c+'/episodes/001/vo.json'));e=c+'/episodes/002';os.makedirs(e)
    ids=['n6','r2','n7','b4','u2','n8'];o=0;V2={};ff=[]
    for k,x in enumerate(ids):
        v=dict(V[x]);ff.append(f"[0]atrim={v['o']}:{v['o']+v['d']},asetpts=PTS-STARTPTS,apad=pad_dur=0.25[p{k}]");v['o']=round(o,3);o+=v['d']+.25;V2[x]=v
    V2['r2']['k']='m'
    subprocess.run(['ffmpeg','-v','error','-y','-i',c+'/'+open(c+'/episodes/001/vo.txt').read().strip(),'-filter_complex',';'.join(ff)+';'+''.join(f'[p{k}]' for k in range(len(ids)))+f'concat=n={len(ids)}:v=0:a=1','-b:a','96k',e+'/vo.mp3'],check=True);json.dump(V2,open(e+'/vo.json','w'),ensure_ascii=False)
    open(e+'/story.js','w').write("""EPISODE(2,{rev:'1',audio:'@AUDIO@',title:'Qapı',note:'Yoxlama.',question:'Qapını açsın?',ask:'n7',timeout:'b',choices:{a:'Açsın',b:'Açmasın'},ends:{a:'A: açdı.',b:'B: açmadı.'},chars:{m:'ƏLİ'},
VO:@VO@,
story({at,D,past,talk,door4,portrait,rainface,desk,black}){const w=past(1)==='a';
return{i:[{d:D('n6')+.9,amb:[.05,300],vo:[[.4,'n6']],draw:door4},{d:D('r2')+.8,amb:[.08,450],vo:[[.4,'r2']],draw:t=>portrait(t,{f:{talk:talk('m')}})},...(w?[{d:2.5,amb:[.05,300],draw:black}]:[])],a:[{d:3.5,amb:[.2,1800],vo:[[.5,'b4']],draw:t=>rainface(t)}],b:[{d:3,amb:[.05,300],vo:[[.4,'u2']],draw:t=>desk(t,{ring:1})},{d:3,amb:[.05,300],vo:[[.4,'n8']],draw:black}]}}});
""")
    e3=c+'/episodes/003';shutil.copytree(e,e3);x=open(e3+'/story.js').read().replace('EPISODE(2,','EPISODE(3,').replace("title:'Qapı'","title:'Pilləkən'");open(e3+'/story.js','w').write(x)
    subprocess.run([sys.executable,c+'/tools/pack.py'],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable,c+'/tools/old.py'],check=True,stdout=subprocess.DEVNULL);return c
async def main():
  global U,ONE
  ONE=one();s1=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ONE));threading.Thread(target=s1.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{s1.server_port}/'
  async with async_playwright() as p:
    b=await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    errs=[]
    async def phone(sv,w=390,h=760,init=None,routes=None,**k):
        c=await b.new_context(viewport={'width':w,'height':h},**k);await c.route(re.compile(r'supabase\.co'),sv);await c.route(re.compile(r'fonts\.g'),lambda r:r.abort())
        for a,f in (routes or {}).items():await c.route(re.compile(a),f)
        if init:await c.add_init_script(init)
        g=await c.new_page();g.set_default_timeout(25000);g.on('pageerror',lambda e:errs.append(str(e)));return g
    async def login(g,name='Test Bir',pin='1234',code='test-kod'):
        await g.goto(U);await g.fill('#code',code);await g.click('#enter');await g.wait_for_selector('#who');await g.select_option('#who',name)
        if await g.is_visible('#pin'):await g.fill('#pin',pin)
    async def start(g):await g.click('#go');await g.wait_for_selector('#menu:not([hidden])')
    async def ask(g):await g.evaluate("otaq.at('i',17,5.3)");await g.click('#pause');await g.wait_for_selector('#ask:not([hidden])');await g.wait_for_timeout(450)
    async def finish(g,q):
        n=await g.evaluate("q=>otaq.len()[q==='a'?1:2]",q);await g.evaluate("([q,i,t])=>otaq.at(q,i,t)",[q,len(n)-1,n[-1]-.15]);await g.click('#pause');await g.wait_for_selector('#end:not([hidden])')
    async def on(g,q,n):   # концовка, за которой есть следующая серия: она начинается сама, итогов и меню между ними нет
        await g.evaluate("window.SAW=[];new MutationObserver(()=>{if(!document.querySelector('#end').hidden||(!document.querySelector('#start').hidden&&document.querySelector('#load').hidden))SAW.push(1)}).observe(document.querySelector('#stage')||document.body,{subtree:true,attributes:true})")
        k=await g.evaluate("q=>otaq.len()[q==='a'?1:2]",q);await g.evaluate("([q,i,t])=>otaq.at(q,i,t)",[q,len(k)-1,k[-1]-.15]);await g.click('#pause');await g.wait_for_function("n=>document.querySelector('#ep').value===n&&!document.querySelector('#menu').hidden&&document.querySelector('#load').hidden",arg=n);return not await g.evaluate('SAW.length')
    # --- голос не теряется
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);s.down='net';await g.click('#b');await g.wait_for_timeout(300);await finish(g,'b');await g.wait_for_timeout(500)
    ok('нет интернета при выборе: игрок видит сообщение','göndəriləcək' in await g.inner_text('#note'),await g.inner_text('#note'));s.down=0
    await g.reload();await g.wait_for_selector('#who');await g.wait_for_timeout(700);ok('голос отправлен после возвращения интернета',s.votes.get(('Test Bir',1))=='b',s.votes)
    ok('видно, что серия просмотрена','✓' in await g.evaluate("document.querySelector('#ep').textContent"))
    await start(g);await ask(g);await g.click('#a');await finish(g,'a');await g.wait_for_timeout(500);ok('повтор не меняет голос и объясняет это',s.votes[('Test Bir',1)]=='b' and 'B olaraq qalır' in await g.inner_text('#note'),await g.inner_text('#note'));await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);s.tok.clear();await g.click('#a');await g.wait_for_timeout(600);await finish(g,'a');await g.click('#again');await g.wait_for_timeout(300)
    ok('сброшенный PIN: телефон просит PIN снова',await g.is_visible('#pin'));await g.fill('#pin','1234');await g.click('#go');await g.wait_for_selector('#menu:not([hidden])');await g.wait_for_timeout(300);ok('и голос доходит после нового входа',s.votes.get(('Test Bir',1))=='a',s.votes);await g.context.close()
    s=Server();s.old=1;g=await phone(s);await login(g);await start(g);await g.click('#menu');await g.wait_for_timeout(300);ok('старая база без my_votes: вход не слетает',await g.is_visible('#cont') and not await g.is_visible('#pin'));await g.context.close()
    # --- случайные голоса
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);await g.wait_for_timeout(500);await g.keyboard.press('Space');ok('пробел на выборе = пауза, а не голос A',await g.is_visible('#hold') and await g.is_visible('#ask'))
    await g.keyboard.press('Enter');await g.wait_for_timeout(100);ok('Enter на паузе не голосует',await g.is_visible('#ask') and not s.votes)
    if not await g.is_visible('#hold'):await g.keyboard.press('Space')
    x=await g.locator('#b').bounding_box();await g.mouse.dblclick(x['x']+40,x['y']+40);await g.wait_for_timeout(200);ok('двойное касание по паузе не голосует',await g.is_visible('#ask') and not s.votes)
    await g.wait_for_timeout(500);await g.evaluate("Date.now()");await g.wait_for_function("ask.hidden",timeout=36000);await g.wait_for_timeout(300);ok('время вышло: история идёт, голос не записан',not s.votes);await finish(g,'a');ok('и это объяснено','Vaxt bitdi' in await g.inner_text('#note'));await g.context.close()
    # --- фон, загрузка, имя
    s=Server()
    async def slow(r):await asyncio.sleep(1.2);await r.continue_()
    g=await phone(s,routes={r'\.mp3':slow});await login(g);await g.click('#go');await g.wait_for_timeout(400);ok('во время загрузки имя нельзя сменить',await g.is_disabled('#who'));await g.evaluate(HIDE,True);await g.wait_for_selector('#menu:not([hidden])');await g.wait_for_timeout(200);ok('свернули при загрузке: игра ждёт на паузе',await g.is_visible('#hold') and await g.evaluate('otaq.snd()')!='running');await g.context.close()
    fails=[1]
    async def once(r):
        if fails:fails.pop();return await r.fulfill(status=404)
        await r.continue_()
    g=await phone(s,routes={r'\.mp3':once});await login(g);await g.click('#go');await g.wait_for_function("err2.textContent");ok('голоса не загрузились: сообщение вместо немой игры','Səslər yüklənmədi' in await g.inner_text('#err2') and await g.is_visible('#start'));await start(g);ok('вторая попытка работает',True);await g.context.close()
    # --- вход
    s=Server();g=await phone(s);await login(g);await start(g);await g.click('#menu');s.down='540';await g.reload();await g.wait_for_selector('#who');ok('сервер лежит: можно продолжать играть',await g.is_visible('#cont'),await g.inner_text('#err2'));await g.context.close()
    g=await phone(s);await g.goto(U);await g.fill('#code','test-kod');await g.click('#enter');await g.wait_for_function("err.textContent");ok('сервер лежит: понятное сообщение','Server' in await g.inner_text('#err'));await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await g.click('#menu');s.limit=1;await g.reload();await g.wait_for_selector('#who');ok('лимит кодов в офисе не выбрасывает своих',await g.is_visible('#cont'));s.limit=0;s.code='yeni';await g.reload();await g.wait_for_function("err.textContent");ok('код сменили: сказано прямо','dəyişib' in await g.inner_text('#err'));await g.context.close()
    s=Server();g=await phone(s);await login(g,'+');await g.fill('#newname','Yeni Ad');await g.fill('#pin','4321');s.lose='register_player';await g.click('#go');await g.wait_for_function("err2.textContent");await g.fill('#pin','4321');await g.click('#go');await g.wait_for_function("err2.textContent.includes('artıq')");ok('ответ потерялся: имя само появилось в списке',await g.input_value('#who')=='Yeni Ad' and await g.is_visible('#pin'));await g.fill('#pin','4321');await start(g);ok('и по PIN пускает',True);await g.context.close()
    s=Server();g=await phone(s);await login(g,'Test İki','5555');s.names['Test İki']='9999';await g.click('#go');await g.wait_for_function("err2.textContent");ok('имя заняли раньше: сказано прямо','başqası' in await g.inner_text('#err2'));await g.context.close()
    s=Server();g=await phone(s);await login(g,'constructor','1111');ok('имя constructor просит PIN',await g.is_visible('#pin'));await g.context.close()
    # --- старые телефоны
    s=Server();g=await phone(s,init="delete CanvasRenderingContext2D.prototype.roundRect;delete Array.prototype.findLastIndex");await login(g);await start(g);await g.wait_for_timeout(2500);await g.click('#menu');v=await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))");ok('iOS 14–15 и старый Android: игра идёт',v['i']>0 or v['t']>1.5,v);await g.context.close()
    async def nodvh(r):
        x=await r.fetch();await r.fulfill(response=x,body=(await x.text()).replace('100dvh','100zzz'))
    g=await phone(s,routes={r':\d+/$':nodvh});await g.goto(U);w=await g.evaluate("c.getBoundingClientRect().width");ok('без dvh картинка не раздувается',w<=390,w);await g.context.close()
    async def broken(r):
        x=await r.fetch();await r.fulfill(response=x,body=(await x.text()).replace("const cl=(x","const ((cl=(x"))
    n=len(errs);s=Server();g=await phone(s,routes={r':\d+/$':broken});await login(g);await start(g);await ask(g);await g.click('#b');await finish(g,'b');await g.wait_for_timeout(500);ok('основной код не запустился: играет запасная копия, голос дошёл',s.votes=={('Test Bir',1):'b'} and await g.evaluate('OLD')==1);await g.context.close()
    g=await phone(s,routes={r':\d+/$':broken,r'/old/':lambda r:r.fulfill(status=404)});await g.goto(U);await g.wait_for_function("err.textContent");ok('и копии нет: вместо пустоты есть сообщение','açılmadı' in await g.inner_text('#err'));await g.context.close()
    OLDB="for(const k of['ResizeObserver','AbortController','fetch'])delete window[k];for(const k of['replaceChildren','append','remove','closest'])delete Element.prototype[k];delete Object.fromEntries;delete CharacterData.prototype.remove;for(const P of[AudioContext.prototype,BaseAudioContext.prototype])for(const k of['suspend','resume','state'])delete P[k];const cn=AudioNode.prototype.connect;AudioNode.prototype.connect=function(){cn.apply(this,arguments)}"
    s=Server();g=await phone(s,init=OLDB);await login(g);await start(g);await g.wait_for_timeout(2500);await g.click('#pause');await g.wait_for_timeout(300);x=await g.evaluate('otaq.snd()');await g.click('#hold');await g.wait_for_timeout(500);y=await g.evaluate('otaq.snd()');await g.evaluate('appAway(true)');await g.wait_for_timeout(300);z=[await g.is_visible('#hold'),await g.evaluate('otaq.snd()')];await g.evaluate('appAway(false)');await g.wait_for_timeout(200);z+=[await g.is_visible('#hold')];ok('Android 5: приложение свернули, игра и звук встали, после возврата пауза',z==[True,'suspended',True],z);await g.click('#hold');await g.wait_for_timeout(200)
    await g.click('#menu');ok('старый телефон: пауза глушит звук и возвращает',[x,y]==['suspended','running'],[x,y]);v=await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))");ok('старый телефон: история и голос идут',v['t']>2 and v['v'],v)
    await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');await ask(g);await g.click('#a');await finish(g,'a');await g.wait_for_selector('#res:not([hidden])');ok('старый телефон: выбор, голос, итоги',s.votes=={('Test Bir',1):'a'} and 'Test Bir' in await g.inner_text('#ra'));del errs[n:];await g.context.close()
    # --- сломанный кадр
    g=await phone(s);g.on('console',lambda m:0);await login(g);await start(g);await g.evaluate("otaq.at('i',4,.2)");await g.evaluate("()=>{const P=CanvasRenderingContext2D.prototype,o=P.bezierCurveTo;let k=0;P.bezierCurveTo=function(...a){if(k++<14)throw Error('test');return o.apply(this,a)}}");await g.click('#pause');await g.wait_for_timeout(1500);await g.click('#menu');v=await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))");ok('ошибка в кадре не останавливает игру',v['i']>=5,v);await g.context.close()
    # --- правка серии и чужое место
    g=await phone(s);await login(g);await start(g);await g.click('#menu');await g.evaluate("localStorage.setItem('mh-spot',JSON.stringify({sig:'1:old',who:'Test Bir',mode:'play',q:'i',i:99,t:3,tl:0,pick:'',v:['zzz',1]}))");await g.reload();await g.wait_for_selector('#cont:not([hidden])');await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');ok('серию изменили: «Davam et» не ломается',True)
    await g.click('#menu');await g.evaluate("localStorage.setItem('mh-spot',JSON.stringify({sig:'1:t1',who:'Test Bir',mode:'play',q:'i',i:3,t:2,tl:0,pick:'',v:['r1',1.7]}))");await g.reload();await g.wait_for_selector('#cont:not([hidden])');await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');await g.click('#menu');v=await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))");ok('место, сохранённое вчерашней версией, подходит',v['i']==3 and v['t']>=2,v);await g.context.close()
    # --- синхронность голоса и субтитров, экран итогов
    g=await phone(s);await login(g);await start(g);await g.evaluate("otaq.at('i',3,.31)");await g.click('#pause');await g.wait_for_timeout(500);await g.evaluate("()=>{const e=performance.now()+1500;while(performance.now()<e);}");await g.wait_for_timeout(300);await g.click('#menu');v=await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))");ok('после рывка субтитры догоняют голос',v['v'] and v['v'][1]>2.1,v);await g.context.close()
    for w,h in((360,640),(390,844),(844,390),(1024,768)):
        s2=Server();s2.votes={(f'Uzun Adlı Nəfər {i}',1):'a' for i in range(60)};g=await phone(s2,w,h);await login(g);await start(g);await ask(g);await g.wait_for_timeout(450);await g.click('#b');await finish(g,'b');await g.wait_for_selector('#res:not([hidden])');y=await g.evaluate("()=>{end.scrollTop=0;const a=end.querySelector('h2').getBoundingClientRect().top;again.scrollIntoView();const r=again.getBoundingClientRect();return[a,r.bottom<=innerHeight+1]}");ok(f'60 имён на экране {w}x{h}: всё можно прокрутить',y[0]>=0 and y[1],y);await g.context.close()
    # --- обновление
    s=Server();g=await phone(s);await g.goto(U);await g.fill('#code','mer');await g.route(re.compile(r'version\.txt'),lambda r:r.fulfill(body='20990101000000'));await g.evaluate(HIDE,False);await g.wait_for_timeout(500);ok('обновление не стирает код, который вводят',await g.input_value('#code')=='mer');await g.context.close()
    # --- вторая проверка 25.12.2026
    s=Server();g=await phone(s);await login(g);await start(g);await g.evaluate("otaq.at('i',17,5.3)");await g.evaluate("new Promise(y=>{const f=()=>{if(ask.hidden)return requestAnimationFrame(f);a.click();y()};pause.click();f()})");await g.wait_for_timeout(200);ok('касание в миг появления вопроса не голосует',await g.is_visible('#ask') and not s.votes)
    await g.wait_for_timeout(450);await g.click('#b');await g.wait_for_timeout(300);await finish(g,'b');await g.click('#again');await start(g);await ask(g);await g.wait_for_function("ask.hidden",timeout=36000);await finish(g,'a');await g.wait_for_timeout(300);ok('время вышло при повторе: сказано, что голос B остаётся','B olaraq qalır' in await g.inner_text('#note'),await g.inner_text('#note'));await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await g.click('#menu');await g.select_option('#who','Test İki');await g.fill('#pin','2222');await start(g);await g.click('#menu')
    await g.evaluate("localStorage.setItem('mh-pend',JSON.stringify([{who:'Test Bir',ep:7,k:'a',tok:'t0'}]))");await start(g);await ask(g);s.slow='save_vote';await g.evaluate("dispatchEvent(new Event('online'))");await g.wait_for_timeout(150);await g.click('#b');await finish(g,'b');await g.wait_for_timeout(2600)
    ok('два голоса подряд уходят оба, каждый от своего имени',s.votes=={('Test Bir',7):'a',('Test İki',1):'b'},s.votes);await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);s.votes[('Test Bir',1)]='a';await g.click('#b');await finish(g,'b');await g.wait_for_timeout(600);ok('голос A с другого телефона: сказано, что остаётся A','A olaraq qalır' in await g.inner_text('#note') and await g.evaluate("JSON.parse(localStorage.getItem('mh-done'))['Test Bir'][1]")=='a',await g.inner_text('#note'))
    s.votes.clear();await g.click('#again');await g.wait_for_timeout(500);await start(g);await ask(g);await g.click('#b');await g.wait_for_timeout(500);ok('голоса в базе обнулили: можно проголосовать снова',s.votes.get(('Test Bir',1))=='b',s.votes)
    s.code='yeni';await finish(g,'b');await g.wait_for_timeout(500);ok('код сменили во время игры: итоги это объясняют','kodu' in await g.inner_text('#note'),await g.inner_text('#note'));await g.context.close()
    s=Server();g=await phone(s);await login(g,'Test İki','5555');s.code='yeni';await g.click('#go');await g.wait_for_function("err.textContent");ok('код сменили перед входом: снова экран кода',await g.is_visible('#code') and not await g.is_visible('#who'));await g.context.close()
    s=Server();g=await phone(s);await login(g,'+');await g.fill('#newname','Yarımçıq');await g.select_option('#who','Test Bir');n0=[];await g.route(re.compile(r'version\.txt'),lambda r:(n0.append(1),r.fulfill(status=404))[1]);await g.evaluate(HIDE,False);await g.wait_for_timeout(300);ok('недописанное имя не мешает обновлению',len(n0)>0);await g.context.close()
    WL="window.LK=0;Object.defineProperty(navigator,'wakeLock',{value:{request:()=>new Promise(r=>setTimeout(()=>{LK++;let f=0;r({release(){if(!f){f=1;LK--}}})},60))}})"
    s=Server();g=await phone(s,init=WL);await login(g);await start(g);await g.wait_for_timeout(200);x=await g.evaluate('LK');await g.click('#menu');await g.wait_for_timeout(300);ok('экран не гаснет в игре и может погаснуть в меню',[x,await g.evaluate('LK')]==[1,0],[x,await g.evaluate('LK')]);await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);await g.click('#menu');await g.evaluate("()=>{const x=JSON.parse(localStorage['mh-spot']);x.tl=.3;localStorage['mh-spot']=JSON.stringify(x)}");await g.wait_for_timeout(400);await g.click('#cont');await g.wait_for_timeout(1500);ok('«Davam et» на последней секунде даёт время подумать',await g.is_visible('#ask'));await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await g.click('#menu');s.tok.clear();await g.reload();await g.wait_for_selector('#pin:not([hidden])');await g.wait_for_selector('#pin',state='visible');await g.fill('#pin','1234');await g.click('#go');await g.wait_for_timeout(700);ok('после нового PIN место в серии не потеряно',await g.is_visible('#cont'));await g.context.close()
    for w,h in((320,480),(568,320),(667,375)):
        g=await phone(Server(),w,h);await login(g);await start(g);await ask(g);y=await g.evaluate("()=>{const f=e=>e.getBoundingClientRect();ask.scrollTop=0;const a=f(ask.querySelector('h2')).top;b.scrollIntoView();return[a,f(b).bottom-innerHeight]}");ok(f'выбор на экране {w}x{h} виден целиком',y[0]>=0 and y[1]<=1,y);await g.context.close()
    hang=[1,1]
    async def hung(r):
        if hang:hang.pop();await asyncio.sleep(3);return await r.abort()
        await r.continue_()
    g=await phone(Server(),routes={r'/ep/.*\.js':hung},init="const T=setTimeout;window.setTimeout=(f,t,...a)=>T(f,t===15000?700:t,...a)");hang[:]=[1,1];await g.goto(U,wait_until='commit');await g.fill('#code','test-kod');await g.click('#enter');await g.wait_for_selector('#who');await g.select_option('#who','Qonaq');await g.wait_for_timeout(900);await g.click('#go');await g.wait_for_function("err2.textContent");ok('связь зависла: сообщение, а не вечная загрузка',await g.is_enabled('#go'));await start(g);ok('и повтор срабатывает',True);await g.context.close()
    # --- третья проверка 25.12.2026: на настоящей базе
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);s.tok.clear();await g.click('#a');await g.wait_for_timeout(500);await finish(g,'a');await g.wait_for_timeout(400);ok('PIN сбросили во время игры: сказано ввести PIN, а не «отправится само»','PIN' in await g.inner_text('#note') and 'özü' not in await g.inner_text('#note'),await g.inner_text('#note'));await g.context.close()
    s=Server();s.gone.add('Test Bir');g=await phone(s);await login(g,'+');await g.fill('#newname','test bir');await g.fill('#pin','4321');await g.click('#go');await g.wait_for_function("err2.textContent");ok('имя ушедшего сотрудника: просим другое имя, а не PIN','başqa ad' in (await g.inner_text('#err2')).lower() and 'PIN' not in await g.inner_text('#err2'),await g.inner_text('#err2'));await g.fill('#newname','O’gl');await g.fill('#pin','4321');await start(g);ok('апостроф с клавиатуры iPhone принимается',"O'gl" in s.names,s.names);await g.context.close()
    s=Server();g=await phone(s);await login(g);s.gone.add('Test Bir');await g.click('#go');await g.wait_for_function("err2.textContent");ok('имя убрали, пока список открыт: список обновился','Test Bir' not in await g.evaluate("document.getElementById('who').textContent") and 'siyahıda' in await g.inner_text('#err2'));await g.context.close()
    s=Server();s.code='merkezi';g=await phone(s);await g.goto(U);await g.fill('#code',' MƏRKƏZİ');await g.click('#enter');await g.wait_for_function("err.textContent||pickme.hidden===false");ok('код большими азербайджанскими буквами подходит',await g.is_visible('#who'));await g.context.close()
    # --- звук и обновление: то, что ломается незаметно
    SPY="window.PL=[];const os=AudioBufferSourceNode.prototype.start;AudioBufferSourceNode.prototype.start=function(w,o,d){if(this.buffer&&this.buffer.duration>20)PL.push([o,d]);return os.apply(this,arguments)};window.AN=null;const oc=AudioNode.prototype.connect;AudioNode.prototype.connect=function(n,...a){if(n===this.context.destination){if(!AN||AN.context!==this.context)AN=this.context.createAnalyser();oc.call(this,AN)}return oc.call(this,n,...a)};window.LOUD=async ms=>{let m=0;const b=new Float32Array(2048),e=performance.now()+ms;while(performance.now()<e){AN.getFloatTimeDomainData(b);for(const x of b)m=Math.max(m,Math.abs(x));await new Promise(r=>setTimeout(r,30))}return m}"
    VOI=json.load(open(ONE+'/episodes/001/vo.json'));g=await phone(Server(),init=SPY);await login(g,'Qonaq');await start(g);await g.evaluate("PL.length=0;otaq.at('i',3,.25)");await g.click('#pause');await g.wait_for_timeout(300);x=await g.evaluate('PL');ok('голос берётся из своего места файла',len(x)==1 and abs(x[0][0]-VOI['r1']['o'])<.2,x)
    v=await g.evaluate('LOUD(900)');ok('голос слышно',v>.05,v);await g.click('#mute');await g.wait_for_timeout(200);v=await g.evaluate('LOUD(500)');ok('кнопка звука выключает звук',v<.002,v);await g.click('#mute');await g.evaluate("otaq.at('i',1,.31)");await g.click('#pause');v=await g.evaluate('LOUD(900)');ok('шёпот рассказчика слышно',v>.2,v);await g.evaluate("otaq.at('i',9,0)");await g.click('#pause');v=await g.evaluate('LOUD(500)');ok('эффекты слышно',v>.05,v);await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);await g.click('#b');await g.wait_for_timeout(200);await finish(g,'b');ok('в итогах текст своей концовки',(await g.inner_text('#ch')).startswith('B:'));await g.click('#other');await finish(g,'a');ok('и у другой концовки тоже',(await g.inner_text('#ch')).startswith('A:'));await g.context.close()
    nav=[];g=await phone(Server());g.on('framenavigated',lambda f:nav.append(f.url));await g.route(re.compile(r'version\.txt'),lambda r:r.fulfill(body='20990101000000'));await g.goto(U);await g.wait_for_timeout(1500);
    for _ in range(3):await g.evaluate(HIDE,False);await g.wait_for_timeout(300)
    ok('новая версия: одна перезагрузка, не ноль и не бесконечно',sum('?v=2099' in x for x in nav)==1,nav);await g.context.close()
    # серверы хостинга держат старое до 10 минут и не согласны между собой: две выкладки подряд
    nav=[];k=[0]
    async def edges(r):k[0]+=1;await r.fulfill(body=('20990101000000','20990202000000','20200101000000')[k[0]%3])
    g=await phone(Server());g.on('framenavigated',lambda f:nav.append(f.url));await g.route(re.compile(r'version\.txt'),edges);await g.goto(U);await g.wait_for_timeout(2500)
    for _ in range(9):
        try:await g.evaluate(HIDE,False)
        except Exception:pass   # страница как раз перезагружается
        await g.wait_for_timeout(250)
    ok('две выкладки подряд, кэш отдаёт то одну, то другую: не больше двух перезагрузок',1<=sum('?v=2099' in x for x in nav)<=2 and not any('?v=2020' in x for x in nav) and k[0]>8,(nav,k));await g.context.close()
    # новая версия вышла, пока серия открыта на старой странице
    keepU=U;c4=tempfile.mkdtemp()+'/x';shutil.copytree(ONE,c4,symlinks=True);s4=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=c4));threading.Thread(target=s4.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{s4.server_port}/'
    def publish(ver):
        x=open(c4+'/episodes/001/story.js').read();open(c4+'/episodes/001/story.js','w').write(re.sub(r"rev:'[^']*'","rev:'n"+ver[-2:]+"'",x).replace('{d:1.5,','{d:1.7,',1));subprocess.run([sys.executable,c4+'/tools/pack.py'],check=True,stdout=subprocess.DEVNULL)
        x=re.sub(r"const VER='\w+'",f"const VER='{ver}'",open(c4+'/index.html').read());open(c4+'/index.html','w').write(x);open(c4+'/version.txt','w').write(ver)
    s=Server();g=await phone(s);await login(g);publish('20990101000001');await start(g);ok('вышла новая версия: старая открытая страница играет дальше',True)
    await g.evaluate("otaq.at('i',5,.8)");await g.click('#menu');await g.evaluate(HIDE,False);await g.wait_for_url('**/?v=20990101000001');await g.wait_for_selector('#cont:not([hidden])');await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');await g.click('#menu');v=await g.evaluate("JSON.parse(localStorage.getItem('mh-spot'))");ok('после обновления «Davam et» открывает тот же план',v['i']==5 and v['sig']=='1:n01',v)
    publish('20990101000002');await g.wait_for_timeout(200);await g.evaluate(HIDE,False);await g.wait_for_url('**/?v=20990101000002');ok('вторая выкладка через минуту тоже доходит',True);await g.context.close();s4.shutdown();U=keepU
    # --- вторая серия
    keepU=U;c2=two();s2=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=c2));threading.Thread(target=s2.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{s2.server_port}/'
    n=len(errs);s=Server();g=await phone(s,init=OLDB);await login(g);await start(g);await ask(g);await g.click('#a');await on(g,'a','2');await g.wait_for_timeout(400);ok('старый телефон: вторая серия идёт и помнит выбор',await g.evaluate("otaq.len()[0].length")==3 and await g.evaluate('OLD')==1);del errs[n:];await g.context.close()
    s=Server();g=await phone(s);await login(g);ok('две серии: новичку предлагают первую',await g.input_value('#ep')=='1' and await g.is_visible('#ep'));await start(g);await ask(g);await g.click('#a');ok('после выбора сразу идёт следующая серия, без меню',await on(g,'a','2'))
    ok('из трёх серий началась вторая и помнит выбор первой',await g.evaluate("otaq.len()[0].length")==3 and '1. ' not in await g.evaluate("ep.selectedOptions[0].text") and await g.input_value('#ep')=='2',await g.evaluate("otaq.len()"));await g.wait_for_timeout(500);await g.click('#menu');await g.wait_for_timeout(300);ok('меню: продолжить вторую',await g.is_visible('#cont') and await g.input_value('#ep')=='2');await g.screenshot(path='/tmp/menu2.png')
    await g.select_option('#ep','1');ok('первую можно пересмотреть',not await g.is_visible('#cont') and await g.inner_text('#go')=='Başla');await g.select_option('#ep','2');await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');await g.evaluate("otaq.at('i',1,.6)");await g.wait_for_timeout(100);ok('новый герой подписан','ƏLİ' in await g.inner_text('#cap'),await g.inner_text('#cap'));await g.context.close()
    g=await phone(s);await login(g);await start(g);await g.click('#menu');await g.wait_for_timeout(300);ok('новый телефон знает прогресс из базы',await g.input_value('#ep')=='2');await g.context.close();ok('голос первой серии записан в первую',s.votes=={('Test Bir',1):'a'},s.votes)
    g=await phone(s);await login(g);await start(g);x=[await g.evaluate("otaq.len()[0].length")];await g.click('#menu');await g.reload();await g.wait_for_selector('#cont:not([hidden])');await g.wait_for_timeout(400);await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');x+=[await g.evaluate("otaq.len()[0].length")];await g.click('#menu');await g.reload();await g.wait_for_selector('#cont:not([hidden])');await g.wait_for_timeout(400);await start(g);x+=[await g.evaluate("otaq.len()[0].length")];ok('выбор первой серии помнят и после перезапуска',x==[3,3,3],x)
    await g.click('#menu');await g.wait_for_timeout(300);await g.select_option('#ep','3');await start(g);await finish(g,'a');await g.click('#again');await g.wait_for_timeout(500);ok('«Əvvəldən başla» оставляет ту же серию',await g.input_value('#ep')=='3');await g.context.close()
    s=Server();g=await phone(s);await login(g);await start(g);await ask(g);await g.wait_for_function("ask.hidden",timeout=36000);await on(g,'a','2');await g.click('#menu');await g.reload();await g.wait_for_selector('#pickme:not([hidden])');await g.wait_for_timeout(400);ok('время вышло: дальше предлагают следующую серию',await g.input_value('#ep')=='2')
    s.votes[('Test Bir',2)]='a';await g.evaluate("localStorage.setItem('mh-spot','')");await g.reload();await g.wait_for_selector('#pickme:not([hidden])');await g.wait_for_timeout(500);ok('вторую посмотрели на другом телефоне: предлагают третью',await g.input_value('#ep')=='3');await g.context.close()
    r=subprocess.run([sys.executable,os.path.join(ROOT,'tests/check.py'),c2],capture_output=True,text=True);ok('полная проверка двух серий',r.returncode==0 or 'version.txt' in r.stdout and r.stdout.count('FAIL')==1,r.stdout[-900:]);U=keepU
    # --- серия-видео: настоящая новейшая серия. Chromium для проверок не знает H.264, поэтому вместо mp4 отдаётся та же картинка в VP9
    L=json.loads(re.search(r'const LIST=(\[.*?\]),EPISODES',open(ROOT+'/index.html').read(),re.S)[1]);J=open(ROOT+'/'+L[-1]['js']).read() if L else '';m=re.search(r"video:'(ep/[^']+)'",J)
    if m:
        WR=re.search(r"wrong:'([ab])'",J)[1];OK_='ab'.replace(WR,'');GO=re.search(r'good:([\d.]+)',J);GO=GO and float(GO[1]);SC=float(re.search(r'scare:([\d.]+)',J)[1]);ID=str(L[-1]['id']);login0=login
        async def login(g,*a):   # серий может быть много: проверяем новейшую
            await login0(g,*a)
            if await g.is_visible('#ep'):await g.select_option('#ep',ID)
        n=len(errs);vp=tempfile.mkdtemp()+'/v.mp4';subprocess.run(['ffmpeg','-v','error','-y','-i',ROOT+'/'+m[1],'-vf','scale=180:-2,fps=30','-c:v','libvpx-vp9','-deadline','realtime','-cpu-used','8','-b:v','300k',vp],check=True)
        VB=open(vp,'rb').read();vid=lambda r:r.fulfill(body=VB,content_type='video/mp4');keepU=U;U=f'http://127.0.0.1:{srv.server_port}/';X="()=>{const v=document.querySelector('video');return v&&{t:v.currentTime,p:v.paused,w:v.videoWidth}}";spot="JSON.parse(localStorage.getItem('mh-spot'))"
        s=Server();g=await phone(s,routes={r'\.mp4':vid},init=SPY);await login(g);await start(g);await g.wait_for_timeout(2500);v=await g.evaluate(X);await g.click('#pause');await g.wait_for_timeout(300);a=await g.evaluate(X);await g.wait_for_timeout(500);z=await g.evaluate(X)
        ok('серия-видео идёт',v['w']>0 and v['t']>1.2,v);ok('пауза останавливает картинку',a['p'] and abs(a['t']-z['t'])<.05,(a,z));await g.click('#hold');await g.wait_for_timeout(700);await g.click('#menu');q=await g.evaluate(spot);v=await g.evaluate(X);L0=await g.evaluate('otaq.len()[0]');ok('картинка идёт вровень с историей, в меню стоит',abs(v['t']-sum(L0[:q['i']])-q['t'])<.35 and v['p'] and q['i']<2,(v,q))
        LUM="q=>{const m=new Float32Array(144);for(let i=0;i<57600;i++)m[(i/3600|0)*9+(i%180/20|0)]+=Math.max(q[i*4],q[i*4+1],q[i*4+2])/400;return Math.max(...m)}"
        px="async u=>{const d=new Image();d.src=u;await d.decode();const x=document.createElement('canvas');x.width=180;x.height=320;const y=x.getContext('2d');y.imageSmoothingQuality='high';y.drawImage(d,0,0,180,320);return("+LUM+")(y.getImageData(0,0,180,320).data)}"   # то, что человек видит на экране: видео показывает сам телефон, на холсте его нет
        ln=await g.evaluate('otaq.len()[0]');await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');await g.evaluate("otaq.at('i',4,1)");await g.click('#pause');await g.wait_for_timeout(1200);v=await g.evaluate(X);w=await g.evaluate(px,'data:image/png;base64,'+__import__('base64').b64encode(await g.locator('#reel').screenshot()).decode());fr=await g.evaluate("()=>{const d=document.querySelector('video'),x=document.createElement('canvas');x.width=180;x.height=320;const y=x.getContext('2d');y.imageSmoothingQuality='high';y.drawImage(d,0,0,180,320);const q=y.getImageData(0,0,180,320).data,m=new Float32Array(144);for(let i=0;i<57600;i++)m[(i/3600|0)*9+(i%180/20|0)]+=Math.max(q[i*4],q[i*4+1],q[i*4+2])/400;return Math.max(...m)}");ok('перемотка: картинка догоняет',abs(v['t']-sum(ln[:4])-2.2)<.7,v);ok('видео показывает сам телефон, холст спрятан',await g.evaluate("document.getElementById('reel').className.includes('on')&&getComputedStyle(document.getElementById('c')).visibility==='hidden'"));ok('видео видно на экране: так же ярко, как сам кадр',fr>40 and .55*fr<w<1.5*fr+20,(w,fr));v=await g.evaluate('LOUD(700)');ok('звук серии-видео слышно',v>.02,v)
        await g.click('#mute');await g.wait_for_timeout(250);v=await g.evaluate('LOUD(400)');ok('кнопка звука глушит и серию-видео',v<.002,v);await g.click('#mute')
        async def ending(g):   # последняя серия: после правильного выбора идёт своя концовка из того же фильма
            if not GO:return
            await g.wait_for_timeout(1500);v=await g.evaluate(X);q=await g.evaluate(spot);n=(await g.evaluate('otaq.len()'))[1 if OK_=='a' else 2];ok('правильный выбор в последней серии: идёт концовка, а не скример',v['t']>GO+.3 and not v['p'] and abs(v['t']-GO-q['t']-sum(n[:q['i']]))<1.7,(v,q,GO))
            await g.evaluate("([q,i,t])=>otaq.at(q,i,t)",[OK_,len(n)-1,n[-1]-.6]);await g.click('#pause')
        await g.evaluate("([i,t])=>otaq.at('i',i,t)",[len(ln)-1,ln[-1]-.2]);await g.click('#pause');await g.wait_for_selector('#ask:not([hidden])');await g.wait_for_timeout(600);v=await g.evaluate(X);ok('на вопросе картинка стоит',v['p'],v);await g.click('#'+OK_);await ending(g);await g.wait_for_selector('#end:not([hidden])');await g.wait_for_selector('#res:not([hidden])')
        ok('после выбора: итог, голос записан, кнопки второй концовки нет',s.votes=={('Test Bir',L[-1]['id']):OK_} and (await g.inner_text('#ch')).startswith(OK_.upper()+':') and not await g.is_visible('#fix') and not await g.is_visible('#other') and await g.is_visible('#again'),s.votes);await g.reload();await g.wait_for_selector('#pickme:not([hidden])');ok('место после конца серии не предлагается',not await g.is_visible('#cont'));await g.context.close()
        s=Server();g=await phone(s,routes={r'\.mp4':vid},init=SPY);await login(g);await start(g);await g.evaluate("([i,t])=>otaq.at('i',i,t)",[len(ln)-1,ln[-1]-.2]);await g.click('#pause');await g.wait_for_selector('#ask:not([hidden])');v=await g.evaluate('otaq.track()');ok('голос вопроса звучит',v is True,v);await g.wait_for_timeout(15500);v=await g.evaluate('otaq.track()');z=await g.evaluate(X);ok('думает дольше 14 секунд: скример сам не начинается',v is False and z['p'] and await g.is_visible('#ask'),(v,z));await g.click('#'+WR);await g.wait_for_timeout(1500);v=await g.evaluate(X);q=await g.evaluate(spot);ok('неправильный выбор: идёт скример',v['t']>SC+.3 and not v['p'] and abs(v['t']-SC-q['t']-sum((await g.evaluate('otaq.len()'))[1 if WR=='a' else 2][:q['i']]))<1.7,(v,q,SC))
        await g.wait_for_timeout(6300);v=await g.evaluate('LOUD(2500)');ok('скример слышно, громче остального',v>.1,v);await g.wait_for_selector('#fix:not([hidden])');t=' '.join((await g.inner_text('#end')).split());ok('экран проигрыша с правильным выбором','Uduzdunuz, başqa seçimlə davam edin:' in t and OK_.upper() in t,t);v=await g.evaluate(X);ok('картинка после скримера стоит',v['p'],v)
        await g.reload();await g.wait_for_selector('#cont:not([hidden])');ok('закрыл на экране проигрыша: можно продолжить',True);await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');await g.wait_for_selector('#fix:not([hidden])');await g.click('#fix');await ending(g);await g.wait_for_selector('#res:not([hidden])');ok('после правильного выбора история идёт дальше, голос за первый выбор',s.votes=={('Test Bir',L[-1]['id']):WR} and (await g.inner_text('#ch')).startswith(OK_.upper()+':') and not await g.is_visible('#fix'),s.votes);await g.context.close()
        lost=[1]
        async def onceV(r):
            if lost:lost.pop();return await r.fulfill(status=404)
            await vid(r)
        g=await phone(Server(),routes={r'\.mp4':onceV});await login(g);await g.click('#go');await g.wait_for_function("err2.textContent");ok('видео не загрузилось: сообщение, повтор работает','Video yüklənmədi' in await g.inner_text('#err2'));await start(g);await g.context.close()
        g=await phone(Server(),routes={r'\.mp4':lambda r:r.fulfill(body=b'xxxx'*999,content_type='video/mp4')});await login(g);await g.click('#go');await g.wait_for_function("err2.textContent");ok('телефон не умеет это видео: сказано прямо','açılmır' in await g.inner_text('#err2'));await g.context.close()
        g=await phone(Server(),routes={r'\.mp4':vid});await login(g);await start(g);await g.wait_for_timeout(600);await g.evaluate(HIDE,True);await g.wait_for_timeout(300);v=await g.evaluate(X);ok('свернули: картинка встала',v['p'] and await g.is_visible('#hold'),v);await g.context.close()
        s=Server();g=await phone(s,init=OLDB,routes={r'\.mp4':vid});await login(g);await start(g);await g.wait_for_timeout(1800);v=await g.evaluate(X);ok('старый телефон: серия-видео идёт',v['t']>.8 and v['w']>0 and await g.evaluate('OLD')==1,v);await g.evaluate("([i,t])=>otaq.at('i',i,t)",[len(ln)-1,ln[-1]-.2]);await g.click('#pause');await g.wait_for_selector('#ask:not([hidden])');await g.wait_for_timeout(500);await g.click('#'+OK_);await ending(g);await g.wait_for_selector('#res:not([hidden])');ok('старый телефон: и выбор в ней',s.votes=={('Test Bir',L[-1]['id']):OK_},s.votes);errs[:]=[e for e in errs if 'old browser' not in e];await g.context.close()
        g=await phone(Server(),routes={r'\.mp4':vid},init="localStorage.getItem('mh-gen')||(localStorage.setItem('mh-done','{\"Test Bir\":{\"1\":\"a\"}}'),localStorage.setItem('mh-pend','[{\"who\":\"Test Bir\",\"ep\":1,\"k\":\"a\",\"tok\":\"t0\"}]'))");await login(g);ok('пробная серия забыта: новая не помечена просмотренной','✓' not in await g.evaluate("document.querySelector('#ep').textContent") and not await g.evaluate("localStorage.getItem('mh-pend')"));await g.context.close();U=keepU
    ok('нет ошибок на странице',not errs,errs[:3]);await b.close()
asyncio.run(main());print(f'\n{N-len(BAD)}/{N}');sys.exit(1 if BAD else 0)
