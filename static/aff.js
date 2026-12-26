/* 공기청정기 5년 총비용 계산기 */
(function () {
  var out = document.getElementById('cc-out');
  if (!out) return;
  function n(id) { var v = parseFloat((document.getElementById(id) || {}).value); return isFinite(v) && v > 0 ? v : 0; }
  function won(x) { return Math.round(x).toLocaleString('ko-KR') + '원'; }
  function calc(k, years, hours, rate) {
    var price = n(k + '-price'), fp = n(k + '-fp'), cyc = n(k + '-cyc') || 12, w = n(k + '-w');
    var months = years * 12;
    var swaps = Math.max(0, Math.ceil(months / cyc) - 1); // 첫 필터는 제품에 들어 있음
    var filter = swaps * fp;
    var kwh = w / 1000 * hours * 365 * years;
    var power = kwh * rate;
    return { price: price, swaps: swaps, filter: filter, kwh: kwh, power: power, total: price + filter + power };
  }
  function run() {
    var years = n('c-y') || 5, hours = n('c-h'), rate = n('c-r');
    var A = calc('a', years, hours, rate), B = calc('b', years, hours, rate);
    var row = function (label, a, b) { return '<tr><th scope="row">' + label + '</th><td>' + a + '</td><td>' + b + '</td></tr>'; };
    var diff = Math.abs(A.total - B.total);
    var win = A.total === B.total ? '두 제품의 총비용이 같아요.' :
      '<b>' + (A.total < B.total ? '제품 A' : '제품 B') + '</b>가 ' + years + '년 동안 <b>' + won(diff) + '</b> 덜 들어요.';
    var cheap = (A.price < B.price && A.total > B.total) ? ' 구매가는 A가 저렴하지만 오래 쓰면 B가 이득이에요.' :
                (B.price < A.price && B.total > A.total) ? ' 구매가는 B가 저렴하지만 오래 쓰면 A가 이득이에요.' : '';
    out.innerHTML = '<p class="cc-win">' + win + cheap + '</p>' +
      '<div class="tbl"><table><thead><tr><th scope="col">' + years + '년 기준</th><th scope="col">제품 A</th><th scope="col">제품 B</th></tr></thead><tbody>' +
      row('구매가', won(A.price), won(B.price)) +
      row('필터값', won(A.filter) + '<br><small>' + A.swaps + '번 교체</small>', won(B.filter) + '<br><small>' + B.swaps + '번 교체</small>') +
      row('전기료', won(A.power) + '<br><small>' + Math.round(A.kwh) + 'kWh</small>', won(B.power) + '<br><small>' + Math.round(B.kwh) + 'kWh</small>') +
      row('<b>총비용</b>', '<b>' + won(A.total) + '</b>', '<b>' + won(B.total) + '</b>') +
      row('1년 평균', won(A.total / years), won(B.total / years)) +
      '</tbody></table></div>';
  }
  document.querySelectorAll('.cc input').forEach(function (el) { el.addEventListener('input', run); });
  run();
})();
