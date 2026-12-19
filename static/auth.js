/* 내시간에 회원 로그인 (카카오) — Supabase Auth, 라이브러리 없이 */
(function () {
  var N = window.NSG || {}, K = 'nsg_auth';
  if (!N.api || !N.key) return;
  function load() { try { return JSON.parse(localStorage.getItem(K) || 'null'); } catch (e) { return null; } }
  function save(s) { try { s ? localStorage.setItem(K, JSON.stringify(s)) : localStorage.removeItem(K); } catch (e) {} }
  function hdr(tok) { return { apikey: N.key, Authorization: 'Bearer ' + (tok || N.key), 'Content-Type': 'application/json' }; }

  // 1) 카카오에서 돌아왔을 때 주소 뒤(#access_token=…)에서 로그인 정보 꺼내기
  var h = location.hash;
  if (/access_token=/.test(h)) {
    var p = new URLSearchParams(h.slice(1));
    save({ at: p.get('access_token'), rt: p.get('refresh_token'), exp: Date.now() / 1000 + (+p.get('expires_in') || 3600) });
    history.replaceState(null, '', location.pathname + location.search);
  } else if (/error_description=/.test(h)) {
    var ep = new URLSearchParams(h.slice(1));
    history.replaceState(null, '', location.pathname + location.search);
    setTimeout(function () { alert('로그인하지 못했어요: ' + (ep.get('error_description') || '다시 해 주세요')); }, 50);
  }

  function refresh(s) {
    return fetch(N.api + '/auth/v1/token?grant_type=refresh_token', { method: 'POST', headers: hdr(), body: JSON.stringify({ refresh_token: s.rt }) })
      .then(function (r) { if (!r.ok) throw 0; return r.json(); })
      .then(function (j) { var n = { at: j.access_token, rt: j.refresh_token, exp: Date.now() / 1000 + (j.expires_in || 3600) }; save(n); return n; })
      .catch(function () { save(null); return null; });
  }
  function session() {
    var s = load();
    if (!s) return Promise.resolve(null);
    if (s.exp - 60 > Date.now() / 1000) return Promise.resolve(s);
    return refresh(s);
  }
  function user() {
    return session().then(function (s) {
      if (!s) return null;
      return fetch(N.api + '/auth/v1/user', { headers: hdr(s.at) }).then(function (r) { return r.ok ? r.json() : null; })
        .then(function (u) {
          if (!u) return null;
          var m = u.user_metadata || {};
          return { id: u.id, name: m.name || m.nickname || m.full_name || m.preferred_username || '회원', pic: m.avatar_url || m.picture || '', token: s.at };
        });
    });
  }
  function login(back) {
    var to = back || location.href.split('#')[0];
    location.href = N.api + '/auth/v1/authorize?provider=kakao&scopes=' + encodeURIComponent('profile_nickname profile_image') + '&redirect_to=' + encodeURIComponent(to);
  }
  function logout() {
    var s = load(); save(null);
    if (s) fetch(N.api + '/auth/v1/logout', { method: 'POST', headers: hdr(s.at) }).catch(function () {});
    location.reload();
  }
  // 로그인한 사람 이름으로 DB 함수 부르기 (게시판·장터에서 씀)
  function call(fn, args) {
    return session().then(function (s) {
      return fetch(N.api + '/rest/v1/rpc/' + fn, { method: 'POST', headers: hdr(s && s.at), body: JSON.stringify(args || {}) })
        .then(function (r) { return r.json().then(function (j) { if (!r.ok) throw new Error((j && j.message) || '잠시 뒤 다시 해 주세요'); return j; }); });
    });
  }
  N.auth = { user: user, login: login, logout: logout, call: call, session: session };
  N.me = user();

  // 2) 머리글 로그인 칸
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function draw() {
    var box = document.getElementById('me');
    if (!box) return;
    N.me.then(function (u) {
      if (!u) {
        box.innerHTML = '<button type="button" class="me-in">로그인</button>';
        box.querySelector('button').onclick = function () { openSheet(); };
        return;
      }
      box.innerHTML = '<button type="button" class="me-on" aria-haspopup="true">' +
        (u.pic ? '<img src="' + esc(u.pic) + '" alt="" width="26" height="26">' : '<span class="me-av">' + esc(u.name.slice(0, 1)) + '</span>') +
        '<span class="me-nm">' + esc(u.name) + '</span></button><div class="me-menu" hidden><b>' + esc(u.name) + '님</b><button type="button" class="me-out">로그아웃</button></div>';
      var b = box.querySelector('.me-on'), m = box.querySelector('.me-menu');
      b.onclick = function (e) { e.stopPropagation(); m.hidden = !m.hidden; };
      document.addEventListener('click', function () { m.hidden = true; });
      box.querySelector('.me-out').onclick = logout;
    });
  }
  function openSheet(why) {
    var d = document.getElementById('login-sheet');
    if (!d) {
      d = document.createElement('div');
      d.id = 'login-sheet';
      d.innerHTML = '<div class="ls-bg"></div><div class="ls-box" role="dialog" aria-modal="true" aria-labelledby="ls-t">' +
        '<button type="button" class="ls-x" aria-label="닫기">×</button><h2 id="ls-t">내시간에 시작하기</h2>' +
        '<p class="ls-why"></p><ul class="ls-list"><li>핫딜 제보·추천·댓글</li><li>0원·공짜 상품 받으러 가기</li><li>가격 알림 받기</li><li>등급이 오르면 장터 판매</li></ul>' +
        '<button type="button" class="ls-kakao"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="#191919" d="M12 3C6.5 3 2 6.6 2 11c0 2.8 1.9 5.3 4.7 6.7l-1 3.7c-.1.3.3.6.6.4l4.4-2.9c.4 0 .9.1 1.3.1 5.5 0 10-3.6 10-8S17.5 3 12 3z"/></svg>카카오로 3초 만에 시작</button>' +
        '<p class="ls-note">닉네임·프로필 사진만 받아요. 구경은 로그인 없이도 할 수 있어요.</p></div>';
      document.body.appendChild(d);
      d.querySelector('.ls-bg').onclick = d.querySelector('.ls-x').onclick = function () { d.hidden = true; };
      d.querySelector('.ls-kakao').onclick = function () { login(); };
    }
    d.querySelector('.ls-why').textContent = why || '로그인하면 이런 걸 할 수 있어요.';
    d.hidden = false;
  }
  N.auth.need = function (why) { return N.me.then(function (u) { if (!u) openSheet(why); return u; }); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', draw); else draw();
})();
