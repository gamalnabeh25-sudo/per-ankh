
const Q=new URLSearchParams(location.search), SLUG=Q.get('m')||'karnak';
const lb=document.getElementById('lb'),im=document.getElementById('lbimg'),ct=document.getElementById('ct'),rec=document.getElementById('rec');
let D={items:[]},i=0;
function esc(s){return (s||'').replace(/[<>&]/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;'}[c]))}
function show(k){i=(k+D.items.length)%D.items.length;const it=D.items[i];
 im.src=it.file;im.alt=it.desc_ar||'';ct.textContent=(i+1)+' / '+D.items.length;
 let h='<h3>'+esc(it.desc_ar||D.ar)+'</h3>';
 if(it.desc_ar)h+='<div><a href="'+esc(it.desc_src)+'" target="_blank" rel="noopener">مصدر الوصف</a></div>';
 h+='<div><span class="k">المؤلف:</span> '+esc(it.artist||'غير مذكور')+'</div>';
 h+='<div><span class="k">الرخصة:</span> '+esc(it.lic)+' · <a href="'+esc(it.source)+'" target="_blank" rel="noopener">صفحة الملف</a></div>';
 rec.innerHTML=h;}
function open(k){show(k);lb.classList.add('on');document.body.style.overflow='hidden'}
function close(){lb.classList.remove('on');document.body.style.overflow=''}
document.getElementById('x').onclick=close;
document.getElementById('pv').onclick=e=>{e.stopPropagation();show(i-1)};
document.getElementById('nx').onclick=e=>{e.stopPropagation();show(i+1)};
document.getElementById('info').onclick=e=>{e.stopPropagation();rec.classList.toggle('on')};
lb.addEventListener('click',e=>{if(e.target===lb)close()});
addEventListener('keydown',e=>{if(!lb.classList.contains('on'))return;
 if(e.key==='Escape')close();if(e.key==='ArrowLeft')show(i+1);if(e.key==='ArrowRight')show(i-1)});
let sx=null;lb.addEventListener('touchstart',e=>{sx=e.touches[0].clientX},{passive:true});
lb.addEventListener('touchend',e=>{if(sx===null)return;const dx=e.changedTouches[0].clientX-sx;sx=null;
 if(Math.abs(dx)>45){dx>0?show(i-1):show(i+1)}},{passive:true});
fetch('assets/gallery/'+SLUG+'.json').then(r=>r.json()).then(d=>{D=d;
 document.title=d.ar+' — معرض الصور | بر عنخ';
 document.getElementById('ttl').textContent=d.ar;
 document.getElementById('cnt').textContent=d.items.length+' صورة';
 const g=document.getElementById('grid');
 g.innerHTML=d.items.map((it,k)=>'<button class="cell" data-k="'+k+'" aria-label="صورة '+(k+1)+' من '+d.items.length+'" style="aspect-ratio:'+it.w+'/'+it.h+'"><img src="'+it.thumb+'" width="'+it.w+'" height="'+it.h+'" loading="'+(k<6?'eager':'lazy')+'" decoding="async" alt=""></button>').join('');
 document.getElementById('srcs').innerHTML=d.items.map(it=>'<li><b>'+esc(it.title.replace(/^File:/,''))+'</b> — '+esc(it.artist||'غير مذكور')+' — '+esc(it.lic)+' — <a href="'+esc(it.source)+'" target="_blank" rel="noopener">صفحة الملف</a></li>').join('');
 const tb=d.items.reduce((a,b)=>a+b.kb_thumb,0),fb=d.items.reduce((a,b)=>a+b.kb,0);
 document.getElementById('wt').textContent='الوزن: '+fb+' كيلوبايت للصور الكاملة، '+tb+' كيلوبايت للمصغرات.';
 g.querySelectorAll('.cell').forEach(c=>c.addEventListener('click',()=>open(+c.dataset.k)));
 const h=location.hash.match(/i=(\d+)/)||(Q.get('i')?[0,Q.get('i')]:null);if(h){open(+h[1]-1);if(/rec=1/.test(location.hash)||Q.get('rec')==='1')rec.classList.add('on');}
}).catch(()=>{document.getElementById('ttl').textContent='لم يتم تحميل المعرض';});
