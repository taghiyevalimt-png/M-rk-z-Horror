EPISODE(1,{rev:'18-7-9',audio:'@AUDIO@',title:'Otaq 4',note:'Mərkəzdə cəmi üç otaq var.',
question:'Nərmin nə etsin?',ask:'n7',timeout:'a',
choices:{a:'Telefonu götürsün',b:'Çölə, Nurlananın yanına qaçsın'},
ends:{a:'A: Nərmin telefonu götürdü.',b:'B: Nərmin çölə qaçdı.'},
VO:@VO@,
story({D,at,me,past,W,H,TAU,g,cl,ss,mix,rnd,R,RR,LG,glow,T,OS,cam,rain,woman,shade,facade,exterior,street,reception,corridor,journal,desk,chat,door4,black,NF,NB,UF,tone,noise,hand,lady,talk,room,portrait,mobile,receiver,runout,rainface}){
const fl=(t,a,b)=>t<a?1:t<b?(rnd(Math.floor(t*22))>.45?.9:.08):0;
const rep=(a,b,st,n)=>{const r=[];for(let x=a;x<b;x+=st)r.push([x,n]);return r};
const type=a=>[0,.13,.3,.42,.6,.8,.95,1.15,1.35,1.55].map(x=>[a+x,'key']);
const flick=t=>rnd(Math.floor(t*14))>.3?1:.45;
const c3=[.3+at('r3',0),.3+at('r3',1),.3+at('r3',2)];
const n5a=at('n5',3)+.25,n2a=at('n2',3)+.3;
const INTRO=[
{d:D('n1')+1.1,amb:[.36,3800],vo:[[.5,'n1']],draw(t){const f=t>.12&&t<.5?rnd(Math.floor(t*20)):0;cam(1.02+t*t*.02,mix(360,300,t/6),mix(680,740,t/6),()=>facade(t,1,1));rain(t,140,.28);if(f)R(0,0,W,H,`rgba(190,215,240,${f*.35})`)},snd:[[.2,'thunder']]},
{d:n2a,amb:[.13,650],vo:[[.3,'n2']],draw:t=>reception(t,{z:1+t*.03}),snd:rep(.2,4,1,'tick')},
{d:D('n2')+.3-n2a+.7,amb:[.13,650],draw:t=>portrait(t,{z:.98,f:{turn:Math.sin(t*2.2)*.35,down:1,tilt:Math.sin(t*1.4)*.04}}),snd:rep(.3,4,1,'tick')},
{d:D('r1')+.7,amb:[.12,600],vo:[[.3,'r1']],draw:t=>journal(t,{z:1.02,hi:[0,1,2,3].map(i=>.3+at('r1',i))}),snd:[0,1,2].map(i=>[.3+at('r1',i),'key'])},
{d:1.5,amb:[.12,600],draw:t=>portrait(t,{z:1.1,f:{tilt:-.09*ss(.1,.7,t),turn:-.5*ss(.1,.7,t),down:.4}}),snd:[[.2,'breath']]},
{d:D('n3')+1.2,amb:[.08,500],vo:[[.5,'n3']],draw:t=>journal(t,{at:.6,nw:['23:47','Nərmin'],z:1+ss(2.2,2.5,t)*.13,cy:640}),snd:[...type(.6),[2.3,'low']]},
{d:D('r2')+.8,amb:[.08,450],vo:[[.4,'r2']],draw:t=>portrait(t,{z:1.12,zv:.09,p:.3-t*.2,back:.25,f:{turn:t<1.3?.15:-.35*ss(1.3,1.7,t)+.15,tilt:.1*ss(.2,.7,t),talk:talk(),down:.3}})},
{d:D('r3')+.9,amb:[.07,380],vo:[[.3,'r3']],draw(t){corridor(t,{L:[1,1,1],cz:t*.12,cnt:c3.filter(x=>t>=x).length});const b=Math.abs(Math.sin(t*4));woman(170+Math.sin(t*4)*5,1010-b*9,1.02,{...NB,rim:'rgba(200,240,230,.6)',side:1})},snd:[...c3.map(x=>[x,'tick']),...rep(.2,3.2,.78,'step')]},
{d:3.4,amb:[.05,250],draw(t){const L=[2.2,1.5,.8].map(x=>t>x?0:1);corridor(t,{L,cz:.35+t*.05,am:.012});woman(170,1010,1.02,{...NB,hd:'#1c140f',h:t>2.2?'#1a130e':'#6b5541',rim:t>2.2?null:'rgba(200,240,230,.5)'})},snd:[[.8,'clunk'],[1.5,'clunk'],[2.2,'clunk'],[2.5,'breath'],[2.8,'heart']]},
{d:D('r4')+2.3,amb:[.05,250],vo:[[1.5,'r4']],draw(t){const k=t<.5?fl(t,0,.5):.6;corridor(t,{L:[k,k*.8,k*.8],cz:.4+t*t*.12,four:true})},snd:[[0,'hit'],[1.1,'heart'],[2,'heart']]},
{d:2,amb:[.05,250],draw:t=>portrait(t,{z:1.2,zv:.12,back:.12,l:.8*flick(t),red:.12,f:{shake:.8,pant:1,turn:-.1,l:.85},prop:t=>hand(368,mix(900,712,ss(0,.35,t)),-.35,1.15,.85,{spread:.12})}),snd:[[0,'gasp'],[.9,'heart'],[1.6,'heart']]},
{d:n5a,amb:[.07,380],vo:[[.4,'n5']],draw:t=>desk(t,{ring:1}),snd:[[0,'ring']]},
{d:D('n5')+.4-n5a+.8,amb:[.07,380],draw:t=>portrait(t,{z:1.05,back:.2,f:{turn:mix(-.2,1,ss(.2,.6,t)),tilt:.07*ss(.2,.7,t),shake:.25}}),snd:[[.6,'ring']]},
{d:D('u1')+1,amb:[.07,380],vo:[[.5,'u1']],draw:t=>chat(t,{time:'23:46',z:1,m:[[.4,['Nərmin, hələ mərkəzdəsən?']],[.4+at('u1',3),['Küçənin o tayındayam,','pəncərəni görürəm.']]]}),snd:[[.35,'buzz'],[.35+at('u1',3),'buzz']]},
{d:2,amb:[.07,350],draw:t=>portrait(t,{z:1.06,back:.15,l:.72,f:{down:1.1,turn:.25,tilt:.05,l:.8,under:'120,190,255'},prop:mobile(505,930,-.18),gl:'110,180,240'}),snd:[[1.2,'heart']]},
{d:D('u2')+1.3,amb:[.06,300],vo:[[.6,'u2']],draw:t=>cam(1.02+t*.07,368,560,()=>{chat(t,{time:'23:46',m:[[-3,['Nərmin, hələ mərkəzdəsən?']],[-3,['Küçənin o tayındayam,','pəncərəni görürəm.']],[.45,['Yanındakı kimdir?']]]})}),snd:[[.4,'buzz'],[1.3,'low']]},
{d:5.4,amb:[.04,250],vo:[[3.3,'r5']],draw:t=>portrait(t,{z:1,zv:.045,p:0,x:mix(350,300,ss(1.5,2.2,t)),back:t<1?.2:t<1.35?.02:1.35,st:t>1.35?1:0,sx:602,sy:mix(540,560,t/5),ss:.95+t*.012,l:t>1&&t<1.35?.2:.85,f:{down:t<2?1-ss(1.4,2,t):0,turn:.18+.55*ss(2.2,2.9,t)-.5*ss(3,3.3,t),shake:t>1.4?.55:0,l:t>1&&t<1.35?.2:.85,under:t<2?'120,190,255':null},prop:t<2?mobile(505,mix(930,1300,ss(1.5,2,t)),-.18):null}),snd:[[1,'clunk'],[1.35,'low'],...rep(1.7,5.4,.72,'heart')]},
{d:D('n6')+1.9,amb:[.05,300],vo:[[.3,'n6']],draw(t){const q=Math.max(0,t-(D('n6')-1.9));door4(t<D('n6')-1.9?Math.min(4.3,t*1.9):4.3+q*.95)},snd:[[.8,'handle'],[1.9,'handle'],[D('n6')-1.9,'creak'],[D('n6')+1,'hit']]}];
const last=()=>({d:D('n8')+5,amb:[.05,300],vo:[[3.2,'n8']],draw:t=>journal(t,{at:1.1,z:1+ss(2.9,3.2,t)*.1,cy:690,pre:[['23:47','4','Nərmin']],nw:['23:59',me()]}),snd:[...type(1.1),[3,'hit'],[4.2,'heart'],[5,'heart'],[5.8,'heart']]});
const STR=(t,n)=>{const k=Math.floor(t/.95),on=t%.95>.24,z=[0,5,3.5,2.4,1.55,1.02][Math.min(5,k)];corridor(t,{L:on?[k<4?.75:.35,k<3?.7:0,k<2?.7:0]:[0,0,0],am:on?.05:0,four:on,cz:0,sz:on?z:0})};
const A_=[
{d:D('a1')+1.1,amb:[.05,300],vo:[[.6,'a1']],draw:t=>portrait(t,{z:1.04,x:305,back:1.2,st:1,sx:602,sy:560,f:{turn:-.25,tilt:.1,talk:talk(),shake:.35},prop:t=>receiver(428,mix(900,574,ss(0,.4,t)),-.2)(t)}),snd:[[.1,'handle']]},
{d:D('a2')+1.5,amb:[.02,200],vo:[[.9,'a2']],draw:t=>cam(1.1+t*.08,400,620,()=>desk(t+3,{off:1})),snd:[[0,'static'],[D('a2')+.8,'low']]},
{d:D('a3')+.7,amb:[.03,220],vo:[[.3,'a3']],draw:t=>portrait(t,{z:1.24,zv:.05,x:300,back:1.1,st:1,sx:592,sy:575,ss:1.08,l:.75,f:{turn:-.1,tilt:.08,shake:.7,pant:1,l:.8},prop:receiver(428,574,-.2)}),snd:rep(.2,4,.62,'heart')},
{d:D('a4')+.9,amb:[.02,200],vo:[[.4,'a4']],draw:t=>portrait(t,{z:1.1+t*.1,zv:0,cx:mix(360,470,ss(.5,3,t)),x:300,back:1.2,st:1,sx:575,sy:600,ss:1.3+t*.05,l:.62,red:.1+t*.04,f:{turn:-.05+.7*ss(D('a4')-.2,D('a4')+.7,t),shake:.9,pant:1,l:.62},prop:receiver(428,574,-.2)}),snd:[[0,'static'],...rep(.3,4,.5,'heart')]},
{d:5.5,amb:[.02,200],draw:STR,snd:[.95,1.9,2.85,3.8,4.75].flatMap(x=>[[x-.02,'clunk'],[x+.22,'step']])},
{d:2.2,amb:[0,200],draw(t){if(t<.42){R(0,0,W,H,'#5c0d0a');const z=1.15+t*5;R(0,0,W,H,LG(0,0,0,H,'#c4261b','#6d0f0b'));shade(360+(rnd(Math.floor(t*30))-.5)*40,420+z*165,z,1)}else black()},snd:[[0,'hit'],[0,'gasp']]},last()];
const B_=[
{d:1.5,amb:[.1,500],draw:t=>portrait(t,{z:1.05,back:1.2,st:1,p:t*1.4,f:{turn:mix(.2,-1,ss(0,.3,t)),tilt:-.12*ss(.1,.4,t),pant:1},x:mix(350,-160,ss(.45,1.35,t))}),snd:[[0,'gasp'],[.3,'keys'],...rep(.5,1.5,.24,'step')]},
{d:D('b1')+1,amb:[.42,4200],vo:[[.3,'b1']],draw:runout,snd:[[0,'door'],...rep(.2,2.8,.34,'step')]},
{d:D('b2')+.8,amb:[.42,4200],vo:[[.4,'b2']],draw:t=>rainface(t,{z:1.02,f:{pant:1,talk:talk(),turn:.35,tilt:Math.sin(t*3)*.04}})},
{d:2.6,amb:[.42,4200],draw:t=>street(t,{s:.8+t*.03,y:724,x:340})},
{d:D('b3')+1.2,amb:[.25,2500],vo:[[.6,'b3']],draw:t=>chat(t,{time:'23:51',m:[[.5,['Nərmin, telefonum sönmüşdü,','indi açdım.']],[.5+at('b3',5),['Mən evdəyəm.']],[.5+at('b3',7),['Nə olub?']]]}),snd:[[.4,'buzz'],[.4+at('b3',5),'buzz'],[.8+at('b3',5),'low'],...rep(1.6+at('b3',5),9,.7,'heart')]},
{d:D('b4')+1.7,amb:[.2,1800],vo:[[1.1,'b4']],draw:t=>rainface(t,{z:1.14,f:{down:1.2-1.2*ss(.6,1.1,t),turn:.35*ss(.6,1.1,t),shake:.6,under:t<.9?'120,190,255':null},prop:mobile(505,mix(930,1250,ss(.5,1.1,t)),-.18)}),snd:rep(.2,3,.55,'heart')},
{d:5.4,amb:[.2,1600],draw(t){const k=t<1.2?0:t<2.3?1:t<3.3?2:3;if([1.2,2.3,3.3,4.95].some(x=>t>x-.2&&t<x+.05)||t>5.1)return black();
 if(k<3)return street(t+9,{s:[.8,1.15,1.65][k],y:[736,810,900][k],x:[340,346,352][k],f:[1,.8,.6][k]});
 street(t,{s:.01,y:-900,f:.5});const z=(t-3.3);lady(360+noise(t*5,1)*4,690,1.5+z*.35,{t,c:UF,void:1,side:1,l:.62,tilt:.16*ss(.3,1.1,z),rim:'rgba(245,210,150,.55)'});rain(t,150,.34,60)},snd:[[1,'clunk'],[2.1,'clunk'],[3.1,'clunk'],[1.25,'step'],[2.35,'step'],[3.35,'low'],[3.4,'breath'],[4.75,'hit']]},
{d:1.4,amb:[0,200],draw:black,snd:[]},last()];
return{i:INTRO,a:A_,b:B_}
}});
