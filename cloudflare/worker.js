// 내시간에 Cloudflare Worker — 게시판 글을 검색에 잡히는 완성된 페이지로 만들어 줘요.
//  /핫딜/글/{번호}/ · /장터/글/{번호}/ → Supabase에서 글을 읽어 HTML로 그려서 보냄
//  /sitemap-posts.xml → 게시판 글 주소 목록
//  나머지 주소는 그대로 원래 사이트(GitHub Pages)로
const API = 'https://xfmieufynwifqbwwzgmi.supabase.co';
const KEY = 'sb_publishable_40MYzp1n5EEdHSMmvq8FFQ_ls659os0';
const SITE = 'https://naesigane.co.kr';
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const won = v => (+v || 0).toLocaleString('ko-KR') + '원';
async function sb(q) {
  const r = await fetch(API + '/rest/v1/' + q, { headers: { apikey: KEY, Authorization: 'Bearer ' + KEY }, cf: { cacheTtl: 60, cacheEverything: true } });
  return r.ok ? r.json() : [];
}
function lv(l) { return '<span class="bd-lv" style="background:#5B5FC7">' + (l || 1) + '</span>'; }
function cmtsHtml(cm) {
  return '<section class="bd-cmts" id="bd-c"><h2>댓글 ' + cm.length + '</h2><div class="bd-clist">' +
    (cm.length ? cm.map(c => '<div class="bd-cm"><p>' + lv(c.level) + ' <b>' + esc(c.nickname) + '</b></p><div>' + esc(c.body).replace(/\n/g, '<br>') + '</div></div>').join('') : '<p class="bd-mut">첫 댓글을 남겨 주세요.</p>') +
    '</div></section>';
}
function dealHtml(d, cm) {
  const go = d.link ? '<a class="bd-go" href="' + esc(d.link) + '" target="_blank" rel="nofollow sponsored noopener">상품 페이지로 가기 ›</a>' : '<span class="bd-mut">제휴 링크로 바꾸는 중이에요</span>';
  return '<div class="bd-wrap"><article class="bd-card bd-view"><div class="bd-vh"><span class="bd-st' + (d.ended ? ' end' : '') + '">' + (d.ended ? '종료' : '진행중') + '</span><h1><b class="mall">[' + esc(d.mall) + ']</b> ' + esc(d.title) + ' (' + won(d.price) + '/' + esc(d.ship) + ')</h1></div>' +
    '<p class="bd-meta">' + lv(d.level) + ' <b>' + esc(d.nickname) + '</b> · ' + esc(String(d.created_at).slice(0, 10)) + ' · 추천 ' + d.up + ' · 조회 ' + d.views + '</p>' +
    '<table class="bd-info"><tr><th>판매처</th><td>' + esc(d.mall) + '</td></tr><tr><th>가격</th><td><b>' + won(d.price) + '</b></td></tr><tr><th>배송</th><td>' + esc(d.ship) + '</td></tr><tr><th>분류</th><td>' + esc(d.cat) + '</td></tr><tr><th>링크</th><td>' + go + '</td></tr></table>' +
    '<p class="bd-mut">구매 링크는 제휴 링크로, 이를 통해 내시간에가 수수료를 받을 수 있어요. 구매 가격은 같아요.</p>' +
    (d.img ? '<img class="bd-pimg" src="' + esc(d.img) + '" alt="' + esc(d.title) + '" referrerpolicy="no-referrer">' : '') +
    '<div class="bd-body">' + esc(d.body).replace(/\n/g, '<br>') + '</div>' + cmtsHtml(cm) +
    '<p class="bd-nav"><a href="/핫딜/">핫딜 게시판 목록</a></p></article></div>';
}
function marketHtml(m, cm) {
  return '<div class="bd-wrap"><article class="bd-card bd-view"><div class="bd-vh"><span class="bd-st' + (m.status === '거래완료' ? ' end' : '') + '">' + esc(m.status) + '</span><h1>' + esc(m.title) + '</h1></div>' +
    '<p class="bd-meta">' + lv(m.level) + ' <b>' + esc(m.nickname) + '</b> · ' + esc(m.region || '지역 미정') + ' · ' + esc(String(m.created_at).slice(0, 10)) + '</p>' +
    '<div class="bd-photos">' + (m.imgs || []).map(u => '<img src="' + esc(u) + '" alt="' + esc(m.title) + '">').join('') + '</div>' +
    '<table class="bd-info"><tr><th>가격</th><td><b>' + won(m.price) + '</b></td></tr><tr><th>상태</th><td>' + esc(m.cond) + '</td></tr><tr><th>분류</th><td>' + esc(m.cat) + '</td></tr></table>' +
    '<div class="bd-body">' + esc(m.body).replace(/\n/g, '<br>') + '</div>' + cmtsHtml(cm) +
    '<p class="bd-nav"><a href="/장터/">장터 목록</a></p></article></div>';
}
async function post(req, url, board, id, ctx) {
  const cache = caches.default, ck = new Request(url.toString(), req);
  const hit = await cache.match(ck);
  if (hit) return hit;
  const isDeal = board === '핫딜';
  const [rows, cm] = await Promise.all([
    sb((isDeal ? 'deals_public' : 'market_public') + '?id=eq.' + id),
    sb('comments_public?board=eq.' + (isDeal ? 'deal' : 'market') + '&post_id=eq.' + id + '&order=id.asc&limit=100')]);
  const p = rows[0];
  const shell = await fetch(new URL('/' + encodeURIComponent(board) + '/', SITE).toString());
  if (!p) return new Response((await shell.text()).replace('<div id="bd"', '<p class="bd-empty">없거나 지워진 글이에요.</p><div id="bd"'), { status: 404, headers: { 'content-type': 'text/html; charset=utf-8' } });
  const canon = SITE + '/' + board + '/글/' + id + '/';
  const title = isDeal ? '[' + p.mall + '] ' + p.title + ' (' + won(p.price) + '/' + p.ship + ') - 핫딜 | 내시간에' : p.title + ' ' + won(p.price) + ' - 장터 | 내시간에';
  const desc = (isDeal ? p.mall + ' ' + p.title + ' ' + won(p.price) + ' ' + p.ship + '. ' : p.title + ' ' + won(p.price) + ' ' + (p.region || '') + '. ') + String(p.body || '').replace(/\s+/g, ' ').slice(0, 110);
  const ld = { '@context': 'https://schema.org', '@type': 'DiscussionForumPosting', headline: (isDeal ? '[' + p.mall + '] ' : '') + p.title, datePublished: p.created_at, url: canon,
    author: { '@type': 'Person', name: p.nickname }, text: String(p.body || '').slice(0, 500), interactionStatistic: { '@type': 'InteractionCounter', interactionType: 'https://schema.org/CommentAction', userInteractionCount: cm.length } };
  const body = isDeal ? dealHtml(p, cm) : marketHtml(p, cm);
  const res = new HTMLRewriter()
    .on('title', { element(e) { e.setInnerContent(title); } })
    .on('meta[name="description"]', { element(e) { e.setAttribute('content', desc); } })
    .on('meta[property="og:title"]', { element(e) { e.setAttribute('content', title); } })
    .on('meta[property="og:description"]', { element(e) { e.setAttribute('content', desc); } })
    .on('meta[property="og:url"]', { element(e) { e.setAttribute('content', canon); } })
    .on('meta[name="robots"]', { element(e) { e.remove(); } })
    .on('link[rel="canonical"]', { element(e) { e.setAttribute('href', canon); } })
    .on('head', { element(e) { e.append('<script type="application/ld+json">' + JSON.stringify(ld).replace(/</g, '\\u003c') + '</script>', { html: true }); } })
    .on('.bd-top', { element(e) { e.remove(); } })
    .on('#bd', { element(e) { e.setAttribute('data-id', id); e.setInnerContent(body, { html: true }); } })
    .transform(shell);
  const out = new Response(res.body, { status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'public, max-age=60' } });
  ctx.waitUntil(cache.put(ck, out.clone()));
  return out;
}
async function sitemap() {
  const [d, m] = await Promise.all([sb('deals_public?select=id,created_at&order=id.desc&limit=20000'), sb('market_public?select=id,created_at&order=id.desc&limit=20000')]);
  const u = (b, x) => '<url><loc>' + SITE + '/' + encodeURIComponent(b) + '/' + encodeURIComponent('글') + '/' + x.id + '/</loc><lastmod>' + String(x.created_at).slice(0, 10) + '</lastmod></url>';
  const xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + d.map(x => u('핫딜', x)).join('') + m.map(x => u('장터', x)).join('') + '</urlset>';
  return new Response(xml, { headers: { 'content-type': 'application/xml; charset=utf-8', 'cache-control': 'public, max-age=600' } });
}
export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    let path = url.pathname;
    try { path = decodeURIComponent(path); } catch (e) {}
    if (path === '/sitemap-posts.xml') return sitemap();
    const m = path.match(/^\/(핫딜|장터)\/글\/(\d+)\/?$/);
    if (m && req.method === 'GET') {
      if (!path.endsWith('/')) return Response.redirect(SITE + '/' + encodeURIComponent(m[1]) + '/' + encodeURIComponent('글') + '/' + m[2] + '/', 301);
      try { return await post(req, url, m[1], m[2], ctx); } catch (e) { return fetch(req); }
    }
    return fetch(req);
  }
};
