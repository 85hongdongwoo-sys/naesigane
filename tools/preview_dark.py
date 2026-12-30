"""다크 모드 핫딜 메인 시안(/preview/hotdeal-dark/)을 빌드 때마다 오늘 데이터로 다시 만든다.

- 시안이라 검색 제외(noindex), 메뉴 연결 없음.
- 템플릿: tools/preview_dark.tpl.html  →  _site/preview/hotdeal-dark/index.html + data.json
사용: build.py 끝에서 make(ROOT, OUT, CFG) 호출
"""
import html, json, os, re, datetime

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
    faq_html = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)
    ld = [{"@context": "https://schema.org", "@type": "Product", "name": nm, "sku": pid, "category": cat, **({"image": c['i']} if c.get('i') else {}),
           **({} if c.get('ended') else {"offers": {"@type": "Offer", "price": p, "priceCurrency": "KRW", "url": c.get('abs') or c['l'], "availability": "https://schema.org/InStock"}})},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    if c.get('crumb_ld'):
        ld.append(c['crumb_ld'])
    short = nm if len(nm) <= 24 else nm[:24] + '…'
    title = f'{nm[:48]} 최저가·가격 기록 {_won(p)}' + (f' · {un[0]}당 {round(un[1]):,}원' if un else '') + ' | 내시간에'
    desc = f'{nm[:60]} 쿠팡 가격 기록. 지금 {_won(p)}, 기록 최저 {_won(lo)}({md(lo_d)}), 평소 {_won(mid)}. 날짜별 가격 그래프와 지금 사도 되는지 판단을 확인하세요.'
    rep = {'{{TITLE}}': E(title), '{{DESC}}': E(desc), '{{HEAD}}': c.get('head', '<meta name="robots" content="noindex,nofollow">'), '{{HOME}}': c.get('home', '/'),
           '{{CAT}}': E(cat), '{{SHORT}}': E(short), '{{IMG}}': E(c.get('i') or ''), '{{NAME}}': E(nm), '{{ID}}': E(pid), '{{CHIPS}}': chips,
           '{{P}}': _won(p), '{{WAS}}': was, '{{WHEN}}': E(when), '{{VCLS}}': vcls, '{{VTITLE}}': E(vt), '{{VTEXT}}': E(vx),
           '{{POS}}': f'{pos:.0f}', '{{LO}}': _won(lo), '{{MID}}': _won(mid), '{{HI}}': _won(hi), '{{MIX}}': mixh, '{{LINK}}': E(c['l']),
           '{{STATS}}': stats, '{{SAY}}': ''.join(f'<p>{E(x)}</p>' for x in say), '{{DAYS}}': ''.join(rows[:8]), '{{DAYSMORE}}': more,
           '{{SPEC}}': ins_html + var_html + spec_html, '{{CMP}}': cmp_html, '{{ALT}}': alt, '{{TIPS}}': tips, '{{FAQ}}': faq_html,
           '{{SERIES}}': json.dumps(cmp_h if mix else h), '{{MIDV}}': str(mid), '{{LOV}}': str(lo),
           '<!--LD-->': ''.join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>' for o in ld)}
    out = tpl
    for k, v in rep.items():
        out = out.replace(k, v)
    return out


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
        say = [f'{k}는 네이버에서 한 달에 약 {tot:,}번 검색되는 말이에요. 그중 휴대폰 검색이 {round(mob / tot * 100) if tot else 0}%예요.',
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
        write(path, out)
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
        write(path, out)
        urls.append(path)
    print('매일 목록 페이지:', len(urls), len(drops), len(lows))
    return urls
