// Sohbet rozetleri: yayin.html ve Canlı Yayın Overlay/sohbet.html birlikte kullanır.
{
// Platformun resim göndermediği rozetler
const CIZ={
 kick:{mod:'<rect width="16" height="16" rx="2" fill="#1c9ff0"/><path d="M8.6 2.6l4.8 4.8-1.6 1.6-1.2-1.2-5.4 5.4-2-2 5.4-5.4L7 4.2z" fill="#06263d"/>',
  sahip:'<rect x="5" y="1" width="6" height="9" rx="3" fill="#d646e8"/><path d="M3 7v1a5 5 0 0010 0V7M8 13v2M5 15h6" fill="none" stroke="#d646e8" stroke-width="1.6"/>',
  onay:'<path d="M8 0l2 1.6 2.6-.2.6 2.5L15.4 5.4 14.5 8l.9 2.6-2.2 1.5-.6 2.5-2.6-.2L8 16l-2-1.6-2.6.2-.6-2.500L.6 10.6 1.5 8 .6 5.400l2.2-1.5.6-2.5 2.6.2z" fill="#1fd64a"/><path d="M4.7 8.200l2.3 2.3 4.3-4.6" fill="none" stroke="#06230d" stroke-width="1.9"/>',
  vip:'<path d="M3 2h10l3 4-8 9-8-9z" fill="#ff9a1f"/><path d="M5 6h6l-3 5z" fill="#5a2b00"/>',
  og:'<rect width="16" height="16" rx="2" fill="#19d3c5"/><text x="8" y="11.5" text-anchor="middle" font-size="9" font-weight="800" fill="#04302c">OG</text>'},
 youtube:{mod:'<path d="M15 4.500a4.3 4.3 0 01-5.7 4L4 14a1.5 1.5 0 01-2-2l5.5-5.300A4.3 4.3 0 0111.5 1L9.5 3.500l.5 2.5 2.5.5z" fill="#7b9bff"/>',
  onay:'<circle cx="8" cy="8" r="7.5" fill="#aab0bd"/><path d="M4.7 8.200l2.3 2.3 4.3-4.6" fill="none" stroke="#1d1f26" stroke-width="1.9"/>',sahip:''}}
const ORTAK={uye:'<path d="M8 .8l2.2 4.7 5.1.6-3.8 3.5 1 5.100L8 12.200l-4.5 2.5 1-5.100L.7 6.100l5.1-.6z" fill="#53fc18"/>',hediye:'<path d="M1 5h14v3H1zM2 9h5v6H2zM9 9h5v6H9zM7 5h2v10H7z" fill="#ff5fa8"/><path d="M8 5C3 5 4 0 8 4c4-4 5 1 0 1z" fill="#ff5fa8"/>'}
const AD={mod:'Moderatör',sahip:'Yayıncı',onay:'Onaylı',vip:'VIP',og:'OG',uye:'Üye',hediye:'Abonelik hediye etti'}
function rozet(x,p){const y=x.y||AD[x.ad]||''
 if(/^https:\/\//.test(x.r))return Object.assign(new Image,{className:'r',alt:y,title:y,referrerPolicy:'no-referrer',src:x.r})
 const c=CIZ[p]?.[x.ad]??ORTAK[x.ad];if(!c)return ''
 const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('class','r');s.setAttribute('viewBox','0 0 16 16');s.setAttribute('role','img');s.setAttribute('aria-label',y);s.innerHTML='<title></title>'+c;s.firstChild.textContent=y;return s}
window.rozet=rozet}
