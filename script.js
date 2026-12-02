/* ==========================================================================
   Omdömen — ett i taget, bläddras i sidled.
   Bläddringen är CSS (scroll-snap), så karusellen fungerar även utan JS —
   svep på pekskärm, piltangenter när spåret har fokus. Prickar och pilar
   nedan är påbyggnad ovanpå det.
   ========================================================================== */
(function () {
  'use strict';

  var track = document.querySelector('.tstm__track');
  if (!track) return;

  var items = Array.prototype.slice.call(track.children);
  var arrows = Array.prototype.slice.call(document.querySelectorAll('.tstm__arrow'));
  if (!items.length) return;

  /* Prickarna stod förr i markupen och måste hållas i synk med antalet
     omdömen för hand. Nu byggs de här, så ett nytt omdöme räcker i sig.
     Etiketten sätts på sidans språk; något byte sker inte längre. */
  var DOT = { fi: 'Suositus ', sv: 'Omdöme ', en: 'Testimonial ' };
  var wrap = document.querySelector('.tstm__dots');
  var dots = [];
  if (wrap) {
    var lang = document.documentElement.lang || 'fi';
    for (var d0 = 0; d0 < items.length; d0++) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'tstm__dot';
      b.setAttribute('aria-current', d0 === 0 ? 'true' : 'false');
      b.setAttribute('aria-label', (DOT[lang] || DOT.fi) + (d0 + 1));
      wrap.appendChild(b);
      dots.push(b);
    }
  }

  function current() {
    var w = track.clientWidth || 1;
    return Math.max(0, Math.min(items.length - 1, Math.round(track.scrollLeft / w)));
  }

  // CSS-regeln scroll-behavior:auto under prefers-reduced-motion slås ut av
  // ett uttryckligt behavior:'smooth' här — så frågan måste ställas i JS med.
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');

  function go(i) {
    var n = Math.max(0, Math.min(items.length - 1, i));
    track.scrollTo({
      left: n * track.clientWidth,
      behavior: (calm && calm.matches) ? 'auto' : 'smooth'
    });
  }

  function sync() {
    var i = current();
    for (var n = 0; n < dots.length; n++) {
      dots[n].setAttribute('aria-current', n === i ? 'true' : 'false');
    }
  }

  track.addEventListener('scroll', sync, { passive: true });

  for (var d = 0; d < dots.length; d++) {
    (function (n) { dots[n].addEventListener('click', function () { go(n); }); })(d);
  }
  for (var a = 0; a < arrows.length; a++) {
    (function (btn) {
      btn.addEventListener('click', function () {
        go(current() + (parseInt(btn.getAttribute('data-dir'), 10) || 0));
      });
    })(arrows[a]);
  }

  var resizeTimer;
  window.addEventListener('resize', function () {
    var i = current();
    window.clearTimeout(resizeTimer);
    resizeTimer = window.setTimeout(function () {
      track.scrollLeft = i * track.clientWidth;
      sync();
    }, 150);
  });

  sync();
})();

/* ==========================================================================
   Markerar vilket avsnitt besökaren befinner sig i, i den klistrade raden.
   ========================================================================== */
(function () {
  'use strict';

  var bar = document.querySelector('.topbar');
  var links = Array.prototype.slice.call(document.querySelectorAll('.topbar__nav a[href^="#"]'));
  if (!bar || !links.length) return;

  var targets = [];
  for (var i = 0; i < links.length; i++) {
    var el = document.querySelector(links[i].getAttribute('href'));
    if (el) targets.push({ link: links[i], el: el });
  }
  if (!targets.length) return;

  function mark(active) {
    for (var i = 0; i < targets.length; i++) {
      if (targets[i].link === active) targets[i].link.setAttribute('aria-current', 'true');
      else targets[i].link.removeAttribute('aria-current');
    }
  }

  function spy() {
    // Läslinjen ligger strax under raden — avsnittet som passerat den vinner.
    var line = window.scrollY + bar.offsetHeight + 48;
    var active = null;

    for (var i = 0; i < targets.length; i++) {
      if (targets[i].el.offsetTop <= line) active = targets[i].link;
    }
    // Sista avsnittet är ofta för kort för att nå linjen — fånga sidans slut.
    if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) {
      active = targets[targets.length - 1].link;
    }
    mark(active);
  }

  window.addEventListener('scroll', spy, { passive: true });
  window.addEventListener('resize', spy);
  spy();
})();

/* ==========================================================================
   Radens verkliga höjd ut i CSS, för ankarhoppen.
   Höjden är inte en konstant: 45 px på desktop, 125 px vid 320 px där
   navigationen radbryts, och den ändras även av språkbytet när etiketterna
   blir längre. Förut stod 96 px hårdkodat och rubriken hamnade 29 px under
   raden på en liten telefon.
   ========================================================================== */
(function () {
  'use strict';

  var bar = document.querySelector('.topbar');
  if (!bar) return;

  var last = -1;
  function set() {
    var h = bar.offsetHeight;
    // Skriv bara när höjden faktiskt ändrats. Skriver man vid varje besked
    // invalideras hela dokumentets stil, webbläsaren läser det som en
    // ResizeObserver-loop och håller inne nästa besked — höjden blev då
    // kvar på ett gammalt värde efter ett snabbt storleksbyte.
    if (h === last) return;
    last = h;
    document.documentElement.style.setProperty('--bar-h', h + 'px');
  }
  set();

  // Båda behövs: observern fångar radbrytningen vid språkbyte, resize
  // fångar de fall där observerns besked uteblir.
  if (window.ResizeObserver) new window.ResizeObserver(set).observe(bar);
  window.addEventListener('resize', set);
  window.addEventListener('orientationchange', set);

  // Webbtypsnitten byter höjd på raden när de växlas in.
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(set);
})();

/* ==========================================================================
   Marquee-hastigheten räknas ut i stället för att skrivas in.
   Längden stod som en konstant i CSS och måste räknas om för hand varje gång
   listan ändrades — den hann glida två gånger innan detta. Spåret rymmer två
   identiska grupper och animationen flyttar det -50 %, alltså exakt en grupp.
   ========================================================================== */
(function () {
  'use strict';

  var SPEED = 30;                       // px/s
  var track = document.querySelector('.marquee__track');
  var group = track && track.firstElementChild;
  if (!group) return;

  function tune() {
    var w = group.getBoundingClientRect().width;
    if (w > 0) track.style.animationDuration = (w / SPEED).toFixed(1) + 's';
  }
  tune();

  if (document.fonts && document.fonts.ready) document.fonts.ready.then(tune);

  var timer;
  window.addEventListener('resize', function () {
    window.clearTimeout(timer);
    timer = window.setTimeout(tune, 200);
  });
})();

/* ==========================================================================
   Bokningsformuläret skickas utan att sidan lämnas.
   Formuläret har action och method kvar, så utan JavaScript postar
   webbläsaren det precis som förut och besökaren hamnar på Formsprees egen
   kvittenssida. Lyssnaren nedan tar över bara när JS finns: då sker samma
   post med fetch, och bekräftelsen visas här — först när Formspree har
   svarat att inskicket togs emot, aldrig på förhand.
   ========================================================================== */
(function () {
  'use strict';

  var form = document.querySelector('.book__form');
  if (!form || !window.fetch || !window.FormData) return;   // äldre webbläsare postar nativt

  var ok = document.querySelector('.book__ok');
  var fail = document.querySelector('.book__fail');
  var button = form.querySelector('[type="submit"]');
  if (!ok || !fail || !button) return;

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();

    ok.hidden = true;
    fail.hidden = true;
    form.setAttribute('aria-busy', 'true');
    button.disabled = true;

    fetch(form.action, {
      method: 'POST',
      body: new FormData(form),
      headers: { 'Accept': 'application/json' }
    }).then(function (response) {
      form.removeAttribute('aria-busy');
      if (!response.ok) throw new Error('rejected');
      // Fälten behövs inte längre, och det hindrar dubbelinskick.
      form.hidden = true;
      ok.hidden = false;
      ok.scrollIntoView({ block: 'nearest' });
    }).catch(function () {
      form.removeAttribute('aria-busy');
      button.disabled = false;
      fail.hidden = false;
      fail.scrollIntoView({ block: 'nearest' });
    });
  });
})();
