"""내시간에 생필품 핫딜 — 쿠팡 가격 모으기 (새벽에 몇 번 나눠 실행)

GitHub Actions(.github/workflows/deals.yml)가 매일 새벽에 돌려요.
(네이버 쇼핑 검색 API는 2026-07-31 종료돼서 쿠팡 파트너스 API만 써요)
1) 골드박스(매일 특가)·카테고리 베스트를 하루 한 번 받아요.
2) 남은 호출 수만큼 품목 검색을 돌아가며 해요 (실행마다 호출 수 제한이 있어서 새벽에 몇 번 나눠 실행).
3) 상품 이름에서 용량·개수를 읽어 '1L당·1봉당' 단위 가격을 계산하고,
4) 지난 기록(hist.json)과 비교해 '평소보다 저렴해요·올랐어요·목록에서 사라짐'을 표시해요.
결과: OUT/deals.json(사이트가 읽는 요약), OUT/hist.json(가격 기록)

환경변수: COUPANG_ACCESS_KEY, COUPANG_SECRET_KEY, COUPANG_MAX_CALLS(기본 10)
사용: python3 tools/deals_fetch.py OUT_DIR [--hist 기존 hist.json] [--fixture 테스트 폴더]
"""
import datetime, hashlib, hmac, html, json, os, re, statistics, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.date().isoformat()
KEEP_DAYS = 400   # 품목·상품 가격 기록 보관 (6·12개월 그래프용). 상품별 기록은 92일이 지나면 주 1점으로 줄여요
DAILY_DAYS = 92

args = sys.argv[1:]
OUT = args[0] if args and not args[0].startswith('--') else 'deals-out'
def opt(name):
    return args[args.index(name) + 1] if name in args else None
HIST_IN, FIXTURE = opt('--hist'), opt('--fixture')
if opt('--today'):  # 테스트용 날짜 바꾸기
    TODAY = opt('--today')

CAT = json.load(open(os.path.join(ROOT, 'data', 'deals', 'catalog.json'), encoding='utf-8'))['items']
try:  # '최저가 비교' 분야별 품목 (가전·디지털·패션 …) — 결과는 deals.json 'cats2'에만 넣어요 (핫딜 페이지는 그대로)
    CAT2 = [c for c in json.load(open(os.path.join(ROOT, 'data', 'deals', 'catalog_more.json'), encoding='utf-8'))['items'] if c['slug'] not in {x['slug'] for x in CAT}]
except Exception:
    CAT2 = []
CAT2_PER_RUN = 8   # 실행마다 최대 8번 (하루 24번 실행 → 192번, 품목마다 하루 한 번)

# ---------------------------------------------------------------- 이름에서 양 읽기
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
    if '+' in t and len(cs) >= 2 and not ms:  # '신라면 5봉 + 안성탕면 5봉', '12p + 12p'
        tot = sum(cs)
        return tot if tot <= 2000 else None
    if ms:
        tot = 1
        for v in dict.fromkeys(cs + ms):
            tot *= v
        return tot if tot <= 2000 else None
    return max(cs) if cs else 1


def parse_amount(title, unit):
    t = title.replace('，', ',')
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


def match2(c, r):
    if r['p'] < c.get('minp', 500) or (c.get('maxp') and r['p'] > c['maxp']):
        return False
    return match(c, r['n'] + ' ')


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).strip()


def match(c, name):
    if c.get('need') and not any(w.strip() in name for w in c['need']):
        return False
    return not any(w in name for w in c.get('ban', []))

# ---------------------------------------------------------------- 쿠팡 API
CP_CALLS = 0
CP_MAX = int(os.environ.get('COUPANG_MAX_CALLS') or 10)
def cp_get(path, params):
    """쿠팡 파트너스 API GET. 실패하면 None"""
    global CP_CALLS
    if FIXTURE:
        fp = os.path.join(FIXTURE, 'cp_' + re.sub(r'\W', '_', path + json.dumps(params, ensure_ascii=False)) + '.json')
        return json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else None
    ak, sk = os.environ.get('COUPANG_ACCESS_KEY'), os.environ.get('COUPANG_SECRET_KEY')
    if not (ak and sk) or CP_CALLS >= CP_MAX:
        return None
    CP_CALLS += 1
    full = '/v2/providers/affiliate_open_api/apis/openapi/v1' + path
    qs = urllib.parse.urlencode(params)
    dt = datetime.datetime.now(datetime.timezone.utc).strftime('%y%m%dT%H%M%SZ')
    sig = hmac.new(sk.encode(), (dt + 'GET' + full + qs).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request('https://api-gateway.coupang.com' + full + ('?' + qs if qs else ''),
                                 headers={'Authorization': f'CEA algorithm=HmacSHA256, access-key={ak}, signed-date={dt}, signature={sig}'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))
    except Exception as e:
        print('쿠팡 호출을 건너뛰었어요:', path, e)
        return None


def cp_post(path, body):
    global CP_CALLS
    if FIXTURE:
        return None
    ak, sk = os.environ.get('COUPANG_ACCESS_KEY'), os.environ.get('COUPANG_SECRET_KEY')
    if not (ak and sk) or CP_CALLS >= CP_MAX:
        return None
    CP_CALLS += 1
    full = '/v2/providers/affiliate_open_api/apis/openapi/v1' + path
    dt = datetime.datetime.now(datetime.timezone.utc).strftime('%y%m%dT%H%M%SZ')
    sig = hmac.new(sk.encode(), (dt + 'POST' + full).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request('https://api-gateway.coupang.com' + full, data=json.dumps(body).encode(), method='POST',
                                 headers={'Authorization': f'CEA algorithm=HmacSHA256, access-key={ak}, signed-date={dt}, signature={sig}',
                                          'Content-Type': 'application/json;charset=UTF-8'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))
    except Exception as e:
        print('쿠팡 호출을 건너뛰었어요:', path, e)
        return None


def orig_url(row):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(row.get('l', '')).query)
    u = 'https://www.coupang.com/vp/products/' + row['id']
    if q.get('itemId') and q.get('vendorItemId'):
        u += f"?itemId={q['itemId'][0]}&vendorItemId={q['vendorItemId'][0]}"
    return u


def cp_list(res):
    d = (res or {}).get('data')
    if isinstance(d, dict):
        d = d.get('productData') or []
    return d or []


def cp_row(it, c=None):
    name = clean(it.get('productName'))
    p = int(it.get('productPrice') or 0)
    row = {'id': str(it.get('productId') or ''), 'n': name[:90], 'p': p, 'l': it.get('productUrl', ''), 'i': it.get('productImage', ''),
           'r': bool(it.get('isRocket')), 'm': '쿠팡' + (' 로켓배송' if it.get('isRocket') else ''), 'a': None, 'up': None}
    if c and c.get('unit') not in (None, 'none'):
        a = parse_amount(name, c['unit'])
        if a and p:
            row['a'] = a; row['up'] = round(p / a * c['per'], 1)
    return row


def med(vals):
    return statistics.median(vals) if vals else None

# ---------------------------------------------------------------- 기록
hist = {'items': {}, 'cat': {}, 'hot': {}, 'last': {}, 'gold': {}, 'best': {}, 'ptr': 0}
if HIST_IN and os.path.exists(HIST_IN):
    try:
        hist.update(json.load(open(HIST_IN, encoding='utf-8')))
    except Exception as e:
        print('지난 기록을 못 읽었어요, 새로 시작해요:', e)
cut = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=KEEP_DAYS)).isoformat()
NOWT = NOW.strftime('%H:%M')


def past(d):
    return sorted((k, v) for k, v in d.items() if cut <= k < TODAY)



def clean_series(d):
    """품목 가격 기록에서 튀는 날을 빼요: 가운데 값의 2배 넘거나 절반 아래인 날.
    기준은 최근 15번의 가운데 값. 그렇게 빼면 40% 넘게 빠지는 품목(기록이 두 갈래로 섞인 품목)은 가장 최근 값을 기준으로 봐요."""
    vs = [v for v in d.values() if v]
    if len(vs) < 3:
        return dict(d)
    ref = med([d[k] for k in sorted(d) if d[k]][-15:])   # 최근 15번 기준 (값이 실제로 바뀐 품목은 차츰 새 값이 기준이 돼요)
    keep = {k: v for k, v in d.items() if v and ref / 2 <= v <= ref * 2}
    if len(keep) < len(vs) * 0.6:
        ref = d[max(d)]
        keep = {k: v for k, v in d.items() if v and ref / 2 <= v <= ref * 2}
    return keep


def day_unit(rows):
    """그날 단위 가격: 그날 상품들 가운데 값의 절반~2배 안에서 가장 싼 값 (묶음 수를 잘못 읽은 상품 1~2개에 끌려가지 않게)"""
    ups = [r['up'] for r in rows if r.get('up')]
    m = med(ups)
    ok = [u for u in ups if m / 2 <= u <= m * 2] if m else []
    return min(ok) if ok else None


REJ = {}


def put_cat(slug, v):
    """품목 값 기록. 최근 기록(5번 이상)의 가운데 값과 비교해 2배 넘거나 절반 아래면 그날은 기록하지 않아요.
    같은 쪽으로 3번 연달아 벗어나면(값이 실제로 바뀐 것) 그때부터 받아들여요."""
    if not v:
        return
    d = hist['cat'].setdefault(slug, {})
    prev = [x for k, x in sorted(d.items()) if x and k < TODAY][-30:]
    m = med(prev) if len(prev) >= 5 else None
    if m and not (m / 2 <= v <= m * 2):
        r = hist.setdefault('cat_rej', {}).setdefault(slug, [])
        r[:] = [x for x in r if x[0] != TODAY][-5:] + [[TODAY, v]]
        last3 = r[-3:]
        if not (len(last3) == 3 and all(max(a[1], b[1]) <= min(a[1], b[1]) * 1.5 for a, b in zip(last3, last3[1:]))):
            REJ[slug] = (round(v, 1), round(m, 1))
            return
        for k_, v_ in last3[:-1]:   # 값이 바뀐 것으로 보고 앞의 이틀도 기록에 넣어요
            d[k_] = v_
    hist.get('cat_rej', {}).pop(slug, None)
    d[TODAY] = v


def remember(row, slug):
    h = hist['items'].setdefault(row['id'], {'c': slug, 'p': {}})
    h['n'] = row['n'][:60]
    pp = past(h['p'])
    if pp:
        y = pp[-1][1]; row['y'] = y
        if row['p'] >= y * 1.05: row['ch'] = 'up'
        elif row['p'] <= y * 0.95: row['ch'] = 'down'
    seq = [v for _, v in pp[-14:]] + [row['p']]
    # 한 상품 번호 안에 묶음 수가 다른 옵션이 섞이면 값이 크게 오르내린다 → 같은 값대끼리만 비교
    jumps = sum(1 for a, b in zip(seq, seq[1:]) if a and abs(b / a - 1) > 0.35)
    t0 = h['p'].get(TODAY)   # 같은 날 다른 경로에서 크게 다른 값이 잡히면 옵션이 다른 것
    if jumps >= 2 or (t0 and abs(row['p'] / t0 - 1) > 0.35):
        row['mix'] = True
        same = [v for v in seq if abs(v / row['p'] - 1) <= 0.2]
        own = med(same[:-1]) if len(same) >= 4 else None
        lo_pool = same
    else:
        own = med([v for _, v in pp[-14:]]) if len(pp) >= 3 else None
        lo_pool = [v for _, v in pp] + [row['p']]
    if own:
        row['usual'] = round(own); row['drop'] = round((1 - row['p'] / own) * 100)
        # 분야 베스트 목록은 옵션 이름 없이 상품 번호만 같아서, 처음 보는 큰 폭 하락은 다른 옵션일 때가 많다
        if slug == '_best' and row['drop'] >= 45 and not any(abs(v / row['p'] - 1) <= 0.2 for v in seq[:-1]):
            row['mix'] = True; row.pop('usual', None); row['drop'] = 0
    row['days'] = len(pp) + 1
    row['lo'] = min(lo_pool)
    h['p'][TODAY] = row['p']
    return row

# ---------------------------------------------------------------- 1) 골드박스 (하루 첫 실행 때만)
if hist['gold'].get('d') != TODAY:
    g = [remember(cp_row(it), '_gold') for it in cp_list(cp_get('/products/goldbox', {}))]
    if g:
        hist['gold'] = {'d': TODAY, 't': NOWT, 'items': g}
        print('골드박스', len(g), '개')

# ---------------------------------------------------------------- 2) 카테고리 베스트 (카테고리마다 하루 한 번, 호출 수를 나눠 여러 실행에 걸쳐)
# 앞 4개는 예전부터 쓰던 것(첫 화면·카톡방용). 나머지는 '카테고리별 상품' 페이지용으로 넓혀요.
BEST = {'1012': '식품', '1014': '생활용품', '1013': '주방용품', '1011': '출산·유아',
        '1024': '건강식품', '1010': '뷰티', '1016': '가전·디지털', '1015': '홈인테리어',
        '1029': '반려동물', '1017': '스포츠·레저', '1018': '자동차용품', '1020': '완구·취미',
        '1021': '문구·오피스', '1002': '남성패션', '1001': '여성패션', '1030': '유아동패션', '1019': '도서·음반'}
hist['best'].setdefault('cats', {})
# 오래 안 받은 카테고리부터 (한 번도 안 받은 것 맨 앞) — 매 실행 앞쪽 6개만 도는 문제를 막아요
_order = sorted(BEST.items(), key=lambda kv: (hist['best']['cats'].get(kv[0]) or {}).get('d') or '')
for cid, cname in _order:
    if CP_CALLS >= CP_MAX - 3:
        break
    old_b = hist['best']['cats'].get(cid) or {}
    if old_b.get('d') == TODAY:
        continue
    lst = cp_list(cp_get(f'/products/bestcategories/{cid}', {'limit': 100}))
    if not lst:
        lst = cp_list(cp_get(f'/products/bestcategories/{cid}', {'limit': 50}))
    if lst:
        hist['best']['cats'][cid] = {'name': cname, 'd': TODAY, 't': NOWT, 'items': [remember(cp_row(it), '_best') for it in lst]}
        print('카테고리 베스트', cname, len(lst), '개')
hist['best']['d'] = TODAY; hist['best']['t'] = NOWT

# ---------------------------------------------------------------- 3) 품목 검색 (남은 호출 수만큼 돌아가며)
def _menu_reserve():  # 오늘 아직 못 받은 메뉴 재료가 있으면 메뉴용으로 5번 남겨 둬요
    try:
        mn = json.load(open(os.path.join(ROOT, 'data', 'menus', 'menus.json'), encoding='utf-8'))['menus']
    except Exception:
        return 0
    kws = {i['k'] for m in mn for i in m['ing'] if i.get('k')} | {m['kit'] for m in mn if m.get('kit')}
    left = sum(1 for k in kws if (hist.get('menu') or {}).get(k, {}).get('d') != TODAY)
    return min(5, left)
MRES = _menu_reserve()
n = len(CAT); ptr = hist.get('ptr', 0) % n; done = 0
while CP_CALLS < CP_MAX - 2 - MRES and done < n:
    c = CAT[(ptr + done) % n]
    if hist['last'].get(c['slug'], {}).get('d') == TODAY:
        done += 1; continue
    res = cp_get('/products/search', {'keyword': c['q'][0], 'limit': 10})
    done += 1
    if res is None:
        break
    rows = [cp_row(it, c) for it in cp_list(res)]
    rows = [r for r in rows if r['id'] and r['p'] >= 500 and match(c, r['n'] + ' ')]
    ups = [r['up'] for r in rows if r['up']]; mu = med(ups)
    for r in rows:
        if r['up'] and mu and not (mu / 4 <= r['up'] <= mu * 4):
            r['up'] = None
    rows = [remember(r, c['slug']) for r in rows]
    hist['last'][c['slug']] = {'d': TODAY, 't': NOWT, 'items': rows}
    if len(ups) >= 3:   # 단위 가격을 계산한 상품이 3개 이상일 때만 그날 값으로 기록 (1~2개면 튐)
        put_cat(c['slug'], day_unit(rows))
    print(f"{c['slug']}: {len(rows)}개")
hist['ptr'] = (ptr + done) % n

# ---------------------------------------------------------------- 3-0b) 분야별 품목 (catalog_more.json, 실행당 최대 8번, 품목마다 하루 한 번) → hist['last2']
LAST2 = hist.setdefault('last2', {})
for k_ in [k_ for k_ in LAST2 if k_ not in {c['slug'] for c in CAT2}]:
    del LAST2[k_]
n2 = len(CAT2); ptr2 = hist.get('ptr2', 0) % n2 if n2 else 0; done2 = 0; calls2 = 0
# 먼저 볼 품목(pri: 검색이 많은데 가이드가 준비 중) 중 오늘 아직 안 본 것부터, 그다음 돌아가며
_pri = [c for c in CAT2 if c.get('pri') and LAST2.get(c['slug'], {}).get('d') != TODAY]
while CAT2 and calls2 < CAT2_PER_RUN and CP_CALLS < CP_MAX - 2 - MRES and (done2 < n2 or _pri):
    if _pri:
        c = _pri.pop(0)
    else:
        c = CAT2[(ptr2 + done2) % n2]
        done2 += 1
    if LAST2.get(c['slug'], {}).get('d') == TODAY:
        continue
    res = cp_get('/products/search', {'keyword': c['q'][0], 'limit': 10})
    calls2 += 1
    if res is None:
        break
    rows = [cp_row(it, c) for it in cp_list(res)]
    rows = [r for r in rows if r['id'] and r['l'] and match2(c, r)]
    ups = [r['up'] for r in rows if r['up']]; mu = med(ups)
    for r in rows:
        if r['up'] and mu and not (mu / 4 <= r['up'] <= mu * 4):
            r['up'] = None
    rows = [remember(r, c['slug']) for r in rows]
    LAST2[c['slug']] = {'d': TODAY, 't': NOWT, 'items': rows}
    if len(ups) >= 3:
        put_cat(c['slug'], day_unit(rows))
    elif c.get('unit') in (None, 'none') and len(rows) >= 3:   # 단위가 없는 품목은 그날 가운데 가격을 기록
        put_cat(c['slug'], med([r['p'] for r in rows]))
    print(f"[분야] {c['slug']}: {len(rows)}개")
hist['ptr2'] = (ptr2 + done2) % n2 if n2 else 0
# 분야별 품목 중 단위가 없는 품목: 그날 품목 값이 빠진 날은 상품별 기록(hist['items'])의 그날 가운데 가격으로 채워요 (상품 3개 이상일 때만)
_byc = {}
for _pid, _h in hist['items'].items():
    _byc.setdefault(_h.get('c'), []).append(_h['p'])
for c in CAT2:
    if c.get('unit') not in (None, 'none'):
        continue
    _cd = hist['cat'].setdefault(c['slug'], {})
    _days = {}
    for _pp in _byc.get(c['slug'], []):
        for _d, _v in _pp.items():
            if _v: _days.setdefault(_d, []).append(_v)
    for _d, _vs in _days.items():
        if _d not in _cd and _d >= cut and len(_vs) >= 3:
            _cd[_d] = med(_vs)
    if not _cd:
        del hist['cat'][c['slug']]

# ---------------------------------------------------------------- 3-1) 사이트 쿠팡 검색 링크를 파트너스 링크로 (build.py가 API를 부르지 않게 여기서 미리)
CPL = hist.setdefault('cpl', {})
try:
    WANT_URLS = json.load(open(os.path.join(ROOT, 'data', 'deals', 'cp_wanted.json'), encoding='utf-8'))
except Exception:
    WANT_URLS = []
WANT_URLS = list(WANT_URLS) + ['https://www.coupang.com/np/goldbox']   # '오늘 쿠폰·할인' 페이지의 쿠팡 골드박스 공식 페이지 (제휴 링크로)
miss = [u for u in WANT_URLS if u not in CPL]
for i in range(0, len(miss), 20):
    if CP_CALLS >= CP_MAX - 3:
        break
    res = cp_post('/deeplink', {'coupangUrls': miss[i:i + 20]})
    if not res:
        break
    for d in res.get('data') or []:
        if d.get('originalUrl') and d.get('shortenUrl'):
            CPL[d['originalUrl']] = d['shortenUrl']
if miss:
    print(f'검색 링크 변환: {len(miss)}개 중 {sum(1 for u in miss if u in CPL)}개')

# ---------------------------------------------------------------- 3-1b) 점심·저녁 메뉴 재료 (검색어마다 하루 한 번, 실행당 최대 5번) → hist['menu']
try:
    _MN = json.load(open(os.path.join(ROOT, 'data', 'menus', 'menus.json'), encoding='utf-8'))['menus']
except Exception:
    _MN = []
MKW = list(dict.fromkeys([i['k'] for m in _MN for i in m['ing'] if i.get('k')] + [m['kit'] for m in _MN if m.get('kit')]))
# '이 메뉴 관련 상품'(밀키트·완제품) 검색어: 메뉴 이름 그대로, 7일에 한 번만
PKW = [k for k in dict.fromkeys(re.sub(r'\s*\+.*$', '', m['n']) for m in _MN) if k not in MKW]
_WEEK = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=7)).isoformat()
MENU = hist.setdefault('menu', {})
for k in list(MENU):
    if k not in MKW and k not in PKW:
        del MENU[k]
todo = sorted([k for k in MKW if MENU.get(k, {}).get('d') != TODAY] + [k for k in PKW if MENU.get(k, {}).get('d', '') <= _WEEK], key=lambda k: MENU.get(k, {}).get('d', ''))  # 한 번도 안 받은 것·오래된 것부터
mcalls = 0
for kw in todo:
    if mcalls >= 5 or CP_CALLS >= CP_MAX - 2:
        break
    res = cp_get('/products/search', {'keyword': kw, 'limit': 10})
    mcalls += 1
    if res is None:
        break
    rows = []
    for it in cp_list(res):
        r = cp_row(it)
        if r['id'] and r['p'] > 0 and r['l'] and r['n']:
            rows.append({'id': r['id'], 'n': r['n'], 'p': r['p'], 'l': r['l'], 'i': r['i'], 'r': r['r']})
    if rows:
        MENU[kw] = {'d': TODAY, 'items': rows[:5]}
if MKW:
    print(f"메뉴 재료: 검색 {mcalls}번, 오늘 받은 것 {sum(1 for k in MKW if MENU.get(k, {}).get('d') == TODAY)}/{len(MKW)}")

# ---------------------------------------------------------------- 3-1c) 혼자 고치기 물건 + 관련 상품 (검색어마다 7일에 한 번, 실행당 최대 5번) → hist['fix']
try:
    _FX = json.load(open(os.path.join(ROOT, 'data', 'fix.json'), encoding='utf-8'))['pages']
except Exception:
    _FX = []
try:  # 업체 안내·고치기 페이지의 '관련 상품' 검색어도 같이 (사진·가격 붙이려고)
    _PR = {k: v for k, v in json.load(open(os.path.join(ROOT, 'data', 'products.json'), encoding='utf-8')).items() if not k.startswith('_')}
except Exception:
    _PR = {}
FKW = list(dict.fromkeys([p['kw'] for F in _FX for p in F.get('picks', []) if p.get('kw')] + [kw for g in _PR.values() for _, items in g for _, kw in items]))
FIXH = hist.setdefault('fix', {})
for k in list(FIXH):
    if k not in FKW:
        del FIXH[k]
_week_ago = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=7)).isoformat()
ftodo = [k for k in FKW if (FIXH.get(k) or {}).get('d', '') <= _week_ago]
fcalls = 0
for kw in ftodo:
    if fcalls >= 5 or CP_CALLS >= CP_MAX - 2:
        break
    res = cp_get('/products/search', {'keyword': kw, 'limit': 10})
    fcalls += 1
    if res is None:
        break
    rows = []
    for it in cp_list(res):
        r = cp_row(it)
        if r['id'] and r['l'] and r['n'] and r['i']:
            rows.append({'id': r['id'], 'n': r['n'], 'p': r['p'], 'l': r['l'], 'i': r['i'], 'r': r['r']})
    FIXH[kw] = {'d': TODAY, 'items': rows[:5]}
if FKW:
    print(f"혼자 고치기 물건: 검색 {fcalls}번, 받아 둔 것 {sum(1 for k in FKW if (FIXH.get(k) or {}).get('items'))}/{len(FKW)}")

# ---------------------------------------------------------------- 3-2) 새 상품 찾기 (남은 호출로 검색어를 돌아가며) → hist['pool']
try:
    DISC = json.load(open(os.path.join(ROOT, 'data', 'deals', 'discover.json'), encoding='utf-8'))['kw']
except Exception:
    DISC = []
pool = hist.setdefault('pool', {})
try:  # 검색량 확인된 품목은 7일에 한 번씩 꼭 다시 검색 (추천 페이지용)
    DEM = json.load(open(os.path.join(ROOT, 'data', 'deals', 'demand.json'), encoding='utf-8'))['kw']
except Exception:
    DEM = []
DSEEN = hist.setdefault('dseen', {})
_wk = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=7)).isoformat()
dtodo = [kw for kw in DEM if DSEEN.get(kw, '') <= _wk]
dgot = 0
for kw in dtodo:
    if CP_CALLS >= CP_MAX - 4:
        break
    res = cp_get('/products/search', {'keyword': kw, 'limit': 10})
    if res is None:
        break
    DSEEN[kw] = TODAY
    for it in cp_list(res):
        r = cp_row(it)
        if not (r['id'] and r['p'] >= 500 and r['l'] and r['n']):
            continue
        e = pool.get(r['id']) or {'f': TODAY, 'k': kw}
        e.update(n=r['n'], p=r['p'], l=r['l'], i=r['i'], r=r['r'], s=TODAY, dk=kw)
        pool[r['id']] = e
        remember(r, '_kw')
        dgot += 1
if DEM:
    print(f'검색량 품목: 남은 {len(dtodo)}개 중 이번에 상품 {dgot}개, 7일 안에 검색한 품목 {sum(1 for k in DEM if DSEEN.get(k, "") > _wk)}/{len(DEM)}')
if DISC:
    dptr = hist.get('dptr', 0) % len(DISC); k = 0; got = 0; new = 0
    while CP_CALLS < CP_MAX - 2 and k < len(DISC):
        kw = DISC[(dptr + k) % len(DISC)]; k += 1
        res = cp_get('/products/search', {'keyword': kw, 'limit': 10})
        if res is None:
            break
        for it in cp_list(res):
            r = cp_row(it)
            if not (r['id'] and r['p'] >= 500 and r['l'] and r['n']):
                continue
            if r['id'] not in pool:
                new += 1
            e = pool.get(r['id']) or {'f': TODAY, 'k': kw}
            e.update(n=r['n'], p=r['p'], l=r['l'], i=r['i'], r=r['r'], s=TODAY)
            pool[r['id']] = e
            remember(r, '_kw')
            got += 1
    hist['dptr'] = (dptr + k) % len(DISC)
    print(f'새 상품 찾기: 검색어 {k}개, 상품 {got}개 (새로 {new}개), 모아둔 상품 {len(pool)}개')
# 카테고리 베스트 상품도 모아두기
for cid_, B_ in hist['best'].get('cats', {}).items():
    for r in B_.get('items', []):
        if r.get('id') and r.get('l') and r.get('n'):
            e = pool.get(r['id']) or {'f': TODAY, 'k': B_.get('name', '')}
            e.update(n=r['n'], p=r['p'], l=r['l'], i=r.get('i', ''), r=r.get('r', False), s=max(e.get('s', ''), B_.get('d', TODAY)))
            pool[r['id']] = e

# ---------------------------------------------------------------- 결과 정리
out = {'date': TODAY, 'time': NOWT, 'cats': {}, 'hub': [], 'total': 0, 'gold': hist['gold'], 'best': hist['best']}
yday = past(hist.get('hot', {}))
yday_hot = set(yday[-1][1]) if yday else set()
today_hot = []
for c in CAT:
    slug = c['slug']; L = hist['last'].get(slug)
    if not L:
        out['cats'][slug] = {'n': 0, 'items': [], 'hot': [], 'gone': [], 'series': []}
        continue
    rows = L['items']
    cs = past(clean_series({k: v for k, v in hist['cat'].get(slug, {}).items() if v}))
    _m = med([v for _, v in cs])
    if _m:   # 예전에 적게 잡혀 튄 날은 빼고 본다
        cs = [(k, v) for k, v in cs if _m / 1.8 <= v <= _m * 1.8]
    typical = med([v for _, v in cs[-30:]]) if len(cs) >= 3 else None
    ranked = sorted((r for r in rows if r.get('up')), key=lambda r: r['up'])
    cheap3 = {r['id'] for r in ranked[:3]}
    hot = []
    for r in rows:
        r.pop('hot', None)
        why = None; score = 0
        if (r.get('drop') or 0) >= 15:
            why = f"평소보다 {r['drop']}% 저렴해요"; score = r['drop']
        elif typical and r.get('up') and r['id'] in cheap3 and r['up'] <= typical * 0.9:
            score = round((1 - r['up'] / typical) * 100); why = f"{c['per_label']} 평소보다 {score}% 저렴해요"
        if why:
            r['hot'] = why; hot.append((score, r))
    hot.sort(key=lambda x: -x[0])
    for score, r in hot[:4]:
        today_hot.append(r['id'])
        out['hub'].append({'c': slug, 'cn': c['name'], 'pl': c['per_label'], 's': score, **{k: r.get(k) for k in ('id', 'n', 'p', 'up', 'l', 'i', 'm', 'hot', 'usual')}})
    gone = []
    ids = {r['id'] for r in rows}
    for pid in yday_hot:
        h = hist['items'].get(pid)
        if h and h.get('c') == slug and pid not in ids and L['d'] == TODAY:
            pp = past(h['p']); gone.append({'id': pid, 'n': h.get('n', ''), 'p': pp[-1][1] if pp else None})
    day_min = day_unit(rows)
    out['cats'][slug] = {'d': L['d'], 't': L['t'], 'n': len(rows), 'nu': len(ranked), 'min': day_min, 'typical': round(typical, 1) if typical else None,
                         'series': [[k, v] for k, v in cs[-29:]] + ([[L['d'], day_min]] if day_min and L['d'] == TODAY and len(ranked) >= 3 else []),
                         'items': ranked + [r for r in rows if not r.get('up')], 'hot': [r['id'] for _, r in hot], 'gone': gone[:10]}
    out['total'] += len(rows)
out['cats2'] = {}
for c in CAT2:
    L = LAST2.get(c['slug'])
    if not L:
        continue
    cs = past(clean_series({k: v for k, v in hist['cat'].get(c['slug'], {}).items() if v}))
    rows = L['items']
    ranked = sorted((r for r in rows if r.get('up')), key=lambda r: r['up'])
    none_u = c.get('unit') in (None, 'none')
    day_v = (med([r['p'] for r in rows]) if len(rows) >= 3 else None) if none_u else day_unit(rows)
    out['cats2'][c['slug']] = {'d': L['d'], 't': L['t'], 'n': len(rows), 'nu': len(ranked), 'min': day_v, 'f': c.get('group'),
                               'series': [[k, v] for k, v in cs[-29:]] + ([[L['d'], day_v]] if day_v and L['d'] == TODAY and (none_u or len(ranked) >= 3) else []),
                               'items': ranked + [r for r in rows if not r.get('up')] if not none_u else sorted(rows, key=lambda r: r['p'])}
out['total'] += len(hist['gold'].get('items', [])) + sum(len(v['items']) for v in hist['best'].get('cats', {}).values())
hist['hot'][TODAY] = sorted(set(hist['hot'].get(TODAY, []) + today_hot))
out['hub'].sort(key=lambda x: -x['s'])

# 카톡·첫 화면에 쓰는 상품은 짧은 쿠팡 링크로 (link.coupang.com/a/…)
SH = hist.setdefault('short', {})
want = [x for x in out['hub']] + hist['gold'].get('items', [])[:14] + [x for k_, B in hist['best'].get('cats', {}).items() if k_ in ('1012', '1014', '1013', '1011') for x in B['items'][:6]]
need = []
for x in want:
    if x.get('id') and x['id'] not in SH and x['id'] not in [y['id'] for y in need]:
        need.append(x)
for i in range(0, min(len(need), 40), 20):
    chunk = need[i:i + 20]
    res = cp_post('/deeplink', {'coupangUrls': [orig_url(x) for x in chunk]})
    if not res:
        break
    by = {d.get('originalUrl'): d.get('shortenUrl') for d in (res.get('data') or []) if d.get('shortenUrl')}
    for x in chunk:
        if by.get(orig_url(x)):
            SH[x['id']] = by[orig_url(x)]
def use_short(rows):
    for x in rows:
        if x.get('id') in SH:
            x['l'] = SH[x['id']]
use_short(out['hub']); use_short(hist['gold'].get('items', []))
for B in hist['best'].get('cats', {}).values():
    use_short(B['items'])
for c_ in list(out['cats'].values()) + list(out.get('cats2', {}).values()):
    use_short(c_.get('items', []))
live_ids = set(hist['items'])
hist['short'] = {k: v for k, v in SH.items() if k in live_ids}

# 오래된 기록 정리
for pid in list(hist['items']):
    h = hist['items'][pid]
    h['p'] = {k: v for k, v in h['p'].items() if k >= cut}
    _dcut = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=DAILY_DAYS)).isoformat()
    if any(k < _dcut for k in h['p']):   # 오래된 기록은 한 주에 1점(그 주 마지막 날)만
        _wk = {}
        for k in sorted(h['p']):
            if k < _dcut:
                _wk[datetime.date.fromisoformat(k).isocalendar()[:2]] = k
        _keep = set(_wk.values())
        h['p'] = {k: v for k, v in h['p'].items() if k >= _dcut or k in _keep}
    if not h['p'] or max(h['p']) < (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=30)).isoformat():
        del hist['items'][pid]
_nbad = 0
for s_ in hist['cat']:
    _c0 = {k: v for k, v in hist['cat'][s_].items() if k >= cut}
    hist['cat'][s_] = clean_series(_c0); _nbad += len(_c0) - len(hist['cat'][s_])
print('품목 가격 기록 점검: 튀는 날', _nbad, '개 뺌 · 오늘 기록 안 한 품목', REJ or '없음')
hist['hot'] = {k: v for k, v in hist['hot'].items() if k >= cut}

# 모아둔 상품: 120일 동안 안 보이면 빼고, 사이트에는 최근 본 순서로 넘겨요
pcut = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=120)).isoformat()
for pid in [p for p, e in pool.items() if e.get('s', '') < pcut]:
    del pool[pid]
out['pool'] = [dict(id=pid, **{k: e.get(k) for k in ('n', 'p', 'l', 'i', 'r', 'k', 'f', 's', 'dk')}) for pid, e in sorted(pool.items(), key=lambda kv: kv[1].get('s', ''), reverse=True)]
os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'deals.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(hist, open(os.path.join(OUT, 'hist.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'완료: 상품 {out["total"]}개, 오늘 핫딜 {len(out["hub"])}개, 쿠팡 호출 {CP_CALLS}번')
