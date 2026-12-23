/* Acto 6: La investigacion. Tablero de detective: papeles vuelan y se apilan, sellos golpean, hilos rojos se dibujan. */
window.Santuario.register(6, function (ctx) {
  var gsap = ctx.gsap, ST = ctx.ScrollTrigger, sec = ctx.section;
  var loop = ctx.loop || function (t) { return t; }; // bucles infinitos: el motor los pausa fuera de vista
  if (ctx.reduced || !gsap || !ST) return;
  var NS = 'http://www.w3.org/2000/svg';
  var q = function (s, r) { return Array.prototype.slice.call((r || sec).querySelectorAll(s)); };
  var table = sec.querySelector('[data-a6-table]');

  /* Texto por palabras (por caracter en chino) */
  function splitWords(el) {
    var out = [];
    q('[data-lang]', el).forEach(function (sp) {
      var txt = sp.textContent;
      var zh = sp.getAttribute('data-lang') === 'zh';
      var parts = zh ? txt.split('') : txt.split(/\s+/).filter(Boolean);
      /* el lector de pantalla lee el texto completo; las palabras animadas quedan ocultas para el */
      sp.textContent = '';
      var sr = document.createElement('span');
      sr.className = 'sr-only'; sr.textContent = txt;
      var vis = document.createElement('span');
      vis.setAttribute('aria-hidden', 'true');
      sp.appendChild(sr); sp.appendChild(vis);
      parts.forEach(function (p, i) {
        var w = document.createElement('span');
        w.className = 'a6-w'; w.textContent = p;
        vis.appendChild(w);
        if (!zh && i < parts.length - 1) vis.appendChild(document.createTextNode(' '));
        out.push(w);
      });
    });
    return out;
  }
  function wordsIn(sel, vars, st) {
    var el = sec.querySelector(sel); if (!el) return;
    var ws = splitWords(el);
    gsap.fromTo(ws, { opacity: 0, y: 26, rotation: function () { return gsap.utils.random(-6, 6); } },
      Object.assign({ opacity: 1, y: 0, rotation: 0, ease: 'power3.out', stagger: 0.04 }, vars,
        { scrollTrigger: st(el) }));
  }
  wordsIn('.a6-title', { duration: 0.9 }, function (el) { return { trigger: el, start: 'top 85%', once: true }; });
  wordsIn('.a6-lede', { duration: 0.7, stagger: 0.025 }, function (el) { return { trigger: el, start: 'top 88%', once: true }; });
  wordsIn('.a6-credo p', { duration: 1, stagger: 0.12 }, function (el) { return { trigger: el, start: 'top 85%', once: true }; });

  q('[data-a6-block]').forEach(function (el) {
    var ws = splitWords(el);
    gsap.fromTo(ws, { opacity: 0, y: 22 }, { opacity: 1, y: 0, duration: 0.8, stagger: 0.09, ease: 'power3.out',
      scrollTrigger: { trigger: el, start: 'top 88%', once: true } });
  });

  /* Mapa: escena fija a pantalla completa, secuencia por etapas */
  var scene = sec.querySelector('[data-a6-map]');
  if (scene) {
    scene.classList.add('a6-live');
    var byS = function (sel, s) { return q(sel + '[data-a6-s="' + s + '"]', scene); };
    var allNodes = q('[data-a6-node]', scene), allDraw = q('[data-a6-route], [data-a6-reveal]', scene);
    gsap.set(allNodes, { opacity: 0, transformOrigin: '50% 50%' });
    gsap.set(allDraw, { strokeDasharray: 100, strokeDashoffset: 100 });
    var beats = q('[data-a6-beat]', scene);
    gsap.set(beats, { opacity: 0, y: 10 });
    loop(gsap.to(q('.a6-halo--pulse', scene), { attr: { r: 40 }, opacity: 0.05, duration: 1.4, repeat: -1, ease: 'sine.out' }));
    loop(gsap.to(q('.a6-halo--blink', scene), { opacity: 0.08, duration: 1.2, repeat: -1, yoyo: true, ease: 'sine.inOut' }));
    loop(gsap.to(q('.a6-node--q .a6-dot-n', scene), { opacity: 0.35, duration: 1.2, repeat: -1, yoyo: true, ease: 'sine.inOut' }));
    var tl = gsap.timeline({ defaults: { ease: 'none' },
      scrollTrigger: { trigger: scene, start: 'top top', end: '+=280%', pin: true, scrub: 0.8, anticipatePin: 1 } });
    for (var s = 1; s <= 7; s++) {
      var t = (s - 1) * 1.2;
      if (s > 1) tl.to(beats[s - 2], { opacity: 0, y: -10, duration: 0.25 }, t - 0.05);
      tl.to(byS('[data-a6-node]', s), { opacity: 1, scale: 1, duration: 0.35, stagger: 0.1 }, t);
      var dr = byS('[data-a6-route]', s).concat(byS('[data-a6-reveal]', s));
      if (dr.length) tl.to(dr, { strokeDashoffset: 0, duration: 0.7, stagger: 0.15 }, t + 0.3);
      tl.to(beats[s - 1], { opacity: 1, y: 0, duration: 0.3 }, t + 0.1);
    }
    tl.to({}, { duration: 0.6 });
  }

  /* Papeles: salen de una pila sobre la mesa y vuelan a su lugar */
  var cards = q('[data-a6-case]');
  var pile = function (card) {
    var tr = table.getBoundingClientRect(), r = card.getBoundingClientRect();
    return { x: tr.left + tr.width / 2 - (r.left + r.width / 2), y: tr.top - 60 - r.top };
  };
  cards.forEach(function (card, i) {
    var paper = card.querySelector('.a6-paper');
    var pin = document.createElement('i'); pin.className = 'a6-pin'; pin.setAttribute('aria-hidden', 'true');
    card.appendChild(pin);
    var restRot = i % 2 ? 0.5 : -0.6;
    gsap.fromTo(paper,
      { x: function () { return pile(card).x; }, y: function () { return pile(card).y; },
        rotation: gsap.utils.random(-30, 30), opacity: 0, scale: 0.7 },
      { x: 0, y: 0, rotation: restRot, opacity: 1, scale: 1, ease: 'back.out(1.1)',
        scrollTrigger: { trigger: card, start: 'top 98%', end: 'top 55%', scrub: 0.7, invalidateOnRefresh: true } });
    gsap.fromTo(pin, { scale: 0 }, { scale: 1, ease: 'back.out(3)',
      scrollTrigger: { trigger: card, start: 'top 60%', end: 'top 52%', scrub: true } });
    loop(gsap.to(pin, { scale: 1.18, duration: 1.4 + (i % 3) * 0.3, repeat: -1, yoyo: true, ease: 'sine.inOut' }));

    /* Sello: golpe, shake, destello dorado y chispas */
    var stamp = card.querySelector('[data-a6-stamp]');
    var confirmed = stamp.classList.contains('a6-stamp--confirmed');
    gsap.set(stamp, { opacity: 0, scale: 3.2, rotation: confirmed ? -28 : 20 });
    ST.create({
      trigger: card, start: 'top 55%', once: true,
      onEnter: function () {
        var tl = gsap.timeline();
        tl.to(stamp, { opacity: confirmed ? 1 : 0.6, scale: 1, rotation: confirmed ? -12 : 8, duration: 0.2, ease: 'power4.in' })
          .add(function () { burst(paper, confirmed); })
          .to(card, { x: 5, y: 3, rotation: 0.8, duration: 0.04 })
          .to(card, { x: -5, y: -3, rotation: -0.8, duration: 0.04 })
          .to(card, { x: 3, y: 2, duration: 0.04 })
          .to(card, { x: -2, y: -1, duration: 0.04 })
          .to(card, { x: 0, y: 0, rotation: 0, duration: 0.12, ease: 'power2.out' });
        if (confirmed) loop(gsap.to(stamp, { scale: 1.06, duration: 1.6, repeat: -1, yoyo: true, ease: 'sine.inOut', delay: 0.6 }));
        else loop(gsap.to(stamp, { rotation: 5, duration: 2.4, repeat: -1, yoyo: true, ease: 'sine.inOut', delay: 0.6 }));
      }
    });
  });

  function burst(paper, confirmed) {
    var f = document.createElement('div'); f.className = 'a6-flash'; f.setAttribute('aria-hidden', 'true');
    paper.appendChild(f);
    gsap.fromTo(f, { opacity: confirmed ? 0.95 : 0.35, scale: 0.2 },
      { opacity: 0, scale: confirmed ? 1.5 : 1, duration: 0.7, ease: 'power2.out', onComplete: function () { f.remove(); } });
    if (!confirmed) return;
    var cx = paper.clientWidth - 12 - 14, cy = 12 + 14;
    for (var k = 0; k < 10; k++) {
      var s = document.createElement('i'); s.className = 'a6-spark'; s.setAttribute('aria-hidden', 'true');
      s.style.left = cx + 'px'; s.style.top = cy + 'px'; paper.appendChild(s);
      var a = (k / 10) * Math.PI * 2 + gsap.utils.random(-0.2, 0.2), d = gsap.utils.random(50, 100);
      gsap.to(s, { x: Math.cos(a) * d, y: Math.sin(a) * d, opacity: 0, scale: 0.2, duration: 0.8, ease: 'power2.out',
        onComplete: (function (n) { return function () { n.remove(); }; })(s) });
    }
  }

  /* Hilos rojos entre pistas, dibujados con el scroll */
  var links = [
    ['a6-c-aldea', 'a6-c-distrito', 0], ['a6-c-distrito', 'a6-c-altar', 0], ['a6-c-aldea', 'a6-c-altar', 1],
    ['a6-c-barco', 'a6-c-anio', 0], ['a6-c-llegada', 'a6-c-barco', 1],
    ['a6-c-parentesco', 'a6-c-poema', 0], ['a6-c-poema', 'a6-c-manuel', 0], ['a6-c-parentesco', 'a6-c-manuel', 1],
    ['a6-c-centro', 'a6-c-tarjeta', 1], ['a6-c-tarjeta', 'a6-c-barco', 0], ['a6-c-aldeaarturo', 'a6-c-nombres', 0],
    ['a6-c-aldeaarturo', 'a6-c-aldea', 1], ['a6-c-centro', 'a6-c-quienes', 1],
    ['a6-c-yujing', 'a6-c-salon', 0], ['a6-c-yujing', 'a6-c-rama', 1], ['a6-c-rama', 'a6-c-parentesco', 0], ['a6-c-cuatro', 'a6-c-region', 0],
    ['a6-c-otronombre', 'a6-c-barco', 1], ['a6-c-lapaz', 'a6-c-llegada', 0]
  ];
  var svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('class', 'a6-threads'); svg.setAttribute('aria-hidden', 'true');
  table.insertBefore(svg, table.firstChild);
  var threadST = [];

  function pinPos(id) {
    var el = document.getElementById(id);
    return { x: el.offsetLeft + el.offsetWidth / 2, y: el.offsetTop, el: el };
  }
  function buildThreads() {
    threadST.forEach(function (t) { t.kill(); }); threadST = [];
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var narrow = table.clientWidth < 720;
    links.forEach(function (l, i) {
      var a = pinPos(l[0]), b = pinPos(l[1]);
      var mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      var sag = 40 + Math.abs(b.y - a.y) * 0.08;
      var bow = narrow ? (i % 2 ? 1 : -1) * Math.min(table.clientWidth / 2 - 4, 30 + Math.abs(b.y - a.y) * 0.12) : 0;
      var p = document.createElementNS(NS, 'path');
      p.setAttribute('d', 'M' + a.x + ',' + a.y + ' Q' + (mx + bow) + ',' + (my + sag) + ' ' + b.x + ',' + b.y);
      p.setAttribute('class', 'a6-thread' + (l[2] ? ' a6-thread--gold' : ''));
      svg.appendChild(p);
      var len = p.getTotalLength();
      gsap.set(p, { strokeDasharray: len, strokeDashoffset: len });
      var later = a.y > b.y ? a.el : b.el;
      threadST.push(gsap.to(p, { strokeDashoffset: 0, ease: 'none',
        scrollTrigger: { trigger: later, start: 'top 62%', end: 'top 22%', scrub: 0.6 } }).scrollTrigger);
    });
  }
  buildThreads();
  var tmr;
  window.addEventListener('resize', function () { clearTimeout(tmr); tmr = setTimeout(function () { buildThreads(); ST.refresh(); }, 250); });


});
