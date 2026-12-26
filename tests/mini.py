#!/usr/bin/env python3
"""Малые выборы внутри серии (pick, hold, if): нажатия, время вышло, удержание, пауза, продолжение после меню, раскладка. python3 tests/mini.py [папка игры]"""
import asyncio,functools,http.server,json,os,re,shutil,subprocess,sys,tempfile,threading
from playwright.async_api import async_playwright
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import fixture
OLDB=re.search(r'OLDB="(.*)"\n',open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'flow.py')).read())[1]
ROOT=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));N=0;BAD=[]
def ok(n,c,i=''):
    global N;N+=1;print(('ok   ' if c else 'FAIL ')+n,'' if c else i,flush=True);c or BAD.append(n)
S="""EPISODE(1,{rev:'m1',audio:'@AUDIO@',title:'Mini',note:'Q.',question:'Sual?',ask:'n7',timeout:'a',choices:{a:'A1',b:'B1'},ends:{a:'A: 1',b:'B: 1'},VO:@VO@,
story({D,black,door4,T,R,W,H}){const c=(d,n,x={})=>({d,amb:[.02,300],draw:t=>{R(0,0,W,H,'#101820');T(n,360,640,60,'#fff','center')},...x});return{i:[c(1.5,'s0'),
c(8,'s1',{pick:{id:'esya',q:'Nə götürsün?',o:{x:'Fənər',y:'Power bank',z:'Açar'},ic:{x:'fener',y:'pb',z:'acar'},def:'x'}}),c(1.5,'s2x',{if:{esya:'x'}}),c(1.5,'s3y',{if:{esya:'y'}}),c(1.5,'s4z',{if:{esya:'z'}}),
c(3,'s5',{hold:{id:'n1',q:'Nəfəsini saxla'}}),c(2,'s6',{hold:{id:'n1',q:'Nəfəsini saxla'}}),c(1.5,'s7n',{if:{n1:'n'}}),c(1.5,'s8yy',{if:{esya:['y','z']}}),c(1.5,'s9',{vo:[[.2,'n6']],d:D('n6')+.6})],a:[c(2,'a')],b:[c(2,'b')]}}});"""
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
async def main():
    c=tempfile.mkdtemp()+'/g';shutil.copytree(ROOT,c,ignore=shutil.ignore_patterns('.git','android','node_modules','voice','*.mp4'));shutil.rmtree(c+'/ep');os.makedirs(c+'/ep');fixture.put(c)
    V=json.load(open(c+'/episodes/001/vo.json'));keep={k:V[k] for k in('n6','n7')}
    json.dump(keep,open(c+'/episodes/001/vo.json','w'),ensure_ascii=False);open(c+'/episodes/001/story.js','w').write(S);subprocess.run([sys.executable,c+'/tools/pack.py'],check=True,stdout=subprocess.DEVNULL);os.symlink(os.path.abspath(ROOT+'/tools/node_modules'),c+'/tools/node_modules') if os.path.isdir(ROOT+'/tools/node_modules') else 0;subprocess.run([sys.executable,c+'/tools/old.py'],check=True,stdout=subprocess.DEVNULL)
    h=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=c));threading.Thread(target=h.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{h.server_port}/'
    async with async_playwright() as p:
        b=await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required','--mute-audio']);errs=[]
        async def new(w=390,hh=760,touch=True,init=None):
            x=await b.new_context(viewport={'width':w,'height':hh},has_touch=touch,is_mobile=touch);g=await x.new_page();g.set_default_timeout(15000);g.on('pageerror',lambda e:errs.append(str(e)));
            if init:await g.add_init_script(init)
            async def api(r):
                f=r.request.url.split('/rpc/')[-1];await r.fulfill(json=[{'name':'Test Bir','taken':False}] if f=='team_list' else {'a':[],'b':[]} if f=='episode_results' else {})
            await g.route(re.compile(r'supabase\.co'),api);await g.route(re.compile(r'fonts\.g'),lambda r:r.abort());await g.goto(U);await g.fill('#code','k');await g.click('#enter');await g.wait_for_selector('#who');await g.select_option('#who','Qonaq');return g
        spot="JSON.parse(localStorage.getItem('mh-spot'))"
        async def where(g):
            await g.click('#menu');s=await g.evaluate(spot);await g.wait_for_selector('#cont:not([hidden])');await g.wait_for_timeout(350);await g.click('#cont');await g.wait_for_selector('#menu:not([hidden])');return s
        for init,nm in((None,''),(OLDB,'старый телефон: ')):
            k=len(errs);g=await new(init=init);await g.click('#go')
            try:await g.wait_for_selector('#mini:not([hidden])')
            except Exception:print(errs[-3:],await g.evaluate('[window.OLD,err2.textContent,go.textContent,otaq.len()+""]'));raise
            T=await g.inner_text('#mini');ok(nm+'кнопки предметов появились',all(x in T for x in('Nə götürsün?','Fənər','Power bank','Açar')),T)
            await g.click('#pause');await g.wait_for_timeout(100);await g.click('#hold');await g.wait_for_timeout(400);await g.screenshot(path='/tmp/mini1.png')
            await g.click('#mo button:nth-child(2)');await g.wait_for_timeout(500);ok(nm+'после выбора кнопки ушли',not await g.is_visible('#mini'));s=await where(g);ok(nm+'играет план выбранного предмета, выбор сохранён',s['i']==3 and s['m'].get('esya')=='y',s)
            await g.wait_for_selector('#mo.br button');q=await g.query_selector('#mo.br button');bx=await q.bounding_box();await g.mouse.move(bx['x']+60,bx['y']+60);await g.mouse.down();await g.wait_for_timeout(700);await g.screenshot(path='/tmp/mini2.png');await g.wait_for_function("document.querySelector('#mini').hidden",timeout=15000);await g.mouse.up();s=await where(g);ok(nm+'удержал: план «не удержал» пропущен',s['m'].get('n1')=='y' and s['i']==8,s);await g.wait_for_selector('#ask:not([hidden])');ok(nm+'после малых выборов идёт главный вопрос',True);init and errs.__delitem__(slice(k,None));await g.context.close()
        g=await new();await g.click('#go');await g.wait_for_selector('#mini:not([hidden])');await g.wait_for_selector('#mo.br button',timeout=20000);s=await where(g);ok('время вышло: взят предмет по умолчанию',s['m'].get('esya')=='x',s);await g.wait_for_function("document.querySelector('#mini').hidden",timeout=15000);await g.wait_for_timeout(200);s=await where(g);ok('не держал: идёт план «не удержал»',s['m'].get('n1')=='n' and s['i']==7,s);await g.wait_for_selector('#ask:not([hidden])');await g.context.close()
        g=await new();await g.click('#go');await g.wait_for_selector('#mini:not([hidden])');await g.click('#menu');await g.wait_for_timeout(400);await g.reload();await g.wait_for_selector('#cont:not([hidden])');await g.wait_for_timeout(300);await g.click('#cont');await g.wait_for_selector('#mini:not([hidden])');await g.click('#mo button:nth-child(3)');await g.wait_for_timeout(300);s=await where(g);ok('закрыл игру на выборе: кнопки снова есть, выбор работает',s['m'].get('esya')=='z' and s['i']==4,s);await g.context.close()
        g=await new(1366,768,False);await g.click('#go');await g.wait_for_selector('#mini:not([hidden])');await g.wait_for_timeout(300);await g.screenshot(path='/tmp/mini3.png');await g.click('#mo button:nth-child(1)');await g.wait_for_selector('#mo.br button');await g.focus('#mo.br button');await g.keyboard.down('Space');await g.wait_for_timeout(600);ok('клавиатура: пробел на кнопке держит, а не ставит паузу',not await g.is_visible('#hold') and await g.evaluate("document.querySelector('#mo button').className")=='on');await g.wait_for_function("document.querySelector('#mini').hidden",timeout=15000);await g.keyboard.up('Space');s=await where(g);ok('удержал с клавиатуры',s['m'].get('n1')=='y',s);await g.context.close()
        for w,hh in((320,480),(360,640),(390,844),(844,390),(768,1024),(1366,768)):
            g=await new(w,hh,w<1000);await g.click('#go');await g.wait_for_selector('#mini:not([hidden])');J="()=>{const F=[],A=[...document.querySelectorAll('#mini button,#mq')].map(e=>e.getBoundingClientRect()),c=document.querySelector('#menu').getBoundingClientRect();for(const r of A){if(r.left<0||r.right>innerWidth||r.bottom>innerHeight||r.top<c.bottom)F.push([r.left,r.top,r.right,r.bottom].map(Math.round).join())}for(const b of document.querySelectorAll('#mini button'))if(b.scrollWidth>b.clientWidth+1)F.push('text '+b.textContent);return F}";f=await g.evaluate(J);await g.click('#mo button');await g.wait_for_selector('#mo.br button');f+=await g.evaluate(J);ok(f'раскладка {w}x{hh}',not f,f);await g.context.close()
        ok('нет ошибок на странице',not errs,errs[:3]);await b.close()
asyncio.run(main());print(f'\n{N-len(BAD)}/{N}');sys.exit(1 if BAD else 0)
