"""/상품/<id>/ 페이지 보강 — 그 상품만의 정보로 글을 채워요 (2027-01-02).
- 상품 이름에서 읽은 사양표 (품목·종류·브랜드·용량·무게·개수·크기 등)
- 같은 품목 안에서 이 상품 자리 (싼 편·비싼 편, 사양이 큰 편·작은 편) — 숫자를 상품 데이터로 비교해 문장을 만들어요
- 비슷한 상품 3~5개 비교표 (가격·단위가격·종류·브랜드)
- 이 상품이 맞는 사람·안 맞는 사람 (종류 규칙 item_guides_types 재사용)
- 그 품목 가이드(/생필품/<품목>/)로 가는 큰 링크 — 큰 일반 검색어는 가이드가 맡아요
- 상품 FAQ 추가
본문이 3,000자보다 짧은 상품은 검색 제외(noindex)·사이트맵 제외로 둬요 (render_product 쪽에서 처리).
setup(D, live_ids) 를 build_products 에서 한 번 부르고, render_product 가 extra(c) 를 불러요."""
import json, re, statistics, urllib.parse as U
from html import escape as E

try:
    from item_guides_data import G
    from item_guides_x import X, FIELD_OF
    import item_guides_types as TY
    import guide_filter as GF
except Exception:   # 가이드 모듈이 없으면 보강 없이
    G, X, FIELD_OF, TY, GF = {}, {}, {}, None, None

_CAT = {}
VIDS = {}
IDX = {}      # 품목 → [상품]
LIVE = set()
_NEED = []    # (품목, need 목록, ban 목록)


def _bc(w):
    c = (w or ' ')[-1]
    return ('가' <= c <= '힣' and (ord(c) - 0xAC00) % 28 != 0) or c in '013678LMNlmn'


def jo(w):
    return w + ('은' if _bc(w) else '는')


def wa(w):
    return w + ('과' if _bc(w) else '와')


def ye(w):
    return w + ('이에요' if _bc(w) else '예요')


def _w(v):
    return f'{round(v):,}원'


def setup(D, live_ids, catalog=None):
    """오늘 상품을 품목별로 묶어 둬요."""
    global LIVE
    LIVE = set(str(i) for i in live_ids)
    try:
        import json as _j, os as _o
        VIDS.clear(); VIDS.update(_j.load(open(_o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), 'data', 'item_videos.json'), encoding='utf-8')))
    except Exception:
        pass
    IDX.clear(); _NEED.clear()
    for c in (catalog or []):
        _CAT[c['slug']] = c
    for k in list(G) + [q for q in X if q not in G]:
        c = _CAT.get(k) or {}
        x = X.get(k) or {}
        need = x.get('need') or c.get('need') or [k]
        ban = x.get('ban') or c.get('ban') or []
        _NEED.append((k, [w.strip() for w in need if w.strip()], ban, x.get('minp') or c.get('minp') or 0))
    seen = set()
    def put(k, y):
        if not (y.get('id') and y.get('p') and y.get('n')):
            return
        key = (k, str(y['id']))
        if key in seen:
            return
        seen.add(key)
        IDX.setdefault(k, []).append({'id': str(y['id']), 'n': y['n'], 'p': y['p'], 'up': y.get('up'), 'l': y.get('l'), 'r': y.get('r'), 'i': y.get('i')})
    for slug, C in (D.get('cats') or {}).items():
        for y in C.get('items', []):
            put(slug, y)
    for slug, C in (D.get('cats2') or {}).items():
        for y in C.get('items', []):
            put(slug, y)
    for y in (D.get('pool') or [])[:3000]:
        k = item_of(y.get('n') or '', None, y.get('p') or 0)
        if k:
            put(k, y)


def item_of(name, uc=None, price=0):
    if uc and uc in dict((a, 1) for a, *_ in _NEED):
        return uc
    best = None
    for k, need, ban, minp in _NEED:
        if price and minp and price < minp:
            continue
        hit = [w for w in need if w and w in name]
        if hit and not any(b in name for b in ban):
            L = max(len(w) for w in hit)
            if best is None or L > best[0]:
                best = (L, k)
    return best[1] if best else None


NUMS = [('용량', r'(\d+(?:\.\d+)?)\s*(ml|mL|ML|L|리터)(?![a-zA-Z])'), ('무게', r'(\d+(?:\.\d+)?)\s*(kg|KG|g)(?![a-zA-Z])'), ('개수', r'(\d+)\s*(개입|개|입|매|롤|팩|캔|봉|구|정|캡슐|포)(?![가-힣a-zA-Z])'),
        ('크기', r'(\d+(?:\.\d+)?)\s*(인치|cm|mm)(?![a-zA-Z])'), ('소비전력', r'(\d{2,4})\s*(W)(?![a-zA-Z])'), ('배터리', r'(\d{4,5})\s*(mAh)'), ('저장', r'(\d+)\s*(GB|TB)(?![a-zA-Z])')]


def nums(n):
    out = {}
    for lab, rx in NUMS:
        m = re.search(rx, n)
        if m:
            v = float(m.group(1)); u = m.group(2)
            base = v * (1000 if u in ('L', '리터', 'kg', 'KG', 'TB') else 1)
            out[lab] = (f'{m.group(1)}{u}', base)
    return out


def _tb(k, n):
    f = FIELD_OF.get(k) or (X.get(k) or {}).get('f') or ''
    t = None
    T = TY.TYPES.get(k) if TY else None
    if T:
        if T.get('rx'):
            m = re.search(T['rx'], n.replace(',', ''))
            if m:
                v = float(m.group(1))
                t = next((lab for lab, rg, *_ in T['types'] if rg[0] <= v <= rg[1]), None)
        else:
            t = next((lab for lab, rx, *_ in T['types'] if re.search(rx, n)), None)
    bl = (TY.BRANDS.get(k) or (TY.BRANDS.get(f) if f in TY.BRAND_FIELDS else None)) if TY else None
    b = None
    if bl:
        hits = [(m.start(), lab) for lab, rx in bl for m in [re.search(rx, n)] if m]
        b = min(hits)[1] if hits else None
    return f, t, b, T


def extra(c):
    """상품 한 장에 붙일 (HTML, FAQ 추가, 품목). 정보가 없으면 ('', [], None)."""
    if not TY:
        return '', [], None
    nm, p, pid = c['n'], int(c['p']), str(c['pid'])
    k = item_of(nm, c.get('_uc'), p)
    f, t, b, T = _tb(k or '', nm)
    fb = ''
    try:
        import preview_dark as _pd, os as _o
        _p = _pd.photo(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), 'g:' + k) if k else None
        fb = _p['i'] if _p else ''
    except Exception:
        _p = None
    nu = nums(nm)
    raw = GF.specs(nm, k or '', f)[1] if (GF and k) else {}
    rows = [('품목', k or c.get('cat') or '상품')]
    if t:
        rows.append(('종류', t))
    if b:
        rows.append(('브랜드', b + (' (국내 회사)' if TY.ORIGIN.get(b) == '국내' else (' (해외 회사)' if TY.ORIGIN.get(b) == '해외' else ''))))
    for a, (txt, _) in nu.items():
        rows.append((a, txt))
    vals = {str(v) for _, v in rows} | {t_[0] for t_ in nu.values()}
    for a, v in raw.items():
        if a in ((T or {}).get('drop') or []) or str(v) in vals:
            continue
        if a not in dict(rows):
            rows.append((a, v))
    html = ''
    faq = []
    if len(rows) >= 2:
        html += ('<section class="sec box"><h3>상품 이름에서 읽은 사양</h3><table class="spec">' + ''.join(f'<tr><th>{E(a)}</th><td>{E(str(v))}</td></tr>' for a, v in rows)
                 + '</table><p class="pnote">상품 이름에 적힌 글자로 읽은 거라, 정확한 사양·옵션은 쿠팡 상세 화면에서 확인하세요.</p></section>')
    peers = [y for y in IDX.get(k, []) if y['id'] != pid] if k else []
    kname = k
    if len(peers) < 2:   # 품목을 못 찾으면 같은 분야 묶음(오늘 같은 목록에 있던 상품)과 비교
        peers = [{'id': (y.get('url') or '').strip('/').split('/')[-1], 'n': y['n'], 'p': y['p'], 'up': None, 'l': None} for y in (c.get('alts') or []) if y.get('n') and y.get('p')]
        kname = f'{c.get("cat") or "같은 분야"} 상품'
    say = []
    if kname and len(peers) >= 2:
        allp = sorted([y['p'] for y in peers] + [p])
        rk = allp.index(p) + 1
        med = statistics.median(allp)
        pos = '가장 싸요' if rk == 1 else ('가장 비싸요' if rk == len(allp) else f'{rk}번째로 싸요')
        say.append(f'오늘 내시간에가 본 {kname} {len(allp)}개 가운데 이 상품은 판매가로 {pos}. 가운데 값 {_w(med)}보다 ' + (f'{_w(med - p)} 싸요.' if p < med else (f'{_w(p - med)} 비싸요.' if p > med else '같아요.')))
        up = (c.get('unit') or (None, None))[1]
        ups = [y['up'] for y in peers if y.get('up')]
        if up and len(ups) >= 2:
            ul = c['unit'][0]
            cheaper = sum(1 for v in ups if v < up)
            say.append(f'{ul}당으로 바꿔 보면 {up:,.0f}원이고, 단위 가격이 있는 비슷한 상품 {len(ups)}개 중 {cheaper}개가 이보다 {ul}당 싸요.')
        for lab, (txt, base) in nu.items():
            pv = [nums(y['n']).get(lab) for y in peers]
            pv = [v[1] for v in pv if v]
            if len(pv) >= 2:
                m2 = statistics.median(pv)
                cmpw = '큰 편' if base > m2 * 1.15 else ('작은 편' if base < m2 * 0.85 else '비슷한 편')
                say.append(f'{jo(lab)} {txt}로, 이름에 {lab} 표시가 있는 비슷한 {kname} {len(pv)}개와 비교하면 {cmpw}이에요.')
        if t:
            tp = [y for y in peers if _tb(k, y['n'])[1] == t]
            if tp:
                tl = sorted([y['p'] for y in tp] + [p])
                say.append(f'같은 ‘{t}’ 종류 {len(tl)}개끼리 보면 가격 순으로 {tl.index(p) + 1}번째예요.')
        if b:
            bp = [y for y in peers if _tb(k, y['n'])[2] == b]
            if bp:
                say.append(f'오늘 목록에 같은 {b} 제품이 {len(bp)}개 더 있어요. 가장 싼 것은 {_w(min(y["p"] for y in bp))}이에요.')
    if say:
        html += f'<section class="sec box"><h3>{E(kname)} 중에서 이 상품은?</h3>' + ''.join(f'<p>{E(s)}</p>' for s in say) + '</section>'
    # 비슷한 상품 비교표
    if kname and peers:
        up = (c.get('unit') or (None, None))[1]
        pick = sorted(peers, key=lambda y: abs(((y.get('up') or 0) - up) if (up and y.get('up')) else (y['p'] - p)))[:5]
        pick = sorted(pick + [{'id': pid, 'n': nm, 'p': p, 'up': up, 'me': 1}], key=lambda y: y['p'])
        ul = (c.get('unit') or ('', None))[0]
        def th(y):
            src = y.get('i') or fb
            return (f'<img src="{E(src)}" alt="" loading="lazy" referrerpolicy="no-referrer"' + (f' data-fb="{E(fb)}"' if fb else '') + ' style="width:64px;height:64px;object-fit:cover;border-radius:10px;background:#fff;flex:none">') if src else ''
        def cell(y):
            if y.get('me'):
                return f'<span style="display:flex;gap:8px;align-items:center">{th(dict(y, i=c.get("i")))}<span>{E(y["n"][:60])}<span class="best">이 상품</span></span></span>'
            href = f'/상품/{U.quote(y["id"])}/' if y['id'] in LIVE else y.get('l')
            if not href:
                return f'<span style="display:flex;gap:8px;align-items:center">{th(y)}<span>{E(y["n"][:60])}</span></span>'
            rel = '' if y['id'] in LIVE else ' target="_blank" rel="nofollow sponsored noopener"'
            return f'<a href="{E(href or "#")}"{rel} style="display:flex;gap:8px;align-items:center">{th(y)}<span>{E(y["n"][:60])}</span></a>'
        tr = ''.join(f'<tr class="{"me" if y.get("me") else ""}"><td>{cell(y)}</td><td class="n">{_w(y["p"])}</td>'
                     + (f'<td class="n">{(str(round(y["up"])) + "원") if y.get("up") else "-"}</td>' if up else '')
                     + f'<td class="hide">{E(" · ".join(v for v in _tb(k or '', y["n"])[1:3] if v) or "-")}</td></tr>' for y in pick)
        html += (f'<section class="sec box"><h3>비슷한 {E(wa(kname))} 나란히 보기</h3><table class="cmp"><thead><tr><th>상품</th><th class="n">가격</th>' + (f'<th class="n">{E(ul)}당</th>' if up else '') + '<th class="hide">종류·브랜드</th></tr></thead>'
                 f'<tbody>{tr}</tbody></table><p class="pnote">오늘 같은 품목으로 잡힌 상품 중 값이 가까운 것을 골랐어요.</p></section>')
    # 맞는 사람 / 안 맞는 사람
    if t and T:
        ty = next(x for x in T['types'] if x[0] == t)
        try:
            _tp = _pd.photo(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), f'gt:{k}:{t}')
        except Exception:
            _tp = None
        html += ('<section class="sec box"><h3>이 상품이 맞는 사람·안 맞는 사람</h3>' + (f'<p><img src="{E(_tp["i"])}" alt="{E(t)} {E(k)} 예시 사진" loading="lazy" style="width:100%;max-width:360px;aspect-ratio:4/3;object-fit:cover;border-radius:12px"><br><small>{E(t)} {E(k)} 예시 사진 · {E(_tp["cr"])}</small></p>' if _tp else '') + f'<p><b>잘 맞아요</b> — {E(ty[2])}. {E(ty[3])}</p>'
                 f'<p><b>아쉬울 수 있어요</b> — {E(ty[4])} 이 점이 걸리면 다른 {E(T["name"])}의 {E(k)}를 같이 보세요.</p></section>')
        faq.append((f'이 {k} 상품은 어떤 종류예요?', f'상품 이름으로 보면 {ye(t + " " + k)} {ty[3]}'))
    if b and TY.ORIGIN.get(b):
        faq.append((f'{b} 제품 A/S는 어떻게 받아요?', ('국내 회사 제품이라 서비스센터를 찾기 쉬운 편이에요. 보증 기간은 제품 설명을 확인하세요.' if TY.ORIGIN[b] == '국내'
                                                 else '해외 회사 제품은 국내 정식 판매품인지, 병행수입·해외직구인지에 따라 A/S 창구가 달라요. 상세 화면의 A/S 안내를 확인하세요.')))
    if k and peers:
        ch = min(peers, key=lambda y: y['p'])
        faq.append((f'비슷한 {k} 중에 더 싼 건 없어요?', (f'오늘 본 {k} 중 가장 싼 건 {ch["n"][:40]}으로 {_w(ch["p"])}이에요. ' if ch['p'] < p else f'오늘 본 {k} 중에서는 이 상품이 가장 싸요. ')
                    + f'용량·종류가 다를 수 있으니 {k} 최저가 비교 페이지에서 같은 조건끼리 비교해 보세요.'))
    vs = VIDS.get(k) or [] if k else []
    if vs:
        v = next((v for v in vs if b and b.lower() in v[1].lower()), vs[0])   # 같은 브랜드 영상이 있으면 그걸로
        import preview_dark as _pdk
        lab = f'{b} {k} 영상' if (b and b.lower() in v[1].lower()) else f'이 품목({k}) 고르는 법'
        html += (f'<section class="sec box"><h3>▶ {E(lab)}</h3>{_pdk.video_cards([v[:5]], k)}<p>{E(v[1][:60])} — {E(v[5] if len(v) > 5 else v[3] + " 채널 영상이에요.")} 누르면 이 페이지에서 재생돼요.</p></section>')
    if k:
        html += (f'<section class="sec box" style="border:1px solid #8a93ff"><h3>{E(k)} 전체 최저가 비교</h3><p>이 상품 하나만 보지 말고, 오늘 {E(k)} 전체를 싼 순서·종류별·브랜드별로 비교해 보세요. '
                 f'평소보다 내린 상품과 고르는 법도 정리했어요.</p><p><a class="go" data-guide="{E(k)}" href="/생필품/{U.quote(k)}/" style="display:inline-block;padding:9px 14px;border-radius:10px;background:rgba(138,147,255,.18);color:#e9ebff;text-decoration:none">{E(k)} 최저가 비교 보러 가기 →</a></p></section>')
    try:
        import ui2 as _ui2
        html = _ui2.price_graph([list(x) for x in (c.get('series') or [])], '가격 그래프 (기간 선택)', '', p, sid='pg2p') + html
        html = f'<div{_ui2.fav_attrs(pid, nm, p, c.get("i"), "/상품/" + U.quote(pid) + "/")} style="margin:10px 0"><span class="pnote">♡를 누르면 찜한 상품에 담겨요. 찜한 뒤 값이 내리면 오른쪽에 표시돼요.</span></div>' + html
    except Exception:
        pass
    import guide_filter as _gf
    html += _gf.IMGFIX + (f'<script>window.HLFB={json.dumps(fb)}</script>' if fb else '')
    if _p:
        html += f'<p class="pnote">품목 예시 사진: {E(_p["cr"])}</p>'
    return html, faq, k
