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


def make_products(ROOT, OUT, D, HI, data, picks):
    tpl_p = os.path.join(ROOT, 'tools', 'preview_product.tpl.html')
    if not os.path.exists(tpl_p):
        return []
    tpl = open(tpl_p, encoding='utf-8').read()
    by_id = {x['id']: x for x in data['items']}
    made = []
    dt = datetime.date.fromisoformat(D['date'])
    when = f'{dt.month}월 {dt.day}일 {D.get("time", "")}'
    for pid in picks:
        x = by_id.get(pid)
        if not x:
            continue
        h = [list(s) for s in x['h']] or [[D['date'], x['p']]]
        if h[-1][0] != D['date']:
            h.append([D['date'], x['p']])
        else:
            h[-1][1] = x['p']
        mix = bool(x.get('m'))
        vals = [v for _, v in h]
        same = [v for v in vals if abs(v / x['p'] - 1) <= 0.2] if mix else vals
        cmp_h = [s for s in h if s[1] in same]
        lo = min(same); hi = max(same); mid = sorted(same)[len(same) // 2]; avg = sum(same) / len(same)
        lo_d = next(s[0] for s in cmp_h if s[1] == lo); hi_d = next(s[0] for s in cmp_h if s[1] == hi)
        changes = sum(1 for a, b in zip(vals, vals[1:]) if a != b)
        days = len(h); p = x['p']
        md = lambda s: f'{int(s[5:7])}월 {int(s[8:])}일'
        # 판정
        if days < 5:
            vcls, vt, vx = '', '가격 기록을 쌓는 중이에요', f'아직 {days}일만 기록했어요. 닷새가 넘으면 평소 가격과 비교해 판단해 드려요.'
        elif p <= lo:
            vcls, vt, vx = 'g', '✔ 지금 사기 좋아요', (f'같은 옵션 값대로 확인한 {len(same)}번 가운데 지금 값이 가장 낮아요.' if mix else f'기록한 {days}일 가운데 지금 값이 가장 낮아요.') + (f' 평소({_won(mid)})보다 {_won(mid - p)} 싸요.' if mid > p else '')
        elif x['d'] >= 10:
            vcls, vt, vx = 'g', f'✔ 평소보다 {x["d"]}% 싸요', f'평소 {_won(x["u"])} 안팎인데 지금 {_won(p)}이에요. 기록 최저 {_won(lo)}({md(lo_d)})보다는 {_won(p - lo)} 높아요.'
        elif p > mid * 1.05:
            vcls, vt, vx = 'w', '⏳ 조금 기다려 보세요', f'평소({_won(mid)})보다 {round((p / mid - 1) * 100)}% 비싸요. {md(lo_d)}에는 {_won(lo)}였어요.'
        else:
            vcls, vt, vx = '', '평소 가격이에요', f'{"같은 옵션 값대로 확인한 " + str(len(same)) + "번" if mix else "기록한 " + str(days) + "일"} 동안의 보통 값({_won(mid)})과 비슷해요. 급하지 않다면 값이 내릴 때 사도 돼요.'
        pos = 50 if hi == lo else max(0, min(100, (p - lo) / (hi - lo) * 100))
        chips = ''.join(f'<span>{E(c)}</span>' for c in [x['c'], '로켓배송' if x['r'] else '판매자 배송', f'가격 기록 {days}일'] if c)
        was = (f'<s>{_won(x["u"])}</s><em>-{x["d"]}%</em>' if x.get('u') and x['d'] > 0 else '')
        mixh = ('<p class="mix">이 상품 번호에는 묶음 수가 다른 옵션이 여러 개 있어서, 날마다 다른 옵션 값이 잡혀 가격이 크게 오르내려 보여요. 그래서 지금 값과 비슷한 값대끼리만 비교했어요. 쿠팡에서 옵션 이름과 개수를 꼭 확인하세요.</p>' if mix else '')
        st = [('지금 가격', _won(p), when.split(' ')[0] + ' ' + when.split(' ')[1], ''), ('평소 가격', _won(mid), '기록의 가운데 값', ''),
              ('기록 최저', _won(lo), md(lo_d), 'lo'), ('기록 최고', _won(hi), md(hi_d), 'hi'),
              ('평균', _won(avg), f'{len(same)}번 확인', ''), ('최저와 차이', '같아요' if p == lo else '+' + _won(p - lo), '지금 − 기록 최저', ''),
              ('가격 바뀐 횟수', f'{changes}번', f'{days}일 동안', ''), ('기록 기간', f'{days}일', f'{md(h[0][0])}부터', '')]
        stats = ''.join(f'<div class="{c}"><span>{E(a)}</span><b>{E(b)}</b><small>{E(s)}</small></div>' for a, b, s, c in st)
        say = [f'{when} 기준 쿠팡 가격은 {_won(p)}이에요.']
        say.append(f'내시간에가 {md(h[0][0])}부터 {days}일 동안 기록한 가격은 가장 쌀 때 {_won(lo)}({md(lo_d)}), 가장 비쌀 때 {_won(hi)}({md(hi_d)})였고, 보통은 {_won(mid)} 안팎이었어요.')
        if changes:
            say.append(f'그동안 가격이 {changes}번 바뀌었어요. ' + ('자주 오르내리는 상품이라 급하지 않다면 최저가 근처로 내려올 때를 기다려 볼 만해요.' if changes >= days / 3 else '가격이 비교적 안정적인 상품이에요.'))
        else:
            say.append('기록하는 동안 가격이 한 번도 바뀌지 않았어요. 지금 값이 이 상품의 보통 가격이에요.')
        say.append(vx)
        say.append('로켓배송 상품이라 보통 다음 날 받아요. 와우 회원이 아니면 금액에 따라 배송비가 붙을 수 있어요.' if x['r'] else '판매자 배송 상품이라 배송비와 도착일이 판매자마다 달라요. 결제 화면에서 총액을 확인하세요.')
        rows = []
        prev = None
        for dte, v in h:
            ch = '' if prev is None else ('–' if v == prev else (f'<span class="dn">▼ {_won(prev - v)}</span>' if v < prev else f'<span class="up">▲ {_won(v - prev)}</span>'))
            rows.append(f'<tr><td>{md(dte)}</td><td class="n">{_won(v)}</td><td class="n">{ch}</td></tr>')
            prev = v
        rows = rows[::-1]
        days_html = ''.join(rows[:8]); more = (f'<details class="more"><summary>날짜별 가격 {len(rows) - 8}일 더 보기</summary><table class="days"><tbody>{"".join(rows[8:])}</tbody></table></details>' if len(rows) > 8 else '')
        alts = [y for y in data['items'] if y['c'] == x['c'] and y['id'] != pid and y['d'] > 0][:8]
        alt = ('<section class="sec"><h2>같은 분야에서 지금 내린 상품</h2><div class="alt">' + ''.join(
            f'<a href="{E(y["l"])}" target="_blank" rel="nofollow sponsored noopener"><div class="im"><img loading="lazy" src="{E(y["i"])}" alt=""></div><div><b>{_won(y["p"])}</b> <em>-{y["d"]}%</em><span>{E(y["n"])}</span></div></a>' for y in alts) + '</div></section>') if alts else ''
        tips = ''.join(f'<li>{E(t)}</li>' for t in CAT_TIPS.get(x['c'], ['옵션 이름의 개수와 용량을 확인하세요.', '배송비를 더한 총액으로 비교하세요.', '가격 기록 그래프로 평소 가격을 확인하세요.']))
        nm = x['n']
        faq = [(f'{nm} 지금 가격은 얼마예요?', f'{when} 기준 쿠팡에서 {_won(p)}이에요. 쿠팡 가격은 하루에도 여러 번 바뀌어요.'),
               (f'{nm} 가장 쌌을 때는 언제예요?', f'내시간에가 기록한 {days}일 중에는 {md(lo_d)}에 {_won(lo)}로 가장 쌌어요.'),
               (f'{nm} 평소 가격은 얼마예요?', f'기록한 가격의 가운데 값은 {_won(mid)}이고, 평균은 {_won(avg)}이에요.'),
               ('지금 사도 될까요?', vx),
               ('여기서 사면 더 비싸지나요?', '아니요. 같은 쿠팡 상품 페이지로 연결돼요. 내시간에는 쿠팡 파트너스 수수료를 받지만, 사는 사람이 내는 값은 같아요.')]
        faq_html = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)
        ld = [{"@context": "https://schema.org", "@type": "Product", "name": nm, "image": x['i'], "sku": pid, "category": x['c'],
               "offers": {"@type": "Offer", "price": p, "priceCurrency": "KRW", "url": x['l'], "availability": "https://schema.org/InStock"}},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
        short = nm if len(nm) <= 24 else nm[:24] + '…'
        rep = {'{{TITLE}}': E(f'{nm} 최저가·가격 기록 {_won(p)} - 지금 사도 될까 | 내시간에'),
               '{{DESC}}': E(f'{nm} 쿠팡 가격 기록. 지금 {_won(p)}, 기록 최저 {_won(lo)}({md(lo_d)}), 평소 {_won(mid)}. 날짜별 가격 그래프와 지금 사도 되는지 판단을 확인하세요.'),
               '{{CAT}}': E(x['c']), '{{SHORT}}': E(short), '{{IMG}}': E(x['i']), '{{NAME}}': E(nm), '{{ID}}': E(pid), '{{CHIPS}}': chips,
               '{{P}}': _won(p), '{{WAS}}': was, '{{WHEN}}': E(when), '{{VCLS}}': vcls, '{{VTITLE}}': E(vt), '{{VTEXT}}': E(vx),
               '{{POS}}': f'{pos:.0f}', '{{LO}}': _won(lo), '{{MID}}': _won(mid), '{{HI}}': _won(hi), '{{MIX}}': mixh, '{{LINK}}': E(x['l']),
               '{{STATS}}': stats, '{{SAY}}': ''.join(f'<p>{E(s)}</p>' for s in say), '{{DAYS}}': days_html, '{{DAYSMORE}}': more,
               '{{ALT}}': alt, '{{TIPS}}': tips, '{{FAQ}}': faq_html,
               '{{SERIES}}': json.dumps(cmp_h if mix else h), '{{MIDV}}': str(mid), '{{LOV}}': str(lo),
               '<!--LD-->': ''.join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False) + '</script>' for o in ld)}
        page = tpl
        for k, v in rep.items():
            page = page.replace(k, v)
        od = os.path.join(OUT, 'preview', 'product-dark', pid)
        os.makedirs(od, exist_ok=True)
        open(os.path.join(od, 'index.html'), 'w', encoding='utf-8').write(page)
        made.append(pid)
    return made
