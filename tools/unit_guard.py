"""1개당 가격(단위 가격) 안전장치.

상품 이름의 묶음 수를 잘못 읽으면 1개당 가격이 크게 틀려요. 그래서 품목마다 그날 상품들의 1개당 가격을 모아
가장 많이 모인 값대(서로 2배 안)의 가운데 값을 기준으로 잡고, 기준의 절반 아래·2배 위인 상품은
1개당 가격을 숨기고(총가격만 보여 줘요) 순위에서 뒤로 보내요.
deals_fetch.py(결과 만들 때)와 build.py(사이트 만들 때, 이미 받아 둔 deals.json에도) 둘 다 써요.
"""
import json
import os

from unit_parse import parse_amount


def center(vals):
    v = sorted(x for x in vals if x)
    if not v:
        return None
    best = (0, 0, 0)   # (개수, 시작, 끝)
    j = 0
    for i in range(len(v)):
        while j < len(v) and v[j] <= v[i] * 2:
            j += 1
        if j - i > best[0]:
            best = (j - i, i, j)
    w = v[best[1]:best[2]]
    n = len(w)
    return w[n // 2] if n % 2 else (w[n // 2 - 1] + w[n // 2]) / 2


def guard_rows(rows, min_n=3):
    """rows: [{'up':…}, …]. 이상한 상품은 up/a 를 지우고 'ux'에 원래 값을 남겨요. 고친 개수를 돌려줘요."""
    ups = [r.get('up') for r in rows if r.get('up')]
    if len(ups) < min_n:
        return 0
    m = center(ups)
    bad = 0
    for r in rows:
        u = r.get('up')
        if u and not (m / 2 <= u <= m * 2):
            r['ux'] = u; r['up'] = None; r['a'] = None; bad += 1
    if bad:   # 1개당 가격이 있는 상품(싼 순) 먼저, 숨긴 상품은 뒤로
        rows[:] = sorted((r for r in rows if r.get('up')), key=lambda r: r['up']) + [r for r in rows if not r.get('up')]
    return bad


RULE_DATE = '2027-01-03'   # 단위 읽기 규칙을 바꾼 날 — 이보다 앞선 품목 기록은 상품별 기록으로 새 규칙대로 다시 계산해요


def load_cats(root):
    CATS = {}
    for fn in ('catalog_more.json', 'catalog.json'):
        try:
            CATS.update({c['slug']: c for c in json.load(open(os.path.join(root, 'data', 'deals', fn), encoding='utf-8'))['items']})
        except Exception:
            pass
    return CATS


def align_old(old, now):
    """단위 읽기 규칙이 바뀌기 전(RULE_DATE 전) 품목 기록 정리.
    - (절반~2배 안인 것 중) 마지막 예전 기록이 오늘 새 규칙 값과 15% 넘게 다르면 기준이 달라진 것으로 보고 예전 기록을 모두 빼요.
    - 아니면 새 규칙 값의 절반~2배 안인 예전 기록만 남겨요."""
    old = {d: v for d, v in (old or {}).items() if v}
    if not now:
        return old
    new = {d: v for d, v in old.items() if d >= RULE_DATE}
    ov = sorted(v for d, v in old.items() if d < RULE_DATE)
    om = ov[len(ov) // 2] if ov else None   # 예전 기록끼리의 가운데 값 — 그날만 튄 값은 먼저 빼요
    prev = {d: v for d, v in old.items() if d < RULE_DATE and now / 2 <= v <= now * 2 and om / 2 < v < om * 2}
    allp = [v for d, v in sorted(prev.items())]   # 튀는 값은 빼고 본 마지막 예전 기록
    if allp and abs(allp[-1] / now - 1) > 0.15:
        return new
    new.update(prev)
    return new


def reparse(rows, c):
    """받아 둔 상품도 지금 규칙으로 양·1개당 가격을 다시 읽어요 (예전에 잘못 읽은 값이 남지 않게)"""
    if not c or c.get('unit') in (None, 'none'):
        return rows
    for r in rows:
        r.pop('ux', None)
        a = parse_amount(r.get('n', ''), c['unit'])
        r['a'] = a if a and r.get('p') else None
        r['up'] = round(r['p'] / a * c['per'], 1) if r['a'] else None
    return rows


def guard_deals(D, CATS=None):
    """deals.json 전체 점검 → {품목: 숨긴 수}"""
    rep = {}
    for key in ('cats', 'cats2'):
        for slug, c in (D.get(key) or {}).items():
            items = c.get('items') or []
            if CATS and slug in CATS:
                reparse(items, CATS[slug])
                items[:] = sorted((r for r in items if r.get('up')), key=lambda r: r['up']) + [r for r in items if not r.get('up')]
                c['items'] = items
            if key == 'cats2' and not any(r.get('up') for r in items):
                continue
            n = guard_rows(items)
            if n:
                rep[slug] = n
            if CATS and slug in CATS and CATS[slug].get('unit') not in (None, 'none') or n:
                c['items'] = items
                ok = [r['up'] for r in items if r.get('up')]
                c['nu'] = len(ok)
                if ok and c.get('min') is not None:
                    c['min'] = min(ok)
                ser = c.get('series') or []
                if ser and ok and ser[-1][0] == c.get('d'):   # 오늘 점도 바로잡은 최저로
                    ser[-1] = [ser[-1][0], min(ok)]
    return rep


def fix_file(path):
    """build 때 받아 둔 deals.json 을 그 자리에서 고쳐요"""
    if not os.path.exists(path):
        return {}
    try:
        D = json.load(open(path, encoding='utf-8'))
        dd = os.path.dirname(os.path.dirname(os.path.abspath(path)))   # data/deals
        CATS = {}
        for fn in ('catalog_more.json', 'catalog.json'):
            try:
                CATS.update({c['slug']: c for c in json.load(open(os.path.join(dd, fn), encoding='utf-8'))['items']})
            except Exception:
                pass
        rep = guard_deals(D, CATS)
        if True:
            json.dump(D, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print('1개당 가격 점검: 숨긴 상품', sum(rep.values()), '개', rep)
        return rep
    except Exception as e:
        print('1개당 가격 점검 실패:', e)
        return {}
