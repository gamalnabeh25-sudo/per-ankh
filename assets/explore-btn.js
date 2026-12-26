/* يزرع زر HTML حقيقي تحت الغلاف وأول بانر، ويوصّل لأول قسم بعده.
   لو مفيش قسم بعده، مفيش زر — زر مبيوصّلش مكان أسوأ من مفيش زر. */
(function(){
  var LABEL='استكشف التفاصيل';
  function hostOf(img){
    return img.closest('.pa-cover, .hero-img, .pa-bnr-wrap, figure, .banner-wrap') || img.parentElement;
  }
  function targetFor(img){
    var secs=document.querySelectorAll('section[id], details[id]');
    for(var i=0;i<secs.length;i++){
      if(img.compareDocumentPosition(secs[i]) & Node.DOCUMENT_POSITION_FOLLOWING) return secs[i];
    }
    return null;
  }
  function attach(img){
    var host=hostOf(img); if(!host) return;
    if(host.querySelector('.explore-btn')) return;
    var t=targetFor(img); if(!t) return;
    if(getComputedStyle(host).position==='static') host.style.position='relative';
    var b=document.createElement('button');
    b.type='button'; b.className='explore-btn'; b.textContent=LABEL;
    var h2=t.querySelector('h2,h3,.pa-sec-t');
    b.setAttribute('aria-label', LABEL + (h2 ? ' — ' + h2.textContent.trim() : ''));
    b.addEventListener('click',function(){
      if(!t.hasAttribute('tabindex')) t.setAttribute('tabindex','-1');
      t.scrollIntoView({behavior:'smooth',block:'start'});
      t.focus({preventScroll:true});
    });
    host.appendChild(b);
  }
  function run(){
    var cover=document.querySelector('.pa-cover img, .hero-img img'); if(cover) attach(cover);
    var bnr=document.querySelector('img.bnr'); if(bnr) attach(bnr);
  }
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',run); else run();
})();
