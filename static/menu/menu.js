/* 점심·저녁 메뉴 추천 — 고르면 바로 3개 추천, 메뉴를 누르면 장보기·특가·나가서 */
(function () {
  var MN = window.MN || [], F = window.MNF || {}, PRE = null, $ = function (id) { return document.getElementById(id) };
  if (!MN.length || !$('cards')) return;
  var st = { meal: F.meal || 'dinner', who: +(F.who || 2), how: F.how || 'home' }, seen = (F.first || []).slice(), cur = (F.first || [])[0], tab = F.tab || 'home';
  var won = function (n) { return Number(n).toLocaleString('ko-KR') + '원' };
  var img = function (e) { return '/menu/img/' + Array.from(e).map(function (c) { return c.codePointAt(0).toString(16) }).join('-') + '.webp' };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] }) };
  var BY = {}; MN.forEach(function (m) { BY[m.id] = m });
  var seed = 0; function rnd() { seed = (seed * 9301 + 49297) % 233280; return seed / 233280 }
  function score(m) {
    var s = 0;
    s += m.meal.indexOf(st.meal) >= 0 ? 6 : -20; if (m.meal.length === 1) s += 3;
    s += m.who.indexOf(st.who) >= 0 ? 3 : -2;
    s += m.how.indexOf(st.how) >= 0 ? 5 : -8;
    if (window.MNS && m.w.indexOf(window.MNS) >= 0) s += 2;
    if (seen.indexOf(m.id) >= 0) s -= 10;
    return s + rnd() * 2.5;
  }
  function badge(t, c) { return '<span class="seed-badge__root seed-badge__root--size_medium seed-badge__root--tone_neutral-variant_weak ' + (c || '') + '"><span class="seed-badge__label">' + t + '</span></span>' }
  function card(m, on) {
    var b = '';
    if (m.t) b += badge(m.t + '분');
    if (m.c) b += ' ' + badge(m.sv + ' 재료 ' + (m.cf ? '' : '약 ') + won(m.c));
    if (m.g) b += ' ' + badge('착한가격 ' + won(m.g) + '~', 'bdg-b');
    return '<button class="mc' + (on ? ' on' : '') + '" data-id="' + m.id + '"><img src="' + img(m.e) + '" alt="" width="72" height="72"><span><b>' + esc(m.n) + '</b><span class="why">' + esc(m.why) + '</span>' + b + '</span></button>';
  }
  var ML = { lunch: '점심', dinner: '저녁' }, WL = { 1: '혼자', 2: '둘이', 4: '가족' }, HL = { home: '집밥', quick: '간단히', deli: '배달·포장', out: '나가서' };
  function rec() {
    seed = (Date.now() / 1000 | 0) % 233280;
    var L = MN.slice().map(function (m) { return [score(m), m] }).sort(function (a, b) { return b[0] - a[0] }).slice(0, 3).map(function (x) { return x[1] });
    L.forEach(function (m) { seen.push(m.id) });
    $('res-t').textContent = ML[st.meal] + ', ' + WL[st.who] + ' ' + HL[st.how] + ' 추천';
    $('cards').innerHTML = L.map(function (m, i) { return card(m, i === 0) }).join('');
    tab = { deli: 'deli', out: 'out' }[st.how] || 'home';
    show(L[0].id);
  }
  function show(id) {
    cur = id;
    document.querySelectorAll('.mc').forEach(function (c) { c.classList.toggle('on', c.dataset.id === id) });
    var m = BY[id];
    if (tab === 'home' && !m.ni && !m.c && !m.t) tab = 'deli';
    draw();
  }
  function draw() {
    var m = BY[cur];
    if (PRE && PRE[cur]) $('detail').innerHTML = PRE[cur][tab];
    bar(m);
  }
  function bar(m) {
    var a = $('bar'), b1 = $('bs1'), b2 = $('bs2'), w = $('barw');
    if (tab === 'home' && m.fl) { b1.textContent = m.c ? m.n + ' 재료 ' + m.ni + '개' : m.n + ' 재료'; b2.textContent = m.c ? won(m.c) : '가격 보기'; a.href = m.fl; a.innerHTML = '쿠팡에서 보기<span class="adt">광고</span>'; a.target = '_blank'; w.hidden = false }
    else if (tab === 'deli' && (m.tl || m.kl)) { b1.textContent = m.tl ? '토스 선착순 특가' : m.n + ' 밀키트'; b2.textContent = m.kp && !m.tl ? won(m.kp) : '오늘'; a.href = m.tl || m.kl; a.innerHTML = (m.tl ? '토스에서 보기' : '쿠팡에서 보기') + '<span class="adt">광고</span>'; a.target = '_blank'; w.hidden = false }
    else if (tab === 'out' && m.gu) { b1.textContent = '착한가격업소 ' + m.n; b2.textContent = won(m.g) + '~'; a.href = m.gu; a.textContent = '우리 동네 보기'; a.removeAttribute('target'); w.hidden = false }
    else w.hidden = true;
  }
  document.querySelectorAll('[data-k]').forEach(function (g) {
    g.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var bs = [].slice.call(g.querySelectorAll('button'));
      bs.forEach(function (x) { x.toggleAttribute('data-checked', x === b) });
      if (g.classList.contains('seed-segmented-control__root')) g.style.setProperty('--segment-index', bs.indexOf(b));
      var k = g.dataset.k, v = b.dataset.v; st[k] = k === 'who' ? +v : v;
      if (k === 'meal') $('h1').textContent = '오늘 ' + ML[v] + ' 뭐 먹지?';
      seen = []; rec();
    });
  });
  $('cards').addEventListener('click', function (e) { var c = e.target.closest('.mc'); if (!c) return; e.preventDefault(); tab = { deli: 'deli', out: 'out' }[st.how] || 'home'; show(c.dataset.id); $('detail').scrollIntoView({ behavior: 'smooth' }) });
  $('detail').addEventListener('click', function (e) {
    var b = e.target.closest('#tabs button'); if (!b) return; tab = b.dataset.t; draw();
  });
  $('again').addEventListener('click', function () { rec() });
  fetch('/menu/pre.json?d=' + (window.MND || '')).then(function (r) { return r.json() }).then(function (j) { PRE = j }).catch(function () {});
  bar(BY[cur]);
  var bw = $('barw');
  if (window.IntersectionObserver) new IntersectionObserver(function (es) { bw.classList.toggle('show', !es[0].isIntersecting) }, { rootMargin: '-140px 0px 0px 0px' }).observe($('ask'));
  // 서버에서 그린 첫 칸의 탭도 바로 동작하게 (pre.json 오기 전)
  $('detail').addEventListener('click', function (e) { if (!PRE && e.target.closest('#tabs button')) fetch('/menu/pre.json?d=' + (window.MND || '')).then(function (r) { return r.json() }).then(function (j) { PRE = j; draw() }) }, true);
})();
