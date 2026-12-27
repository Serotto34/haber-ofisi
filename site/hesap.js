/* Maç Takip'in sayfaya dokunmayan hesapları. Deneme: node ../test_takip.mjs */
export const LIG={'tur.1':'Süper Lig','tur.kupa':'Türkiye Kupası','uefa.champions':'Şampiyonlar Ligi','uefa.europa':'Avrupa Ligi','uefa.europa.conf':'Konferans Ligi','fifa.world':'Dünya Kupası','uefa.euro':'Avrupa Şampiyonası','uefa.nations':'Uluslar Ligi','uefa.euroq':'Euro elemeleri','fifa.worldq.uefa':'Dünya Kupası elemeleri (Avrupa)','eng.1':'Premier Lig','esp.1':'La Liga','ita.1':'Serie A','ger.1':'Bundesliga','fra.1':'Ligue 1',
'uefa.champions_qual':'Şampiyonlar Ligi elemesi','uefa.europa_qual':'Avrupa Ligi elemesi','uefa.europa.conf_qual':'Konferans Ligi elemesi','uefa.super_cup':'UEFA Süper Kupa','fifa.cwc':'Kulüpler Dünya Kupası','fifa.intercontinental_cup':'Kıtalararası Kupa','eng.fa':'FA Cup','eng.league_cup':'İngiltere Lig Kupası','eng.charity':'İngiltere Süper Kupası','esp.copa_del_rey':'İspanya Kral Kupası','esp.super_cup':'İspanya Süper Kupası','ita.coppa_italia':'İtalya Kupası','ita.super_cup':'İtalya Süper Kupası','ger.dfb_pokal':'Almanya Kupası','ger.super_cup':'Almanya Süper Kupası','fra.coupe_de_france':'Fransa Kupası','fra.super_cup':'Fransa Süper Kupası','fifa.friendly':'Millî hazırlık maçları',
'ned.1':'Hollanda Ligi','por.1':'Portekiz Ligi','bel.1':'Belçika Ligi','sco.1':'İskoçya Ligi','gre.1':'Yunanistan Ligi','ksa.1':'Suudi Arabistan Ligi','eng.2':'İngiltere Championship','esp.2':'La Liga 2','ita.2':'Serie B','ger.2':'Bundesliga 2','fra.2':'Ligue 2','aut.1':'Avusturya Ligi','den.1':'Danimarka Ligi','swe.1':'İsveç Ligi','nor.1':'Norveç Ligi','rus.1':'Rusya Ligi','bra.1':'Brezilya Serie A','arg.1':'Arjantin Ligi','usa.1':'MLS','mex.1':'Meksika Ligi','conmebol.libertadores':'Libertadores Kupası','conmebol.sudamericana':'Sudamericana Kupası','conmebol.america':'Copa América','caf.nations':'Afrika Uluslar Kupası','caf.champions':'Afrika Şampiyonlar Ligi','caf.confed':'Afrika Konfederasyon Kupası','afc.champions':'Asya Şampiyonlar Ligi','aus.1':'Avustralya Ligi','jpn.1':'Japonya Ligi','chn.1':'Çin Ligi','rsa.1':'Güney Afrika Ligi','club.friendly':'Kulüp hazırlık maçları','eng.3':'İngiltere League One','eng.4':'İngiltere League Two','eng.5':'İngiltere National League'}
export const ONCE=Object.keys(LIG).slice(0,33)
const TR={Fenerbahce:'Fenerbahçe',Besiktas:'Beşiktaş','Istanbul Basaksehir':'Başakşehir',Kasimpasa:'Kasımpaşa','Caykur Rizespor':'Rizespor',Genclerbirligi:'Gençlerbirliği',Goztepe:'Göztepe',Eyupspor:'Eyüpspor','Erzurum BB':'Erzurumspor','Bayern Munich':'Bayern Münih',Internazionale:'Inter','AC Milan':'Milan','AS Roma':'Roma','Paris Saint-Germain':'PSG',Marseille:'Marsilya','FC Cologne':'Köln','Red Star Belgrade':'Kızılyıldız','AEK Athens':'AEK',Turkey:'Türkiye',Turkiye:'Türkiye',Germany:'Almanya',France:'Fransa',Spain:'İspanya',England:'İngiltere',Italy:'İtalya',Portugal:'Portekiz',Netherlands:'Hollanda',Argentina:'Arjantin',Brazil:'Brezilya',Belgium:'Belçika',Croatia:'Hırvatistan',Greece:'Yunanistan',Switzerland:'İsviçre',Austria:'Avusturya',Poland:'Polonya',Sweden:'İsveç',Norway:'Norveç',Denmark:'Danimarka',Scotland:'İskoçya',Wales:'Galler',Romania:'Romanya',Hungary:'Macaristan',Czechia:'Çekya',Serbia:'Sırbistan',Ukraine:'Ukrayna',Morocco:'Fas',Japan:'Japonya','South Korea':'Güney Kore','United States':'ABD',Mexico:'Meksika'}
export const ad=t=>TR[t]||t||''

/* son: maç bitti, canli: oynanıyor, once: başlamadı, yok: oynanmadı */
export function durum(st){const n=st?.type?.name||'',s=st?.type?.state,d=/POSTPONED/.test(n)?'Ertelendi':/CANCEL/.test(n)?'İptal':/ABANDON/.test(n)?'Yarıda kaldı':/SUSPEND/.test(n)?'Durdu':/DELAY/.test(n)?'Gecikti':''
 if(d&&d!=='Durdu'&&d!=='Gecikti')return{h:'yok',y:d}
 if(d)return{h:s==='pre'?'once':'canli',y:d}
 if(s==='post')return{h:'son',y:/PEN/.test(n)?'Pen.':/AET|EXTRA/.test(n)?'Uz.':'MS'}
 if(s==='in')return{h:'canli',y:/HALFTIME/.test(n)?'Devre arası':/SHOOTOUT/.test(n)?'Penaltılar':st.displayClock||st.type.shortDetail||'Canlı'}
 return{h:'once',y:''}}

/* ilk yarı skoru: goller dakikasından sayılır. Veri skorla tutmuyorsa null */
export function ilkYari(goller,ev,dep,skor){const g=goller.filter(x=>!x.seri);if(g.length!==skor[0]+skor[1])return null
 const i=g.filter(x=>parseInt(x.dk)<=45);return[i.filter(x=>x.tk===ev).length,i.filter(x=>x.tk===dep).length]}

/* maç puanı, 3-10. d: oyuncunun maç istatistikleri, poz: G/D/M/F, fark: takımının gol farkı */
export function puan(d,poz,fark=0){const n=k=>+d[k]||0,dk=n('minutes');if(dk<10)return null
 let p=6.3+n('totalGoals')*1.05-n('penaltyKickGoals')*.25+n('goalAssists')*.75+Math.max(0,n('shotAssists')-n('goalAssists'))*.13+n('bigChanceCreated')*.15
 p+=Math.max(0,n('shotsOnTarget')-n('totalGoals'))*.12-n('shotsOffTarget')*.04-n('bigChanceMissed')*.2+n('shotsOnPost')*.15-n('penaltyKicksMissed')*.8
 if(n('totalPasses'))p+=(n('accuratePasses')/n('totalPasses')-.78)*Math.min(n('totalPasses'),60)/60*2
 p+=n('accurateCrosses')*.06+n('wonContest')*.08+n('penAreaEntries')*.02+n('effectiveTackles')*.1+n('interceptions')*.1+Math.min(n('totalClearance'),10)*.035+Math.min(n('ballRecovery'),10)*.025+(n('duelsWon')-n('duelsLost'))*.035
 p+=n('foulsSuffered')*.04-n('foulsCommitted')*.06-n('offsides')*.05-n('yellowCards')*.25-n('redCards')*1.5-n('ownGoals')*1-n('penaltyKickConceded')*.5
 if(poz==='G')p+=n('saves')*.27-n('goalsConceded')*.3+n('penaltyKicksSaved')*.8
 if(poz==='D')p-=n('goalsConceded')*.12
 if((poz==='G'||poz==='D')&&dk>=60&&!n('goalsConceded'))p+=.45
 p+=fark>0?.15:fark<0?-.15:0
 return Math.round(Math.min(10,Math.max(3,p))*10)/10}

const HAT=p=>{const a=p.split('-')[0];return a==='G'?0:a==='SW'?1:/^(CD|CB|D)$/.test(a)?2:/^(LB|RB|LWB|RWB|WB)$/.test(a)?2.1:a==='DM'?3:/^(CM|M|LM|RM)$/.test(a)?4:a==='AM'?5:6},
YAN=p=>/^L/.test(p)?-2:/-L$/.test(p)?-1:/^R/.test(p)?2:/-R$/.test(p)?1:0
/* ilk 11'i dizilişe göre hatlara böler, her hat soldan sağa */
export function dizilis(on,f){const s=[...on].sort((a,b)=>HAT(a.poz)-HAT(b.poz)),n=(f||'').split('-').map(Number);const h=n.every(x=>x>0)&&n.reduce((a,b)=>a+b,0)===s.length-1?n:[4,3,3]
 const o=[s.slice(0,1)];let i=1;for(const k of h){o.push(s.slice(i,i+k));i+=k}
 return o.filter(x=>x.length).map(x=>x.sort((a,b)=>YAN(a.poz)-YAN(b.poz)))}
export const mevki=p=>{const h=HAT(p||'');return h===0?'G':h<3?'D':h<6?'M':'F'}

/* baskı eğrisi: rakip sahanın son bölümündeki toplu oyun, dakika dakika. + ev sahibi */
export function baski(pl,ev){if(pl.filter(p=>p.x>0).length<150)return null
 const son=Math.max(45,...pl.map(p=>p.dk)),h=new Float64Array(son+1)
 for(const p of pl){if(p.x<62||!/^(Pass|Cross|Take On|Corner|Free Kick|Throw In|Shot|Goal|Penalty)/.test(p.tur)||p.tur==='Goal Kick')continue
  h[p.dk]+=(p.tk===ev?1:-1)*(/^(Shot|Goal|Penalty)/.test(p.tur)?2.5:((p.x-55)/45)**2)}
 const y=[...h].map((_,i)=>{let t=0,w=0;for(let j=Math.max(0,i-3);j<=Math.min(son,i+3);j++){const k=Math.exp(-((i-j)**2)/4);t+=h[j]*k;w+=k}return t/w}),m=Math.max(...y.map(Math.abs))||1
 return y.map(v=>v/m)}

/* puan tablosu: maç listesinden iç saha, dış saha, son n maç. f: form, yeniden eskiye */
export function tablo(ms,tur,n=5){const T={},ek=(t,a,y,m)=>{const x=T[t.id]??={id:t.id,ad:t.ad,o:0,g:0,b:0,m:0,a:0,y:0,p:0,f:[]};if(tur==='son'&&x.o>=n)return;x.o++;x.a+=a;x.y+=y;const s=a>y?'g':a<y?'m':'b';x[s]++;x.p+=s==='g'?3:s==='b'?1:0;x.f.push(s)}
 for(const m of [...ms].sort((a,b)=>b.t-a.t)){if(tur!=='dis')ek(m.ev,m.s[0],m.s[1]);if(tur!=='ic')ek(m.dep,m.s[1],m.s[0])}
 return Object.values(T).sort((a,b)=>b.p-a.p||(b.a-b.y)-(a.a-a.y)||b.a-a.a||a.ad.localeCompare(b.ad,'tr'))}

/* canlı anlatımı Türkçeye çevirir; tanımadığı cümleyi olduğu gibi bırakır */
const YER=[[/from the left side of the six yard box/,'altı pasın solundan'],[/from the right side of the six yard box/,'altı pasın sağından'],[/from the centre of the box/,'ceza sahasının ortasından'],[/from the left side of the box/,'ceza sahasının solundan'],[/from the right side of the box/,'ceza sahasının sağından'],[/from outside the box/,'ceza sahası dışından'],[/from very close range/,'çok yakından'],[/from a difficult angle.* on the left/,'soldan dar açıdan'],[/from a difficult angle.* on the right/,'sağdan dar açıdan'],[/from (long range|more than)/,'uzaktan']]
const VUR=[[/right footed shot/,'sağ ayakla'],[/left footed shot/,'sol ayakla'],[/\bheader\b/,'kafayla']],sec=(l,t)=>l.find(([r])=>r.test(t))?.[1]
export function cevir(c){const t=c.text||'',tur=c.play?.type?.text||'',o=(c.play?.participants||[]).map(p=>p.athlete?.displayName),tk=ad(c.play?.team?.displayName),kim=o[0]?`${o[0]} (${tk})`:tk;let m
 const nasil=[sec(YER,t),sec(VUR,t)].filter(Boolean).join(' '),sk=/([^.!,]+?) (\d+), ([^.]+?) (\d+)\./.exec(t),skor=sk?` ${ad(sk[1].trim())} ${sk[2]}, ${ad(sk[3].trim())} ${sk[4]}.`:''
 if(/^Own Goal/i.test(tur))return`Kendi kalesine gol: ${o[0]||''}.${skor}`
 if(/^Goal(?! Kick)/.test(tur))return`GOL! ${kim}${nasil?`, ${nasil}`:''}.${o[1]?` Asist: ${o[1]}.`:''}${skor}`
 if(/^Penalty - Scored/.test(tur))return`GOL! Penaltı: ${kim}.${skor}`
 if(/^Penalty - /.test(tur))return`Penaltı kaçtı: ${kim}.`
 if(/^Shot/.test(tur))return`${kim}${nasil?`, ${nasil}`:''} vurdu: ${/Blocked/.test(tur)?'savunma engelledi':/On Target/.test(tur)?'kaleci kurtardı':/Woodwork/.test(tur)?'direkten döndü':'auta gitti'}.${o[1]?` Pası veren: ${o[1]}.`:''}`
 if(/^Yellow Card/.test(tur))return`Sarı kart: ${kim}.`
 if(/Red Card|Second Yellow/i.test(tur))return`${/Second|Yellow/i.test(tur)?'İkinci sarıdan kırmızı':'Kırmızı'} kart: ${kim}.`
 if(tur==='Substitution'&&o.length>1)return`Oyuncu değişikliği (${tk}): ${o[0]} girdi, ${o[1]} çıktı.`
 if((m=/^Foul by (.+?) \((.+)\)/.exec(t)))return`Faul: ${m[1]} (${ad(m[2])}).`
 if((m=/^Hand ?ball by (.+?) \((.+)\)/i.exec(t)))return`Elle oynama: ${m[1]} (${ad(m[2])}).`
 if((m=/^(.+?) \((.+?)\) wins a free kick/.exec(t)))return`${m[1]} (${ad(m[2])}) serbest vuruş kazandı.`
 if((m=/\. (.+?) is caught offside/.exec(t)))return`Ofsayt: ${m[1]} (${tk}).`
 if((m=/^Corner, (.+?)\. Conceded by (.+?)\.?$/.exec(t)))return`Korner: ${ad(m[1])}. Topu dışarı atan: ${m[2]}.`
 if((m=/^Penalty conceded by (.+?) \((.+?)\)/.exec(t)))return`Penaltıya sebep olan: ${m[1]} (${ad(m[2])}).`
 if((m=/^Penalty (.+?)\. (.+?) draws a foul/.exec(t)))return`Penaltı! ${m[2]} (${ad(m[1])}) düşürüldü.`
 if((m=/injury (.+?) \((.+?)\)/.exec(t)))return`Oyun durdu, sakatlık: ${m[1]} (${ad(m[2])}).`
 if(/^Delay over/.test(t))return'Oyun devam ediyor.'
 if(/^Delay in match/.test(t))return'Oyun durdu.'
 if((m=/announced (\d+) minutes? of added time/.exec(t)))return`Uzatma: ${m[1]} dakika.`
 if(/^Lineups are announced/.test(t))return'Kadrolar açıklandı, oyuncular ısınıyor.'
 if(/^First Half begins/.test(t))return'Maç başladı.'
 if(/^First Half ends/.test(t))return`İlk yarı bitti.${skor}`
 if(/^Second Half begins/.test(t))return'İkinci yarı başladı.'
 if(/^Second Half ends/.test(t))return`İkinci yarı bitti.${skor}`
 if(/^Match ends/.test(t))return`Maç bitti.${skor}`
 return t}

/* İngilizce şut metninden vuruş türü ve hücumun türü */
export function sutBilgi(m=''){return{tip:/header/i.test(m)?'Kafa':/right foot/i.test(m)?'Sağ ayak':/left foot/i.test(m)?'Sol ayak':'',durum:/penalty/i.test(m)?'Penaltı':/free kick/i.test(m)?'Serbest vuruş':/following a corner/i.test(m)?'Korner sonrası':/set piece/i.test(m)?'Duran top':/fast break/i.test(m)?'Hızlı hücum':'Normal oyun'}}

/* iki takımın grafik rengi: zeminde seçilir (en az 3:1) ve birbirine karışmaz. Dönen: [renk, üstündeki yazı] çiftleri */
const kan=h=>[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)),isik=h=>{const[r,g,b]=kan(h).map(x=>(x/=255)<=.04045?x/12.92:((x+.055)/1.055)**2.4);return .2126*r+.7152*g+.0722*b},kar=(a,b)=>(Math.max(a,b)+.05)/(Math.min(a,b)+.05)
export function takimRenk(ev,dep,acik=false){const z=acik?.8:.035,h6=x=>/^[0-9a-f]{6}$/i.test(x||''),uygun=h=>kar(isik(h),z)>=3,uzak=(a,b)=>Math.hypot(...kan(a).map((x,i)=>x-kan(b)[i]))>120
 /* rengi zeminden ayrılana kadar beyaza ya da siyaha yaklaştırır, tonu kalır */
 const ac=h=>{let k=kan(h);for(let i=0;i<20&&!uygun(h);i++){k=k.map(x=>Math.round(x+((acik?0:255)-x)*.12));h=k.map(x=>x.toString(16).padStart(2,'0')).join('')}return h}
 const aday=t=>{const l=[t?.color,t?.alternateColor].filter(h6);return[...l.filter(uygun),...l.map(ac)]}
 const a=aday(ev)[0]||(acik?'0b63b0':'5fc8ff'),b=aday(dep).find(x=>uzak(x,a))||[acik?'8a5400':'ffc94d',acik?'0b63b0':'5fc8ff'].find(x=>uzak(x,a))
 return[a,b].map(h=>['#'+h,onRenk('#'+h)])}
/* zemin rengine göre okunan yazı rengi */
export const onRenk=h=>isik(h.replace('#',''))>.18?'#101010':'#ffffff'

/* hücum yönleri: rakip sahanın son üçte birindeki toplu oyunların [sol, orta, sağ] yüzdesi. Konum verisi az ise null */
export function hucum(pl,ids){const s=ids.map(()=>[0,0,0]);for(const p of pl||[]){const i=ids.indexOf(p.tk);if(i<0||!(p.x>=66)||!(p.y>0)||!/^(Pass|Cross|Take On|Ball touch|Shot|Goal(?! Kick))/.test(p.tur))continue;s[i][p.y>200/3?0:p.y<100/3?2:1]++}
 return s.every(a=>a[0]+a[1]+a[2]>=20)?s.map(a=>{const t=a[0]+a[1]+a[2],l=Math.round(a[0]/t*100),r=Math.round(a[2]/t*100);return[l,100-l-r,r]}):null}

/* yaklaşan maçta eksik oyuncu: FotMob'un türü ve dönüş sözü Türkçeye. Tanınmayan dönüş sözü yazılmaz */
const AY={January:'Ocak',February:'Şubat',March:'Mart',April:'Nisan',May:'Mayıs',June:'Haziran',July:'Temmuz',August:'Ağustos',September:'Eylül',October:'Ekim',November:'Kasım',December:'Aralık'}
export function eksikNe(tur,donus){const t={injury:'Sakat',suspension:'Cezalı'}[tur]||'Kadroda yok',a=/^(Early|Mid|Late) (\w+) (\d+)$/.exec(donus||''),h=/^About (\d+(?:-\d+)?) (day|week|month)s?$/.exec(donus||''),d={Doubtful:'oynaması şüpheli','Back in training':'antrenmanlara döndü',Unknown:'dönüşü belli değil','Out for season':'sezonu kapattı'}[donus]
 return[t,d||(a&&AY[a[2]]?`dönüş: ${AY[a[2]]} ${{Early:'başı',Mid:'ortası',Late:'sonu'}[a[1]]} ${a[3]}`:h?`dönüş: yaklaşık ${h[1]} ${{day:'gün',week:'hafta',month:'ay'}[h[2]]}`:'')].filter(Boolean).join(', ')}
