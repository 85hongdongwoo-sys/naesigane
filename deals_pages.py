"""내시간에 생필품 핫딜 페이지 (/핫딜/, /핫딜/<품목>/)

데이터
- data/deals/catalog.json : 품목 목록과 품목마다 다른 설명·FAQ
- data/deals/live/deals.json : 매일 새벽 tools/deals_fetch.py 가 만든 결과 (pages.yml 이 data-deals 브랜치에서 받아 와요)
- data/deals/toss.json : 직접 고른 토스쇼핑 특가 (쉐어링크·가격·마감시간)
build.py 의 main() 이 build_deals(H) 를 불러요. H 는 build.py 의 도우미 함수 모음이에요.
"""
import datetime, json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
KST = datetime.timezone(datetime.timedelta(hours=9))


def _load(p, default):
    try:
        return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
    except Exception:
        return default


def won(v):
    return f'{int(round(v)):,}원' if v is not None else '-'


def uwon(v):
    if v is None:
        return '-'
    return f'{v:,.1f}원' if v < 100 else f'{int(round(v)):,}원'


def kdate(iso, t=''):
    try:
        d = datetime.date.fromisoformat(iso)
        return f'{d.month}월 {d.day}일' + (f' {t}' if t else '')
    except Exception:
        return iso


CSS = """<style>
.dl{--ink:#191F28;--mut:#6B7684;--line:#E5E8EB;--soft:#F2F4F6;--blue:#3182F6;--vio:#6B5CFF;--hot:#F04452;--up:#F04452;--down:#3182F6}
.dl-hero{margin-top:14px;padding:26px 22px;border-radius:22px;background:linear-gradient(135deg,#2B3A8C 0%,#5B4BD6 100%);color:#fff}
.dl-hero .ey{margin:0 0 8px;font-size:12.5px;font-weight:800;letter-spacing:.08em;color:#C9D4FF}
.dl-hero h1{margin:0;font-size:clamp(24px,5.4vw,32px);line-height:1.3;font-weight:800;letter-spacing:-.02em}
.dl-hero p{margin:10px 0 0;font-size:14.5px;line-height:1.65;color:#E4E8FF}
.dl-stats{margin-top:12px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
@media(min-width:560px){.dl-stats{grid-template-columns:repeat(4,minmax(0,1fr))}}
.dl-stats div{padding:14px 10px;background:#fff;border-radius:16px;text-align:center;min-width:0}
.dl-stats b{display:block;font-size:19px;font-weight:800;color:var(--ink);overflow-wrap:anywhere}
.dl-stats span{display:block;margin-top:2px;font-size:12.5px;color:var(--mut)}
.dl h2{margin:0 0 4px;font-size:19px;font-weight:800;line-height:1.4}
.dl .sub{margin:0 0 12px;font-size:13.5px;color:var(--mut)}
.dl-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media(min-width:560px){.dl-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.dt{display:flex;flex-direction:column;min-width:0;text-decoration:none;color:var(--ink)}
.dt .sq{position:relative;aspect-ratio:1/1;border-radius:20px;background:#fff;border:1px solid var(--line);overflow:hidden;display:flex;align-items:center;justify-content:center;transition:transform .2s ease,box-shadow .2s ease}
.dt:hover .sq{transform:translateY(-3px);box-shadow:0 14px 30px -18px rgba(25,31,40,.45)}
.dt .sq img{position:absolute;left:8%;top:8%;width:84%;height:84%;object-fit:contain;background:#fff}
.dt .sq .dph{font-size:34px;color:#B0B8C1}
.dt .bd{position:absolute;left:8px;top:8px;max-width:calc(100% - 16px);padding:4px 9px;border-radius:999px;background:var(--hot);color:#fff;font-size:11.5px;font-weight:800;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dt .bd.blue{background:var(--vio)}
.dt .bd.grey{background:#8B95A1}
.dt .rk{position:absolute;right:8px;top:8px;min-width:24px;height:24px;padding:0 6px;border-radius:12px;background:rgba(25,31,40,.85);color:#fff;font-size:12px;font-weight:800;display:flex;align-items:center;justify-content:center}
.dt .nm{margin:9px 2px 0;font-size:13.5px;font-weight:600;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.8em}
.dt .pr{margin:4px 2px 0;font-size:17px;font-weight:800}
.dt .pr s{margin-left:6px;font-size:12px;font-weight:500;color:var(--mut)}
.dt .up{margin:1px 2px 0;font-size:12.5px;color:var(--vio);font-weight:700}
.dt .ml{margin:1px 2px 0;font-size:12px;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dt.off{opacity:.55}
.cats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
@media(min-width:560px){.cats{grid-template-columns:repeat(4,minmax(0,1fr))}}
.cat{aspect-ratio:1/1;border-radius:20px;background:#fff;border:1px solid var(--line);padding:12px;display:flex;flex-direction:column;justify-content:space-between;text-decoration:none;color:var(--ink);min-width:0;transition:transform .2s ease}
.cat:hover{transform:translateY(-3px)}
.cat b{font-size:15px;font-weight:800;line-height:1.3;overflow-wrap:anywhere}
.cat span{font-size:12px;color:var(--mut);line-height:1.35}
.cat .hn{color:var(--hot);font-weight:800}
.chart{width:100%;height:auto;display:block}
.chart text{font-size:17px;font-weight:600;fill:#8B95A1}
.rtab{width:100%;border-collapse:collapse;font-size:13.5px}
.rtab th{text-align:left;font-size:12px;color:var(--mut);font-weight:700;padding:6px 4px;border-bottom:1px solid var(--line)}
.rtab td:first-child{white-space:nowrap;color:#8B95A1;font-weight:700;font-size:12.5px}
.rtab td{padding:9px 4px;border-bottom:1px solid var(--soft);vertical-align:middle}
.rtab td.n{width:100%}
.rtab td.n a{color:var(--ink);text-decoration:none;font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.rtab td.n small{display:block;color:var(--mut);font-size:11.5px;margin-top:2px}
.rtab td.p{text-align:right;white-space:nowrap;font-weight:800}
.rtab td.p small{display:block;font-weight:700;color:var(--vio);font-size:12px}
.rtab .th{width:44px;height:44px;border-radius:12px;border:1px solid var(--line);background:#fff;object-fit:contain;display:block}
.chg{display:inline-block;margin-left:4px;padding:1px 6px;border-radius:999px;font-size:11px;font-weight:800}
.chg.up{background:#FFEDEF;color:var(--up)}.chg.down{background:#E8F3FF;color:var(--down)}
.kbox{padding:16px;border-radius:18px;background:#FEE500;color:#191919}
.kbox h2{color:#191919}
.kbox textarea{width:100%;min-height:150px;margin-top:8px;padding:12px;border:0;border-radius:12px;font:inherit;font-size:13px;line-height:1.55;resize:vertical;background:#fff;color:#191F28}
.kbtn{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;margin-top:10px;border:0;border-radius:14px;background:#191919;color:#fff;font:inherit;font-size:15px;font-weight:800;cursor:pointer;text-decoration:none}
.kbtn.ghost{background:#fff;color:#191919}
.cd{font-variant-numeric:tabular-nums;color:var(--hot);font-weight:800}
.dl-note{margin-top:14px;font-size:12.5px;color:var(--mut);line-height:1.65}
.tips li{margin:6px 0}
</style>"""

JS = """<script>
(function(){
  function pad(n){return n<10?'0'+n:n}
  function tick(){
    var now=Date.now();
    document.querySelectorAll('[data-end]').forEach(function(el){
      var end=Date.parse(el.getAttribute('data-end')),left=end-now,t=el.closest('.dt');
      if(isNaN(end))return;
      if(left<=0){el.textContent='마감됐어요';if(t)t.classList.add('off');return}
      var h=Math.floor(left/3600000),m=Math.floor(left%3600000/60000);
      el.textContent=(h>=24?Math.floor(h/24)+'일 ':'')+(h%24)+'시간 '+pad(m)+'분 남음';
    });
  }
  tick();setInterval(tick,30000);
  var b=document.getElementById('kcopy'),ta=document.getElementById('ktext');
  if(b&&ta){b.addEventListener('click',function(){
    ta.select();var ok=false;
    try{navigator.clipboard.writeText(ta.value);ok=true}catch(e){try{ok=document.execCommand('copy')}catch(_){}}
    b.textContent='복사됐어요! 카톡방에 붙여넣기 하세요';setTimeout(function(){b.textContent='카톡방용 글 복사하기'},2500);
  })}
})();
</script>"""


def build_deals(H):
    """H: page, E, url_path, faq_html, faq_ld, abs_url, write, DISCLOSURE, CFG → 만든 페이지 경로 목록(검색 등록용) 돌려줘요"""
    page, E, url_path, write = H['page'], H['E'], H['url_path'], H['write']
    cat = _load('data/deals/catalog.json', {'items': []})['items']
    D = _load('data/deals/live/deals.json', {})
    toss = [t for t in _load('data/deals/toss.json', {'items': []}).get('items', []) if t.get('url')]
    room = (H['CFG'].get('kakao_room_url') or '').strip()
    live = bool(D.get('cats'))
    when = kdate(D.get('date', ''), D.get('time', '')) if live else ''
    now = datetime.datetime.now(KST)
    hub = url_path('핫딜')
    urls = []

    def img(src, alt=''):
        if not src:
            return '<span class="dph" aria-hidden="true">🛒</span>'
        return f'<span class="dph" aria-hidden="true">🛒</span><img src="{E(src)}" alt="{E(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">'

    def tile(name, href, price, was=None, up=None, per_label='', badge='', badge_cls='', mall='', image='', rank=None, extra='', rel='nofollow sponsored noopener'):
        return (f'<a class="dt" href="{E(href)}" target="_blank" rel="{rel}"><span class="sq">{img(image, name)}'
                + (f'<span class="bd {badge_cls}">{E(badge)}</span>' if badge else '')
                + (f'<span class="rk">{rank}</span>' if rank else '')
                + f'</span><span class="nm">{E(name)}</span><span class="pr">{won(price)}' + (f'<s>{won(was)}</s>' if was and was > price else '') + '</span>'
                + (f'<span class="up">{E(per_label)} {uwon(up)}</span>' if up else '')
                + (f'<span class="ml">{E(mall)}</span>' if mall else '') + extra + '</a>')

    def room_btn(where):
        if not room:
            return ''
        return (f'<section class="card kbox"><h2>매일 핫딜, 카톡으로 받기</h2><p>평소보다 확실히 쌀 때만 골라서 하루 한 번 올려 드려요. 언제든 나갈 수 있어요.</p>'
                f'<a class="kbtn" href="{E(room)}" target="_blank" rel="noopener">카톡 핫딜방 들어가기</a></section>')

    def toss_tiles():
        out = []
        for t in toss:
            ends = t.get('ends', '')
            try:
                if ends and datetime.datetime.fromisoformat(ends) < now - datetime.timedelta(days=1):
                    continue
            except ValueError:
                pass
            extra = f'<span class="ml cd" data-end="{E(ends)}"></span>' if ends else ''
            out.append(tile(t.get('name', ''), t['url'], t.get('price'), t.get('was'), t.get('up'), t.get('per_label', ''), '토스 특가', 'blue', '토스쇼핑', t.get('img', ''), extra=extra))
        return out

    def cp_hot(slug, c):
        """쿠팡 상품 중 이 품목의 평소 단위 가격보다 10% 넘게 싼 것"""
        cpd = (D.get('cp') or {}).get(slug)
        cc = (D.get('cats') or {}).get(slug) or {}
        base = cc.get('typical') or (sorted(x['up'] for x in cc.get('items', []) if x.get('up'))[len([x for x in cc.get('items', []) if x.get('up')]) // 2] if cc.get('items') and any(x.get('up') for x in cc['items']) else None)
        if not cpd or not base:
            return cpd, []
        hot = [x for x in cpd['items'] if x.get('up') and x['up'] <= base * 0.9]
        for x in hot:
            x['why'] = f"{c['per_label']} 평소보다 {round((1 - x['up'] / base) * 100)}% 싸요"
        return cpd, hot

    CATMAP = {c['slug']: c for c in cat}

    # ------------------------------------------------ 품목 페이지
    cat_tiles = []
    for c in cat:
        slug = c['slug']
        cc = (D.get('cats') or {}).get(slug) or {}
        items = cc.get('items', [])
        p = url_path('핫딜', slug)
        hot_ids = set(cc.get('hot', []))
        hot = [x for x in items if x['id'] in hot_ids] or []
        cpd, cph = cp_hot(slug, c)
        n_hot = len(hot) + len(cph)
        cat_tiles.append(f'<a class="cat" href="{E(p)}"><b>{E(c["name"])}</b><span>'
                         + (f'{E(c["per_label"])} 최저<br><b style="font-size:14px">{uwon(cc.get("min"))}</b>' if cc.get('min') else '가격 모으는 중')
                         + (f'<br><span class="hn">핫딜 {n_hot}개</span>' if n_hot else '') + '</span></a>')
        ups = [x for x in items if x.get('up')]
        stats = (f'<div class="dl-stats"><div><b>{uwon(cc.get("min"))}</b><span>오늘 {E(c["per_label"])} 최저</span></div>'
                 f'<div><b>{uwon(cc.get("typical")) if cc.get("typical") else "모으는 중"}</b><span>평소 {E(c["per_label"])}(최저 중간값)</span></div>'
                 f'<div><b>{cc.get("n", 0):,}개</b><span>오늘 비교한 상품</span></div>'
                 f'<div><b>{E(when) or "-"}</b><span>마지막 확인</span></div></div>') if live else ''
        # 가격 흐름 (세로 막대)
        chart = ''
        ser = [s for s in cc.get('series', []) if s[1]]
        if len(ser) >= 2:
            w, h, pad = 640, 220, 30
            mx = max(v for _, v in ser) * 1.1
            bw = (w - pad * 2) / len(ser)
            bars = ''
            for i, (d, v) in enumerate(ser):
                bh = (h - 56) * v / mx
                x = pad + i * bw + bw * .15
                last = i == len(ser) - 1
                bars += f'<rect x="{x:.1f}" y="{h - 26 - bh:.1f}" width="{bw * .7:.1f}" height="{bh:.1f}" rx="3" fill="{"#6B5CFF" if last else "#C9CFF7"}"><title>{kdate(d)} {uwon(v)}</title></rect>'
                if i in (0, len(ser) - 1) or (len(ser) > 8 and i == len(ser) // 2):
                    bars += f'<text x="{x + bw * .35:.1f}" y="{h - 4}" text-anchor="middle">{kdate(d)}</text>'
            bars += f'<text x="{w - pad}" y="20" text-anchor="end">{E(c["per_label"])} 최저 {uwon(ser[-1][1])}</text>'
            chart = (f'<section class="card"><h2>{E(c["name"])} {E(c["per_label"])} 최저가 흐름</h2><p class="sub">날마다 확인한 {E(c["per_label"])} 가장 싼 값이에요. 진한 막대가 오늘이에요.</p>'
                     f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{E(c["name"])} 날짜별 {E(c["per_label"])} 최저가">{bars}</svg></section>')
        hot_html = ''
        if hot:
            hot_html = ('<section class="card"><h2>오늘 평소보다 싼 상품</h2><p class="sub">같은 상품의 지난 2주 가격 또는 이 품목의 평소 '
                        + E(c['per_label']) + ' 값보다 확실히 낮은 것만 골랐어요.</p><div class="dl-grid">'
                        + ''.join(tile(x['n'], x['l'], x['p'], x.get('usual'), x.get('up'), c['per_label'], x.get('hot', ''), '', x.get('m', ''), x.get('i', ''), rel='nofollow noopener') for x in hot[:9])
                        + '</div></section>')
        cp_html = ''
        if cpd and cpd.get('items'):
            lst = cph + [x for x in cpd['items'] if x not in cph]
            cp_html = (f'<section class="card"><h2>쿠팡에서 {E(c["name"])} 가장 싼 것</h2><p class="sub">{E(kdate(cpd["d"], cpd.get("t", "")))} 확인한 쿠팡 가격이에요. 쿠팡 가격은 자주 바뀌니 구매 화면에서 한 번 더 확인하세요.</p><div class="dl-grid">'
                       + ''.join(tile(x['n'], x['l'], x['p'], None, x.get('up'), c['per_label'], x.get('why') or ('로켓배송' if x.get('r') else ''), '' if x.get('why') else 'blue', '쿠팡', x.get('i', '')) for x in lst[:6])
                       + '</div></section>')
        table = ''
        if items:
            rows = ''
            for i, x in enumerate(items[:60], 1):
                ch = x.get('ch')
                chg = '<span class="chg up">올랐어요</span>' if ch == 'up' else ('<span class="chg down">내렸어요</span>' if ch == 'down' else '')
                rows += (f'<tr><td>{i}</td><td><img class="th" src="{E(x.get("i", ""))}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()"></td>'
                         f'<td class="n"><a href="{E(x["l"])}" target="_blank" rel="nofollow noopener">{E(x["n"])}</a><small>{E(x.get("m", ""))}{chg}</small></td>'
                         f'<td class="p">{won(x["p"])}' + (f'<small>{E(c["per_label"])} {uwon(x["up"])}</small>' if x.get('up') else '') + '</td></tr>')
            table = (f'<section class="card"><h2>{E(c["name"])} {E(c["per_label"])} 가격 순위</h2><p class="sub">상품 이름에 적힌 용량·개수로 계산했어요. 이름에 양이 없거나 읽기 어려운 상품은 아래쪽에 두었어요. '
                     f'어제보다 5% 넘게 바뀐 상품은 ‘올랐어요·내렸어요’로 표시해요.</p><div style="overflow-x:auto"><table class="rtab"><thead><tr><th>#</th><th></th><th>상품</th><th style="text-align:right">가격</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
        gone = cc.get('gone') or []
        gone_html = ''
        if gone:
            gone_html = ('<section class="card"><h2>어제 핫딜, 오늘은 목록에서 사라졌어요</h2><p class="sub">품절됐거나 판매가 끝났을 수 있어요.</p><ul class="plain">'
                         + ''.join(f'<li>{E(g["n"])}' + (f' <span class="muted">(마지막 {won(g["p"])})</span>' if g.get('p') else '') + '</li>' for g in gone) + '</ul></section>')
        tips = '<section class="card"><h2>' + E(c['name']) + ' 싸게 사는 법</h2><ul class="plain tips">' + ''.join(f'<li>{E(t)}</li>' for t in c['tips']) + '</ul></section>'
        faqs = [tuple(f) for f in c['faq']]
        if live and cc.get('min'):
            best = ups[0] if ups else None
            faqs.insert(0, (f'오늘 {c["name"]} 가장 싼 건 얼마예요?',
                            f'{when} 기준으로 {c["per_label"]} 가장 싼 값은 {uwon(cc["min"])}이에요' + (f'({best["n"]}, {won(best["p"])})' if best else '') + '. 가격은 수시로 바뀌니 판매처에서 꼭 다시 확인하세요.'))
        faqs.append(('이 페이지 가격은 언제 바뀌어요?', '하루 한 번 새벽에 네이버 쇼핑의 가격을 새로 모아요. 쿠팡 가격은 품목마다 돌아가며 확인하고, 확인한 날짜를 함께 적어 둬요.'))
        intro = (f'<section class="dl-hero"><p class="ey">생필품 핫딜 · {E(c["group"])}</p><h1>{E(c["name"])} 최저가<br>오늘 {E(c["per_label"])} 가격 비교</h1><p>{E(c["intro"])}</p></section>')
        body = (f'<div class="dl">{intro}{stats}{hot_html}{room_btn("cat")}{cp_html}{chart}{table}{gone_html}{tips}{H["faq_html"](faqs)}'
                + (f'<section class="card"><h2>다른 생필품 최저가</h2><div class="cats">' + ''.join(
                    f'<a class="cat" href="{E(url_path("핫딜", o["slug"]))}"><b>{E(o["name"])}</b><span>{E(o["per_label"])} 비교</span></a>' for o in cat if o['group'] == c['group'] and o['slug'] != slug) + '</div></section>')
                + f'<p class="dl-note">{E(H["DISCLOSURE"])} 네이버 쇼핑 가격은 네이버 검색 API 결과이며, 표시된 가격과 실제 결제 금액(배송비·쿠폰)이 다를 수 있어요.</p></div>')
        title = f'{c["name"]} 최저가 비교 - 오늘 {c["per_label"]} 가격 순위' + (f' ({kdate(D["date"])})' if live else '')
        desc = f'{c["name"]} 상품 {cc.get("n", 0):,}개의 {c["per_label"]} 가격을 매일 비교해요.' + (f' 오늘 {c["per_label"]} 최저 {uwon(cc["min"])}.' if cc.get('min') else '') + ' 평소보다 싼 핫딜, 오른 상품, 품절 표시까지 한눈에.'
        ld = [H['faq_ld'](faqs)]
        if ups:
            ld.append({'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'{c["name"]} {c["per_label"]} 최저가 순위', 'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'item': {'@type': 'Product', 'name': x['n'], 'image': x.get('i') or None,
                 'offers': {'@type': 'Offer', 'price': x['p'], 'priceCurrency': 'KRW', 'url': x['l']}}} for i, x in enumerate(ups[:10])]})
        index_ok = live and cc.get('n', 0) >= 10
        write(p, page(title, desc, p, body, crumbs=[('내시간에', '/'), ('생필품 핫딜', hub), (c['name'], p)], jsonld=ld,
                      extra_head=CSS, noindex=not index_ok, scripts=JS))
        if index_ok:
            urls.append(p)

    # ------------------------------------------------ 허브 /핫딜/
    tt = toss_tiles()
    _by = {}
    for x in D.get('hub', []):
        _by.setdefault(x['c'], []).append(x)
    hub_items, _k = [], 0
    while len(hub_items) < 24 and any(_by.values()):
        for c0 in list(_by):
            if _by[c0] and len(_by[c0]) > _k:
                pass
        for c0 in sorted(_by, key=lambda c0: -(_by[c0][0]['s'] if _by[c0] else -1)):
            if _by[c0]:
                hub_items.append(_by[c0].pop(0))
            if len(hub_items) >= 24:
                break
    hub_tiles = [tile(x['n'], x['l'], x['p'], x.get('usual'), x.get('up'), x.get('pl', ''), x.get('hot', ''), '', f"{x.get('cn', '')} · {x.get('m', '')}", x.get('i', ''), rel='nofollow noopener') for x in hub_items]
    cp_all = []
    for c in cat:
        _, cph = cp_hot(c['slug'], c)
        for x in cph[:2]:
            cp_all.append((c, x))
    cp_tiles = [tile(x['n'], x['l'], x['p'], None, x.get('up'), c['per_label'], x['why'], '', f'{c["name"]} · 쿠팡' + (' 로켓' if x.get('r') else ''), x.get('i', '')) for c, x in cp_all[:12]]
    # 카톡방용 글
    lines = [f'🔥 오늘의 생필품 핫딜 ({kdate(D.get("date", now.date().isoformat()))})', '']
    n = 0
    for t in toss:
        try:
            if t.get('ends') and datetime.datetime.fromisoformat(t['ends']) < now:
                continue
        except ValueError:
            pass
        n += 1
        lines += [f'{n}. [토스] {t.get("name", "")}', f'   {won(t.get("price"))}' + (f' ({t.get("per_label", "")} {uwon(t["up"])})' if t.get('up') else '') + (f' · {t["ends"][5:16].replace("T", " ")} 마감' if t.get('ends') else ''), f'   👉 {t["url"]}', '']
    for c, x in cp_all[:6]:
        n += 1
        lines += [f'{n}. [쿠팡] {x["n"][:40]}', f'   {won(x["p"])} ({c["per_label"]} {uwon(x["up"])}) {x["why"]}', f'   👉 {x["l"]}', '']
    for x in hub_items[:max(0, 8 - n)]:
        n += 1
        lines += [f'{n}. {x["n"][:40]}', f'   {won(x["p"])} ({x.get("pl", "")} {uwon(x.get("up"))}) {x.get("hot", "")}', f'   👉 {x["l"]}', '']
    lines += [f'📊 품목별 최저가 비교: {H["abs_url"](hub)}', '※ 쿠팡 파트너스·토스쇼핑 쉐어링크 활동의 일환으로 일정액의 수수료를 받을 수 있어요. 가격은 수시로 바뀌니 구매 전에 확인하세요.']
    ktext = '\n'.join(lines) if n else ''
    total = D.get('total', 0)
    body = (f'<div class="dl"><section class="dl-hero"><p class="ey">생필품 핫딜 · 하루 한 번 확인</p><h1>평소보다 확실히 쌀 때만<br>골라 드려요</h1>'
            f'<p>생수·라면·물티슈·휴지처럼 매일 쓰는 물건 {len(cat)}가지를 1L당·1봉당 가격으로 바꿔 비교해요. 같은 상품의 지난 가격과 견줘서 평소보다 싼 것만 핫딜로 띄워요.</p></section>'
            + (f'<div class="dl-stats"><div><b>{total:,}개</b><span>오늘 비교한 상품</span></div><div><b>{len(D.get("hub", []))}개</b><span>오늘 핫딜</span></div>'
               f'<div><b>{len(cat)}가지</b><span>생필품 품목</span></div><div><b>{E(when)}</b><span>마지막 확인</span></div></div>' if live else
               '<section class="card"><h2>첫 가격을 모으는 중이에요</h2><p>매일 새벽 가격을 모아요. 며칠 기록이 쌓이면 ‘평소보다 싼 상품’이 표시되기 시작해요. 그 사이에도 아래 품목 페이지에서 오늘 가격 순위를 볼 수 있어요.</p></section>')
            + (('<section class="card"><h2>토스 선착순 특가</h2><p class="sub">수량·시간이 정해진 특가예요. 남은 시간이 실시간으로 줄어들어요.</p><div class="dl-grid">' + ''.join(tt) + '</div></section>') if tt else '')
            + (('<section class="card"><h2>쿠팡 핫딜</h2><p class="sub">이 품목의 평소 단위 가격보다 10% 넘게 싼 쿠팡 상품이에요.</p><div class="dl-grid">' + ''.join(cp_tiles) + '</div></section>') if cp_tiles else '')
            + (('<section class="card"><h2>오늘 평소보다 싼 상품</h2><p class="sub">네이버 쇼핑 가격 기준, 지난 2주 가격보다 15% 넘게 내렸거나 품목 평소 단위 가격보다 확실히 낮은 상품이에요.</p><div class="dl-grid">' + ''.join(hub_tiles) + '</div></section>') if hub_tiles else '')
            + room_btn('hub')
            + f'<section class="card"><h2>품목별 최저가</h2><p class="sub">품목을 누르면 오늘 단위 가격 순위와 가격 흐름을 볼 수 있어요.</p><div class="cats">{"".join(cat_tiles)}</div></section>'
            + (f'<section class="card kbox"><h2>단톡방·카톡에 공유하기</h2><p>오늘 핫딜을 카톡에 맞게 정리했어요. 복사해서 붙여넣기만 하면 돼요.</p><textarea id="ktext" readonly aria-label="카톡방용 글">{E(ktext)}</textarea><button type="button" class="kbtn" id="kcopy">카톡방용 글 복사하기</button></section>' if ktext else '')
            + H['faq_html'](HUB_FAQ)
            + f'<p class="dl-note">{E(H["DISCLOSURE"])} 토스쇼핑 링크는 쉐어링크 활동의 일환으로 일정액의 수수료를 받을 수 있어요. 네이버 쇼핑 가격은 네이버 검색 API 결과예요.</p></div>')
    write(hub, page('생필품 핫딜 - 생수·라면·물티슈 오늘 최저가 모음 | 내시간에',
                    f'생수·라면·물티슈·휴지 등 생필품 {len(cat)}가지를 매일 단위 가격(1L당·1봉당)으로 비교해 평소보다 싼 핫딜만 모았어요. 토스 선착순 특가, 쿠팡 핫딜, 오른 가격·품절 표시까지.',
                    hub, body, crumbs=[('내시간에', '/'), ('생필품 핫딜', hub)], jsonld=[H['faq_ld'](HUB_FAQ)], extra_head=CSS, scripts=JS))
    urls.insert(0, hub)
    return urls


HUB_FAQ = [
    ('핫딜은 어떻게 골라요?', '같은 상품의 지난 2주 가격보다 15% 넘게 내렸거나, 그 품목의 평소 단위 가격(1L당·1봉당 등)보다 10% 넘게 싼 상품만 핫딜로 표시해요. 그냥 할인 표시가 붙은 상품이 아니라 실제 기록과 비교한 값이에요.'),
    ('가격은 언제 확인해요?', '하루 한 번 새벽에 네이버 쇼핑 가격을 모으고, 쿠팡 가격은 품목마다 돌아가며 확인해요. 토스 특가는 남은 시간이 화면에서 실시간으로 줄어들어요. 모든 가격 옆에 확인한 날짜를 적어 둬요.'),
    ('단위 가격은 어떻게 계산해요?', '상품 이름에 적힌 용량과 개수(예: 2L 12병, 120g 40봉)를 읽어서 총량으로 나눠요. 이름만으로 양을 알 수 없는 상품은 단위 가격 없이 따로 보여 줘요.'),
    ('‘올랐어요’, ‘목록에서 사라졌어요’는 무슨 뜻이에요?', '어제보다 5% 넘게 비싸지면 ‘올랐어요’, 어제 핫딜이었던 상품이 오늘 검색 결과에 없으면 ‘목록에서 사라졌어요’로 알려 드려요. 품절이나 판매 종료일 수 있어요.'),
    ('여기서 사면 더 비싸요?', '아니에요. 링크를 눌러 사도 가격은 같아요. 일부 링크(쿠팡·토스)는 제휴 링크라서 내시간에가 판매처에서 일정액의 수수료를 받을 수 있어요.'),
]
