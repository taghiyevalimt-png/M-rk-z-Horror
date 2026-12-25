/* only for browsers where the main code cannot start (Android 5-9 without updates, iPhone iOS 10-13). Loaded after core-js, before the game in ES5. */
(function(){
var E=Element.prototype,add=function(p,k,v){if(!p[k])Object.defineProperty(p,k,{configurable:true,writable:true,value:v})};
var nodes=function(a){var f=document.createDocumentFragment(),i;for(i=0;i<a.length;i++)f.appendChild(a[i]&&a[i].nodeType?a[i]:document.createTextNode(String(a[i])));return f};
[E,DocumentFragment.prototype,Document.prototype].forEach(function(p){
 add(p,'append',function(){this.appendChild(nodes(arguments))});
 add(p,'replaceChildren',function(){var f=nodes(arguments);while(this.lastChild)this.removeChild(this.lastChild);this.appendChild(f)})});
[E,CharacterData.prototype].forEach(function(p){add(p,'remove',function(){if(this.parentNode)this.parentNode.removeChild(this)})});
add(E,'matches',E.webkitMatchesSelector||E.msMatchesSelector||E.mozMatchesSelector);
add(E,'closest',function(s){var e=this;while(e&&e.nodeType===1){if(e.matches(s))return e;e=e.parentNode}return null});
/* size changes: the window tells about them, plus a slow check for the keyboard and address bar */
if(!window.ResizeObserver)window.ResizeObserver=function(cb){this.observe=function(e){var w=-1,h=-1,look=function(){var r=e.getBoundingClientRect();if(r.width!==w||r.height!==h){w=r.width;h=r.height;cb([])}};
 addEventListener('resize',look);addEventListener('orientationchange',function(){setTimeout(look,300)});setInterval(look,700);setTimeout(look,0)}};
/* fetch that can really be interrupted */
if(!window.AbortController||!window.fetch||!window.AbortSignal){
 window.AbortController=function(){var s=this.signal={aborted:false,l:[]};this.abort=function(){if(s.aborted)return;s.aborted=true;s.l.forEach(function(f){f()})}};
 window.fetch=function(u,o){o=o||{};return new Promise(function(ok,no){var x=new XMLHttpRequest(),k;x.open(o.method||'GET',u);x.responseType='arraybuffer';for(k in o.headers||{})x.setRequestHeader(k,o.headers[k]);
  if(o.cache==='no-store')try{x.setRequestHeader('Cache-Control','no-cache')}catch(e){}
  var text=function(){var a=new Uint8Array(x.response||new ArrayBuffer(0)),s='',i;for(i=0;i<a.length;i+=4096)s+=String.fromCharCode.apply(null,a.subarray(i,i+4096));return decodeURIComponent(escape(s))};
  x.onload=function(){var good=x.status>=200&&x.status<300;ok({ok:good,status:x.status,text:function(){return Promise.resolve().then(text)},json:function(){return Promise.resolve().then(function(){return JSON.parse(text())})},arrayBuffer:function(){return Promise.resolve(x.response)}})};
  x.onerror=x.onabort=function(){no(new TypeError('network'))};x.onprogress=function(){if(o.progress)o.progress()};
  if(o.signal){if(o.signal.aborted)return no(new TypeError('aborted'));o.signal.l.push(function(){x.abort()})}
  x.send(o.body||null)})}}
/* sound: older engines return nothing from connect(), and Chromium below 41 cannot pause its clock */
var AC=window.AudioContext||window.webkitAudioContext;
if(window.AudioNode){var cn=AudioNode.prototype.connect;AudioNode.prototype.connect=function(d){var r=cn.apply(this,arguments);return r||d}}
if(AC&&!AC.prototype.suspend){var set=function(c,s){if(c.st_!==s){c.st_=s;if(c.onstatechange)c.onstatechange()}return Promise.resolve()};
 try{if(!('state' in AC.prototype))Object.defineProperty(AC.prototype,'state',{get:function(){return this.st_||'running'}})}catch(e){}
 AC.prototype.suspend=function(){if(this.st_!=='suspended'&&this.onfreeze)this.onfreeze(true);return set(this,'suspended')};AC.prototype.resume=function(){if(this.st_==='suspended'){this.st_='running';if(this.onfreeze)this.onfreeze(false)}return set(this,'running')}}
})();
