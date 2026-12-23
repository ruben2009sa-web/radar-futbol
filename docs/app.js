(()=>{
'use strict';
const TZ='Europe/Madrid';
const LG={EN:{n:'Premier',c:'#8b6cff'},ES:{n:'La Liga',c:'#ff7a45'},DE:{n:'Bundesliga',c:'#f0524a'},IT:{n:'Serie A',c:'#35a9ff'},FR:{n:'Ligue 1',c:'#c9d93a'},CL:{n:'Champions',c:'#2f6bff'},EN2:{n:'Championship',c:'#e8b04a'},NL:{n:'Eredivisie',c:'#f58bbd'},PT:{n:'Primeira',c:'#2fcf8a'},CDR:{n:'Copa del Rey',c:'#d4a017'},SCE:{n:'Supercopa',c:'#d4a017'},FAC:{n:'FA Cup',c:'#b0306a'},EFL:{n:'Copa de la Liga',c:'#b0306a'},CSH:{n:'Community Shield',c:'#b0306a'},CIT:{n:'Coppa Italia',c:'#2a8fbd'},SCI:{n:'Supercoppa',c:'#2a8fbd'},DFB:{n:'DFB-Pokal',c:'#c0392b'},CFR:{n:'Copa de Francia',c:'#8a9a1a'},TDP:{n:'Taça de Portugal',c:'#1f9d6a'},KNV:{n:'Copa de Holanda',c:'#e0743a'}};
const L=k=>LG[k]||{n:k,c:'#888'};
const $=s=>document.querySelector(s);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const f1=n=>n.toFixed(1).replace('.',','),f2=n=>n.toFixed(2).replace('.',',');
const pc=p=>Math.round(p*100)+' %';
const num=v=>parseFloat(String(v==null?'':v).replace(',','.'));
const ns=s=>String(s).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
const S={tab:'p',lg:'all',range:'all',q:'',vo:false,ib:false,odds:{},bets:[],draft:null,theme:'dark',notify:false,sheet:null,budget:'',prof:'mixto',fav:[],fv:false,rcf:'all'};
const C={};
const A={mid:null,legs:[],odds:'',stake:'',bank:''};
let D={matches:[],notes:{},stats:{},model:{},src:{},leagues:[],generated:null},installEv=null,H=null;
try{const o=JSON.parse(localStorage.getItem('radar-app')||'{}');S.odds=o.odds||{};S.bets=o.bets||[];A.bank=o.bank||'';S.theme=o.theme3||'dark';S.notify=!!o.notify;S.budget=o.budget||'';S.prof=o.prof||'mixto';S.fav=o.fav||[]}catch(e){}
const save=()=>{try{localStorage.setItem('radar-app',JSON.stringify({odds:S.odds,bets:S.bets,bank:A.bank,theme3:S.theme,notify:S.notify,budget:S.budget,prof:S.prof,fav:S.fav}))}catch(e){}};

const dkey=t=>new Date(t).toLocaleDateString('sv-SE',{timeZone:TZ});
const hm=t=>new Date(t).toLocaleTimeString('es-ES',{timeZone:TZ,hour:'2-digit',minute:'2-digit'});
const dayDiff=k=>Math.round((Date.parse(k+'T12:00:00Z')-Date.parse(dkey(Date.now())+'T12:00:00Z'))/864e5);
const dlab=k=>{const d=dayDiff(k),s=new Date(k+'T12:00:00Z').toLocaleDateString('es-ES',{timeZone:'UTC',weekday:'long',day:'numeric',month:'short'});return d===0?'Hoy · '+s:d===1?'Mañana · '+s:s};
const now=()=>Date.now();
const minOdds=p=>1.05/p;
const ago=t=>{const h=(now()-Date.parse(t))/36e5;return h<1?'hace menos de 1 h':h<48?'hace '+Math.round(h)+' h':'hace '+Math.round(h/24)+' días'};
const OK=['1','X','2','o25','u25'];

/* ---------- mercados ---------- */
const GL={o15:'Más de 1,5 goles',o25:'Más de 2,5 goles',o35:'Más de 3,5 goles',u15:'Menos de 1,5 goles',u25:'Menos de 2,5 goles',u35:'Menos de 3,5 goles',bs:'Ambos marcan: sí',bn:'Ambos marcan: no'};
function kprob(m,k){
  const[h,d,a]=m.p,g=m.g||{};
  return{'1':h,'X':d,'2':a,'1X':h+d,'X2':d+a,'12':h+a,o15:g.o15,o25:g.o25,o35:g.o35,u15:1-g.o15,u25:1-g.o25,u35:1-g.o35,bs:g.bt,bn:1-g.bt}[k];
}
function klabel(m,k){
  return({'1':'Gana '+m.hn,'X':'Empate','2':'Gana '+m.an,'1X':m.hn+' o empate','X2':m.an+' o empate','12':'Gana uno de los dos (sin empate)'})[k]||GL[k]||k;
}
const MK=['1','X','2','1X','X2','12','o15','o25','o35','u15','u25','u35','bs','bn'];
function picks(m){
  if(!m.p)return[];
  const[h,d,a]=m.p,out=[];
  out.push(h>=a?{k:'1X',p:h+d,t:'Doble oportunidad'}:{k:'X2',p:a+d,t:'Doble oportunidad'});
  const w=h>=a?{k:'1',p:h}:{k:'2',p:a};
  if(w.p>=.5)out.push({...w,t:'Resultado final'});
  if(m.g){
    let best=null;
    for(const k of['o15','o25','o35','u15','u25','u35','bs','bn']){const p=kprob(m,k);if(p>=.6&&p<=.77&&(!best||p>best.p))best={k,p,t:'Goles'}}
    if(best)out.push(best);
  }
  return out.map(x=>({...x,l:klabel(m,x.k)})).sort((x,y)=>y.p-x.p);
}
const live=()=>D.matches.filter(m=>m.s!=='final'&&Date.parse(m.t)>now()-3*36e5).sort((a,b)=>a.t.localeCompare(b.t));
const allPicks=()=>{const r=[];live().filter(m=>Date.parse(m.t)>now()).forEach(m=>picks(m).forEach(x=>r.push({...x,m,id:m.id+':'+x.k})));return r};

/* ---------- cuotas, ventaja, bajas ---------- */
function effOdd(id){
  const o=num(S.odds[id]);
  if(o>1)return{o,auto:false};
  const[mid,k]=id.split(':'),m=D.matches.find(x=>x.id===mid);
  if(m&&m.od&&m.od[k]>1)return{o:m.od[k],auto:true};
  return null;
}
function valueTxt(id,p){
  const x=effOdd(id);
  if(!x)return['',''];
  const e=p*x.o-1,pre=x.auto?'Winamax · ':'';
  if(e>=.05)return['g',pre+'Valor +'+f1(e*100)+' %'];
  if(e>0)return['y',pre+'Marginal +'+f1(e*100)+' %'];
  return['r',pre+'No compensa: necesita '+f2(minOdds(p))];
}
function edges(m){
  if(!m.od||!m.p)return[];
  return OK.filter(k=>m.od[k]>1).map(k=>{const p=kprob(m,k),o=m.od[k];return{k,l:klabel(m,k),p,o,e:p*o-1}});
}
const hasValue=m=>edges(m).some(x=>x.e>=.05);
const injCount=m=>m.inj?(m.inj.h||[]).length+(m.inj.a||[]).length:0;

/* ---------- filtros ---------- */
const lgOK=m=>S.lg==='all'||m.lg===S.lg;
const mq=m=>{if(!S.q)return true;const q=ns(S.q.trim());return ns(m.hn).includes(q)||ns(m.an).includes(q)};
const mRange=m=>S.range==='all'||(S.range==='hoy'?dkey(m.t)===dkey(now()):dayDiff(dkey(m.t))===1);
const isFav=m=>S.fav.includes(m.hn)||S.fav.includes(m.an);
const mOK=m=>lgOK(m)&&mRange(m)&&mq(m)&&(!S.fv||isFav(m))&&(!S.vo||hasValue(m))&&(!S.ib||injCount(m)>0);
function syncFlt(){
  $('#flt').hidden=!(S.tab==='p'||S.tab==='k');
  document.querySelectorAll('#flt [data-range]').forEach(b=>b.setAttribute('aria-pressed',S.range===b.dataset.range));
  document.querySelectorAll('#flt [data-act=tg]').forEach(b=>b.setAttribute('aria-pressed',!!S[b.dataset.k]));
}

/* ---------- cabecera ---------- */
function renderPill(){
  const p=$('#pill');
  if(!D.generated){p.className='pill old';p.textContent='Esperando la primera actualización';return}
  const g=new Date(D.generated),h=(now()-g)/36e5;
  if(h<30){p.className='pill ok';p.textContent='Actualizado '+(dkey(g)===dkey(now())?'hoy':'ayer')+' a las '+hm(g)}
  else{p.className='pill old';p.textContent='Datos de hace '+(h<48?Math.round(h)+' h':Math.round(h/24)+' días')+' · pendiente de actualizar'}
}
let RS=null,RA=0,RI=false,RB=[];
function radarSet(){
  const T=live().filter(m=>m.p&&Date.parse(m.t)>now()&&mOK(m));
  if(!T.length)return{l:[],n:0,one:true};
  const k=dkey(T[0].t),d=T.filter(m=>dkey(m.t)===k),one=d.length>=4||d.length===T.length,src=one?d:T.slice(0,12);
  const fv=m=>Math.max(m.p[0],m.p[2]);
  const l=src.slice().sort((a,b)=>isFav(b)-isFav(a)||fv(b)-fv(a)).slice(0,12).sort((a,b)=>a.t.localeCompare(b.t)||fv(b)-fv(a));
  /* a la misma hora el orden es libre: alterno claros e igualados para que no se pisen */
  const o=[];for(let i=0;i<l.length;){let j=i;while(j<l.length&&l[j].t===l[i].t)j++;const g=l.slice(i,j),h=Math.ceil(g.length/2);for(let q=0;q<h;q++){o.push(g[q]);if(g[h+q])o.push(g[h+q])}i=j}
  return{l:o,n:src.length,one,k};
}
const topPick=m=>{const P=picks(m);return P.find(x=>x.p<=.86)||P[0]};
function lockHtml(m){
  const x=topPick(m);if(!x)return'';
  return'<div class="lkt">'+esc(m.hn)+' – '+esc(m.an)+', '+(dkey(m.t)===dkey(now())?'hoy':new Date(m.t).toLocaleDateString('es-ES',{timeZone:TZ,weekday:'long',day:'numeric'}))+' a las '+hm(m.t)+'</div><div class="lkm"><b>'+esc(x.l)+'</b><strong>'+Math.round(x.p*100)+'<i>%</i></strong></div><div class="lkf"><span>Compensa desde cuota <b>'+f2(minOdds(x.p))+'</b></span><button class="btn" data-act="open" data-id="'+m.id+'">Ver análisis</button></div>';
}
function lockTo(id){
  const b=RB.find(x=>x.m.id===id);if(!b)return;
  RS=id;
  document.querySelectorAll('.bl').forEach(e=>e.setAttribute('aria-pressed',e.dataset.id===id));
  $('#lk').innerHTML=lockHtml(b.m);
  let d=((b.a-RA)%360+540)%360-180;
  const sw=$('.sw');
  if(!RI){RI=true;sw.classList.add('intro');d=360+b.a}
  RA+=d;
  requestAnimationFrame(()=>requestAnimationFrame(()=>{sw.style.transform='rotate('+RA+'deg)'}));
}
function renderHero(){
  const el=$('#hero'),R=radarSet(),P=(r,a)=>{const t=(a-90)*Math.PI/180;return[50+r*Math.cos(t),50+r*Math.sin(t)]};
  /* el radio es dato: 34 % de favorito en el borde, 100 % en el centro */
  const rad=p=>7+(1-(Math.min(1,Math.max(.34,p))-.34)/.66)*25;
  let g='<circle class="face" cx="180" cy="180" r="172"/><circle class="rim" cx="180" cy="180" r="172"/>';
  for(let i=0;i<72;i++){const big=i%6===0,a=P(47.2,i*5),b=P(big?44.8:46,i*5);g+='<line class="tk'+(big?' big':'')+'" x1="'+(a[0]*3.6).toFixed(1)+'" y1="'+(a[1]*3.6).toFixed(1)+'" x2="'+(b[0]*3.6).toFixed(1)+'" y2="'+(b[1]*3.6).toFixed(1)+'"/>'}
  [.4,.6,.8].forEach(p=>{const r=rad(p)*3.6;g+='<circle class="rg" cx="180" cy="180" r="'+r.toFixed(1)+'"/><text x="180" y="'+(180-r).toFixed(1)+'" stroke="var(--card2)" stroke-width="5" paint-order="stroke">'+Math.round(p*100)+' %</text>'});
  const n=R.l.length,step=n?Math.min(60,316/n):0;let last='',bl='';
  RB=R.l.map((m,i)=>({m,a:n?(360-step*n)/2+step*(i+.5):0}));
  RB.forEach(({m,a})=>{
    const lab=R.one?hm(m.t):new Date(m.t).toLocaleDateString('es-ES',{timeZone:TZ,weekday:'short'}).replace('.','');
    if(lab!==last){const q=P(41.6,a);g+='<text class="hr" x="'+(q[0]*3.6).toFixed(1)+'" y="'+(q[1]*3.6).toFixed(1)+'">'+lab+'</text>';last=lab}
    const h=m.p[0]>=m.p[2],pf=Math.max(m.p[0],m.p[2]),q=P(rad(pf),a);
    bl+='<button class="bl" data-act="lock" data-id="'+m.id+'" aria-pressed="false" style="left:'+q[0].toFixed(2)+'%;top:'+q[1].toFixed(2)+'%" aria-label="'+esc(m.hn)+' – '+esc(m.an)+', '+hm(m.t)+'. Favorito '+esc(h?m.hn:m.an)+' con '+pc(pf)+'">'+mcr(m,h,34)+'</button>';
  });
  const when=!n?'':R.one?dlab(R.k):'Próximos días';
  el.innerHTML=(n?'<div class="rdw"><div class="rd"><svg viewBox="0 0 360 360" aria-hidden="true">'+g+'</svg><div class="sw" style="transform:rotate('+RA+'deg)"></div><span class="hub"></span>'+bl+'</div></div>':'')+
    (n?'<div class="lk" id="lk" aria-live="polite"></div><p class="rdn"><b>'+when.replace(/^./,c=>c.toUpperCase())+'</b>, '+(R.n>n?'los '+n+' partidos con favorito más claro de '+R.n:n+(n===1?' partido':' partidos'))+'. Cada escudo es el favorito: cuanto más cerca del centro, más probable es que gane. En el sentido de las agujas, por hora de inicio.</p>':
    '<div class="lk"><div class="lkt">'+(D.generated?'No hay partidos próximos con estos filtros.':'Cuando el motor corra por primera vez, aparecerán aquí los partidos.')+'</div></div>');
  if(!n)return;
  let id=RS;
  if(!RB.some(x=>x.m.id===id)){const c=RB.map(x=>({id:x.m.id,p:topPick(x.m)?topPick(x.m).p:0})).sort((a,b)=>(b.p<=.86)-(a.p<=.86)||b.p-a.p);id=c[0].id}
  lockTo(id);
}
function renderChips(){
  const used=new Set(D.matches.map(m=>m.lg));
  const ls=[['all','Todas']].concat(Object.keys(LG).filter(k=>used.has(k)||(D.leagues||[]).includes(k)).map(k=>[k,LG[k].n]));
  $('#chips').innerHTML=ls.map(([k,n])=>'<button class="chip" data-lg="'+k+'" aria-pressed="'+(S.lg===k)+'">'+n+'</button>').join('');
}
function renderSoon(){
  const el=$('#soon'),T=live().filter(m=>{const d=Date.parse(m.t)-now();return d>0&&d<=60*6e4});
  el.innerHTML=T.slice(0,3).map(m=>'<div>⏱ Empieza en '+Math.max(1,Math.round((Date.parse(m.t)-now())/6e4))+' min: '+esc(m.hn)+' – '+esc(m.an)+'</div>').join('');
}
const NT={};
function pushNote(t,b){
  try{if('serviceWorker' in navigator)navigator.serviceWorker.ready.then(r=>r.showNotification(t,{body:b,icon:'icon-192.png'})).catch(()=>{});else new Notification(t,{body:b})}catch(e){}
}
function notifyCheck(){
  if(!S.notify||!('Notification' in window)||Notification.permission!=='granted')return;
  live().forEach(m=>{const d=Date.parse(m.t)-now();if(d>0&&d<=30*6e4&&!NT[m.id]&&picks(m).length){NT[m.id]=1;const p=picks(m)[0];pushNote('Empieza en '+Math.round(d/6e4)+' min: '+m.hn+' – '+m.an,p.l+' · '+pc(p.p)+' · cuota mínima '+f2(minOdds(p.p)))}});
}

/* ---------- escudos ---------- */
const ini=n=>{const w=String(n||'?').split(/[\s.\-]+/).filter(x=>x&&!/^(cf|fc|ud|cd|sd|ca|rc|sc|ac|as|ss|us|afc|ue|fk|sv|de|la|el|the)$/i.test(x)),a=w.length>1?w[0][0]+w[1][0]:(w[0]||String(n||'?')).slice(0,2);return esc(a.toUpperCase())};
const phCss=sz=>'width:'+sz+'px;height:'+sz+'px;font-size:'+Math.max(9,Math.round(sz*.38))+'px';
const crest=(u,n,sz)=>{sz=sz||26;return u?'<img class="ct" src="'+esc(u)+'" alt="" loading="lazy" width="'+sz+'" height="'+sz+'" style="padding:'+Math.round(sz*.13)+'px" data-n="'+ini(n)+'">':'<span class="ct" style="'+phCss(sz)+'">'+ini(n)+'</span>'};
const mcr=(m,h,sz)=>h?crest(m.hc||tcr(m.lg,m.hn),m.hn,sz):crest(m.ac||tcr(m.lg,m.an),m.an,sz);
const tcr=(lg,name)=>{const T=D.tables&&D.tables[lg];const r=T&&T.find(x=>x.n===name);return r&&r.cr?r.cr:null};
document.addEventListener('error',e=>{const t=e.target;if(t&&t.tagName==='IMG'&&t.classList.contains('ct')){const sp=document.createElement('span');sp.className='ct';sp.style.cssText=phCss(+t.getAttribute('width')||26);sp.textContent=t.dataset.n||'?';t.replaceWith(sp)}},true);

/* ---------- piezas comunes ---------- */
const LTR={W:'G',D:'E',L:'P'};
const formHtml=s=>(s||'').split('').map(c=>'<i class="fl '+c+'" title="'+({W:'Ganó',D:'Empató',L:'Perdió'})[c]+'">'+LTR[c]+'</i>').join('')||'<span class="mut">sin datos</span>';
const beam=m=>'<div class="pb" aria-hidden="true"><i class="h" style="flex:'+m.p[0]+'"></i><i class="d" style="flex:'+m.p[1]+'"></i><i class="a" style="flex:'+m.p[2]+'"></i></div>';
function probBar(m){
  const v=m.p.map(x=>Math.round(x*100)),mx=Math.max.apply(null,v);
  return'<div class="big"><div class="odds3">'+[['Gana local',0],['Empate',1],['Gana visitante',2]].map(x=>'<div class="'+(v[x[1]]===mx?'tp':'')+'">'+v[x[1]]+'%<small>'+x[0]+'</small></div>').join('')+'</div>'+beam(m)+'</div>';
}
function pickRow(m,x){
  const id=m.id+':'+x.k,[cls,txt]=valueTxt(id,x.p),e=effOdd(id);
  const val=S.odds[id]!=null&&S.odds[id]!==''?S.odds[id]:(e&&e.auto?f2(e.o):'');
  return'<div class="pk"><div class="pt"><b>'+esc(x.l)+'</b><small>'+x.t+'</small></div><div class="pn">'+pc(x.p)+'<small>mín. '+f2(minOdds(x.p))+'</small></div><button class="ad" data-act="add" data-id="'+id+'" aria-pressed="'+!!C[id]+'" aria-label="Añadir a mi combinada">+</button><label class="wi">Cuota '+(e&&e.auto&&!S.odds[id]?'de Winamax':'que te dan')+' <input data-odds="'+id+'" data-p="'+x.p+'" inputmode="decimal" placeholder="1,50" value="'+esc(val)+'"><span class="vl '+cls+'" data-v="'+id+'">'+txt+'</span></label></div>';
}
const cdTxt=m=>{const d=Date.parse(m.t)-now();if(d<=0||d>48*36e5)return'';const mi=Math.round(d/6e4);return' · en '+(mi<60?mi+' min':Math.floor(mi/60)+' h'+(mi%60?' '+(mi%60)+' min':''))};

/* ---------- partidos ---------- */
function card(m){
  const started=Date.parse(m.t)<=now(),pr=m.p?m.p.map(x=>Math.round(x*100)):null,mx=pr?Math.max.apply(null,pr):0,sub=[];
  const team=(h,n,v)=>'<div class="tmr'+(v===mx&&pr?' tp':'')+'">'+mcr(m,h,28)+'<span>'+esc(n)+'</span>'+(S.fav.includes(n)?'<i class="fv" title="Favorito">★</i>':'')+(pr?'<em>'+v+'<small>%</small></em>':'')+'</div>';
  if(pr)sub.push('<span>Empate <b>'+pr[1]+' %</b></span>');
  if(m.xg)sub.push('<span>Goles <b>'+f1(m.xg[0]+m.xg[1])+'</b></span>');
  if(m.st)sub.push('<span>Córners <b>'+f1(m.st.c.tot)+'</b></span><span>Tarjetas <b>'+f1(m.st.t.tot)+'</b></span>');
  const ic=injCount(m);if(ic)sub.push('<span><b>'+ic+'</b> baja'+(ic>1?'s':'')+'</span>');
  if(hasValue(m))sub.push('<span class="val">Con valor</span>');
  const d=Date.parse(m.t)-now(),mi=Math.round(d/6e4);
  return'<article class="mr" data-open="'+m.id+'" tabindex="0" role="button" aria-label="'+esc(m.hn)+' – '+esc(m.an)+', '+hm(m.t)+(pr?'. Local '+pr[0]+' %, empate '+pr[1]+' %, visitante '+pr[2]+' %':'')+'"><div class="mrt"><b>'+hm(m.t)+'</b><small>'+(started?'<span class="live">En juego</span>':d>48*36e5?'':'en '+(mi<60?mi+' min':Math.round(mi/60)+' h'))+'</small></div>'+
  '<div><div class="mrn">'+team(true,m.hn,pr&&pr[0])+team(false,m.an,pr&&pr[2])+'</div>'+(pr?beam(m):'')+(sub.length?'<div class="mrs">'+sub.join('')+'</div>':'')+'</div></article>';
}
function viewP(){
  if(!D.generated)return setupBox();
  const T=live().filter(mOK);
  let h='';
  if(!T.length)h='<div class="empty">'+(S.lg!=='all'&&D.notes&&D.notes[S.lg]?esc(D.notes[S.lg]):(S.q||S.vo||S.ib||S.range!=='all'?'Nada con estos filtros.':'No hay partidos próximos en esta selección.'))+'</div>';
  let last='';
  const days=[];T.forEach(m=>{const k=dkey(m.t);let g=days.find(x=>x.k===k);if(!g){g={k,l:[]};days.push(g)}let q=g.l.find(x=>x.lg===m.lg);if(!q){q={lg:m.lg,m:[]};g.l.push(q)}q.m.push(m)});
  days.forEach(g=>{h+='<h2 class="day">'+dlab(g.k)+'</h2>';g.l.forEach(q=>{h+='<section class="lgc"><div class="lgh"><span class="dot" style="background:'+L(q.lg).c+'"></span><b>'+L(q.lg).n+'</b><small>'+q.m.length+(q.m.length===1?' partido':' partidos')+'</small></div>'+q.m.map(card).join('')+'</section>'})});
  const R=D.matches.filter(m=>m.s==='final'&&lgOK(m)&&mq(m)).sort((a,b)=>b.t.localeCompare(a.t));
  if(R.length)h+='<details class="box"><summary style="margin:0">Resultados recientes ('+R.length+')</summary>'+R.map(m=>'<div class="res"><span class="dot" style="background:'+L(m.lg).c+'"></span><span>'+esc(m.hn)+' – '+esc(m.an)+'</span><b>'+m.sc[0]+'–'+m.sc[1]+'</b></div>').join('')+'</details>';
  return h;
}
function setupBox(){
  return'<div class="box"><h3>Falta el primer arranque</h3><p>La app lee los datos que prepara su motor en GitHub. Todavía no ha corrido ni una vez. Sigue los pasos de la pestaña Info (son unos 5 minutos) y vuelve aquí.</p></div>';
}

/* ---------- ficha del partido ---------- */
function teamBox(name,t){
  if(!t)return'';
  return'<div class="tc"><b>'+esc(name)+'</b><div class="fm">'+formHtml(t.f)+'</div>'+
  (t.gf!=null?'Últimos 5: '+f1(t.gf)+' goles a favor, '+f1(t.ga)+' en contra<br>':'')+(t.pos?'Puesto '+t.pos+' · '+t.pts+' pts ('+t.pl+' PJ)<br>':'')+(t.elo?'Elo '+t.elo+'<br>':'')+(t.rd!=null?'Descanso: '+f1(t.rd)+' días':'')+'</div>';
}
function injList(name,l){
  return'<div style="margin-top:6px"><b class="rcn">'+esc(name)+'</b>'+(l&&l.length?l.map(x=>'<div class="pl2"><span>'+esc(x.n)+'</span><span class="b '+(x.t==='dud'?'q':'')+'">'+(x.t==='dud'?'Duda':'Fuera')+'</span><small class="mut">'+esc(x.r)+'</small></div>').join(''):'<p style="margin:2px 0">Sin bajas registradas.</p>')+'</div>';
}
const srcOff=s=>!s||String(s).startsWith('no configurada');
function sheetHtml(m){
  const k=S.stab||'an',c=m.p?confidence(m):null;
  let h='<button class="sx" data-act="close" aria-label="Cerrar">✕</button><div class="shl"><span class="dot" style="background:'+L(m.lg).c+'"></span>'+L(m.lg).n+', '+dlab(dkey(m.t)).split(' · ').pop()+'</div><div class="shm"><div class="sht">'+mcr(m,true,76)+'<b>'+esc(m.hn)+'</b></div><div class="shc"><b>'+hm(m.t)+'</b><small>'+cdTxt(m).replace(/^ · /,'')+'</small></div><div class="sht">'+mcr(m,false,76)+'<b>'+esc(m.an)+'</b></div></div>';
  if(m.p)h+=probBar(m)+'<div class="fx">'+(m.xg?'<div><small>Goles esperados</small><b>'+f1(m.xg[0])+' – '+f1(m.xg[1])+'</b></div><div><small>Marcador</small><b>'+m.ml[0]+' – '+m.ml[1]+'</b></div>':'')+'<div><small>Fiabilidad</small><b>'+c.l+'</b></div></div><p class="cn">Cuota justa: local '+f2(1/m.p[0])+', empate '+f2(1/m.p[1])+', visitante '+f2(1/m.p[2])+'.</p>';
  h+=statTabs(m)+(k==='an'?picksHtml(m)+injHtml(m):k==='mk'?oddsHtml(m):k==='fo'?formBoxHtml(m):'');
  h+='<div class="frm">'+[m.hn,m.an].map(n=>'<button class="btn g" data-act="fav" data-t="'+esc(n)+'">'+(S.fav.includes(n)?'★ Siguiendo ':'☆ Seguir ')+esc(n)+'</button>').join('')+'</div><div class="frm"><button class="btn g" data-act="ics" data-id="'+m.id+'">Añadir al calendario</button><button class="btn g" data-act="share" data-id="'+m.id+'">Compartir</button></div><div class="frm"><button class="btn" data-act="toA" data-id="'+m.id+'">Analizar este partido</button><button class="btn g" data-act="copy" data-id="'+m.id+'">Copiar análisis</button></div><p class="cn" id="cpm">«Copiar análisis» deja en el portapapeles un resumen para pegarlo en cualquier asistente de IA y pedirle su opinión.</p>';
  return h;
}
function oddsHtml(m){
  const sr=D.src||{};let h='';
  /* cuotas */
  if(m.od){
    const E=edges(m);
    h+='<div class="sec"><h4>Cuotas de Winamax</h4><table class="od"><thead><tr><th>Mercado</th><th>Cuota</th><th>Modelo</th><th>Ventaja</th></tr></thead><tbody>'+E.map(x=>{const c=x.e>=.05?'g':x.e>0?'y':'r';return'<tr><td>'+esc(x.l)+'</td><td>'+f2(x.o)+'</td><td>'+pc(x.p)+'</td><td class="'+c+'">'+(x.e>0?'+':'−')+f1(Math.abs(x.e)*100)+' %</td></tr>'}).join('')+'</tbody></table>'+
    '<p class="cn">Winamax Francia, cuotas '+ago(m.od.t)+'. En Winamax España pueden diferir y cambian. Ventaja = probabilidad del modelo × cuota − 1. Una ventaja grande casi siempre es un error del modelo o una baja que no ve, no un regalo.</p></div>';
  }else h+='<div class="sec"><h4>Cuotas de Winamax</h4><p>'+(srcOff(sr.odds)?'Sin cuotas automáticas. Se activan con una clave gratis de The Odds API (paso opcional del README); mientras tanto, escribe tú la cuota en cada pick.':String(sr.odds||'').startsWith('error')?'No se pudieron bajar las cuotas: '+esc(sr.odds):'Winamax no ha publicado todavía este partido o no se pudo emparejar.')+'</p></div>';
  return h;
}
function formBoxHtml(m){
  const d=m.d||{};let h='';
  /* forma */
  if(d.h&&d.a)h+='<div class="sec"><h4>Forma y datos</h4><div class="two">'+teamBox(m.hn,d.h)+teamBox(m.an,d.a)+'</div><p class="cn">Forma: últimos 5 partidos de esta competición (G ganó, E empató, P perdió; el último a la derecha). Elo propio calculado con los resultados.</p></div>';
  /* duelos */
  if(d.h2h&&d.h2h.length){
    let w1=0,w2=0,dr=0;d.h2h.forEach(x=>{const s=x.s;if(s[0]===s[1])dr++;else if((s[0]>s[1])===(x.h===m.hn))w1++;else w2++});
    h+='<div class="sec"><h4>Duelos directos</h4><p style="margin-top:0">'+esc(m.hn)+' '+w1+' · empates '+dr+' · '+esc(m.an)+' '+w2+'</p>'+d.h2h.map(x=>'<div class="h2"><span>'+x.t.slice(8)+'/'+x.t.slice(5,7)+'</span><span>'+esc(x.h)+' – '+esc(x.a)+'</span><b>'+x.s[0]+'–'+x.s[1]+'</b></div>').join('')+'<p class="cn">Solo los de esta temporada y esta competición: la muestra es pequeña.</p></div>';
  }
  return h;
}
function injHtml(m){
  const sr=D.src||{};let h='';
  /* lesiones */
  h+='<div class="sec"><h4>Bajas</h4>'+(m.inj?injList(m.hn,m.inj.h)+injList(m.an,m.inj.a)+'<p class="cn">Las bajas no cambian el porcentaje del modelo: son contexto para que decidas tú. Si falta una pieza clave, baja tu confianza en el pick de ese equipo.</p>':
    '<p>'+(srcOff(sr.af)?'Sin datos de bajas. Se activan con una clave gratis de API-Football (paso opcional del README).':String(sr.af||'').startsWith('error')?'No se pudieron bajar: '+esc(sr.af):'API-Football no tiene datos de bajas para este partido.')+'</p>')+'</div>';
  return h;
}
function picksHtml(m){
  const ps=picks(m);
  return ps.length?'<div class="sec"><h4>Picks y cuota mínima</h4>'+ps.map(x=>pickRow(m,x)).join('')+'</div>':'';
}


/* ---------- mercados derivados del modelo ---------- */
function matrix(m){
  if(!m.xg||!m.p)return null;
  const N=9,pois=l=>{const a=[Math.exp(-l)];for(let k=1;k<N;k++)a.push(a[k-1]*l/k);return a};
  const ph=pois(m.xg[0]),pa=pois(m.xg[1]),M=[];
  let H=0,D=0,A=0;
  for(let i=0;i<N;i++){M.push([]);for(let j=0;j<N;j++){const v=ph[i]*pa[j];M[i].push(v);if(i>j)H+=v;else if(i===j)D+=v;else A+=v}}
  const fH=m.p[0]/H,fD=m.p[1]/D,fA=m.p[2]/A;let T=0;
  for(let i=0;i<N;i++)for(let j=0;j<N;j++){M[i][j]*=i>j?fH:i===j?fD:fA;T+=M[i][j]}
  for(let i=0;i<N;i++)for(let j=0;j<N;j++)M[i][j]/=T;
  return M;
}
function sumM(M,f){let t=0;for(let i=0;i<M.length;i++)for(let j=0;j<M.length;j++)if(f(i,j))t+=M[i][j];return t}
function marketList(m){
  const M=matrix(m);if(!M)return null;
  const[h,d,a]=m.p,S2=f=>sumM(M,f);
  const g=[['Doble oportunidad',[['1X · '+m.hn+' o empate',h+d],['X2 · '+m.an+' o empate',a+d],['12 · Gana alguno',h+a]]],
   ['Empate no apuesta',[[m.hn+' (empate = devuelve)',h/(1-d)],[m.an+' (empate = devuelve)',a/(1-d)]]],
   ['Ventaja por goles',[[m.hn+' gana por 2 o más',S2((i,j)=>i-j>=2)],[m.an+' gana por 2 o más',S2((i,j)=>j-i>=2)],['Gana por exactamente 1',S2((i,j)=>Math.abs(i-j)===1)]]],
   ['Goles de cada equipo',[[m.hn+' marca 1 o más',S2(i=>i>=1)],[m.hn+' marca 2 o más',S2(i=>i>=2)],[m.an+' marca 1 o más',S2((i,j)=>j>=1)],[m.an+' marca 2 o más',S2((i,j)=>j>=2)]]],
   ['Portería a cero',[[m.hn+' no encaja',S2((i,j)=>j===0)],[m.an+' no encaja',S2(i=>i===0)],['Ambos marcan · no',S2((i,j)=>i===0||j===0)]]],
   ['Total de goles',[['Más de 0,5',S2((i,j)=>i+j>=1)],['Más de 1,5',S2((i,j)=>i+j>=2)],['Más de 2,5',S2((i,j)=>i+j>=3)],['Más de 3,5',S2((i,j)=>i+j>=4)],['Más de 4,5',S2((i,j)=>i+j>=5)],['Total par',S2((i,j)=>(i+j)%2===0)],['Total impar',S2((i,j)=>(i+j)%2===1)]]]];
  const ex=[];for(let i=0;i<M.length;i++)for(let j=0;j<M.length;j++)ex.push([i+'–'+j,M[i][j]]);
  ex.sort((x,y)=>y[1]-x[1]);
  return{g,ex:ex.slice(0,6)};
}
function mkRow(l,p){return'<tr><td>'+esc(l)+'</td><td>'+pc(p)+'</td><td>'+f2(minOdds(p))+'</td></tr>'}

/* ---------- tablas y comparativa ---------- */
function tbOf(m,side){const T=D.tables&&D.tables[m.lg],n=m.tb&&m.tb[side];return T&&n?T.find(x=>x.n===n)||null:null}
function cmpRow(lab,a,b,fa,fb,low){
  if(a==null||b==null)return'';
  const t=(a+b)||1,pa=Math.max(4,Math.min(96,a/t*100)),better=a===b?0:(a>b)!==!!low?1:2;
  return'<div class="cr"><div class="cv'+(better===1?' b':'')+'">'+fa+'</div><div class="cm"><span>'+lab+'</span><i><u style="width:'+pa+'%"></u></i></div><div class="cv'+(better===2?' b':'')+'">'+fb+'</div></div>';
}
function compareHtml(m){
  const d=m.d||{},st=m.st,A=tbOf(m,'h'),B=tbOf(m,'a');let h='';
  h+='<div class="cr hd"><div class="cv">'+mcr(m,true,40)+'<br>'+esc(m.hn)+'</div><div class="cm"></div><div class="cv">'+mcr(m,false,40)+'<br>'+esc(m.an)+'</div></div>';
  if(d.h&&d.a){
    h+=cmpRow('Elo',d.h.elo,d.a.elo,d.h.elo,d.a.elo);
    if(d.h.f&&d.a.f)h+='<div class="cr"><div class="cv"><span class="fm">'+formHtml(d.h.f)+'</span></div><div class="cm"><span>Forma</span></div><div class="cv"><span class="fm">'+formHtml(d.a.f)+'</span></div></div>';
  }
  if(A&&B){
    h+=cmpRow('Puesto',A.pos,B.pos,A.pos+'.º',B.pos+'.º',true);
    const ppg=x=>x.pts/x.pl,gf=x=>x.gf/x.pl,ga=x=>x.ga/x.pl;
    h+=cmpRow('Puntos por partido',ppg(A),ppg(B),f2(ppg(A)),f2(ppg(B)));
    h+=cmpRow('Goles a favor / partido',gf(A),gf(B),f2(gf(A)),f2(gf(B)));
    h+=cmpRow('Goles en contra / partido',ga(A),ga(B),f2(ga(A)),f2(ga(B)),true);
    const H=A.hm,V=B.aw;
    if(H.pl&&V.pl){
      h+='<div class="cr sub"><div class="cm"><span>'+esc(m.hn)+' en casa · '+esc(m.an)+' fuera</span></div></div>';
      h+='<div class="cr"><div class="cv">'+H.w+'-'+H.d+'-'+H.l+'</div><div class="cm"><span>Récord (G-E-P)</span></div><div class="cv">'+V.w+'-'+V.d+'-'+V.l+'</div></div>';
      h+=cmpRow('Goles a favor',H.gf/H.pl,V.gf/V.pl,f2(H.gf/H.pl),f2(V.gf/V.pl));
      h+=cmpRow('Goles en contra',H.ga/H.pl,V.ga/V.pl,f2(H.ga/H.pl),f2(V.ga/V.pl),true);
    }
  }else if(d.h&&d.a&&d.h.gf!=null){
    h+=cmpRow('Goles a favor (últ. 5)',d.h.gf,d.a.gf,f1(d.h.gf),f1(d.a.gf));
    h+=cmpRow('Goles en contra (últ. 5)',d.h.ga,d.a.ga,f1(d.h.ga),f1(d.a.ga),true);
  }
  if(st){
    h+='<div class="cr sub"><div class="cm"><span>Medias de los últimos 10</span></div></div>';
    [['c','Córners a favor',0,0],['c','Córners en contra',1,1],['s','Tiros a favor',0,0],['sot','A puerta a favor',0,0],['sot','A puerta en contra',1,1],['t','Tarjetas',0,0]].forEach(x=>{
      const a=st[x[0]].fh[x[2]],b=st[x[0]].fa[x[2]];h+=cmpRow(x[1],a,b,f1(a),f1(b),x[3]===1&&x[0]!=='c'?true:false)});
  }
  if(!A&&!st&&!(d.h&&d.a))h='<p>Aún no hay datos para comparar estos equipos.</p>';
  const Hh=pfv(m,'h'),Vv=pfv(m,'a'),lg0=m.pf&&m.pf.lg;
  if(Hh&&Vv&&lg0){
    const r=(l,a,b,c,fm)=>'<tr><td>'+l+'</td><td>'+fm(a)+'</td><td>'+fm(b)+'</td><td>'+(c==null?'—':fm(c))+'</td></tr>',P=x=>Math.round(x*100)+' %';
    h+='<h4 style="margin-top:16px">Perfil de la temporada</h4><table class="od"><thead><tr><th></th><th>'+esc(m.hn)+(Hh.v?' (casa)':'')+'</th><th>'+esc(m.an)+(Vv.v?' (fuera)':'')+'</th><th>Liga</th></tr></thead><tbody>'+
    r('Goles a favor',Hh.s.gf,Vv.s.gf,lg0.g/2,f2)+r('Goles en contra',Hh.s.ga,Vv.s.ga,lg0.g/2,f2)+r('Más de 2,5',Hh.s.o25,Vv.s.o25,lg0.o25,P)+r('Ambos marcan',Hh.s.bt,Vv.s.bt,lg0.bt,P)+r('Portería a cero',Hh.s.cs,Vv.s.cs,null,P)+r('Sin marcar',Hh.s.fts,Vv.s.fts,null,P)+r('Córners (total del partido)',Hh.s.c,Vv.s.c,lg0.c,f1)+r('Tarjetas (total del partido)',Hh.s.t,Vv.s.t,lg0.t,f1)+'</tbody></table><p class="cn">Partidos de esta temporada. Entre paréntesis, solo los jugados en casa o fuera cuando hay al menos 4.</p>';
  }
  return h+radarSvg(m)+'<p class="cn">El destacado marca quién está mejor en cada fila (en las de «en contra», quien concede menos).</p>';
}
function tableHtml(m){
  const T=D.tables&&D.tables[m.lg];
  if(!T||!T.length)return'<p>No hay clasificación de esta competición (por ejemplo, Champions).</p>';
  const A=m.tb&&m.tb.h,B=m.tb&&m.tb.a;
  return'<div class="tbw"><table class="tl"><thead><tr><th>#</th><th>Equipo</th><th>PJ</th><th>DG</th><th>Pts</th><th>Forma</th></tr></thead><tbody>'+T.map(x=>'<tr class="'+(x.n===A||x.n===B?'hl':'')+'"><td>'+x.pos+'</td><td class="tn">'+crest(x.cr,x.n,24)+esc(x.n)+'</td><td>'+x.pl+'</td><td>'+(x.gf-x.ga>0?'+':'')+(x.gf-x.ga)+'</td><td><b>'+x.pts+'</b></td><td><span class="fm">'+formHtml(x.f)+'</span></td></tr>').join('')+'</tbody></table></div><p class="cn">Clasificación de la temporada (football-data.co.uk). Los dos equipos del partido están resaltados.</p>';
}

/* ---------- forma, tendencias y goleadores ---------- */
function recentHtml(m){
  const R=m.rc;if(!R)return'';
  const f=S.rcf||'all';
  const flt=x=>f==='all'||(f==='home'&&x[1]==='L')||(f==='away'&&x[1]==='V');
  let h='<div class="seg">'+[['all','Todos'],['home','En casa'],['away','Fuera']].map(x=>'<button class="'+(f===x[0]?'on':'')+'" data-act="rcf" data-k="'+x[0]+'">'+x[1]+'</button>').join('')+'</div><div class="two">';
  [['h',m.hn],['a',m.an]].forEach(([sd,nm])=>{
    const L=(R[sd]||[]).filter(x=>flt(x)).slice(-6).reverse();
    h+='<div><b class="rcn">'+esc(nm)+'</b>'+(L.length?L.map(x=>{const r=x[3]>x[4]?'W':x[3]<x[4]?'L':'D';return'<div class="rcr"><i class="fl '+r+'">'+LTR[r]+'</i><span>'+x[0]+' · '+(x[1]==='L'?'vs ':'en ')+esc(x[2])+'</span><b>'+x[3]+'–'+x[4]+'</b></div>'}).join(''):'<p class="cn">Sin partidos.</p>')+'</div>';
  });
  return h+'</div>';
}
function trendHtml(m){
  const T=m.tr;if(!T)return'';
  const all=[].concat(T.h||[],T.a||[]);
  if(!all.length)return'<p class="cn">Sin tendencias destacadas en estos equipos.</p>';
  return'<h4>Tendencias</h4>'+all.map(x=>'<div class="trr"><b>'+esc(x.tm)+'</b><span>'+esc(x.t)+'</span></div>').join('');
}
function scorersHtml(m){
  const S2=m.sc;if(!S2)return'';
  const rows=[].concat((S2.h||[]).map(x=>[m.hn,x]),(S2.a||[]).map(x=>[m.an,x])).sort((a,b)=>b[1].p-a[1].p);
  if(!rows.length)return'';
  return'<h4>Quién puede marcar</h4><table class="od"><thead><tr><th>Jugador</th><th>Prob.</th><th>Cuota mín.</th></tr></thead><tbody>'+rows.map(([t,x])=>'<tr><td>'+esc(x.n)+'<small class="mut"> · '+esc(t)+' · '+x.g+' goles en '+x.pl+'</small></td><td>'+pc(x.p)+'</td><td>'+f2(minOdds(x.p))+'</td></tr>').join('')+'</tbody></table><p class="cn">Aproximado: ritmo de goles del jugador ajustado a los goles que se esperan de su equipo. No sé si jugará de titular ni si está lesionado: confírmalo en las alineaciones.</p>';
}
function icsOf(m){
  const t=new Date(m.t),e=new Date(t.getTime()+105*6e4),z=d=>d.toISOString().replace(/[-:]/g,'').replace(/\.\d+/,'');
  return['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Radar Futbol//ES','BEGIN:VEVENT','UID:'+m.id+'@radar-futbol','DTSTAMP:'+z(new Date()),'DTSTART:'+z(t),'DTEND:'+z(e),'SUMMARY:'+m.hn+' - '+m.an,'DESCRIPTION:'+L(m.lg).n+(m.p?' · '+Math.round(m.p[0]*100)+'/'+Math.round(m.p[1]*100)+'/'+Math.round(m.p[2]*100)+' %':''),'END:VEVENT','END:VCALENDAR'].join('\r\n');
}
function viewL(){
  const T=D.tables||{},SC=D.scorers||{};
  const ks=Object.keys(LG).filter(k=>(T[k]&&T[k].length)||(SC[k]&&SC[k].length));
  if(!ks.length)return'<div class="empty">Aún no hay clasificaciones. Se rellenan en la próxima actualización automática.</div>';
  const k=ks.includes(S.lg)?S.lg:ks[0];
  let h='<div class="chips">'+ks.map(x=>'<button class="chip" data-lg="'+x+'" aria-pressed="'+(x===k)+'">'+LG[x].n+'</button>').join('')+'</div>';
  const tb=T[k]||[];
  if(tb.length)h+='<div class="sec"><h4>Clasificación</h4><div class="tbw"><table class="tl"><thead><tr><th>#</th><th>Equipo</th><th>PJ</th><th>DG</th><th>Pts</th><th>Forma</th></tr></thead><tbody>'+tb.map(x=>'<tr class="'+(S.fav.includes(x.n)?'hl':'')+'"><td>'+x.pos+'</td><td class="tn">'+crest(x.cr,x.n,24)+esc(x.n)+'</td><td>'+x.pl+'</td><td>'+(x.gf-x.ga>0?'+':'')+(x.gf-x.ga)+'</td><td><b>'+x.pts+'</b></td><td><span class="fm">'+formHtml(x.f)+'</span></td></tr>').join('')+'</tbody></table></div></div>';
  const sc=SC[k]||[];
  if(sc.length)h+='<div class="sec"><h4>Goleadores</h4><table class="tl"><thead><tr><th>#</th><th>Jugador</th><th>Equipo</th><th>PJ</th><th>Goles</th><th>Asist.</th></tr></thead><tbody>'+sc.slice(0,10).map((x,i)=>'<tr><td>'+(i+1)+'</td><td class="tn">'+esc(x.n)+'</td><td>'+esc(x.t)+'</td><td>'+x.pl+'</td><td><b>'+x.g+'</b></td><td>'+x.a+'</td></tr>').join('')+'</tbody></table></div>';
  return h;
}
function topTrends(){
  const out=[];
  live().filter(m=>mOK(m)&&Date.parse(m.t)>now()&&m.tr).forEach(m=>['h','a'].forEach(s=>(m.tr[s]||[]).forEach(x=>{if(x.k>=.75)out.push({m,x})})));
  out.sort((a,b)=>b.x.k-a.x.k);
  return out.slice(0,14);
}


/* ---------- análisis completo ---------- */
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function pfv(m,side){const o=m.pf&&m.pf[side];if(!o)return null;return o.v&&o.v.n>=4?{s:o.v,v:true}:o.a?{s:o.a,v:false}:null}
function radarVals(m,side){
  const pf=m.pf,st=m.st,d=m.d&&m.d[side];
  if(!pf||!pf.lg||!pf.h||!pf.a||!pf.h.a||!pf.a.a)return null;
  const A=pf[side].a,lg=pf.lg,fx=side==='h'?'fh':'fa';
  const hi=(x,avg)=>clamp(50*(avg>0?x/avg:1),8,100),lo=(x,avg)=>clamp(50*(x>0?avg/x:2),8,100);
  const v=[hi(A.gf,lg.g/2),lo(A.ga,lg.g/2)];
  if(st){v.push(hi(st.sot[fx][0],st.sot.lg/2),hi(st.c[fx][0],st.c.lg/2),lo(st.t[fx][0],st.t.lg/2))}else{v.push(50,50,50)}
  const f=d&&d.f?d.f:'';let pts=0;f.split('').forEach(c=>{pts+=c==='W'?3:c==='D'?1:0});
  v.push(f.length?clamp(pts/(f.length*3)*100,8,100):50);
  return v;
}
function radarSvg(m){
  const a=radarVals(m,'h'),b=radarVals(m,'a');if(!a||!b)return'';
  const labs=['Ataque','Defensa','Tiros a puerta','Córners','Disciplina','Forma'],N=6,R=84,cx=150,cy=112;
  const pt=(k,r)=>{const an=-Math.PI/2+k*2*Math.PI/N;return[cx+r*Math.cos(an),cy+r*Math.sin(an)]};
  const poly=v=>v.map((x,k)=>pt(k,R*x/100).map(n=>n.toFixed(1)).join(',')).join(' ');
  let g='';[.5,1].forEach(f=>{g+='<polygon points="'+labs.map((_,k)=>pt(k,R*f).map(n=>n.toFixed(1)).join(',')).join(' ')+'" fill="none" stroke="var(--line)"/>'});
  labs.forEach((l,k)=>{const[x,y]=pt(k,R),[tx,ty]=pt(k,R+16);g+='<line x1="'+cx+'" y1="'+cy+'" x2="'+x.toFixed(1)+'" y2="'+y.toFixed(1)+'" stroke="var(--line)"/><text x="'+tx.toFixed(1)+'" y="'+(ty+4).toFixed(1)+'" text-anchor="middle" font-size="11" fill="var(--mute)">'+l+'</text>'});
  g+='<polygon points="'+poly(a)+'" fill="var(--h)" fill-opacity=".16" stroke="var(--h)" stroke-width="2"/><polygon points="'+poly(b)+'" fill="var(--a)" fill-opacity=".16" stroke="var(--a)" stroke-width="2"/>';
  return'<svg class="radar" viewBox="0 0 300 225" role="img" aria-label="Perfil de ambos equipos">'+g+'</svg><div class="rlg"><span><i style="background:var(--h)"></i>'+esc(m.hn)+'</span><span><i style="background:var(--a)"></i>'+esc(m.an)+'</span></div><p class="cn">50 = media de la liga; más lejos del centro, mejor. En «Disciplina» y «Defensa» cuenta tener menos tarjetas y encajar menos.</p>';
}
function confidence(m){
  let pts=0;const why=[];
  const n=Math.min(m.pf&&m.pf.h&&m.pf.h.a?m.pf.h.a.n:0,m.pf&&m.pf.a&&m.pf.a.a?m.pf.a.a.n:0);
  if(n>=10){pts+=2;why.push('hay '+n+'+ partidos de cada equipo esta temporada')}else if(n>=6){pts+=1;why.push('muestra media ('+n+' partidos)')}else why.push('pocos partidos de referencia');
  if(m.od&&m.od['1']&&m.od['X']&&m.od['2']){const o=m.od,i1=1/o['1'],ix=1/o['X'],i2=1/o['2'],t=i1+ix+i2,dif=Math.max(Math.abs(m.p[0]-i1/t),Math.abs(m.p[1]-ix/t),Math.abs(m.p[2]-i2/t));
    if(dif<.06){pts+=2;why.push('el modelo y Winamax coinciden')}else if(dif<.12){pts+=1;why.push('el modelo y Winamax difieren algo')}else why.push('el modelo y Winamax difieren mucho')}
  else why.push('sin cuotas para contrastar');
  const inj=injCount(m);if(inj>=2){pts-=1;why.push('hay bajas que el modelo no ve')}
  return{l:pts>=3?'Alta':pts>=2?'Media':'Baja',pts,why};
}
function analysisHtml(m){
  if(!m.p)return'<p>Sin datos del modelo para este partido.</p>';
  const[ph,pd,pa]=m.p,d=m.d||{},st=m.st,pf=m.pf,A=tbOf(m,'h'),B=tbOf(m,'a'),H=pfv(m,'h'),V=pfv(m,'a'),lg=pf&&pf.lg;
  const fav=ph>=pa?m.hn:m.an,pfav=Math.max(ph,pa),sec=[];
  const GEP=f=>f.replace(/W/g,'G').replace(/D/g,'E').replace(/L/g,'P').split('').join(' ');
  const p0=[];
  if(m.cup)p0.push(m.mk?'Partido de copa sin modelo propio (alguno de los equipos no está en una liga que sigo): las probabilidades salen de las cuotas de las casas sin su margen.':'Partido de copa: uso el modelo de la liga de los dos equipos. En copa influyen las rotaciones y los equipos inferiores, así que fíate menos.');
  p0.push(pfav<.42?'Partido muy igualado: el modelo da '+pc(ph)+' al local, '+pc(pd)+' al empate y '+pc(pa)+' a la visita.':esc(fav)+' parte como favorito con un '+pc(pfav)+' de ganar (cuota justa '+f2(1/pfav)+'); el empate vale un '+pc(pd)+'.');
  if(m.xg)p0.push('Los goles esperados son '+f1(m.xg[0])+' para '+esc(m.hn)+' y '+f1(m.xg[1])+' para '+esc(m.an)+' (total '+f1(m.xg[0]+m.xg[1])+')'+(lg?', frente a unos '+f1(lg.g)+' de media en la liga':'')+'.');
  sec.push(['Panorama',p0]);
  const p1=[];
  if(A&&B){
    p1.push(esc(m.hn)+' es '+A.pos+'.º con '+A.pts+' puntos en '+A.pl+' partidos ('+f2(A.pts/A.pl)+' por partido) y '+esc(m.an)+' es '+B.pos+'.º con '+B.pts+' en '+B.pl+' ('+f2(B.pts/B.pl)+').');
    if(A.hm.pl>=3&&B.aw.pl>=3)p1.push('En su campo, '+esc(m.hn)+' lleva '+A.hm.w+' victorias, '+A.hm.d+' empates y '+A.hm.l+' derrotas; '+esc(m.an)+' fuera suma '+B.aw.w+'-'+B.aw.d+'-'+B.aw.l+'.');
  }
  if(d.h&&d.h.f&&d.a&&d.a.f)p1.push('Forma reciente: '+esc(m.hn)+' '+GEP(d.h.f)+' · '+esc(m.an)+' '+GEP(d.a.f)+'.');
  if(d.h&&d.a&&d.h.rd!=null&&d.a.rd!=null){const lo=[[m.hn,d.h.rd],[m.an,d.a.rd]].filter(x=>x[1]<3.5);if(lo.length)p1.push('Ojo al descanso: '+lo.map(x=>esc(x[0])+' llega con '+f1(x[1])+' días').join(' y ')+'. Con menos de 3,5 días suele haber rotaciones y menos intensidad.')}
  if(p1.length)sec.push(['Contexto',p1]);
  const p2=[];
  if(H&&V&&lg){
    const ga=lg.g/2;
    p2.push(esc(m.hn)+' '+(H.v?'en casa':'en total')+' marca '+f2(H.s.gf)+' y encaja '+f2(H.s.ga)+' por partido; '+esc(m.an)+' '+(V.v?'fuera':'en total')+' marca '+f2(V.s.gf)+' y encaja '+f2(V.s.ga)+'. La media de la liga es '+f2(ga)+' por equipo.');
    const hAtk=H.s.gf>=ga*1.15,aDef=V.s.ga>=ga*1.15,aAtk=V.s.gf>=ga*1.15,hDef=H.s.ga>=ga*1.15;
    if(hAtk&&aDef)p2.push('Cruce favorable para el ataque local: '+esc(m.hn)+' marca por encima de la media y '+esc(m.an)+' defiende peor de lo normal.');
    if(aAtk&&hDef)p2.push('Cruce favorable para el ataque visitante: '+esc(m.an)+' marca por encima de la media y '+esc(m.hn)+' concede más de lo normal.');
    if(!(hAtk&&aDef)&&!(aAtk&&hDef))p2.push('No hay un cruce claramente desequilibrado entre ataque y defensa: el partido depende más del nivel general de cada equipo.');
  }
  if(p2.length)sec.push(['Ataque contra defensa',p2]);
  const p3=[];
  if(m.g){
    p3.push('Más de 2,5 goles: '+pc(m.g.o25)+' · ambos marcan: '+pc(m.g.bt)+' · más de 1,5: '+pc(m.g.o15)+'.');
    if(H&&V)p3.push('Esta temporada, '+pc(H.s.o25)+' de los partidos del local y '+pc(V.s.o25)+' de los del visitante acabaron con más de 2,5 goles; ambos marcaron en el '+pc(H.s.bt)+' y el '+pc(V.s.bt)+'.');
    const tr=[].concat((m.tr&&m.tr.h)||[],(m.tr&&m.tr.a)||[]).slice().sort((x,y)=>y.k-x.k).slice(0,2);
    if(tr.length)p3.push('Rachas destacadas: '+tr.map(x=>esc(x.tm)+' — '+esc(x.t).toLowerCase()).join('; ')+'.');
  }
  if(p3.length)sec.push(['Goles',p3]);
  const p4=[];
  if(st){
    const cmpv=(x,avg)=>x>avg*1.08?'más que la media':x<avg*.92?'menos que la media':'como la media';
    p4.push('Se esperan unos '+f1(st.c.tot)+' córners ('+cmpv(st.c.tot,st.c.lg)+' de '+f1(st.c.lg)+'), '+f1(st.t.tot)+' tarjetas ('+cmpv(st.t.tot,st.t.lg)+' de '+f1(st.t.lg)+') y '+f1(st.s.tot)+' tiros, '+f1(st.sot.tot)+' a puerta.');
  }
  if(p4.length)sec.push(['Córners, tarjetas y tiros',p4]);
  const p5=[];
  if(d.h2h&&d.h2h.length){let w1=0,w2=0,dr=0;d.h2h.forEach(x=>{const s2=x.s;if(s2[0]===s2[1])dr++;else if((s2[0]>s2[1])===(x.h===m.hn))w1++;else w2++});p5.push('Duelos directos esta temporada: '+esc(m.hn)+' '+w1+', empates '+dr+', '+esc(m.an)+' '+w2+'. Es una muestra pequeña, así que pesa poco.')}
  if(m.inj){['h','a'].forEach(sd=>{const l=(m.inj[sd]||[]).filter(x=>x.t!=='dud');if(l.length)p5.push('Bajas en '+esc(sd==='h'?m.hn:m.an)+': '+l.slice(0,4).map(x=>esc(x.n)).join(', ')+'. El modelo no las tiene en cuenta.')})}
  if(p5.length)sec.push(['Duelos y bajas',p5]);
  const p6=[];
  if(m.od){const E=edges(m).filter(x=>x.e>0).sort((x,y)=>y.e-x.e)[0];
    if(E)p6.push('Contra Winamax, la mayor diferencia está en «'+esc(E.l)+'»: el modelo da '+pc(E.p)+' y la cuota '+f2(E.o)+' implica menos. Es una ventaja teórica de '+f1(E.e*100)+' %, pero casi siempre refleja algo que el modelo no ve (alineaciones, bajas, motivación). Confírmalo antes de apostar.');
    else p6.push('Las cuotas de Winamax no dejan ninguna ventaja clara sobre el modelo en los mercados principales.')}
  else p6.push('No hay cuotas automáticas de este partido. Compara con la cuota mínima de cada selección en la pestaña Mercados.');
  sec.push(['Cuotas',p6]);
  const c=confidence(m),ml=marketList(m);let top='';
  if(ml){
    const all=[];ml.g.forEach(gr=>{if(['Total de goles','Doble oportunidad','Empate no apuesta'].includes(gr[0]))gr[1].forEach(x=>all.push(gr[0]==='Total de goles'?[x[0]+' goles',x[1]]:x))});
    const sol=all.filter(x=>x[1]>=.62&&x[1]<=.9&&!/^Total (par|impar)|0,5/.test(x[0])).sort((x,y)=>y[1]-x[1]).slice(0,3);
    const arr=all.filter(x=>x[1]>=.4&&x[1]<.62&&!/^Total (par|impar)/.test(x[0])).sort((x,y)=>y[1]-x[1]).slice(0,2);
    if(sol.length)top+='<div class="cv1"><b>Lo más sólido</b>'+sol.map(x=>'<div><span>'+esc(x[0])+'</span><i>'+pc(x[1])+'</i><small>mín. '+f2(minOdds(x[1]))+'</small></div>').join('')+'</div>';
    if(arr.length)top+='<div class="cv1"><b>Con más riesgo y más cuota</b>'+arr.map(x=>'<div><span>'+esc(x[0])+'</span><i>'+pc(x[1])+'</i><small>mín. '+f2(minOdds(x[1]))+'</small></div>').join('')+'</div>';
  }
  const lv=c.l==='Alta'?3:c.l==='Media'?2:1;
  let h='<div class="as"><h5>Conclusión</h5><p>'+p0[m.cup?1:0]+'</p><div class="rel"><span class="m" aria-hidden="true">'+[1,2,3].map(i=>'<i class="'+(i<=lv?'on':'')+'"></i>').join('')+'</span><b>Fiabilidad '+c.l.toLowerCase()+'</b></div><p class="cn" style="margin-top:0">'+c.why.join('; ').replace(/^./,x=>x.toUpperCase())+'.</p>'+top+'<p class="cn">La cuota mínima deja un 5 % de margen: por debajo no compensa. Que algo sea probable no significa que sea seguro.</p></div>';
  const rv=radarSvg(m);if(rv)h+='<div class="as"><h5>Perfil de los equipos</h5><div class="ac">'+rv+'</div></div>';
  p0.splice(m.cup?1:0,1);
  sec.filter(x=>x[1].length).forEach(x=>{h+='<div class="as"><h5>'+x[0]+'</h5>'+x[1].map(t=>'<p>'+t+'</p>').join('')+'</div>'});
  h+='<p class="cn">Análisis automático con los datos y el modelo de la app: no incluye noticias, alineaciones ni motivación.</p>';
  return h;
}

/* ---------- pestañas de estadísticas de la ficha ---------- */
const STABS=[['an','Análisis'],['g','General'],['mk','Mercados'],['cm','Comparar'],['fo','Forma'],['go','Goles'],['ti','Tiros'],['co','Córners'],['ta','Tarjetas'],['cl','Tabla']];
function lgRate(m,f){const F=D.matches.filter(x=>x.lg===m.lg&&x.s==='final'&&x.sc);if(F.length<20)return null;return F.filter(f).length/F.length}
function scard(lab,val,sub,pct,avg){
  return'<div class="sc"><span>'+lab+'</span><b>'+val+'</b><i><u style="width:'+Math.max(3,Math.min(100,pct))+'%"></u></i>'+(avg!=null?'<small>Media liga: <b>'+avg+'</b></small>':'')+'</div>';
}
function teamRow(m,lab,e,unit){
  return'<div class="tr2"><div class="tbx"><b>'+esc(m.hn)+'</b><span>'+f1(e.h)+'</span></div><div class="tbx"><b>'+esc(m.an)+'</b><span>'+f1(e.a)+'</span></div></div>'+
  '<p class="cn">A favor / en contra por partido (últimos 10): '+esc(m.hn)+' '+f1(e.fh[0])+' / '+f1(e.fh[1])+' · '+esc(m.an)+' '+f1(e.fa[0])+' / '+f1(e.fa[1])+'. Media de la liga: '+f1(e.lg)+' '+unit+' por partido.</p>';
}
function linesTable(e,word){
  return'<table class="od"><thead><tr><th>Línea</th><th>Prob.</th><th>Cuota mínima</th></tr></thead><tbody>'+Object.keys(e.lines).map(k=>{const p=e.lines[k];return'<tr><td>Más de '+k.replace('.',',')+'</td><td>'+pc(p)+'</td><td>'+f2(minOdds(p))+'</td></tr><tr><td>Menos de '+k.replace('.',',')+'</td><td>'+pc(1-p)+'</td><td>'+f2(minOdds(1-p))+'</td></tr>'}).join('')+'</tbody></table>';
}
function statTabs(m){
  const k=S.stab||'an',st=m.st,g=m.g,sr=D.src||{};
  let h='<div class="stabs" role="tablist">'+STABS.map(t=>'<button role="tab" class="'+(t[0]===k?'on':'')+'" data-act="stab" data-k="'+t[0]+'">'+t[1]+'</button>').join('')+'</div><div class="sec stb">';
  const nost='<p>'+(String(sr.fd||'').startsWith('error')?'No se pudieron bajar las estadísticas: '+esc(sr.fd):'Sin estadísticas de este partido: la competición no está cubierta (por ejemplo, la Champions) o aún no hay partidos de estos equipos.')+'</p>';
  if(k==='an'){h+=analysisHtml(m)}
  else if(k==='g'){
    h+='<div class="sg">';
    if(g){
      const r25=lgRate(m,x=>x.sc[0]+x.sc[1]>2.5),r15=lgRate(m,x=>x.sc[0]+x.sc[1]>1.5),rb=lgRate(m,x=>x.sc[0]>0&&x.sc[1]>0);
      h+=scard('Más de 2,5 goles',pc(g.o25),'',g.o25*100,r25!=null?pc(r25):null)+scard('Más de 1,5 goles',pc(g.o15),'',g.o15*100,r15!=null?pc(r15):null)+scard('Ambos marcan',pc(g.bt),'',g.bt*100,rb!=null?pc(rb):null);
    }
    if(m.xg)h+=scard('Goles esperados',f2(m.xg[0]+m.xg[1]),'',(m.xg[0]+m.xg[1])/6*100,null);
    if(st){
      h+=scard('Tarjetas esperadas',f2(st.t.tot),'',st.t.tot/st.t.lg/2*100,f2(st.t.lg))+scard('Córners esperados',f2(st.c.tot),'',st.c.tot/st.c.lg/2*100,f2(st.c.lg))+scard('Tiros esperados',f2(st.s.tot),'',st.s.tot/st.s.lg/2*100,f2(st.s.lg))+scard('Tiros a puerta esperados',f2(st.sot.tot),'',st.sot.tot/st.sot.lg/2*100,f2(st.sot.lg));
    }
    h+='</div>';
    if(!st)h+=nost;
    h+='<p class="cn">Las barras comparan con el doble de la media de la liga. Probabilidades de goles: modelo de Poisson. Córners, tarjetas y tiros: medias de los últimos 10 partidos de cada equipo (football-data.co.uk), sin prueba histórica en la app: tómalos como orientación.</p>';
  }else if(k==='go'){
    h+=(m.xg?'<div class="tr2"><div class="tbx"><b>'+esc(m.hn)+'</b><span>'+f2(m.xg[0])+'</span></div><div class="tbx"><b>'+esc(m.an)+'</b><span>'+f2(m.xg[1])+'</span></div></div>':'')+
    (g?'<table class="od"><thead><tr><th>Mercado</th><th>Prob.</th><th>Cuota mínima</th></tr></thead><tbody>'+[['Más de 1,5 goles',g.o15],['Más de 2,5 goles',g.o25],['Más de 3,5 goles',g.o35],['Ambos marcan',g.bt]].map(x=>'<tr><td>'+x[0]+'</td><td>'+pc(x[1])+'</td><td>'+f2(minOdds(x[1]))+'</td></tr>').join('')+'</tbody></table>':'')+
    (m.ml?'<p class="cn">Marcador más probable: '+m.ml[0]+'–'+m.ml[1]+'. Los goles esperados salen del modelo de Poisson de la app (ataque y defensa de cada equipo).</p>':'')+scorersHtml(m);
  }else if(k==='mk'){
    const ml=marketList(m);
    h+=ml?ml.g.map(gr=>'<h4>'+gr[0]+'</h4><table class="od"><thead><tr><th></th><th>Prob.</th><th>Cuota mín.</th></tr></thead><tbody>'+gr[1].map(x=>mkRow(x[0],x[1])).join('')+'</tbody></table>').join('')+'<h4>Marcadores más probables</h4><div class="exs">'+ml.ex.map(x=>'<span><b>'+x[0]+'</b>'+pc(x[1])+'</span>').join('')+'</div><p class="cn">Salen del mismo modelo de goles (Poisson) ajustado a las probabilidades 1X2 de la app. La cuota mínima es la que deja un margen del 5 %: si tu casa paga menos, no compensa.</p>':'<p>Sin datos del modelo para este partido.</p>';
  }else if(k==='cm'){h+=compareHtml(m)}
  else if(k==='fo'){h+=(m.rc||m.tr?recentHtml(m)+trendHtml(m):nost)}
  else if(k==='cl'){h+=tableHtml(m)}
  else if(!st&&!(k==='co'&&m.cr)){h+=nost}
  else if(k==='ti'){h+='<p style="margin-top:0">Tiros esperados: <b>'+f1(st.s.tot)+'</b> · a puerta: <b>'+f1(st.sot.tot)+'</b></p><h4>Tiros</h4>'+teamRow(m,'Tiros',st.s,'tiros')+'<h4>Tiros a puerta</h4>'+teamRow(m,'A puerta',st.sot,'tiros a puerta');}
  else if(k==='co'){
    const c=st?st.c:null;
    if(c)h+='<p style="margin-top:0">Se esperan unos <b>'+f1(c.tot)+'</b> córners.</p>'+teamRow(m,'Córners',c,'córners')+linesTable(c);
    else{const c2=m.cr;h+='<p style="margin-top:0">Se esperan unos <b>'+f1(c2.tot)+'</b> en total ('+esc(m.hn)+' '+f1(c2.lh)+' · '+esc(m.an)+' '+f1(c2.la)+').</p>'+linesTable(c2)}
    h+='<p class="cn">Tómalo como orientación: no hay prueba histórica de este mercado.</p>';
  }else if(k==='ta'){
    h+='<p style="margin-top:0">Se esperan unas <b>'+f1(st.t.tot)+'</b> tarjetas (amarillas + rojas).</p>'+teamRow(m,'Tarjetas',st.t,'tarjetas')+linesTable(st.t)+
    '<p class="cn">No hay datos gratuitos de qué jugador verá la amarilla: eso exige datos por jugador y alineaciones, que aquí no tengo. El árbitro y la rivalidad también cambian mucho las tarjetas y el modelo no los ve.</p>';
  }
  return h+'</div>';
}
function copyText(m){
  const d=m.d||{},t=[];
  t.push('Partido: '+m.hn+' – '+m.an+' ('+L(m.lg).n+', '+dlab(dkey(m.t))+' '+hm(m.t)+')');
  if(m.p)t.push('Probabilidades del modelo: local '+pc(m.p[0])+', empate '+pc(m.p[1])+', visita '+pc(m.p[2]));
  if(m.xg)t.push('Goles esperados '+f1(m.xg[0])+' – '+f1(m.xg[1])+'; marcador más probable '+m.ml[0]+'-'+m.ml[1]);
  if(m.g)t.push('Más de 2,5 goles: '+pc(m.g.o25)+'; ambos marcan: '+pc(m.g.bt));
  ['h','a'].forEach(s=>{const x=d[s];if(x)t.push((s==='h'?m.hn:m.an)+': forma '+(x.f||'—')+(x.gf!=null?', '+f1(x.gf)+' goles a favor y '+f1(x.ga)+' en contra (últimos 5)':'')+(x.pos?', puesto '+x.pos+' ('+x.pts+' pts)':'')+(x.elo?', Elo '+x.elo:''))});
  if(d.h2h&&d.h2h.length)t.push('Duelos directos esta temporada: '+d.h2h.map(x=>x.h+' '+x.s[0]+'-'+x.s[1]+' '+x.a).join('; '));
  if(m.inj)['h','a'].forEach(s=>{const l=m.inj[s]||[];t.push('Bajas '+(s==='h'?m.hn:m.an)+': '+(l.length?l.map(x=>x.n+' ('+(x.t==='dud'?'duda':'fuera')+')').join(', '):'ninguna registrada'))});
  if(m.cr)t.push('Córners esperados: '+f1(m.cr.tot)+' en total');
  if(m.st)t.push('Tarjetas esperadas: '+f1(m.st.t.tot)+'; tiros esperados: '+f1(m.st.s.tot)+' (a puerta '+f1(m.st.sot.tot)+')');
  if(m.od)t.push('Cuotas Winamax: 1 '+(m.od['1']||'—')+', X '+(m.od['X']||'—')+', 2 '+(m.od['2']||'—')+(m.od.o25?', más de 2,5 goles '+m.od.o25:''));
  t.push('Pregunta: ¿qué pick ves más sólido y por qué? ¿Hay algo que el modelo no tenga en cuenta (noticias, alineaciones, motivación)? Sé crítico y dime cuándo NO apostar.');
  return t.join('\n');
}
function openSheet(id){
  const m=D.matches.find(x=>x.id===id);
  if(!m)return;
  S.sheet=id;S.stab='an';$('#sp').innerHTML=sheetHtml(m);$('#sheet').hidden=false;$('#sp').scrollTop=0;document.body.style.overflow='hidden';
  try{history.pushState({s:1},'')}catch(e){}
}
function closeSheet(back){
  S.sheet=null;$('#sheet').hidden=true;document.body.style.overflow='';
  if(back!==false&&history.state&&history.state.s){try{history.back()}catch(e){}}
}
window.addEventListener('popstate',()=>{if(S.sheet)closeSheet(false)});

/* ---------- picks ---------- */
function viewK(){
  let all=allPicks().filter(x=>mOK(x.m));
  all.sort((a,b)=>b.p-a.p);
  const seen={},rows=[];
  all.forEach(x=>{if((seen[x.m.id]=(seen[x.m.id]||0)+1)<=2)rows.push(x)});
  let h='<p class="cn">Ordenados de más a menos probable (máximo 2 por partido). Pulsa + para armar una combinada y ver su probabilidad real; toca el partido para abrir su ficha.</p>';
  const tt=topTrends();
  if(!rows.length)return h+'<div class="empty">No hay picks para esta selección.</div>';
  const trh=tt.length?'<div class="sec"><h4>Tendencias más fuertes</h4>'+tt.map(o=>'<div class="trr" data-open="'+o.m.id+'"><b>'+esc(o.x.tm)+'</b><span>'+esc(o.x.t)+'<small class="mut"> · '+esc(o.m.hn)+' – '+esc(o.m.an)+' · '+hm(o.m.t)+'</small></span></div>').join('')+'</div>':'';
  return h+'<div class="sec"><h4>Los más probables</h4>'+rows.slice(0,40).map(x=>{
    const e=effOdd(x.id),[cls,txt]=valueTxt(x.id,x.p);
    return'<div class="row" data-open="'+x.m.id+'"><div class="rp">'+Math.round(x.p*100)+'<small>%</small></div><div class="rt"><b>'+esc(x.l)+'</b><small>'+esc(x.m.hn)+' – '+esc(x.m.an)+' · '+(dkey(x.m.t)===dkey(now())?'hoy':dlab(dkey(x.m.t)).split(' · ').pop())+' '+hm(x.m.t)+' · '+x.t+'</small>'+(e&&e.auto?'<small class="vl '+cls+'">'+txt+'</small>':'')+'</div><div class="rm">'+f2(minOdds(x.p))+'<small>cuota mín.</small></div><button class="ad" data-act="add" data-id="'+x.id+'" aria-pressed="'+!!C[x.id]+'" aria-label="Añadir a mi combinada">+</button></div>';
  }).join('')+'</div>'+trh;
}

/* ---------- analizar ---------- */
const aMatches=()=>live().filter(m=>m.p&&Date.parse(m.t)>now());
function marketOpts(){const m=aMatches().find(x=>x.id===A.mid);return m?MK.map(k=>'<option value="'+k+'">'+esc(klabel(m,k))+'</option>').join(''):''}
function autoCombo(){
  let o=1;
  for(const l of A.legs){const m=D.matches.find(x=>x.id===l.mid);if(!m||!m.od||!(m.od[l.k]>1))return null;o*=m.od[l.k]}
  return A.legs.length?o:null;
}
function avHtml(){
  const T=A.legs.map(l=>{const m=D.matches.find(x=>x.id===l.mid);return m&&m.p?{m,k:l.k,p:kprob(m,l.k)}:null}).filter(Boolean);
  if(!T.length)return'';
  const pj=T.reduce((s,x)=>s*x.p,1),o=num(A.odds),mo=minOdds(pj),s=num(A.stake),bank=num(A.bank);
  let h='<div class="st"><div><small>Probabilidad</small><b>'+pc(pj)+'</b></div><div><small>Cuota justa</small><b>'+f2(1/pj)+'</b></div><div><small>Cuota mínima</small><b>'+f2(mo)+'</b></div></div>';
  if(!(o>1)){
    const ac=autoCombo();
    return h+(ac?'<p class="cn">Con las cuotas de Winamax la combinada pagaría unos <b>'+f2(ac)+'</b>. <button class="sm" data-act="useodds" data-o="'+f2(ac)+'">Usarla</button></p>':'<p class="cn">Escribe la cuota que te da la casa y te digo si compensa.</p>');
  }
  const ev=pj*o-1;
  let cls,tit,txt;
  if(ev>=.05){cls='g';tit='Tiene valor: la haría, con importe pequeño';txt='Según el modelo, por cada euro ganas de media '+f1(ev*100)+' céntimos. Es una estimación y puede fallar.'}
  else if(ev>0){cls='y';tit='Dudosa: yo pasaría';txt='La ventaja es de solo '+f1(ev*100)+' céntimos por euro. Cualquier error del modelo la borra.'}
  else{cls='r';tit='No la haría';txt='Con esa cuota pierdes de media '+f1(-ev*100)+' céntimos por cada euro. Necesitarías una cuota de al menos '+f2(mo)+'.'}
  h+='<div class="vd '+cls+'"><b>'+tit+'</b>'+txt;
  if(ev<=0&&T.length>1){const w=T.reduce((a,b)=>b.p<a.p?b:a),np=pj/w.p;h+='<p>Si quitas «'+esc(klabel(w.m,w.k))+'» (la más floja, '+pc(w.p)+'), la probabilidad sube al '+pc(np)+' y la cuota mínima baja a '+f2(minOdds(np))+'.</p>'}
  if(ev>0){const f=(pj*o-1)/(o-1),st=Math.min(.02,f/4)*bank;h+='<p>'+(bank>0?'Importe orientativo: '+f2(st)+' € (máximo un 2 % de tu banco).':'Pon tu banco abajo para calcular el importe. Como máximo, un 1-2 % de tu banco.')+'</p>'}
  h+='</div><p class="cn">Acertarías unas '+Math.round(pj*100)+' de cada 100 veces y fallarías '+(100-Math.round(pj*100))+'.</p>';
  if(s>0)h+='<p class="cn">Con '+f2(s)+' €: si aciertas cobras '+f2(s*o)+' € (ganas '+f2(s*(o-1))+' €); si fallas pierdes '+f2(s)+' €. Valor esperado: '+(ev>=0?'+':'−')+f2(Math.abs(s*ev))+' €.</p>';
  if(T.length>=3)h+='<p class="wn">Con '+T.length+' selecciones, cada una añade el margen de la casa y un posible fallo. Las combinadas largas son las que más pierden.</p>';
  return h;
}
function viewA(){
  const ms=aMatches();
  if(!ms.length)return'<div class="empty">No hay partidos con probabilidades para analizar ahora mismo.</div>';
  if(!ms.some(m=>m.id===A.mid))A.mid=ms[0].id;
  return'<div class="box"><h3>Analiza tu apuesta</h3><p>Elige el partido y el mercado, añádelo y pon la cuota que te da la casa. Te digo la probabilidad y si compensa.</p>'+
  '<div class="frm"><select class="f" id="am" aria-label="Partido">'+ms.map(m=>'<option value="'+m.id+'"'+(m.id===A.mid?' selected':'')+'>'+esc(m.hn)+' – '+esc(m.an)+' · '+dlab(dkey(m.t)).split(' · ').pop()+' '+hm(m.t)+'</option>').join('')+'</select>'+
  '<select class="f" id="ak" aria-label="Mercado">'+marketOpts()+'</select><button class="btn f" data-act="aadd">Añadir selección</button></div></div>'+
  (A.legs.length?'<div class="box"><h3>Tu apuesta</h3>'+A.legs.map((l,i)=>{const m=D.matches.find(x=>x.id===l.mid);return m?'<div class="lg"><div class="x"><b>'+esc(klabel(m,l.k))+'</b><small>'+esc(m.hn)+' – '+esc(m.an)+'</small></div><button class="sm" data-act="arem" data-i="'+i+'" aria-label="Quitar">✕</button></div>':''}).join('')+
  '<div class="frm" style="margin-top:10px"><input id="ao" inputmode="decimal" placeholder="Cuota total" value="'+esc(A.odds)+'"><input id="as" inputmode="decimal" placeholder="Importe €" value="'+esc(A.stake)+'"><input class="f" id="ab" inputmode="decimal" placeholder="Mi banco € (opcional, para el importe)" value="'+esc(A.bank)+'"></div>'+
  '<div id="av">'+avHtml()+'</div><div class="frm" style="margin-top:10px"><button class="btn g" data-act="aclear">Vaciar</button><button class="btn" data-act="alog">Apuntar en el historial</button></div></div>':'');
}


/* ---------- combinadas con presupuesto ---------- */
const PROF={prudente:{seg:1,bal:0,amb:0},mixto:{seg:.5,bal:.35,amb:.15},atrevido:{seg:.2,bal:.3,amb:.5}};
const SPEC=[{id:'seg',name:'Segura',n:2,min:1.5,d:'La más probable que llega a cuota 1,5 o más.'},{id:'bal',name:'Equilibrada',n:3,min:2.8,d:'La más probable que llega a cuota 2,8 o más.'},{id:'amb',name:'Ambiciosa',n:4,min:6,d:'La más probable que llega a cuota 6 o más: acierta pocas veces, paga más.'}];
function candOdd(m,k){
  const e=effOdd(m.id+':'+k);
  if(e)return{o:e.o,t:'real'};
  const od=m.od;
  if(od&&od['1']>1&&od.X>1&&od['2']>1){
    if(k==='1X')return{o:1/(1/od['1']+1/od.X),t:'aprox'};
    if(k==='X2')return{o:1/(1/od.X+1/od['2']),t:'aprox'};
    if(k==='12')return{o:1/(1/od['1']+1/od['2']),t:'aprox'};
  }
  return{o:Math.max(1.01,.93/kprob(m,k)),t:'est'};
}
function candidates(){
  const L=live().filter(m=>m.p&&Date.parse(m.t)>now());
  let day=dkey(now()),T=L.filter(m=>dkey(m.t)===day);
  let ext=false;
  if(T.length<3){T=L.filter(m=>Date.parse(m.t)-now()<30*36e5);ext=true;if(T.length<3)T=L.filter(m=>Date.parse(m.t)-now()<72*36e5)}
  const out=[];
  T.forEach(m=>picks(m).forEach(x=>{const c=candOdd(m,x.k);out.push({m,k:x.k,l:x.l,p:x.p,o:c.o,t:c.t})}));
  out.sort((a,b)=>b.p-a.p);
  return{pool:out.slice(0,14),nm:T.length,ext};
}
function bestCombo(pool,n,minO){
  let best=null;
  const rec=(i,ch,used)=>{
    if(ch.length===n){const o=ch.reduce((s,x)=>s*x.o,1),p=ch.reduce((s,x)=>s*x.p,1);if(o>=minO&&(!best||p>best.p))best={legs:ch.slice(),o,p};return}
    for(let j=i;j<pool.length;j++){const c=pool[j];if(used.has(c.m.id))continue;used.add(c.m.id);ch.push(c);rec(j+1,ch,used);ch.pop();used.delete(c.m.id)}
  };
  rec(0,[],new Set());
  return best;
}
function comboTickets(B,prof){
  const{pool,nm,ext}=candidates(),T=[];
  SPEC.forEach(sp=>{
    for(const n of[sp.n,sp.n+1,sp.n-1]){if(n<2||n>5)continue;const b=bestCombo(pool,n,sp.min);if(b){T.push({sp,...b});break}}
  });
  const w=PROF[prof]||PROF.mixto,tot=T.reduce((s,t)=>s+(w[t.sp.id]||0),0);
  T.forEach(t=>{const sh=tot>0?(w[t.sp.id]||0)/tot:0;t.stake=Math.floor(B*sh*2)/2;t.real=t.legs.every(l=>l.t==='real')});
  return{T:T.filter(t=>t.stake>0),nm,ext,pool};
}
let CB=[];
function cbHtml(){
  const B=num(S.budget);
  if(!(B>0))return'<p class="cn">Escribe cuánto quieres gastar hoy y te armo las combinadas.</p>';
  const R=comboTickets(B,S.prof);CB=R.T;
  if(R.nm<2||!R.T.length)return'<div class="empty">No hay suficientes partidos con datos para armar combinadas ahora mismo.</div>';
  let h=(R.ext?'<p class="cn">Hoy quedan pocos partidos: he incluido los de los próximos días.</p>':'')+'<p class="cn">Partidos que entran: '+R.nm+'. Una sola selección por partido.</p>';
  let sp=0,ev=0,allReal=true;
  R.T.forEach((t,i)=>{
    sp+=t.stake;ev+=t.stake*(t.p*t.o-1);if(!t.real)allReal=false;
    const e=t.p*t.o-1;
    h+='<div class="box"><h3>'+t.sp.name+' · '+t.legs.length+' selecciones</h3><p style="margin-top:0">'+t.sp.d+'</p>'+
    t.legs.map(l=>'<div class="lg"><div class="x"><b>'+esc(l.l)+'</b><small>'+esc(l.m.hn)+' – '+esc(l.m.an)+' · '+hm(l.m.t)+' · '+pc(l.p)+' · cuota '+f2(l.o)+(l.t==='real'?' (Winamax)':l.t==='aprox'?' (aprox.)':' (estimada)')+'</small></div></div>').join('')+
    '<div class="st"><div><small>Probabilidad</small><b>'+pc(t.p)+'</b></div><div><small>Cuota</small><b>'+f2(t.o)+'</b></div><div><small>Apuestas</small><b>'+f2(t.stake)+' €</b></div></div>'+
    '<p class="cn" style="margin-top:0">Si aciertas cobras <b>'+f2(t.stake*t.o)+' €</b> (ganas '+f2(t.stake*(t.o-1))+' €). Si fallas pierdes '+f2(t.stake)+' €. Valor esperado: '+(e>=0?'+':'−')+f2(Math.abs(t.stake*e))+' €'+(t.real?'':' (con cuotas aproximadas)')+'.</p>'+
    '<button class="sm" data-act="cbadd" data-i="'+i+'">Apuntar en mi historial</button></div>';
  });
  h+='<div class="box"><h3>Resumen</h3><div class="st"><div><small>Gastas</small><b>'+f2(sp)+' €</b></div><div><small>Esperado</small><b style="color:var(--'+(ev>=0?'acc':'bad')+')">'+(ev>=0?'+':'−')+f2(Math.abs(ev))+' €</b></div><div><small>Si fallan todas</small><b>−'+f2(sp)+' €</b></div></div>'+
  '<p class="cn">'+(ev<0?'El valor esperado sale negativo: es lo normal, porque la casa se queda un margen y las combinadas lo multiplican. Por eso conviene gastar poco.':allReal?'Positivo según el modelo, pero el modelo se equivoca: no lo des por hecho.':'Sale positivo, pero con cuotas aproximadas no es fiable: compruébalo con la cuota real de Winamax antes de apostar.')+(allReal?'':' Parte de las cuotas son aproximadas o estimadas.')+'</p>'+
  '<button class="btn g" data-act="cbcopy" style="width:100%">Copiar combinadas para pedir opinión a una IA</button><p class="cn" id="cpm2"></p></div>';
  return h;
}
function viewC(){
  return'<div class="box"><h3>Combinadas para hoy</h3><p>Dime tu presupuesto y reparto el dinero en tres combinadas: una segura, una equilibrada y una ambiciosa. Elijo en cada una la más probable que llega a su cuota objetivo.</p>'+
  '<div class="frm"><input class="f" id="cb" inputmode="decimal" placeholder="Presupuesto de hoy €" value="'+esc(S.budget)+'"><select class="f" id="cp" aria-label="Reparto"><option value="prudente"'+(S.prof==='prudente'?' selected':'')+'>Prudente: solo la segura</option><option value="mixto"'+(S.prof==='mixto'?' selected':'')+'>Mixto: 50 / 35 / 15 %</option><option value="atrevido"'+(S.prof==='atrevido'?' selected':'')+'>Atrevido: más a la ambiciosa</option></select></div>'+
  '<p class="cn">No es una IA que razone: es un optimizador que usa las probabilidades del modelo y, si las hay, las cuotas de Winamax. No sabe de noticias ni de bajas.</p></div><div id="cr">'+cbHtml()+'</div>';
}
function cbText(){
  const t=['Presupuesto de hoy: '+f2(num(S.budget))+' €. Combinadas propuestas por un modelo estadístico:'];
  CB.forEach(x=>{t.push('\n'+x.sp.name+' (probabilidad '+pc(x.p)+', cuota '+f2(x.o)+', apuesta '+f2(x.stake)+' €):');x.legs.forEach(l=>t.push('- '+l.l+' ('+l.m.hn+' – '+l.m.an+', '+hm(l.m.t)+', modelo '+pc(l.p)+', cuota '+f2(l.o)+')'))});
  t.push('\nPregunta: ¿qué selecciones cambiarías por noticias, bajas, alineaciones o motivación que el modelo no ve? ¿Alguna combinada no merece la pena? Sé crítico.');
  return t.join('\n');
}

/* ---------- gráficos ---------- */
function lineChart(labels,series,o){
  o=o||{};
  const W=320,Hh=134,pl=36,pr=10,pt=10,pb=20,all=[];
  series.forEach(s=>s.v.forEach(x=>{if(x!=null)all.push(x)}));
  if(all.length<2)return'';
  let mn=o.min!=null?o.min:Math.min(...all),mx=o.max!=null?o.max:Math.max(...all);
  if(mx-mn<1e-9){mx+=1;mn-=1}
  const pad=(mx-mn)*.12;if(o.min==null)mn-=pad;if(o.max==null)mx+=pad;
  const X=i=>pl+(labels.length<2?0:i*(W-pl-pr)/(labels.length-1)),Y=v=>pt+(mx-v)*(Hh-pt-pb)/(mx-mn),fm=o.pct?v=>Math.round(v*100)+'%':v=>f1(v);
  let g='';
  [mn,(mn+mx)/2,mx].forEach(v=>{g+='<line x1="'+pl+'" x2="'+(W-pr)+'" y1="'+Y(v).toFixed(1)+'" y2="'+Y(v).toFixed(1)+'" stroke="var(--line)"/><text x="'+(pl-4)+'" y="'+(Y(v)+4).toFixed(1)+'" text-anchor="end">'+fm(v)+'</text>'});
  if(mn<0&&mx>0)g+='<line x1="'+pl+'" x2="'+(W-pr)+'" y1="'+Y(0).toFixed(1)+'" y2="'+Y(0).toFixed(1)+'" stroke="var(--mute)" stroke-dasharray="3 3"/>';
  series.forEach(s=>{
    const pts=s.v.map((v,i)=>v==null?null:X(i).toFixed(1)+','+Y(v).toFixed(1)).filter(Boolean);
    g+='<polyline points="'+pts.join(' ')+'" fill="none" stroke="'+s.c+'" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>';
    const li=s.v.length-1,lv=s.v[li];
    if(lv!=null)g+='<circle cx="'+X(li).toFixed(1)+'" cy="'+Y(lv).toFixed(1)+'" r="3.6" fill="'+s.c+'"/>';
  });
  g+='<text x="'+pl+'" y="'+(Hh-5)+'">'+esc(labels[0]||'')+'</text><text x="'+(W-pr)+'" y="'+(Hh-5)+'" text-anchor="end">'+esc(labels[labels.length-1]||'')+'</text>';
  return'<svg class="cht" viewBox="0 0 '+W+' '+Hh+'" role="img" aria-label="'+esc(o.label||'Gráfico')+'">'+g+'</svg><div class="lgd">'+series.map(s=>'<span><i style="background:'+s.c+'"></i>'+esc(s.n)+(s.v[s.v.length-1]!=null?' · '+fm(s.v[s.v.length-1]):'')+'</span>').join('')+'</div>';
}
function calChart(bk){
  if(!bk||!bk.length)return'';
  const W=320,Hh=130,pl=34,pb=30,pt=8,n=bk.length,gw=(W-pl-8)/n,Y=v=>pt+(1-v)*(Hh-pt-pb);
  let g='';
  [0,.5,1].forEach(v=>{g+='<line x1="'+pl+'" x2="'+(W-8)+'" y1="'+Y(v)+'" y2="'+Y(v)+'" stroke="var(--line)"/><text x="'+(pl-4)+'" y="'+(Y(v)+4)+'" text-anchor="end">'+Math.round(v*100)+'%</text>'});
  bk.forEach((b,i)=>{
    const x=pl+i*gw+gw*.16,bw=gw*.31;
    g+='<rect x="'+x.toFixed(1)+'" y="'+Y(b.p).toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+(Hh-pb-Y(b.p)).toFixed(1)+'" rx="3" fill="var(--d)"/><rect x="'+(x+bw+3).toFixed(1)+'" y="'+Y(b.h).toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+(Hh-pb-Y(b.h)).toFixed(1)+'" rx="3" fill="var(--acc)"/>';
    g+='<text x="'+(pl+i*gw+gw/2).toFixed(1)+'" y="'+(Hh-16)+'" text-anchor="middle">'+esc(b.l.replace(' o más','+').replace('menos de ','<'))+'</text><text x="'+(pl+i*gw+gw/2).toFixed(1)+'" y="'+(Hh-4)+'" text-anchor="middle">'+b.n+' part.</text>';
  });
  return'<svg class="cht" viewBox="0 0 '+W+' '+Hh+'" role="img" aria-label="Lo que decía el modelo frente a lo que acertó">'+g+'</svg><div class="lgd"><span><i style="background:var(--d)"></i>Lo que decía</span><span><i style="background:var(--acc)"></i>Lo que acertó</span></div>';
}

/* ---------- historial ---------- */
function loadH(){
  if(H!==null)return;
  H=[];
  fetch('history.json',{cache:'no-cache'}).then(r=>r.json()).then(x=>{H=x;if(S.tab==='r')render()}).catch(()=>{});
}
function statBlock(title,s,intro){
  if(!s||!s.n)return'<div class="box"><h3>'+title+'</h3><p>'+intro+'</p><p>Todavía no hay partidos.</p></div>';
  const q=x=>Math.round(x*100),n=s.n;
  let v;
  if(n<30)v='Solo '+n+' partidos: demasiado pocos para sacar conclusiones.';
  else{
    const d=s.dc-s.dcp,b=s.brier<s.base?'Mejora a repetir las frecuencias normales de la liga.':'No mejora a repetir las frecuencias normales de la liga.';
    v=(d<-.05?'Es optimista: acierta menos de lo que dice.':d>.05?'Es prudente: acierta más de lo que dice.':'Está razonablemente calibrado.')+' '+b;
  }
  const rows=(s.bk||[]).map(b=>'<tr><td>'+b.l+'</td><td>'+b.n+'</td><td>'+q(b.p)+' %</td><td>'+q(b.h)+' %</td></tr>').join('');
  const wk=s.wk||[];
  return'<div class="box"><h3>'+title+'</h3><p>'+intro+'</p><p style="color:var(--ink)">'+v+'</p>'+
  '<div class="st"><div><small>Partidos</small><b>'+n+'</b></div><div><small>Favorito acierta</small><b>'+q(s.fav)+' %</b></div><div><small>Doble opor.</small><b>'+q(s.dc)+' %</b></div></div>'+
  (wk.length>1?'<p class="cn" style="margin-top:0">Acierto acumulado semana a semana: si el modelo mejora, la línea sube o se estabiliza arriba.</p>'+lineChart(wk.map(w=>w.l),[{n:'Favorito',c:'var(--acc)',v:wk.map(w=>w.fav)},{n:'Doble oportunidad',c:'var(--a)',v:wk.map(w=>w.dc)}],{pct:true,min:0,max:1,label:'Acierto acumulado por semana'}):'')+
  '<p>Error (Brier): <b>'+s.brier.toFixed(3).replace('.',',')+'</b> frente a <b>'+s.base.toFixed(3).replace('.',',')+'</b> de la referencia. Menor es mejor.</p>'+
  (s.bk&&s.bk.length?'<p class="cn">Doble oportunidad: lo que decía el modelo frente a lo que acertó. Si las barras van parejas, es honesto.</p>'+calChart(s.bk)+'<details><summary>Ver tabla</summary><table class="tb"><thead><tr><th>Prob. doble oportunidad</th><th>Partidos</th><th>Decía</th><th>Acertó</th></tr></thead><tbody>'+rows+'</tbody></table></details>':'')+
  (s.o25?'<p class="cn">Más de 2,5 goles: el modelo decía '+q(s.o25.p)+' % de media y ocurrió en el '+q(s.o25.h)+' %.</p>':'')+'</div>';
}
function valueSim(){
  if(!H||!H.length)return null;
  let n=0,w=0,pf=0;
  H.forEach(e=>{
    if(!e.res||!e.od||!e.p)return;
    const g=e.g||{},r=e.res,t=r[0]+r[1];
    const hit={'1':r[0]>r[1],'X':r[0]===r[1],'2':r[0]<r[1],o25:t>2.5,u25:t<2.5};
    const P={'1':e.p[0],'X':e.p[1],'2':e.p[2],o25:g.o25,u25:g.o25!=null?1-g.o25:null};
    OK.forEach(k=>{const o=e.od[k],p=P[k];if(!(o>1)||p==null||p*o-1<.05)return;n++;if(hit[k]){w++;pf+=o-1}else pf-=1});
  });
  return{n,w,pf};
}
function valueBlock(){
  const v=valueSim(),src=(D.src||{}).odds;
  let b='<div class="box"><h3>Simulación de las apuestas con valor</h3><p>Qué habría pasado apostando 1 € a cada pick con ventaja del 5 % o más, con la cuota de Winamax guardada antes del partido. Es la prueba de fuego: si es negativa, la «ventaja» era un espejismo.</p>';
  if(srcOff(src)&&(!v||!v.n))return b+'<p>Necesita las cuotas automáticas (clave de The Odds API, paso opcional del README).</p></div>';
  if(!v||!v.n)return b+'<p>Todavía no hay partidos con cuota guardada y resultado. Se irá llenando sola.</p></div>';
  const roi=v.pf/v.n;
  b+='<div class="st"><div><small>Apuestas</small><b>'+v.n+'</b></div><div><small>Aciertos</small><b>'+Math.round(v.w/v.n*100)+' %</b></div><div><small>Balance</small><b style="color:var(--'+(v.pf>=0?'acc':'bad')+')">'+(v.pf>=0?'+':'−')+f2(Math.abs(v.pf))+' €</b></div></div><p>Rentabilidad por euro apostado: <b>'+(roi>=0?'+':'−')+f1(Math.abs(roi)*100)+' %</b>.'+(v.n<100?' Con menos de 100 apuestas el azar domina: no concluyas nada todavía.':'')+'</p></div>';
  return b;
}
function trackHtml(){
  loadH();
  const st=D.stats||{},m=D.model||{};
  let h=statBlock('Prueba con la temporada',st.backtest,'El modelo predice cada partido ya jugado usando solo lo que pasó antes. Es la forma honesta de saber si funciona sin esperar meses.');
  h+=statBlock('Predicciones en directo',st.live,'Las que la app congela antes de cada partido y comprueba después. Es lo que vale de verdad.');
  h+=valueBlock();
  if(m.T!=null)h+='<div class="box"><h3>Lo que ha aprendido</h3><p>Cada actualización recalcula la fuerza de cada equipo y ajusta dos parámetros con los resultados ('+(m.n_cal||0)+' partidos): nitidez '+f2(m.T)+' y sesgo de empates '+f2(m.b)+'. Con menos de 60 partidos no toca nada.</p></div>';
  if(m.ml){const q=m.ml;h+='<div class="box"><h3>Modelo propio (aprende solo)</h3><p>'+(q.used?'<b>En uso.</b> ':'<b>En observación.</b> ')+(q.why||'')+'</p>'+(q.n_test?'<p>Prueba con '+q.n_test+' partidos que no vio al entrenar: error del modelo propio '+f2(q.brier_ml)+' frente a '+f2(q.brier_poisson)+' del Poisson (menos es mejor).</p>':'')+'<p>Se reentrena en cada actualización con Elo, forma, goles y descanso. Solo sustituye al Poisson si lo supera.</p></div>'}
  return h;
}
function viewR(){
  const dn=S.bets.filter(b=>b.r!=='p'),st=dn.reduce((s,b)=>s+b.s,0),rt=dn.filter(b=>b.r==='w').reduce((s,b)=>s+b.s*b.o,0),pf=rt-st,d=S.draft||{};
  let cum=0;const curve=[0].concat(dn.map(b=>{cum+=b.r==='w'?b.s*b.o-b.s:-b.s;return cum}));
  let h=trackHtml()+'<div class="box"><h3>Mis apuestas</h3><p>Apunta cada apuesta real. Es la única forma de saber si ganas o pierdes de verdad.</p>'+
  '<div class="st"><div><small>Apostado</small><b>'+f2(st)+' €</b></div><div><small>Balance</small><b style="color:var(--'+(pf>=0?'acc':'bad')+')">'+(pf>=0?'+':'')+f2(pf)+' €</b></div><div><small>Acierto</small><b>'+(dn.length?Math.round(dn.filter(b=>b.r==='w').length/dn.length*100):0)+' %</b></div></div>'+
  (curve.length>2?lineChart(curve.map((_,i)=>i?'#'+i:'inicio'),[{n:'Balance acumulado (€)',c:(pf>=0?'var(--acc)':'var(--bad)'),v:curve}],{label:'Balance acumulado de mis apuestas'}):'')+
  '<div class="frm"><input class="f" id="bd" placeholder="Qué apuestas" value="'+esc(d.desc||'')+'"><input id="bs" inputmode="decimal" placeholder="Importe €" value="'+(d.stake?f2(d.stake):'')+'"><input id="bo" inputmode="decimal" placeholder="Cuota total" value="'+(d.min?f2(d.min):'')+'"><button class="btn f" data-act="addbet">Añadir</button></div></div>';
  if(S.bets.length)h+='<div class="box">'+S.bets.slice().reverse().map(b=>{const i=S.bets.indexOf(b);return'<div class="bt"><div class="x"><b>'+esc(b.d)+'</b><small>'+f2(b.s)+' € a '+f2(b.o)+' · '+(b.r==='w'?'Ganada +'+f2(b.s*b.o-b.s)+' €':b.r==='l'?'Perdida −'+f2(b.s)+' €':'Pendiente')+'</small></div>'+(b.r==='p'?'<button class="sm" data-act="bw" data-i="'+i+'">Ganó</button><button class="sm" data-act="bl" data-i="'+i+'">Perdió</button>':'')+'<button class="sm" data-act="bx" data-i="'+i+'" aria-label="Borrar">✕</button></div>'}).join('')+'</div>';
  return h;
}

/* ---------- info ---------- */
function viewI(){
  const sr=D.src||{},nl=(D.leagues||[]).map(k=>L(k).n).join(', ')||'—';
  const row=(a,b)=>'<div class="src"><b>'+a+'</b><span>'+b+'</span></div>';
  const notif=('Notification' in window)?'<button class="btn '+(S.notify?'':'g')+'" data-act="notif" style="width:100%;margin-top:8px">'+(S.notify?'Avisos activados (desactivar)':'Activar avisos 30 min antes')+'</button><p class="cn">Funcionan solo con la app abierta o en segundo plano: sin un servidor propio, el móvil no puede avisarte con la app cerrada.</p>':'';
  return'<div class="box"><h3>Instalar en el móvil</h3><p>En Chrome abre el menú de los tres puntos y elige «Instalar app» o «Añadir a pantalla de inicio». Queda como una app más, con su icono, y funciona sin conexión con los últimos datos.</p>'+(installEv?'<button class="btn" data-act="install" style="width:100%;margin-top:6px">Instalar ahora</button>':'')+notif+'</div>'+
  '<div class="box"><h3>Estado de las fuentes</h3>'+row('Resultados','football-data.org · '+nl)+row('Córners, tarjetas y tiros',esc(sr.fd||'sin datos'))+row('Bajas (API-Football)',srcOff(sr.af)?'no configurada (opcional)':esc(sr.af))+row('Copas (Odds API)',esc(sr.cups||'sin datos'))+row('Cuotas Winamax',srcOff(sr.odds)?'no configurada (opcional)':esc(sr.odds))+'<p class="cn">Las fuentes opcionales se activan guardando su clave gratis como secreto en GitHub. Los pasos están en el README.</p></div>'+
  '<div class="box"><h3>Cómo funciona</h3><ul><li><b>Modelo:</b> goles de Poisson con ataque y defensa de cada equipo y ventaja de local. De ahí salen el 1X2, la doble oportunidad, los goles y los dos marcan.</li><li><b>Aprende solo:</b> cada día GitHub ejecuta el motor, que reajusta los equipos, compara sus predicciones con lo que pasó, corrige su nitidez y entrena un modelo propio que solo usa si gana en partidos nuevos. No necesita Claude ni tu móvil encendido.</li><li><b>Forma, Elo y duelos:</b> se calculan con los resultados de cada competición.</li><li><b>Cuota mínima:</b> cuota justa (1 ÷ probabilidad) más un 5 %. Si la casa paga menos, no compensa.</li></ul></div>'+
  '<div class="box"><h3>Límites</h3><ul><li>Las bajas, los córners y las cuotas dependen de claves opcionales. API-Football gratis da 100 peticiones al día y puede no cubrir la temporada en curso; los córners se completan poco a poco.</li><li>Las cuotas son de Winamax Francia (The Odds API, 500 créditos al mes, una descarga al día). No hay córners ni MyMatch de Winamax.</li><li>No hay noticias ni una IA que razone: eso exige una API de pago. «Copiar análisis» en cada ficha te deja el resumen listo para pegarlo en cualquier asistente.</li><li>Los marcadores del plan gratis de football-data.org llegan con retraso.</li><li>Las casas usan modelos muy buenos: este no tiene por qué batirlos. Apostar a ciegas pierde dinero por el margen de la casa.</li></ul></div>'+
  '<div class="box"><h3>Juego responsable</h3><p>Solo mayores de 18. Apuesta solo dinero que puedas perder, fija un límite y no intentes recuperar pérdidas. Si el juego te preocupa, tienes ayuda gratuita en <b>jugarbien.es</b>.</p></div>';
}

/* ---------- pintado y eventos ---------- */
function applyTheme(){
  const t=S.theme,r=document.documentElement;
  if(t==='auto')r.removeAttribute('data-theme');else r.setAttribute('data-theme',t);
  $('#th').innerHTML=t==='light'?'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.500A8.500 8.500 0 0 1 9.500 4 8.500 8.500 0 1 0 20 14.500z"/></svg>':'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.200"/><path d="M12 2.500v2.500M12 19v2.500M2.500 12H5M19 12h2.500M5.300 5.300L7 7M17 17l1.700 1.700M18.700 5.300L17 7M7 17l-1.700 1.700"/></svg>';
  $('#th').setAttribute('aria-label','Tema: '+(t==='auto'?'automático':t==='light'?'claro':'oscuro')+'. Pulsa para cambiar');
  const dark=t==='dark'||(t==='auto'&&matchMedia('(prefers-color-scheme:dark)').matches),mt=document.querySelector('meta[name=theme-color]');
  if(mt)mt.content=dark?'#0d1740':'#f1f5fb';
}
function render(){
  document.body.dataset.view=S.tab;
  document.querySelectorAll('.tab').forEach(t=>{if(t.dataset.tab===S.tab||(t.dataset.act==='more'&&'ari'.includes(S.tab)))t.setAttribute('aria-current','page');else t.removeAttribute('aria-current')});
  $('#chips').hidden=S.tab==='r'||S.tab==='i'||S.tab==='a'||S.tab==='c'||S.tab==='l';
  $('#view').innerHTML=({p:viewP,k:viewK,c:viewC,l:viewL,a:viewA,r:viewR,i:viewI})[S.tab]();
  renderHero();renderChips();syncFlt();renderSoon();
}
function renderBar(){
  const ids=Object.keys(C),b=$('#bar');
  b.hidden=!ids.length;document.body.classList.toggle('combo',!!ids.length);
  if(!ids.length)return;
  const p=ids.reduce((s,i)=>s*C[i].p,1);
  $('#bi').innerHTML='<b>'+(ids.length>1?ids.length+' selecciones':'1 selección')+' · '+pc(p)+'</b>cuota mínima '+f2(minOdds(p));
}
function copy(txt){
  const ok=()=>{const n=$('#cpm');if(n)n.textContent='Copiado. Pégalo en tu asistente de IA.'};
  const fb=()=>{const t=document.createElement('textarea');t.value=txt;t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();try{document.execCommand('copy');ok()}catch(e){const n=$('#cpm');if(n)n.textContent='No se pudo copiar automáticamente.'}t.remove()};
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(txt).then(ok).catch(fb);else fb();
}
document.addEventListener('click',e=>{
  if(e.target.id==='sheet'){closeSheet();return}
  const mo=e.target.closest('[data-act=more]'),nv=$('#nav'),op=!!mo&&!nv.classList.contains('open');
  nv.classList.toggle('open',op);$('.more').setAttribute('aria-expanded',op);
  if(mo)return;
  const t=e.target.closest('[data-tab],[data-lg],[data-range],[data-act]');
  if(!t){
    const o=e.target.closest('[data-open]');
    if(o&&!e.target.closest('details,input,label,a,select'))openSheet(o.dataset.open);
    return;
  }
  if(t.dataset.tab){S.tab=t.dataset.tab;render();window.scrollTo({top:0})}
  else if(t.dataset.lg){S.lg=t.dataset.lg;render()}
  else if(t.dataset.range){S.range=t.dataset.range;render()}
  else{
    const a=t.dataset.act;
    if(a==='add'){
      const id=t.dataset.id,mid=id.split(':')[0],x=allPicks().find(y=>y.id===id);
      if(C[id])delete C[id];
      else if(x){Object.keys(C).forEach(k=>{if(k.split(':')[0]===mid)delete C[k]});C[id]=x}
      document.querySelectorAll('[data-act=add]').forEach(b=>b.setAttribute('aria-pressed',!!C[b.dataset.id]));
      renderBar();
    }
    else if(a==='open')openSheet(t.dataset.id);
    else if(a==='lock'){if(RS===t.dataset.id)openSheet(RS);else lockTo(t.dataset.id)}
    else if(a==='stab'){S.stab=t.dataset.k;const m=D.matches.find(x=>x.id===S.sheet);if(m){const sp=$('#sp'),y=sp.scrollTop,sx=$('.stabs').scrollLeft;sp.innerHTML=sheetHtml(m);const st=$('.stabs'),b=st.querySelector('.on');st.scrollLeft=Math.max(sx,b.offsetLeft+b.offsetWidth+88-st.clientWidth);if(b.offsetLeft-16<st.scrollLeft)st.scrollLeft=b.offsetLeft-16;sp.scrollTop=Math.min(y,$('.stb').offsetTop-66)}}
    else if(a==='fav'){const n=t.dataset.t,i=S.fav.indexOf(n);if(i>=0)S.fav.splice(i,1);else S.fav.push(n);save();const m=D.matches.find(x=>x.id===S.sheet);if(m){const sp=$('#sp'),y=sp.scrollTop;sp.innerHTML=sheetHtml(m);sp.scrollTop=y}render()}
    else if(a==='rcf'){S.rcf=t.dataset.k;const m=D.matches.find(x=>x.id===S.sheet);if(m){const sp=$('#sp'),y=sp.scrollTop;sp.innerHTML=sheetHtml(m);sp.scrollTop=y}}
    else if(a==='ics'){const m=D.matches.find(x=>x.id===t.dataset.id);if(m){const b=new Blob([icsOf(m)],{type:'text/calendar'}),u=URL.createObjectURL(b),el=document.createElement('a');el.href=u;el.download='partido.ics';document.body.appendChild(el);el.click();el.remove();setTimeout(()=>URL.revokeObjectURL(u),2000)}}
    else if(a==='share'){const m=D.matches.find(x=>x.id===t.dataset.id);if(m){const tx=copyText(m);if(navigator.share)navigator.share({title:m.hn+' – '+m.an,text:tx}).catch(()=>{});else copy(tx)}}
    else if(a==='close')closeSheet();
    else if(a==='toA'){A.mid=t.dataset.id;closeSheet();S.tab='a';render();window.scrollTo({top:0})}
    else if(a==='copy'){const m=D.matches.find(x=>x.id===t.dataset.id);if(m)copy(copyText(m))}
    else if(a==='tg'){S[t.dataset.k]=!S[t.dataset.k];render()}
    else if(a==='theme'){S.theme=S.theme==='dark'?'light':'dark';save();applyTheme()}
    else if(a==='notif'){
      if(S.notify){S.notify=false;save();render()}
      else if('Notification' in window)Notification.requestPermission().then(p=>{S.notify=p==='granted';save();render()});
    }
    else if(a==='cbadd'){const x=CB[+t.dataset.i];if(x){S.draft={desc:x.sp.name+': '+x.legs.map(l=>l.l+' ('+l.m.hn+'–'+l.m.an+')').join(' + '),min:x.o,stake:x.stake};S.tab='r';render();window.scrollTo({top:0})}}
    else if(a==='cbcopy'){const tx=cbText(),ok=()=>{const n=$('#cpm2');if(n)n.textContent='Copiado. Pégalo en tu asistente de IA.'};if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(tx).then(ok).catch(()=>{});else{const e=document.createElement('textarea');e.value=tx;document.body.appendChild(e);e.select();try{document.execCommand('copy');ok()}catch(_){}e.remove()}}
    else if(a==='clear'){Object.keys(C).forEach(k=>delete C[k]);document.querySelectorAll('[data-act=add]').forEach(b=>b.setAttribute('aria-pressed','false'));renderBar()}
    else if(a==='toan'){A.legs=Object.keys(C).map(i=>({mid:C[i].m.id,k:C[i].k}));A.odds='';S.tab='a';render();window.scrollTo({top:0})}
    else if(a==='aadd'){const mid=$('#am').value,k=$('#ak').value;A.legs=A.legs.filter(l=>l.mid!==mid);A.legs.push({mid,k});render()}
    else if(a==='arem'){A.legs.splice(+t.dataset.i,1);render()}
    else if(a==='aclear'){A.legs=[];A.odds='';A.stake='';render()}
    else if(a==='useodds'){A.odds=t.dataset.o;render()}
    else if(a==='alog'){
      const T=A.legs.map(l=>{const m=D.matches.find(x=>x.id===l.mid);return m?klabel(m,l.k)+' ('+m.hn+'–'+m.an+')':''}).filter(Boolean);
      S.draft={desc:T.join(' + '),min:num(A.odds)>1?num(A.odds):null};S.tab='r';render();window.scrollTo({top:0});
    }
    else if(a==='addbet'){
      const d=$('#bd').value.trim(),s=num($('#bs').value),o=num($('#bo').value);
      if(!d||!(s>0)||!(o>1)){$('#bd').focus();return}
      S.bets.push({d,s,o,r:'p'});S.draft=null;save();render();
    }
    else if(a==='bw'||a==='bl'){S.bets[+t.dataset.i].r=a==='bw'?'w':'l';save();render()}
    else if(a==='bx'){S.bets.splice(+t.dataset.i,1);save();render()}
    else if(a==='install'&&installEv){installEv.prompt();installEv=null;render()}
  }
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&S.sheet)closeSheet();else if((e.key==='Enter'||e.key===' ')&&e.target.matches('.mr')){e.preventDefault();openSheet(e.target.dataset.open)}});
document.addEventListener('change',e=>{if(e.target.id==='am'){A.mid=e.target.value;$('#ak').innerHTML=marketOpts()}if(e.target.id==='cp'){S.prof=e.target.value;save();$('#cr').innerHTML=cbHtml()}});
document.addEventListener('input',e=>{
  const id=e.target.id;
  if(id==='q'){S.q=e.target.value;render();return}
  if(id==='cb'){S.budget=e.target.value;save();$('#cr').innerHTML=cbHtml();return}
  if(id==='ao'||id==='as'||id==='ab'){
    if(id==='ao')A.odds=e.target.value;else if(id==='as')A.stake=e.target.value;else{A.bank=e.target.value;save()}
    $('#av').innerHTML=avHtml();return;
  }
  const i=e.target.closest('[data-odds]');
  if(!i)return;
  S.odds[i.dataset.odds]=i.value;save();
  const[c,tx]=valueTxt(i.dataset.odds,+i.dataset.p);
  document.querySelectorAll('[data-v="'+i.dataset.odds+'"]').forEach(v=>{v.className='vl '+c;v.textContent=tx});
});
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEv=e;if(S.tab==='i')render()});
if('serviceWorker' in navigator)window.addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(()=>{}));
setInterval(()=>{renderSoon();notifyCheck()},30000);

applyTheme();
fetch('data.json',{cache:'no-cache'}).then(r=>r.json()).then(d=>{D=Object.assign(D,d)}).catch(()=>{}).then(()=>{renderPill();render();notifyCheck()});
})();
