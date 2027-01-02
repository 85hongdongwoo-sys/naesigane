"""상품 이름에서 양(용량·무게·개수·롤·매) 읽기 — deals_fetch.py 와 unit_guard.py(사이트 빌드)가 같이 써요"""
import re

NUM = r'(\d+(?:[.,]\d+)?)'
RE_VOL = re.compile(NUM + r'\s*(ml|㎖|mL|ML|l|L|ℓ|리터)(?![a-zA-Z])')
RE_WT = re.compile(NUM + r'\s*(kg|KG|Kg|킬로|g|G|그램)(?![a-zA-Z])')
RE_CNT = re.compile(r'(\d+)\s*(개입|개|병|입|팩|캔|ea|EA|Ea|p|P|봉지|봉|구|T|매입|박스|BOX|box|세트|묶음|판|통|알|롤|매)(?![a-zA-Z가-힣])')
RE_MUL = re.compile(r'[x×X\*]\s*(\d+)(?!\s*(?:ml|mL|L|l|g|kg|cm|mm|m)\b)')
PACK_UNITS = {'개입', '개', '병', '입', '팩', '캔', 'ea', 'EA', 'Ea', 'p', 'P', '봉지', '봉', '구', 'T', '박스', 'BOX', 'box', '세트', '묶음', '판', '통', '알'}


def fnum(s):
    return float(s.replace(',', '.')) if s.count(',') == 1 and len(s.split(',')[1]) != 3 else float(s.replace(',', ''))


def counts(t, units=PACK_UNITS):
    """묶음 수: 'x' 곱하기가 있으면 서로 다른 숫자를 곱하고, 없으면 가장 큰 개수"""
    cs = [int(n) for n, u in RE_CNT.findall(t) if u in units and 0 < int(n) <= 1000]
    ms = [int(n) for n in RE_MUL.findall(t) if 0 < int(n) <= 200]
    _us = {u for n, u in RE_CNT.findall(t) if u in units and 0 < int(n) <= 1000}
    if '+' in t and len(cs) >= 2 and not ms and len(_us) == 1:  # '신라면 5봉 + 안성탕면 5봉', '12p + 12p' (같은 단위끼리만 더해요)
        tot = sum(cs)
        return tot if tot <= 2000 else None
    if ms:
        tot = 1
        for v in dict.fromkeys(cs + ms):
            tot *= v
        return tot if tot <= 2000 else None
    pl = re.search(r'(?<![\d.])([1-5])\s*\+\s*([1-5])(?:\s*\+\s*([1-5]))?(?![\d.]|\s*(?:개월|세|년))', t)
    if pl and not cs and not ms:   # '1+1', '1+1+1' 행사 묶음
        return sum(int(x) for x in pl.groups() if x)
    # 쿠팡 옵션 표기 '40개입, 2개'·'30구, 3개'·'10개입 x 5팩' → 한 묶음 개수 × 묶음 수
    inner = [int(n) for n, u in RE_CNT.findall(t) if u in ('개입', '입', '구', 'T', '매입') and 1 < int(n) <= 1000]
    outer = [int(n) for n, u in RE_CNT.findall(t) if u in ('개', '팩', '박스', 'BOX', 'box', '세트', '묶음', '판') and 1 < int(n) <= 50]
    if inner and outer:
        i_, o_ = max(inner), max(outer)
        if o_ != i_:
            return i_ * o_ if i_ * o_ <= 2000 else None
    return max(cs) if cs else 1


TOTAL_U = {'roll': ('롤',), 'sheet': ('매',), 'count': ('개', '개입', '캔', '병', '봉', '구', '알', '캡슐', '스틱', 'T', '포')}


def parse_amount(title, unit):
    t = title.replace('，', ',')
    # '(3롤, 6롤, 9롤, 12롤 ) 선택'처럼 옵션 목록이 이름에 있으면 어느 것인지 몰라서 1개당 가격을 내지 않아요
    _opt = [u for _, u in RE_CNT.findall(t)]
    if ('선택' in t or '택1' in t) and any(_opt.count(u) >= 3 for u in set(_opt)):
        return None
    # '12롤, 2팩 총 24롤'처럼 '총 N'이 있으면 그 값을 먼저 써요
    if unit in TOTAL_U:
        m = re.search(r'총\s*(\d+)\s*(' + '|'.join(TOTAL_U[unit]) + r')(?![a-zA-Z가-힣])', t)
        if m and int(m.group(1)) > 1:
            return int(m.group(1)) * (1 if unit != 'sheet' else 1)
    elif unit in ('ml', 'g'):
        m = re.search(r'총\s*' + NUM + r'\s*(' + ('ml|㎖|mL|ML|l|L|ℓ|리터' if unit == 'ml' else 'kg|KG|Kg|킬로|g|G|그램') + r')(?![a-zA-Z])', t)
        if m:
            v = fnum(m.group(1)); u = m.group(2).lower()
            v = v * (1000 if u in ('l', 'ℓ', '리터', 'kg', '킬로') else 1)
            if v >= 50:
                return round(v)
    if unit == 'ml':
        vs = {round(fnum(n) * (1 if u.lower() in ('ml', '㎖') else 1000)) for n, u in RE_VOL.findall(t)}
        vs = {v for v in vs if 50 <= v <= 20000}
        if len(vs) != 1:
            return None
        c = counts(t)
        return vs.pop() * c if c else None
    if unit == 'g':
        ws = [round(fnum(n) * (1000 if u.lower() in ('kg', '킬로') else 1)) for n, u in RE_WT.findall(t)]
        ws = [w for w in ws if 50 <= w <= 40000]
        if not ws:
            return None
        if len(set(ws)) > 1:
            return max(ws)  # '1kg(500g x 2)'처럼 합계가 같이 적힌 경우
        c = counts(t)
        return ws[0] * c if c else None
    if unit == 'count':
        gu = [int(n) for n, u in RE_CNT.findall(t) if u == '구']
        pan = [int(n) for n, u in RE_CNT.findall(t) if u == '판' and int(n) <= 20]
        if gu and pan:  # '30구 2판'
            return max(gu) * max(pan)
        if not RE_CNT.search(t) and not RE_MUL.search(t):
            return None  # 이름에 개수가 없으면 단위 가격을 내지 않아요
        c = counts(t)
        return c if c and c > 1 else None  # '1세트·1박스'처럼 1개면 단위 가격을 내지 않아요
    if unit == 'sheet':
        ss = [int(n) for n, u in RE_CNT.findall(t) if u in ('매', '매입') and 5 <= int(n) <= 3000]
        if not ss:
            return None
        rest = RE_CNT.sub(lambda m: '' if m.group(2) in ('매', '매입') else m.group(0), t)
        c = counts(rest)
        return max(ss) * c if c else None
    if unit == 'roll':
        toks = RE_CNT.findall(t)
        rs = [int(n) for n, u in toks if u == '롤' and 1 <= int(n) <= 200]
        if not rs:  # '30m, 30개입, 1개'처럼 롤 대신 개입으로 적은 화장지
            rs = [int(n) for n, u in toks if u in ('개입', '입') and 4 <= int(n) <= 100]
            if not rs and any(u in ('매', '매입') for _, u in toks):  # 키친타월 '150매, 8개' → 8롤
                rs = [int(n) for n, u in toks if u == '개' and 2 <= int(n) <= 50][:1]
                return rs[0] if rs else None
            if not rs:
                return None
        tot = max(rs)
        # 묶음 수: 'x 3' 또는 '30롤, 2개'·'30롤 3팩'의 개·팩 (같은 숫자는 한 번만)
        ms = [int(n) for n in RE_MUL.findall(t)] + [int(n) for n, u in toks if u in ('개', '팩', '묶음', '세트', '박스', 'BOX', 'box')]
        for m in dict.fromkeys(m for m in ms if 1 < m <= 20 and m not in rs):
            tot *= m
        return tot
    return None
