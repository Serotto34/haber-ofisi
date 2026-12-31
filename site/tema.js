/* Renk, boyut ve lig teması. Üç sayfa da <head> içinde yükler; ayar localStorage.tema'da durur. Deneme: node ../test_tema.mjs */
(()=>{
/* a: vurgu tonu, ac: vurgu doygunluğu, al: vurgu açıklığı, z: zemin tonu, zc: zemin doygunluğu */
const R={
 mor:{ad:'Serotto moru',a:305,ac:.17,z:293,zc:1},
 mavi:{ad:'Şampiyonlar Ligi',a:232,ac:.1,z:276,zc:1.1,desen:'yildiz'},
 superlig:{ad:'Süper Lig',a:250,ac:.15,z:255,zc:1,desen:'superlig'},
 turuncu:{ad:'Avrupa Ligi',a:52,ac:.18,z:45,zc:.5,desen:'avrupa'},
 yesil:{ad:'Konferans Ligi',a:150,ac:.19,z:160,zc:.5,desen:'serit'},
 kirmizi:{ad:'Kırmızı',a:24,ac:.19,z:18,zc:.6},
 pembe:{ad:'Premier Lig',a:350,ac:.2,z:318,zc:.95},
 mercan:{ad:'La Liga',a:36,ac:.16,z:275,zc:.35},
 turkuaz:{ad:'Serie A',a:200,ac:.13,z:235,zc:.6},
 lacivert:{ad:'Bundesliga',a:20,ac:.18,z:262,zc:.7},
 sari:{ad:'Dünya Kupası',a:95,ac:.17,z:90,zc:.35}}
const LIG={'uefa.champions':'mavi','uefa.super_cup':'mavi','uefa.europa':'turuncu','uefa.europa.conf':'yesil','fifa.world':'sari','fifa.cwc':'sari'},ULKE={tur:'superlig',eng:'pembe',esp:'mercan',ita:'turkuaz',ger:'lacivert'}
const ligTema=l=>l?LIG[l.replace(/_qual$/,'')]||ULKE[l.split('.')[0]]||null:null

/* oklch -> #rrggbb. Ekrana sığmayan renkte doygunluk düşer, açıklık ve ton kalır */
const dog=(L,C,h)=>{const a=C*Math.cos(h*Math.PI/180),b=C*Math.sin(h*Math.PI/180),l=(L+.3963377774*a+.2158037573*b)**3,m=(L-.1055613458*a-.0638541728*b)**3,s=(L-.0894841775*a-1.291485548*b)**3
 return[4.0767416621*l-3.3077115913*m+.2309699292*s,-1.2684380046*l+2.6097574011*m-.3413193965*s,-.0041960863*l-.7034186147*m+1.707614701*s]}
const lch=(L,C,h)=>{let r=dog(L,C,h);while(C>0&&r.some(x=>x<-.0005||x>1.0005))r=dog(L,C=Math.max(0,C-.005),h)
 return'#'+r.map(x=>{x=Math.min(1,Math.max(0,x));return Math.round(255*(x<=.0031308?12.92*x:1.055*x**(1/2.4)-.055)).toString(16).padStart(2,'0')}).join('')}
const ton=hex=>{const[r,g,b]=[1,3,5].map(i=>{const x=parseInt(hex.slice(i,i+2),16)/255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4}),l=Math.cbrt(.4122214708*r+.5363325363*g+.0514459929*b),m=Math.cbrt(.2119034982*r+.6806995451*g+.1073969566*b),s=Math.cbrt(.0883024619*r+.2817188376*g+.6299787005*b)
 const a=1.9779984951*l-2.428592205*m+.4505937099*s,B=.0259040371*l+.7827717662*m-.808675766*s;return{h:(Math.atan2(B,a)*180/Math.PI+360)%360,c:Math.hypot(a,B)}}

/* bir temanın bütün renkleri. Açıklıklar sabit olduğu için yazı her tonda okunur */
function palet(t,gor){const z=(L,C)=>lch(L,C*t.zc,t.z),sicak=t.a>30&&t.a<125
 if(gor==='acik')return{bg:z(.975,.012),bg2:z(.93,.03),panel:z(.93,.03),pan2:z(.9,.045),hov:z(.86,.06),s1:z(.91,.04),s2:z(.89,.05),line:z(.76,.06),soft:z(.42,.06),ink:z(.2,.05),act:lch(.47,t.ac+.03,t.a),on:'#ffffff',iki:sicak?'#0b63b0':'#8a5400',star:'#8a5400',iyi:'#0b6b36',canli:'#0b6b36',red:'#b3202b',iyion:'#ffffff',ikion:'#ffffff'}
 const s=gor==='siyah'
 return{bg:s?'#000000':z(.18,.075),bg2:s?'#000000':z(.21,.09),panel:s?z(.19,.035):z(.255,.1),pan2:s?z(.24,.05):z(.29,.12),hov:s?z(.31,.07):z(.36,.14),s1:s?z(.16,.03):z(.32,.13),s2:s?z(.19,.035):z(.35,.14),line:s?z(.36,.06):z(.42,.11),soft:z(.82,.05),ink:z(.98,.01),act:lch(.75,t.ac,t.a),on:lch(.18,.06,t.a),iki:sicak?'#7cc4ff':'#ffc94d',star:'#ffc94d',iyi:'#6ee7a0',canli:'#6ee7a0',red:'#ff7a80',iyion:'#062812',ikion:sicak?'#04203a':'#2d1f00'}}
/* saha: temanın kendi tonunun koyusu ve açığı, istenirse yeşil. Üstündeki beyaz yazı hep okunur */
function saha(t,gor,yesil){const h=yesil?155:t.z,c=yesil?.085:Math.max(.07,.13*t.zc),k=gor==='siyah'?.05:0,z=(L,C=c)=>lch(L,C,h)
 return{sh1:z(.36-k),sh2:z(.415-k),shk:z(.24,c*.7),...gor==='acik'?{cim:z(.9,c*.45),cizgi:z(.45)+'99'}:{cim:z(.35-k),cizgi:'#ffffff77'}}}
const temaAl=(k,ozel)=>{if(k!=='ozel')return R[k]||R.mor;const{h,c}=ton(ozel);return{ad:'Kendi rengim',a:h,ac:Math.min(.2,c),z:h,zc:Math.min(1,c/.12)*(h>30&&h<190?.5:.9)}}

if(typeof document==='undefined'){globalThis.TemaDeneme={R,palet,saha,ligTema,temaAl};return}

const ILK={renk:'mor',ozel:'#ff3d7f',gor:'koyu',boy:100,en:100,dik:100,oto:true,yesil:false},SINIR={en:[60,200],dik:[70,160]},kok=document.documentElement
const oku=()=>{let s={};try{s=JSON.parse(localStorage.tema||'{}')||{}}catch{}
 s={...ILK,...s.genis&&{en:200},...s};delete s.genis;for(const k in SINIR)s[k]=Math.min(SINIR[k][1],Math.max(SINIR[k][0],+s[k]||100));if(s.renk!=='ozel'&&!R[s.renk])s.renk='mor';if(!/^#[0-9a-f]{6}$/i.test(s.ozel))s.ozel=ILK.ozel;if(!['koyu','siyah','acik'].includes(s.gor))s.gor='koyu';s.boy=Math.min(125,Math.max(85,+s.boy||100));return s}
let S=oku(),lig=null,ligAd='',yazi=()=>{}
const stil=document.head.appendChild(document.createElement('style'))
const DESEN={serit:'repeating-linear-gradient(115deg,transparent 0 46px,color-mix(in srgb,var(--act) 13%,transparent) 46px 74px)'}
const simdi=()=>S.oto&&ligTema(lig)||S.renk
function uygula(){const k=simdi(),t=temaAl(k,S.ozel),yaz=p=>Object.entries(p).map(([a,b])=>`--${a}:${b}`).join(';'),ayni=k==='mor'&&S.gor==='koyu'
 /* ilk ayarda sayfanın kendi renkleri kalır */
 stil.textContent=`:root{--z:${S.boy/100};--ex:${S.en/100};--dk:${S.dik/100};--desen:${DESEN[t.desen]||'none'};${ayni?'':yaz(palet(t,S.gor))};${yaz(saha(t,S.gor,S.yesil))};color-scheme:${S.gor==='acik'?'light':'dark'}!important}`
  +(S.gor==='acik'?`:is(#kat,#tahta){${yaz(palet(t,'koyu'))};color:var(--ink);color-scheme:dark}`:'')+(S.dik===100?'':'td,.mr>a,.sm,.yd{padding-block:max(1px,calc(8px + (var(--dk) - 1)*24px))!important}.yd{min-height:0!important}')
 kok.dataset.gor=S.gor;kok.dataset.desen=t.desen||'';Tema.ton=k==='mor'?null:lch(.62,Math.max(.1,t.ac),t.a);dispatchEvent(new Event('tema'));yazi()}
const sakla=()=>{try{localStorage.tema=JSON.stringify(S)}catch{}}
window.Tema={ton:null,lig(l,ad=''){if(l===lig)return;lig=l;ligAd=ad;uygula()}}
uygula();addEventListener('storage',e=>{if(e.key==='tema'){S=oku();uygula()}})

/* ---- ortak menü: üç sayfanın başlığı da aynı satırdır; sayfa çizilmeden önce eklenir ki yer değiştirmesin ---- */
document.head.appendChild(document.createElement('style')).textContent=`
.ana{display:flex;gap:2px 22px;align-items:center;min-width:0}.ana a{position:relative;min-height:44px;display:inline-flex;align-items:center;color:var(--soft)!important;text-decoration:none!important;font-weight:600;font-size:17px;white-space:nowrap}.ana a span{white-space:pre}.ana a:hover,.ana a[aria-current]{color:var(--ink)!important}
.ana a[aria-current]::after{content:"";position:absolute;inset:auto 0 5px;height:3px;border-radius:2px;background:var(--act)}
#hz-ac{flex:none;margin-left:auto;min-height:44px;display:inline-flex;gap:8px;align-items:center;border:1px solid var(--line);border-radius:10px;background:color-mix(in srgb,var(--bg) 70%,transparent);color:var(--ink);padding:0 14px;font:600 16px/1 "Sofia Sans",system-ui,sans-serif;cursor:pointer}#hz-ac svg{width:18px;height:18px}#hz-ac:hover{background:var(--hov)}
header .w{flex-wrap:nowrap!important}header h1.gizle{position:absolute;width:1px;height:1px;margin:0;overflow:hidden;clip-path:inset(50%)}
#hizli{zoom:calc(1/var(--z));width:min(680px,calc(100vw - 24px));max-width:none;margin:max(12px,9vh) auto auto;padding:0;border:1px solid var(--line);border-radius:16px;background:var(--panel);color:var(--ink);box-shadow:0 24px 70px #0009;overflow:hidden;font:400 16px/1.3 "Sofia Sans",system-ui,sans-serif}#hizli::backdrop{background:#0009}
#hizli .us{display:flex;align-items:center;border-bottom:1px solid var(--line)}#hizli input{flex:1;min-width:0;height:60px;border:0;outline:0;background:none;color:var(--ink);font:600 20px/1 "Sofia Sans",system-ui,sans-serif;padding:0 18px}#hizli input::placeholder{color:var(--soft);font-weight:400}#hizli .kp{width:52px;height:52px;border:0;background:none;color:var(--soft);font-size:18px;cursor:pointer}
#hizli .ls{max-height:min(62vh,560px);overflow:auto;padding:8px;scrollbar-width:thin}#hizli h2{font:700 14px/1 "Sofia Sans",system-ui,sans-serif;color:var(--soft);margin:12px 10px 6px}
#hizli .ls a{display:grid;grid-template-columns:36px minmax(0,1fr);gap:12px;align-items:center;min-height:52px;padding:6px 10px;border-radius:10px;color:var(--ink);text-decoration:none}#hizli .ls a[aria-selected=true]{background:var(--hov)}#hizli .ls b{display:block;font-weight:600;line-height:1.25}#hizli .ls small{display:block;color:var(--soft);font-size:14px}
#hizli .ls i{width:36px;height:36px;border-radius:9px;background:var(--pan2,var(--hov));display:grid;place-items:center;font:700 14px/1 "Sofia Sans",sans-serif;overflow:hidden}#hizli .ls i img{width:100%;height:100%;object-fit:cover;object-position:top}#hizli .yk{padding:18px 12px;margin:0;color:var(--soft)}
@media(max-width:900px){#hz-ac span{display:none}#hz-ac{padding:0;width:44px;justify-content:center;border-color:transparent;background:none}#hz-ac svg{width:21px;height:21px}}
@media(max-width:700px){.ana{gap:2px 14px;flex:1 1 0;overflow-x:auto;scrollbar-width:none}.ana a{font-size:16px}.ana a span{display:none}header .w{gap:6px 10px!important;padding-inline:12px!important}header .ev img,#ust .ev img{width:36px!important;height:36px!important}#hz-ac,#tema-ac{width:40px!important}}
@media(max-width:430px){.ana{gap:2px 9px}.ana a{flex:none;font-size:15px}a.ev:has(~.ana){display:none!important}}
@media(max-width:350px){.ana{gap:2px 10px}.ana a{font-size:15px}}`

/* ---- hızlı arama: Ctrl+K ya da / ile açılır; dosyalar ilk açılışta iner ---- */
const sade=s=>String(s||'').toLocaleLowerCase('tr').replace(/ı/g,'i').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ø/g,'o').replace(/ł/g,'l').replace(/đ/g,'d').replace(/ß/g,'ss').replace(/æ/g,'ae')
const SAYFA=[['Haber siteleri','15 sitenin gündemi','./#haberler'],['X masası','X’te konuşulanlar','./#x'],['Yatay video fikirleri','Küçük kanallarda tutan uzun videolar','./#yatay'],['Maç Takip','Canlı skor, kadro, istatistik','takip.html'],['Transfer','Söylentiler ve resmî transferler','transfer.html'],['Uçak Takip','Transfer uçuşları, üç boyutlu harita','ucak.html'],['Taktik Tahtası','Üç boyutlu saha, diziliş, çizim','taktik.html'],['Oyuncu Analiz','Yüzdelikler, karşılaştırma','oyuncu.html'],['Piyasa değerleri','Transfermarkt listesi','oyuncu.html#g=piyasa'],['En pahalı transferler','Bütün zamanlar','oyuncu.html#g=transfer'],
 ...[['Süper Lig','tur.1'],['Şampiyonlar Ligi','uefa.champions'],['Avrupa Ligi','uefa.europa'],['Konferans Ligi','uefa.europa.conf'],['Premier Lig','eng.1'],['La Liga','esp.1'],['Serie A','ita.1'],['Bundesliga','ger.1'],['Ligue 1','fra.1']].map(([a,l])=>[a,'Puan durumu ve maçlar','takip.html#lig='+l])]
function hizliKur(){const ac=document.getElementById('hz-ac');if(!ac)return
 const Y=(t,a={},...c)=>{const e=Object.assign(document.createElement(t),a);e.append(...c.filter(Boolean));return e},p=Y('dialog',{id:'hizli'}),q=Y('input',{type:'text',placeholder:'Haber, maç, lig ya da oyuncu ara',autocomplete:'off',spellcheck:false}),ls=Y('div',{className:'ls',id:'hz-ls'}),kp=Y('button',{type:'button',className:'kp',textContent:'✕'})
 p.setAttribute('aria-label','Hızlı arama');for(const[k,v]of Object.entries({role:'combobox','aria-label':'Ara','aria-expanded':'true','aria-controls':'hz-ls','aria-autocomplete':'list'}))q.setAttribute(k,v);ls.setAttribute('role','listbox');ls.setAttribute('aria-label','Sonuçlar');kp.setAttribute('aria-label','Aramayı kapat');p.append(Y('div',{className:'us'},q,kp),ls);document.body.append(p)
 const bel={},al=f=>bel[f]??=fetch(f).then(r=>r.ok?r.json():null).catch(()=>{delete bel[f];return null})
 let sec=0,no=0,zam
 const isaret=j=>{const l=[...ls.querySelectorAll('a')];if(!l.length){q.removeAttribute('aria-activedescendant');return}sec=(j+l.length)%l.length;l.forEach((a,i)=>a.setAttribute('aria-selected',i===sec));q.setAttribute('aria-activedescendant',l[sec].id);l[sec].scrollIntoView({block:'nearest'})}
 const satir=([b,s,u,img])=>{const i=Y('i',{},img?Y('img',{src:img,alt:'',referrerPolicy:'no-referrer',onerror(){this.replaceWith(b[0])}}):b[0]),a=Y('a',{href:u},i,Y('span',{},Y('b',{textContent:b}),s&&Y('small',{textContent:s})));a.setAttribute('role','option');a.tabIndex=-1;return a}
 async function ara(){const n=++no,s=sade(q.value.trim()),ks=s.split(/\s+/).filter(Boolean),uy=t=>{const w=sade(t);return ks.every(k=>w.includes(k))},grup=[]
  const ciz=son=>{if(n!==no)return;const eski=sec;ls.replaceChildren(...grup.filter(g=>g[1].length).flatMap(([ad,l])=>[Y('h2',{textContent:ad}),...l.map(satir)]));ls.querySelectorAll('a').forEach((a,i)=>a.id='hz-'+i);if(!ls.children.length)ls.append(Y('p',{className:'yk',textContent:son?'Bunu bulamadım. Daha kısa yazmayı dene.':'Aranıyor…'}));isaret(son?Math.min(eski,Math.max(0,ls.querySelectorAll('a').length-1)):0)}
  if(!s){grup.push(['Sayfalar',SAYFA.slice(0,10)],['Ligler',SAYFA.slice(10)]);return ciz()}
  const sf=SAYFA.filter(x=>uy(x[0]));grup.push(['Sayfalar ve ligler',sf.slice(0,5)]);ciz()
  const uz=ks.reduce((a,b)=>b.length>a.length?b:a,'').replace(/[^a-z0-9]/g,''),[h,x,m,oy]=await Promise.all([al('haber.json'),al('x.json'),al('mac.json'),uz.length>2?al(`kariyer/a-${uz.slice(0,3)}.json`):null]);if(n!==no)return
  const hb=(d,k)=>(d?.haberler||[]).filter(v=>uy(v.b+' '+(v.kisi?.[0]||''))).sort((a,b)=>b.v-a.v).slice(0,5).map(v=>[v.b.replace(/[\p{Extended_Pictographic}\u{FE0F}\u{200D}]/gu,'').trim().slice(0,110),`${k}, Shorts puanı ${v.v}`,'./#h='+encodeURIComponent(v.id)])
  grup.push(['Oyuncular',(oy||[]).filter(k=>{const w=sade(k[1]+' '+k[2]).split(/[^a-z0-9]+/);return ks.every(a=>w.some(b=>b.startsWith(a)))}).sort((a,b)=>b[6]-a[6]||b[7]-a[7]).slice(0,6).map(k=>[k[1],[k[3],k[4]&&k[4]+' doğumlu'].filter(Boolean).join(', '),'oyuncu.html#tm='+k[0],k[5]&&`https://img.a.transfermarkt.technology/portrait/small/${k[0]}-${k[5]}`])],
   ['Maçlar',(m?.maclar||[]).filter(v=>v.t>Date.now()/1000-9000&&uy(`${v.a} ${v.b} ${v.l}`)).sort((a,b)=>a.t-b.t).slice(0,5).map(v=>[`${v.a} - ${v.b}`,`${v.l}, ${new Date(v.t*1000).toLocaleString('tr-TR',{day:'numeric',month:'long',...v.k&&{hour:'2-digit',minute:'2-digit'}})}`,'takip.html#m='+encodeURIComponent(v.id),v.ga])],
   ['Haberler',[...hb(h,'Haber siteleri'),...hb(x,'X masası')]]);ciz(true)}
 const git=a=>{p.close();const u=new URL(a.href),ayni=u.pathname===location.pathname||u.pathname.endsWith('/')&&location.pathname===u.pathname+'index.html';if(!ayni){location.href=a.href;return}if(!u.hash){scrollTo(0,0);if(location.hash)location.hash='';return}location.hash=u.hash}
 const goster=()=>{if(p.open||document.querySelector('dialog[open]')||kok.dataset.yayin!=null)return;q.value='';sec=0;p.showModal();q.focus();ara()}
 ac.onclick=goster;kp.onclick=()=>p.close();q.oninput=()=>{clearTimeout(zam);sec=0;zam=setTimeout(ara,120)}
 p.addEventListener('click',e=>{if(e.target===p)return p.close();const a=e.target.closest('.ls a');if(a&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey){e.preventDefault();git(a)}});ls.addEventListener('pointermove',e=>{const a=e.target.closest('a');if(a&&a.getAttribute('aria-selected')!=='true')isaret([...ls.querySelectorAll('a')].indexOf(a))})
 p.addEventListener('keydown',e=>{e.stopPropagation();const y={ArrowDown:1,ArrowUp:-1}[e.key];if(y){e.preventDefault();isaret(sec+y)}else if(e.key==='Enter'&&e.target===q){e.preventDefault();const a=ls.querySelector('[aria-selected=true]');if(a)e.ctrlKey||e.metaKey?open(a.href,'_blank','noopener'):git(a)}})
 addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&!e.altKey&&e.key.toLowerCase()==='k'||e.key==='/'&&!e.ctrlKey&&!e.metaKey&&!e.altKey&&!e.target.closest?.('input,select,textarea,[popover],[contenteditable]')){e.preventDefault();goster()}})}

/* ---- ayar düğmesi: soluk durur, üzerine gelince belirir ---- */
const CSS=`
[data-gor=acik] header .ev{background:#1d1233;border-radius:8px}
#tema-ac{flex:none;width:44px;height:44px;border:0;border-radius:10px;background:none;padding:0;display:grid;place-items:center;color:var(--ink);opacity:.22;cursor:pointer;transition:opacity .15s ease-out}#tema-ac svg{width:20px;height:20px}
#yayin-ac{flex:none;width:44px;height:44px;margin-left:-20px;border-radius:10px;display:grid;place-items:center;color:var(--ink);opacity:.16;transition:opacity .15s ease-out}#yayin-ac svg{width:20px;height:20px}#yayin-ac:hover,#yayin-ac:focus-visible{opacity:1}@media(max-width:700px){#yayin-ac{display:none}}
#tema-ac:hover,#tema-ac:focus-visible,#tema-ac[aria-expanded=true]{opacity:1}
@media(max-width:1100px){#ust .se{order:1}}
#tema{zoom:calc(1/var(--z));position:fixed;inset:60px 14px auto auto;margin:0;width:min(340px,calc(100vw - 28px));max-height:calc(100dvh - 76px);overflow:auto;padding:0;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:14px;box-shadow:0 14px 40px #0007;font:400 15px/1.35 "Sofia Sans",system-ui,sans-serif;scrollbar-width:thin}
#tema:popover-open{animation:tema-ac .14s ease-out}@keyframes tema-ac{from{opacity:0;transform:translateY(-6px)}}@media(prefers-reduced-motion:reduce){#tema:popover-open{animation:none}}
#tema .bs{position:sticky;top:0;z-index:1;display:flex;justify-content:space-between;align-items:center;padding:4px 4px 4px 16px;background:var(--panel);border-bottom:1px solid var(--line)}#tema h2{font-size:22px}
#tema button{font:inherit;color:inherit;cursor:pointer}#tema .kp{width:44px;height:44px;border:0;background:none;font-size:18px}
#tema .ic{display:grid;gap:16px;padding:12px 16px 16px}#tema h3{font-size:17px;margin:0 0 6px}#tema .du{margin:0;color:var(--soft)}
#tema .rk{display:grid;grid-template-columns:1fr 1fr;gap:4px}#tema .rk button,#tema .rk label,#tema .uc button,#tema .sf{position:relative;display:flex;align-items:center;gap:8px;min-height:44px;padding:4px 8px;border:1px solid transparent;border-radius:8px;background:none;line-height:1.15;text-align:left;cursor:pointer}
#tema .rk :is(button,label):hover,#tema .uc button:hover,#tema .sf:hover{background:var(--hov)}#tema .rk [aria-pressed=true]{border-color:var(--act);background:var(--hov);font-weight:700}
#tema .rk i{flex:none;width:22px;height:22px;border-radius:50%;background:linear-gradient(120deg,var(--k2) 50%,var(--k1) 50%);box-shadow:0 0 0 1px var(--line)}
#tema .rk input{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:pointer}#tema .rk label:focus-within{outline:3px solid var(--act);outline-offset:2px}
#tema .uc{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}#tema .uc button,#tema .sf{justify-content:center;border-color:var(--line)}#tema .uc [aria-pressed=true]{background:var(--act);color:var(--on);border-color:var(--act);font-weight:700}
#tema .by{display:grid;grid-template-columns:minmax(0,1fr) 50px;gap:10px;align-items:center}#tema .by input{width:100%;height:44px;margin:0;padding:0;border:0;background:none;accent-color:var(--act);cursor:pointer}#tema output{text-align:right;font-variant-numeric:tabular-nums}
#tema .ol2{display:grid;grid-template-columns:minmax(0,1fr) 44px 56px 44px;gap:6px;align-items:center}#tema .ol2+.ol2{margin-top:6px}#tema .ol2 button{height:44px;border:1px solid var(--line);border-radius:8px;background:none;font-size:22px;line-height:1}#tema .ol2 button:hover{background:var(--hov)}#tema .ol2 button:disabled{opacity:.35;cursor:default}#tema .ol2 output{text-align:center}
#tema .on{display:grid;grid-template-columns:24px minmax(0,1fr);gap:4px 10px;align-items:center;min-height:44px;cursor:pointer}#tema .on input{width:20px;height:20px;min-height:0;margin:0;accent-color:var(--act);cursor:pointer}#tema small{display:block;font-size:14px;color:var(--soft)}`
function kur(){const yer=document.querySelector('#ust')||document.querySelector('header .w');if(!yer)return
 stil.before(Object.assign(document.createElement('style'),{textContent:CSS}))
 const b=document.createElement('button');b.id='tema-ac';b.type='button';b.setAttribute('popovertarget','tema');b.setAttribute('aria-label','Ayarlar: renk ve boyut')
 b.title='Ayarlar';b.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="3"/><circle cx="8" cy="17" r="3"/></svg>'
 /* yayın paneli: bilerek soluk ve ipucusuz, yalnız yayın bilgisayarında çalışır */
 const y=document.createElement('a');y.id='yayin-ac';y.href='yayin.html';y.setAttribute('aria-label','Yayın paneli');y.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="2"/><path d="M8 8a6 6 0 0 0 0 8M16 8a6 6 0 0 1 0 8M5 5a10 10 0 0 0 0 14M19 5a10 10 0 0 1 0 14"/></svg>'
 yer.append(b,y)
 const p=document.createElement('div');p.id='tema';p.setAttribute('popover','');p.setAttribute('role','dialog');p.setAttribute('aria-label','Ayarlar')
 const ren=(k,t)=>{const q=palet(t,'koyu');return`--k1:${q.act};--k2:${q.hov}`}
 p.innerHTML=`<div class="bs"><h2>Ayarlar</h2><button type="button" class="kp" popovertarget="tema" popovertargetaction="hide" aria-label="Ayarları kapat">✕</button></div><div class="ic">
<p class="du" role="status"></p>
<section><h3>Sayfa eni ve boyu</h3>${[['en','En','daralt','genişlet'],['dik','Boy','kısalt','uzat']].map(([k,a,x,y])=>`<div class="ol2"><span>${a}</span><button type="button" data-m="${k}" data-y="-10" aria-label="Sayfayı ${x}" title="Sayfayı ${x}">−</button><output data-o="${k}" aria-live="polite"></output><button type="button" data-m="${k}" data-y="10" aria-label="Sayfayı ${y}" title="Sayfayı ${y}">+</button></div>`).join('')}</section>
<section><h3>Renk</h3><div class="rk">${Object.entries(R).map(([k,t])=>`<button type="button" data-r="${k}"><i style="${ren(k,t)}"></i>${t.ad}</button>`).join('')}<label data-oz><i></i>Kendi rengim<input type="color" aria-label="Kendi rengini seç"></label></div></section>
<label class="on"><input type="checkbox" data-a="oto"><span>Maçın ligine göre otomatik<small>Maçı açınca o ligin teması gelir</small></span></label>
<section><h3>Görünüm</h3><div class="uc"><button type="button" data-g="koyu">Koyu</button><button type="button" data-g="siyah">Siyah</button><button type="button" data-g="acik">Açık</button></div></section>
<label class="on"><input type="checkbox" data-a="yesil"><span>Yeşil saha<small>Kapalıyken saha sitenin renginde olur</small></span></label>
<section><h3 id="tema-by">Boyut</h3><div class="by"><input type="range" min="85" max="125" step="5" aria-labelledby="tema-by"><output></output></div></section>
<button type="button" class="sf">Sıfırla</button>
<section><h3>Site denetçisi</h3><p class="dn">Durum okunuyor</p></section></div>`
 document.body.append(p)
 const $=s=>p.querySelector(s),ayar=(o,n)=>{Object.assign(S,o);sakla();uygula();if(n)$('.du').textContent=n}
 /* lig teması açıkken elle renk seçilirse seçilen renk kazanır */
 const elle=o=>{const kapat=S.oto&&ligTema(lig);ayar({...o,...kapat&&{oto:false}},kapat?'Senin rengin geçerli. Otomatik lig teması kapandı.':'')}
 p.addEventListener('keydown',e=>e.stopPropagation())
 p.addEventListener('click',e=>{const q=e.target.closest('button');if(!q)return;if(q.dataset.r)elle({renk:q.dataset.r});else if(q.dataset.m){const k=q.dataset.m;ayar({[k]:Math.min(SINIR[k][1],Math.max(SINIR[k][0],S[k]+ +q.dataset.y))})}else if(q.dataset.g)ayar({gor:q.dataset.g});else if(q.className==='sf')ayar({...ILK})})
 $('[type=color]').oninput=e=>elle({renk:'ozel',ozel:e.target.value});$('[type=color]').onclick=()=>{if(S.renk!=='ozel')elle({renk:'ozel'})}
 $('[type=range]').oninput=e=>ayar({boy:+e.target.value});p.querySelectorAll('[data-a]').forEach(c=>c.onchange=()=>ayar({[c.dataset.a]:c.checked}))
 yazi=()=>{const k=simdi(),o=S.oto&&ligTema(lig);p.querySelectorAll('[data-r]').forEach(q=>q.setAttribute('aria-pressed',q.dataset.r===k));$('[data-oz]').setAttribute('aria-pressed',k==='ozel');$('[data-oz] i').style.cssText=ren('ozel',temaAl('ozel',S.ozel));$('[type=color]').value=S.ozel
  p.querySelectorAll('[data-g]').forEach(q=>q.setAttribute('aria-pressed',q.dataset.g===S.gor));$('[type=range]').value=S.boy;$('.by output').textContent='%'+S.boy;p.querySelectorAll('[data-o]').forEach(q=>q.textContent='%'+S[q.dataset.o]);
  /* sayfa pencereye dayanınca daha fazla genişlemez */
  const dolu=document.querySelector('main.w,.w')?.getBoundingClientRect().width>=kok.clientWidth-1;p.querySelectorAll('[data-m]').forEach(q=>{const k=q.dataset.m,art=q.dataset.y>0;q.disabled=S[k]===SINIR[k][+art]||art&&k==='en'&&dolu});p.querySelectorAll('[data-a]').forEach(c=>c.checked=S[c.dataset.a])
  $('.du').textContent=o?`Şu an otomatik: ${ligAd||R[o].ad}`:`Şu an: ${temaAl(k,S.ozel).ad}`}
 /* denetçi: taramayı onaran görevlinin son raporu, ayarlar açılınca okunur */
 const denet=async()=>{const y=$('.dn');try{const r=await fetch('durum.json',{cache:'no-cache'});if(!r.ok)throw 0;const d=await r.json(),dk=Math.round((Date.now()/1e3-d.t)/60),boz=Object.keys(d.bolum).filter(k=>!d.bolum[k].ok),son=d.gecmis.length;y.textContent=`${dk>60?'Tarama gecikti, son kontrol':'Son kontrol'} ${dk<1?'az önce':dk<120?dk+' dk önce':Math.round(dk/60)+' sa önce'}. ${boz.length?'Onarılıyor: '+boz.join(', ')+'.':'Sorun yok.'}${son?` Son 7 günde ${son} onarım yapıldı.`:''}`}catch{y.textContent='Denetçi raporu bu sayfada yok.'}}
 p.addEventListener('toggle',e=>{if(e.newState==='open')denet();b.setAttribute('aria-expanded',e.newState==='open');yazi()});b.setAttribute('aria-expanded','false')
 yazi()}
const kurHep=()=>{hizliKur();kur()};document.readyState==='loading'?addEventListener('DOMContentLoaded',kurHep):kurHep()
})()
