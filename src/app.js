(function(){
  /* ============================================================
     Quizzes (unchanged behaviour)
     ============================================================ */
  var TOTAL = document.querySelectorAll('.q').length;

  function updateTotal(){
    var answered = 0, correct = 0;
    document.querySelectorAll('.q').forEach(function(q){
      if(q.dataset.done){ answered++; }
      if(q.dataset.ok){ correct++; }
    });
    var el = document.getElementById('total-score');
    if(el){ el.textContent = answered + ' answered, ' + correct + ' correct (' + TOTAL + ' questions).'; }
  }

  function updateQuiz(quiz){
    var qs = Array.prototype.slice.call(quiz.querySelectorAll('.q'));
    var done = qs.filter(function(q){ return q.dataset.done; }).length;
    var ok = qs.filter(function(q){ return q.dataset.ok; }).length;
    if(done === qs.length){
      var sc = quiz.querySelector('.qscore');
      sc.textContent = 'Score: ' + ok + ' of ' + qs.length + '.' + (ok === qs.length ? ' Well done.' : ' Look again at the pictures for the ones you missed.');
      sc.hidden = false;
      quiz.querySelector('.retry').hidden = false;
    }
  }

  function answer(q, btn){
    if(q.dataset.done){ return; }
    q.dataset.done = '1';
    var ok = btn.dataset.i === q.dataset.correct;
    if(ok){ q.dataset.ok = '1'; }
    q.querySelectorAll('.opt').forEach(function(b){
      b.disabled = true;
      if(b.dataset.i === q.dataset.correct){ b.classList.add('right'); }
    });
    if(!ok){ btn.classList.add('wrong'); }
    var fb = q.querySelector('.fb');
    fb.textContent = '';
    var head = document.createElement('b');
    head.textContent = ok ? 'Correct. ' : 'Not quite. ';
    fb.appendChild(head);
    fb.appendChild(document.createTextNode(fb.dataset.exp));
    fb.hidden = false;
    updateQuiz(q.closest('.quiz'));
    updateTotal();
  }

  function resetQuiz(quiz){
    quiz.querySelectorAll('.q').forEach(function(q){
      delete q.dataset.done; delete q.dataset.ok;
      q.querySelectorAll('.opt').forEach(function(b){ b.disabled = false; b.classList.remove('right', 'wrong'); });
      var fb = q.querySelector('.fb'); fb.hidden = true; fb.textContent = '';
    });
    quiz.querySelector('.qscore').hidden = true;
    quiz.querySelector('.retry').hidden = true;
  }

  document.querySelectorAll('.opt').forEach(function(btn){
    btn.addEventListener('click', function(){ answer(btn.closest('.q'), btn); });
  });
  document.querySelectorAll('.retry:not(#reset-all)').forEach(function(b){
    b.addEventListener('click', function(){ resetQuiz(b.closest('.quiz')); updateTotal(); });
  });
  var all = document.getElementById('reset-all');
  if(all){ all.addEventListener('click', function(){ document.querySelectorAll('.quiz').forEach(resetQuiz); updateTotal(); }); }
  updateTotal();

  /* ============================================================
     Picture zoom: click a picture to see it full size; click again or press Esc to close
     ============================================================ */
  var lb = document.createElement('div'); lb.id = 'lb'; lb.setAttribute('role', 'dialog'); lb.setAttribute('aria-label', 'Enlarged picture');
  var lbImg = document.createElement('img'); lb.appendChild(lbImg); document.body.appendChild(lb);
  function closeLb(){ lb.classList.remove('on'); lbImg.removeAttribute('src'); }
  document.querySelectorAll('figure img').forEach(function(img){
    img.addEventListener('click', function(){ lbImg.src = img.src; lbImg.alt = img.alt; lb.classList.add('on'); });
  });
  lb.addEventListener('click', closeLb);

  /* ============================================================
     Pages: one page at a time, driven by the address hash
     ============================================================ */
  var body = document.body;
  var pages = Array.prototype.slice.call(document.querySelectorAll('section.page'));
  var tocLinks = Array.prototype.slice.call(document.querySelectorAll('nav.toc a'));
  var routeLinks = Array.prototype.slice.call(document.querySelectorAll('.route a'));
  var prog = document.querySelector('.prog');
  var openBtn = document.querySelector('.open-toc');
  var scrim = document.createElement('div'); scrim.className = 'scrim'; scrim.hidden = true; body.appendChild(scrim);
  var current = null;

  function pageOf(el){
    while(el && !(el.matches && el.matches('section.page'))){ el = el.parentElement; }
    return el;
  }

  function setToc(open){
    body.classList.toggle('toc-open', open);
    scrim.hidden = !open;
    if(openBtn){ openBtn.setAttribute('aria-expanded', open ? 'true' : 'false'); }
  }

  function mark(links, id){
    links.forEach(function(a){
      if(a.getAttribute('href') === '#' + id){ a.setAttribute('aria-current', 'page'); }
      else { a.removeAttribute('aria-current'); }
    });
  }

  function drawProgress(){
    if(!prog){ return; }
    prog.textContent = '';
    if(!current){ return; }
    current.querySelectorAll('ol.steps>li').forEach(function(li){
      var i = document.createElement('i');
      if(li.classList.contains('done')){ i.className = 'done'; }
      prog.appendChild(i);
    });
  }

  function route(){
    var id = '';
    try { id = decodeURIComponent(location.hash.slice(1)); } catch(e) { id = location.hash.slice(1); }
    var target = id ? document.getElementById(id) : null;
    var page = (target && pageOf(target)) || pages[0];
    var changed = page !== current;
    current = page;
    pages.forEach(function(p){ p.classList.toggle('on', p === page); });
    mark(tocLinks, page.id);
    mark(routeLinks, page.id);
    drawProgress();
    setToc(false);
    if(target && target !== page){ (target.closest('.unit') || target).scrollIntoView(); }
    else if(changed || !id || target === page){ window.scrollTo(0, 0); }
  }

  body.classList.add('paged');
  window.addEventListener('hashchange', route);
  document.addEventListener('click', function(e){
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if(a && a.getAttribute('href') === location.hash){ e.preventDefault(); route(); }
  });
  if(openBtn){ openBtn.addEventListener('click', function(){ setToc(!body.classList.contains('toc-open')); }); }
  scrim.addEventListener('click', function(){ setToc(false); });
  window.addEventListener('resize', function(){ if(window.innerWidth >= 1100){ setToc(false); } });
  document.addEventListener('keydown', function(e){
    if(e.key !== 'Escape'){ return; }
    if(lb.classList.contains('on')){ closeLb(); } else { setToc(false); }
  });

  /* tick a step off: click or press Enter / Space on it. Resets when the page is reloaded. */
  document.querySelectorAll('ol.steps>li').forEach(function(li){
    li.tabIndex = 0;
    li.title = 'Click to tick off';
    function toggle(){ li.classList.toggle('done'); drawProgress(); }
    li.addEventListener('click', function(e){ if(!e.target.closest('a')){ toggle(); } });
    li.addEventListener('keydown', function(e){
      if(e.target === li && (e.key === 'Enter' || e.key === ' ')){ e.preventDefault(); toggle(); }
    });
  });

  route();
})();
