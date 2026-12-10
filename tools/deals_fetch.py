"""내시간에 생필품 핫딜 — 하루 1번 가격 모으기

GitHub Actions(.github/workflows/deals.yml)가 매일 새벽에 돌려요.
1) 네이버 쇼핑 검색 API로 품목마다 상품을 모아요 (검색어 1개당 100개).
2) 상품 이름에서 용량·개수를 읽어 '1L당·1봉당' 같은 단위 가격을 계산해요.
3) 지난 기록(hist.json)과 비교해 '평소보다 싸요·올랐어요·목록에서 사라짐'을 표시해요.
4) 쿠팡 파트너스 검색 API로 핫딜 품목의 쿠팡 상품·수수료 링크를 가져와요 (호출 수 제한이 작아서 하루 몇 품목씩 돌아가며).
결과: OUT/deals.json(사이트가 읽는 요약), OUT/hist.json(가격 기록)

환경변수: NAVER_CLIENT_ID, NAVER_CLIENT_SECRET, COUPANG_ACCESS_KEY, COUPANG_SECRET_KEY, COUPANG_MAX_CALLS(기본 10)
사용: python3 tools/deals_fetch.py OUT_DIR [--hist 기존 hist.json] [--fixture 테스트 폴더]
"""
import datetime, hashlib, hmac, html, json, os, re, statistics, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.date().isoformat()
KEEP_DAYS = 60

args = sys.argv[1:]
OUT = args[0] if args and not args[0].startswith('--') else 'deals-out'
def opt(name):
    return args[args.index(name) + 1] if name in args else None
HIST_IN, FIXTURE = opt('--hist'), opt('--fixture')
if opt('--today'):  # 테스트용 날짜 바꾸기
    TODAY = opt('--today')

CAT = json.load(open(os.path.join(ROOT, 'data', 'deals', 'catalog.json'), encoding='utf-8'))['items']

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
        return c if c and c > 0 else None
    if unit == 'sheet':
        ss = [int(n) for n, u in RE_CNT.findall(t) if u in ('매', '매입') and 5 <= int(n) <= 3000]
        if not ss:
            return None
        rest = RE_CNT.sub(lambda m: '' if m.group(2) in ('매', '매입') else m.group(0), t)
        c = counts(rest)
        return max(ss) * c if c else None
    if unit == 'roll':
        rs = [int(n) for n, u in RE_CNT.findall(t) if u == '롤' and 1 <= int(n) <= 200]
        if not rs:
            return None
        ms = [int(n) for n in RE_MUL.findall(t) if 0 < int(n) <= 20 and int(n) not in rs]
        tot = max(rs)
        for m in ms:
            tot *= m
        return tot
    return None


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).strip()


def match(c, name):
    if c.get('need') and not any(w.strip() in name for w in c['need']):
        return False
    return not any(w in name for w in c.get('ban', []))

# ---------------------------------------------------------------- 네이버
def naver(q):
    if FIXTURE:
        fp = os.path.join(FIXTURE, 'nv_' + re.sub(r'\W', '_', q) + '.json')
        return json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else {'items': []}
    cid, sec = os.environ.get('NAVER_CLIENT_ID'), os.environ.get('NAVER_CLIENT_SECRET')
    if not (cid and sec):
        global NV_WARNED
        if not globals().get('NV_WARNED'):
            print('NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 가 없어서 네이버는 건너뛰어요 (깃허브 저장소 Secrets 에 넣어 주세요).')
            NV_WARNED = True
        return {'items': []}
    u = 'https://openapi.naver.com/v1/search/shop.json?' + urllib.parse.urlencode({'query': q, 'display': 100, 'sort': 'sim', 'exclude': 'used:rental:cbshop'})
    req = urllib.request.Request(u, headers={'X-Naver-Client-Id': cid, 'X-Naver-Client-Secret': sec})
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(req, timeout=20))
        except Exception as e:
            print('네이버 다시 시도', q, e); time.sleep(2 + i * 3)
    return {'items': []}

# ---------------------------------------------------------------- 쿠팡
CP_CALLS = 0
def coupang(q):
    global CP_CALLS
    if FIXTURE:
        fp = os.path.join(FIXTURE, 'cp_' + re.sub(r'\W', '_', q) + '.json')
        return json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else None
    ak, sk = os.environ.get('COUPANG_ACCESS_KEY'), os.environ.get('COUPANG_SECRET_KEY')
    if not (ak and sk) or CP_CALLS >= int(os.environ.get('COUPANG_MAX_CALLS') or 10):
        return None
    CP_CALLS += 1
    path = '/v2/providers/affiliate_open_api/apis/openapi/v1/products/search'
    qs = urllib.parse.urlencode({'keyword': q, 'limit': 10})
    dt = datetime.datetime.now(datetime.timezone.utc).strftime('%y%m%dT%H%M%SZ')
    sig = hmac.new(sk.encode(), (dt + 'GET' + path + qs).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request('https://api-gateway.coupang.com' + path + '?' + qs,
                                 headers={'Authorization': f'CEA algorithm=HmacSHA256, access-key={ak}, signed-date={dt}, signature={sig}'})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))
    except Exception as e:
        print('쿠팡 검색을 건너뛰었어요:', q, e)
        return None

# ---------------------------------------------------------------- 기록
hist = {'items': {}, 'cat': {}, 'hot': {}, 'cp': {}}
if HIST_IN and os.path.exists(HIST_IN):
    try:
        hist.update(json.load(open(HIST_IN, encoding='utf-8')))
    except Exception as e:
        print('지난 기록을 못 읽었어요, 새로 시작해요:', e)
cut = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=KEEP_DAYS)).isoformat()


def past(d):
    return sorted((k, v) for k, v in d.items() if cut <= k < TODAY)


def med(vals):
    return statistics.median(vals) if vals else None


out = {'date': TODAY, 'time': NOW.strftime('%H:%M'), 'cats': {}, 'hub': [], 'total': 0}
yday_hot = set()
hd = past(hist.get('hot', {}))
if hd:
    yday_hot = set(hd[-1][1])
today_hot = []
seen_all = set()

for c in CAT:
    slug, per = c['slug'], c['per']
    rows = {}
    for q in c['q']:
        for it in naver(q).get('items', []):
            pid = str(it.get('productId') or '')
            name = clean(it.get('title'))
            if not pid or pid in rows or str(it.get('productType')) not in ('1', '2', '3') or not match(c, name + ' '):
                continue
            try:
                p = int(it.get('lprice') or 0)
            except ValueError:
                continue
            if p < 500:
                continue
            amt = parse_amount(name, c['unit'])
            rows[pid] = {'id': pid, 'n': name[:90], 'p': p, 'm': clean(it.get('mallName'))[:20], 'l': it.get('link', ''),
                         'i': it.get('image', ''), 'b': clean(it.get('brand') or it.get('maker'))[:20], 'a': amt,
                         'up': round(p / amt * per, 1) if amt else None}
        time.sleep(0.15)
    ups = [r['up'] for r in rows.values() if r['up']]
    mu = med(ups)
    for r in rows.values():  # 이름을 잘못 읽은 것(중간값의 4배 넘게 차이)은 단위 가격을 버려요
        if r['up'] and mu and not (mu / 4 <= r['up'] <= mu * 4):
            r['up'] = None; r['a'] = None
    # 상품별 기록·변화
    for pid, r in rows.items():
        h = hist['items'].setdefault(pid, {'c': slug, 'p': {}})
        pp = past(h['p'])
        if pp:
            y = pp[-1][1]
            r['y'] = y
            if r['p'] >= y * 1.05: r['ch'] = 'up'
            elif r['p'] <= y * 0.95: r['ch'] = 'down'
        own = med([v for k, v in pp[-14:]]) if len(pp) >= 3 else None
        if own:
            r['usual'] = round(own)
            r['drop'] = round((1 - r['p'] / own) * 100)
        r['days'] = len(pp) + 1
        r['lo'] = min([v for _, v in pp] + [r['p']])
        r['sp'] = [v for _, v in pp[-29:]] + [r['p']]
        h['p'][TODAY] = r['p']
        seen_all.add(pid)
    day_min = min(ups) if ups else None
    cs = past(hist['cat'].setdefault(slug, {}))
    typical = med([v for _, v in cs[-30:]]) if len(cs) >= 3 else None
    if day_min:
        hist['cat'][slug][TODAY] = day_min
    ranked = sorted((r for r in rows.values() if r['up']), key=lambda r: r['up'])
    cheap5 = {r['id'] for r in ranked[:5]}
    hot = []
    for r in rows.values():
        why = None
        if r.get('drop', 0) >= 15:
            why = f"평소보다 {r['drop']}% 싸요"
        elif typical and r['up'] and r['id'] in cheap5 and r['up'] <= typical * 0.9:
            why = f"{c['per_label']} 평소보다 {round((1 - r['up'] / typical) * 100)}% 싸요"
        if why:
            r['hot'] = why
            score = max(r.get('drop', 0), round((1 - r['up'] / typical) * 100) if typical and r['up'] else 0)
            hot.append((score, r))
    hot.sort(key=lambda x: -x[0])
    for score, r in hot[:5]:
        today_hot.append(r['id'])
        out['hub'].append({'c': slug, 'cn': c['name'], 'pl': c['per_label'], 's': score, **{k: r.get(k) for k in ('id', 'n', 'p', 'up', 'l', 'i', 'm', 'hot', 'usual')}})
    # 어제 핫딜이었는데 오늘 목록에 없는 상품
    gone = []
    for pid in yday_hot:
        h = hist['items'].get(pid)
        if h and h.get('c') == slug and pid not in rows:
            pp = past(h['p'])
            gone.append({'id': pid, 'n': h.get('n', ''), 'p': pp[-1][1] if pp else None})
    for r in rows.values():
        hist['items'][r['id']]['n'] = r['n'][:60]
    show = ranked[:60] + [r for r in rows.values() if not r['up']][:max(0, 20 - len(ranked))]
    out['cats'][slug] = {'n': len(rows), 'nu': len(ranked), 'min': day_min, 'typical': round(typical, 1) if typical else None,
                         'series': [[k, v] for k, v in cs[-29:]] + ([[TODAY, day_min]] if day_min else []),
                         'items': show, 'hot': [r['id'] for _, r in hot], 'gone': gone[:10]}
    out['total'] += len(rows)
    print(f'{slug}: {len(rows)}개 (단위가격 {len(ranked)}개, 핫딜 {len(hot)}개)')

hist['hot'][TODAY] = today_hot

# 쿠팡: 핫딜이 많은 품목부터, 그다음은 날짜에 따라 돌아가며
order = sorted(CAT, key=lambda c: -len(out['cats'][c['slug']]['hot']))
doy = datetime.date.fromisoformat(TODAY).timetuple().tm_yday
rest = [c for c in order if not out['cats'][c['slug']]['hot']]
if rest:
    k = doy % len(rest); rest = rest[k:] + rest[:k]
order = [c for c in order if out['cats'][c['slug']]['hot']] + rest
for c in order:
    res = coupang(c['q'][0])
    if res is None:
        continue
    lst = []
    for it in ((res.get('data') or {}).get('productData') or []):
        name = clean(it.get('productName'))
        if not match(c, name + ' '):
            continue
        p = int(it.get('productPrice') or 0)
        amt = parse_amount(name, c['unit'])
        lst.append({'n': name[:90], 'p': p, 'l': it.get('productUrl', ''), 'i': it.get('productImage', ''),
                    'r': bool(it.get('isRocket')), 'up': round(p / amt * c['per'], 1) if amt and p else None})
    mu = med([x['up'] for x in lst if x['up']])
    for x in lst:
        if x['up'] and mu and not (mu / 4 <= x['up'] <= mu * 4):
            x['up'] = None
    if lst:
        hist['cp'][c['slug']] = {'d': TODAY, 't': NOW.strftime('%H:%M'), 'items': sorted(lst, key=lambda x: (x['up'] is None, x['up'] or x['p']))}
out['cp'] = hist['cp']

# 오래된 기록 정리
for pid in list(hist['items']):
    h = hist['items'][pid]
    h['p'] = {k: v for k, v in h['p'].items() if k >= cut}
    if not h['p'] or max(h['p']) < (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=30)).isoformat():
        del hist['items'][pid]
for s in hist['cat']:
    hist['cat'][s] = {k: v for k, v in hist['cat'][s].items() if k >= cut}
hist['hot'] = {k: v for k, v in hist['hot'].items() if k >= cut}

out['hub'].sort(key=lambda x: -x['s'])
os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'deals.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
json.dump(hist, open(os.path.join(OUT, 'hist.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print(f'완료: 상품 {out["total"]}개, 오늘 핫딜 {len(out["hub"])}개, 쿠팡 호출 {CP_CALLS}번')
