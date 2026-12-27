// 카테고리 오른쪽 칸 '오늘 특가': 그 카테고리 낱말에 맞는 상품 중 평소보다 80% 넘게 내린 것 (모자라면 50%, 30%)
(function () {
  var b = document.querySelector('.ppdeal'); if (!b) return;
  var kw = (b.dataset.kw || '').split('|').filter(Boolean);
  function e(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  fetch('/side-deals/').then(function (r) { return r.json(); }).then(function (j) {
    var A = (j.items || []).filter(function (x) { return x.u && x.p && x.d; });
    if (kw.length) A = A.filter(function (x) { return kw.some(function (k) { return (x.n + ' ' + (x.c || '')).indexOf(k) >= 0; }); });
    var B = A.filter(function (x) { return x.d >= 80; });
    if (B.length < 3) B = A.filter(function (x) { return x.d >= 50; });
    if (B.length < 3) B = A.filter(function (x) { return x.d >= 30; });
    B.sort(function (a, c) { return c.d - a.d; }); B = B.slice(0, 5);
    if (!B.length) return;
    b.querySelector('ol').innerHTML = B.map(function (x) {
      return '<li><a href="' + e(x.u) + '" target="_blank" rel="nofollow sponsored noopener">' + (x.i ? '<img src="' + e(x.i) + '" alt="" loading="lazy">' : '') +
        '<span><b>' + e(x.n) + '</b><em>-' + x.d + '% ' + x.p.toLocaleString('ko-KR') + '원</em><small>' + e(x.m) + '</small></span></a></li>';
    }).join('');
    b.hidden = false;
  }).catch(function () {});
})();
