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
