#!/usr/bin/env python3
"""Случайный игрок: сотни случайных действий на имитации базы, звука, сети и часов; после каждого кадра проверяются правила.
Время ненастоящее, поэтому минута игры занимает доли секунды, а один и тот же номер (seed) всегда даёт одну и ту же игру.
  python3 tests/monkey.py                  обычный набор перед публикацией (номера 212–233 когда-то находили ошибки)
  python3 tests/monkey.py 17 300           один номер, 300 шагов (с журналом последних действий)
  python3 tests/monkey.py 100-160 200      много номеров подряд
Живая база и интернет не используются."""
import asyncio,json,os,re,sys,time
from playwright.async_api import async_playwright
ROOT=os.environ.get('GAME') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
HTML=open(ROOT+'/index.html').read();FX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fixture');VO=json.load(open(FX+'/vo.json'))
E1=open(FX+'/story.js').read().replace('@AUDIO@','ep/m1.mp3').replace('@VO@',json.dumps(VO,ensure_ascii=False))
def extra(n):
    """короткая серия для проверки переходов: вторая помнит выбор первой"""
    v={k+str(n):VO[k] for k in('n6','r2','n7','b4','u2','n8')}
    return """EPISODE(%d,{rev:'1',audio:'ep/m%d.mp3',title:'S%d',note:'Q.',question:'Sual %d?',ask:'n7%d',timeout:'b',%schoices:{a:'A%d',b:'B%d'},ends:{a:'A: %d',b:'B: %d'},VO:%s,
story({D,past,door4,desk,black,portrait}){const w=past(%d);return{i:[{d:D('n6%d')+.9,amb:[.05,300],vo:[[.4,'n6%d']],draw:door4},...(w==='a'?[{d:2,amb:[.05,300],draw:black}]:[]),{d:D('r2%d')+.8,amb:[.05,300],vo:[[.4,'r2%d']],draw:t=>portrait(t,{})}],
a:[{d:D('b4%d')+1,amb:[.2,900],vo:[[.5,'b4%d']],draw:black}],b:[{d:D('u2%d')+1,amb:[.2,900],vo:[[.4,'u2%d']],draw:t=>desk(t,{ring:1}),snd:[[.2,'ring']]},{d:3,amb:[.2,900],draw:black}]}}})"""%(*[n]*5,"wrong:'a'," if n==2 else '',*[n]*4,json.dumps(v,ensure_ascii=False),n-1,*[n]*8)
EPS={1:E1,2:extra(2),3:extra(3)}
LIST=[{'id':n,'title':f'S{n}','note':'Q.','js':f'ep/m{n}.js'} for n in EPS]
def page_html():
    h,n=re.subn(r'const LIST=\[.*?\],EPISODES','const LIST='+json.dumps(LIST)+',EPISODES',HTML,count=1)
    PEEK="window.G={get mode(){return mode},get paused(){return paused},get i(){return i},get t(){return t},get q(){return seq===INTRO?'i':seq===A_?'a':'b'},get EP(){return EP},get me(){return me},get token(){return token},get pick(){return pick},get late(){return late},get lost(){return lost},get busy(){return busy},get tl(){return tl},get V(){return V},get VO(){return VO},get VB(){return VB},get vs(){return vs},get A(){return A},get CUR(){return CUR},get SIG(){return SIG},get code(){return code},get muted(){return muted},spot,done_,pend,tokenOf,GUEST};"
    h,m=re.subn(r'window\.otaq=\{',lambda _:PEEK+'window.otaq={',h,count=1)
    assert n==1 and m==1,'движок изменился: поправьте tests/monkey.py';return h
# ---------- подставной мир внутри страницы: часы, сеть, база, звук, история вкладки ----------
WORLD=r"""(()=>{
const SS=sessionStorage,ST=JSON.parse(SS.getItem('MK')||'null')||{seed:__SEED__,now:1000,rng:0,step:0,hist:[null],at:0,names:{'Test Bir':'1111','Test İki':'2222','Yeni':null},tok:{},ntok:0,votes:{},exp:{},code:'test-kod',net:'ok',log:[],spot:null,modes:{}};
if(!ST.rng)ST.rng=(ST.seed*2654435761+12345)>>>0;window.ST=ST;
const save=()=>SS.setItem('MK',JSON.stringify(ST));
const rnd=()=>{ST.rng=(ST.rng+0x6D2B79F5)>>>0;let x=ST.rng;x=Math.imul(x^x>>>15,x|1);x^=x+Math.imul(x^x>>>7,x|61);return((x^x>>>14)>>>0)/4294967296};
const any=a=>a[Math.floor(rnd()*a.length)],P=p=>rnd()<p;
let seedM=ST.seed+ST.step;Math.random=()=>{seedM=(seedM*16807+7)%2147483647;return seedM/2147483647};
// часы
const RT=window.setTimeout.bind(window),RP=performance.now.bind(performance),BASE=1798000000000;let T=[],id=1,raf=[];
performance.now=()=>ST.now;Date.now=()=>BASE+ST.now;
window.setTimeout=(f,ms=0,...a)=>{T.push({id:++id,at:ST.now+Math.max(1,+ms||0),f:()=>f(...a)});return id};window.clearTimeout=i=>{T=T.filter(x=>x.id!==i)};
window.setInterval=(f,ms)=>{const i=++id,g=()=>{T.push({id:i,at:ST.now+ms,f(){g();f()}})};g();return i};window.clearInterval=window.clearTimeout;window.requestAnimationFrame=f=>{raf.push(f);return raf.length};
const ch=new MessageChannel();let wake=[];ch.port1.onmessage=()=>{const w=wake;wake=[];w.forEach(f=>f())};const macro=()=>new Promise(r=>{wake.push(r);ch.port2.postMessage(0)});
const micro=async()=>{for(let k=0;k<12;k++)await 0};
const lag=(a,b)=>new Promise(r=>setTimeout(r,a+rnd()*(b-a)));
// вкладка свёрнута / открыта
let hid=false;Object.defineProperty(document,'hidden',{get:()=>hid,configurable:true});Object.defineProperty(document,'visibilityState',{get:()=>hid?'hidden':'visible',configurable:true});
// «Назад» и «Вперёд»
const go=d=>setTimeout(()=>{const n=ST.at+d;if(n<0||n>=ST.hist.length)return;ST.at=n;dispatchEvent(new PopStateEvent('popstate',{state:ST.hist[n]}))},ST.slowback?250:12);
Object.defineProperty(history,'state',{get:()=>ST.hist[ST.at],configurable:true});history.pushState=s=>{ST.hist.length=ST.at+1;ST.hist.push(s);ST.at++};history.back=()=>go(-1);history.forward=()=>go(1);
// экран не гаснет
let LK=0;Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{request:()=>lag(5,120).then(()=>{LK++;let f=0;return{release(){if(!f){f=1;LK--}return Promise.resolve()}}})}});
Element.prototype.requestFullscreen=()=>Promise.resolve();
// сеть и база
const ERR=[];window.FAIL=m=>{if(ERR.length<4)ERR.push(m)};
window.Response=class{constructor(b){this.b=b}arrayBuffer(){return Promise.resolve(this.b)}};window.Blob=class{constructor(a){this.a=a}};
const answer=(f,b)=>{const good=b.p_code===ST.code,n=ST.tok[b.p_token];
 if(f==='team_list')return good?Object.keys(ST.names).map(n=>({name:n,taken:ST.names[n]!==null})):null;
 if(f==='claim_player'||f==='register_player'){if(!good)return{error:'code'};let n=b.p_player;if(f[0]==='r'){n=b.p_name.trim();if(!/^[A-Za-zƏəİı][\wƏəİı ]{1,15}$/.test(n))return{error:'name'};if(Object.keys(ST.names).some(x=>x.toLowerCase()===n.toLowerCase()))return{error:'exists'}}
  if(!/^\d{4}$/.test(b.p_pin))return{error:'format'};if(ST.names[n]==null)ST.names[n]=b.p_pin;if(ST.names[n]!==b.p_pin)return{error:'pin'};const t='t'+ST.ntok++;ST.tok[t]=n;return{token:t,name:n}}
 if(f==='save_vote'){if(!n)return false;const k=n+'|'+b.p_episode,e=ST.exp[k];if(!e||e!==b.p_choice)FAIL(`голос ${k}=${b.p_choice}, а игрок выбрал ${e||'ничего'}`);if(!(k in ST.votes))ST.votes[k]=b.p_choice;return true}
 if(f==='my_votes')return n?Object.fromEntries(Object.entries(ST.votes).filter(([k])=>k.split('|')[0]===n).map(([k,v])=>[k.split('|')[1],v])):null;
 if(f==='episode_results')return good?{a:Object.keys(ST.votes).filter(k=>ST.votes[k]==='a'&&k.endsWith('|'+b.p_episode)).map(k=>k.split('|')[0]),b:[]}:null};
const wire=async sig=>{const off=()=>{throw new TypeError('Failed to fetch')};const cut=new Promise((_,n)=>{if(sig){if(sig.aborted)n(new DOMException('x','AbortError'));sig.addEventListener('abort',()=>n(new DOMException('x','AbortError')))}});cut.catch(()=>{});
 const m=ST.net;await Promise.race([m==='slow'?lag(1000,9000):m==='hang'&&P(.6)?lag(4e4,9e4):lag(10,300),cut]);if(ST.net==='off'||m==='off')off()};
window.fetch=async(u,o={})=>{u=String(u);let lost=P(.04);await wire(o.signal);
 if(u.includes('version.txt'))return{ok:true,status:200,text:async()=>__VER__};
 if(u.includes('.mp3')){if(P(.05))return{ok:false,status:404};const m=/m(\d)/.exec(u)[1];let k=0;return{ok:true,status:200,headers:new Headers({'content-length':'4000'}),arrayBuffer:async()=>({mp3:m}),body:{getReader:()=>({read:async()=>{await Promise.race([lag(10,ST.net==='slow'?3000:150),new Promise((_,n)=>o.signal&&o.signal.addEventListener('abort',()=>n(Error('abort'))))]);if(ST.net==='off')throw TypeError('net');return k++<4?{done:false,value:{m,length:1000,byteLength:1000}}:{done:true}}})}}}
 if(ST.net==='500')return{ok:false,status:540,json:async()=>({})};
 const r=answer(u.split('/').pop(),JSON.parse(o.body));if(lost)throw new TypeError('Failed to fetch');await lag(5,60);return{ok:true,status:200,json:async()=>JSON.parse(JSON.stringify(r===undefined?null:r))}};
const EPS=__EPS__,oa=Element.prototype.append;Element.prototype.append=function(...a){const s=a[0];if(s&&s.tagName==='SCRIPT'&&/m(\d)\.js/.test(s.src)){const n=/m(\d)\.js/.exec(s.src)[1];wire().then(()=>lag(1,ST.net==='slow'&&P(.3)?12000:2)).then(()=>window.JS&&JS(n)).then(()=>{if(P(.05))throw 0;(0,eval)(EPS[n]);s.onload&&s.onload()}).catch(e=>{if(e instanceof SyntaxError)FAIL(''+e);s.onerror&&s.onerror()});return}return oa.apply(this,a)};
// звук: источники, их начало и конец, задержки suspend и resume
const live=new Set();let AC=[];class Par{constructor(v=0){this.value=v}setTargetAtTime(v){if(!isFinite(v))throw TypeError('par');return this}setValueAtTime(){return this}exponentialRampToValueAtTime(v){if(!(v>0))throw RangeError('ramp');return this}}
const node=(c,x={})=>Object.assign({connect:n=>n,disconnect(){},gain:new Par(1),frequency:new Par(),Q:new Par(),delayTime:new Par()},x);
class AudioCtx{constructor(){if(window.NOAUDIO)throw Error('no audio');this.state='suspended';this.sampleRate=48000;this.ct=0;this.destination=node(this);this.q=[];AC.push(this);if(AC.filter(a=>a.state!=='closed').length>1)FAIL('два AudioContext');this.resume()}
 get currentTime(){return this.ct}
 set_(s){if(this.state!==s&&this.state!=='closed'){this.state=s;this.onstatechange&&this.onstatechange()}}
 op(s){if(this.state==='closed')return Promise.reject(new DOMException('closed','InvalidStateError'));const p=(this.last||Promise.resolve()).then(()=>lag(5,ST.slowaudio?1500:120)).then(()=>{if(s==='running'&&this.block)return;this.set_(s)});this.last=p;this.pn=(this.pn||0)+1;p.then(()=>this.pn--,()=>this.pn--);return p}
 resume(){return this.op('running')}suspend(){return this.op('suspended')}
 createGain(){return node(this)}createDynamicsCompressor(){return node(this)}createBiquadFilter(){return node(this)}createDelay(){return node(this)}createBuffer(a,n,r){return{duration:n/r,getChannelData:()=>new Float32Array(8)}}
 createOscillator(){return node(this,{start(){},stop(){}})}
 createBufferSource(){const c=this,s=node(c,{start(w,o,d){if(s.buffer&&s.buffer.mp3){if(!(d>=0)||!(o>=0))throw RangeError('start');s.o=o;s.d=d;s.at=Math.max(c.ct,w||0);live.add(s)}},stop(){live.delete(s)}});return s}
 decodeAudioData(b,y){return lag(20,400).then(()=>{const r={mp3:b&&b.mp3||(b&&b.a&&b.a[0].m),duration:90};y&&y(r);return r})}
 tick(dt){if(this.state!=='running')return;this.ct+=dt;for(const s of live)if(this.ct-s.at>s.d)live.delete(s)}}
window.AudioContext=window.webkitAudioContext=AudioCtx;
addEventListener('error',e=>FAIL('ошибка: '+e.message));addEventListener('unhandledrejection',e=>FAIL('необработанный отказ: '+(e.reason&&e.reason.stack||e.reason)));
const ce=console.error;console.error=(...a)=>{FAIL('console.error: '+(a[0]&&a[0].stack||a[0]))};
// рисуем каждый шестидесятый кадр: ошибки рисования видны, а время не тратится
let fr=0;for(const k of['fill','stroke','fillRect','drawImage','fillText','strokeText','strokeRect','beginPath','moveTo','lineTo','arc','ellipse','bezierCurveTo','quadraticCurveTo','closePath','clip','rect','roundRect','createPattern']){const P2=CanvasRenderingContext2D.prototype,o=P2[k];P2[k]=function(...a){if(fr%60===0)return o.apply(this,a)}}for(const k of['createLinearGradient','createRadialGradient']){const P2=CanvasRenderingContext2D.prototype,o=P2[k];P2[k]=function(...a){return fr%60===0?o.apply(this,a):{addColorStop(){}}}}
// ---------- правила ----------
const $=i=>document.getElementById(i),vis=e=>!!e&&!e.closest('[hidden]')&&e.getClientRects().length>0;const since={};
const hold=(k,bad,ms,msg)=>{if(!bad){delete since[k];return}since[k]=since[k]??ST.now;if(ST.now-since[k]>ms){FAIL(typeof msg==='function'?msg():msg);delete since[k]}};
let was='',pos='';
function check(frame){const m=G.mode,g=m==='play'||m==='ask';ST.modes[m]=(ST.modes[m]||0)+1;
 const scr=['start','ask','end'].filter(k=>!$(k).hidden);if(scr.join()!==(m==='play'?'':m))FAIL(`экран ${scr} при mode=${m}`);
 if($('hold').hidden!==!(G.paused&&g))FAIL(`пауза=${G.paused} mode=${m}, а заслонка ${$('hold').hidden?'скрыта':'видна'}`);
 if($('menu').hidden===g||$('bar').hidden!==(m==='start'))FAIL('кнопки не того экрана: '+m);
 if(!g&&G.paused)FAIL('пауза осталась на экране '+m);
 if(live.size>1)FAIL('два голоса сразу');if(!g&&live.size)FAIL('голос на экране '+m);
 if(raf.length!==1)FAIL('циклов кадра: '+raf.length);
 if(G.A&&!G.A.block&&G.A.state!=='closed'){const w=hid||(G.paused&&g)?'suspended':'running';/* commands still waiting in the queue are not a fault: only the state after the last one counts */hold('snd',G.A.state!==w&&!G.A.pn,4000,()=>`звук ${G.A.state}, нужно ${w} (mode ${m}, пауза ${G.paused}, скрыта ${hid})`)}else delete since.snd;
 hold('lock',!hid&&LK!==(g&&!G.paused?1:0),1500,()=>`экран не гаснет: замков ${LK} (mode ${m}, пауза ${G.paused})`);
 hold('busy',G.busy,65000,'кнопки заблокированы больше минуты');if(!G.busy&&['who','ep','go','cont','pin','newname'].some(k=>$(k).disabled))FAIL('кнопка осталась отключённой');hold('enter',$('enter').disabled,30000,'«Daxil ol» отключена');
 const p=[m,G.q,G.i,G.t,G.tl,G.EP].join();hold('move',g&&!G.paused&&!hid&&p===pos,3200,()=>'история стоит: '+p);pos=p;
 if(m==='ask'&&!(G.tl>=0&&G.tl<=30))FAIL('таймер '+G.tl);
 if(g){const n=G.EP;if($('ask').querySelector('h2').textContent!==G.CUR.question||G.CUR.id!==n||!G.SIG.startsWith(n+':'))FAIL('вопрос не от серии '+n);if(+$('ep').value!==n)FAIL(`играет серия ${n}, выбрана ${$('ep').value}`);if($('who').value!==G.me)FAIL('играет не тот игрок');if(G.A&&!G.VB)FAIL('игра без голосов');if(G.VB&&+G.VB.mp3!==n)FAIL('голоса чужой серии')}
 const V=G.V;if(frame&&V&&V.a!=null&&!G.A.pn&&G.A.state==='running'&&!G.paused&&!hid){const d=V.t-(G.A.ct-V.a);hold('sync',d<-.15||d>.45,600,()=>`субтитры и голос разошлись на ${d.toFixed(2)} с`);
  const v=G.VO[V.id];if(!v)FAIL('нет голоса '+V.id);else{if(V.t<v.d-.1&&!live.size)FAIL('субтитры без голоса '+V.id);for(const s of live)if(Math.abs(s.o-(G.A.ct-V.a-(G.A.ct-s.at))-v.o)>.06)FAIL('звучит не то место файла');const w=v.w.filter(x=>x[0]<=V.t+.04).pop(),on=$('cap').querySelector('.on');if(V.i>=0&&w&&!($('cap').textContent.includes(w[1])))FAIL('слова нет в субтитрах: '+w[1])}}
 if(!V&&$('cap').textContent)FAIL('субтитры остались');
 if(G.pend().some(v=>v.who===G.GUEST))FAIL('гость в очереди голосов');
 // первый выбор игрока запоминаем отдельно от игры
 if(was==='ask'&&m==='play'&&!G.late&&G.me!==G.GUEST){const k=G.me+'|'+G.EP;if(!(k in ST.exp)||(ST.exp[k]!==G.pick&&!(k in ST.votes)&&!G.pend().some(v=>v.who===G.me&&v.ep===G.EP&&v.k!==G.pick)))ST.exp[k]=G.pick}
 if(m==='end'&&G.lost!==(vis($('fix'))))FAIL('кнопка правильного выбора не на своём экране');if(m==='end'&&G.lost&&(G.pick!==G.CUR.wrong||vis($('res'))||vis($('again'))||vis($('other'))))FAIL('лишнее на экране проигрыша');if(m==='end'&&!G.lost&&G.pick===G.CUR.wrong)FAIL('неправильный выбор прошёл дальше');if(m==='end'&&!G.lost&&!$('ch').textContent.startsWith(G.pick.toUpperCase()+':'))FAIL('итог не той концовки');was=m}
async function tick(ms,step=100){const end=ST.now+ms;if(ST.slowfps)step=Math.max(step,450);while(ST.now<end&&!ERR.length){const d=Math.min(step*(.5+rnd()*.5),end-ST.now);ST.now+=d;for(const a of AC)a.tick(d/1000);
  let due;while((due=T.filter(x=>x.at<=ST.now).sort((a,b)=>a.at-b.at)[0])){T=T.filter(x=>x!==due);due.f();await micro()}
  if(!hid){fr++;const q=raf;raf=[];q.forEach(f=>f(ST.now))}await micro();check(!hid)}}
// ---------- действия ----------
const press=e=>{if(!e||e.disabled)return;if(e.focus)e.focus({preventScroll:true});e.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,detail:1}))};
const tapAt=(x,y)=>{const e=document.elementFromPoint(x,y);dispatchEvent(new PointerEvent('pointerdown'));const b=e&&e.closest('button');if(b)press(b);return b?b.id:''};
const tapOn=e=>{e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return tapAt(r.x+r.width/2,r.y+r.height/2)};
const btns=()=>[...document.querySelectorAll('button')].filter(vis);
const set=(e,v)=>{if(vis(e)&&!e.disabled){e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}};
const PIN=()=>{const n=$('who').value;return n==='+'?'3333':ST.names[n]||'4444'};
const visible=v=>{if(hid===!v)return;hid=!v;document.dispatchEvent(new Event('visibilitychange'))};
const KEYS=['Space','Enter','Escape','KeyA','KeyB','ArrowLeft','ArrowRight','KeyM','KeyF','Tab'];
const ACT={
 tap(){const b=any(btns());return b?tapOn(b):''},
 main(){const m=G.mode,k=m==='start'?(!$('gate').hidden?'enter':vis($('cont'))&&P(.6)?'cont':'go'):m==='ask'?any(['a','b']):m==='end'?any(['again','other','fix']):G.paused?'hold':'';const e=k&&$(k);if(!e||!vis(e))return'';if(m==='start'&&!$('gate').hidden)set($('code'),ST.code);if(vis($('who'))&&!$('who').value)set($('who'),'Test Bir');if(vis($('pin')))set($('pin'),PIN());return tapOn(e)},
 point(){return tapAt(rnd()*innerWidth,rnd()*innerHeight)},
 who(){const o=[...$('who').options].filter(o=>!o.disabled);if(!o.length)return'';const v=any(o).value;set($('who'),v);return v},
 ep(){const v=any(['1','2','3']);set($('ep'),v);return v},
 pin(){const v=P(.8)?PIN():any(['0000','12','']);set($('pin'),v);return v},
 name(){const v=any(['Ad Bir','Ad İki','x','Test Bir','test iki']);set($('newname'),v);return v},
 code(){const v=P(.8)?ST.code:'sehv';set($('code'),v);return v},
 key(){const k=any(KEYS),t=document.activeElement||document.body;if(k==='Tab'){const b=btns();if(b.length)any(b).focus();return k}if(/INPUT|SELECT/.test(t.tagName))return'';const e=new KeyboardEvent('keydown',{code:k,key:k,bubbles:true,cancelable:true});if(t.dispatchEvent(e)&&(k==='Space'||k==='Enter')&&t.tagName==='BUTTON'&&vis(t))press(t);return k},
 hide(){if(G.busy||P(.6))visible(false)},show(){visible(true)},
 back(){go(-1)},forward(){go(1)},
 net(){ST.net=any(['ok','ok','ok','off','slow','hang','500']);if(ST.net==='ok')dispatchEvent(new Event('online'));return ST.net},
 lagback(){ST.slowback=!ST.slowback},lagfps(){ST.slowfps=!ST.slowfps},lagaudio(){ST.slowaudio=!ST.slowaudio},
 call(){const a=G.A;if(a&&a.state==='running'){a.block=a.blk=1;a.set_('interrupted');setTimeout(()=>{a.block=0},3000)}},
 kick(){const t=Object.keys(ST.tok);if(P(.3)&&t.length)delete ST.tok[any(t)]},
 other(){const n=any(['Test Bir','Test İki']),k=n+'|'+any([1,2,3]);if(P(.3)&&!(k in ST.votes)){ST.votes[k]=any(['a','b'])}return k},
};
const W=Object.entries({tap:10,main:26,point:4,who:3,ep:3,pin:2,name:1,code:1,key:9,hide:3,show:5,back:3,forward:1,net:4,lagback:1,lagaudio:1,lagfps:1,call:1,kick:1,other:1,wait:9,far:12,skip:4,reload:2,crash:1,resize:2});const SUM=W.reduce((a,x)=>a+x[1],0);
const pickAct=()=>{let r=rnd()*SUM;for(const[k,w]of W)if((r-=w)<0)return k};
Object.assign(window,{tick,tapOn,set,visible,go,live});
async function boot(){await micro();for(let k=0;k<3;k++)await macro();await tick(600)}
window.RUN=async(n,only)=>{if(!window.up){window.up=1;await boot()}
 while(ST.step<n&&!ERR.length){const a=only?only[ST.step]:pickAct();if(!a)break;ST.step++;let r='';const sp=G.mode==='start'&&!G.busy&&G.spot();
  ST.log.push(a);if(hid&&['tap','main','point','who','ep','pin','name','code','key','back','forward','call'].includes(a))continue;
  if(a==='wait')await tick(any([20,60,300,900,2700]));else if(a==='far'){const m=G.mode,s=ST.now;while(G.mode===m&&!G.paused&&!hid&&ST.now-s<(m==='start'?6000:9e4)&&!ERR.length)await tick(1000)}
  else if(a==='skip'){if(G.mode==='play'&&!G.paused&&!hid){const s=G.i;for(let k=0;k<40&&G.i===s&&G.mode==='play'&&!ERR.length;k++)await tick(300)}}
  else if(a==='resize'||a==='reload'||a==='crash'){if(a!=='resize'){window.DEAD=a==='crash';ST.net=ST.net==='off'?'ok':ST.net;ST.spot=G.mode!=='start'?null:ST.spot}ST.log[ST.log.length-1]+='';if(a==='resize')r=any([[390,760],[320,480],[844,390],[1280,720],[568,320]]);await macro();save();return{err:ERR,do:a,size:r,step:ST.step}}
  else{r=ACT[a]()||'';ST.log[ST.log.length-1]=a+(r?':'+r:'');await micro();check();if(sp&&/cont$/.test(r)){for(let k=0;k<90&&G.busy&&!ERR.length;k++){await tick(1000)}const now=G.mode;if(now!=='start'&&sp.sig===G.SIG&&(sp.q!==G.q||(sp.mode==='play'&&(G.i<sp.i||G.EP!==sp.ep))))FAIL(`«Davam et»: было ${sp.ep}${sp.q}${sp.i}, стало ${G.EP}${G.q}${G.i}`)}
   if(P(.75))await tick(any([15,60,120,500,1500]))}
  ST.log[ST.log.length-1]+=' → '+G.mode+(G.paused?' пауза':'')+(hid?' скрыта':'')+' '+G.EP+G.q+G.i}
 save();return{err:ERR,step:ST.step,log:ST.log}};
// конец: связь вернулась, каждый голос должен дойти
window.LAST=async()=>{if(!window.up){window.up=1;await boot()}visible(true);ST.net='ok';ST.slowaudio=ST.slowback=false;for(let k=0;k<90&&G.busy&&!ERR.length;k++)await tick(1000);await tick(300);if(G.mode==='end'&&G.lost){/* only the right choice is offered here: the story goes on with it */tapOn($('fix'));await tick(9000);for(let k=0;k<90&&G.busy;k++)await tick(1000)}if(G.mode==='play'||G.mode==='ask')tapOn($('menu'));else if(G.mode==='end')tapOn($('again'));await tick(70000);dispatchEvent(new Event('online'));await tick(60000);
 for(const v of G.pend()){if(ST.tok[G.tokenOf(v.who)||v.tok])FAIL('голос не ушёл: '+JSON.stringify(v))}
 for(const k in ST.exp){const[n,e]=k.split('|');if(!(k in ST.votes)&&!G.pend().some(v=>v.who===n&&v.ep===+e))FAIL('голос потерян: '+k);}
 if(G.mode!=='start')FAIL('не вернулись в меню');if($('gate').hidden){set($('who'),'Qonaq');for(let k=0;k<12&&G.mode==='start'&&!ERR.length;k++){tapOn($('go'));for(let j=0;j<60&&G.busy;j++)await tick(1000)}if(G.mode!=='play')FAIL('после всех действий игра не начинается: '+$('err2').textContent)}
 return{err:ERR,step:ST.step,log:ST.log,modes:ST.modes,votes:Object.keys(ST.votes).length}};
for(const k of['pagehide','visibilitychange','beforeunload'])for(const o of[window,document])o.addEventListener(k,e=>{if(window.DEAD)e.stopImmediatePropagation()},true);
})()"""
VER=re.search(r"const VER='([0-9a-z]*)'",HTML)[1]
PATCH=[]
async def play(b,seed,steps,pre=''):
    c=await b.new_context(viewport={'width':390,'height':760});h=page_html();boom=[]
    async def serve(r):
        u=r.request.url
        await (r.fulfill(body=h,content_type='text/html; charset=utf-8') if r.request.is_navigation_request() else r.abort())
    await c.route('**/*',serve)
    w=WORLD.replace('__SEED__',str(seed)).replace('__VER__',json.dumps(VER)).replace('__EPS__',json.dumps(EPS,ensure_ascii=False))
    await c.add_init_script(('window.NOAUDIO=1;' if seed%7==0 else '')+pre+w);g=await c.new_page();g.set_default_timeout(60000);g.on('pageerror',lambda e:boom.append('pageerror: '+str(e)[:300]))
    await g.goto('http://monkey.test/');n=0
    try:
        while True:
            r=await asyncio.wait_for(g.evaluate('n=>RUN(n)',steps),90)
            if r['err'] or boom:break
            if r.get('do')=='resize':await g.set_viewport_size({'width':r['size'][0],'height':r['size'][1]})
            elif r.get('do'):await g.reload()
            else:r=await asyncio.wait_for(g.evaluate('LAST()'),90);break
        if 'log' not in r:r['log']=await g.evaluate('ST.log')
        r['err']=list(dict.fromkeys(r['err']+boom))
    except Exception as e:r={'err':['проверка остановилась: '+repr(e)[:300]],'log':[],'step':-1}
    await c.close();return r
async def main():
    a=sys.argv[1:];seeds=list(range(int(a[0].split('-')[0]),int(a[0].split('-')[-1])+1)) if a else [2,3,5,7,212,217,229,233,*range(300,330)];steps=int(a[1]) if len(a)>1 else 150
    bad=0;modes={};t0=time.time()
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for s in seeds:
            t=time.time();r=await play(b,s,steps)
            for k,v in r.get('modes',{}).items():modes[k]=modes.get(k,0)+v
            if r['err']:
                bad+=1;print('FAIL',f'seed {s}, шаг {r["step"]}:',' | '.join(r['err']),flush=True)
                for x in r['log'][-14:]:print('      ',x)
            else:print('ok  ',f'seed {s}: {r["step"]} действий, голосов {r["votes"]}, {time.time()-t:.1f} с',flush=True)
        await b.close()
    if not bad and not a and not all(modes.get(k,0)>50 for k in('start','play','ask','end')):bad=1;print('FAIL случайный игрок не дошёл до всех экранов',modes)
    print(f'\n{len(seeds)-bad}/{len(seeds)} за {time.time()-t0:.0f} с, кадров по экранам {modes}');sys.exit(1 if bad else 0)
if __name__=='__main__':asyncio.run(main())
