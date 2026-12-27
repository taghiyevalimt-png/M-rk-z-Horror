#!/usr/bin/env python3
"""Игра без единой серии (между сезонами): меню открывается, вход работает, начать нечего, ошибок нет; память о старых сериях стёрта.  python3 tests/empty.py"""
import asyncio,http.server,json,os,re,sys,threading
from playwright.async_api import async_playwright
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));BAD=[]
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k):super().__init__(*a,directory=ROOT,**k)
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{srv.server_port}/'
def ok(n,c,i=''):
    print('ok  ' if c else 'FAIL',n,'' if c else i,flush=True)
    if not c:BAD.append(n)
async def server(r):
    f=r.request.url.rsplit('/',1)[1];o={'team_list':[{'name':'Test Bir','taken':True}],'my_votes':{'1':'b','2':'a'},'claim_player':{'token':'t'}}.get(f)
    await r.fulfill(status=200,body=json.dumps(o),content_type='application/json',headers={'access-control-allow-origin':'*','access-control-allow-headers':'*'})
async def main():
    html=re.sub(r'const LIST=\[.*?\],EPISODES','const LIST=[],EPISODES',open(ROOT+'/index.html',encoding='utf-8').read(),count=1,flags=re.S);E=[]
    async with async_playwright() as p:
        b=await p.chromium.launch();c=await b.new_context(viewport={'width':360,'height':640});g=await c.new_page();g.on('pageerror',lambda e:E.append(str(e)))
        await g.route(re.compile(re.escape(U)+r'(\?.*)?$'),lambda r:r.fulfill(body=html,content_type='text/html; charset=utf-8'));await g.route(re.compile(r'supabase\.co/'),server);await g.route(re.compile(r'fonts\.'),lambda r:r.abort())
        await c.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('mh-gen','2');localStorage.setItem('mh-done',JSON.stringify({'Test Bir':{1:'b'}}));localStorage.setItem('mh-spot',JSON.stringify({sig:'1:x',who:'Qonaq',q:'i',i:2,t:1}))}")
        await g.goto(U);await g.wait_for_timeout(600);ok('память о старых сериях стёрта',await g.evaluate("!localStorage.getItem('mh-done')&&!localStorage.getItem('mh-spot')"))
        await g.fill('#code','kod');await g.click('#enter');await g.wait_for_selector('#pickme:not([hidden])')
        for w in('Test Bir','Qonaq (səsi sayılmır)'):
            await g.select_option('#who',label=w);await g.wait_for_timeout(200);ok(f'{w}: начать нечего',await g.is_disabled('#go') and not await g.is_visible('#cont') and not await g.is_visible('#ep'),await g.inner_text('#start'))
        t=await g.inner_text('#ept');ok('написано, что серия готовится','hazırlanır' in t,t);await g.keyboard.press('Enter');await g.wait_for_timeout(300);ok('Enter ничего не запускает',await g.is_visible('#start'));await g.screenshot(path='/tmp/empty.png');ok('ошибок нет',not E,E);await b.close()
asyncio.run(main());print('всё в порядке' if not BAD else f'ошибок: {len(BAD)}');sys.exit(bool(BAD))
