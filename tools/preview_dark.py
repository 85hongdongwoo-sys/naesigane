"""다크 모드 핫딜 메인 시안(/preview/hotdeal-dark/)을 빌드 때마다 오늘 데이터로 다시 만든다.

- 시안이라 검색 제외(noindex), 메뉴 연결 없음.
- 템플릿: tools/preview_dark.tpl.html  →  _site/preview/hotdeal-dark/index.html + data.json
사용: build.py 끝에서 make(ROOT, OUT, CFG) 호출
"""
import html, json, os, re, datetime
from urllib.parse import quote

E = html.escape


def _load(p, default):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return default


def _views(s):
    m = re.match(r'([\d.]+)(만)?', str(s or '0'))
    return float(m.group(1)) * (10000 if m.group(2) else 1) if m else 0


def _clean_ser(ser):
    '''표본이 적어 튄 날(보통 값의 1.8배 넘게 벗어난 날)은 뺀다'''
    v = sorted(x[1] for x in ser if x[1])
    if not v:
        return []
    m = v[len(v) // 2]
    return [x for x in ser if x[1] and m / 1.8 <= x[1] <= m * 1.8]


def make(ROOT, OUT, CFG):
    tpl = os.path.join(ROOT, 'tools', 'preview_dark.tpl.html')
    D = _load(os.path.join(ROOT, 'data', 'deals', 'live', 'deals.json'), {})
    H = _load(os.path.join(ROOT, 'data', 'deals', 'live', 'hist.json'), {})
    if not os.path.exists(tpl) or not D.get('best'):
        print('preview_dark: 데이터 없음, 건너뜀')
        return
    HI = H.get('items') or {}
    cat_meta = {c['name']: c for c in _load(os.path.join(ROOT, 'data', 'deals', 'catalog.json'), {}).get('items', [])}

    cats, items, seen_id = [], [], set()
    for v in D['best']['cats'].values():
        cats.append(v['name'])
        for i in v['items']:
            if not (i.get('p') and i.get('l') and i.get('i')):
                continue
            if i['id'] in seen_id:   # 같은 상품이 여러 분야에 겹치면 한 번만
                continue
            seen_id.add(i['id'])
            ser = sorted(((HI.get(i['id']) or {}).get('p') or {}).items())[-45:]
            p = int(i['p']); u = i.get('usual'); d = int(i.get('drop') or 0); lo = i.get('lo'); mix = bool(i.get('mix'))
            seq = [x[1] for x in ser[-15:]]
            t0 = ser[-1][1] if ser and ser[-1][0] == D.get('date') else None
            if not mix and (sum(1 for a, b in zip(seq, seq[1:]) if a and abs(b / a - 1) > 0.35) >= 2 or (t0 and abs(p / t0 - 1) > 0.35)):
                mix = True   # 옵션(묶음 수)이 섞인 상품: 같은 값대끼리만 비교
                same = [x for x in seq if abs(x / p - 1) <= 0.2]
                prev = [x for x in (seq[:-1] if seq and seq[-1] == p else seq) if abs(x / p - 1) <= 0.2]
                u = round(sorted(prev)[len(prev) // 2]) if len(prev) >= 3 else None
                d = round((1 - p / u) * 100) if u else 0
                lo = min(same) if same else p
            if t0 and t0 != p and abs(p / t0 - 1) <= 0.35:   # 같은 날 나중에 다시 확인한 값이 있으면 그 값으로
                p = t0; d = round((1 - p / u) * 100) if u else 0
            if not mix and d >= 45 and (HI.get(i['id']) or {}).get('c') == '_best' and not any(abs(x / p - 1) <= 0.2 for x in seq[:-1] if ser and ser[-1][0] == D.get('date')) and not any(abs(x / p - 1) <= 0.2 for x in seq if not (ser and ser[-1][0] == D.get('date'))):
                mix = True; u = None; d = 0   # 처음 보는 큰 폭 하락 = 다른 옵션일 가능성
            if d < 0:
                d = 0
            items.append({'id': i['id'], 'n': i['n'], 'p': p, 'u': u, 'd': d, 'm': 1 if mix else 0,
                          'days': int(i.get('days') or len(ser)), 'lo': lo, 'l': i['l'], 'i': i['i'],
                          'r': bool(i.get('r')), 'c': v['name'], 'h': ser})
    # 분야마다: 내린 상품 전부 + 최근 최저가 + 나머지 조금
    pick, per = [], {}
    def add(x, cap):
        if x in pick or per.get(x['c'], 0) >= cap:
            return
        per[x['c']] = per.get(x['c'], 0) + 1
        pick.append(x)
    for x in sorted(items, key=lambda x: -x['d']):
        if x['d'] > 0:
            add(x, 40)
    for x in items:
        if x['lo'] is not None and x['p'] <= x['lo'] and x['days'] >= 5:
            add(x, 50)
    for x in items:
        add(x, 16)

    units = []
    for k, v in (D.get('cats') or {}).items():
        its = [i for i in (v.get('items') or []) if i.get('up') and i.get('l') and i.get('i')]
        if not its:
            continue
        b = min(its, key=lambda i: i['up'])
        units.append({'k': k, 'pl': cat_meta.get(k, {}).get('per_label', '1개당'), 'up': b['up'], 'n': b['n'], 'p': int(b['p']),
                      'l': b['l'], 'i': b['i'], 'cnt': len(v.get('items') or []),
                      'ser': _clean_ser(sorted((H.get('cat') or {}).get(k, {}).items())[-30:])})
    tb = _load(os.path.join(ROOT, 'data', 'deals', 'toss_best.json'), {}).get('items', [])
    toss = [{'n': t['name'], 'l': t['url'], 'i': t['img'], 'v': t.get('views')}
            for t in sorted([t for t in tb if not t.get('soldout')], key=lambda t: -_views(t.get('views')))[:20]]

    data = {'date': D.get('date'), 'time': D.get('time'), 'total': D.get('total'), 'cats': cats, 'items': pick,
            'units': units, 'toss': toss}
    # 상품 가격 기록 페이지 시안: 깨끗하게 내린 상품, 먹거리, 옵션 섞인 상품 하나씩
    picks = []
    def first(f):
        for x in sorted(pick, key=lambda x: -x['d']):
            if f(x) and x['id'] not in picks:
                picks.append(x['id']); return
    first(lambda x: not x['m'] and x['d'] >= 20 and len(x['h']) >= 7 and '건전지' in x['n'])
    first(lambda x: not x['m'] and x['d'] >= 20 and len(x['h']) >= 7)
    first(lambda x: not x['m'] and x['c'] == '식품' and x['d'] > 0 and len(x['h']) >= 7)
    first(lambda x: x['m'] and len(x['h']) >= 7)
    data['pp'] = make_products(ROOT, OUT, D, HI, data, picks)
    od = os.path.join(OUT, 'preview', 'hotdeal-dark')
    os.makedirs(od, exist_ok=True)
    json.dump(data, open(os.path.join(od, 'data.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    # ---- 검색에 읽히는 글 (빌드 때 숫자를 채워 정적 HTML로) ----
    rows = []
    for v in D['best']['cats'].values():
        its = [i for i in v['items'] if i.get('p')]
        dr = [i for i in its if (i.get('drop') or 0) > 0]
        top = max(dr, key=lambda i: i['drop']) if dr else None
        lows = sum(1 for i in its if i.get('lo') is not None and i['p'] <= i['lo'] and (i.get('days') or 0) >= 5)
        rows.append((v['name'], len(its), len(dr), lows, top))
    dt = datetime.date.fromisoformat(D['date'])
    md = f'{dt.month}월 {dt.day}일'
    tr = ''.join(f'<tr><td>{E(n)}</td><td>{c:,}개</td><td>{k}개</td><td>{lo}개</td><td>{(E(t["n"][:30]) + " <b>-" + str(t["drop"]) + "%</b>") if t else "-"}</td></tr>' for n, c, k, lo, t in rows)
    best3 = sorted([x for x in pick if x['d'] > 0], key=lambda x: -x['d'])[:5]
    b3 = ''.join(f'<li><b>{E(x["n"][:40])}</b>: 평소 {x["u"]:,}원 안팎에서 지금 {x["p"]:,}원으로 {x["d"]}% 내렸어요.</li>' for x in best3 if x.get('u'))
    ut = ''.join(f'<tr><td>{E(u["k"])}</td><td>{E(u["pl"])} {round(u["up"]):,}원</td><td>{E(u["n"][:34])}</td><td>{u["p"]:,}원</td></tr>' for u in units[:20])
    info = open(os.path.join(ROOT, 'tools', 'preview_dark.info.html'), encoding='utf-8').read()
    info = (info.replace('{{MD}}', md).replace('{{TIME}}', E(D.get('time') or '')).replace('{{TOTAL}}', f'{D.get("total") or 0:,}')
                .replace('{{ROWS}}', tr).replace('{{BEST}}', b3).replace('{{UNITS}}', ut))
    faq = re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', info, re.S)
    strip = lambda s: re.sub(r'<[^>]+>', '', s)
    ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": f"{md} 쿠팡 핫딜",
           "itemListElement": [{"@type": "ListItem", "position": n + 1, "item": {"@type": "Product", "name": x['n'], "image": x['i'],
                                "offers": {"@type": "Offer", "price": x['p'], "priceCurrency": "KRW", "url": x['l']}}}
                               for n, x in enumerate(best3 + [x for x in pick if x['d'] > 0][5:20])]},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": strip(q), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in faq]}]
    page = open(tpl, encoding='utf-8').read()
    page = scene_photos(ROOT, page)
    page = (page.replace('<!--LD-->', ''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + '</script>' for x in ld))
                .replace('<!--INFO-->', info)
                .replace('{{SB_URL}}', json.dumps(CFG.get('supabase_url') or ''))
                .replace('{{SB_KEY}}', json.dumps(CFG.get('supabase_anon_key') or ''))
                .replace('{{V}}', D.get('date', '') + D.get('time', '').replace(':', '')))
    open(os.path.join(od, 'index.html'), 'w', encoding='utf-8').write(page)
    print('preview_dark:', len(pick), '상품,', len(units), '단위가격,', len(toss), '선착순')


CAT_TIPS = {
    '식품': ['같은 이름이라도 중량·등급이 바뀌니 100g당 가격을 먼저 보세요.', '신선식품은 원산지와 냉장·냉동 여부, 받을 시간을 확인하세요.', '오래 두는 식품은 큰 묶음이 단위 가격에서 유리한 경우가 많아요.'],
    '생활용품': ['화장지는 롤 길이(m)와 겹수, 세제는 1회 사용량까지 함께 보세요.', '리필 상품은 본품보다 단위 가격이 낮은 경우가 많아요.', '묶음 수가 바뀌면 값이 내려 보일 수 있으니 옵션 이름을 확인하세요.'],
    '주방용품': ['지퍼백·랩·호일은 장수와 크기를 함께 비교하세요.', '오래 쓰는 물건은 할인 폭보다 코팅·사용 가능한 열원 같은 조건이 더 중요해요.', '종이컵·젓가락 같은 소모품은 1개당 가격으로 비교하면 정확해요.'],
    '출산·유아': ['기저귀·분유는 단계와 체중 구간이 맞는지가 먼저예요.', '단계가 곧 바뀔 때는 큰 묶음보다 작은 묶음이 낭비가 적어요.', '체험팩은 새 브랜드를 시험해 보기에 좋아요.'],
    '건강식품': ['1일 섭취량 기준으로 며칠 분량인지 계산해 하루 가격으로 비교하세요.', '함량 표기 단위가 상품마다 달라 실제 양이 다를 수 있어요.', '복용 중인 약이 있다면 성분을 약사와 먼저 확인하세요.'],
    '뷰티': ['대용량 세트는 단위 가격이 낮지만 처음 쓰는 제품은 작은 용량으로 먼저 써 보세요.', '유통기한과 개봉 후 사용 기간을 함께 보세요.', '기획 세트는 구성품이 바뀌는 경우가 있어 구성을 확인하세요.'],
    '가전·디지털': ['모델 번호가 한 글자만 달라도 출시 연도와 사양이 달라요.', '설치비·배송 조건·보증 기간까지 더한 총액으로 비교하세요.', '건전지·충전기 같은 소모품은 1개당 가격으로 비교하세요.'],
    '홈인테리어': ['크기(가로·세로·높이)를 집 공간과 먼저 맞춰 보세요.', '조립 여부와 배송 방식(문 앞·설치)을 확인하세요.', '색상 옵션마다 값이 다를 수 있어요.'],
    '반려동물': ['사료는 1kg당 가격으로 비교하고, 바꿀 때는 기존 사료와 섞어 천천히 바꾸세요.', '배변패드·모래는 장수와 흡수력, 1회 사용량을 함께 보세요.', '간식은 원재료와 나트륨 표기를 확인하세요.'],
    '스포츠·레저': ['사이즈 표를 꼭 확인하고, 교환·반품 조건을 먼저 보세요.', '캠핑용품은 무게와 수납 크기를 함께 비교하세요.', '시즌 끝 무렵에 값이 크게 내리는 경우가 많아요.'],
    '자동차용품': ['차종·연식에 맞는 규격인지 먼저 확인하세요.', '워셔액·엔진오일은 1L당 가격으로 비교하세요.', '겨울용·여름용 구분이 있는 상품은 계절을 확인하세요.'],
    '완구·취미': ['사용 연령 표시와 안전 인증(KC)을 확인하세요.', '건전지 포함 여부를 확인하세요.', '구성품 개수가 바뀌는 경우가 있어 옵션 이름을 보세요.'],
    '문구·오피스': ['볼펜·클립 같은 소모품은 1개당 가격으로 비교하세요.', '용지는 평량(g/㎡)과 매수를 함께 보세요.', '사무실용은 큰 묶음이 단위 가격에서 유리해요.'],
}


def _won(n):
    return f'{round(n):,}원'


def render_product(c, tpl):
    """상품 가격 기록 페이지 한 장. c: pid,n,p,l,i,r,cat,series[[날짜,가격]],date,time,spec,unit(이름,단가),rank,
    compare[{pid,n,p,up,i,url}], alts[{n,p,d,l,i,url}], ended, head, home"""
    pid, nm, p = c['pid'], c['n'], int(c['p'])
    dt = datetime.date.fromisoformat(c['date'])
    when = f'{dt.month}월 {dt.day}일 {c.get("time", "")}'
    h = [list(x) for x in (c.get('series') or [])] or [[c['date'], p]]
    if h[-1][0] != c['date']:
        h.append([c['date'], p])
    else:
        h[-1][1] = p
    vals = [v for _, v in h]
    seq = vals[-15:]
    jumps = sum(1 for a, b in zip(seq, seq[1:]) if a and abs(b / a - 1) > 0.35)
    mix = jumps >= 2
    same = [v for v in vals if abs(v / p - 1) <= 0.2] if mix else vals
    cmp_h = [s_ for s_ in h if s_[1] in same]
    lo, hi = min(same), max(same)
    mid = sorted(same)[len(same) // 2]
    avg = sum(same) / len(same)
    prev = [v for v in (same[:-1] if same and same[-1] == p else same)]
    u = sorted(prev)[len(prev) // 2] if len(prev) >= 3 else None
    d = round((1 - p / u) * 100) if u and u > p else 0
    lo_d = next(s_[0] for s_ in cmp_h if s_[1] == lo); hi_d = next(s_[0] for s_ in cmp_h if s_[1] == hi)
    changes = sum(1 for a, b in zip(vals, vals[1:]) if a != b)
    days = len(h)
    md = lambda s_: f'{int(s_[5:7])}월 {int(s_[8:])}일'
    n_txt = f'같은 옵션 값대로 확인한 {len(same)}번' if mix else f'기록한 {days}일'
    if c.get('ended'):
        vcls, vt, vx = 'w', '판매가 끝났을 수 있어요', '오늘 목록에서 빠진 상품이에요. 품절이거나 판매가 끝났을 수 있으니 아래 비슷한 상품을 확인해 보세요.'
    elif days < 5:
        vcls, vt, vx = '', '가격 기록을 쌓는 중이에요', f'아직 {days}일만 기록했어요. 닷새가 넘으면 평소 가격과 비교해 판단해 드려요.'
    elif p <= lo:
        vcls, vt, vx = 'g', '✔ 지금 사기 좋아요', f'{n_txt} 가운데 지금 값이 가장 낮아요.' + (f' 평소({_won(mid)})보다 {_won(mid - p)} 저렴해요.' if mid > p else '')
    elif d >= 10:
        vcls, vt, vx = 'g', f'✔ 평소보다 {d}% 저렴해요', f'평소 {_won(u)} 안팎인데 지금 {_won(p)}이에요. 기록 최저 {_won(lo)}({md(lo_d)})보다는 {_won(p - lo)} 높아요.'
    elif p > mid * 1.05:
        vcls, vt, vx = 'w', '⏳ 조금 기다려 보세요', f'평소({_won(mid)})보다 {round((p / mid - 1) * 100)}% 비싸요. {md(lo_d)}에는 {_won(lo)}였어요.'
    else:
        vcls, vt, vx = '', '평소 가격이에요', f'{n_txt} 동안의 보통 값({_won(mid)})과 비슷해요. 급하지 않다면 값이 내릴 때 사도 돼요.'
    pos = 50 if hi == lo else max(0, min(100, (p - lo) / (hi - lo) * 100))
    cat = c.get('cat') or '상품'
    # ---- 가격 분석 (PriceSpy·Keepa식) ----
    ins = []
    sv = [v for v in vals if not mix or abs(v / p - 1) <= 0.2]
    pre = sv[-8:-1]
    if len(sv) >= 8 and pre and max(pre) >= mid * 1.08 and p <= mid:
        k = len(pre) - pre.index(max(pre))
        if p >= mid * 0.97:
            ins.append(('w', '할인처럼 보여도 평소 값이에요', f'{k}일 전에 {_won(max(pre))}까지 올랐다가 지금 {_won(p)}으로 돌아왔어요. 올랐던 값과 비교하면 내린 것처럼 보이지만, 평소 가격({_won(mid)}) 그대로예요.'))
        else:
            ins.append(('w', '할인 직전에 값을 올렸던 상품이에요', f'{k}일 전에 {_won(max(pre))}까지 올랐다가 지금 {_won(p)}으로 내렸어요. 올랐던 값 기준으로는 크게 내린 것 같지만, 평소({_won(mid)}) 기준으로는 {round((1 - p / mid) * 100)}% 내린 거예요.'))
    eps, prev_low = [], False
    for i_, v in enumerate(sv):
        low = v <= mid * 0.95
        if low and not prev_low:
            eps.append(i_)
        prev_low = low
    if len(eps) >= 2:
        gap = round((eps[-1] - eps[0]) / (len(eps) - 1))
        ins.append(('g', f'보통 {gap}일쯤마다 값이 내려요', f'기록한 {len(sv)}번 중 평소보다 5% 넘게 내린 때가 {len(eps)}번 있었어요. 급하지 않다면 다음 할인 때를 노려도 돼요.'))
    elif len(eps) == 1 and len(sv) >= 7:
        ins.append(('', '할인이 자주 오지 않는 상품이에요', f'기록한 {len(sv)}번 중 평소보다 5% 넘게 내린 때는 한 번뿐이었어요.'))
    elif len(sv) >= 7:
        ins.append(('', '값이 거의 내리지 않는 상품이에요', f'기록한 {len(sv)}번 동안 평소보다 5% 넘게 내린 적이 없어요. 기다려도 크게 싸지지 않을 수 있어요.'))
    if len(sv) >= 3:
        y = sv[-2]
        if y and p != y:
            ins.append(('g' if p < y else 'w', f'어제보다 {_won(abs(p - y))} ' + ('내렸어요' if p < y else '올랐어요'), f'직전 확인 가격은 {_won(y)}였어요.'))
    if p > lo:
        ins.append(('', f'기록 최저보다 {round((p / lo - 1) * 100)}% 비싸요', f'가장 저렴했던 {md(lo_d)}의 {_won(lo)}와 {_won(p - lo)} 차이예요.'))
    ins_html = ('<section class="sec"><h2>가격 분석</h2><div class="ins">' + ''.join(f'<div class="{k}"><b>{E(t)}</b><p>{E(x)}</p></div>' for k, t, x in ins) + '</div></section>') if ins else ''
    var = c.get('variants') or []
    var_html = ''
    if var:
        allv = sorted(var + [{'n': nm, 'p': p, 'up': (c.get('unit') or (None, None))[1], 'url': None, 'i': c.get('i'), 'me': 1}], key=lambda y: (y['up'] is None, y['up'] or y['p']))[:12]
        ul = (c.get('unit') or ('1개', None))[0]
        var_html = ('<section class="sec box"><h3>같은 상품 다른 묶음·판매자</h3><table class="cmp"><thead><tr><th>상품</th><th class="n">가격</th><th class="n">' + E(ul) + '당</th></tr></thead><tbody>'
                    + ''.join(f'<tr class="{"me" if y.get("me") else ""}"><td>' + (f'<a href="{E(y["url"])}">' if y.get('url') else '<a>') + (f'<img loading="lazy" src="{E(y["i"])}" alt="">' if y.get('i') else '') + f'<span>{E(y["n"])}' + ('<span class="best">이 상품</span>' if y.get('me') else '') + f'</span></a></td><td class="n">{_won(y["p"])}</td><td class="n">' + (f'{round(y["up"]):,}원' if y.get('up') else '-') + '</td></tr>' for y in allv)
                    + '</tbody></table><p class="pnote">이름이 같은 상품의 다른 묶음 수·판매자예요. 묶음이 커질수록 1개당 가격이 내려가는지 확인해 보세요.</p></section>')
    chips = ''.join(f'<span>{E(x)}</span>' for x in [cat, '로켓배송' if c.get('r') else '판매자 배송', f'가격 기록 {days}일'] + ([c['rank']] if c.get('rank') else []))
    was = (f'<s>{_won(u)}</s><em>-{d}%</em>' if u and d > 0 else '')
    mixh = ('<p class="mix">이 상품 번호에는 묶음 수가 다른 옵션이 여러 개 있어서, 날마다 다른 옵션 값이 잡혀 가격이 크게 오르내려 보여요. 그래서 지금 값과 비슷한 값대끼리만 비교했어요. 쿠팡에서 옵션 이름과 개수를 꼭 확인하세요.</p>' if mix else '')
    st = [('지금 가격', _won(p), when, ''), ('평소 가격', _won(mid), '기록의 가운데 값', ''), ('기록 최저', _won(lo), md(lo_d), 'lo'), ('기록 최고', _won(hi), md(hi_d), 'hi'),
          ('평균', _won(avg), f'{len(same)}번 확인', ''), ('최저와 차이', '같아요' if p == lo else '+' + _won(p - lo), '지금 − 기록 최저', ''),
          ('가격 바뀐 횟수', f'{changes}번', f'{days}일 동안', ''), ('기록 기간', f'{days}일', f'{md(h[0][0])}부터', '')]
    stats = ''.join(f'<div class="{k}"><span>{E(a)}</span><b>{E(b)}</b><small>{E(x)}</small></div>' for a, b, x, k in st)
    sp = c.get('spec'); un = c.get('unit')
    say = [f'{when} 기준 쿠팡 가격은 {_won(p)}이에요.']
    if sp:
        say.append(f'구성은 {sp["t"]}이고, ' + ', '.join(f'{a} {round(b):,}원' for a, b in sp['u']) + '이에요.')
    say.append(f'내시간에가 {md(h[0][0])}부터 {days}일 동안 기록한 가격은 가장 저렴할 때 {_won(lo)}({md(lo_d)}), 가장 비쌀 때 {_won(hi)}({md(hi_d)})였고, 보통은 {_won(mid)} 안팎이었어요.')
    say.append((f'그동안 가격이 {changes}번 바뀌었어요. ' + ('자주 오르내리는 상품이라 급하지 않다면 최저가 근처로 내려올 때를 기다려 볼 만해요.' if changes >= days / 3 else '가격이 비교적 안정적인 상품이에요.')) if changes else '기록하는 동안 가격이 한 번도 바뀌지 않았어요. 지금 값이 이 상품의 보통 가격이에요.')
    if c.get('rank'):
        say.append(c['rank'] + '.')
    say.append(vx)
    say.append('로켓배송 상품이라 보통 다음 날 받아요. 와우 회원이 아니면 금액에 따라 배송비가 붙을 수 있어요.' if c.get('r') else '판매자 배송 상품이라 배송비와 도착일이 판매자마다 달라요. 결제 화면에서 총액을 확인하세요.')
    rows, pv = [], None
    for dte, v in h:
        ch = '' if pv is None else ('–' if v == pv else (f'<span class="dn">▼ {_won(pv - v)}</span>' if v < pv else f'<span class="up">▲ {_won(v - pv)}</span>'))
        rows.append(f'<tr><td>{md(dte)}</td><td class="n">{_won(v)}</td><td class="n">{ch}</td></tr>'); pv = v
    rows = rows[::-1]
    more = (f'<details class="more"><summary>날짜별 가격 {len(rows) - 8}일 더 보기</summary><table class="days"><tbody>{"".join(rows[8:])}</tbody></table></details>' if len(rows) > 8 else '')
    spec_rows = [('상품 이름', nm), ('분야', cat), ('배송', '로켓배송(보통 다음 날)' if c.get('r') else '판매자 배송')]
    if sp:
        spec_rows.append(('구성', sp['t']))
        spec_rows += [(a.replace('당', ' 가격'), f'{round(b):,}원') for a, b in sp['u']]
    if un:
        spec_rows.append((f'{un[0]}당 가격', f'{round(un[1]):,}원'))
    spec_rows += [('쿠팡 상품번호', pid), ('가격 기록 시작', md(h[0][0])), ('가격 확인 시각', when)]
    spec_html = '<section class="sec box"><h3>상품 정보</h3><table class="spec">' + ''.join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in spec_rows) + '</table></section>'
    cmp_ = c.get('compare') or []
    cmp_html = ''
    if cmp_ and un:
        allr = sorted(cmp_ + [{'pid': pid, 'n': nm, 'p': p, 'up': un[1], 'i': c.get('i'), 'url': None, 'me': 1}], key=lambda y: y['up'])[:12]
        best = allr[0]['up']
        tr = ''.join(f'<tr class="{"me" if y.get("me") else ""}"><td>' + (f'<a href="{E(y["url"])}">' if y.get('url') else '<a>') + (f'<img loading="lazy" src="{E(y["i"])}" alt="">' if y.get('i') else '') + f'<span>{E(y["n"])}' + ('<span class="best">이 상품</span>' if y.get('me') else ('<span class="best">1개당 가장 저렴</span>' if y['up'] == best else '')) + f'</span></a></td><td class="n">{_won(y["p"])}</td><td class="n">{un[0]}당 {round(y["up"]):,}원</td><td class="n hide">' + ('' if y['up'] == best else f'+{round((y["up"] / best - 1) * 100)}%') + '</td></tr>' for y in allr)
        cmp_html = f'<section class="sec box"><h3>같은 품목 {un[0]}당 가격 비교</h3><table class="cmp"><thead><tr><th>상품</th><th class="n">가격</th><th class="n">{un[0]}당</th><th class="n hide">차이</th></tr></thead><tbody>{tr}</tbody></table><p class="pnote">오늘 확인한 같은 품목 상품을 {un[0]}당 가격 순으로 세웠어요. 묶음 크기가 달라도 이 표로 비교하면 정확해요.</p></section>'
    alts = c.get('alts') or []
    alt = ('<section class="sec"><h2>비슷한 상품</h2><div class="alt">' + ''.join(
        f'<a href="{E(y["url"])}"><div class="im">' + (f'<img loading="lazy" src="{E(y["i"])}" alt="">' if y.get('i') else '') + f'</div><div><b>{_won(y["p"])}</b>' + (f' <em>-{y["d"]}%</em>' if y.get('d') else '') + f'<span>{E(y["n"])}</span></div></a>' for y in alts[:8]) + '</div></section>') if alts else ''
    tips = ''.join(f'<li>{E(t)}</li>' for t in CAT_TIPS.get(cat, ['옵션 이름의 개수와 용량을 확인하세요.', '배송비를 더한 총액으로 비교하세요.', '가격 기록 그래프로 평소 가격을 확인하세요.']))
    faq = [(f'{nm} 지금 가격은 얼마예요?', f'{when} 기준 쿠팡에서 {_won(p)}이에요. 쿠팡 가격은 하루에도 여러 번 바뀌어요.'),
           (f'{nm} 가장 저렴했을 때는 언제예요?', f'내시간에가 기록한 {days}일 중에는 {md(lo_d)}에 {_won(lo)}으로 가장 저렴했어요.'),
           (f'{nm} 평소 가격은 얼마예요?', f'기록한 가격의 가운데 값은 {_won(mid)}이고, 평균은 {_won(avg)}이에요.')]
    if sp:
        faq.append((f'{nm} 1개당 가격은 얼마예요?', f'구성 {sp["t"]} 기준 ' + ', '.join(f'{a} {round(b):,}원' for a, b in sp['u']) + '이에요.'))
    faq += [('지금 사도 될까요?', vx), ('여기서 사면 더 비싸지나요?', '아니요. 같은 쿠팡 상품 페이지로 연결돼요. 내시간에는 쿠팡 파트너스 수수료를 받지만, 사는 사람이 내는 값은 같아요.')]
    try:   # 상품만의 정보로 보강 (tools/product_plus.py)
        import product_plus as _pp
        pp_html, pp_faq, pp_k = _pp.extra(c)
    except Exception as _e:
        print('상품 보강 실패', pid, _e); pp_html, pp_faq, pp_k = '', [], None
    faq = faq[:4] + pp_faq + faq[4:]
    faq_html = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)
    ld = [{"@context": "https://schema.org", "@type": "Product", "name": nm, "sku": pid, "category": pp_k or cat, **({"image": c['i']} if c.get('i') else {}),
           **({} if c.get('ended') else {"offers": {"@type": "Offer", "price": p, "priceCurrency": "KRW", "url": c.get('abs') or c['l'], "availability": "https://schema.org/InStock"}})},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    if c.get('crumb_ld'):
        ld.append(c['crumb_ld'])
    short = nm if len(nm) <= 24 else nm[:24] + '…'
    title = f'{nm[:52]} 가격 기록 {_won(p)}' + (f' · {un[0]}당 {round(un[1]):,}원' if un else '') + ' | 내시간에'   # 상품 고유 이름 중심 ('최저가' 같은 일반 검색어는 품목 가이드가 맡아요)
    desc = f'{nm[:60]} 쿠팡 가격 기록. 지금 {_won(p)}, 기록 최저 {_won(lo)}({md(lo_d)}), 평소 {_won(mid)}. 날짜별 가격 그래프와 지금 사도 되는지 판단을 확인하세요.'
    rep = {'{{TITLE}}': E(title), '{{DESC}}': E(desc), '{{HEAD}}': c.get('head', '<meta name="robots" content="noindex,nofollow">'), '{{HOME}}': c.get('home', '/'),
           '{{CAT}}': E(cat), '{{SHORT}}': E(short), '{{IMG}}': E(c.get('i') or ''), '{{NAME}}': E(nm), '{{ID}}': E(pid), '{{CHIPS}}': chips,
           '{{P}}': _won(p), '{{WAS}}': was, '{{WHEN}}': E(when), '{{VCLS}}': vcls, '{{VTITLE}}': E(vt), '{{VTEXT}}': E(vx),
           '{{POS}}': f'{pos:.0f}', '{{LO}}': _won(lo), '{{MID}}': _won(mid), '{{HI}}': _won(hi), '{{MIX}}': mixh, '{{LINK}}': E(c['l']),
           '{{STATS}}': stats, '{{SAY}}': ''.join(f'<p>{E(x)}</p>' for x in say), '{{DAYS}}': ''.join(rows[:8]), '{{DAYSMORE}}': more,
           '{{SPEC}}': ins_html + var_html + spec_html + pp_html, '{{CMP}}': cmp_html, '{{ALT}}': alt, '{{TIPS}}': tips, '{{FAQ}}': faq_html,
           '{{SERIES}}': json.dumps(cmp_h if mix else h), '{{MIDV}}': str(mid), '{{LOV}}': str(lo),
           '<!--LD-->': ''.join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>' for o in ld)}
    out = tpl
    for k, v in rep.items():
        out = out.replace(k, v)
    if 'data-yt=' in pp_html and 'id="ytm"' not in out:
        out = out.replace('</body>', '<style>' + VIDEO_CSS + '</style>' + VIDEO_JS + '</body>', 1)
    # 본문이 3,000자보다 짧으면 사이트맵에서 빼요 (얇은 페이지를 늘리지 않아요. 검색 공개 여부는 기존 기준 그대로)
    _m = out[out.find('<main'):out.find('</main>')]
    _t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', '', _m, flags=re.S)))
    c['_len'] = len(_t)
    if len(_t) < 3000:
        c['_thin'] = True
    return unify(out, '/')


def make_products(ROOT, OUT, D, HI, data, picks):
    tpl_p = os.path.join(ROOT, 'tools', 'preview_product.tpl.html')
    if not os.path.exists(tpl_p):
        return []
    tpl = open(tpl_p, encoding='utf-8').read()
    by_id = {x['id']: x for x in data['items']}
    made = []
    for pid in picks:
        x = by_id.get(pid)
        if not x:
            continue
        alts = [dict(y, url='/preview/product-dark/' + y['id'] + '/' if y['id'] in picks else y['l']) for y in data['items'] if y['c'] == x['c'] and y['id'] != pid and y['d'] > 0][:8]
        c = {'pid': pid, 'n': x['n'], 'p': x['p'], 'l': x['l'], 'i': x['i'], 'r': x['r'], 'cat': x['c'], 'series': x['h'], 'date': D['date'], 'time': D.get('time', ''),
             'alts': alts, 'home': '/preview/hotdeal-dark/'}
        od = os.path.join(OUT, 'preview', 'product-dark', pid)
        os.makedirs(od, exist_ok=True)
        open(os.path.join(od, 'index.html'), 'w', encoding='utf-8').write(render_product(c, tpl))
        made.append(pid)
    return made


GENERIC = {'크리스마스', '국내산', '프리미엄', '대용량', '무료', '신상', '인기', '정품', '최신', '고급'}


def build_brands(ROOT, write, url_path, abs_url, products, date, time, ga=''):
    """검색량 확인된 '브랜드+품목' 키워드마다 한 페이지. products: [{pid,n,p,l,i,r,cat,up,ul,lo,days,url}]"""
    import re as _re
    A = (_load(os.path.join(ROOT, 'data', 'keywords', 'all.json'), {}) or {}).get('k') or {}
    if not A or not products:
        return []
    nz = lambda x: _re.sub(r'\s+', '', str(x)).lower()
    first = {}
    for x in products:
        for t in set(_re.findall(r'[가-힣A-Za-z]{2,}', _re.sub(r'^\[[^\]]*\]\s*', '', x['n']))[:3]):   # 이름 앞쪽 세 낱말
            first[t] = first.get(t, 0) + 1
    gen = GENERIC | {c['name'] for c in _load(os.path.join(ROOT, 'data', 'deals', 'catalog.json'), {}).get('items', [])} | {'무라벨', '대용량', '세트', '리필', '오리지널', '블랙', '화이트', '실속형', '고급형', '무선', '휴대용', '강아지', '고양이', '아기', '유아', '여성', '남성', '로켓프레시', '선물', '기획'}
    brands = sorted([b for b, c in first.items() if c >= 3 and b not in gen], key=len, reverse=True)
    for x in products:
        x['_z'] = nz(x['n'])
    cands = []
    for k, (tot, pc, cp) in A.items():
        if tot < 1000:
            continue
        kz = nz(k)
        b = next((b for b in brands if kz.startswith(nz(b)) and len(kz) > len(nz(b))), None)
        if not b:
            continue
        rest = kz[len(nz(b)):]
        rest_core = _re.sub(r'(추천|최저가|가격|할인|세트|구매|후기|순위)$', '', rest)
        if len(rest_core) == 1 and not rest_core.isdigit():   # '스파클링'처럼 한 글자만 붙은 건 다른 낱말
            continue
        hit = [x for x in products if nz(b) in x['_z'] and (not rest_core or rest_core in x['_z'])]
        if len(hit) >= 3:
            cands.append((tot, k, b, pc, cp, hit))
    cands.sort(key=lambda c: -c[0])
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read()
    dt = datetime.date.fromisoformat(date)
    when = f'{dt.month}월 {dt.day}일 {time}'
    made, urls, seen = {}, [], set()
    for tot, k, b, pc, cp, hit in cands[:400]:
        key = nz(k)
        if key in seen:
            continue
        seen.add(key)
        made[k] = url_path('브랜드', k)
    for tot, k, b, pc, cp, hit in cands[:400]:
        if k not in made:
            continue
        path = made.pop(k) if False else url_path('브랜드', k)
        hit = sorted(hit, key=lambda x: (x['up'] is None, x['up'] or x['p']))[:30]
        unit = next((x['ul'] for x in hit if x.get('ul')), None)
        cheapest = hit[0]
        lows = [x for x in hit if x.get('lo') and x['p'] <= x['lo'] and x.get('days', 0) >= 5]
        cat = max(set(x['cat'] for x in hit), key=lambda c: sum(1 for x in hit if x['cat'] == c))
        pmin, pmax = min(x['p'] for x in hit), max(x['p'] for x in hit)
        mob = tot - (pc or 0)
        rows = ''.join(
            f'<tr><td><a href="{E(x["url"])}">' + (f'<img loading="lazy" src="{E(x["i"])}" alt="">' if x.get('i') else '') + f'<span>{E(x["n"])}'
            + ('<em class="lo">최근 최저가</em>' if x in lows else '') + f'</span></a></td><td class="n">{_won(x["p"])}</td><td class="n">'
            + (f'{E(x["ul"])}당 {round(x["up"]):,}원' if x.get('up') else '-') + f'</td><td class="n hide"><a class="go" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡</a></td></tr>' for x in hit)
        rel = [kk for kk in A if kk != k and nz(kk).startswith(nz(b)) and A[kk][0] >= 300][:24]
        chips = ''.join(f'<a href="{E(url_path("브랜드", kk))}">{E(kk)}</a>' if any(c[1] == kk for c in cands[:400]) else f'<a href="/키워드/#/?q={E(kk)}">{E(kk)}</a>' for kk in rel)
        tips = ''.join(f'<li>{E(t)}</li>' for t in CAT_TIPS.get(cat, ['옵션 이름의 개수와 용량을 확인하세요.', '배송비를 더한 총액으로 비교하세요.']))
        say = [f'{k}는 많은 사람이 찾는 상품이에요. 아래에서 가격 기록과 브랜드별 비교를 확인하세요.',
               f'{when} 기준으로 쿠팡에서 {k} 관련 상품 {len(hit)}개의 가격을 확인했어요. 가격은 {_won(pmin)}부터 {_won(pmax)}까지예요.']
        if unit:
            say.append(f'묶음 크기가 달라서 {unit}당 가격으로 다시 세웠어요. {unit}당 가장 저렴한 상품은 {cheapest["n"]}({unit}당 {round(cheapest["up"]):,}원)이에요.')
        else:
            say.append(f'가장 저렴한 상품은 {cheapest["n"]}({_won(cheapest["p"])})이에요.')
        say.append(f'지금 기록 중 가장 저렴한 값에 팔리는 상품은 {len(lows)}개예요.' if lows else '지금 기록 중 최저가인 상품은 없어요. 급하지 않다면 값이 내릴 때까지 기다려 봐도 돼요.')
        say.append('상품 이름을 누르면 날짜별 가격 기록과 지금 사도 되는지 판단을 볼 수 있어요.')
        faq = [(f'{k} 어디가 제일 저렴해요?', f'오늘 확인한 상품 중에는 {cheapest["n"]}이 ' + (f'{unit}당 {round(cheapest["up"]):,}원으로 가장 저렴해요.' if unit else f'{_won(cheapest["p"])}으로 가장 저렴해요.')),
               (f'{k} 가격은 얼마예요?', f'{when} 기준 쿠팡에서 {_won(pmin)}부터 {_won(pmax)}까지예요. 묶음 크기에 따라 달라요.'),
               (f'{k} 언제 사면 저렴해요?', '상품마다 날짜별 가격을 기록해 두었어요. 가격 기록 페이지에서 \'지금 사기 좋아요\' 표시가 붙었을 때가 가장 저렴한 때예요.'),
               ('여기서 사면 더 비싸지나요?', '아니요. 같은 쿠팡 상품 페이지로 연결돼요. 내시간에는 쿠팡 파트너스 수수료를 받지만, 사는 사람이 내는 값은 같아요.')]
        au = abs_url(path)
        ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": f"{k} 최저가", "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": abs_url(x['url']), "name": x['n']} for n, x in enumerate(hit[:20])]},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
        head = (f'<link rel="canonical" href="{E(au)}"><meta property="og:type" content="website"><meta property="og:site_name" content="내시간에"><meta property="og:url" content="{E(au)}">'
                '<meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90"><meta name="hl-index" content="1">'
                + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>' if ga else ''))
        rep = {'{{TITLE}}': E(f'{k} 최저가 · {unit + "당 " if unit else ""}가격 비교 {len(hit)}개 | 내시간에'),
               '{{DESC}}': E(f'{k} 쿠팡 최저가 {_won(pmin)}부터. 상품 {len(hit)}개를 ' + (f'{unit}당 가격 순으로' if unit else '가격 순으로') + ' 비교하고 날짜별 가격 기록으로 지금 사도 되는지 확인하세요.'),
               '{{HEAD}}': head, '{{HOME}}': '/', '{{KW}}': E(k), '{{BRAND}}': E(b), '{{CAT}}': E(cat), '{{WHEN}}': E(when),
               '{{N}}': str(len(hit)), '{{PMIN}}': _won(pmin), '{{TOT}}': f'{tot:,}', '{{MOB}}': f'{round(mob / tot * 100) if tot else 0}%', '{{COMP}}': E({0: '낮음', 1: '중간', 2: '높음'}.get(cp, '-')),
               '{{UNIT}}': E(unit + '당' if unit else '가격'), '{{ROWS}}': rows, '{{SAY}}': ''.join(f'<p>{E(x)}</p>' for x in say),
               '{{CHIPS}}': chips, '{{TIPS}}': tips, '{{FAQ}}': ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq),
               '{{LOWS}}': str(len(lows)), '<!--LD-->': ''.join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>' for o in ld)}
        out = tpl
        for kk, v in rep.items():
            out = out.replace(kk, v)
        write(path, unify(out, '/생필품/' if '/추천/' in path or '/브랜드/' in path else '/'))
        urls.append(path)
    print('브랜드 키워드 페이지:', len(urls))
    return urls


def build_lists(ROOT, write, url_path, abs_url, products, date, time, ga=''):
    """매일 바뀌는 고정 목록: 오늘 많이 내린 상품 / 30일 최저가. products는 build_brands와 같음 (+mid)"""
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read()
    main_s, main_e = tpl.find('<main'), tpl.find('</main>') + 7
    dt = datetime.date.fromisoformat(date)
    when = f'{dt.month}월 {dt.day}일 {time}'
    _mult = lambda x: abs(x['mid'] / x['p'] - round(x['mid'] / x['p'])) < 0.03 and round(x['mid'] / x['p']) >= 2   # 2개→1개처럼 묶음만 바뀐 것
    drops = sorted([x for x in products if not (x.get('mid') and _mult(x)) and x.get('mid') and x['days'] >= 5 and x['mid'] * 0.5 <= x['p'] < x['mid'] * 0.95 and not x.get('mix') and '체험' not in x['n'] and '샘플' not in x['n']],
                   key=lambda x: x['p'] / x['mid'])[:60]
    lows = sorted([x for x in products if not (x.get('mid') and _mult(x)) and x['days'] >= 7 and x['p'] <= x['lo'] and x.get('mid') and x['mid'] * 0.5 <= x['p'] < x['mid'] and not x.get('mix') and '체험' not in x['n'] and '샘플' not in x['n']],
                  key=lambda x: x['p'] / x['mid'])[:80]
    pages = [
        ('오늘 가장 많이 내린 상품', '오늘-많이-내린-상품', drops,
         f'{when} 기준, 쿠팡 상품 {len(products):,}개의 날짜별 가격 기록을 평소 가격(기록 중간값)과 비교해 가장 많이 내린 순서로 세웠어요.',
         ['할인율은 쿠팡이 보여 주는 정가 대비가 아니라, 내시간에가 매일 직접 기록한 평소 가격 대비예요. 할인 직전에 값을 올렸다가 내리는 경우도 이 방식으로 걸러져요.',
          '가격 기록이 5번 이상 쌓인 상품만 넣었어요. 처음 본 상품은 평소 가격을 알 수 없어서 빠져요.',
          '옵션(묶음 수·용량)에 따라 값이 크게 오가는 상품은 같은 옵션끼리만 비교했어요.']),
        ('30일 내 최저가 상품', '30일-최저가', lows,
         f'{when} 기준, 가격을 7번 이상 기록한 상품 중 지금 값이 기록 중 가장 낮은 상품만 골랐어요.',
         ['지금 값이 기록 최저와 같거나 더 낮고, 평소 가격보다도 낮은 상품이에요.',
          '최저가는 오래 가지 않는 경우가 많아요. 필요한 물건이라면 지금이 사기 좋은 때예요.',
          '상품 이름을 누르면 날짜별 가격 그래프와 할인 주기를 볼 수 있어요.']),
    ]
    urls = []
    for title, slug, rows_, lead, say in pages:
        if len(rows_) < 5:
            continue
        path = url_path('핫딜', slug)
        rows = ''.join(
            f'<tr><td><a href="{E(x["url"])}">' + (f'<img loading="lazy" src="{E(x["i"])}" alt="">' if x.get('i') else '') + f'<span>{E(x["n"])}<em class="lo">평소보다 {round((1 - x["p"] / x["mid"]) * 100)}%↓</em></span></a></td>'
            f'<td class="n">{_won(x["p"])}<br><small style="color:var(--mute)">평소 {_won(x["mid"])}</small></td><td class="n hide"><a class="go" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡</a></td></tr>' for x in rows_)
        cats = {}
        for x in rows_:
            cats[x['cat']] = cats.get(x['cat'], 0) + 1
        top = sorted(cats.items(), key=lambda kv: -kv[1])[:6]
        best = rows_[0]
        faq = [(f'{title}은 어떻게 골라요?', say[0]),
               ('오늘 가장 많이 내린 상품은 뭐예요?', f'{when} 기준 {best["n"]}이 평소 {_won(best["mid"])}에서 {_won(best["p"])}로 {round((1 - best["p"] / best["mid"]) * 100)}% 내렸어요.'),
               ('목록은 언제 바뀌어요?', '매일 새벽과 저녁에 쿠팡 파트너스 API로 가격을 다시 확인하고 목록을 새로 만들어요.'),
               ('여기서 사면 더 비싸지나요?', '아니요. 같은 쿠팡 상품 페이지로 연결돼요. 내시간에는 쿠팡 파트너스 수수료를 받지만, 사는 사람이 내는 값은 같아요.')]
        body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <span>{E(title)}</span></nav>'
                f'<section class="bh"><h1>{E(title)} ({dt.month}월 {dt.day}일)</h1><p>{E(lead)}</p><div class="kp">'
                f'<div><b>{len(rows_)}개</b><span>오늘 목록</span></div><div><b>{round((1 - best["p"] / best["mid"]) * 100)}%</b><span>가장 많이 내린 폭</span></div>'
                f'<div><b>{len(products):,}개</b><span>매일 기록하는 상품</span></div><div><b>{E(top[0][0])}</b><span>가장 많은 분야</span></div></div></section>'
                '<section class="sec"><div class="chips2">' + ''.join(f'<a href="#">{E(k)} {v}개</a>' for k, v in top) + '</div></section>'
                f'<section class="sec box"><table class="cmp"><thead><tr><th>상품</th><th class="n">가격</th><th class="n hide"></th></tr></thead><tbody>{rows}</tbody></table>'
                '<p style="font-size:13.5px;color:var(--mute);margin-top:8px">상품 이름을 누르면 날짜별 가격 기록 페이지로 가요. \'쿠팡\'을 누르면 쿠팡 상품 화면이 새 탭으로 열려요.</p></section>'
                '<section class="sec box say"><h2 style="font-size:20px;font-weight:500;margin-bottom:8px">이 목록을 믿을 수 있는 이유</h2>' + ''.join(f'<p>{E(t)}</p>' for t in say) + '</section>'
                '<section class="sec"><h2>함께 보기</h2><div class="chips2">' + ''.join(f'<a href="{E(url_path("핫딜", sl))}">{E(t)}</a>' for t, sl, *_ in pages if sl != slug) + '<a href="/">오늘의 핫딜</a><a href="/키워드/">키워드 검색량</a></div></section>'
                '<section class="sec faq"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
                f'<p class="disc">이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 가격은 {E(when)} 기준이며 바뀔 수 있어요.</p></main>')
        au = abs_url(path)
        ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": title, "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": abs_url(x['url']), "name": x['n']} for n, x in enumerate(rows_[:30])]},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
        head = (f'<link rel="canonical" href="{E(au)}"><meta property="og:type" content="website"><meta property="og:site_name" content="내시간에"><meta property="og:url" content="{E(au)}">'
                '<meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90"><meta name="hl-index" content="1">'
                + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>' if ga else ''))
        out = tpl[:main_s] + body + tpl[main_e:]
        rep = {'{{TITLE}}': E(f'{title} {dt.month}월 {dt.day}일 · 평소 가격 대비 할인 순위 | 내시간에'),
               '{{DESC}}': E(f'{lead} 오늘 {len(rows_)}개, 최대 {round((1 - best["p"] / best["mid"]) * 100)}% 내림.'),
               '{{HEAD}}': head, '{{HOME}}': '/', '<!--LD-->': ''.join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>' for o in ld)}
        for kk, v in rep.items():
            out = out.replace(kk, v)
        write(path, unify(out, '/생필품/' if '/추천/' in path or '/브랜드/' in path else '/'))
        urls.append(path)
    print('매일 목록 페이지:', len(urls), len(drops), len(lows))
    return urls


RECO_CSS = """
.rh{display:grid;grid-template-columns:1.05fr .95fr;gap:22px;align-items:center;padding:8px 0 18px}
.rh h1{font-size:clamp(26px,4.2vw,40px);font-weight:500;line-height:1.25;letter-spacing:-.01em}
.rh p.l{color:var(--sub);font-size:16.5px;margin-top:10px}
.col{display:grid;grid-template-columns:1.3fr 1fr;grid-template-rows:1fr 1fr;gap:8px;height:300px}
.col a{border-radius:16px;overflow:hidden;background:#fff;position:relative;display:block}.col a:first-child{grid-row:span 2}
.col img{width:100%;height:100%;object-fit:contain;padding:10px}
.col span{position:absolute;left:8px;bottom:8px;background:rgba(17,17,22,.86);color:#fff;font-size:13.5px;padding:3px 9px;border-radius:999px}
.kp4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:16px}.kp4 div{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.kp4 b{display:block;font-size:21px;font-weight:500;color:#fff}.kp4 span{font-size:13.5px;color:var(--mute)}
.toc{position:sticky;top:104px;z-index:5;background:rgba(17,17,22,.95);border-bottom:1px solid var(--line);margin:0 -20px;padding:8px 20px;display:flex;gap:6px;overflow-x:auto;scrollbar-width:none}
.toc a{flex:none;padding:7px 12px;border-radius:999px;border:1px solid var(--line);font-size:14.5px;color:var(--sub);white-space:nowrap}
.rs{margin-top:34px}.rs>h2{font-size:23px;font-weight:500;margin-bottom:6px}.rs>p.s{color:var(--mute);font-size:15px;margin-bottom:14px}
.qt{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
.qt th,.qt td{padding:12px 14px;border-bottom:1px solid var(--line);text-align:left;font-size:15.5px;vertical-align:top}.qt th{width:38%;color:var(--mute);font-weight:400;background:var(--bg2)}.qt td{color:var(--ink)}
.ft{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}.ft button{padding:8px 14px;border-radius:999px;border:1px solid var(--line);font-size:14.5px;color:var(--sub)}.ft button.on{background:var(--accs);border-color:#56528f;color:#fff}
.rk{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.rc{display:grid;grid-template-columns:132px 1fr;gap:14px;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px;position:relative}
.rc .im{background:#fff;border-radius:12px;aspect-ratio:1;overflow:hidden;position:relative}.rc .im img{width:100%;height:100%;object-fit:contain;padding:6px}
.rc .no{position:absolute;left:6px;top:6px;background:#4a4678;color:#fff;font-size:13px;min-width:26px;height:26px;border-radius:8px;display:grid;place-items:center}
.rc h3{font-size:15.5px;font-weight:400;line-height:1.45;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.bd{display:flex;flex-wrap:wrap;gap:4px;margin:6px 0}.bd em{font-style:normal;font-size:12.5px;padding:2px 8px;border-radius:6px;background:var(--accs);color:#dcdcec}.bd em.lo{background:var(--lows);color:var(--low)}.bd em.dn{background:#3a1d2a;color:#ff9fb4}.bd em.rk2{background:#262636;color:#9cc3ff}
.rc .pr{font-size:19px;color:#fff}.rc .pr small{font-size:13.5px;color:var(--mute);margin-left:6px}
.rc .bt{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}.rc .bt a{font-size:13.5px;padding:6px 11px;border-radius:9px;border:1px solid var(--line);color:var(--sub)}.rc .bt a.go{background:#2c2a45;border-color:#4a4678;color:#e8e8f2}
.bands{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.band{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px}
.band h3{font-size:17px;font-weight:500}.band .rg{color:var(--mute);font-size:14px;margin-bottom:10px}
.mini{display:grid;grid-template-columns:56px 1fr;gap:10px;align-items:center;padding:8px 0;border-top:1px solid var(--line)}.mini .im{background:#fff;border-radius:10px;width:56px;height:56px;overflow:hidden}.mini img{width:100%;height:100%;object-fit:contain;padding:3px}
.mini span{font-size:14.5px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.mini b{font-size:15px;font-weight:500;color:#fff}
.brs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.br{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;display:grid;grid-template-columns:52px 1fr;gap:10px;align-items:center}
.br .im{background:#fff;border-radius:10px;width:52px;height:52px;overflow:hidden}.br img{width:100%;height:100%;object-fit:contain;padding:3px}.br b{display:block;font-size:16px;font-weight:500;word-break:keep-all;overflow-wrap:anywhere}.br span{font-size:13.5px;color:var(--mute)}
.hist svg{width:100%;height:auto;background:var(--card);border:1px solid var(--line);border-radius:14px}.hist text{fill:#bdbdcf;font-size:12px}
.kw2{display:flex;flex-wrap:wrap;gap:8px}.kw2 a{padding:8px 13px;border-radius:999px;background:var(--card);border:1px solid var(--line);font-size:14.5px}.kw2 a small{color:var(--mute);margin-left:6px}
.gd{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px}.gd h3{font-size:18px;font-weight:500;margin:16px 0 6px}.gd h3:first-child{margin-top:0}.gd p,.gd li{color:var(--sub);font-size:16px}.gd ul{padding-left:18px}
@media(max-width:860px){.rh{grid-template-columns:1fr}.col{height:230px}.rk,.bands{grid-template-columns:1fr}.brs{grid-template-columns:repeat(2,minmax(0,1fr))}.kp4{grid-template-columns:repeat(2,minmax(0,1fr))}.toc{top:104px}}
@media(max-width:600px){.brs{grid-template-columns:1fr}.toc{top:62px}.rc{grid-template-columns:104px 1fr}.qt th{width:42%}}
"""


_MOD = set('블랙 화이트 그레이 네이비 베이지 핑크 블루 레드 그린 아이보리 실버 골드 세트 대용량 소용량 리필 본품 기획 증정 정품 국내 국내산 남성 여성 남자 여자 남녀공용 아동 아동용 유아 키즈 성인 공용 프리미엄 고급 미니 대형 중형 소형 휴대용 가정용 업소용 사무실 신형 최신형 단품 1+1 2+1 무료배송 로켓배송 랜덤 혼합 겨울 여름 사계절 방한 기모 경량 초경량 무선 유선 전기 자동 대 중 소 특대 슬림 롱 숏 오리지널 클래식 신상 고농축 저자극 무향 대량 박스 묶음 택1 택일'.split())


def _headnoun(name, cz):
    import re as _re
    t = _re.sub(r'\[[^\]]*\]|\([^)]*\)', ' ', name).split(',')[0]
    toks = [w for w in _re.split(r'[\s/·+]+', t) if w]
    while toks and (_re.search(r'\d', toks[-1]) or toks[-1] in _MOD or len(toks[-1]) == 1):
        toks.pop()
    return bool(toks) and toks[-1].lower().endswith(cz)


def build_reco(ROOT, write, url_path, abs_url, products, date, time, ga=''):
    """Agoda 도시 페이지식 '품목 추천' 페이지 /추천/<품목>/ — 네이버 '~추천' 검색량이 확인된 품목만"""
    import re as _re
    A = (_load(os.path.join(ROOT, 'data', 'keywords', 'all.json'), {}) or {}).get('k') or {}
    DEM = (_load(os.path.join(ROOT, 'data', 'deals', 'demand.json'), {}) or {}).get('kw') or []
    if not A or not DEM or not products:
        return []
    nz = lambda s: _re.sub(r'\s+', '', str(s)).lower()
    Az = {}
    for k, v in A.items():
        Az.setdefault(nz(k), (k, v))
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read()
    tpl = tpl.replace('</style>', RECO_CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    dt = datetime.date.fromisoformat(date)
    when = f'{dt.month}월 {dt.day}일 {time}'
    for x in products:
        x['_z'] = nz(x['n'])
    plan = []
    for core in DEM:
        cz = nz(core)
        hit = [x for x in products if cz in x['_z'] and _headnoun(x['n'], cz)]
        seen, uniq = set(), []
        for x in hit:
            key = _re.sub(r'\d+', '', x['_z'])[:24]
            if key in seen:
                continue
            seen.add(key); uniq.append(x)
        if len(uniq) >= 8:
            plan.append((core, uniq))
    made = {c for c, _ in plan}
    urls = []
    josa = lambda w, a, b: a if (ord(w[-1]) - 0xAC00) % 28 and '가' <= w[-1] <= '힣' else b
    for core, hit in plan:
        path = url_path('추천', core)
        rv = Az.get(nz(core) + '추천', (None, [0, 0, 0]))[1]
        bv = Az.get(nz(core), (None, [0, 0, 0]))[1]
        ps = sorted(x['p'] for x in hit)
        pmin, pmid, pmax = ps[0], ps[len(ps) // 2], ps[-1]
        def disc(x):
            return (1 - x['p'] / x['mid']) if x.get('mid') and not x.get('mix') and x['mid'] * 0.5 <= x['p'] else 0
        for x in hit:
            x['_d'] = disc(x)
            x['_low'] = bool(x.get('days', 0) >= 5 and x['p'] <= x.get('lo', 0) and not x.get('mix'))
            x['_s'] = x['_d'] * 2 + (0.25 if x['_low'] else 0) + (0.15 if x.get('r') else 0) + min(x.get('days', 0), 14) / 100 - abs(x['p'] / pmid - 1) * 0.05
        rank = sorted(hit, key=lambda x: -x['_s'])
        top = rank[:12]
        lows = [x for x in hit if x['_low']]
        drops = sorted([x for x in hit if x['_d'] >= 0.05], key=lambda x: -x['_d'])[:6]
        rocket = sum(1 for x in hit if x.get('r'))
        bmap = {}
        for x in hit:
            w = _re.findall(r'[가-힣A-Za-z]+', _re.sub(r'^\[[^\]]*\]\s*', '', x['n']))
            b = next((t for t in w if nz(t) != nz(core) and t not in GENERIC and len(t) >= 2), None)
            if b:
                bmap.setdefault(b, []).append(x)
        brands = sorted([(b, v) for b, v in bmap.items() if len(v) >= 1], key=lambda kv: (-len(kv[1]), min(y['p'] for y in kv[1])))[:8]
        cat = max(set(x['cat'] for x in hit), key=lambda c: sum(1 for x in hit if x['cat'] == c))
        n3 = len(ps) // 3
        cut1, cut2 = ps[max(n3 - 1, 0)], ps[min(2 * n3, len(ps) - 1)]
        bands = [('실속형', f'{_won(pmin)} ~ {_won(cut1)}', [x for x in hit if x['p'] <= cut1]),
                 ('중간 가격', f'{_won(cut1)} ~ {_won(cut2)}', [x for x in hit if cut1 < x['p'] <= cut2]),
                 ('고급형', f'{_won(cut2)} ~ {_won(pmax)}', [x for x in hit if x['p'] > cut2])]
        rel = sorted([(v[0], k) for kz, (k, v) in Az.items() if kz.startswith(nz(core)) and kz != nz(core) and v[0] >= 200], reverse=True)[:20]

        # 종류별 (예: 블루투스이어폰·유선이어폰) — 네이버 검색량이 있는 '○○+품목'
        types = []
        for kz, (k, v) in Az.items():
            if kz.endswith(nz(core)) and kz != nz(core) and len(kz) - len(nz(core)) >= 2 and v[0] >= 300 and not kz.endswith('추천' + nz(core)):
                pre = kz[:-len(nz(core))]
                th = [x for x in products if pre in x['_z'] and _headnoun(x['n'], nz(core))] if pre else []
                th = [x for x in th if x in hit] or th
                types.append((v[0], k, th))
        types = sorted(types, key=lambda t: -t[0])[:8]

        def img(x, cls=''):
            return f'<img loading="lazy" src="{E(x["i"])}" alt="{E(x["n"][:40])}" referrerpolicy="no-referrer" onerror="this.remove()">' if x.get('i') else ''

        def card(n, x):
            bd = ''
            if x['_d'] >= 0.05:
                bd += f'<em class="dn">평소보다 {round(x["_d"] * 100)}%↓</em>'
            if x['_low']:
                bd += '<em class="lo">기록 중 최저가</em>'
            if x.get('r'):
                bd += '<em class="rk2">로켓배송</em>'
            if x.get('up') and x.get('ul'):
                bd += f'<em>{E(x["ul"])}당 {round(x["up"]):,}원</em>'
            fl = ' '.join(t for t, ok in (('r', x.get('r')), ('l', x['_low']), ('c', x['p'] <= cut1)) if ok)
            return (f'<article class="rc" data-f="{fl}"><a class="im" href="{E(x["url"])}">{img(x)}<span class="no">{n}</span></a><div><h3><a href="{E(x["url"])}">{E(x["n"])}</a></h3>'
                    f'<div class="bd">{bd}</div><div class="pr">{_won(x["p"])}' + (f'<small>평소 {_won(x["mid"])}</small>' if x.get('mid') and x['_d'] >= 0.05 else '') + '</div>'
                    f'<div class="bt"><a href="{E(x["url"])}">가격 기록 보기</a><a class="go" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 보기</a></div></div></article>')

        def mini(x):
            return f'<a class="mini" href="{E(x["url"])}"><span class="im">{img(x)}</span><span><span>{E(x["n"])}</span><b>{_won(x["p"])}</b></span></a>'

        # 가격 분포
        nb = 8
        lo_, hi_ = pmin, max(pmax, pmin + 1)
        step = (hi_ - lo_) / nb
        cnt = [0] * nb
        for v in ps:
            cnt[min(int((v - lo_) / step), nb - 1)] += 1
        mx = max(cnt) or 1
        W, Hh = 680, 220
        bars = ''.join(f'<rect x="{30 + i * 78}" y="{180 - 140 * c / mx:.0f}" width="62" height="{140 * c / mx:.0f}" rx="5" fill="{"#7d87ff" if c == mx else "#403d5e"}"></rect><text x="{61 + i * 78}" y="{172 - 140 * c / mx:.0f}" text-anchor="middle">{c}개</text>' for i, c in enumerate(cnt))
        bars += f'<text x="30" y="204">{_won(lo_)}</text><text x="650" y="204" text-anchor="end">{_won(hi_)}</text><text x="340" y="204" text-anchor="middle">가격 →</text>'
        mode_i = cnt.index(mx)
        mode_r = f'{_won(round(lo_ + step * mode_i, -2))} ~ {_won(round(lo_ + step * (mode_i + 1), -2))}'
        tips = CAT_TIPS.get(cat, ['옵션 이름의 개수와 용량을 확인하세요.', '배송비를 더한 총액으로 비교하세요.', '같은 상품이라도 묶음 수에 따라 1개당 가격이 달라요.'])
        mob = (rv[0] - rv[1]) / rv[0] * 100 if rv[0] else 0
        guide = [
            (f'{core} 가격은 보통 얼마예요?', f'{when} 기준으로 쿠팡에서 확인한 {core} {len(hit)}개는 {_won(pmin)}부터 {_won(pmax)}까지예요. 가운데 값은 {_won(pmid)}이고, 가장 많은 상품이 몰린 가격대는 {mode_r}예요. 이 가격대 밖에 있는 상품은 용량·구성이 크게 다르거나 기능이 더 붙은 경우가 많으니 상품 이름의 옵션을 먼저 확인하세요.'),
            (f'지금 사기 좋은 {core}은 몇 개예요?' if josa(core, 1, 0) else f'지금 사기 좋은 {core}는 몇 개예요?', (f'날짜별 가격을 5번 이상 기록한 상품 중 지금 값이 기록 중 가장 낮은 상품이 {len(lows)}개예요. ' if lows else '지금 값이 기록 중 가장 낮은 상품은 없어요. ') + (f'평소 가격보다 5% 넘게 내린 상품은 {len([x for x in hit if x["_d"] >= .05])}개이고, 가장 많이 내린 상품은 {drops[0]["n"]}({round(drops[0]["_d"] * 100)}%↓)이에요.' if drops else '평소보다 크게 내린 상품도 아직 없어서, 급하지 않다면 며칠 기다려 보는 것도 방법이에요.')),
            ('추천 순위는 어떻게 정했어요?', '광고비나 판매자 요청이 아니라 가격 기록만으로 정했어요. 평소 가격 대비 할인 폭을 가장 크게 보고, 기록 중 최저가인지, 로켓배송인지, 가격 기록이 충분히 쌓였는지를 더해 점수를 매겨요. 점수는 매일 새벽 가격을 다시 확인할 때마다 바뀌어요.'),
            (f'{core} 가격대별로 무엇이 달라요?', f'비교한 상품을 가격 순으로 세 묶음으로 나눴어요. 실속형은 {bands[0][1]}, 중간 가격은 {bands[1][1]}, 고급형은 {bands[2][1]}이에요. 가격대가 올라갈수록 용량이 크거나 묶음 수가 많거나 기능이 더해지는 경우가 많아요. 1개당·용량당 가격이 표시된 상품은 그 값으로 비교하면 정확해요.'),
            (f'{core} 종류는 어떻게 골라요?', (f'많이 찾는 종류는 ' + ', '.join(k for v, k, _ in types[:4]) + '예요. ' if types else '') + f'종류마다 쓰임과 가격대가 달라서, 먼저 어디에 쓸지 정한 뒤 그 종류 안에서 가격 기록을 비교하는 게 가장 빨라요. 같은 종류라면 용량·개수·구성이 같은 상품끼리 비교해야 정확해요.'),
            ('로켓배송 상품은 얼마나 돼요?', f'{len(hit)}개 중 {rocket}개({round(rocket / len(hit) * 100)}%)가 로켓배송이에요. 로켓배송은 보통 다음 날 도착하고, 와우 회원이 아니어도 일정 금액 이상이면 배송비가 붙지 않아요. 판매자 배송 상품은 배송비를 더한 값으로 비교하세요.'),
        ]
        faq = [(q, a) for q, a in guide[:2]] + [
            (f'{core} 어디가 제일 저렴해요?', f'오늘 확인한 상품 중에는 {hit[0]["n"] if False else sorted(hit, key=lambda x: x["p"])[0]["n"]}이 {_won(pmin)}으로 가장 낮아요. 다만 용량·구성이 다를 수 있어요.'),
            ('여기서 사면 더 비싸지나요?', '아니요. 같은 쿠팡 상품 페이지로 연결돼요. 내시간에는 쿠팡 파트너스 수수료를 받지만, 사는 사람이 내는 값은 같아요.'),
            ('가격은 얼마나 자주 바뀌어요?', '매일 새벽과 저녁에 쿠팡 파트너스 API로 다시 확인해요. 페이지 위쪽에 마지막 확인 시각이 있어요.'),
            (f'{core} 가격이 내리면 알 수 있어요?', '상품의 가격 기록 페이지에서 날짜별 값과 할인 주기를 볼 수 있어요. 내시간에 카톡방에서는 크게 내린 생활용품을 하루 세 번 알려 드려요.')]
        brand_html = ''.join(f'<a class="br" href="{E(min(v, key=lambda y: y["p"])["url"])}"><span class="im">{img(min(v, key=lambda y: y["p"]))}</span><span><b>{E(b)}</b><span>{len(v)}개 · {_won(min(y["p"] for y in v))}부터</span></span></a>' for b, v in brands)
        others = [c for c, _ in plan if c != core][:0] or [c for c, h in plan if c != core and any(x['cat'] == cat for x in h)][:14]
        body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <a href="{E(url_path('추천'))}">품목별 추천</a> › <span>{E(core)}</span></nav>'
                f'<section class="rh"><div><h1>{E(core)} 추천 순위<br>쿠팡 최저가 비교 ({dt.month}월)</h1>'
                f'<p class="l">{E(when)} 기준 쿠팡 {E(core)} {len(hit)}개의 가격을 매일 기록해, 평소보다 싼 상품부터 세웠어요. 광고 순위가 아니라 가격 기록으로 고른 추천이에요.</p>'
                f'<div class="kp4"><div><b>{_won(pmin)}</b><span>가장 낮은 가격</span></div><div><b>{len(hit)}개</b><span>비교한 상품</span></div><div><b>{len(lows)}개</b><span>지금 기록 중 최저가</span></div><div><b>{len(brands)}곳</b><span>비교한 브랜드</span></div></div></div>'
                '<div class="col">' + ''.join(f'<a href="{E(x["url"])}">{img(x)}<span>{_won(x["p"])}</span></a>' for x in top[:3]) + '</div></section>'
                '<nav class="toc" aria-label="이 페이지 목차"><a href="#q">빠르게 보기</a><a href="#r">추천 순위</a><a href="#b">가격대별</a>' + ('<a href="#t">종류별</a>' if types else '') + ('<a href="#m">브랜드별</a>' if brands else '') + ('<a href="#d">많이 내린 상품</a>' if drops else '') + '<a href="#h">가격 분포</a><a href="#g">고르는 법</a><a href="#f">자주 묻는 질문</a></nav>'
                f'<section class="rs" id="q"><h2>{E(core)} 빠르게 살펴보기</h2><table class="qt"><tbody>'
                f'<tr><th>가격 범위</th><td>{_won(pmin)} ~ {_won(pmax)} (가운데 값 {_won(pmid)})</td></tr>'
                f'<tr><th>가장 많은 가격대</th><td>{mode_r}</td></tr>'
                f'<tr><th>지금 기록 중 최저가</th><td>{len(lows)}개</td></tr>'
                f'<tr><th>평소보다 5% 넘게 내린 상품</th><td>{len([x for x in hit if x["_d"] >= .05])}개' + (f' (최대 {round(drops[0]["_d"] * 100)}%↓)' if drops else '') + '</td></tr>'
                f'<tr><th>로켓배송</th><td>{rocket}개 ({round(rocket / len(hit) * 100)}%)</td></tr>'
                + (f'<tr><th>상품이 가장 많은 브랜드</th><td>{E(brands[0][0])} ({len(brands[0][1])}개)</td></tr>' if brands else '')
                + ''
                f'<tr><th>마지막 가격 확인</th><td>{E(when)}</td></tr></tbody></table></section>'
                f'<section class="rs" id="r"><h2>{E(core)} 추천 순위 TOP {len(top)}</h2><p class="s">평소 가격 대비 할인 폭, 기록 중 최저가, 로켓배송을 점수로 매겼어요.</p>'
                '<div class="ft" role="group" aria-label="걸러 보기"><button class="on" data-k="">전체</button><button data-k="r">로켓배송만</button><button data-k="l">기록 중 최저가</button><button data-k="c">실속형 가격</button></div>'
                '<div class="rk">' + ''.join(card(i + 1, x) for i, x in enumerate(top)) + '</div><p class="s" id="nf" hidden>조건에 맞는 상품이 순위에 없어요. 다른 조건을 눌러 보세요.</p></section>'
                f'<section class="rs" id="b"><h2>{E(core)} 가격대별 추천</h2><p class="s">비교한 상품을 가격 순으로 셋으로 나눠, 각 가격대에서 점수가 높은 상품이에요.</p><div class="bands">'
                + ''.join(f'<div class="band"><h3>{E(t)}</h3><p class="rg">{E(r)} · {len(v)}개</p>' + ''.join(mini(x) for x in sorted(v, key=lambda x: -x['_s'])[:4]) + '</div>' for t, r, v in bands) + '</div></section>'
                + (f'<section class="rs" id="t"><h2>{E(core)} 종류별</h2><p class="s">사람들이 많이 찾는 {E(core)} 종류와 오늘 확인한 가장 낮은 가격이에요.</p><div class="brs">'
                   + ''.join(f'<a class="br" href="' + (E(url_path('추천', k)) if k in made else (E(min(th, key=lambda y: y['p'])['url']) if th else f'/키워드/#/?q={E(k)}')) + f'"><span class="im">' + (img(min(th, key=lambda y: y['p'])) if th else '') + f'</span><span><b>{E(k)}</b><span>' + (f'{_won(min(y["p"] for y in th))}부터' if th else '가격 보기') + '</span></span></a>' for v, k, th in types) + '</div></section>' if types else '')
                + (f'<section class="rs" id="m"><h2>{E(core)} 브랜드별</h2><p class="s">브랜드마다 비교한 상품 수와 가장 낮은 가격이에요.</p><div class="brs">{brand_html}</div></section>' if brands else '')
                + (f'<section class="rs" id="d"><h2>평소보다 많이 내린 {E(core)}</h2><p class="s">내시간에가 매일 기록한 평소 가격(기록 중간값)과 비교했어요.</p><div class="rk">' + ''.join(card(i + 1, x) for i, x in enumerate(drops)) + '</div></section>' if drops else '')
                + f'<section class="rs hist" id="h"><h2>{E(core)} 가격 분포</h2><p class="s">비교한 {len(hit)}개가 어느 가격대에 몰려 있는지 보여 줘요. 가장 많은 가격대는 {mode_r}예요.</p><svg viewBox="0 0 {W} {Hh}" role="img" aria-label="{E(core)} 가격대별 상품 수">{bars}</svg></section>'
                + (f'<section class="rs"><h2>{E(core)} 함께 많이 찾는 말</h2><p class="s">누르면 그 검색어로 찾아볼 수 있어요.</p><div class="kw2">' + ''.join(f'<a href="/키워드/#/?q={E(k)}">{E(k)}</a>' for v, k in rel) + '</div></section>' if rel else '')
                + f'<section class="rs" id="g"><h2>{E(core)} 고르는 법</h2><div class="gd">' + ''.join(f'<h3>{E(q)}</h3><p>{E(a)}</p>' for q, a in guide[2:]) + f'<h3>{E(cat)} 살 때 볼 것</h3><ul>' + ''.join(f'<li>{E(t)}</li>' for t in tips) + '</ul></div></section>'
                + f'<section class="rs faq" id="f"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
                + (f'<section class="rs"><h2>다른 {E(cat)} 추천</h2><div class="kw2">' + ''.join(f'<a href="{E(url_path("추천", c))}">{E(c)} 추천</a>' for c in others) + '</div></section>' if others else '')
                + f'<p class="disc">이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 가격은 {E(when)} 기준이며 바뀔 수 있어요.</p></main>'
                '<script>(function(){var bs=document.querySelectorAll(".ft button"),cs=document.querySelectorAll("#r .rc"),nf=document.getElementById("nf");bs.forEach(function(b){b.addEventListener("click",function(){bs.forEach(function(x){x.classList.toggle("on",x===b)});var k=b.dataset.k,n=0;cs.forEach(function(c){var ok=!k||(" "+c.dataset.f+" ").indexOf(" "+k+" ")>-1;c.hidden=!ok;if(ok)n++});nf.hidden=n>0})})})();</script>')
        au = abs_url(path)
        ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": f"{core} 추천 순위", "itemListElement": [{"@type": "ListItem", "position": n + 1, "url": abs_url(x['url']), "name": x['n']} for n, x in enumerate(top)]},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "홈", "item": abs_url('/')}, {"@type": "ListItem", "position": 2, "name": f"{core} 추천", "item": au}]}]
        head = (f'<link rel="canonical" href="{E(au)}"><meta property="og:type" content="website"><meta property="og:site_name" content="내시간에"><meta property="og:url" content="{E(au)}">'
                + (f'<meta property="og:image" content="{E(top[0]["i"])}">' if top and top[0].get('i') else '')
                + '<meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90"><meta name="hl-index" content="1">'
                + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>' if ga else ''))
        out = tpl[:ms] + body + tpl[me:]
        rep = {'{{TITLE}}': E(f'{core} 추천 순위 {dt.month}월 · 쿠팡 최저가 {_won(pmin)}부터 {len(hit)}개 비교 | 내시간에'),
               '{{DESC}}': E(f'{core} 추천 TOP {len(top)}: 광고가 아닌 가격 기록으로 골랐어요. 쿠팡 {core} {len(hit)}개 {_won(pmin)}~{_won(pmax)}, 지금 최저가 {len(lows)}개, 가격대별·브랜드별 비교와 고르는 법.'),
               '{{HEAD}}': head, '{{HOME}}': '/', '<!--LD-->': ''.join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>' for o in ld)}
        for kk, v in rep.items():
            out = out.replace(kk, v)
        rt = ''
        sd = [('다른 추천', [(url_path('추천', c), c + ' 추천', '') for c in others[:10]]), ('종류별', [('#t', k, f'{v:,}') for v, k, _ in types[:6]])]
        write(path, unify(out, '/생필품/', sd, rt))
        urls.append(path)
    if plan:   # 모아 보기 /추천/
        path = url_path('추천')
        grp = {}
        for core, h in plan:
            c_ = max(set(x['cat'] for x in h), key=lambda c: sum(1 for x in h if x['cat'] == c))
            grp.setdefault(c_, []).append((core, h))
        body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <span>품목별 추천</span></nav>'
                f'<section class="bh"><h1>품목별 추천 순위 ({dt.month}월)</h1><p>사람들이 네이버에서 \'○○ 추천\'으로 많이 찾는 품목 {len(plan)}가지를, 광고가 아닌 쿠팡 가격 기록으로 골라 세웠어요. {E(when)} 기준이에요.</p></section>'
                + ''.join(f'<section class="rs"><h2>{E(c_)}</h2><div class="brs">' + ''.join(
                    f'<a class="br" href="{E(url_path("추천", core))}"><span class="im">' + (f'<img loading="lazy" src="{E(min(h, key=lambda y: y["p"])["i"])}" alt="" referrerpolicy="no-referrer">' if min(h, key=lambda y: y['p']).get('i') else '') + f'</span><span><b>{E(core)} 추천</b><span>{len(h)}개 · {_won(min(y["p"] for y in h))}부터</span></span></a>' for core, h in v) + '</div></section>'
                    for c_, v in sorted(grp.items(), key=lambda kv: -len(kv[1])))
                + '<p class="disc">이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p></main>')
        au = abs_url(path)
        head = (f'<link rel="canonical" href="{E(au)}"><meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90"><meta name="hl-index" content="1">'
                + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>' if ga else ''))
        out = tpl[:ms] + body + tpl[me:]
        for kk, v in {'{{TITLE}}': E(f'품목별 추천 순위 {dt.month}월 · 쿠팡 가격 기록으로 고른 {len(plan)}가지 | 내시간에'), '{{DESC}}': E(f'핫팩·수건·이어폰 등 많이 찾는 품목 {len(plan)}가지의 추천 순위. 광고가 아닌 날짜별 가격 기록으로 골랐어요.'), '{{HEAD}}': head, '{{HOME}}': '/', '<!--LD-->': ''}.items():
            out = out.replace(kk, v)
        write(path, unify(out, '/생필품/' if '/추천/' in path or '/브랜드/' in path else '/'))
        urls.append(path)
    print('추천 페이지:', len(urls), [c for c, _ in plan[:15]])
    return urls


# ---------------------------------------------------------------- 모든 다크 페이지 공통 틀 (메인 '오늘 특가'처럼 왼쪽 목차)
UNI_CSS = """
.wrap2{display:grid;grid-template-columns:210px minmax(0,1fr) 290px;gap:22px;padding-bottom:40px}
.wrap2>aside.r2{display:flex;flex-direction:column;gap:14px;align-self:start;padding-top:16px;position:sticky;top:118px;max-height:calc(100vh - 136px);overflow:auto;scrollbar-width:thin}
.r2 .bx{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}.r2 h3{font-size:16px;font-weight:500;display:flex;align-items:center;gap:8px;margin-bottom:10px}.r2 h3 a,.r2 h3 small{margin-left:auto;font-size:12.5px;color:var(--mute);font-weight:400}
.r2 .rkl{display:flex;flex-direction:column;gap:10px}.r2 .rkl a{display:flex;gap:10px;align-items:center}.r2 .rkl i{font-style:normal;width:16px;color:var(--acc);font-size:13px;flex:none;text-align:center}
.r2 .rkl img{width:44px;height:44px;border-radius:9px;background:#fff;object-fit:contain;flex:none}.r2 .rkl div{flex:1;min-width:0}.r2 .rkl strong{display:block;font-weight:400;font-size:14px;line-height:1.4;overflow:hidden;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}.r2 .rkl span{font-size:13px;color:var(--mute)}.r2 .rkl span b{color:var(--price);font-weight:500}
.r2 .cta{background:linear-gradient(135deg,#2a2614,#2d2316);border-color:#4f4421}.r2 .cta p{color:#e9dca0;font-size:13.5px;margin-bottom:10px}.r2 .cta a{display:inline-block;padding:8px 14px;border-radius:10px;background:#4a4119;color:#ffeaa0;font-size:13.5px}
.r2 .sh{display:grid;grid-template-columns:1fr 1fr;gap:8px}.r2 .sh a{aspect-ratio:4/3;display:flex;flex-direction:column;justify-content:flex-end;border-radius:12px;padding:9px;font-size:12.5px;color:#e2e2ee;background:linear-gradient(180deg,rgba(12,12,16,0) 25%,rgba(12,12,16,.88)),var(--im) center/cover;border:1px solid var(--line)}.r2 .sh a b{display:block;color:#fff;font-weight:500;font-size:14.5px}
@media(max-width:1200px){.wrap2{grid-template-columns:200px minmax(0,1fr)}.wrap2>aside.r2{grid-column:1/-1;position:static;max-height:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}}
.wrap2>aside.l{position:sticky;top:118px;align-self:start;max-height:calc(100vh - 136px);overflow:auto;scrollbar-width:thin;padding-top:16px}
.wrap2 .lt{font-size:13px;color:var(--mute);margin:14px 10px 6px}.wrap2 .lt:first-child{margin-top:0}
.wrap2 .lnav a{display:flex;align-items:center;gap:9px;padding:8px 10px;border-radius:10px;color:var(--sub);font-size:15px;line-height:1.35}.wrap2 .lnav a:hover{background:var(--card)}.wrap2 .lnav a.on{background:var(--accs);color:#fff}
.wrap2 .lnav i{width:8px;height:8px;border-radius:50%;background:var(--c,#8a93ff);flex:none;opacity:.85}
.wrap2 .lnav span{word-break:keep-all;overflow-wrap:anywhere}.wrap2 .lnav a b{margin-left:auto;font-weight:400;font-size:12.5px;color:var(--mute)}
.r2 .kv{display:grid;grid-template-columns:auto 1fr;gap:6px 10px;font-size:14px}.r2 .kv dt{color:var(--mute)}.r2 .kv dd{color:var(--ink)}.r2 .btn{display:block;text-align:center;margin-top:10px;padding:9px;border-radius:10px;background:#3b3866;border:1px solid #56528f;font-size:14px}.r2 .tel a{display:flex;justify-content:space-between;padding:8px 0;border-top:1px solid var(--line);font-size:14.5px}.r2 .tel a:first-child{border-top:0}.r2 .tel b{color:#ffd29e;font-weight:500}
.wrap2>main{min-width:0}.wrap2>main.in{max-width:none;margin:0;padding:0}
.wrap2 h2[id]{scroll-margin-top:130px}
.wrap2 .toc{display:none}
@media(max-width:900px){.wrap2{grid-template-columns:1fr;gap:0}.wrap2>aside.r2{grid-column:auto;margin-top:24px}.wrap2>aside.l{position:sticky;top:104px;z-index:6;max-height:none;overflow:visible;background:rgba(17,17,22,.96);margin:0 -20px;padding:8px 20px;border-bottom:1px solid var(--line)}
.wrap2 .lt,.wrap2 .lnav.go{display:none}.wrap2 .lnav a b{display:none}.wrap2 .lnav{display:flex;overflow-x:auto;gap:6px;scrollbar-width:none}.wrap2 .lnav a{flex:none;border:1px solid var(--line);padding:7px 12px;font-size:14.5px}.wrap2 .lnav i{display:none}.wrap2 h2[id]{scroll-margin-top:150px}}
/* 상자 제목 노랑 */.box h3,.r2 h3,.lt,.box>h3,.r2 .box h3{color:#FFD43B!important}
/* 어두운 상자·글자색 하나로 */
.wrap2 h1,.wrap2 h2,.wrap2 h3{color:var(--ink)}
.wrap2 .bh{background:var(--card);border-color:var(--line)}.wrap2 .bh p,.wrap2 .rh p.l{color:var(--sub)}
.wrap2 .kp div,.wrap2 .kp4 div{background:var(--bg2);border-color:var(--line)}.wrap2 .kp span,.wrap2 .kp4 span{color:var(--mute)}
.wrap2 .uc,.wrap2 .pk,.wrap2 .band,.wrap2 .gd,.wrap2 .box,.wrap2 .sc,.wrap2 .ac,.wrap2 .rc,.wrap2 .br,.wrap2 .mc2,.wrap2 .kt,.wrap2 .dy,.wrap2 .tax div,.wrap2 .stp div,.wrap2 .ss div,.wrap2 .wxt div,.wrap2 .wx div{background:var(--card);border-color:var(--line)}
.wrap2 .uc span,.wrap2 .pk p,.wrap2 .sc p,.wrap2 .gd p,.wrap2 .gd li,.wrap2 .ac li,.wrap2 .tax p,.wrap2 .stp p,.wrap2 .ss span,.wrap2 .wxt div,.wrap2 .mc2 span.w,.wrap2 .kt span,.wrap2 .say p,.wrap2 .tips li,.wrap2 .faq p,.wrap2 .pl ol{color:var(--sub)}
.wrap2 .uc small,.wrap2 p.s,.wrap2 .rg,.wrap2 .sc dt,.wrap2 .cr2,.wrap2 .cr{color:var(--mute)}
.wrap2 .wx div.now,.wrap2 .wk a.td{border-color:var(--acc);background:var(--card2)}
.wrap2 .pk a.go,.wrap2 .ac a.go,.r2 .btn,.wrap2 .th .cta a.p,.wrap2 .fd button{background:var(--accs);border-color:#56528f;color:#fff}
.r2 .cta{background:var(--card);border-color:var(--line)}.r2 .cta p{color:var(--sub)}.r2 .cta a{background:var(--accs);color:#fff}
@media(max-width:600px){.wrap2>aside.l{top:62px}}
"""
UNI_GO = [('/', '오늘 특가'), ('/추천/', '품목별 추천'), ('/핫딜/오늘-많이-내린-상품/', '오늘 많이 내린 상품'), ('/핫딜/30일-최저가/', '30일 내 최저가'), ('/생필품/', '1개당 최저가 비교'),
          ('/메뉴추천/', '아침·점심·저녁 메뉴'), ('/여행/', '여행'), ('/우리동네/', '동네 업체'), ('/키워드/', '키워드')]
_COLS = ['#8a93ff', '#5fd4c4', '#ff8fa3', '#ffc58a', '#9cc3ff', '#c79bff', '#7fe08a', '#ffa07a']


def unify(out, active='/', side=None, rail_top=''):
    """다크 페이지 HTML을 공통 틀로: 메뉴 활성 표시 + 왼쪽 목차(이 페이지 h2) + 바로 가기. 휴대폰에선 위쪽 가로 버튼."""
    import re as _re
    gnb_s = out.find('class="gnb"')
    if gnb_s > 0:
        gnb_e = out.find('</nav>', gnb_s)
        g = out[gnb_s:gnb_e].replace(' class="on"', '')
        g = g.replace(f'<a href="{active}">', f'<a class="on" href="{active}">', 1) if f'<a href="{active}">' in g else g
        out = out[:gnb_s] + g + out[gnb_e:]
    ms = out.find('<main class="in">')
    me = out.find('</main>', ms)
    if ms < 0 or me < 0 or 'class="wrap2"' in out:
        return out
    inner = out[ms + len('<main class="in">'):me]
    inner = _re.sub(r'<nav class="toc"[^>]*>.*?</nav>', '', inner, count=1, flags=_re.S)
    items, n = [], [0]

    def fix(m):
        attrs, txt = m.group(1), m.group(2)
        idm = _re.search(r'id="([^"]+)"', attrs)
        if idm:
            hid = idm.group(1)
        else:
            n[0] += 1; hid = f'h{n[0]}'; attrs += f' id="{hid}"'
        label = _re.sub(r'<[^>]+>', ' ', txt); label = _re.sub(r'\s+', ' ', label).strip()
        if label:
            gm = _re.search(r'data-g="([^"]+)"', attrs)
            items.append((hid, label) if not gm else (hid, label, gm.group(1)))
        return f'<h2{attrs}>{txt}</h2>'
    inner = _re.sub(r'<h2([^>]*)>(.*?)</h2>', fix, inner, flags=_re.S)
    import collections as _c
    fw = _c.Counter(t.split(' ')[0] for _, t, *_ in items)
    subj = [w for w, n in fw.items() if n >= 3 and len(w) >= 2]
    def short(t):
        for w in subj:
            if t.startswith(w + ' '):
                t = t[len(w) + 1:]
        t = _re.sub(r'^(사람들이 )?', '', t)
        t = _re.sub(r',\s*', ' ', t)
        t = _re.sub(r'\s*\([^)]*\)', '', t)
        return t[:1].upper() + t[1:]
    grp = [x for x in items if len(x) == 3]
    items = [(x[0], short(x[1])) for x in items if len(x) == 2] if grp else [(x[0], short(x[1])) for x in items]
    toc = ''.join(f'<a href="#{E(h)}" style="--c:{_COLS[i % 8]}"><i></i><span>{E(t)}</span></a>' for i, (h, t) in enumerate(items[:16]))
    if grp:   # 여행처럼 도시가 많은 페이지: 지역별로 묶어 모두 보여 줘요
        gs = list(dict.fromkeys(g for _, _, g in grp))
        toc = ('<details class="lgrp" open><summary><b>여행 준비·예약</b><em>' + str(min(len(items), 16)) + '개</em></summary>' + toc + '</details>') if toc else toc
        toc += '<style>.lgrp summary{cursor:pointer;list-style:none;padding:7px 10px;font-size:13px;color:var(--muted,#9aa0c8)}.lgrp summary::-webkit-details-marker{display:none}.lgrp summary:after{content:" ▾";font-size:11px}.lgrp[open] summary:after{content:" ▴"}.lgrp summary b{font-weight:500;color:var(--ink,#e9ebff)}.lgrp summary em{font-style:normal;margin-left:4px;font-size:12px}</style>'
        for gi, g in enumerate(gs):
            xs = [(h, t) for h, t, gg in grp if gg == g]
            toc += (f'<details class="lgrp"' + (' open' if gi < 1 else '') + f'><summary><b>{E(g)}</b><em>{len(xs)}곳</em></summary>'
                    + ''.join(f'<a href="#{E(h)}" style="--c:{_COLS[(gi + i) % 8]}"><i></i><span>{E(t)}</span></a>' for i, (h, t) in enumerate(xs)) + '</details>')
        toc += '<script>(function(){if(innerWidth>=900)return;[].slice.call(document.querySelectorAll("#unav details.lgrp")).forEach(function(d){[].slice.call(d.querySelectorAll("a")).forEach(function(a){d.parentNode.insertBefore(a,d)});d.parentNode.removeChild(d)})})()</script>'
    go = ''.join(f'<a href="{E(u)}"' + (' class="on"' if u == active and active != '/' else '') + f'><i></i><span>{E(t)}</span></a>' for u, t in UNI_GO)
    extra = ''.join(f'<div class="lt">{E(t)}</div><nav class="lnav go">' + ''.join(f'<a href="{E(h)}" style="--c:{_COLS[(i + 3) % 8]}"><i></i><span>{E(l)}</span>' + (f'<b>{E(b)}</b>' if b else '') + '</a>' for i, (h, l, b) in enumerate(lst)) + '</nav>' for t, lst in (side or []) if lst)
    aside = f'<aside class="l" aria-label="이 페이지 목차"><div class="lt">이 페이지</div><nav class="lnav" id="unav">{toc}</nav>{extra}<div class="lt">바로 가기</div><nav class="lnav go">{go}</nav></aside>'
    spy = ('<script>(function(){var ls=[].slice.call(document.querySelectorAll("#unav a"));if(!ls.length||!("IntersectionObserver" in window))return;var m={};ls.forEach(function(a){m[a.getAttribute("href").slice(1)]=a});'
           'var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){ls.forEach(function(x){x.classList.remove("on")});var a=m[e.target.id];if(a){a.classList.add("on");if(innerWidth<900)a.scrollIntoView({inline:"center",block:"nearest"})}}})},{rootMargin:"-140px 0px -65% 0px"});'
           'Object.keys(m).forEach(function(id){var h=document.getElementById(id);if(h)io.observe(h)})})();</script>')
    if active.startswith('/여행/'):
        _cpf = globals().get('CP_HREF')
        if not _cpf:
            try:
                _cpl = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'deals', 'live', 'hist.json'), encoding='utf-8')).get('cpl') or {}
            except Exception:
                _cpl = {}
            _cpf = lambda k: _cpl.get('https://www.coupang.com/np/search?q=' + quote(k), 'https://www.coupang.com/np/search?q=' + quote(k))
        _cp = _cpf
        _kit = [('캐리어', '기내용·화물용'), ('해외 eSIM', '로밍보다 저렴'), ('여행용 멀티어댑터', '돼지코·만능 플러그'), ('보조배터리 20000mAh', '기내 반입'), ('목베개', '장거리 비행'), ('여행용 파우치', '짐 정리')]
        _gd = [('도쿄', '일본'), ('오사카', '일본'), ('후쿠오카', '일본'), ('다낭', '베트남'), ('방콕', '태국'), ('발리', '인도네시아'), ('세부', '필리핀'), ('나트랑', '베트남'), ('싱가포르', '싱가포르'), ('괌', '미국령')]
        rail = ('<aside class="r2" aria-label="여행 준비">' + rail_top +
                '<div class="bx"><h3>도시별 여행 가이드<a href="/여행/">전체</a></h3><div class="rkl">' + ''.join(f'<a href="/여행/{quote(c)}/"><i>{i + 1}</i><div><strong>{E(c)}</strong><span>{E(n)} · 날씨·숙소·일정</span></div></a>' for i, (c, n) in enumerate(_gd)) + '</div></div>'
                '<div class="bx"><h3>여행 준비물 최저가</h3><div class="rkl">' + ''.join(f'<a href="{E(_cp(k))}" target="_blank" rel="nofollow sponsored noopener"><i>{i + 1}</i><div><strong>{E(k)}</strong><span>{E(t)} · 쿠팡 가격 보기</span></div></a>' for i, (k, t) in enumerate(_kit)) + '</div></div>'
                '<div class="bx cta"><h3>근처 숙소 예약 바로가기</h3><p>가고 싶은 도시를 고르면 그 도시 숙소 목록이 새 창으로 열려요.</p><a href="https://www.agoda.com/ko-kr/" target="_blank" rel="nofollow sponsored noopener">아고다 숙소 보기</a></div>'
                '<div class="bx"><h3>다른 곳 특가</h3><div class="sh"><a href="/알리/" style="--im:url(/img/scene/direct.webp)"><b>알리 초특가</b>해외직구</a><a href="/아마존/" style="--im:url(/img/scene/deal.webp)"><b>아마존</b>해외직구</a><a href="/" style="--im:url(/img/scene/airport.webp)"><b>오늘 특가</b>쿠팡·토스</a><a href="/공짜/" style="--im:url(/img/scene/free.webp)"><b>1000원·공짜</b>선착순</a></div></div></aside>')
    else:
     rail = ('<aside class="r2" aria-label="오늘의 특가">' + rail_top +
            '<div class="bx"><h3>오늘 많이 내린 상품<a href="/핫딜/오늘-많이-내린-상품/">전체</a></h3><div class="rkl" id="r2d"><span>불러오는 중…</span></div></div>'
            '<div class="bx"><h3>1개당 최저가<a href="/생필품/">전체</a></h3><div class="rkl" id="r2u"></div></div>'
            '<div class="bx cta"><h3>카톡 핫딜방</h3><p>값이 크게 내린 먹거리·생활용품만 하루 몇 번 골라 보내 드려요.</p><a href="https://open.kakao.com/o/grwpTR0i" target="_blank" rel="noopener">방 들어가기</a></div>'
            '<div class="bx"><h3>다른 곳 특가</h3><div class="sh"><a href="/알리/" style="--im:url(/img/scene/direct.webp)"><b>알리 초특가</b>해외직구</a><a href="/아마존/" style="--im:url(/img/scene/deal.webp)"><b>아마존</b>해외직구</a><a href="/여행/" style="--im:url(/img/scene/airport.webp)"><b>호텔·여행</b>아고다</a><a href="/공짜/" style="--im:url(/img/scene/free.webp)"><b>1000원·공짜</b>선착순</a></div></div></aside>')
    rjs = ('<script>(function(){function e(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]})}'
           'fetch("/preview/hotdeal-dark/data.json").then(function(r){return r.json()}).then(function(D){var it=(D.items||[]).filter(function(x){return x.d>0&&!x.m}).sort(function(a,b){return b.d-a.d}).slice(0,6);'
           'var _d=document.getElementById("r2d");if(!_d)return;_d.innerHTML=it.map(function(x,i){return \'<a href="/상품/\'+e(x.id)+\'/"><i>\'+(i+1)+\'</i><img loading="lazy" src="\'+e(x.i)+\'" alt=""><div><strong>\'+e(x.n)+\'</strong><span><b>-\'+x.d+\'%</b> \'+x.p.toLocaleString()+\'원</span></div></a>\'}).join("");'
           'var u=(D.units||[]).slice(0,5);document.getElementById("r2u").innerHTML=u.map(function(x,i){return \'<a href="\'+e(x.l)+\'" target="_blank" rel="nofollow sponsored noopener"><i>\'+(i+1)+\'</i><img loading="lazy" src="\'+e(x.i)+\'" alt=""><div><strong>\'+e(x.k)+\' · \'+e(x.n)+\'</strong><span>\'+e(x.pl)+\' <b>\'+Math.round(x.up).toLocaleString()+\'원</b></span></div></a>\'}).join("")}).catch(function(){var _d=document.getElementById("r2d");if(_d)_d.innerHTML="<span>잠시 뒤 다시 보여 드려요</span>"})})();</script>')
    _R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    rail = scene_photos(_R, rail)
    _cr = credits_html([(k, photo(_R, 's:' + k)) for k in ('direct', 'deal', 'airport', 'free') if photo(_R, 's:' + k)])
    rail = rail.replace('</aside>', (f'<div style="font-size:12px;color:#bdbdcf;padding:0 4px">{_cr}</div>' if _cr else '') + '</aside>', 1)
    out = out[:ms] + f'<div class="in wrap2">{aside}<main class="in">{inner}</main>{rail}</div>{spy}{rjs}' + out[me + len('</main>'):]
    st = out.find('</style>')
    return out[:st] + UNI_CSS + out[st:] if st > 0 else out


# ---------------------------------------------------------------- 실물 사진 (위키미디어 공용) — photo_list.PHOTOS
_PH = None


def photo(ROOT, key):
    global _PH
    if _PH is None:
        try:
            _PH = json.load(open(os.path.join(ROOT, 'data', 'tour.json'), encoding='utf-8')).get('photos') or {}
            import importlib.util as _u
            _s = _u.spec_from_file_location('plist', os.path.join(ROOT, 'tools', 'photo_list.py')); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m)
            _PH = {k: v for k, v in _PH.items() if _m.PHOTOS.get(k) and v.get('t', _m.PHOTOS[k]) == _m.PHOTOS[k]}
        except Exception:
            _PH = {}
    return _PH.get(key)


def credits_html(used):
    """페이지에 쓴 사진의 저작자·라이선스 목록"""
    used = [u for u in used if u]
    if not used:
        return ''
    seen, rows = set(), []
    for name, p in used:
        if p['i'] in seen:
            continue
        seen.add(p['i'])
        rows.append(f'<li>{E(name)}: <a href="{E(p.get("u") or p["i"])}" target="_blank" rel="noopener">{E(p["cr"])}</a></li>')
    return '<details class="pcr"><summary>사진 출처</summary><ul>' + ''.join(rows) + '</ul></details>'


def scene_photos(ROOT, html_):
    """/img/scene/X.webp (만든 그림) → 위키미디어 실물 사진 's:X' 가 있으면 바꾸고, 맨 아래에 사진 출처를 붙여요"""
    import re as _re
    used = []
    def rep(m):
        k = m.group(1); p = photo(ROOT, 's:' + k)
        if not p:
            return m.group(0)
        used.append((k, p)); return p['i']
    html_ = _re.sub(r'/img/scene/([a-z]+)\.webp', rep, html_)
    if used:
        c = credits_html(used).replace('<details class="pcr">', '<details class="pcr" style="max-width:1320px;margin:10px auto;padding:0 20px;font-size:13px;color:#bdbdcf">')
        html_ = html_.replace('</footer>', c + '</footer>', 1) if '</footer>' in html_ else html_.replace('</body>', c + '</body>', 1)
    return html_


# ---------------------------------------------------------------- 여행 영상 (유튜브 퍼가기, data/travel_videos.json)
_TV = None


def travel_videos(ROOT, name):
    global _TV
    if _TV is None:
        try:
            _TV = json.load(open(os.path.join(ROOT, 'data', 'travel_videos.json'), encoding='utf-8')).get('v') or {}
        except Exception:
            _TV = {}
    return _TV.get(name) or []


def _ytviews(n):
    return f'{n / 10000:.0f}만회' if n >= 10000 else f'{n:,}회'


VIDEO_CSS = (".ytv{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px}"
             ".ytv .ytc{width:100%;min-height:0;margin:0;box-shadow:none;line-height:1.4}.ytc{display:block;text-align:left;background:var(--card,#1c1c26);border:1px solid var(--line,#33333f);border-radius:14px;overflow:hidden;cursor:pointer;padding:0;color:inherit;font:inherit}"
             ".ytc .ytth{position:relative;aspect-ratio:16/9;background:#000}.ytc .ytth{display:block;overflow:hidden}.ytc .ytth img{width:100%!important;height:100%!important;max-width:none;object-fit:cover;display:block;border-radius:0}.ytc .yttx{display:block}"
             ".ytc .ytth:after{content:'';position:absolute;left:50%;top:50%;width:54px;height:38px;margin:-19px 0 0 -27px;border-radius:10px;background:rgba(0,0,0,.65) url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='white' d='M8 5v14l11-7z'/%3E%3C/svg%3E\") center/22px no-repeat}"
             ".ytc .ytth em{position:absolute;right:6px;bottom:6px;font-style:normal;font-size:12px;background:rgba(0,0,0,.8);color:#fff;padding:1px 6px;border-radius:5px}"
             ".ytc .ytrg{position:absolute;left:6px;top:6px;font-style:normal;font-size:13px;background:rgba(44,42,69,.92);color:#fff;padding:2px 9px;border-radius:6px;z-index:1}"
             ".ytc .yttx{padding:10px 12px 12px}.ytc b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-weight:400;font-size:15px;line-height:1.45;color:var(--ink,#f6f6fa)}"
             ".ytc small{display:block;margin-top:4px;font-size:13px;color:var(--mute,#bdbdcf)}"
             "@media(max-width:700px){.ytv{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:10px;padding-bottom:6px;scrollbar-width:thin}.ytv .ytc{flex:0 0 74%;scroll-snap-align:start}}"
             "#ytm{position:fixed;inset:0;z-index:120;background:rgba(6,6,10,.9);display:none;align-items:center;justify-content:center;padding:16px}#ytm.on{display:flex}"
             "#ytm .bx2{width:min(960px,100%)}#ytm .fr{position:relative;aspect-ratio:16/9;background:#000;border-radius:12px;overflow:hidden}#ytm iframe{position:absolute;inset:0;width:100%;height:100%;border:0}"
             "#ytm p{color:#e6e6f0;margin-top:10px;font-size:14.5px}#ytm p a{color:#bdbdcf;text-decoration:underline}#ytm button.x{position:absolute;top:12px;right:16px;font-size:30px;color:#fff;background:none;border:0;cursor:pointer}")
VIDEO_JS = ('<div id="ytm" role="dialog" aria-label="영상 보기"><button class="x" aria-label="닫기">×</button><div class="bx2"><div class="fr"></div><p></p></div></div>'
            '<script>(function(){var m=document.getElementById("ytm");if(!m||m.dataset.ok)return;m.dataset.ok=1;var fr=m.querySelector(".fr"),cp=m.querySelector("p");'
            'function close(){m.classList.remove("on");fr.innerHTML=""}'
            'document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest("[data-yt]");if(b){e.preventDefault();e.stopPropagation();'
            'fr.innerHTML=\'<iframe src="https://www.youtube-nocookie.com/embed/\'+b.dataset.yt+\'?autoplay=1&rel=0" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen title="영상"></iframe>\';'
            'cp.innerHTML=(b.dataset.ytt||"")+\' · <a href="https://www.youtube.com/watch?v=\'+b.dataset.yt+\'" target="_blank" rel="noopener">유튜브에서 보기</a>\';m.classList.add("on");return}'
            'if(m.classList.contains("on")&&(e.target===m||e.target.closest(".x")))close()},true);document.addEventListener("keydown",function(e){if(e.key==="Escape")close()})})();</script>')


def video_cards(vs, name=''):
    """[[id, 제목, 조회수, 채널, 길이], ...] → 카드 (누르면 우리 페이지 안에서 재생)"""
    return '<div class="ytv">' + ''.join(
        f'<button class="ytc" data-yt="{E(v[0])}" data-ytt="{E(v[1][:60] + " · " + v[3])}" aria-label="{E(v[1][:40])} 영상 재생"><span class="ytth"><img loading="lazy" src="https://i.ytimg.com/vi/{E(v[0])}/mqdefault.jpg" alt="">' + (f'<i class="ytrg">{E(name)}</i>' if name else '') + f'<em>{E(v[4])}</em></span>'
        f'<span class="yttx"><b>{E(v[1])}</b><small>{E(v[3])} · 조회수 {_ytviews(v[2])}</small></span></button>' for v in vs) + '</div>'
