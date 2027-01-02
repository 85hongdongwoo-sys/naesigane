/* 내시간에 참여 기능 — 핫딜 제보 게시판(뽐뿌·퀘이사존식) · 장터(뽐뿌장터·중고나라식) · 0원·공짜
   한 페이지 안에서 ?id= 글 보기, ?w=1 글쓰기. 데이터는 Supabase 공개 view + 함수(rpc). */
(function () {
  var N = window.NSG || {}, root = document.getElementById('bd');
  if (!root || !N.api) return;
  var KIND = root.getAttribute('data-kind');           // deal | market | free
  var Q = new URLSearchParams(location.search);
  var BASE = KIND === 'deal' ? '/핫딜/' : KIND === 'market' ? '/장터/' : location.pathname;
  var PID = root.getAttribute('data-id') || (decodeURIComponent(location.pathname).match(/\/글\/(\d+)\//) || [])[1] || Q.get('id');
  function purl(id) { return BASE + '글/' + id + '/'; }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function won(v) { return (+v || 0).toLocaleString('ko-KR') + '원'; }
  function when(s) {
    var d = new Date(s), n = new Date();
    if (d.toDateString() === n.toDateString()) return d.toTimeString().slice(0, 5);
    return (d.getMonth() + 1) + '/' + d.getDate();
  }
  function lvl(l) { var c = ['#8A8FB8', '#8A8FB8', '#4A4F7A', '#E0A000', '#13693F', '#6A5ACD', '#3B3FB6', '#3B3FB6', '#D9302C', '#D9302C', '#1B1F4B'][l] || '#8A8FB8'; return '<span class="bd-lv" style="background:' + c + '">' + l + '</span>'; }
  function hdr(tok) { return { apikey: N.key, Authorization: 'Bearer ' + (tok || N.key), 'Content-Type': 'application/json' }; }
  function get(path) {
    return N.auth.session().then(function (s) {
      return fetch(N.api + '/rest/v1/' + path, { headers: hdr(s && s.at) }).then(function (r) { return r.json(); });
    });
  }
  function rpc(fn, args) { return N.auth.call(fn, args || {}); }
  function link(q) { var u = new URLSearchParams(q); if (u.get('id')) return purl(u.get('id')); return BASE + (u.toString() ? '?' + u : ''); }
  function toast(t) { var d = document.createElement('div'); d.className = 'bd-toast'; d.textContent = t; document.body.appendChild(d); setTimeout(function () { d.remove(); }, 2600); }
  function need(why) { return N.auth.need(why); }

  // ── 공통: 오른쪽 칸 (로그인·출석·레벨) ─────────────────
  function side(extra) {
    return '<aside class="bd-side"><div class="bd-card" id="bd-me"><b>로그인 없이 보기 · 글쓰기는 로그인</b><div class="bd-me-in"></div></div>' + (extra || '') + '</aside>';
  }
  function fillMe() {
    var box = document.querySelector('#bd-me .bd-me-in'); if (!box) return;
    N.me.then(function (u) {
      if (!u) { box.innerHTML = '<button type="button" class="bd-kakao">카카오로 시작</button><p class="bd-mut">제보 +30P · 댓글 +2P · 출석 +10P · 레벨 3부터 장터 판매</p>'; box.querySelector('button').onclick = function () { N.auth.login(); }; return; }
      rpc('me').then(function (m) {
        box.innerHTML = '<p class="bd-mine">' + lvl(m.level) + ' <b>' + esc(m.nickname) + '</b> · ' + m.points + 'P</p><div class="bd-row"><button type="button" class="bd-btn" id="bd-chk"' + (m.checked ? ' disabled' : '') + '>📅 ' + (m.checked ? '오늘 출석 완료' : '출석체크 +10P') + '</button></div>' +
          '<p class="bd-mut">레벨 ' + m.level + ' · 다음 레벨까지 ' + (100 - m.points % 100) + 'P' + (m.level < 3 ? ' · 레벨 3부터 장터 판매' : '') + '</p>';
        var b = document.getElementById('bd-chk');
        if (b && !m.checked) b.onclick = function () { rpc('checkin').then(function () { toast('출석 +10P'); fillMe(); }).catch(function (e) { toast(e.message); }); };
      }).catch(function () {});
    });
  }

  // ── 핫딜 제보 게시판 ─────────────────────────────────
  var CATS = ['전체', '🔥 인기', '먹거리', '생활용품', '육아', '가전제품', 'PC·모바일', '의류·잡화', '화장품', '여행·티켓', '해외핫딜', '0원·무료', '상품권', '기타'];
  var MALLS = ['쿠팡', '토스쇼핑', 'G마켓', '11번가', '옥션', '카카오 톡딜', '네이버', 'SSG', '롯데온', '오늘의집', '컬리', '무신사', '알리', '아마존', '기타'];
  function dealList() {
    var cat = Q.get('c') || '전체', mall = Q.get('m') || '', page = +(Q.get('p') || 1), kw = Q.get('q') || '', noEnd = Q.get('e') !== '0', hot10 = Q.get('h') === '1';
    var f = ['select=*', 'order=id.desc', 'limit=30', 'offset=' + (page - 1) * 30];
    // 🔥 인기: 추천·조회가 실제로 쌓인 글만 추천 많은 순 → 조회 많은 순 (지어낸 숫자 없음)
    if (cat === '🔥 인기') { f[1] = 'order=up.desc,views.desc,id.desc'; f.push('or=(up.gt.0,views.gte.30)'); }
    else if (hot10) f.push('up=gte.10'); else if (cat !== '전체') f.push('cat=eq.' + encodeURIComponent(cat));
    if (mall) f.push('mall=eq.' + encodeURIComponent(mall));
    if (noEnd) f.push('ended=is.false');
    if (kw) f.push('title=ilike.' + encodeURIComponent('*' + kw + '*'));
    root.innerHTML = '<div class="bd-wrap"><div><div class="bd-card bd-head"><b>▸ 핫딜 게시판</b><span>저렴하게 산 것·저렴하게 파는 것을 나누는 곳이에요.</span><a href="#rules">이용 규칙</a></div>' +
      '<div class="bd-tabs">' + CATS.map(function (c) { return '<a href="' + esc(link({ c: c === '전체' ? '' : c, m: mall })) + '" class="' + (c === cat ? 'on' : '') + (c.indexOf('인기') > -1 ? ' hot' : '') + '">' + esc(c) + '</a>'; }).join('') + '</div>' +
      '<div class="bd-hk" id="bd-hk" style="display:none;margin:8px 0;gap:6px;flex-wrap:wrap;align-items:center"></div>' +
      '<div class="bd-card bd-malls"><b>쇼핑몰</b> <a href="' + esc(link({ c: cat === '전체' ? '' : cat })) + '">필터 초기화</a><div>' + MALLS.map(function (m) { return '<a class="bd-pill' + (m === mall ? ' on' : '') + '" href="' + esc(link({ c: cat === '전체' ? '' : cat, m: m === mall ? '' : m })) + '">' + esc(m) + '</a>'; }).join('') + '</div></div>' +
      '<div class="bd-opts"><label><input type="checkbox" id="bd-noend"' + (noEnd ? ' checked' : '') + '> 종료 상품 빼기</label><label><input type="checkbox" id="bd-hot"' + (hot10 ? ' checked' : '') + '> 추천 10개 이상</label><button type="button" class="bd-write" id="bd-w">✏ 특가 제보하기</button></div>' +
      '<table class="bd-tbl"><thead><tr><th class="n">번호</th><th></th><th class="t">제목</th><th class="w">글쓴이</th><th class="d">등록</th><th class="u">추천</th><th class="v">조회</th></tr></thead><tbody><tr><td colspan="7" class="bd-empty">불러오는 중…</td></tr></tbody></table>' +
      '<div class="bd-pager"></div><form class="bd-search" id="bd-s"><input name="q" value="' + esc(kw) + '" placeholder="제목 검색"><button class="bd-btn">검색</button></form></div>' +
      side('<div class="bd-card"><b>내시간에가 찾은 오늘 특가</b> <span class="bd-tag">자동</span><p class="bd-mut">가격 기록으로 평소보다 저렴한 것만 자동으로 올려요</p><a href="/">오늘 특가 보기 ›</a></div>') + '</div>' + rules();
    document.getElementById('bd-noend').onchange = function () { location.href = link({ c: cat === '전체' ? '' : cat, m: mall, e: this.checked ? '' : '0', h: hot10 ? '1' : '' }); };
    document.getElementById('bd-hot').onchange = function () { location.href = link({ c: cat === '전체' ? '' : cat, m: mall, e: noEnd ? '' : '0', h: this.checked ? '1' : '' }); };
    document.getElementById('bd-w').onclick = function () { need('특가를 제보하려면 로그인해 주세요').then(function (u) { if (u) location.href = link({ w: 1 }); }); };
    document.getElementById('bd-s').onsubmit = function (e) { e.preventDefault(); location.href = link({ q: this.q.value.trim() }); };
    fillMe();
    fetch('/hot-kw/').then(function (r) { return r.json(); }).then(function (j) {
      var K = (j.kw || []).slice(0, 12), el = document.getElementById('bd-hk'); if (!K.length || !el) return;
      el.innerHTML = '<b style="font-size:13px;color:#9aa0c8;font-weight:400;margin-right:4px">인기 검색어</b>' + K.map(function (w) { return '<a class="bd-pill" href="' + esc(link({ q: w })) + '">' + esc(w) + '</a>'; }).join('');
      el.style.display = 'flex';
    }).catch(function () {});
    // 첫 쪽(전체·필터 없음)에는 내시간에가 매일 찾은 특가를 '자동' 표시로 위에 붙여요 (회원 글과 구분)
    var showAuto = page === 1 && cat === '전체' && !mall && !kw && !hot10;
    function addAuto() {
      if (!showAuto) return;
      fetch('/auto-deals/').then(function (r) { return r.json(); }).then(function (j) {
        var A = (j.items || []).slice(0, 15), tb = root.querySelector('tbody'); if (!A.length || !tb) return;
        var em = tb.querySelector('.bd-empty'); if (em) em.parentNode.remove();
        tb.insertAdjacentHTML('afterbegin', A.map(function (d) {
          return '<tr class="auto"><td class="n"><span class="bd-tag">자동</span></td><td class="im">' + (d.i ? '<img src="' + esc(d.i) + '" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">' : '') + '</td>' +
            '<td class="t"><a href="' + esc(d.u) + '" target="_blank" rel="nofollow sponsored noopener"><b class="mall">[' + esc(d.m) + ']</b> ' + esc(d.n) + ' <span class="pr">(' + (d.p ? won(d.p) : '토스에서 가격 확인') + (d.s ? '/' + esc(d.s) : '') + ')</span></a><div class="sub">[' + esc(d.k) + '] 내시간에가 찾은 오늘 특가</div></td>' +
            '<td class="w">내시간에</td><td class="d">오늘</td><td class="u">-</td><td class="v">' + esc(d.v || '-') + '</td></tr>';
        }).join(''));
      }).catch(function () {});
    }
    get('deals_public?' + f.join('&')).catch(function () { return []; }).then(function (rows) {
      var tb = root.querySelector('tbody');
      if (!Array.isArray(rows) || !rows.length) { tb.innerHTML = '<tr><td colspan="7" class="bd-empty">아직 글이 없어요. 첫 특가를 제보해 주세요! (+30P)</td></tr>'; addAuto(); return; }
      rows = rows.filter(function (d) { return !d.ended; }).concat(rows.filter(function (d) { return d.ended; }));   // 종료는 아래로
      tb.innerHTML = rows.map(function (d) {
        var hot = d.up >= 10;
        return '<tr class="' + (d.ended ? 'end' : '') + (hot ? ' hot' : '') + '"><td class="n">' + d.id + '</td><td class="im">' + (d.img ? '<img src="' + esc(d.img) + '" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">' : '') + '</td>' +
          '<td class="t"><a href="' + esc(link({ id: d.id })) + '">' + (hot ? '<span class="bd-tag red">인기</span> ' : '') + (d.ended ? '<span class="bd-tag gray">종료</span> ' : '') + (d.is_ad ? '<span class="bd-tag">광고</span> ' : '') +
          '<b class="mall">[' + esc(d.mall) + ']</b> ' + esc(d.title) + ' <span class="pr">(' + won(d.price) + '/' + esc(d.ship) + ')</span>' + (d.comments ? ' <b class="cm">' + d.comments + '</b>' : '') + '</a><div class="sub">[' + esc(d.cat) + ']</div></td>' +
          '<td class="w">' + lvl(d.level) + ' ' + esc(d.nickname) + '</td><td class="d">' + when(d.created_at) + '</td><td class="u">' + (d.up || d.down ? '<b>' + d.up + '</b> - ' + d.down : '') + '</td><td class="v">' + (d.views || '') + '</td></tr>';
      }).join('');
      addAuto();
      root.querySelector('.bd-pager').innerHTML = (page > 1 ? '<a href="' + esc(link({ c: cat === '전체' ? '' : cat, m: mall, q: kw, p: page - 1 })) + '">‹ 이전</a>' : '') + '<b>' + page + '</b>' + (rows.length === 30 ? '<a href="' + esc(link({ c: cat === '전체' ? '' : cat, m: mall, q: kw, p: page + 1 })) + '">다음 ›</a>' : '');
    });
  }
  function rules() {
    return '<section class="bd-card bd-rules" id="rules"><h2>이용 규칙 (요약)</h2><ol><li>제목은 <b>[쇼핑몰] 상품 이름 (가격/배송비)</b> 형식으로 자동으로 맞춰져요.</li><li>판매자·업체 관계자의 홍보 글은 "광고" 표시를 해야 해요.</li><li>추천인 코드·개인 레퍼럴 링크는 지워요. 쿠팡 링크는 내시간에 제휴 링크로 바뀌어요.</li><li>같은 상품은 하루에 한 번만 올릴 수 있어요.</li><li>끝난 핫딜은 "종료 신고"를 눌러 주세요. 3명이 누르면 종료돼요.</li><li>전화번호·계좌번호·욕설은 자동으로 막혀요. 주류·담배·의약품은 올릴 수 없어요.</li></ol>' +
      '<p class="bd-mut">포인트: 제보 +30 · 내 제보 추천 10개 +50 · 댓글 +2 · 출석 +10. 100P마다 레벨이 올라가고, 레벨 3부터 장터에 팔 수 있어요.</p></section>';
  }
  function dealView(id) {
    root.innerHTML = '<p class="bd-empty">불러오는 중…</p>';
    rpc('view_deal', { p_id: +id }).catch(function () {});
    get('deals_public?id=eq.' + (+id)).then(function (r) {
      var d = r && r[0];
      if (!d) { root.innerHTML = '<p class="bd-empty">없는 글이에요. <a href="' + BASE + '">목록으로</a></p>'; return; }
      document.title = '[' + d.mall + '] ' + d.title + ' - 핫딜 | 내시간에';
      var go = d.link ? '<a class="bd-go" href="' + esc(d.link) + '" target="_blank" rel="nofollow sponsored noopener">상품 페이지로 가기 ›</a>' : '<span class="bd-mut">쿠팡 제휴 링크로 바꾸는 중이에요 (1시간 안에 열려요)</span>';
      root.innerHTML = '<div class="bd-wrap"><article class="bd-card bd-view">' +
        '<div class="bd-vh"><span class="bd-st ' + (d.ended ? 'end' : '') + '">' + (d.ended ? '종료' : '진행중') + '</span>' + (d.up >= 10 ? '<span class="bd-tag red">인기</span>' : '') + '<h1><b class="mall">[' + esc(d.mall) + ']</b> ' + esc(d.title) + ' (' + won(d.price) + '/' + esc(d.ship) + ')</h1></div>' +
        '<p class="bd-meta">' + lvl(d.level) + ' <b>' + esc(d.nickname) + '</b> · ' + new Date(d.created_at).toLocaleString('ko-KR') + ' · 조회 ' + (d.views + 1) + '</p>' +
        '<table class="bd-info"><tr><th>판매처</th><td>' + esc(d.mall) + '</td></tr><tr><th>가격</th><td><b>' + won(d.price) + '</b></td></tr><tr><th>배송</th><td>' + esc(d.ship) + '</td></tr><tr><th>링크</th><td>' + go + '</td></tr></table>' +
        '<p class="bd-mut">구매 링크는 제휴 링크로 바뀔 수 있으며, 이를 통해 내시간에가 수수료를 받을 수 있어요. 구매 가격은 같아요.</p>' +
        (d.img ? '<img class="bd-pimg" src="' + esc(d.img) + '" alt="" referrerpolicy="no-referrer" onerror="this.remove()">' : '') +
        '<div class="bd-body">' + esc(d.body).replace(/\n/g, '<br>') + '</div>' +
        '<div class="bd-votes"><button type="button" data-k="up" class="up">👍 <b>' + d.up + '</b><span>추천하기</span></button><button type="button" data-k="down"><b>' + d.down + '</b><span>다른의견</span></button><button type="button" data-k="bought">🛒 <b>' + d.bought + '</b><span>질렀어요</span></button><button type="button" data-k="end" class="end">⛔<span>종료 신고</span></button></div>' +
        comments('deal', d.id) +
        '<p class="bd-nav"><a href="' + BASE + '">목록 보기</a></p></article>' + side() + '</div>';
      root.querySelectorAll('.bd-votes button').forEach(function (b) {
        b.onclick = function () {
          need('추천·신고는 로그인 후 1인 1회예요').then(function (u) {
            if (!u) return;
            rpc('vote_deal', { p_id: d.id, p_kind: b.getAttribute('data-k') }).then(function (x) { toast('반영했어요'); dealView(id); }).catch(function (e) { toast(e.message); });
          });
        };
      });
      bindComments('deal', d.id); fillMe();
    });
  }
  function dealWrite() {
    root.innerHTML = '<div class="bd-wrap2"><form class="bd-card bd-form" id="bd-f"><h1>✏ 특가 제보하기</h1><p class="bd-mut">칸을 채우면 제목이 규칙대로 자동으로 만들어져요</p>' +
      '<label>상품 주소 *<input name="url" type="url" required placeholder="https://"></label>' +
      '<div class="bd-2"><label>분류 *<select name="cat">' + CATS.slice(2).map(function (c) { return '<option>' + c + '</option>'; }).join('') + '</select></label><label>쇼핑몰 *<select name="mall">' + MALLS.map(function (c) { return '<option>' + c + '</option>'; }).join('') + '</select></label></div>' +
      '<label>상품 이름 *<input name="title" required maxlength="100" placeholder="예) 가정용 부사사과 중과 A급 3kg"></label>' +
      '<div class="bd-2"><label>가격(원) *<input name="price" type="number" min="0" required></label><label>배송비 *<select name="ship"><option>무료</option><option>무료(조건)</option><option>유료</option></select></label></div>' +
      '<label>상품 사진 주소 (있으면)<input name="img" type="url" placeholder="https://… 사진 주소"></label>' +
      '<label>본문<textarea name="body" rows="6" placeholder="어떻게 저렴하게 사는지 (쿠폰·카드·와우 등), 써 본 느낌"></textarea></label>' +
      '<p class="bd-prev">미리보기 제목: <b id="bd-pt">-</b></p>' +
      '<label class="bd-chk"><input type="checkbox" name="ad"> 판매자·업체 관계자예요 ("광고" 표시가 붙어요)</label>' +
      '<button class="bd-submit">올리기 (+30P)</button></form>' + rules() + '</div>';
    var f = document.getElementById('bd-f');
    function prev() { document.getElementById('bd-pt').textContent = '[' + f.mall.value + '] ' + (f.title.value || '상품 이름') + ' (' + won(f.price.value) + '/' + f.ship.value + ')'; }
    f.oninput = prev; prev();
    f.url.onchange = function () {
      var u = f.url.value, m = { 'coupang.com': '쿠팡', 'toss': '토스쇼핑', 'gmarket': 'G마켓', '11st': '11번가', 'auction': '옥션', 'kakao': '카카오 톡딜', 'naver': '네이버', 'ssg.com': 'SSG', 'lotteon': '롯데온', 'ohou': '오늘의집', 'kurly': '컬리', 'musinsa': '무신사', 'aliexpress': '알리', 'amazon': '아마존' };
      for (var k in m) if (u.indexOf(k) > -1) { f.mall.value = m[k]; break; }
      prev();
    };
    f.onsubmit = function (e) {
      e.preventDefault();
      var b = f.querySelector('.bd-submit'); b.disabled = true;
      rpc('create_deal', { p_cat: f.cat.value, p_mall: f.mall.value, p_title: f.title.value.trim(), p_url: f.url.value.trim(), p_price: +f.price.value, p_ship: f.ship.value, p_body: f.body.value, p_img: f.img.value.trim(), p_is_ad: f.ad.checked })
        .then(function (nid) { toast('올렸어요! +30P'); location.href = link({ id: nid }); })
        .catch(function (er) { toast(er.message); b.disabled = false; });
    };
  }

  // ── 댓글 ─────────────────────────────────────────────
  function comments(board, id) { return '<section class="bd-cmts" id="bd-c"><h2>댓글</h2><div class="bd-clist">불러오는 중…</div><form id="bd-cf"><textarea name="b" rows="3" placeholder="댓글 쓰기 (로그인 후) · 전화번호·계좌번호는 쓸 수 없어요"></textarea><button class="bd-btn">댓글 달기 (+2P)</button></form></section>'; }
  function bindComments(board, id) {
    get('comments_public?board=eq.' + board + '&post_id=eq.' + id + '&order=id.asc&limit=200').then(function (rows) {
      var box = root.querySelector('.bd-clist');
      if (!rows.length) { box.innerHTML = '<p class="bd-mut">첫 댓글을 남겨 주세요.</p>'; }
      else box.innerHTML = rows.map(function (c) { return '<div class="bd-cm' + (c.parent_id ? ' re' : '') + '"><p>' + lvl(c.level) + ' <b>' + esc(c.nickname) + '</b> <span class="bd-mut">' + when(c.created_at) + '</span></p><div>' + esc(c.body).replace(/\n/g, '<br>') + '</div></div>'; }).join('');
      root.querySelector('#bd-c h2').textContent = '댓글 ' + rows.length;
    });
    var f = document.getElementById('bd-cf');
    f.onsubmit = function (e) {
      e.preventDefault();
      need('댓글은 로그인 후 쓸 수 있어요').then(function (u) {
        if (!u) return;
        rpc('add_comment', { p_board: board, p_post: id, p_body: f.b.value, p_parent: null }).then(function () { f.b.value = ''; toast('+2P'); bindComments(board, id); }).catch(function (er) { toast(er.message); });
      });
    };
  }

  // ── 장터 ─────────────────────────────────────────────
  var MCATS = ['전체', '디지털·가전', '생활·주방', '육아', '의류·잡화', '취미·게임', '도서·티켓', '기타'];
  function cpSearch(t) { return '/찾기/?q=' + encodeURIComponent(t); }
  function marketList() {
    var cat = Q.get('c') || '전체', kw = Q.get('q') || '', onSale = Q.get('s') === '1';
    var f = ['select=*', 'order=bumped_at.desc', 'limit=40'];
    if (cat !== '전체') f.push('cat=eq.' + encodeURIComponent(cat));
    if (kw) f.push('title=ilike.' + encodeURIComponent('*' + kw + '*'));
    if (onSale) f.push('status=eq.판매중');
    root.innerHTML = '<div class="bd-wrap"><div><div class="bd-card bd-head"><b>▸ 장터</b><span>회원끼리 사고파는 곳이에요. 돈은 회원끼리 주고받고, 내시간에는 중개만 해요.</span></div>' +
      '<div class="bd-tabs">' + MCATS.map(function (c) { return '<a href="' + esc(link({ c: c === '전체' ? '' : c })) + '" class="' + (c === cat ? 'on' : '') + '">' + c + '</a>'; }).join('') + '</div>' +
      '<div class="bd-opts"><label><input type="checkbox" id="bd-sale"' + (onSale ? ' checked' : '') + '> 판매중만</label><span class="bd-mut">⚠ 거래 전 <a href="https://search.naver.com/search.naver?query=%EC%9D%B8%ED%84%B0%EB%84%B7+%EC%82%AC%EA%B8%B0+%EC%9D%98%EC%8B%AC+%EC%A0%84%ED%99%94%C2%B7%EA%B3%84%EC%A2%8C%EB%B2%88%ED%98%B8+%EC%A1%B0%ED%9A%8C" target="_blank" rel="noopener">사기 조회</a> 먼저</span><button type="button" class="bd-write" id="bd-w">📦 팔기</button></div>' +
      '<div class="bd-grid">불러오는 중…</div><form class="bd-search" id="bd-s"><input name="q" value="' + esc(kw) + '" placeholder="장터 검색"><button class="bd-btn">검색</button></form></div>' +
      side('<div class="bd-card"><b>판매 규칙</b><p class="bd-mut">레벨 3(200P)부터 팔 수 있어요 · 하루 5개 · 전화번호·계좌 대신 댓글로 연락 · 신고 3번이면 숨김</p></div>') + '</div>';
    document.getElementById('bd-sale').onchange = function () { location.href = link({ c: cat === '전체' ? '' : cat, q: kw, s: this.checked ? '1' : '' }); };
    document.getElementById('bd-w').onclick = function () { need('장터에 팔려면 로그인해 주세요').then(function (u) { if (u) location.href = link({ w: 1 }); }); };
    document.getElementById('bd-s').onsubmit = function (e) { e.preventDefault(); location.href = link({ q: this.q.value.trim() }); };
    fillMe();
    get('market_public?' + f.join('&')).then(function (rows) {
      var g = root.querySelector('.bd-grid');
      if (!rows.length) { g.innerHTML = '<p class="bd-empty">아직 판매 글이 없어요.</p>'; return; }
      g.innerHTML = rows.map(function (m) {
        return '<a class="bd-mk' + (m.status === '거래완료' ? ' done' : '') + '" href="' + esc(link({ id: m.id })) + '"><span class="im">' + (m.imgs && m.imgs[0] ? '<img src="' + esc(m.imgs[0]) + '" alt="" loading="lazy">' : '📦') + (m.status !== '판매중' ? '<em>' + esc(m.status) + '</em>' : '') + '</span>' +
          '<b>' + esc(m.title) + '</b><span class="pr">' + won(m.price) + '</span><span class="bd-mut">' + esc(m.region || '지역 미정') + ' · ' + esc(m.cond) + ' · ' + when(m.bumped_at) + (m.comments ? ' · 💬' + m.comments : '') + '</span></a>';
      }).join('');
    });
  }
  function marketView(id) {
    rpc('view_listing', { p_id: +id }).catch(function () {});
    get('market_public?id=eq.' + (+id)).then(function (r) {
      var m = r && r[0];
      if (!m) { root.innerHTML = '<p class="bd-empty">없거나 숨겨진 글이에요. <a href="' + BASE + '">목록으로</a></p>'; return; }
      document.title = m.title + ' - 장터 | 내시간에';
      root.innerHTML = '<div class="bd-wrap"><article class="bd-card bd-view"><div class="bd-vh"><span class="bd-st ' + (m.status === '거래완료' ? 'end' : '') + '">' + esc(m.status) + '</span><h1>' + esc(m.title) + '</h1></div>' +
        '<p class="bd-meta">' + lvl(m.level) + ' <b>' + esc(m.nickname) + '</b> · ' + esc(m.region || '지역 미정') + ' · ' + new Date(m.created_at).toLocaleString('ko-KR') + ' · 조회 ' + (m.views + 1) + '</p>' +
        '<div class="bd-photos">' + (m.imgs || []).map(function (u) { return '<img src="' + esc(u) + '" alt="">'; }).join('') + '</div>' +
        '<table class="bd-info"><tr><th>가격</th><td><b>' + won(m.price) + '</b></td></tr><tr><th>상태</th><td>' + esc(m.cond) + '</td></tr><tr><th>새 제품 최저가</th><td><a href="' + esc(cpSearch(m.title)) + '">내시간에서 새 제품 가격 보기 ›</a></td></tr></table>' +
        '<div class="bd-body">' + esc(m.body).replace(/\n/g, '<br>') + '</div>' +
        '<p class="bd-warn">⚠ 선입금 요구·외부 메신저 유도는 사기일 수 있어요. 거래 전 <a href="https://search.naver.com/search.naver?query=%EC%9D%B8%ED%84%B0%EB%84%B7+%EC%82%AC%EA%B8%B0+%EC%9D%98%EC%8B%AC+%EC%A0%84%ED%99%94%C2%B7%EA%B3%84%EC%A2%8C%EB%B2%88%ED%98%B8+%EC%A1%B0%ED%9A%8C" target="_blank" rel="noopener">경찰청 \'인터넷 사기 의심 전화·계좌번호 조회\'</a>를 꼭 해 주세요. 내시간에는 통신판매중개자로 거래 당사자가 아니에요.</p>' +
        (m.mine ? '<div class="bd-row"><b>내 글:</b>' + ['판매중', '예약중', '거래완료'].map(function (s) { return '<button type="button" class="bd-btn" data-s="' + s + '">' + s + '</button>'; }).join('') + '</div>' : '<div class="bd-row"><button type="button" class="bd-btn" id="bd-rep">🚩 신고</button></div>') +
        comments('market', m.id) + '<p class="bd-nav"><a href="' + BASE + '">목록 보기</a></p></article>' + side() + '</div>';
      root.querySelectorAll('[data-s]').forEach(function (b) { b.onclick = function () { rpc('set_listing_status', { p_id: m.id, p_status: b.getAttribute('data-s') }).then(function () { marketView(id); }).catch(function (e) { toast(e.message); }); }; });
      var rp = document.getElementById('bd-rep');
      if (rp) rp.onclick = function () { need('신고는 로그인 후 할 수 있어요').then(function (u) { if (u && confirm('이 글을 신고할까요? 3번 쌓이면 숨겨져요.')) rpc('report_listing', { p_id: m.id }).then(function () { toast('신고했어요'); }); }); };
      bindComments('market', m.id); fillMe();
    });
  }
  function marketWrite() {
    root.innerHTML = '<div class="bd-wrap2"><form class="bd-card bd-form" id="bd-f"><h1>📦 장터에 팔기</h1><p class="bd-mut" id="bd-lvmsg">레벨 3(200P)부터 팔 수 있어요</p>' +
      '<label>제목 *<input name="title" required maxlength="80" placeholder="예) 에어팟 프로 2세대 (풀박스)"></label>' +
      '<div class="bd-2"><label>분류<select name="cat">' + MCATS.slice(1).map(function (c) { return '<option>' + c + '</option>'; }).join('') + '</select></label><label>상태<select name="cond"><option>중고</option><option>새 상품</option><option>거의 새것</option></select></label></div>' +
      '<div class="bd-2"><label>가격(원) *<input name="price" type="number" min="0" required></label><label>거래 지역<input name="region" maxlength="30" placeholder="예) 인천 연수구"></label></div>' +
      '<label>사진 (최대 5장, 3MB까지)<input name="ph" type="file" accept="image/*" multiple></label>' +
      '<label>설명<textarea name="body" rows="6" placeholder="구매 시기·사용감·구성품. 연락은 댓글로 (전화번호·계좌는 자동으로 막혀요)"></textarea></label>' +
      '<button class="bd-submit">올리기</button></form><section class="bd-card bd-rules"><h2>장터 규칙</h2><ol><li>돈은 회원끼리 주고받아요. 내시간에는 중개만 해요.</li><li>전화번호·계좌번호는 쓸 수 없어요. 연락은 댓글로 해 주세요.</li><li>주류·담배·의약품·위조품은 팔 수 없어요.</li><li>신고 3번이면 글이 숨겨져요.</li></ol></section></div>';
    rpc('me').then(function (m) { if (m && m.level < 3) document.getElementById('bd-lvmsg').innerHTML = '지금 레벨 ' + m.level + ' (' + m.points + 'P) · 레벨 3(200P)이 되면 올릴 수 있어요. <a href="/핫딜/">핫딜 제보</a>로 포인트를 모아 보세요.'; }).catch(function () {});
    var f = document.getElementById('bd-f');
    f.onsubmit = function (e) {
      e.preventDefault();
      var b = f.querySelector('.bd-submit'); b.disabled = true;
      N.auth.session().then(function (s) {
        return N.auth.user().then(function (u) {
          var files = Array.prototype.slice.call(f.ph.files || [], 0, 5);
          return Promise.all(files.map(function (fl, i) {
            var name = u.id + '/' + Date.now() + '-' + i + '.' + ((fl.type.split('/')[1] || 'jpg').replace('jpeg', 'jpg'));
            return fetch(N.api + '/storage/v1/object/market/' + name, { method: 'POST', headers: { apikey: N.key, Authorization: 'Bearer ' + s.at, 'Content-Type': fl.type }, body: fl })
              .then(function (r) { if (!r.ok) throw new Error('사진을 올리지 못했어요 (3MB 이하 jpg·png)'); return N.api + '/storage/v1/object/public/market/' + name; });
          }));
        });
      }).then(function (imgs) {
        return rpc('create_listing', { p_cat: f.cat.value, p_title: f.title.value.trim(), p_price: +f.price.value, p_region: f.region.value, p_cond: f.cond.value, p_body: f.body.value, p_imgs: imgs });
      }).then(function (nid) { toast('올렸어요'); location.href = link({ id: nid }); })
        .catch(function (er) { toast(er.message); b.disabled = false; });
    };
  }

  // ── 0원·공짜 ─────────────────────────────────────────
  function freeList() {
    var cat = Q.get('c') || '전체', FC = ['전체', '0원·1,000원 딜', '무료 샘플', '나라에서 공짜', '생일·가입 쿠폰', '동네 나눔'];
    root.innerHTML = '<div class="bd-tabs">' + FC.map(function (c) { return '<a href="' + esc(link({ c: c === '전체' ? '' : c })) + '" class="' + (c === cat ? 'on' : '') + '">' + c + '</a>'; }).join('') + '</div><div class="bd-free">불러오는 중…</div>';
    get('freebies_public?select=*&order=sort.asc,id.desc' + (cat !== '전체' ? '&cat=eq.' + encodeURIComponent(cat) : '')).then(function (rows) {
      var g = root.querySelector('.bd-free');
      if (!rows.length) { g.innerHTML = '<p class="bd-empty">지금은 받을 수 있는 게 없어요. 매일 아침 새로 확인해요.</p>'; return; }
      g.innerHTML = rows.map(function (x) {
        var ic = { '나라에서 공짜': '🏛', '동네 나눔': '🥕', '생일·가입 쿠폰': '🎂', '무료 샘플': '🧴' }[x.cat] || '🎁';
        return '<article class="bd-fc"><div class="im">' + (x.img ? '<img src="' + esc(x.img) + '" alt="" loading="lazy" referrerpolicy="no-referrer">' : '<span>' + ic + '</span>') + '<em>' + esc(x.cat) + '</em></div>' +
          '<div class="tx"><b>' + esc(x.title) + '</b><span class="bd-mut">' + esc(x.descr) + '</span><span class="wh">⏰ ' + esc(x.until) + ' · <i>' + esc(x.src) + '</i></span><button type="button" class="bd-btn" data-id="' + x.id + '">🔒 회원만 받기</button></div></article>';
      }).join('');
      N.me.then(function (u) { if (u) g.querySelectorAll('[data-id]').forEach(function (b) { b.textContent = '받으러 가기 ›'; }); });
      g.querySelectorAll('[data-id]').forEach(function (b) {
        b.onclick = function () {
          need('공짜 받기는 회원 전용이에요. 버튼 한 번이면 가입이 끝나요.').then(function (u) {
            if (!u) return;
            var w = window.open('about:blank', '_blank');
            rpc('freebie_link', { p_id: +b.getAttribute('data-id') }).then(function (url) { if (w) { w.opener = null; w.location = url; } else location.href = url; }).catch(function (e) { if (w) w.close(); toast(e.message); });
          });
        };
      });
    });
  }

  // ── 시작 ─────────────────────────────────────────────
  function go() {
    if (!N.auth) return setTimeout(go, 50);
    if (KIND === 'deal') { PID ? dealView(PID) : Q.get('w') ? N.me.then(function (u) { u ? dealWrite() : (dealList(), need('특가를 제보하려면 로그인해 주세요')); }) : dealList(); }
    else if (KIND === 'market') { PID ? marketView(PID) : Q.get('w') ? N.me.then(function (u) { u ? marketWrite() : (marketList(), need('장터에 팔려면 로그인해 주세요')); }) : marketList(); }
    else if (KIND === 'free') freeList();
  }
  go();
})();
