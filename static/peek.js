// 상품 목록 두 번 누르기: 한 번 누르면 크게 펼쳐 보여 주고(사진·이름·가격), 한 번 더 누르면 판매처로 가요.
(function () {
  function close(except) {
    document.querySelectorAll('a.dt.pk').forEach(function (a) { if (a !== except) { a.classList.remove('pk'); var v = a.querySelector('.pkv'); if (v) v.remove(); } });
  }
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey) return;
    var a = e.target.closest && e.target.closest('.pp-list a.dt, .dl-grid a.dt');
    if (!a || !a.href) return;
    if (a.classList.contains('pk')) return;            // 두 번째: 그대로 판매처로
    e.preventDefault();
    close(a);
    var im = a.querySelector('.sq img'), nm = a.querySelector('.nm'), pr = a.querySelector('.pr');
    var host = /toss/.test(a.href) ? '토스쇼핑' : /coupang/.test(a.href) ? '쿠팡' : /amazon|amzn/.test(a.href) ? '아마존' : /ali/.test(a.href) ? '알리' : '판매처';
    var v = document.createElement('span'); v.className = 'pkv';
    v.innerHTML = (im ? '<span class="pki"><img alt="" referrerpolicy="no-referrer"></span>' : '') +
      '<span class="pkt"><b></b><span class="pkp"></span><span class="pkb">' + host + '에서 보기 ›</span><small>한 번 더 누르면 ' + host + '로 이동해요</small></span>';
    if (im) v.querySelector('img').src = im.currentSrc || im.src;
    v.querySelector('b').textContent = nm ? nm.textContent : '';
    v.querySelector('.pkp').textContent = pr ? pr.textContent.replace(/\s+/g, ' ').trim() : '';
    a.appendChild(v); a.classList.add('pk');
  }, true);
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
})();
