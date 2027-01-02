"""동네 업체 지역 페이지(/안내/<업종>/<지역>/, /음식점/<종류>/<지역>/, /병원/<과>/<지역>/) 보강 — 빌드 마지막에 실행
1) 업종·음식 종류를 보여 주는 실물 사진(위키미디어 공용, 출처 표시)을 맨 위에 크게
2) 약국·병원: 심평원 공공데이터(data/hira_phone.json)에 같은 이름·같은 자리(약 200m 안)가 있으면 전화번호를 글자로 보여 주고 바로 걸기
3) 번호가 있는 곳만 LocalBusiness 구조화 데이터
4) '정보가 바뀌었을 수 있어요 — 전화 전 확인' 안내"""
import os, re, json, html as _h, importlib.util as _iu

E = lambda s: _h.escape(str(s), quote=True)


def _bp(ROOT):
    sp = _iu.spec_from_file_location('biz_photos', os.path.join(ROOT, 'tools', 'biz_photos.py')); m = _iu.module_from_spec(sp); sp.loader.exec_module(m); return m


def _norm(t):
    return re.sub(r'\(주\)|㈜|주식회사|\([^)]*\)|[\s·.,\-_]', '', t or '').lower()


NOTE = ('<p class="bz-note" style="margin:10px 0;padding:10px 12px;border-radius:10px;background:#1c1c26;border:1px solid #2b2b38;font-size:13px;line-height:1.6;color:#d6d6e2;word-break:keep-all">'
        '이름·주소는 공공데이터 기준이에요. 가게 사정으로 <b style="font-weight:500">정보가 바뀌었을 수 있어요 — 가기 전·부르기 전에 꼭 전화로 확인</b>하세요.{extra}</p>')


def run(ROOT, OUT):
    BP = _bp(ROOT)
    try:
        HI = json.load(open(os.path.join(ROOT, 'data', 'hira_phone.json'), encoding='utf-8'))
    except Exception:
        HI = None
    idx = {}
    if HI:
        for kind, rows in HI['rows'].items():
            d = idx.setdefault(kind, {})
            for name, addr, tel, lat, lng in rows:
                try:
                    d.setdefault(_norm(name), []).append((float(lat), float(lng), tel, addr))
                except (TypeError, ValueError):
                    pass
    jobs = []
    for top, kind_of in (('안내', lambda t: 't:' + t), ('음식점', lambda t: 'f:' + t), ('병원', lambda t: None)):
        base = os.path.join(OUT, top)
        if not os.path.isdir(base):
            continue
        for t in os.listdir(base):
            d = os.path.join(base, t)
            if not os.path.isdir(d):
                continue
            for r in os.listdir(d):
                fp = os.path.join(d, r, 'index.html')
                if os.path.exists(fp):
                    jobs.append((top, t, fp, kind_of(t)))
    n_pages = n_tel = n_cards = 0
    for top, t, fp, key in jobs:
        s = open(fp, encoding='utf-8').read()
        if 'class="bz-note"' in s or 'class="shop"' not in s:
            continue
        ms = s.find('<main'); me = s.rfind('</main>')
        if ms < 0 or me < 0:
            continue
        body = s[ms:me]
        ph_idx = idx.get('약국' if (top, t) == ('안내', '약국') else ('병원' if top == '병원' else ''), {})
        ld, got = [], 0

        def fix(m):
            nonlocal got
            card = m.group(0)
            b = re.search(r'<button type="button" class="btn ghost sm call lookup" data-name="([^"]*)" data-q="[^"]*" data-lat="([^"]*)" data-lng="([^"]*)"[^>]*>.*?</button>', card, re.S)
            if not b or not ph_idx:
                return card
            name = _h.unescape(b.group(1))
            try:
                lat, lng = float(b.group(2)), float(b.group(3))
            except ValueError:
                return card
            c = [x for x in ph_idx.get(_norm(name), []) if abs(x[0] - lat) < 0.002 and abs(x[1] - lng) < 0.0025]
            if len(c) != 1:
                return card
            tel = c[0][2]
            digits = re.sub(r'[^0-9]', '', tel)
            card = card.replace(b.group(0), f'<a class="btn ghost sm call" href="tel:{E(digits)}"><span aria-hidden="true">☎</span> 전화</a>', 1)
            card = re.sub(r'(<p class="addr">.*?</p>)', lambda mm: mm.group(1) + f'<p class="tel" style="margin:4px 0;font-size:15px">☎ <a href="tel:{E(digits)}" style="color:#7fd1ff;font-weight:600;text-decoration:none;white-space:nowrap">{E(tel)}</a></p>', card, count=1, flags=re.S)
            addr = re.search(r'<p class="addr">(.*?)</p>', card, re.S)
            ld.append({'@type': 'LocalBusiness', 'name': name, 'telephone': tel, 'address': {'@type': 'PostalAddress', 'streetAddress': _h.unescape(addr.group(1)) if addr else c[0][3], 'addressCountry': 'KR'}})
            got += 1
            return card
        body2 = re.sub(r'<article class="shop".*?</article>', fix, body, flags=re.S)
        n_cards += body.count('<article class="shop"')
        extra = (f' 전화번호는 건강보험심사평가원 공공데이터({E(HI["_fetched"])} 받음)에서 이름·위치가 맞는 곳만 붙였어요.' if got else
                 ' 공공데이터에 전화번호가 없어서, ‘전화’를 누르면 지도에 등록된 번호를 찾아 연결해요.')
        hero = BP.hero(key) if key else ''
        k = body2.find('</section>')
        if k < 0:
            continue
        k += len('</section>')
        body2 = body2[:k] + hero + NOTE.format(extra=extra) + body2[k:]
        s = s[:ms] + body2 + s[me:]
        head = BP.CSS
        if ld:
            head += '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'item': x} for i, x in enumerate(ld[:40])]}, ensure_ascii=False) + '</script>'
        s = s.replace('</head>', head + '</head>', 1)
        open(fp, 'w', encoding='utf-8').write(s)
        n_pages += 1; n_tel += got
    print(f'동네 업체 페이지 보강: {n_pages}쪽 · 카드 {n_cards}곳 중 전화번호 붙임 {n_tel}곳')
    return n_pages
