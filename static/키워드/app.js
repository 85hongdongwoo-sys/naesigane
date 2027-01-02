'use strict';
/* 내시간에 키워드: 같은 폴더에 keywords.json 이 있으면 그 숫자를, 없으면 아래 예시 데이터를 씁니다. */
(() => {
const ROOT = document.documentElement.dataset.root;
const START = document.documentElement.dataset.route;
const DEAL = '/찾기/';
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const enc = encodeURIComponent;
const norm = (s) => String(s ?? '').normalize('NFC').replace(/\s+/g, '').toLowerCase();
const fmt = (n) => (n == null ? '-' : Math.round(n).toLocaleString('ko-KR'));
const url = (p) => ROOT + '#' + p;
const kwUrl = (k) => url('/?q=' + enc(k)); // 같은 화면에서 결과만 바꿈
const dealUrl = (k) => DEAL + '?q=' + enc(k);
const naver = (k) => 'https://search.naver.com/search.naver?ssc=tab.blog.all&query=' + enc(k);
const ext = 'target="_blank" rel="noopener"';

/* ---------- 저장소 (막혀 있어도 동작) ---------- */
const mem = {};
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? (mem[k] ?? d) : JSON.parse(v); } catch { return mem[k] ?? d; } },
  set(k, v) { mem[k] = v; try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* 저장이 막힌 브라우저 */ } },
};
const S = { tab: 'kw', pop: 'top', b2b: store.get('nsk.hideB2B', true) !== false, gold: false, sort: 'vol', dir: -1, tag: 0, blog: '' };
let basket = store.get('nsk.basket', []);
basket = Array.isArray(basket) ? basket.filter((x) => typeof x === 'string').slice(0, 20) : [];

/* ---------- 예시 데이터 ---------- */
// [키워드, 월간 검색량, 블로그 문서 수, 가장 많이 찾는 달, 계절 폭]
const SEED = {
  '세탁·청소': [['세탁세제', 60500, 214000, 5, 14], ['캡슐세제', 48200, 39800, 6, 16], ['섬유유연제', 71400, 386000, 10, 12], ['주방세제', 38900, 158000, 1, 8], ['과탄산소다', 52300, 61200, 7, 26], ['곰팡이제거제', 44100, 57600, 7, 48], ['청소포', 22800, 17300, 3, 14]],
  '화장지·위생': [['물티슈', 74000, 512000, 7, 18], ['두루마리휴지', 33600, 20900, 1, 9], ['키친타월', 24600, 38400, 9, 10], ['갑티슈', 18700, 9600, 3, 16], ['생리대', 58900, 243000, 6, 8], ['마스크', 82100, 1940000, 3, 44], ['손소독제', 14900, 187000, 1, 38]],
  '주방용품': [['지퍼백', 27400, 31500, 6, 14], ['고무장갑', 25800, 47200, 11, 20], ['수세미', 31900, 128000, 3, 10], ['종량제봉투', 41200, 12800, 1, 12], ['밀폐용기', 36500, 96400, 6, 16], ['프라이팬', 63800, 271000, 9, 12]],
  '식품·음료': [['생수', 68700, 402000, 8, 34], ['즉석밥', 29300, 14100, 8, 14], ['커피믹스', 35800, 72500, 12, 18], ['두유', 57100, 164000, 1, 16], ['김치', 88400, 2310000, 11, 42], ['닭가슴살', 92600, 688000, 5, 26], ['견과류', 46300, 305000, 1, 30]],
  '욕실·바디': [['샴푸', 79500, 918000, 4, 8], ['바디워시', 54200, 336000, 7, 16], ['치약', 61700, 289000, 2, 6], ['칫솔', 42800, 134000, 2, 8], ['핸드크림', 49600, 527000, 12, 54], ['수건', 56400, 372000, 3, 10], ['욕실매트', 17900, 23600, 7, 28]],
  '유아·반려': [['기저귀', 66200, 451000, 5, 8], ['분유', 53700, 226000, 4, 8], ['강아지사료', 47900, 193000, 4, 8], ['고양이모래', 39700, 58800, 3, 8], ['배변패드', 28600, 24700, 7, 10]],
  '생활의류': [['양말', 64300, 498000, 11, 30], ['내의', 23900, 88700, 12, 62], ['잠옷', 69800, 417000, 11, 36], ['실내화', 51200, 203000, 11, 30], ['원피스', 76900, 5870000, 6, 38]],
};
const MOD = {
  '세탁·청소': ['대용량', '리필', '친환경', '무향', '액체'], '화장지·위생': ['대용량', '휴대용', '소포장', '박스', '선물세트'],
  '주방용품': ['대형', '소형', '친환경', '세트', '묶음'], '식품·음료': ['대용량', '소포장', '박스', '유통기한', '칼로리'],
  '욕실·바디': ['대용량', '대형', '소형', '선물세트', '여행용'], '유아·반려': ['대용량', '소포장', '샘플', '보관함', '박스'],
  '생활의류': ['빅사이즈', '면', '겨울', '여름', '세트'],
};
const PRE = /^(대용량|친환경|무향|액체|휴대용|대형|소형|소포장|여행용|빅사이즈|면|겨울|여름)$/;
const rnd = (s) => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.codePointAt(0), 16777619); h ^= h >>> 15; h = Math.imul(h, 2246822507); return ((h ^ (h >>> 13)) >>> 0) / 4294967296; };

function sample() {
  const months = [...Array(13)].map((_, i) => { const d = new Date(Date.UTC(2025, 11 + i, 1)); return d.toISOString().slice(0, 7); });
  const wave = (name, peak, amp) => months.map((m, i) => {
    const mon = +m.slice(5), v = 100 - amp + amp * Math.cos((mon - peak) * Math.PI / 6) - 9 * rnd(name + i);
    return { month: m, value: i === 12 ? v * 0.93 : v };
  });
  const split = (name, vol) => { const mobile = Math.round(vol * (0.74 + rnd(name + 'm') * 0.16) / 10) * 10; return { mobile, pc: vol - mobile }; };
  const keywords = [];
  for (const [category, rows] of Object.entries(SEED)) for (const [keyword, vol, docs, peak, amp] of rows) {
    const words = ['추천', '가격', '핫딜', '순위', '비교', ...MOD[category], '도매', '제조', '대량구매'];
    const related = words.map((w) => {
      const name = PRE.test(w) ? w + keyword : keyword + w, b2b = /도매|제조|대량구매/.test(w);
      const v = Math.max(30, Math.round(vol * (b2b ? 0.01 + rnd(name) * 0.02 : 0.02 + rnd(name) ** 2 * 0.3) / 10) * 10);
      return { keyword: name, category, b2b, ...split(name, v), docs: Math.round(v * 10 ** (rnd(name + 'd') * 2.1 - 0.5)), trend: wave(name, peak, amp) };
    });
    keywords.push({ keyword, category, ...split(keyword, vol), docs, trend: wave(keyword, peak, amp), related });
  }
  const t = ['캡슐세제 석 달 써 보고 남기는 기록', '욕실 물때, 순서만 바꿔도 덜 생겨요', '대용량 물티슈 보관하는 법', '겨울 이불 빨래 체크리스트', '키친타월 두께별 쓰임새', '이번 주 장보기 메모', '고무장갑 오래 쓰는 작은 습관', '두루마리휴지 겹수 차이 정리'];
  const day = ['12-28', '12-24', '12-19', '12-13', '12-08', '11-30', '11-22', '11-15'], rank = [2, 7, 4, 28, 9, null, 3, null];
  return { updatedAt: '2026-12-30', keywords, blogs: [{ id: 'sample', posts: t.map((title, i) => ({ title, date: '2026-' + day[i], rank: rank[i] })) }] };
}

/* ---------- 데이터 읽기 ---------- */
let DB;
const num = (v) => {
  if (typeof v === 'number') return Number.isFinite(v) && v >= 0 ? v : null;
  if (typeof v !== 'string') return null;
  if (/^\s*</.test(v)) return 5; // 네이버가 "< 10" 으로 주는 값은 5로 계산
  const n = parseFloat(v.replace(/,/g, '')); return n >= 0 ? n : null;
};
const B2B = /도매|제조|OEM|ODM|납품|공장|총판|대리점|업소용|대량구매|B2B|CRO|임상/i;
function entry(r, up) {
  const o = typeof r === 'string' ? { keyword: r } : r || {}, keyword = String(o.keyword ?? '').trim();
  if (!keyword) return null;
  const pc = num(o.pc), mobile = num(o.mobile), docs = num(o.docs);
  const vol = pc == null && mobile == null ? num(o.volume) : (pc || 0) + (mobile || 0);
  let trend = (Array.isArray(o.trend) ? o.trend : []).filter((t) => t && /^\d{4}-\d{2}/.test(t.month) && num(t.value) != null).map((t) => ({ month: t.month.slice(0, 7), value: num(t.value) }));
  const max = Math.max(...trend.map((t) => t.value), 0);
  trend = trend.length > 1 && max ? trend.map((t) => ({ ...t, value: t.value / max * 100 })) : [];
  const comp = vol && docs != null ? docs / vol : null;
  const score = docs == null ? ({ '낮음': 80, '중간': 55, '높음': 30 }[o.comp] ?? null) : vol == null ? null : vol === 0 ? 0 : Math.max(0, Math.min(100, Math.round(75 - 25 * Math.log10(Math.max(comp, 1e-9)))));
  return { keyword, category: String(o.category || up?.category || '기타'), pc, mobile, vol, docs, comp, clab: typeof o.comp === 'string' ? o.comp : null, score, trend, up,
    b2b: typeof o.b2b === 'boolean' ? o.b2b : B2B.test(keyword), tags: Array.isArray(o.tags) ? o.tags.map(String) : [], related: [] };
}
function load(raw, own) {
  const db = { own, date: String(raw.updatedAt || '').slice(0, 10), source: String(raw.source || ''), main: [], map: new Map(), popular: [], blogs: Array.isArray(raw.blogs) ? raw.blogs : [] };
  const kids = [];
  for (const r of raw.keywords) {
    const k = entry(r); if (!k) continue;
    db.main.push(k); db.map.set(norm(k.keyword), k);
    for (const c of Array.isArray(r.related) ? r.related : []) { const e = entry(c, k); if (e) { k.related.push(e); kids.push(e); } }
  }
  for (const e of kids) if (!db.map.has(norm(e.keyword))) db.map.set(norm(e.keyword), e);
  db.popular = (Array.isArray(raw.popular) ? raw.popular : []).map((p) => db.map.get(norm(p?.keyword ?? p))).filter(Boolean);
  return db;
}
let ALL = null; // 전체 조회용 키워드(all.json): 이름 → [합계, PC, 경쟁 0·1·2]
const CL = ['낮음', '중간', '높음'];
const find = (q) => {
  const n = norm(q); let k = DB.map.get(n);
  if (!k && ALL && ALL.has(n)) {
    const [kw, [t, pc, c]] = ALL.get(n);
    k = entry({ keyword: kw, category: '검색 키워드', pc, mobile: t - pc, comp: CL[c] });
    const rel = []; for (const [a, [w, [tt, p2, c2]]] of ALL) { if (a !== n && a.includes(n)) rel.push([w, tt, p2, c2]); if (rel.length > 400) break; }
    rel.sort((x, y) => y[1] - x[1]);
    for (const [w, tt, p2, c2] of rel.slice(0, 40)) { const e = entry({ keyword: w, pc: p2, mobile: tt - p2, comp: CL[c2] }, k); if (e) k.related.push(e); }
    DB.map.set(n, k);
  }
  return k;
};
const relOf = (k) => (k.related.length || !k.up ? k.related : [k.up, ...k.up.related.filter((r) => r !== k)]);
const grade = (k) => (k.score == null ? ['none', '확인 전'] : k.score >= 70 ? ['gold', '황금'] : k.score >= 45 ? ['mid', '보통'] : ['full', '포화']);
const pill = (k) => { const [c, t] = grade(k); return `<span class="pill ${c}">${t}</span>`; };
const byVol = (a, b) => (b.vol ?? -1) - (a.vol ?? -1);
const rise = (k) => { const t = k.trend.slice(0, partial(k) ? -1 : undefined), a = t.at(-2), b = t.at(-1); return a && b && a.value ? Math.round((b.value / a.value - 1) * 100) : null; };
const partial = (k) => k.trend.length > 2 && k.trend.at(-1).month === DB.date.slice(0, 7);
const mon = (m) => +m.slice(5) + '월';
const cats = () => { const m = new Map(); for (const k of DB.main) m.set(k.category, [...(m.get(k.category) || []), k]); return m; };
const dataLabel = () => (DB.own ? (DB.date ? DB.date + ' 기준 데이터' : '직접 넣은 데이터') : '예시 데이터');

/* ---------- 조각 ---------- */
const chip = (k) => `<li><a class="chip" href="${esc(kwUrl(k))}">${esc(k)}</a></li>`;
const chips = (list) => `<ul class="chips">${list.map((k) => chip(k.keyword)).join('')}</ul>`;
const dealBtn = (k, cls = 'btn deal', label = '관련 핫딜') => `<a class="${cls}" href="${esc(dealUrl(k))}" ${ext} aria-label="${esc(k)} 관련 핫딜 보기 (새 창)">${label}</a>`;
const cartBtn = (k, long) => { const on = basket.includes(k); return `<button type="button" class="btn" data-act="cart" data-k="${esc(k)}" data-long="${long ? 1 : ''}" aria-pressed="${on}" aria-label="${esc(k)} 비교 바구니에 담기">${cartText(on, long)}</button>`; };
const cartText = (on, long) => (on ? '✓ 담김' : long ? '+ 비교 바구니에 담기' : '+ 담기');

function hero(k, H = 'h1') {
  const s = k.score ?? 0, len = Math.PI * 92;
  const peak = k.trend.length ? k.trend.reduce((a, b) => (b.value > a.value ? b : a)) : null;
  const desc = { gold: '찾는 사람에 비해 경쟁이 낮아요. 지금 다루기 좋은 키워드예요.', mid: '수요와 경쟁이 비슷하게 맞물려 있어요. 세부 연관어를 함께 노려 보세요.', full: '경쟁이 높은 키워드예요. 더 구체적인 연관어부터 시작해 보세요.', none: '검색량 정보가 없어 황금지수를 계산하지 않았어요.' }[grade(k)[0]];
  const stat = (a, b, c) => `<div class="stat"><span>${a}</span><b>${b}</b><small>${c}</small></div>`;
  return `<div class="box top"><div class="gauge">
  <svg width="220" height="124" viewBox="0 0 220 124" role="img" aria-label="황금지수 ${k.score ?? '확인 전'}"><defs><linearGradient id="gg"><stop stop-color="#2563eb"/><stop offset="1" stop-color="#7c3aed"/></linearGradient></defs>
  <path d="M18 112a92 92 0 0 1 184 0" fill="none" stroke="#e6eaf4" stroke-width="12" stroke-linecap="round"/>${s ? `<path d="M18 112a92 92 0 0 1 184 0" fill="none" stroke="url(#gg)" stroke-width="12" stroke-linecap="round" stroke-dasharray="${len * s / 100} ${len * 2}"/>` : ''}</svg>
  <b>${k.score ?? '–'}</b><small>황금지수 / 100</small>${pill(k)}
  <p>70점 이상 황금 · 45점 이상 보통 · 그 아래 포화</p></div>
  <div><${H}>${esc(k.keyword)}</${H}><p class="desc">${desc}</p><div class="stats">
  ${stat('월간 검색량', fmt(k.vol), k.pc == null && k.mobile == null ? 'PC·모바일 합계' : `PC ${fmt(k.pc)} · 모바일 ${fmt(k.mobile)}`)}
  ${stat('모바일 비중', k.vol && k.mobile != null ? Math.round(k.mobile / k.vol * 100) + '%' : '-', '월간 검색량 기준')}
  ${stat('경쟁 정도', k.clab ?? (k.comp == null ? '-' : k.comp.toFixed(k.comp < 10 ? 2 : 1)), '네이버 광고 경쟁 기준')}
  ${stat('가장 많이 찾는 달', peak ? mon(peak.month) : '-', '최근 흐름 기준')}
  ${stat('연관 키워드', relOf(k).length + '개', esc(k.category))}
  </div><div class="acts">${dealBtn(k.keyword, 'btn main', '관련 핫딜 보기 ↗')}${cartBtn(k.keyword, 1)}</div></div></div>`;
}

function trendBox(k) {
  if (!k.trend.length) return `<div class="box"><h2>검색 트렌드</h2><p class="empty">이 키워드의 트렌드 데이터가 아직 없어요.</p></div>`;
  const hi = k.trend.reduce((a, b) => (b.value > a.value ? b : a)), full = partial(k) ? k.trend.slice(0, -1) : k.trend, lo = full.reduce((a, b) => (b.value < a.value ? b : a)), r = rise(k);
  return `<div class="box"><h2>검색 트렌드</h2><p class="sub">최근 ${k.trend.length}개월 · 가장 높았던 달을 100으로 둔 상대값이에요.</p>
  <div class="chart" data-chart="${esc(k.keyword)}"></div>
  <ul class="facts"><li><b>▲ 최고</b>${mon(hi.month)}</li><li><b>▼ 최저</b>${mon(lo.month)}</li>${r == null ? '' : `<li><b>지난달 대비</b>${r > 0 ? '+' : ''}${r}%</li>`}${partial(k) ? '<li><b>- - -</b>아직 끝나지 않은 달</li>' : ''}</ul>
  <p class="fine" style="margin-top:12px">상대값이라 다른 키워드의 그래프와 높이를 바로 견줄 수는 없어요.</p></div>`;
}
function draw() {
  for (const el of document.querySelectorAll('[data-chart]')) {
    const k = find(el.dataset.chart), W = el.clientWidth, H = 220, L = 34, R = 14, T = 12, B = 32; if (!k || !W) continue;
    const n = k.trend.length, x = (i) => L + (W - L - R) * i / (n - 1), y = (v) => T + (H - T - B) * (1 - v / 100);
    const pts = k.trend.map((t, i) => [x(i), y(t.value)]), solid = partial(k) ? pts.slice(0, -1) : pts, line = (p) => p.map((q) => q.map((v) => v.toFixed(1)).join()).join(' '), step = W < 480 ? 3 : 2;
    el.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(k.keyword)} 월별 검색 흐름: ${k.trend.map((t) => mon(t.month) + ' ' + Math.round(t.value)).join(', ')}">
    <defs><linearGradient id="ga" x2="0" y2="1"><stop stop-color="#5b5bf0" stop-opacity=".2"/><stop offset="1" stop-color="#5b5bf0" stop-opacity="0"/></linearGradient><linearGradient id="gl" gradientUnits="userSpaceOnUse" x1="${L}" x2="${W}"><stop stop-color="#2563eb"/><stop offset="1" stop-color="#7c3aed"/></linearGradient></defs>
    ${[0, 25, 50, 75, 100].map((v) => `<path d="M${L} ${y(v)}H${W - R}" stroke="#e9edf5"/><text x="0" y="${y(v) + 4}">${v}</text>`).join('')}
    <polygon points="${solid[0][0]},${y(0)} ${line(solid)} ${solid.at(-1)[0]},${y(0)}" fill="url(#ga)"/>
    <polyline points="${line(solid)}" fill="none" stroke="url(#gl)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
    ${partial(k) ? `<polyline points="${line(pts.slice(-2))}" fill="none" stroke="#7c3aed" stroke-width="1.6" stroke-dasharray="5 5"/><circle cx="${pts.at(-1)[0]}" cy="${pts.at(-1)[1]}" r="3.5" fill="#fff" stroke="#7c3aed" stroke-width="1.6"/>` : ''}
    ${k.trend.map((t, i) => (i % step ? '' : `<text x="${x(i)}" y="${H - 8}" text-anchor="${i === n - 1 ? 'end' : 'middle'}">${mon(t.month)}</text>`)).join('')}
    <circle class="dot" r="4" fill="#7c3aed" visibility="hidden"/></svg><div class="tip" hidden></div>`;
    const tip = $('.tip', el), dot = $('.dot', el);
    el.onpointermove = el.onpointerdown = (e) => {
      const i = Math.max(0, Math.min(n - 1, Math.round((e.clientX - el.getBoundingClientRect().left - L) / (W - L - R) * (n - 1)))), t = k.trend[i];
      tip.hidden = false; tip.textContent = `${t.month.slice(0, 4)}년 ${mon(t.month)} · ${Math.round(t.value)}`;
      tip.style.left = Math.max(62, Math.min(W - 62, pts[i][0])) + 'px';
      dot.setAttribute('cx', pts[i][0]); dot.setAttribute('cy', pts[i][1]); dot.setAttribute('visibility', 'visible');
    };
    el.onpointerleave = () => { tip.hidden = true; dot.setAttribute('visibility', 'hidden'); };
  }
}

function rows(k) {
  const v = { vol: (r) => r.vol ?? -1, score: (r) => r.score ?? -1 }[S.sort] || ((r) => r.vol ?? -1);
  return relOf(k).filter((r) => (!S.b2b || !r.b2b) && (!S.gold || r.score >= 70)).sort((a, b) => S.dir * (v(a) - v(b)));
}
function relatedInner(k) {
  const list = rows(k), all = relOf(k).length, arrow = (c) => (S.sort === c ? (S.dir < 0 ? ' ↓' : ' ↑') : '');
  const th = (c, t) => `<th scope="col" aria-sort="${S.sort === c ? (S.dir < 0 ? 'descending' : 'ascending') : 'none'}"><button type="button" data-act="sort" data-c="${c}">${t}${arrow(c)}</button></th>`;
  return `<div class="bhead"><div><h2>연관 키워드</h2><p class="sub">전체 ${all}개 중 ${list.length}개를 보고 있어요.</p></div>
  <div class="tools"><label class="check"><input type="checkbox" data-act="b2b" ${S.b2b ? 'checked' : ''}>B2B 연관어 숨기기</label><label class="check"><input type="checkbox" data-act="gold" ${S.gold ? 'checked' : ''}>황금 키워드만 보기</label><button type="button" class="btn" data-act="csv">CSV 내려받기</button></div></div>
  ${list.length ? `<table class="kt"><thead><tr><th scope="col">키워드</th>${th('vol', '월간 검색량')}${th('score', '황금지수')}<th scope="col"><span class="sr">바로 하기</span></th></tr></thead><tbody>
  ${list.map((r) => `<tr><td><a href="${esc(kwUrl(r.keyword))}">${esc(r.keyword)}</a></td><td data-l="월간 검색량">${fmt(r.vol)}</td><td data-l="황금지수">${r.score ?? ''}${pill(r)}</td><td>${cartBtn(r.keyword)} ${dealBtn(r.keyword)}</td></tr>`).join('')}</tbody></table>`
    : `<p class="empty">${all ? '조건에 맞는 연관 키워드가 없어요. 위의 필터를 꺼 보세요.' : '이 키워드의 연관어 데이터가 아직 없어요.'}</p>`}`;
}
const FORM = [['쉼표', (t) => t.join(', ')], ['띄어쓰기', (t) => t.join(' ')], ['해시태그', (t) => t.map((x) => '#' + x.replace(/\s+/g, '')).join(' ')], ['한 줄씩', (t) => t.join('\n')]];
const tagsOf = (k) => [...new Set([...(k.tags.length ? k.tags : [k.keyword]), ...relOf(k).filter((r) => !r.b2b).sort((a, b) => (b.score ?? -1) - (a.score ?? -1)).map((r) => r.keyword)])].slice(0, 10);
const tagInner = (k) => `<div class="bhead"><div><h2>추천 태그</h2><p class="sub">황금지수가 높은 연관어부터 최대 10개를 골랐어요.</p></div><button type="button" class="btn main" data-act="copy">태그 복사</button></div>
  <div class="tools" style="margin-top:14px" role="group" aria-label="태그 형식">${FORM.map(([n], i) => `<button type="button" class="btn" data-act="tag" data-i="${i}" aria-pressed="${S.tag === i}">${n}</button>`).join('')}</div><p class="tagtext">${esc(FORM[S.tag][1](tagsOf(k)))}</p>`;
const relBox = (k) => `<div class="box" id="rel">${relatedInner(k)}</div>`;
const tagBox = (k) => `<div class="box" id="tags">${tagInner(k)}</div>`;

/* ---------- 화면: 첫 화면 ---------- */
let current = null; // 지금 보고 있는 키워드
const searchForm = (q) => `<div class="panel" role="tabpanel"><label class="check"><input type="checkbox" data-act="b2b" ${S.b2b ? 'checked' : ''}>B2B 연관어 숨기기 <small>(도매·제조·납품 등)</small></label>
  <p class="note">연관어에는 사업자끼리 거래할 때 찾는 말도 섞여 있어요. 켜 두면 장보는 사람이 찾는 말만 남아요.</p>
  <form class="search" data-form="kw" role="search"><div class="field"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/></svg><input name="q" list="sug" value="${esc(q)}" placeholder="예: 캡슐세제" aria-label="분석할 키워드" autocomplete="off" maxlength="40"><datalist id="sug"></datalist></div><button class="go">분석</button></form>
  <div class="quick"><span>골라 보기</span>${[...DB.main].filter((k) => k.score != null).sort((a, b) => b.score - a.score).slice(0, 6).map((k) => `<button type="button" class="chip" data-act="pick" data-k="${esc(k.keyword)}">${esc(k.keyword)}</button>`).join('')}</div></div>`;
const idForm = (label) => `<form class="idbox" data-form="blog"><span>blog.naver.com/</span><input name="id" placeholder="아이디" aria-label="네이버 블로그 아이디" autocomplete="off" autocapitalize="off" spellcheck="false" value="${esc(S.blog)}"><button>${label}</button></form>`;
const topHero = (q) => `<section class="hero"><h1>쇼핑·여행·생활 <span>황금 키워드</span>를 한눈에</h1>
  <p class="lead"><b>월간 검색량</b>과 <b>경쟁 정도</b>를 견줘 <b>황금지수</b>로 보여 드려요. 연관 키워드와 추천 태그, 검색 트렌드를 살펴보고 관련 핫딜까지 바로 찾아보세요.</p>
  <div class="tabs" role="tablist"><button type="button" role="tab" data-act="tab" data-t="kw" aria-selected="${S.tab === 'kw'}">키워드 조회</button><button type="button" role="tab" data-act="tab" data-t="blog" aria-selected="${S.tab === 'blog'}">블로그 지수 조회</button></div>
  ${S.tab === 'kw' ? searchForm(q) : `<div class="panel" role="tabpanel">${idForm('조회')}<p class="hint">최근 글이 검색에 얼마나 보이는지 점수와 글 목록으로 정리해 드려요. <a class="link" href="${url('/guide/8')}">점수 읽는 법 →</a></p><p class="note">검색 노출로 어림한 참고 점수이며 네이버의 공식 등급이 아니에요.</p></div>`}</section>`;
const sideIcon = ['<path d="M8 10h16l-2 24H10zM12 10V5h8v5"/><path d="M13 20h6"/>', '<rect x="4" y="12" width="28" height="20" rx="4"/><path d="M12 12c0-6 12-6 12 0M11 20h14"/>', '<path d="M13 4h10v5l3 5v18a3 3 0 0 1-3 3H13a3 3 0 0 1-3-3V14l3-5zM10 20h16"/>'];
const side = () => `<aside class="side" aria-label="핫딜 바로 찾기"><div><div class="cap">핫딜 바로 찾기</div>${[['세탁세제', '빨래하는 날'], ['물티슈', '떨어지기 전에'], ['생수', '무거운 건 문 앞으로']].map(([k, t], i) => `<a class="ad" href="${esc(dealUrl(k))}" ${ext}><svg width="36" height="38" viewBox="0 0 36 38" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" aria-hidden="true">${sideIcon[i]}</svg><small>${t}</small><b>${k} 핫딜 보기</b></a>`).join('')}
  <a class="ad last" href="${DEAL}" ${ext}><b>오늘 올라온 생필품 핫딜</b><small>내시간에에서 모아 보세요</small><span>내시간에 가기 ↗</span></a></div></aside>`;

function popular() {
  const up = DB.main.filter((k) => rise(k) != null).sort((a, b) => rise(b) - rise(a)), top = DB.popular.length ? DB.popular : [...DB.main].sort(byVol);
  const list = (S.pop === 'up' ? up : top).slice(0, 10);
  return `<div class="w768"><h2 class="h2 center">인기 검색어</h2><p class="sub center">누르면 바로 분석해 드려요</p>
  <div class="seg"><button type="button" data-act="pop" data-t="top" aria-pressed="${S.pop === 'top'}">많이 찾는<small>월간 검색량</small></button><button type="button" data-act="pop" data-t="up" aria-pressed="${S.pop === 'up'}">뜨는 중<small>지난달 대비</small></button></div>
  <ol class="rank">${list.map((k, i) => `<li><a href="${esc(url('/?q=' + enc(k.keyword)))}"><i>${i + 1}</i><div><strong>${esc(k.keyword)}</strong><span>${esc(k.category)} · 황금지수 ${k.score ?? '확인 전'}</span></div><em>${S.pop === 'up' ? (rise(k) > 0 ? '+' : '') + rise(k) + '%' : '월 ' + fmt(k.vol)}</em></a></li>`).join('') || '<li class="empty">보여 줄 데이터가 없어요.</li>'}</ol>
  <p class="fine center">${DB.own ? esc(dataLabel()) : '지금 보이는 순위와 숫자는 화면 확인용 예시이며 실제 검색량이 아니에요.'}</p></div>`;
}
const icon = { tag: '<path d="M9 4 7 20M17 4l-2 16M4 9h17M3 15h17"/>', star: '<path d="m12 4 2.4 5 5.6.7-4.100 3.800 1.100 5.500-5-2.800-5 2.800 1.100-5.500L4 9.700 9.600 9z"/>', down: '<path d="M12 4v11m-4-4 4 4 4-4M5 20h14"/>', bag: '<path d="M5 9h14l-1 11H6zM9 9a3 3 0 0 1 6 0"/>' };
const feat = (i, t, p) => `<article class="feat"><span><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">${icon[i]}</svg></span><h3>${t}</h3><p>${p}</p></article>`;
const homeRest = () => {
  const byCat = [...cats()];
  return `<section id="pop">${popular()}</section>
  <section class="line"><div class="wrap"><h2 class="h2">자주 찾는 생필품</h2><p class="sub">누르면 이 화면에서 바로 분석해요.</p>${chips(DB.main.slice(0, 40))}</div></section>
  <section class="line"><div class="wrap"><h2 class="h2">분야별로 찾기</h2><p class="sub">분야마다 황금지수가 높은 키워드를 먼저 골랐어요.</p><ul class="chips">${byCat.flatMap(([, l]) => [...l].sort((a, b) => (b.score ?? -1) - (a.score ?? -1)).slice(0, 4)).map((k) => chip(k.keyword)).join('')}<li><a class="chip" href="${url('/category')}">분야 전체 보기 →</a></li></ul></div></section>
  <section><div class="wrap"><h2 class="h2 center">찾고, 고르고, 핫딜까지 이어서</h2><div class="feats">
  ${feat('tag', '추천 태그', '연관어로 만든 태그를 네 가지 모양으로 한 번에 복사해요.')}${feat('star', '황금 키워드만 보기', '찾는 사람은 많고 글은 적은 키워드만 남겨서 볼 수 있어요.')}${feat('down', 'CSV 내려받기', '화면에 보이는 목록을 그대로 저장해 엑셀에서 열어요.')}${feat('bag', '비교 바구니', '관심 키워드를 담아 나란히 비교해요. 이 브라우저에만 저장돼요.')}</div></div></section>
  <section class="line prose"><div class="w768"><h2 class="h2">내시간에를 위한 생필품 키워드 도구</h2><p>세제, 휴지, 생수처럼 자주 사는 물건을 사람들이 어떤 말로 찾는지 살펴보는 도구예요. 키워드 하나를 넣으면 검색량과 블로그 글의 양을 견줘 100점 만점의 황금지수로 정리해 드려요.</p><p>연관 키워드에서 더 좁은 말을 고르고, 트렌드로 많이 찾는 때를 확인한 다음, 관련 핫딜 버튼으로 내시간에의 상품까지 이어서 볼 수 있어요.</p><p>${DB.own ? '지금 숫자는 운영자가 넣어 둔 데이터 파일에서 읽어 왔어요. 비어 있는 값은 짐작하지 않고 ‘확인 전’으로 표시해요.' : '지금 숫자는 화면을 확인하기 위한 예시예요. 실제 데이터 파일을 넣으면 그 숫자로 바뀌어요.'}</p></div></section>`;
};
function missing(q) {
  const n = norm(q), like = [...DB.map.values()].filter((k) => { const a = norm(k.keyword); return a.includes(n) || n.includes(a); }).sort(byVol).slice(0, 8);
  return `<div class="box"><h2>‘${esc(q)}’ ${ALL ? '데이터가 아직 없어요' : '숫자를 불러오는 중이에요'}</h2><p class="say">${ALL ? '검색이 아주 적은 말이거나 아직 받지 않은 키워드예요. 다루는 키워드는 매일 늘어나요. 아래에서 이어서 찾아보세요.' : '잠시만 기다려 주세요.'}</p><div class="acts">${dealBtn(q, 'btn main', '관련 핫딜 보기 ↗')}<a class="btn" href="${esc(naver(q))}" ${ext}>네이버 블로그에서 보기 ↗</a></div>${like.length ? `<p class="sub" style="margin-top:20px">비슷한 키워드</p>${chips(like)}` : ''}</div>`;
}
const status = (link) => `<span class="status">${esc(dataLabel())}${link ? ` · ${link}` : ''}</span>`;
function results(q) {
  const k = find(q); current = k || null;
  const sec = (h) => `<div class="s2"><div class="wrap">${h}</div></div>`;
  return `<div id="result"><div class="s1"><div class="wrap"><div style="margin-bottom:12px">${status()}</div>${k ? hero(k, 'h2') : missing(q)}</div></div>${k ? sec(relBox(k)) + sec(tagBox(k)) + sec(trendBox(k)) : ''}</div>`;
}
const home = (q) => { const body = topHero(q) + (S.tab === 'blog' ? blogBody() : (q ? results(q) : '') + homeRest()); return ['', `<div class="home">${side()}<div class="body">${body}</div></div>`]; };

/* ---------- 화면: 상세·분야 ---------- */
function detail(q) {
  const k = find(q); current = k || null;
  const crumbs = `<div class="wrap crumbs"><nav aria-label="현재 위치"><a href="${url('/')}">홈</a><span>/</span><a href="${url('/category')}">분야</a>${k ? `<span>/</span><a href="${url('/category')}">${esc(k.category)}</a>` : ''}<span>/</span><span aria-current="page">${esc(k?.keyword ?? q)}</span></nav>${status(`<a class="link" href="${esc(url('/?q=' + enc(q)))}">분석 화면에서 보기</a>`)}</div>`;
  if (!k) return [q, crumbs + `<div class="wrap s1" style="padding-bottom:48px"><h1 class="sr">${esc(q)}</h1>${missing(q)}</div>`];
  const say = [k.vol == null ? '월간 검색량은 아직 확인되지 않았어요.' : `한 달에 약 ${fmt(k.vol)}번 찾는 키워드예요.${k.vol && k.mobile != null ? ` 그중 ${Math.round(k.mobile / k.vol * 100)}%가 휴대폰에서 나왔어요.` : ''}`,
    k.docs == null ? (k.clab ? `네이버 광고 경쟁은 ‘${k.clab}’ 수준이라 황금지수는 ${k.score}점, ‘${grade(k)[1]}’ 단계예요.` : '') : `블로그 글은 약 ${fmt(k.docs)}건이에요.${k.comp ? ` 검색 한 번당 글이 ${k.comp.toFixed(k.comp < 10 ? 2 : 1)}건꼴이라 황금지수는 ${k.score}점, ‘${grade(k)[1]}’ 단계예요.` : ''}`];
  if (k.trend.length) { const v = k.trend.slice(0, partial(k) ? -1 : undefined).map((t) => t.value), gap = Math.max(...v) - Math.min(...v); say.push(gap > 40 ? '철에 따라 찾는 정도가 크게 달라져요. 많이 찾는 달보다 한두 달 먼저 준비해 보세요.' : '한 해 내내 비교적 고르게 찾는 편이에요.'); }
  const near = relOf(k).filter((r) => !S.b2b || !r.b2b).slice(0, 8), same = (cats().get(k.category) || []).filter((x) => x !== k);
  return [k.keyword, `${crumbs}<section class="wrap s1">${hero(k)}</section>
  <section class="wrap s2" style="padding-bottom:32px"><div class="box"><h2>${esc(k.keyword)} 한눈에 읽기</h2>${say.filter(Boolean).map((s) => `<p class="say">${s}</p>`).join('')}<p class="fine" style="margin-top:12px">이 페이지의 숫자로 자동 정리한 글이에요. 참고용으로 봐 주세요.</p></div></section>
  ${near.length ? `<section class="line"><div class="wrap"><h2 class="h2">함께 찾는 키워드</h2><p class="sub">‘${esc(k.keyword)}’에서 이어지는 말들이에요.</p>${chips(near)}</div></section>` : ''}
  <section class="wrap s2">${trendBox(k)}</section><section class="wrap s2">${relBox(k)}</section><section class="wrap s2">${tagBox(k)}</section>
  <div class="wrap s2"><a class="out" href="${esc(naver(k.keyword))}" ${ext}><i>글</i><span>네이버 블로그에서 ‘${esc(k.keyword)}’ 글 보기</span>↗</a></div>
  ${same.length ? `<section class="line"><div class="wrap"><h2 class="h2">같은 분야의 다른 키워드</h2><p class="sub">${esc(k.category)} 분야에 있어요.</p>${chips(same)}</div></section>` : ''}
  <div class="wrap s2" style="padding-bottom:48px"><details class="box" style="padding:16px 20px"><summary style="font-size:13px">숫자를 어떻게 읽나요?</summary><p class="say" style="font-size:13px">검색량과 경쟁 정도는 네이버 검색광고 키워드 도구 값 그대로예요. 황금지수는 경쟁 정도로 매긴 추정치이고, 트렌드는 가장 높은 달을 100으로 둔 상대값이에요.</p></details></div>`];
}
const category = () => ['분야별 키워드', `<section><div class="wrap"><h1 class="h2" style="font-size:30px;line-height:36px;font-weight:300">분야별 키워드</h1><p class="sub">${esc(dataLabel())} · 키워드 ${DB.main.length}개</p>${[...cats()].map(([c, l]) => `<h2 class="h2" style="margin-top:32px">${esc(c)}</h2>${chips(l)}`).join('')}</div></section>`];

/* ---------- 화면: 블로그 지수 ---------- */
const CAUSE = [['같은 주제의 글이 너무 많아요', '넓은 단어 하나보다 용량, 용도, 상황을 붙인 구체적인 제목으로 바꿔 보세요.'], ['다른 글과 제목이 거의 같아요', '직접 써 본 기간이나 비교한 기준처럼 내 글에만 있는 내용을 제목에 담아 보세요.'], ['내 글끼리 제목이 겹쳐요', '비슷한 글은 하나로 모으고, 새 글에는 달라진 점을 앞에 적어 보세요.'], ['제목만 보고 내용을 알기 어려워요', '‘오늘의 기록’ 대신 어떤 물건의 무엇을 다뤘는지 적으면 찾기 쉬워져요.'], ['같은 단어나 기호를 되풀이했어요', '핵심 단어는 한 번이면 충분해요. 특수문자와 반복되는 말을 덜어 내세요.'], ['올린 지 얼마 안 됐어요', '검색에 반영되기까지 시간이 걸릴 수 있어요. 하루 이틀 뒤 다시 확인해 보세요.']];
const WHOLE = [['거의 모든 글이 보이지 않아요', '블로그 공개 설정과 검색 허용 설정을 먼저 확인하고, 네이버 고객센터에 문의해 보세요.'], ['최근 글부터 보이지 않아요', '그 무렵 글의 주제, 올리는 빈도, 링크 사용이 달라졌는지 돌아보세요.']];
const FAQ_BLOG = [['블로그 지수는 무엇인가요?', '최근 글이 검색에 얼마나 잘 보이는지를 100점 만점으로 어림한 값이에요. 보이는 글의 비율을 가장 크게 보고, 순위와 최근 활동을 더해요.'], ['네이버의 공식 점수인가요?', '아니에요. 네이버는 블로그 등급을 공개하지 않아요. 흐름을 살피는 참고값으로만 써 주세요.'], ['점수는 어떻게 계산하나요?', '보이는 글의 비율 70점, 보이는 글의 순위 20점, 최근 4주 동안 올린 글 10점을 더해요.'], ['내 블로그는 왜 예시로 나오나요?', '이 페이지는 네이버에 직접 접속하지 않아요. 운영자가 데이터 파일에 넣어 둔 블로그만 실제 결과로 보여 드려요.'], ['글이 안 보이면 지워야 하나요?', '바로 지울 필요는 없어요. 제목을 구체적으로 다듬고 며칠 지켜본 뒤 판단해 보세요.']];
const acc = (l, cls = 'acc', open) => `<div class="${cls}">${l.map(([q, a], i) => `<details ${open && !i ? 'open' : ''}><summary>${q}</summary><p>${a}</p></details>`).join('')}</div>`;
function blogResult() {
  if (!S.blog) return '';
  const own = DB.blogs.find((b) => norm(b?.id) === norm(S.blog)), b = own || sample().blogs[0], real = own && DB.own;
  const posts = (Array.isArray(b.posts) ? b.posts : []).map((p) => ({ title: String(p.title || ''), date: String(p.date || ''), rank: num(p.rank) || null })).slice(0, 20);
  const seen = posts.filter((p) => p.rank), base = Date.parse((real && DB.date) || '2026-12-30') || Date.now();
  const month = posts.filter((p) => { const d = (base - Date.parse(p.date)) / 864e5; return d >= 0 && d <= 28; }).length, share = posts.length ? seen.length / posts.length : 0;
  const pos = seen.length ? seen.reduce((s, p) => s + (p.rank <= 3 ? 1 : p.rank <= 10 ? 0.7 : 0.3), 0) / seen.length : 0;
  const score = Math.round(share * 70 + pos * 20 + Math.min(month / 4, 1) * 10), lv = score >= 85 ? '아주 좋음' : score >= 70 ? '좋음' : score >= 50 ? '보통' : score >= 30 ? '주의' : '점검 필요';
  return `<div id="blogres">${real ? '' : `<p class="warn">‘${esc(S.blog)}’의 실제 데이터가 없어 <b>예시 결과</b>를 보여 드려요. 아래 점수와 글은 이 블로그의 것이 아니에요.</p>`}
  <div class="box" style="margin-top:12px"><h2>${real ? esc(b.id) + ' 블로그 지수' : '예시 블로그 지수'}</h2>${posts.length ? `<div class="score"><b>${score}</b><p><span class="pill mid">${lv}</span><br>최근 글 ${posts.length}개 중 ${seen.length}개가 검색에 보여요. 최근 4주 동안 ${month}개를 올렸어요.</p></div>
  <ul class="posts">${posts.map((p) => `<li><span>${esc(p.title)}<small>${esc(p.date)}</small></span><span class="pill ${p.rank ? (p.rank <= 10 ? 'gold' : 'mid') : 'full'}">${p.rank ? p.rank + '위' : '안 보임'}</span></li>`).join('')}</ul>` : '<p class="empty">글 목록이 비어 있어요.</p>'}</div></div>`;
}
const blogBody = () => `<div class="blog w860" style="box-sizing:content-box">${blogResult()}
  <section><h2>무엇을 살펴보나요</h2><div class="g2">${[['보이는 비율', '최근 글 가운데 검색에 나오는 글이 얼마나 되는지 봐요.'], ['검색 순위', '보이는 글이 3위, 10위, 그 아래 중 어디쯤인지 봐요.'], ['글 올리는 흐름', '최근 4주 동안 올린 글의 수를 세어요.'], ['글마다 상태', '글 하나하나의 순위를 목록으로 보여 드려서, 손볼 글을 바로 고를 수 있어요.']].map(([a, b]) => `<div class="mini"><b>${a}</b><p>${b}</p></div>`).join('')}</div></section>
  <section><h2>글이 안 보일 때 살펴볼 점</h2><p class="txt">글이 검색에서 빠지는 까닭은 공개되지 않아요. 아래는 확정된 원인이 아니라 먼저 점검해 볼 만한 것들이에요.</p><h3>글 하나씩 볼 때 <small>눌러서 해 볼 일 보기</small></h3>${acc(CAUSE)}<h3>블로그 전체를 볼 때 <small>눌러서 해 볼 일 보기</small></h3>${acc(WHOLE)}
  <a class="more" href="${url('/guide/8')}"><span>점수를 읽는 순서는 <b>가이드 8편, 블로그 지수 읽는 법</b>에 정리해 두었어요.</span><span>→</span></a></section>
  <section><h2>알아 두실 점</h2><ul class="dots"><li>블로그 지수는 추정값이며 네이버의 공식 등급이 아니에요.</li><li>데이터 파일에 없는 블로그는 예시 결과로 보여 드리고, 그때마다 예시라고 표시해요.</li><li>입력한 아이디는 어디에도 보내지 않고 이 화면에서만 써요.</li></ul></section>
  <section><h2>자주 묻는 질문</h2>${acc(FAQ_BLOG, 'faq', true)}</section></div>`;
const blog = () => ['블로그 지수', `<section class="bhero"><h1>내 블로그 지수 살펴보기</h1><p>블로그 아이디를 넣으면 최근 글이 검색에 얼마나 보이는지 정리해 드려요.</p><p style="font-size:12px;line-height:16px;margin-top:6px">검색 노출로 어림한 참고 점수이며 네이버의 공식 등급이 아니에요.</p>${idForm('확인')}<p style="font-size:12px;line-height:16px">blog.naver.com 주소를 통째로 붙여 넣어도 돼요.</p></section>${blogBody()}`];

/* ---------- 화면: 가이드 ---------- */
const FAQ = [['황금지수가 높으면 무조건 좋은가요?', '아니에요. 검색량이 아주 적어도 글이 거의 없으면 점수가 높게 나와요. 월간 검색량을 함께 보세요.'], ['지금 보이는 숫자는 진짜인가요?', '데이터 파일을 넣기 전에는 모두 예시 숫자예요. 결과 위쪽의 표시가 ‘예시 데이터’인지 확인해 주세요.'], ['비교 바구니는 어디에 저장되나요?', '지금 쓰는 브라우저에만 저장돼요. 다른 기기와는 이어지지 않고, 방문 기록을 지우면 함께 사라질 수 있어요.'], ['찾는 키워드가 안 나와요.', '데이터에 없는 키워드는 숫자를 비워 둬요. 그래도 관련 핫딜 버튼은 쓸 수 있어요.'], ['CSV가 엑셀에서 깨지지 않나요?', '한글이 바로 보이도록 저장해요. 파일을 두 번 눌러 열면 돼요.']];
const GUIDE = [
  ['황금 키워드가 뭔가요', () => `<p>찾는 사람은 많은데 경쟁은 아직 낮은 키워드를 말해요. 같은 물건이라도 어떤 말로 부르느냐에 따라 경쟁이 크게 달라져요.</p><div class="formula">경쟁 낮음 80점 · 중간 55점 · 높음 30점<small>네이버 검색광고 키워드 도구가 알려 주는 경쟁 정도로 매겨요.</small></div><h3>세 단계로 나눠 봐요</h3><table class="gt"><thead><tr><th>단계</th><th>점수</th><th>뜻</th></tr></thead><tbody><tr><td><span class="pill gold">황금</span></td><td>70 이상</td><td>경쟁이 낮아 먼저 다뤄 볼 만해요</td></tr><tr><td><span class="pill mid">보통</span></td><td>45~69</td><td>세부 키워드와 함께 노려요</td></tr><tr><td><span class="pill full">포화</span></td><td>44 이하</td><td>더 좁은 말부터 시작해요</td></tr></tbody></table>`],
  ['검색량과 경쟁 정도 읽기', () => `<h3>검색량은 필요의 크기</h3><p>월간 검색량은 최근 30일 동안 PC와 휴대폰에서 찾은 횟수예요. 사람들이 얼마나 필요로 하는지를 보여 줘요.</p><h3>경쟁 정도는 붐비는 정도</h3><p>네이버 광고에서 이 키워드를 노리는 곳이 얼마나 많은지를 낮음·중간·높음으로 보여 줘요.</p><div class="quote">숫자 하나만 보지 말고, 둘을 나란히 놓고 보세요.</div><h3>이 숫자로는 알 수 없는 것</h3><ul><li>찾은 사람이 실제로 샀는지는 나오지 않아요.</li><li>먼저 올라온 글이 얼마나 알찬지도 나오지 않아요. 상위 글 몇 개는 직접 읽어 보세요.</li><li>모바일 비중이 높다면 사진과 문단을 휴대폰 화면에 맞춰 짧게 나누는 편이 좋아요.</li></ul>`],
  ['연관 키워드 고르는 법', () => `<h3>좁은 말부터 살펴보세요</h3><p>물건 이름에 용량, 용도, 상황이 붙을수록 사려는 마음이 또렷해져요. 표에서 황금지수로 정렬하면 이런 말을 빨리 찾을 수 있어요.</p><h3>B2B 연관어는 숨겨 두세요</h3><p>도매, 제조, 납품처럼 사업자가 찾는 말은 생필품을 사려는 사람과 목적이 달라요. 필요할 때만 필터를 꺼서 확인하세요.</p><h3>고르는 순서</h3><ul><li>황금 키워드만 보기를 켜서 후보를 줄여요.</li><li>월간 검색량이 너무 적은 말은 빼요.</li><li>내가 실제로 소개할 수 있는 물건인지 마지막으로 확인해요.</li></ul>`],
  ['트렌드로 때 맞추기', () => `<h3>그래프 읽기</h3><p>트렌드 그래프는 가장 많이 찾은 달을 100으로 두고 나머지를 견준 그림이에요. 높이가 같아도 실제 검색 횟수는 키워드마다 달라요.</p><h3>준비하는 때</h3><ul><li>철을 타는 물건은 많이 찾는 달보다 한두 달 먼저 준비해요.</li><li>고르게 찾는 물건은 가격이 내려간 때에 맞춰 소개해요.</li><li>점선은 아직 끝나지 않은 달이라 낮게 보일 수 있어요.</li></ul>`],
  ['태그와 제목에 쓰기', () => `<h3>태그 복사하기</h3><p>추천 태그는 쉼표, 띄어쓰기, 해시태그, 한 줄씩의 네 가지 모양으로 복사할 수 있어요. 올릴 곳에 맞는 모양을 고르세요.</p><h3>제목 다듬기</h3><p>제목에는 가장 중요한 말 하나를 앞에 두고, 직접 확인한 정보를 이어 적어 보세요. 상관없는 태그는 빼는 편이 읽는 사람에게 친절해요.</p><table class="gt"><thead><tr><th>아쉬운 제목</th><th>이렇게 바꿔요</th></tr></thead><tbody><tr><td>세제 추천</td><td>드럼세탁기용 캡슐세제, 석 달 써 본 기록</td></tr><tr><td>물티슈 물티슈 특가</td><td>캡형 물티슈 100매, 장당 가격 비교</td></tr></tbody></table>`],
  ['핫딜과 이어서 보기', () => `<h3>버튼 하나로 이동</h3><p>모든 키워드 옆에는 관련 핫딜 버튼이 있어요. 누르면 내시간에에서 그 키워드로 찾은 결과가 새 창에 열려요.</p><div class="quote">많이 찾는 때와 가격이 내려간 때가 겹치면, 소개하기 가장 좋은 순간이에요.</div><h3>결과가 없을 때</h3><p>연관어가 너무 길면 핫딜이 안 나올 수 있어요. 그럴 때는 ‘세탁세제’처럼 짧은 물건 이름의 핫딜 버튼을 눌러 보세요.</p>`],
  ['비교 바구니와 CSV', () => `<h3>나란히 견주기</h3><p>담기 버튼을 누르면 오른쪽 아래에 비교 바구니가 생겨요. 최대 20개까지 담아 검색량, 황금지수를 나란히 볼 수 있어요.</p><h3>파일로 남기기</h3><p>CSV 내려받기는 지금 켜 둔 필터와 정렬 그대로 저장해요.</p>`],
  ['블로그 지수 읽는 법', () => `<h3>점수보다 글 목록부터</h3><p>점수보다 먼저 보이지 않는 글이 어떤 글인지 살펴보세요. 한두 개만 빠졌다면 제목을 다듬고, 최근 글이 모두 빠졌다면 블로그 설정부터 확인하세요.</p><h3>점수가 매겨지는 방식</h3><table class="gt"><thead><tr><th>살펴보는 것</th><th>배점</th></tr></thead><tbody><tr><td>검색에 보이는 글의 비율</td><td>70점</td></tr><tr><td>보이는 글의 순위</td><td>20점</td></tr><tr><td>최근 4주 동안 올린 글</td><td>10점</td></tr></tbody></table>`],
  ['내 데이터로 바꾸기', () => `<p>사이트 파일이 있는 폴더에 <code>keywords.json</code> 파일을 넣으면 예시 대신 그 숫자를 읽어요. 파일을 지우면 다시 예시로 돌아가요.</p><pre>${esc(`{
  "updatedAt": "2026-12-30",
  "keywords": [{
    "keyword": "물티슈",
    "category": "화장지·위생",
    "pc": 9800,
    "mobile": 64200,
    "docs": 512000,
    "trend": [
      { "month": "2026-11", "value": 78 },
      { "month": "2026-12", "value": 62 }
    ],
    "related": [
      { "keyword": "캡형물티슈", "pc": 620,
        "mobile": 5100, "docs": 4300 }
    ]
  }]
}`)}</pre><ul><li>꼭 필요한 것은 <code>keyword</code> 하나예요. 모르는 값은 빼면 ‘확인 전’으로 보여요.</li><li>사업자용 연관어에는 <code>"b2b": true</code>를 붙이면 필터로 숨길 수 있어요.</li><li>인기 검색어 순서는 <code>popular</code>, 블로그 결과는 <code>blogs</code>에 넣어요.</li></ul><p><a class="link" href="${ROOT}keywords.example.json" download>파일 형식 예시 내려받기</a></p>`],
  ['자주 묻는 질문', () => acc(FAQ, 'faq', true)],
];
const two = (i) => String(i + 1).padStart(2, '0');
const guide = () => ['가이드', `<div class="ghero"><div class="wrap"><div class="k">가이드</div><div class="pills"><span class="pill mid">생필품</span><span class="pill gold">황금 키워드</span><span class="pill mid">블로그 지수</span></div><h1>내시간에 키워드 가이드</h1><p>숫자를 읽는 법부터 핫딜로 이어 보는 법까지, 처음 쓰는 분도 차례로 따라올 수 있게 짧게 나눠 적었어요.</p></div></div>
  <div class="gmain"><aside class="toc"><div class="cap">가이드 ${GUIDE.length}편</div><nav aria-label="가이드 차례"><ol>${GUIDE.map(([t], i) => `<li><a href="${url('/guide/' + (i + 1))}"><i>${two(i)}</i>${t}</a></li>`).join('')}</ol></nav></aside>
  <div>${GUIDE.map(([t, f], i) => `<article class="gart" id="g${i + 1}"><h2><span>가이드 ${two(i)}</span>${t}</h2>${f()}</article>`).join('')}
  <div class="gcta"><h2>키워드 하나로 시작해 보세요</h2><p>가입 없이 바로 살펴볼 수 있어요.</p><a class="btn" href="${url('/')}">키워드 분석하기</a></div></div></div>`];

/* ---------- 바닥글·바구니 ---------- */
function footer() {
  $('#foot').innerHTML = `<div class="wrap"><div class="ft">${$('.kwh .kwlogo').outerHTML.replaceAll('lg', 'lf').replaceAll('width="32" height="32" viewBox', 'width="26" height="26" viewBox')}<nav aria-label="바닥글 메뉴"><a href="${url('/guide/10')}">자주 묻는 질문</a><a href="${url('/blog')}">블로그 지수</a><a href="${url('/guide')}">가이드</a><a href="${DEAL}" ${ext}>내시간에 핫딜 ↗</a></nav></div>
  <div class="catbox"><nav class="cats" aria-label="분야별 키워드"><span>분야별 키워드</span>${[...cats().values()].map((l) => `<a href="${esc(kwUrl(l[0].keyword))}">${esc(l[0].keyword)}</a>`).join('')}<a class="link" href="${url('/category')}">전체 보기 →</a></nav></div>
  <p class="src">${DB.own ? `데이터: ${esc(DB.source || '직접 넣은 데이터')}${DB.date ? ' · ' + esc(DB.date) + ' 기준' : ''}` : '데이터: 화면 확인용 예시 (실제 검색량이 아니에요)'}</p>
  <p>황금지수와 블로그 지수는 추정값이며 네이버의 공식 지표가 아니에요. 네이버와 제휴하거나 네이버가 운영하는 서비스가 아니에요. 확인되지 않은 값은 ‘확인 전’으로 표시해요.</p><p>© 2026 내시간에</p></div>`;
}
function fab() { const f = $('#fab'); f.hidden = !basket.length; f.textContent = `비교 바구니 ${basket.length}`; }
function setBasket(b) {
  basket = b; store.set('nsk.basket', b); fab();
  for (const el of document.querySelectorAll('[data-act=cart]')) { const on = b.includes(el.dataset.k); el.setAttribute('aria-pressed', on); el.textContent = cartText(on, el.dataset.long); }
}
function paintBasket() {
  const d = $('#dlg');
  d.innerHTML = `<div class="bhead"><div><h2 class="h2" id="dlgt">비교 바구니</h2><p class="sub">${basket.length}개 담김 · 이 브라우저에만 저장돼요. ${esc(dataLabel())}</p></div><div class="tools">${basket.length ? '<button type="button" class="btn" data-act="bcsv">CSV 내려받기</button><button type="button" class="btn" data-act="clear">모두 비우기</button>' : ''}<button type="button" class="btn main" data-act="close">닫기</button></div></div>
  ${basket.length ? `<table class="kt"><thead><tr><th scope="col">키워드</th><th scope="col">월간 검색량</th><th scope="col">황금지수</th><th scope="col"><span class="sr">바로 하기</span></th></tr></thead><tbody>${basket.map((n) => { const k = find(n) || entry(n); return `<tr><td><a href="${esc(kwUrl(n))}">${esc(n)}</a></td><td data-l="월간 검색량">${fmt(k.vol)}</td><td data-l="황금지수">${k.score ?? ''}${pill(k)}</td><td><button type="button" class="btn" data-act="out" data-k="${esc(n)}" aria-label="${esc(n)} 빼기">빼기</button> ${dealBtn(n)}</td></tr>`; }).join('')}</tbody></table>` : '<p class="empty">바구니가 비어 있어요. 키워드 옆의 담기 버튼을 눌러 보세요.</p>'}`;
}
let toastT;
function toast(m) { const t = $('#toast'), d = $('#dlg'); (d.open ? d : document.body).append(t); t.textContent = m; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2200); }
function csv(name, list) {
  const cell = (v) => { let s = String(v ?? ''); if (typeof v === 'string' && /^[=+\-@\t\r]/.test(s)) s = "'" + s; return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const data = [['키워드', '분야', 'PC 검색량', '모바일 검색량', '월간 검색량', '경쟁 정도', '황금지수', '단계', 'B2B', '데이터', '관련 핫딜'], ...list.map((k) => [k.keyword, k.category, k.pc, k.mobile, k.vol, k.clab ?? (k.comp == null ? '' : +k.comp.toFixed(3)), k.score, grade(k)[1], k.b2b ? '예' : '아니요', dataLabel(), dealUrl(k.keyword)])];
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + data.map((r) => r.map(cell).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' }));
  a.download = name.replace(/[\\/:*?"<>|]/g, '_') + '.csv'; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); toast('CSV 파일을 내려받았어요');
}
async function copy(text) {
  try { await navigator.clipboard.writeText(text); return true; } catch {
    const t = document.createElement('textarea'); t.value = text; t.style.cssText = 'position:fixed;opacity:0'; document.body.append(t); t.select();
    let ok = false; try { ok = document.execCommand('copy'); } catch { /* 복사 불가 */ } t.remove(); return ok;
  }
}

/* ---------- 주소와 화면 연결 ---------- */
const route = () => (location.hash.startsWith('#/') ? location.hash.slice(1) : START);
const dec = (s) => { try { return decodeURIComponent(s); } catch { return s; } };
function render(keep) {
  const r = route(), [path, qs] = r.split('?'), p = path.split('/').filter(Boolean).map(dec), q = (new URLSearchParams(qs).get('q') || '').trim().slice(0, 40);
  current = null; let v, nav = '/';
  if (p[0] === 'blog') { v = blog(); nav = '/blog'; } else if (p[0] === 'guide') { v = guide(); nav = '/guide'; }
  else if (p[0] === 'category') { v = category(); nav = ''; }
  else if (p[0] === 'keyword') { nav = ''; v = p[1] ? detail(p[1]) : ['키워드 분석', topHero('') + (S.tab === 'blog' ? blogBody() : '')]; }
  else { if (q) S.tab = 'kw'; v = home(q); }
  if ($('#dlg').open && !keep) $('#dlg').close();
  $('#app').innerHTML = v[1]; $('#app').className = p[0] === 'blog' || p[0] === 'guide' ? 'p-' + p[0] : '';
  document.title = (v[0] || (q ? q + ' 분석' : '생필품 키워드 분석')) + ' | 내시간에 키워드';
  for (const a of document.querySelectorAll('.kwh nav a')) a.dataset.go === nav ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
  draw();
  if (keep) return;
  if (q && !p[0]) { const f = $('#app form') || $('#result'); if (f && f.getBoundingClientRect().top < (document.querySelector('header.top')?.offsetHeight || 0) || (f && f.getBoundingClientRect().top > innerHeight * 0.5)) scrollTo({ top: scrollY + f.getBoundingClientRect().top - ((document.querySelector('header.top')?.offsetHeight || 0) + 16) }); return; } // 검색해도 화면을 넘기지 않고 검색창 바로 아래에 결과
  const to = p[0] === 'guide' && p[1] ? $('#g' + parseInt(p[1], 10)) : null;
  if (to) to.scrollIntoView(); else scrollTo(0, 0);
}
function go(p) { const h = url(p); if (ROOT || location.hash !== '#' + p) location.href = h; else render(); }
const refresh = () => { if (!current) return; const r = $('#rel'), t = $('#tags'); if (r) r.innerHTML = relatedInner(current); if (t) t.innerHTML = tagInner(current); };
const refocus = (sel) => $(sel)?.focus({ preventScroll: true });

const ACT = {
  pick(el) { go('/?q=' + enc(el.dataset.k)); },
  tab(el) { S.tab = el.dataset.t; render(true); refocus(`[data-act=tab][data-t=${S.tab}]`); },
  pop(el) { S.pop = el.dataset.t; $('#pop').innerHTML = popular(); refocus(`[data-act=pop][data-t=${S.pop}]`); },
  sort(el) { const c = el.dataset.c; if (S.sort === c) S.dir *= -1; else { S.sort = c; S.dir = -1; } refresh(); refocus(`[data-act=sort][data-c=${c}]`); },
  tag(el) { S.tag = +el.dataset.i; refresh(); refocus(`[data-act=tag][data-i="${S.tag}"]`); },
  async copy() { toast(await copy(FORM[S.tag][1](tagsOf(current))) ? '태그를 복사했어요' : '복사하지 못했어요. 글자를 길게 눌러 복사해 주세요'); },
  csv() { csv(`키워드_${current.keyword}_${DB.date || '목록'}`, [current, ...rows(current)]); },
  bcsv() { csv('비교바구니', basket.map((n) => find(n) || entry(n))); },
  cart(el) {
    const k = el.dataset.k;
    if (basket.includes(k)) { setBasket(basket.filter((x) => x !== k)); toast('바구니에서 뺐어요'); } else if (basket.length >= 20) toast('20개까지 담을 수 있어요'); else { setBasket([...basket, k]); toast('비교 바구니에 담았어요'); }
  },
  basket() { paintBasket(); $('#dlg').showModal(); },
  out(el) { setBasket(basket.filter((x) => x !== el.dataset.k)); paintBasket(); refocus('#dlg [data-act=close]'); },
  clear() { setBasket([]); paintBasket(); refocus('#dlg [data-act=close]'); },
  close() { $('#dlg').close(); },
};
document.addEventListener('click', (e) => {
  if (e.target === $('#dlg')) return $('#dlg').close();
  const link = e.target.closest('a[href*="#/"]');
  if (link && !e.ctrlKey && !e.metaKey && link.href === location.href) { e.preventDefault(); return render(); }
  const el = e.target.closest('button[data-act]'); if (el) ACT[el.dataset.act]?.(el);
});
document.addEventListener('change', (e) => {
  const a = e.target.dataset.act; if (a !== 'b2b' && a !== 'gold') return;
  if (a === 'b2b') { S.b2b = e.target.checked; store.set('nsk.hideB2B', S.b2b); for (const x of document.querySelectorAll('[data-act=b2b]')) x.checked = S.b2b; } else S.gold = e.target.checked;
  const inRel = e.target.closest('#rel'); refresh(); if (inRel) refocus(`#rel [data-act=${a}]`);
});
document.addEventListener('input', (e) => {
  if (e.target.name !== 'q') return; const n = norm(e.target.value);
  $('#sug').innerHTML = n ? [...DB.map.values()].filter((k) => norm(k.keyword).includes(n)).sort(byVol).slice(0, 8).map((k) => `<option value="${esc(k.keyword)}">`).join('') : '';
});
document.addEventListener('keydown', (e) => { if (/^Arrow(Left|Right)$/.test(e.key) && e.target.dataset?.act === 'tab') $(`[data-act=tab]:not([data-t=${S.tab}])`).click(); });
document.addEventListener('submit', (e) => {
  e.preventDefault(); const f = e.target;
  if (f.dataset.form === 'kw') { const q = f.q.value.trim(); if (!q) { f.q.focus(); return toast('키워드를 입력해 주세요'); } return go('/?q=' + enc(q)); }
  const raw = f.elements.id.value.trim(), id = (/[?&]blogId=([\w-]+)/i.exec(raw)?.[1] || raw.replace(/^(https?:\/\/)?(m\.)?blog\.naver\.com\//i, '').split(/[/?#]/)[0]);
  if (!/^[\w-]{2,30}$/.test(id)) { f.elements.id.focus(); return toast('블로그 아이디를 영문과 숫자로 입력해 주세요'); }
  S.blog = id; render(true); $('#blogres').scrollIntoView({ block: 'start' });
});
addEventListener('hashchange', () => render());
addEventListener('storage', (e) => { if (e.key === 'nsk.basket') { const b = store.get('nsk.basket', []); if (Array.isArray(b)) { basket = b.filter((x) => typeof x === 'string').slice(0, 20); setBasketView(); } } });
const setBasketView = () => { fab(); refresh(); if ($('#dlg').open) paintBasket(); };
let rs; addEventListener('resize', () => { cancelAnimationFrame(rs); rs = requestAnimationFrame(draw); });

(async () => {
  let bad = false;
  try {
    const r = await fetch(ROOT + 'keywords.json', { cache: 'no-cache' });
    if (r.ok && !/html/i.test(r.headers.get('content-type') || '')) { bad = true; const j = JSON.parse((await r.text()).replace(/^\ufeff/, '')); if (!Array.isArray(j.keywords)) throw 0; const db = load(j, true); if (!db.main.length) throw 0; DB = db; bad = false; }
  } catch { /* 파일이 없거나 읽을 수 없으면 예시 데이터 */ }
  DB ||= load(sample(), false);
  footer(); fab(); render();
  fetch(ROOT + 'all.json').then((r) => (r.ok ? r.json() : null)).then((j) => { ALL = new Map(Object.entries(j?.k || {}).map(([k, v]) => [norm(k), [k, v]])); if (/[?&]q=/.test(location.hash)) render(); }).catch(() => { ALL = new Map(); });
  if (bad) toast('keywords.json 형식을 읽지 못해 예시 데이터를 보여 드려요');
})();
})();
