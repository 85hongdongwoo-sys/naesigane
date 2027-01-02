"""아침·점심·저녁 메뉴 추천 (/메뉴추천/)

- 메뉴 자료: data/menus/menus.json (사람이 쓴 것)
- 재료 가격·쿠팡 파트너스 링크: deals 작업이 쿠팡 API로 받아 hist.json 의 'menu' 에 저장 (검색어마다 하루 한 번)
  아직 없으면 hist.json 'pool'(이미 받아 둔 쿠팡 상품)에서 이름으로 찾아 쓰고, 그것도 없으면 버튼을 달지 않아요.
- 토스: data/deals/toss.json (토스 쉐어링크로 발급된 링크만)
- 착한가격업소: goodprice_pages 의 자료(행정안전부)로 메뉴별 전국 최저·가운데 값
버튼·칩: SEED Design(Apache-2.0, static/menu/SEED-*.txt) · 음식 그림: Microsoft Fluent Emoji(MIT)
"""
import datetime, json, os, random, re, statistics
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)
TODAY = NOW.date()
DOW = '월화수목금토일'[TODAY.weekday()]
SEASON = 'cold' if TODAY.month in (11, 12, 1, 2, 3) else ('hot' if TODAY.month in (6, 7, 8) else '')

# 우리 메뉴 → 착한가격업소 메뉴 이름 (goodprice_pages.MENUS)
GP_MAP = {'김치찌개': '김치찌개', '된장찌개': '된장찌개', '순두부찌개': '순두부찌개', '칼국수': '칼국수', '잔치국수': '국수',
          '비빔국수': '국수', '김밥': '김밥', '라면': '라면', '냉면': '냉면', '돈가스': '돈가스', '삼겹살': '삼겹살',
          '짜장면': '짜장면', '짬뽕': '짬뽕', '갈비탕': '백반·정식', '육개장': '국밥'}
SCEN = [  # 검색용 고정 쪽: (주소, 제목 앞부분, 설명, 거르기) — 네이버 월간 검색량(2026-12 조회) 기준으로 고름
    ('아침메뉴-추천', '아침 메뉴 추천', '아침 뭐 먹을지 고민될 때', dict(meal='breakfast')),
    ('간단한-아침메뉴', '간단한 아침 메뉴', '10~15분이면 끝나는 아침', dict(meal='breakfast', tmax=15)),
    ('저녁메뉴-추천', '오늘 저녁 메뉴 추천', '저녁 메뉴 고민될 때', dict(meal='dinner')),          # 저녁메뉴추천 84,500 · 저녁메뉴 30,410
    ('점심메뉴-추천', '오늘 점심 메뉴 추천', '점심 메뉴 고민될 때', dict(meal='lunch')),           # 점심메뉴추천 31,480 · 점심메뉴 8,860
    ('밀키트-추천', '밀키트 추천', '오늘 저녁 밀키트로 해결', dict(kit=True)),                   # 밀키트 30,600
    ('간단한-저녁메뉴', '간단한 저녁 메뉴', '15분 안에 끝나는 저녁', dict(meal='dinner', tmax=15)), # 간단한저녁메뉴 12,600
    ('국물요리-추천', '국물 요리 추천', '추운 날 따뜻한 국물', dict(w='cold')),                    # 국물요리 6,740
    ('배달음식-추천', '배달 음식 추천', '오늘 시켜 먹을 메뉴', dict(how='deli')),                  # 배달음식 7,840 · 배달음식추천 5,360
    ('야식-추천', '야식 추천', '늦은 밤 출출할 때', dict(meal='dinner', how='quick')),              # 야식추천 4,730
    ('비오는날-메뉴', '비 오는 날 메뉴', '비 오는 날 당기는 음식', dict(w='rain')),               # 비오는날저녁메뉴 950
    ('혼밥-메뉴', '혼밥 메뉴 추천', '혼자 먹기 좋은 한 끼', dict(who=1)),                         # 혼밥메뉴 300
]
HOW_L = {'home': '집밥', 'quick': '간단히', 'deli': '배달·포장', 'out': '나가서'}


def won(v):
    return f'{int(v):,}원'


def cps(e):
    return '-'.join('%x' % ord(c) for c in e)


def img(e):
    return f'/menu/img/{cps(e)}.webp'


_MPH = None


_MPX = None


def mphoto(m):
    """메뉴 실물 사진 (위키미디어 공용, 없으면 data/menus/photos_extra.json 의 플리커 CC 사진) — 없으면 None"""
    global _MPH, _MPX
    if _MPX is None:
        try:
            _MPX = {k: v for k, v in json.load(open(os.path.join(ROOT, 'data', 'menus', 'photos_extra.json'), encoding='utf-8')).items() if not k.startswith('_')}
        except Exception:
            _MPX = {}
    if _MPH is None:
        try:
            import importlib.util as _u
            _s = _u.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py')); _p = _u.module_from_spec(_s); _s.loader.exec_module(_p)
            _MPH = _p
        except Exception:
            _MPH = False
    return (_MPH.photo(ROOT, 'm:' + m['id']) if _MPH else None) or _MPX.get(m['id'])


_MV = None
def mvideos(m):
    import html as _h; E = lambda x: _h.escape(str(x), quote=True)
    """메뉴 만드는 법 영상 (유튜브 공식 퍼가기, 조회수 10만+, 퍼가기 허용 확인) — data/menu_videos.tsv"""
    global _MV
    if _MV is None:
        _MV = {}
        fp = os.path.join(ROOT, 'data', 'menu_videos.tsv')
        if os.path.exists(fp):
            for ln in open(fp, encoding='utf-8'):
                c = ln.rstrip('\n').split('\t')
                if len(c) > 1:
                    _MV[c[0]] = [[x.split('|')[0], x.split('|', 4)[4], int(x.split('|')[1]), x.split('|')[3], x.split('|')[2]] for x in c[1:] if x.count('|') >= 4]
    mphoto(m)
    vs = _MV.get(m['n'])
    if not vs or not _MPH:
        return ''
    nm = re.sub(r'\s*\+.*$', '', m['n'])
    return (f'<h3 id="v">▶ {E(nm)} 만드는 법 영상 {len(vs)}개 <small style="font-weight:400;color:#bdbdcf;font-size:13px">누르면 이 페이지에서 재생 · 휴대폰은 옆으로 넘겨 보세요</small></h3>'
            + _MPH.video_cards(vs, nm) + '<p style="font-size:12.5px;color:#bdbdcf;margin:8px 2px 14px">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요. 조회수와 광고 수익은 원래 채널로 가요.</p>')


def mimg(m):
    p = mphoto(m)
    return p['i'] if p else img(m['e'])


def load_live():
    p = os.path.join(ROOT, 'data', 'deals', 'live', 'hist.json')
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return {}


def pick_item(rows):
    rows = [r for r in rows if r.get('l', '').startswith('https://link.coupang.com/')]
    if not rows:
        return None
    for r in rows[:5]:
        if r.get('r'):
            return r
    return rows[0]


PET = re.compile(r'고양이|강아지|반려|애견|펫|사료|간식용')


def toks(kw):
    return [w for w in re.split(r'\s+', kw) if w]


def name_ok(kw, name, strict):
    if PET.search(name):
        return False
    for w in toks(kw):
        if strict:  # 낱말 그대로 (오이 ≠ 오이맛고추, 상추 ≠ 양상추)
            if not re.search(r'(^|[\s\[\]\(\),/·])' + re.escape(w) + r'($|[\s\[\]\(\),/·])', name):
                return False
        elif w not in name:
            return False
    return True


def resolve(menus, hist):
    """재료마다 쿠팡 파트너스 상품(이름·가격·링크·사진) 붙이기. 이름이 안 맞는 상품은 버려요(엉뚱한 상품보다 빈칸이 나아요)."""
    MENU = hist.get('menu', {})
    pool = list((hist.get('pool') or {}).values())
    def api_rows(kw):
        return [r for r in ((MENU.get(kw) or {}).get('items') or []) if name_ok(kw, r.get('n', ''), False)]
    def from_pool(kw):
        if min((len(w) for w in toks(kw)), default=0) < 2:
            return []
        hits = [r for r in pool if name_ok(kw, r.get('n', ''), True)]
        hits.sort(key=lambda r: (not r.get('r'), r.get('p', 0)))
        return hits[:5]
    for m in menus:
        tot = 0; n = 0
        for i in m['ing']:
            i['it'] = None
            if i['k']:
                rows = api_rows(i['k']) or from_pool(i['k'])
                it = pick_item(rows)
                if it:
                    i['it'] = {'n': it['n'][:60], 'p': it['p'], 'l': it['l'], 'i': it.get('i', ''), 'r': bool(it.get('r'))}
                    tot += it['p']; n += 1
        m['cost'] = tot if n and n == sum(1 for i in m['ing'] if i['k']) else None  # 일부만 있으면 합계를 보여주지 않아요
        m['cost_full'] = bool(n and n == sum(1 for i in m['ing'] if i['k']))
        m['pp'] = serving_cost(m) if m['cost_full'] else None
        m['kit_it'] = None
        if m.get('kit'):
            it = pick_item(api_rows(m['kit']) or from_pool(m['kit']))
            if it:
                m['kit_it'] = {'n': it['n'][:60], 'p': it['p'], 'l': it['l'], 'i': it.get('i', ''), 'r': bool(it.get('r'))}
    return menus


_UNIT = {'g': 1, 'kg': 1000, 'ml': 1, 'l': 1000, 'L': 1000}


def _pack_amt(name):
    """상품 이름에서 전체 용량(g·ml) 또는 개수(구·개입) — 못 읽으면 None"""
    t = name.replace(',', ' ').replace('×', 'x').replace('X', 'x').replace('*', 'x')
    best = 0
    for m_ in re.finditer(r'(\d+(?:\.\d+)?)\s*(kg|g|ml|L|l)(?![a-zA-Z])(?:\s*[x]\s*(\d+))?', t):
        v = float(m_.group(1)) * _UNIT[m_.group(2)] * (int(m_.group(3)) if m_.group(3) else 1)
        best = max(best, v)
    if best:
        return ('w', best)
    m_ = re.search(r'(\d+)\s*(구|개입|알)', t)
    if m_:
        return ('n', float(m_.group(1)))
    return None


def _use_amt(q):
    """레시피 양에서 쓰는 양(g·ml) 또는 개수"""
    m_ = re.search(r'(\d+(?:\.\d+)?)\s*(kg|g|ml|L|l)(?![a-zA-Z])', q)
    if m_:
        return ('w', float(m_.group(1)) * _UNIT[m_.group(2)])
    m_ = re.match(r'\s*(\d+)(?:/(\d+))?\s*(개|알)', q)
    if m_:
        return ('n', float(m_.group(1)) / (float(m_.group(2)) if m_.group(2) else 1))
    return None


def serving_cost(m):
    """1인분 재료비 — 메뉴 목록(tools/dinner_preview.portion)과 같은 셈: 재료마다 (쓰는 양 / 상품 용량) × 가격.
    재료 하나라도 양을 못 읽으면 None (틀린 어림보다 안 보여 주는 게 나아요)"""
    try:
        import importlib.util as _u
        _s = _u.spec_from_file_location('dpv', os.path.join(ROOT, 'tools', 'dinner_preview.py')); _d = _u.module_from_spec(_s); _s.loader.exec_module(_d)
    except Exception:
        return None
    _sv = re.search(r'(\d+)(?:~(\d+))?인분', m.get('sv') or '')
    sv = int((_sv.group(2) or _sv.group(1)) if _sv else 2)
    ps = []
    for i in m['ing']:
        if not i['k']:
            continue
        x = _d.portion(i)
        if x:
            i['use'] = max(10, int(round(x / 10.0)) * 10)
        ps.append(x)
    if not ps or not all(x and x <= 9000 for x in ps):
        return None
    return max(10, int(round(sum(ps) / sv / 10.0)) * 10)

# ---------------------------------------------------------------- 연관 검색어 → 페이지 구성 (2027-01)
# 네이버 연관어(data/keywords/keywords.json 'related', all.json)에서 메뉴마다 ① 정보형 ② 구매형 ③ 질문형을 골라
# 소제목·재료 표·FAQ에 실제 답이 있는 곳에만 붙여요. 한 연관어는 한 메뉴에만 (페이지끼리 겹쳐 노리지 않게). 검색량은 화면에 안 보여요.
REL_RECIPE = ('황금레시피', '레시피', '만드는법', '만들기', '끓이는법', '하는법', '황금비율', '쉽게', '간단')
REL_TIPS = ('바삭하게', '부드럽게', '맛있게', '비법', '꿀팁')
REL_SAUCE = ('양념장', '양념', '소스', '비율')
REL_KEEP = ('보관법', '보관', '유통기한')
REL_ING = ('재료',)
REL_BUY = ('밀키트',)
REL_Q = ('차이', '뭐', '언제', '왜', '칼로리')


def search_core(m, A):
    c = [re.sub(r'\s|\+.*', '', x) for x in (m['id'], m['n'])]
    return max(c, key=lambda k: ((A.get(k) or [0, 0])[0] + (A.get(k) or [0, 0])[1], -len(k)))


def related_plan(menus):
    """메뉴 id → {'core', 'use': [(연관어, 종류, 붙인 곳)], 'h': {붙일 곳: 보여 줄 말}}"""
    try:
        K = json.load(open(os.path.join(ROOT, 'data', 'keywords', 'keywords.json'), encoding='utf-8')).get('keywords') or []
    except Exception:
        K = []
    try:
        A = json.load(open(os.path.join(ROOT, 'data', 'keywords', 'all.json'), encoding='utf-8')).get('k') or {}
    except Exception:
        A = {}
    vol = lambda k: sum(x if isinstance(x, int) else 5 for x in (A.get(k) or [0, 0])[:2])
    rel = {}
    for x in K:
        for r in x.get('related') or []:
            k = r['keyword'].replace(' ', '')
            rel.setdefault(x['keyword'].replace(' ', ''), {})[k] = sum(v if isinstance(v, int) else 5 for v in (r.get('pc'), r.get('mobile')))
    cores = {m['id']: search_core(m, A) for m in menus}
    allc = sorted(set(cores.values()), key=len, reverse=True)
    cand = {}
    for mid, c in cores.items():
        got = dict(rel.get(c) or {})
        for k in A:
            if c in k and k != c:
                got.setdefault(k, vol(k))
        for k, v in got.items():
            if c not in k:
                continue
            if k.endswith(c) and 1 <= len(k) - len(c) <= 4:   # 앞에 말이 붙은 변형(폭탄계란찜·알감자조림) → 응용 칸
                if not any(o != c and o in k for o in allc):
                    cand.setdefault(mid, []).append((v or vol(k), k, k[:-len(c)], 'var'))
                continue
            owner = next((o for o in allc if o in k), c)   # 더 긴 메뉴 이름이 들어 있으면 그 메뉴 몫
            if owner != c:
                continue
            suf = k.replace(c, '', 1)
            kind = ('recipe' if suf in REL_RECIPE else 'tips' if suf in REL_TIPS else 'sauce' if suf in REL_SAUCE else
                    'keep' if suf in REL_KEEP else 'ing' if suf in REL_ING else 'buy' if suf in REL_BUY else 'q' if suf in REL_Q else None)
            if kind:
                cand.setdefault(mid, []).append((v or vol(k), k, suf, kind))
    plan = {}
    for m in menus:
        mid, c = m['id'], cores[m['id']]
        R = m.get('rx') or {}
        L = sorted(cand.get(mid) or [], reverse=True)
        use, h = [], {}
        sp = lambda suf: f'{re.sub(r"\s*\+.*$", "", m["n"])} {suf}'
        for v, k, suf, kind in L:
            if kind == 'recipe' and 'steps' not in h and R.get('steps'):
                h['steps'] = sp(suf); use.append((k, '정보형', '만드는 법 소제목'))
            elif kind == 'ing' and 'ing' not in h and any(i['k'] for i in m['ing']):
                h['ing'] = sp(suf); use.append((k, '구매형', '재료 표 소제목·쿠팡 버튼'))
            elif kind == 'tips' and 'tips' not in h and R.get('tips'):
                h['tips'] = sp(suf) + ' 만드는 요령'; use.append((k, '정보형', '요령 소제목'))
            elif kind == 'sauce' and 'sauce' not in h:
                t = next((a for a, b in R.get('ingnote') or [] if re.search('양념|소스', a)), '')
                if t:
                    h['sauce'] = (t, sp(suf)); use.append((k, '정보형', '양념 문단 소제목'))
            elif kind == 'keep' and 'keep' not in h and R.get('keep'):
                h['keep'] = sp(suf); use.append((k, '정보형', '보관 소제목'))
            elif kind == 'buy' and 'buy' not in h and m.get('kit'):
                h['buy'] = sp(suf); use.append((k, '구매형', '밀키트 버튼'))
            elif kind == 'var':
                t = next((a for a, b in R.get('var') or [] if suf in a.replace(' ', '')), None)
                if t and t not in h.setdefault('var', {}):
                    h['var'][t] = t if c in t.replace(' ', '') else f'{suf} {re.sub(r"\s*\+.*$", "", m["n"])}'
                    use.append((k, '정보형', '응용 소제목'))
            elif kind == 'q' and 'q' not in h:
                qa = next(((a, b) for a, b in R.get('faq') or [] if suf in a), None)
                if qa:
                    h['q'] = qa[0]; use.append((k, '질문형', 'FAQ'))
        plan[mid] = {'core': c, 'use': use, 'h': h, 'top': [k for k, _, w in use if w in ('만드는 법 소제목', '재료 표 소제목·쿠팡 버튼', '밀키트 버튼')][:2]}
    return plan


def toss_for(menus):
    p = os.path.join(ROOT, 'data', 'deals', 'toss.json')
    try:
        items = json.load(open(p, encoding='utf-8')).get('items') or []
    except Exception:
        items = []
    now = NOW.isoformat()
    live = [x for x in items if x.get('url', '').startswith('https://toss.shopping/') and (not x.get('ends') or x['ends'] >= now)]
    out = {}
    for m in menus:
        words = [w for w in {m['n'].split()[-1], m['id']} if len(w) >= 2]
        hit = [x for x in live if any(w in x['name'] for w in words)]
        out[m['id']] = [{'n': x['name'][:50], 'l': x['url'], 'i': x.get('img', '')} for x in hit[:3]]
    coupons = [x for x in live if re.search(r'교환권|쿠폰|기프티콘|e쿠폰|모바일상품권', x['name'])]
    return out, [{'n': x['name'][:50], 'l': x['url'], 'i': x.get('img', '')} for x in coupons[:3]]


def goodprice_stats():
    try:
        import goodprice_pages as G
        rows = G.load()
    except Exception:
        return {}
    by = {}
    for r in rows:
        for item, p in r['menus']:
            n = G.menu_of(item)
            if n and 1000 <= p <= 50000:
                by.setdefault(n, []).append(p)
    out = {}
    for n, ps in by.items():
        if len(ps) >= 5:
            out[n] = {'min': min(ps), 'med': int(statistics.median(ps)), 'cnt': len(ps), 'slug': G.MENU_SLUG[n]}
    return out


def score(m, f, seed):
    s = 0
    if f.get('meal'):
        s += 6 if f['meal'] in m['meal'] else -20
        if len(m['meal']) == 1: s += 3
    if f.get('who'): s += 3 if f['who'] in m['who'] else -2
    if f.get('how'): s += 5 if f['how'] in m['how'] else -8
    if f.get('w'): s += 4 if f['w'] in m['w'] else -3
    if SEASON and SEASON in m['w']: s += 2
    if f.get('tmax') and not (0 < m['t'] <= f['tmax']): s -= 10
    if f.get('kit'): s += 8 if m.get('kit_it') else (-6 if m.get('kit') else -20)
    return s + seed.random() * 2.5


def pick(menus, f, k, salt=''):
    seed = random.Random(TODAY.isoformat() + salt)
    return sorted(menus, key=lambda m: -score(m, f, seed))[:k]

# 재료로 찾기: (보여 줄 이름, 재료 이름에서 찾는 말) — 빨리 상하는 재료(ING_FAST)를 앞에 보여 줘요
ING_VOC = [('숙주', r'숙주'), ('콩나물', r'콩나물'), ('두부', r'두부'), ('순두부', r'순두부'), ('새우', r'새우'), ('오징어', r'오징어'), ('조개·바지락', r'바지락|홍합|조개'),
           ('고등어', r'고등어'), ('생선', r'동태|황태|북어|꽁치|고등어'), ('연어', r'연어'), ('해물', r'해물|새우|오징어|바지락|홍합'), ('돼지고기', r'돼지|삼겹|앞다리|목살|수육|족발|순대'),
           ('삼겹살', r'삼겹'), ('소고기', r'소고기|차돌|불고기용|국거리|스테이크|우삼겹|다짐육|샤브'), ('닭고기', r'닭'), ('시금치', r'시금치'), ('상추', r'상추'), ('깻잎', r'깻잎'),
           ('부추', r'부추'), ('쪽파', r'쪽파'), ('샐러드채소', r'샐러드'), ('우유', r'우유'), ('요거트', r'요거트|요구르트'), ('어묵', r'어묵'),
           ('계란', r'계란|달걀|메추리알'), ('김치', r'김치|묵은지'), ('햄·스팸', r'스팸|햄|소시지|베이컨'), ('참치캔', r'참치'), ('멸치', r'멸치'), ('감자', r'감자'), ('고구마', r'고구마'),
           ('양파', r'양파'), ('대파', r'대파'), ('마늘', r'마늘'), ('청양고추', r'청양|고추(?!장|가루|기름)'), ('애호박', r'애호박|호박'), ('배추', r'배추'), ('양배추', r'양배추'),
           ('무', r'^무$|^무\s|무\(| 무$'), ('버섯', r'버섯'), ('토마토', r'토마토'), ('당근', r'당근'), ('오이', r'오이'), ('파프리카', r'파프리카'), ('미역', r'미역'),
           ('김', r'^김$|조미김|김밥 김'), ('밥·쌀', r'밥|쌀|누룽지'), ('라면', r'라면'), ('국수·소면', r'소면|국수|칼국수'), ('파스타면', r'스파게티|파스타'), ('우동', r'우동'),
           ('당면', r'당면'), ('냉면·쫄면', r'냉면|쫄면'), ('떡', r'떡'), ('만두', r'만두'), ('빵', r'빵|식빵|바게트'), ('치즈', r'치즈'), ('버터', r'버터'), ('오트밀', r'오트밀|귀리'),
           ('유부', r'유부')]
ING_FAST = {'숙주', '콩나물', '두부', '순두부', '새우', '오징어', '조개·바지락', '고등어', '생선', '연어', '해물', '돼지고기', '삼겹살', '소고기', '닭고기', '시금치', '상추',
            '깻잎', '부추', '쪽파', '샐러드채소', '우유', '요거트', '어묵'}


# 난이도 (단계 수·손이 가는 기술로 판단)
LV_NOTE = '난이도 기준: 만드는 단계 수, 걸리는 시간, 손이 가는 기술(튀김·반죽·말기·빚기·오래 삶기)을 함께 따져 정했어요. 초급은 썰고 끓이거나 데우는 정도, 중급은 볶기·부치기·졸이기처럼 불 조절이 필요하거나 30분 넘게 걸리는 것, 고급은 튀김·빚기·말기처럼 손이 많이 가거나 1시간 가까이 걸리는 것이에요.'
_LV_FIX = {'치킨': '고급', '피자': '고급', '족발': '고급', '초밥': '고급', '햄버거': '중급', '마라탕': '중급',
           '계란말이': '중급', '김치전': '중급', '소고기야채죽': '중급', '수제비': '중급', '월남쌈': '중급', '감바스': '중급'}   # 배달 메뉴: 집에서 만들 때 기준
_ADV2 = re.compile(r'튀기|튀겨|튀김|빚어|빚기|말아|김발|발효|숙성|170도|180도|두 번 튀')
_ADV1 = re.compile(r'반죽|캐러멜|찹쌀|뼈|핏물|압력솥')
_MID = re.compile(r'볶|부치|부쳐|굽|구워|졸이|졸여|데쳐|무쳐')


def level(m):
    if m['id'] in _LV_FIX:
        return _LV_FIX[m['id']]
    R = m.get('rx') or {}
    st = [x['t'] + ' ' + x['d'] for x in (R.get('steps') or [])] or list(m.get('steps') or [])
    txt = ' '.join(st); n = len(st); t = m.get('t') or 0
    sc = (0 if t <= 15 else 1 if t <= 30 else 2 if t <= 50 else 3)
    sc += min(4, 2 * len(set(_ADV2.findall(txt))) + len(set(_ADV1.findall(txt))))
    sc += (1 if n >= 8 else 0) + (1 if len(m.get('ing') or []) >= 6 else 0) + (1 if _MID.search(txt) else 0)
    return '초급' if sc <= 1 else ('중급' if sc <= 3 else '고급')


# 재료표 나누기: 양념 / 선택 / 필수
_SEAS = re.compile(r'간장|소금|후추|설탕|고춧가루|고추장|된장|쌈장|참기름|들기름|식용유|올리브유|식초|맛술|굴소스|물엿|올리고당|케첩|마요네즈|새우젓|다진 마늘|^깨$|카레 가루|소스|양념|쯔유|버터|육수|후리가케|비빔장|부침가루|밀가루|빵가루|전분|꿀|머스터드|칠리')
_OPT = re.compile(r'선택|취향|있으면|생략|토핑|고명')
_OPT_N = re.compile(r'^청양고추$|^조미김$|^쪽파$|^깨$|파슬리|견과류|아스파라거스|페페론치노')


_SEAS_N = ['국간장', '진간장', '간장', '소금', '후추', '설탕', '고춧가루', '고추장', '된장', '참기름', '들기름', '식용유', '올리브유', '식초', '맛술', '굴소스', '물엿', '올리고당', '케첩', '마요네즈', '새우젓', '액젓', '다진 마늘', '다진 생강', '통깨', '깨', '카레 가루', '버터', '미림', '청주', '꿀', '머스터드', '전분', '밀가루', '부침가루', '빵가루', '쯔유', '춘장', '두반장']
_SEAS_RX = re.compile('(' + '|'.join(sorted(map(re.escape, _SEAS_N), key=len, reverse=True)) + r')\s*((?:\d+(?:[./]\d+)?\s*(?:큰술|작은술|컵|스푼|ml|g|꼬집|T|t)))?')


def seas_from_rx(m):
    """만드는 법 단계 글에서 양념 이름·양을 뽑아 양념 줄로 보여 줌 (재료표에 이미 있는 건 뺌)"""
    R = m.get('rx') or {}
    have = ' '.join(i['n'] for i in m['ing'])
    out = {}
    for st in R.get('steps') or []:
        for mt in _SEAS_RX.finditer(st.get('d', '')):
            n, q = mt.group(1), (mt.group(2) or '').strip()
            if n == '깨' and '통깨' in out:
                continue
            if n in have or any(n != k and n in k for k in out):
                continue
            if n not in out or (q and not out[n]):
                out[n] = q
    return [(n, q or '약간') for n, q in out.items()][:12]


def ing_group(i, first=False):
    if _OPT.search(i.get('q', '')) or (not first and _OPT_N.search(i['n'])):
        return 'opt'
    if _SEAS.search(i['n']):
        return 'seas'
    return 'need'


_IDICT = None


def idict():
    """재료 사전 (data/menus/ingredients.json) — 재료 이름 → 사전 항목"""
    global _IDICT
    if _IDICT is None:
        try:
            _IDICT = json.load(open(os.path.join(ROOT, 'data', 'menus', 'ingredients.json'), encoding='utf-8'))
        except Exception:
            _IDICT = {}
    return _IDICT


def ing_key(name):
    for k, d in idict().items():
        if re.search(d['rx'], name):
            return k
    return None


def ing_tags(m):
    tags = []
    for lab, rx in ING_VOC:
        if any(re.search(rx, i['n']) for i in m['ing']):
            tags.append(lab)
    return tags


CSS = '''<link rel="stylesheet" href="/menu/seed.css"><style>
:root{--seed-color-bg-brand-solid:#1B64DA;--seed-color-bg-brand-solid-pressed:#1450B8;--seed-color-fg-brand:#1B64DA}
.mn{--ink:#111;--sub:#767676;--line:#EEEEEE}
.mn .sec{margin-top:12px;padding:18px 16px;background:#fff;border-radius:12px}
.mn h1{font-size:24px;line-height:1.3;margin:8px 0 6px;letter-spacing:-.5px;color:var(--ink);font-weight:800!important}
.mn h2{font-size:19px;margin:0 0 4px;font-weight:700!important}.mn h3{font-size:15px;color:#4E5968;margin:18px 0 8px;font-weight:700!important}
.mn .sub{color:var(--sub);font-size:14.5px;margin:0}
.mn .ad{margin:10px 0 0;padding:10px 12px;border-radius:8px;background:#F7F7F7;color:#555;font-size:12.5px;line-height:1.55}
.mn .row{display:flex;gap:8px;flex-wrap:wrap}.mn .w100{width:100%;margin-top:12px}
.mn .seed-chip__root{font-family:inherit;background:#fff!important;border:1px solid #DDD!important;color:#333!important;box-shadow:none!important}
.mn .seed-chip__root[data-checked]{border-color:#111!important;box-shadow:inset 0 0 0 1px #111!important}
.mn .seed-chip__label{font-weight:700;color:#333}.mn .seed-chip__root[data-checked] .seed-chip__label{color:#111!important}
.mn .seed-segmented-control__root{background:transparent!important;border-bottom:1px solid var(--line);border-radius:0;padding:0}
.mn .seed-segmented-control__indicator{display:none!important}
.mn .seed-segmented-control__item{border:0!important;background:transparent!important;box-shadow:none!important;padding-inline:8px;font-family:inherit;white-space:nowrap;border-radius:0!important;color:#999!important;min-height:44px}
.mn .seed-segmented-control__item[data-checked]{color:#111!important;box-shadow:inset 0 -2px 0 #111!important}
.mn .seed-action-button{font-family:inherit;font-weight:700;border-radius:8px!important}
.mn .ab-main{background:#222!important;color:#fff!important}
.mn .ab-line{background:#fff!important;color:#333!important;border:1px solid #DDD!important}
.mn .seed-action-button--size_small{background:#fff!important;color:#111!important;border:1px solid #CCC!important;border-radius:6px!important}
.mn .seed-badge__root{background:#F5F5F5!important;color:#555!important;font-weight:600}
.mn .bdg-b{color:#0073E9!important;background:#F2F8FF!important}
.mn .adt{display:inline-block;margin-left:4px;padding:0 4px;border:1px solid #CCC;border-radius:3px;font-size:10.5px;font-weight:600;color:#888;vertical-align:1px}
.mc{display:flex;gap:14px;align-items:center;width:100%;padding:14px 0;margin:0;border:0;border-bottom:1px solid var(--line);background:#fff;text-align:left;font:inherit;cursor:pointer;color:inherit;text-decoration:none}
.mc.on b{color:#0073E9}.mc img{flex:none;width:72px;height:72px;border-radius:8px;background:#FAFAFA;border:1px solid #F0F0F0;padding:6px;box-sizing:border-box}
.mc b{display:block;font-size:16px;color:#191F28;font-weight:700}.mc .why{display:block;margin:2px 0 6px;font-size:13.5px;color:var(--sub)}
.dh{display:flex;gap:12px;align-items:center}.dh img{width:56px;height:56px}
.ing{width:100%;border-collapse:collapse;font-size:15px}.ing td{padding:10px 2px;border-bottom:1px solid var(--line);vertical-align:middle}
.ing .q{color:#8B95A1;font-size:13px;white-space:nowrap}.ing .p{text-align:right;font-weight:700;white-space:nowrap}.ing .hm{color:#8B95A1;font-weight:600;font-size:13px}
.ing .pn{display:block;color:#8B95A1;font-size:12px;font-weight:400;max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ing a{color:inherit;text-decoration:none}.ing td.it{width:54px}.ingi{display:flex;align-items:center;justify-content:center;width:46px;height:46px;border:1px solid #E6E7EE;border-radius:3px;overflow:hidden;background:#F7F8FA;font-size:20px}.ingi img{width:100%;height:100%;object-fit:cover}.ing .ingb{display:inline-flex;flex-direction:column;align-items:flex-end;color:#D9302C}.ing .ingb small{font-size:11.5px;font-weight:700;color:#fff;background:#E52528;border-radius:3px;padding:1px 6px;margin-top:2px}
.sum{display:flex;justify-content:space-between;align-items:baseline;margin-top:12px;font-weight:700;color:#4E5968}.sum b{font-size:22px;color:#191F28}
.vs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:12px}.vs div{padding:14px;border-radius:8px;background:#FAFAFA;border:1px solid #F0F0F0}.vs .best{background:#fff;border-color:#111}.vs small{display:block;color:#4E5968;font-size:12.5px;font-weight:700}.vs b{font-size:19px}
.steps{margin:0;padding-left:22px;line-height:1.75;color:#333D4B}
.rxi{margin:0 0 10px;color:#4E5968;line-height:1.7}
.rx{list-style:none;margin:0;padding:0;display:grid;gap:10px}.rx li{display:flex;gap:12px;align-items:flex-start;padding:12px;border:1px solid #ECEDF3;border-radius:3px;background:#fff}
.rxe{position:relative;flex:none;display:flex;align-items:center;justify-content:center;width:64px;height:64px;border-radius:3px;background:#FFF4E8;font-size:34px;line-height:1}
.rxe i{position:absolute;left:-6px;top:-6px;width:22px;height:22px;border-radius:50%;background:#2E3192;color:#fff;font-style:normal;font-size:12px;font-weight:700;display:flex;align-items:center;justify-content:center}
.rx b{font-size:15.5px;color:#191F28;margin-right:6px}.rx em{display:inline-block;font-style:normal;font-size:11.5px;font-weight:700;padding:1px 7px;border-radius:3px;margin-right:4px;vertical-align:1px}
.rxf{background:#FFE9E6;color:#D9302C}.rxm{background:#EEF0FA;color:#2E3192}.rx p{margin:5px 0 0;color:#333D4B;line-height:1.65;font-size:14.5px}.rx .rxt{color:#6B5A2E;font-size:13.5px}
.rxl{margin:0;padding-left:20px;line-height:1.75;color:#333D4B}.rxq{margin:0}.rxq dt{font-weight:700;margin-top:8px;color:#191F28}.rxq dd{margin:2px 0 0 26px;color:#4E5968;line-height:1.6}
.rxk{margin:12px 0 0;padding:10px 12px;background:#F2F8FF;border-radius:3px;color:#33475B;font-size:14px}
.gp{display:flex;gap:12px;align-items:center;padding:14px;border-radius:8px;background:#FAFAFA;border:1px solid #F0F0F0}.gp img{width:44px;height:44px}.gp b{font-size:16px}
.dl{display:flex;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line)}.dl img{width:52px;height:52px;border-radius:8px;object-fit:cover;background:#F7F8FA}.dl>div{flex:1;min-width:0}.dl b{display:block;font-size:14.5px;line-height:1.4}.dl .seed-action-button{flex:none}
.bar{position:sticky;bottom:0;z-index:5;display:flex;gap:12px;align-items:center;margin:14px -16px 0;padding:10px 16px calc(10px + env(safe-area-inset-bottom));background:rgba(255,255,255,.97);border-top:1px solid var(--line)}.bar[hidden]{display:none!important}
.bar .bs{display:flex;flex-direction:column;min-width:0;flex:1}.bar .bs small{font-size:12.5px;color:#767676;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.bar .bs b{font-size:19px;color:#111}.bar a{flex:none;min-width:46%}
.ing tr.igh td{padding:14px 2px 6px;border-bottom:0;font-size:13px;font-weight:700;color:#4E5968}.ing a.ikl{display:inline-block;margin-left:4px;font-size:12px;color:#8B95A1;text-decoration:underline}
.pgr{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}.pgc{display:flex;flex-direction:column;gap:4px;text-decoration:none;color:inherit;min-width:0}
.pgi{display:block;aspect-ratio:1/1;border-radius:8px;overflow:hidden;background:#F7F8FA;border:1px solid #EEE}.pgi img{width:100%;height:100%;object-fit:cover;display:block}
.pgc small{font-size:11.5px;color:#8B95A1}.pgc b{font-size:13.5px;line-height:1.35;font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;word-break:keep-all}.pgp{font-weight:700;color:#D9302C;font-size:14px}
@media(max-width:620px){.pgr{grid-template-columns:repeat(2,1fr)}}
@media print{header,nav,footer,.bar,#barw,.rprod,.mtool .row,#tmsg,iframe,.ytc,.ytw,figure,aside,.ad,.lic,script{display:none!important}body{background:#fff!important;color:#000!important}.mn .sec{break-inside:avoid;box-shadow:none!important;border:1px solid #ddd}}
.tags{display:flex;flex-wrap:wrap;gap:6px}.tags a{padding:7px 12px;border:1px solid #DDD;border-radius:999px;color:#333;font-size:14px;text-decoration:none}

@media(max-width:520px){.ing{table-layout:fixed}.ing td.it{width:50px}.ing td.q{width:64px;white-space:normal;word-break:keep-all}.ing td.p{width:74px;white-space:normal}.ing .pn{max-width:100%}.ing td{overflow-wrap:anywhere}}
.lx p{margin:0 0 10px;line-height:1.75;color:#333D4B;font-size:15px}.lx h2{margin-bottom:10px}.sum.pp{margin-top:6px}.sum.pp b{font-size:19px}
#res,#detail,#ask,#fi{scroll-margin-top:132px}.lic{font-size:11.5px;color:#8B95A1;margin-top:8px}
</style>'''
AB = 'seed-action-button seed-action-button--size_large seed-action-button--layout_withText seed-action-button--size_large-layout_withText'
ABS = 'seed-action-button seed-action-button--size_small seed-action-button--layout_withText seed-action-button--size_small-layout_withText'
CH = 'seed-chip__root seed-chip__root--variant_outlineStrong seed-chip__root--size_medium seed-chip__root--size_medium-layout_withText'
CL = 'seed-chip__label seed-chip__label--variant_outlineStrong seed-chip__label--size_medium'
SEG = 'seed-segmented-control__root'
BADGE = 'seed-badge__root seed-badge__root--size_medium seed-badge__root--tone_neutral-variant_weak'
AD_NOTE = ('이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. '
           '토스쇼핑 링크도 토스 쉐어링크 활동으로 수수료를 받아요. 수수료는 구매 가격에 더해지지 않아요.')
LIC = '<p class="lic">버튼·칩: <a href="/menu/SEED-LICENSE.txt">SEED Design (Apache License 2.0)</a> · 음식 그림: <a href="/menu/img/FLUENT-EMOJI-LICENSE.txt">Microsoft Fluent Emoji (MIT)</a></p>'


def bar_html(m, tab='home'):
    """아래 고정 칸: 처음부터 항상 보여요. 링크가 없으면 오늘 특가로."""
    from html import escape as Q
    got = [i for i in m['ing'] if i.get('it')]
    if tab == 'home' and got:
        s1 = f"{m['n']} 재료 {len(got)}개" if m.get('cost') else f"{m['n']} 재료"
        s2 = won(m['cost']) if m.get('cost') else '가격 보기'
        href, label, ext = '#ing', f'재료 {len(got)}가지 가격 보기 ↑', False  # 한 상품으로 바로 보내지 않고 재료 목록으로
    elif tab == 'deli' and (m.get('toss') or m.get('kit_it')):
        t = m['toss'][0]['l'] if m.get('toss') else None
        s1 = '토스 선착순 특가' if t else f"{m['n']} 밀키트"
        s2 = '오늘' if t else won(m['kit_it']['p'])
        href, label, ext = (t or m['kit_it']['l']), ('토스에서 보기' if t else '쿠팡에서 보기'), True
    elif tab == 'out' and m.get('gp'):
        s1, s2, href, label, ext = f"착한가격업소 {m['gp']['name']}", won(m['gp']['min']) + '~', m['gp']['url'], '우리 동네 보기', False
    else:
        s1, s2, href, label, ext = '쿠팡·토스 오늘 특가', '매일 밤 12시', '/', '오늘 특가 보기', False
    adv = '<span class="adt">광고</span>' if ext else ''
    att = ' target="_blank" rel="sponsored nofollow noopener"' if ext else ''
    return (f'<div class="bar" id="barw"><div class="bs"><small id="bs1">{Q(s1)}</small><b id="bs2">{Q(s2)}</b></div>'
            f'<a class="{AB} ab-main" href="{Q(href)}" id="bar"{att}>{label}{adv}</a></div>')


def badge(t, cls=''):
    return f'<span class="{BADGE} {cls}"><span class="seed-badge__label">{t}</span></span>'


def build_menus(H):
    E, url_path, page, write = H['E'], H['url_path'], H['page'], H['write']
    src = os.path.join(ROOT, 'data', 'menus', 'menus.json')
    if not os.path.exists(src):
        return []
    menus = resolve(json.load(open(src, encoding='utf-8'))['menus'], load_live())
    try:  # 자세한 만드는 법 (단계별 그림·불 세기·시간, 실패 원인, 대체 재료) — data/menus/rx.json
        RX = json.load(open(os.path.join(ROOT, 'data', 'menus', 'rx.json'), encoding='utf-8'))
    except Exception:
        RX = {}
    for m in menus:
        m['rx'] = RX.get(m['id'])
        m['tags'] = ing_tags(m)
    PLAN = related_plan(menus)
    for m in menus:
        m['rel'] = PLAN.get(m['id']) or {'h': {}, 'use': [], 'top': []}
        m['lv'] = level(m)
    _o0 = os.path.join(H['OUT'], 'menu'); os.makedirs(_o0, exist_ok=True)
    json.dump({k: {'core': v['core'], 'use': v['use']} for k, v in PLAN.items()}, open(os.path.join(_o0, 'related.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    toss, coupons = toss_for(menus)
    gps = goodprice_stats()
    for m in menus:
        g = GP_MAP.get(m['id'])
        m['gp'] = dict(gps[g], name=g, url=url_path('착한가격업소', '메뉴', gps[g]['slug'])) if g in gps else None
        m['toss'] = toss.get(m['id']) or []
        m['url'] = url_path('메뉴추천', m['id'])
    BYID = {m['id']: m for m in menus}
    urls = []
    date_s = f'{TODAY.month}월 {TODAY.day}일 {DOW}요일'

    def card(m, on=False, link=True):
        b = badge(m['lv'])
        if m['t']: b += ' ' + badge(f"{m['t']}분")
        if m.get('cost'): b += ' ' + badge(f"{m['sv']} 재료 {'약 ' if not m['cost_full'] else ''}{won(m['cost'])}")
        if m.get('gp'): b += ' ' + badge(f"착한가격 {won(m['gp']['min'])}~", 'bdg-b')
        tag = 'a' if link else 'button'
        href = f' href="{E(m["url"])}"' if link else ''
        return (f'<{tag} class="mc{" on" if on else ""}" data-id="{E(m["id"])}"{href}><img src="{E(mimg(m))}" alt="{E(m["n"])}" width="72" height="72" loading="lazy" referrerpolicy="no-referrer" style="object-fit:cover;border-radius:12px">'
                f'<span><b>{E(m["n"])}</b><span class="why">{E(m["why"])}</span>{b}</span></{tag}>')

    def shop_html(m):
        h = ''
        if any(i['k'] for i in m['ing']):
            _hi = (m.get('rel') or {}).get('h', {}).get('ing')
            h += f'<h3 id="ing">{E(_hi + " · " if _hi else "")}{E(m["sv"])} 장보기 <small style="font-weight:400;color:#8B95A1;font-size:12.5px">재료마다 누르면 그 상품으로 가요</small></h3><table class="ing">'
            _GL = {'need': '필수 재료', 'opt': '있으면 좋은 재료 (선택)', 'seas': '양념'}
            _gs = {id(i): ing_group(i, n == 0) for n, i in enumerate(m['ing'])}
            for i in [x for g in ('need', 'opt', 'seas') for x in m['ing'] if _gs[id(x)] == g]:
                if _gs[id(i)] != _gs.get('_last'):
                    _gs['_last'] = _gs[id(i)]
                    h += f'<tr class="igh"><td colspan="4">{_GL[_gs[id(i)]]}</td></tr>'
                it = i['it']
                if not i['k']:
                    price = '<span class="hm">집에 있는 것</span>'; nm = ''
                elif it:
                    price = f'<a class="ingb" href="{E(it["l"])}" target="_blank" rel="sponsored nofollow noopener">{won(it["p"])}<small>쿠팡 ›</small></a>'
                    nm = f'<span class="pn">{E(it["n"])}</span>' + (f'<span class="pn">쓰는 양 약 {won(i["use"])}</span>' if m.get('pp') and i.get('use') else '')
                else:
                    price = '<span class="hm">가격 준비 중</span>'; nm = ''
                th = (f'<a class="ingi" href="{E(it["l"])}" target="_blank" rel="sponsored nofollow noopener"><img src="{E(it["i"])}" alt="" loading="lazy" referrerpolicy="no-referrer"></a>' if it and it.get('i') else '<span class="ingi">🥢</span>')
                _ik = ing_key(i['n'])
                _il = f' <a class="ikl" href="{E(url_path("메뉴추천", "재료", _ik))}">손질·보관 ›</a>' if _ik else ''
                h += f'<tr><td class="it">{th}</td><td>{E(i["n"])}{_il}{nm}</td><td class="q">{E(i["q"])}</td><td class="p">{price}</td></tr>'
            _sx = seas_from_rx(m)
            if _sx:
                if _gs.get('_last') != 'seas':
                    h += '<tr class="igh"><td colspan="4">양념 <small style="font-weight:400">· 만드는 법에 들어가는 양 · 집에 없으면 눌러서 찾기</small></td></tr>'
                for sn, sq in _sx:
                    h += f'<tr><td class="it"><span class="ingi">🧂</span></td><td>{E(sn)}</td><td class="q">{E(sq)}</td><td class="p"><a class="hm" href="{E(_cph(sn))}" target="_blank" rel="sponsored nofollow noopener">찾기 ›</a></td></tr>'
            h += '</table>'
            if not m.get('cost') and any(i.get('it') for i in m['ing']):
                h += '<p class="sub" style="font-size:12.5px;margin-top:8px">나머지 재료 가격은 매일 조금씩 채워져요. 모든 재료 가격이 나오면 합계를 보여 드려요.</p>'
            if m.get('cost'):
                h += f'<div class="sum"><span>재료비 합계 · {TODAY.month}/{TODAY.day} 쿠팡 가격</span><b>{"약 " if not m["cost_full"] else ""}{won(m["cost"])}</b></div>'
                if m.get('pp'):
                    h += f'<div class="sum pp"><span>1인분 재료비 · 쓰는 양만큼 나눠 셈</span><b>약 {won(m["pp"])}</b></div><p class="sub" style="font-size:12.5px;margin-top:4px">재료 한 봉지를 다 쓰지 않으니, 상품 용량 가운데 이번에 쓰는 양만큼만 가격을 나눠 1인분으로 어림했어요. 집에 있는 양념값은 빼고 셌어요.</p>'
            if m.get('kit_it') and m.get('cost'):
                h += f'<div class="vs"><div class="best"><small>직접 해 먹기</small><b>{won(m["cost"])}</b></div><div><small>밀키트로 사면</small><b>{won(m["kit_it"]["p"])}</b></div></div>'
            got = [i for i in m['ing'] if i.get('it')]
            if got:
                first = got[0]['it']['l']
                h += '<p class="sub" style="font-size:12.5px;margin-top:6px">사진이나 가격을 누르면 그 재료 상품(쿠팡)으로 바로 가요. 가격은 오늘 확인한 값이에요.</p>'
        if m.get('kit_it'):
            k = m['kit_it']
            h += (f'<a class="{AB} ab-line w100" style="margin-top:8px" href="{E(k["l"])}" target="_blank" rel="sponsored nofollow noopener">'
                  f'{E(m["n"])} 밀키트 {won(k["p"])}<span class="adt">광고</span></a>')
        R = m.get('rx')
        if R and R.get('steps'):
            _RH = (m.get('rel') or {}).get('h', {})
            h += f'<h3>{E(_RH.get("steps") or "만드는 법")} · {len(R["steps"])}단계 · 약 {m["t"]}분</h3>'
            if R.get('intro'):
                h += f'<p class="rxi">{E(R["intro"])}</p>'
            h += '<ol class="rx">' + ''.join(
                f'<li><span class="rxe" aria-hidden="true">{E(st.get("e", "🍳"))}<i>{n}</i></span><div><b>{E(st["t"])}</b>'
                + (f'<em class="rxf">{E(st["fire"])}</em>' if st.get('fire') else '') + (f'<em class="rxm">⏱ {st["m"]}분</em>' if st.get('m') else '')
                + f'<p>{E(st["d"])}</p>' + (f'<p class="rxt">💡 {E(st["tip"])}</p>' if st.get('tip') else '') + '</div></li>'
                for n, st in enumerate(R['steps'], 1)) + '</ol>'
            h += mvideos(m)
            if R.get('tips'):
                h += f'<h3>{E(_RH.get("tips") or "맛있게 만드는 요령")}</h3><ul class="rxl">' + ''.join(f'<li>{E(t)}</li>' for t in R['tips']) + '</ul>'
            if R.get('fail'):
                h += '<h3>이럴 땐 이렇게</h3><dl class="rxq">' + ''.join(f'<dt>😥 {E(a)}</dt><dd>{E(b)}</dd>' for a, b in R['fail']) + '</dl>'
            if R.get('swap'):
                h += '<h3>재료가 없으면</h3><ul class="rxl">' + ''.join(f'<li><b>{E(a)}</b> 대신 {E(b)}</li>' for a, b in R['swap']) + '</ul>'
            if R.get('keep'):
                h += f'<p class="rxk">🧊 {E(_RH["keep"] + " · ") if _RH.get("keep") else "남으면 · "}{E(R["keep"])}</p>'
        elif m['steps']:
            h += f'<h3>만드는 순서 · {m["t"]}분</h3><ol class="steps">' + ''.join(f'<li>{E(s)}</li>' for s in m['steps']) + '</ol>'
        if not h:
            h = '<p class="sub" style="margin-top:12px">이 메뉴는 집에서 만들기보다 배달·포장이 나아요. 위 \'특가·포장\'을 눌러 보세요.</p>'
        if not (R and R.get('steps')):   # 배달 메뉴도 집에서 만드는 영상이 있으면 보여 줘요
            h += mvideos(m)
        return h

    def long_html(m):
        """메뉴 쪽 아래 자세한 설명: 어떤 음식·재료 고르는 법·응용·곁들이기·자주 묻는 질문 (data/menus/rx.json)"""
        R = m.get('rx') or {}
        nm = re.sub(r'\s*\+.*$', '', m['n'])
        h = ''
        if R.get('about'):
            h += f'<section class="sec lx"><h2>{E(nm)}, 이런 음식이에요</h2>' + ''.join(f'<p>{E(t)}</p>' for t in R['about']) + '</section>'
        if R.get('ingnote'):
            _sc = (m.get('rel') or {}).get('h', {}).get('sauce')
            h += '<section class="sec lx"><h2>재료 고르는 법</h2><dl class="rxq">' + ''.join(f'<dt>🥕 {E(_sc[1] if _sc and a == _sc[0] else a)}</dt><dd>{E(b)}</dd>' for a, b in R['ingnote']) + '</dl>' + (f'<h3>장보기 요령</h3><p>{E(R["buy"])}</p>' if R.get('buy') else '') + '</section>'
        if R.get('var'):
            h += f'<section class="sec lx"><h2>{E(nm)} 이렇게도 만들어요</h2><dl class="rxq">' + ''.join(f'<dt>🍳 {E(((m.get("rel") or {}).get("h", {}).get("var") or {}).get(a, a))}</dt><dd>{E(b)}</dd>' for a, b in R['var']) + '</dl></section>'
        if R.get('more'):
            h += f'<section class="sec lx"><h2>{E(nm)} 더 알아 두면 좋은 것</h2>' + ''.join(f'<h3>{E(a)}</h3><p>{E(b)}</p>' for a, b in R['more']) + '</section>'
        if R.get('pair'):
            h += '<section class="sec lx"><h2>같이 먹으면 좋은 것</h2><ul class="rxl">' + ''.join(f'<li>{E(t)}</li>' for t in R['pair']) + '</ul></section>'
        if R.get('faq'):
            h += f'<section class="sec lx" id="faq"><h2>{E(nm)} 자주 묻는 질문</h2><dl class="rxq">' + ''.join(f'<dt>Q. {E(a)}</dt><dd>{E(b)}</dd>' for a, b in R['faq']) + '</dl></section>'
        return h

    def menu_ld(m):
        R = m.get('rx') or {}
        if not R.get('steps'):   # 배달 메뉴 등 만드는 법이 없으면 FAQ만
            return [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': a, 'acceptedAnswer': {'@type': 'Answer', 'text': b}} for a, b in R['faq']]}] if R.get('faq') else []
        nm = re.sub(r'\s*\+.*$', '', m['n'])
        _p = mphoto(m)
        rec = {'@context': 'https://schema.org', '@type': 'Recipe', 'name': nm, 'description': R.get('intro') or m['why'],
               'recipeYield': m['sv'], 'totalTime': f'PT{m["t"]}M', 'recipeCategory': '아침·점심·저녁', 'recipeCuisine': '가정식',
               'recipeIngredient': [f'{i["n"]} {i["q"]}' for i in m['ing']],
               'recipeInstructions': [{'@type': 'HowToStep', 'name': st['t'], 'text': st['d']} for st in R['steps']],
               'author': {'@type': 'Organization', 'name': '내시간에'}}
        if _p:
            rec['image'] = [_p['i']]
        out = [rec]
        if R.get('faq'):
            out.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': a, 'acceptedAnswer': {'@type': 'Answer', 'text': b}} for a, b in R['faq']]})
        return out

    def deal_html(m):

        rows = m['toss'] or coupons
        h = '<h3>오늘 토스 선착순 특가</h3>'
        if rows:
            h += '<p class="sub" style="font-size:13px">토스쇼핑 선착순 특가 중 이 메뉴와 맞는 상품이에요. 가격은 토스에서 확인할 수 있어요.</p>'
            for x in rows:
                im = f'<img src="{E(x["i"])}" alt="" loading="lazy">' if x['i'] else f'<img src="{img("🎟️")}" alt="">'
                h += (f'<div class="dl">{im}<div><b>{E(x["n"])}</b><span class="sub" style="font-size:12.5px">토스쇼핑 선착순 · 오늘 자정까지</span></div>'
                      f'<a class="{ABS}" href="{E(x["l"])}" target="_blank" rel="sponsored nofollow noopener">토스에서 보기<span class="adt">광고</span></a></div>')
        else:
            h += '<p class="sub" style="font-size:13px">오늘은 이 메뉴와 맞는 토스 특가가 없어요.</p>'
        if m.get('kit_it'):
            k = m['kit_it']
            h += (f'<h3>배달 대신 밀키트로</h3><div class="dl"><img src="{E(k["i"]) or img(m["e"])}" alt="" loading="lazy"><div><b>{E(k["n"])}</b>'
                  f'<span class="sub" style="font-size:12.5px">쿠팡{" 로켓배송" if k["r"] else ""} · {won(k["p"])}</span></div>'
                  f'<a class="{ABS}" href="{E(k["l"])}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기<span class="adt">광고</span></a></div>')
        return h

    def out_html(m):
        g = m.get('gp')
        if not g:
            return ('<p class="sub" style="margin-top:12px">이 메뉴는 착한가격업소 메뉴 자료가 아직 적어요. '
                    f'<a href="{E(url_path("착한가격업소"))}">동네 착한가격 가게 보기</a></p>')
        return (f'<h3>착한가격업소 {E(g["name"])} 가격</h3><div class="gp"><img src="{img("📍")}" alt=""><div style="flex:1">'
                f'<b>전국 {g["cnt"]:,}곳 · 가장 저렴한 곳 {won(g["min"])}</b><div class="sub">가운데 값 {won(g["med"])} · 행정안전부 지정 착한가격업소</div></div></div>'
                f'<a class="{AB} ab-line w100" href="{E(g["url"])}">우리 동네 {E(g["name"])} 저렴한 집 보기</a>'
                '<p class="sub" style="font-size:12.5px;margin-top:8px">가격은 지자체 조사 기준이라 지금과 다를 수 있어요. 가기 전에 영업 여부를 확인하세요.</p>')

    def detail(m, tab):
        T = [('home', '집밥'), ('deli', '특가·포장'), ('out', '나가서')]
        ix = [t for t, _ in T].index(tab)
        h = (f'<div class="dh"><img src="{E(mimg(m))}" alt="{E(m["n"])}" width="56" height="56" referrerpolicy="no-referrer" style="object-fit:cover;border-radius:10px"><div><h2>{E(m["n"])}</h2><p class="sub">{E(m["why"])}</p></div></div>'
             f'<div class="{SEG}" id="tabs" style="--segment-count:3;--segment-index:{ix};margin:14px 0 4px"><div class="seed-segmented-control__indicator"></div>'
             + ''.join(f'<button class="seed-segmented-control__item" data-t="{t}"{" data-checked" if t == tab else ""}>{l}</button>' for t, l in T) + '</div>')
        h += {'home': shop_html, 'deli': deal_html, 'out': out_html}[tab](m)
        return h

    def chips(k, opts, on):
        return f'<div class="row" data-k="{k}">' + ''.join(
            f'<button class="{CH}" data-v="{v}"{" data-checked" if v == on else ""}><span class="{CL}">{l}</span></button>' for v, l in opts) + '</div>'

    MENUH = (load_live().get('menu') or {})
    _cph = H.get('cp_href') or (lambda kw: 'https://www.coupang.com/np/search?q=' + quote(kw))

    def tool_html(m):
        """인쇄용 보기 · 장보기 목록 복사 · 메모(이 기기에만 저장)"""
        if not m['ing']:
            return ''
        nm = re.sub(r'\s*\+.*$', '', m['n'])
        lst = f"{nm} {m['sv']} 장보기 목록\n" + '\n'.join(f"- {i['n']} {i['q']}" for i in m['ing']) + (('\n양념: ' + ', '.join(f'{a} {b}' for a, b in seas_from_rx(m))) if seas_from_rx(m) else '') + f"\n(내시간에 {m['url']})"
        return (f'<section class="sec mtool" id="tool"><h2>장보기 목록·메모</h2><p class="sub">장보러 갈 때 휴대폰에 붙여 넣거나, 종이로 뽑아 냉장고에 붙여 두세요.</p>'
                f'<div class="row" style="margin-top:12px"><button type="button" class="{ABS}" id="tcopy" data-t="{E(lst)}">장보기 목록 복사</button>'
                f'<button type="button" class="{ABS}" id="tprint">인쇄용 보기</button></div><p class="sub" id="tmsg" style="font-size:12.5px;margin-top:6px" aria-live="polite"></p>'
                f'<h3>내 메모</h3><textarea id="tmemo" data-k="nsg-memo:{E(m["id"])}" rows="3" placeholder="예) 고춧가루는 반만, 두부 2모" style="width:100%;box-sizing:border-box;padding:10px;border:1px solid #DDD;border-radius:8px;font:inherit;font-size:14.5px;background:#fff;color:#111"></textarea>'
                '<p class="sub" style="font-size:12px;margin-top:4px">메모는 이 기기의 브라우저에만 저장돼요. 서버로 보내지 않아요.</p>'
                '<script>(function(){var c=document.getElementById("tcopy"),p=document.getElementById("tprint"),t=document.getElementById("tmemo"),g=document.getElementById("tmsg");'
                'function say(x){if(g)g.textContent=x}'
                'if(c)c.addEventListener("click",function(){var s=c.getAttribute("data-t");function old(){try{var a=document.createElement("textarea");a.value=s;document.body.appendChild(a);a.select();document.execCommand("copy");document.body.removeChild(a);say("장보기 목록을 복사했어요.")}catch(e){say("복사가 안 되는 브라우저예요. 목록을 길게 눌러 복사해 주세요.")}}'
                'try{if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(s).then(function(){say("장보기 목록을 복사했어요.")},old)}else old()}catch(e){old()}});'
                'if(p)p.addEventListener("click",function(){try{window.print()}catch(e){}});'
                'if(t){var k=t.getAttribute("data-k");try{t.value=localStorage.getItem(k)||""}catch(e){}var w;t.addEventListener("input",function(){clearTimeout(w);w=setTimeout(function(){try{localStorage.setItem(k,t.value);say("메모를 저장했어요.")}catch(e){say("이 브라우저에서는 메모를 저장할 수 없어요.")}},400)})}'
                '})()</script></section>')

    def prod_list(m):
        """이 메뉴 관련 상품 4개: 밀키트·완제품(메뉴 이름 검색) → 밀키트 검색 → 재료 상품"""
        nm = re.sub(r'\s*\+.*$', '', m['n'])
        core = nm.replace(' ', '')
        out, seen = [], set()
        for kw in (nm, m.get('kit') or ''):
            for r in ((MENUH.get(kw) or {}).get('items') or []):
                if r.get('i') and r.get('l', '').startswith('https://link.coupang.com/') and core in r['n'].replace(' ', '') and not PET.search(r['n']) and r['id'] not in seen:
                    seen.add(r['id']); out.append({'n': r['n'][:60], 'p': r['p'], 'l': r['l'], 'i': r['i'], 't': '완제품·밀키트'})
        for i in m['ing']:
            it = i.get('it')
            if it and it.get('i') and it['l'] not in seen:
                seen.add(it['l']); out.append(dict(it, t='재료'))
        out = out[:4]
        _p = mphoto(m)
        while len(out) < 4:   # 상품 사진이 모자라면 쿠팡 검색 카드(메뉴 실물 사진)로 채워요
            kw = [f'{nm} 밀키트', f'{nm} 간편식', f'{nm} 재료', f'{nm}'][len(out)]
            out.append({'n': f"쿠팡에서 '{kw}' 찾아보기", 'p': 0, 'l': _cph(kw), 'i': (_p or {}).get('i') or img(m['e']), 't': '검색'})
        return out

    def prod_html(m):
        L = prod_list(m)
        nm = re.sub(r'\s*\+.*$', '', m['n'])
        return (f'<section class="sec rprod"><h2>{E(nm)} 관련 상품</h2><p class="sub">직접 만들기 번거로운 날 쓰기 좋은 밀키트·완제품과 재료예요. 사진을 누르면 쿠팡으로 가요.</p><div class="pgr">'
                + ''.join(f'<a class="pgc" href="{E(x["l"])}" target="_blank" rel="sponsored nofollow noopener"><span class="pgi"><img src="{E(x["i"])}" alt="{E(x["n"])}" loading="lazy" referrerpolicy="no-referrer"></span>'
                          f'<small>{E(x["t"])}</small><b>{E(x["n"])}</b><span class="pgp">{won(x["p"]) if x["p"] else "가격 보기"}<span class="adt">광고</span></span></a>' for x in L)
                + '</div><p class="sub" style="font-size:12px;margin-top:8px">가격은 오늘 확인한 값이에요. 판매처에서 바뀔 수 있으니 구매 전에 확인하세요.</p></section>')

    def same_list(m):
        """같은 재료로 만드는 메뉴: 겹치는 재료가 많은 순"""
        mine = set(m['tags']) - {'밥·쌀'}
        if not mine:
            return []
        sc = []
        for y in menus:
            if y['id'] == m['id'] or not y['ing']:
                continue
            both = [t for t in y['tags'] if t in mine]
            if both:
                sc.append((len(both), -len(set(y['tags']) - mine), y['id'], y, both))
        sc.sort(key=lambda z: (-z[0], -z[1], z[2]))
        return [(y, both) for _, _, _, y, both in sc[:6]]

    def same_html(m, L):
        if not L:
            return ''
        nm = re.sub(r'\s*\+.*$', '', m['n'])
        h = f'<section class="sec"><h2>같은 재료로 만드는 메뉴</h2><p class="sub">{E(nm)} 재료가 남았다면 이 메뉴에 쓰세요. 겹치는 재료가 많은 순서예요.</p>'
        for y, both in L:
            h += card(y).replace('<span class="why">', f'<span class="why">같은 재료 {E("·".join(both))} · ', 1)
        return h + '</section>'

    # 미리 그려 둔 HTML (JS가 이걸 갈아 끼워요) — 메뉴별 세 칸
    pre = {m['id']: {t: detail(m, t) for t in ('home', 'deli', 'out')} for m in menus}
    lite = [{k: m[k] for k in ('id', 'n', 'e', 'meal', 'who', 'how', 'w', 't', 'why', 'sv')} | {'c': m.get('cost'), 'cf': m['cost_full'],
             'g': (m['gp'] or {}).get('min'), 'ni': sum(1 for i in m['ing'] if i.get('it')),
             'fl': next((i['it']['l'] for i in m['ing'] if i.get('it')), ''), 'kp': (m.get('kit_it') or {}).get('p'),
             'kl': (m.get('kit_it') or {}).get('l', ''), 'gu': (m['gp'] or {}).get('url', ''), 'tl': (m['toss'][0]['l'] if m['toss'] else '')} for m in menus]

    _o = os.path.join(H['OUT'], 'menu'); os.makedirs(_o, exist_ok=True)
    json.dump(pre, open(os.path.join(_o, 'pre.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    hour = NOW.hour
    meal0 = 'breakfast' if 5 <= hour < 10 else ('lunch' if hour < 15 else 'dinner')
    ML = {'breakfast': '아침', 'lunch': '점심', 'dinner': '저녁'}
    first3 = pick(menus, {'meal': meal0, 'who': 2, 'how': 'home'}, 3)
    m0 = first3[0]

    def app_page(path, h1, desc_t, f, title):
        f = dict(f)
        meal = f.get('meal', meal0)
        L = pick(menus, dict(f, meal=meal) if 'meal' not in f else f, 3, path)
        m1 = L[0]
        tab = {'deli': 'deli', 'out': 'out'}.get(f.get('how'), 'home')
        seg = (f'<div class="{SEG}" style="--segment-count:3;--segment-index:{["breakfast", "lunch", "dinner"].index(meal)};max-width:300px" data-k="meal">'
               '<div class="seed-segmented-control__indicator"></div>'
               + ''.join(f'<button class="seed-segmented-control__item" data-v="{v}"{" data-checked" if meal == v else ""}>{ML[v]}</button>' for v in ('breakfast', 'lunch', 'dinner')) + '</div>')
        body = (f'<div class="mn"><section class="hero" style="padding-bottom:0">{seg}<h1 id="h1">{E(h1)}</h1>'
                f'<div class="row" style="margin:8px 0 2px">{badge(date_s)}{badge("겨울" if SEASON == "cold" else ("여름" if SEASON == "hot" else "오늘"))}</div>'
                f'<p class="sub">{E(desc_t)} 누가·어떻게 먹을지 고르면 메뉴 3개를 바로 골라 드려요. 집밥이면 재료와 오늘 쿠팡 가격, 나가서 먹으면 착한가격 가게 값까지 보여 드려요.</p>'
                f'<p class="ad">{E(AD_NOTE)}</p></section>'
                '<section class="sec" id="ask"><h3 style="margin-top:0">누가 먹어요?</h3>'
                + chips('who', [('1', '혼자'), ('2', '둘이'), ('4', '가족 3~4명')], str(f.get('who', 2)))
                + '<h3>어떻게 먹어요?</h3>' + chips('how', [('home', '집밥'), ('quick', '간단히'), ('deli', '배달·포장'), ('out', '나가서')], f.get('how', 'home'))
                + '<p class="sub" style="font-size:13px;margin-top:14px">고르면 바로 아래 추천이 바뀌어요.</p></section>'
                f'<section class="sec" id="res"><h2 id="res-t">오늘 추천 메뉴 3개</h2><p class="sub">메뉴를 누르면 장보기·특가·근처 가게가 나와요.</p>'
                f'<div id="cards">{"".join(card(m, i == 0, False) for i, m in enumerate(L))}</div>'
                f'<button class="{AB} ab-line w100" id="again">다른 메뉴 3개</button></section>'
                f'<section class="sec" id="detail">{detail(m1, tab)}</section>'
                '<section class="sec"><h2>메뉴 전체 보기</h2><p class="sub">메뉴마다 재료와 오늘 가격을 따로 정리했어요.</p><div class="tags" style="margin-top:12px">'
                + ''.join(f'<a href="{E(m["url"])}">{E(m["n"])}</a>' for m in menus) + '</div></section>'
                '<section class="sec"><h2>상황별 메뉴</h2><div class="tags" style="margin-top:10px">'
                + ''.join(f'<a href="{E(url_path("메뉴추천", s))}">{E(t)}</a>' for s, t, _, _ in SCEN) + '</div></section>'
                + LIC +
                bar_html(m1, tab) + '</div>'
                f'<script>window.MN={json.dumps(lite, ensure_ascii=False, separators=(",", ":"))};'
                f'window.MNF={json.dumps(dict(f, meal=meal, tab=tab, first=[m["id"] for m in L]), ensure_ascii=False)};window.MNS="{SEASON}";window.MND="{TODAY.isoformat()}"</script>'
                '<script src="/menu/menu.js?v=2" defer></script>')
        return page(title, desc_t + ' · ' + ', '.join(m['n'] for m in L) + ' 등 오늘 추천 메뉴와 재료비, 착한가격 가게 값을 한 번에 보여 드려요.',
                    path, body, [('홈', '/'), ('아침·점심·저녁 메뉴', url_path('메뉴추천'))] + ([(h1, path)] if path != url_path('메뉴추천') else []),
                    extra_head=CSS)

    p = url_path('메뉴추천')
    write(p, app_page(p, '오늘 ' + ML[meal0] + ' 뭐 먹지?', '오늘 아침·점심·저녁 메뉴 고민될 때.', {},
                      f'오늘 아침·점심·저녁 메뉴 추천 ({TODAY.month}/{TODAY.day}) - 1인분 재료비·영상 레시피 | 내시간에'))
    urls.append(p)
    for slug, t, d, f in SCEN:
        p = url_path('메뉴추천', slug)
        write(p, app_page(p, t, d + '.', f, f'{t} ({TODAY.month}/{TODAY.day}) - 오늘 고른 메뉴 3개와 재료비 | 내시간에'))
        urls.append(p)

    # 메뉴별 쪽 (검색: '김치찌개 재료', '김치찌개 2인분 재료비')
    for m in menus:
        _same = same_list(m)
        _sid = {x['id'] for x, _ in _same}
        rel = [BYID[x['id']] for x in pick([y for y in menus if y['id'] != m['id'] and y['id'] not in _sid], {'meal': m['meal'][0], 'how': m['how'][0]}, 6, m['id'])]
        _mp = mphoto(m)
        body = ((f'<figure style="margin:0 0 14px;border-radius:18px;overflow:hidden;position:relative"><img src="{E(_mp["i"])}" alt="{E(m["n"])}" referrerpolicy="no-referrer" style="width:100%;height:300px;object-fit:cover;display:block"><figcaption style="position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.55);color:#e6e6f0;padding:2px 8px;border-radius:6px"><a href="{E(_mp.get("u") or _mp["i"])}" target="_blank" rel="noopener">사진 {E(_mp["cr"])}</a></figcaption></figure>' if _mp else '') + f'<div class="mn"><section class="hero" style="padding-bottom:0"><div class="dh"><img src="{img(m["e"])}" alt="" width="56" height="56">'
                f'<div><h1 style="margin:0">{E(m["n"])} {"재료·장보기" if m["steps"] else "추천"}</h1><p class="sub">{E(m["why"])}</p></div></div>'
                f'<div class="row" style="margin:10px 0 2px">{badge("난이도 " + m["lv"], "bdg-b")}{badge(date_s + " 가격")}{badge(m["sv"]) if m["steps"] else ""}{badge(str(m["t"]) + "분") if m["t"] else ""}</div>'
                f'<p class="sub" style="font-size:12.5px;margin-top:6px">{E(LV_NOTE)}</p>'
                f'<p class="ad">{E(AD_NOTE)}</p></section>'
                f'<section class="sec">{shop_html(m)}</section>'
                + tool_html(m) + prod_html(m) +
                (f'<section class="sec">{deal_html(m)}</section>' if (m['toss'] or coupons or m.get('kit_it')) else '') +
                f'<section class="sec">{out_html(m)}</section>'
                + long_html(m)
                + same_html(m, _same) +
                '<section class="sec"><h2>같이 보면 좋은 메뉴</h2>' + ''.join(card(r) for r in rel) + '</section>'
                f'<section class="sec"><a class="{AB} ab-line w100" style="margin-top:0" href="{E(url_path("메뉴추천"))}">다른 메뉴 추천받기</a></section>'
                + LIC + bar_html(m) + '</div>')
        cost = f" {m['sv']} 재료비 {'약 ' if not m['cost_full'] else ''}{won(m['cost'])}" if m.get('cost') else ''
        _top = [k.replace(m['rel'].get('core', ''), '', 1) for k in m['rel'].get('top') or []]
        _nm = re.sub(r'\s*\+.*$', '', m['n'])
        if m.get('rx') and m['rx'].get('about'):   # 자세한 글이 있는 메뉴: 연관 검색어 1~2개를 제목에
            title = f"{_nm} {'·'.join(_top) if _top else '만드는 법'} - 재료·1인분 재료비·영상 | 내시간에"
        else:
            title = (f"{m['n']} 재료{cost} - 장보기 목록·만드는 순서 | 내시간에" if m['steps'] else f"{m['n']} 추천 - 오늘 특가·밀키트 | 내시간에")
        desc = (f"{m['n']} {m['sv']} 재료 {', '.join(i['n'] for i in m['ing'])}." + (f" 오늘 쿠팡 가격으로 재료비{' 약' if not m['cost_full'] else ''} {won(m['cost'])}." if m.get('cost') else '')
                + (f" 착한가격업소 {m['gp']['name']} 가장 저렴한 곳 {won(m['gp']['min'])}." if m.get('gp') else '') + ' 만드는 순서까지 정리했어요.')
        write(m['url'], page(title, desc, m['url'], body + (_MPH.VIDEO_JS if (_MPH and m['n'] in (_MV or {})) else ''), [('홈', '/'), ('아침·점심·저녁 메뉴', url_path('메뉴추천')), (m['n'], m['url'])], jsonld=menu_ld(m), extra_head=CSS + (('<style>' + _MPH.VIDEO_CSS + '</style>') if (_MPH and m['n'] in (_MV or {})) else '')))
        urls.append(m['url'])
    urls += build_ingredients(H, menus, card)
    print(f'아침·점심·저녁 메뉴: 메뉴 {len(menus)}개 · 재료 가격 {sum(1 for m in menus for i in m["ing"] if i.get("it"))}/{sum(1 for m in menus for i in m["ing"] if i["k"])} · 페이지 {len(urls)}쪽')
    return urls



_KWA = None
_BAD = re.compile(r'팬$|냄비|밀키트|컵라면|소스$|만들기|끓이는법|끓이기|정수기|무전기|무전원|쌀국수|육수$|맛집|창업|가격|시세|kg|KG|효능|칼로리|다이어트|원산지|택배|도매|쇼핑|판매|파는곳|구입|브랜드|기계|칼$|채칼|모래|가루|전분|과자|빵$|샵|집$|체인|프랜차이즈|사료|알레르기|부작용|효과')


def ing_related(name):
    """네이버 연관 검색어(data/keywords/all.json)에서 이 재료로 시작하는 말 — (손질·보관 정보, 많이 찾는 요리). 검색량은 순서 정하는 데만 써요."""
    global _KWA
    if _KWA is None:
        try:
            _KWA = json.load(open(os.path.join(ROOT, 'data', 'keywords', 'all.json'), encoding='utf-8')).get('k') or {}
        except Exception:
            _KWA = {}
    vol = lambda k: sum(x if isinstance(x, int) else 5 for x in _KWA[k][:2])
    ks = sorted([k for k in _KWA if k.startswith(name) and len(k) > len(name) and not _BAD.search(k)], key=lambda k: -vol(k))
    info = [k for k in ks if re.search(r'보관|손질|고르는|냉동|삶|데치|유통기한|씻|세척|해동|껍질|싹', k[len(name):]) and not re.search(r'냉장고|보관함|보관통|보관용기|중고|냉동고|해동지', k)][:6]
    _CK = r'(탕|조림|볶음|채볶음|전|국|찌개|찜|무침|요리|밥|말이|죽|튀김|샐러드|구이|덮밥|김밥|떡볶이|만두|나물|장조림|생채|피클|라면|스프|수프|볶음밥|부침|고로케|옹심이|채전|김치|말랭이)'
    dish = []
    for k in ks:
        r = k[len(name):]
        if k in info or len(r) > 5 or not re.match(_CK, r) or r.endswith('레시피') or '냉장고' in r:
            continue
        dish.append(k)
        if len(dish) >= 8:
            break
    return [name + ' ' + k[len(name):] for k in info], [(k, k) for k in dish]


_IV = None


def ing_videos(name):
    global _IV
    if _IV is None:
        _IV = {}
        fp = os.path.join(ROOT, 'data', 'ingredient_videos.tsv')
        if os.path.exists(fp):
            for ln in open(fp, encoding='utf-8'):
                c = ln.rstrip('\n').split('\t')
                if len(c) > 1:
                    _IV[c[0]] = [[x.split('|')[0], x.split('|', 4)[4], int(x.split('|')[1]), x.split('|')[3], x.split('|')[2]] for x in c[1:] if x.count('|') >= 4]
    return _IV.get(name) or []


def _sents(t):
    return [x.strip() for x in re.split(r'(?<=요\.)\s+|(?<=[다요]\.)\s+', t or '') if x.strip()]


def ing_usage(key, d, m):
    """메뉴 만드는 법(rx.json) 가운데 이 재료가 나오는 문장 — 우리 글에서 뽑아요"""
    R = m.get('rx') or {}
    pool = []
    for st in R.get('steps') or []:
        pool += _sents(st.get('d')) + _sents(st.get('tip'))
    pool += [t for x in R.get('tips') or [] for t in _sents(x)]
    pool += [t for a, b in (R.get('more') or []) for t in _sents(b)]
    rx = re.compile(d.get('urx') or d['rx'])
    hit = []
    for t in pool:
        if rx.search(t) and t not in hit and len(t) < 160:
            hit.append(t)
        if len(hit) >= 2:
            break
    return hit


def jo(w, a, b):
    """받침 있으면 a, 없으면 b (감자가 / 당근이)"""
    c = w[-1]
    return a if ('가' <= c <= '힣' and (ord(c) - 0xAC00) % 28) else b


def build_ingredients(H, menus, card):
    E, url_path, page, write = H['E'], H['url_path'], H['page'], H['write']
    D = idict()
    if not D:
        return []
    import html as _h
    urls, used = [], {}
    mphoto(menus[0])
    PH = _MPH
    def iphoto(k):
        return PH.photo(ROOT, 'j:' + k) if PH else None
    uses = {k: [m for m in menus if any(ing_key(i['n']) == k for i in m['ing'])] for k in D}
    names = list(D)
    for k, d in D.items():
        path = url_path('메뉴추천', '재료', k)
        rel, dish = ing_related(k); used[k] = {'info': rel, 'dish': [x for x, _ in dish]}
        ms = uses[k]
        ph = iphoto(k)
        vs = ing_videos(k)
        qty = []
        for m in ms:
            q = next((i['q'] for i in m['ing'] if ing_key(i['n']) == k), '')
            qty.append((m, q))
        head = (f'<figure style="margin:0 0 14px;border-radius:18px;overflow:hidden;position:relative"><img src="{E(ph["i"])}" alt="{E(k)}" referrerpolicy="no-referrer" style="width:100%;height:280px;object-fit:cover;display:block"><figcaption style="position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.55);color:#e6e6f0;padding:2px 8px;border-radius:6px"><a href="{E(ph.get("u") or ph["i"])}" target="_blank" rel="noopener">사진 {E(ph["cr"])}</a></figcaption></figure>' if ph else '')
        _mid = {m['id'] for m in menus}
        kwl = ('<p class="sub" style="font-size:13px;margin-top:8px">많이 찾는 ' + E(k) + ' 요리: ' + ', '.join((f'<a href="{E(url_path("메뉴추천", raw))}">{E(sp)}</a>' if raw in _mid else E(sp)) for sp, raw in dish) + '</p>') if dish else ''
        body = (head + '<div class="mn"><section class="hero" style="padding-bottom:0">'
                f'<h1>{E(k)} 손질법·보관법·고르는 법</h1><p class="sub">{E(d["about"][0])}</p>'
                f'<div class="row" style="margin:10px 0 2px">{badge("제철 " + d["season"])}{badge(f"이 재료가 들어가는 메뉴 {len(ms)}개", "bdg-b") if ms else ""}</div>{kwl}</section>'
                f'<section class="sec lx"><h2>{E(k)}, 이런 재료예요</h2>' + ''.join(f'<p>{E(t)}</p>' for t in d['about'][1:]) + (f'<p>{E(d["amt"])}</p>' if d.get('amt') else '') + '</section>'
                f'<section class="sec lx"><h2>{E(k)} 고르는 법</h2><ul class="rxl">' + ''.join(f'<li>{E(t)}</li>' for t in d['pick']) + '</ul>'
                + (f'<h3>장보기 요령</h3><p>{E(d["buy"])}</p>' if d.get('buy') else '') + '</section>'
                f'<section class="sec lx"><h2>{E(k)} 손질법</h2>' + ''.join(f'<h3>{E(a)}</h3><p>{E(b)}</p>' for a, b in d['prep'])
                + ((f'<h3 id="v">▶ {E(k)} 손질·보관 영상 {len(vs)}개</h3>' + PH.video_cards(vs, k) + '<p class="sub" style="font-size:12.5px">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요.</p>') if (vs and PH) else '') + '</section>'
                f'<section class="sec lx"><h2>{E(k)} 보관법</h2>' + ''.join(f'<h3>{E(a)}</h3><p>{E(b)}</p>' for a, b in d['keep']) + '</section>'
                f'<section class="sec lx"><h2>{E(k)} 맛있게 쓰는 요령</h2><ul class="rxl">' + ''.join(f'<li>{E(t)}</li>' for t in d['tips']) + '</ul>'
                + '<h3>이럴 땐 이렇게</h3><dl class="rxq">' + ''.join(f'<dt>😥 {E(a)}</dt><dd>{E(b)}</dd>' for a, b in d['mis']) + '</dl>'
                + f'<h3>{E(k + jo(k, "이", "가"))} 없을 때</h3><p>{E(d["swap"])}</p></section>')
        if d.get('more'):
            body += f'<section class="sec lx"><h2>{E(k)} 더 알아 두면 좋은 것</h2>' + ''.join(f'<h3>{E(a)}</h3><p>{E(b)}</p>' for a, b in d['more']) + '</section>'
        use_rows = [(m, q, ing_usage(k, d, m)) for m, q in qty]
        use_rows = [x for x in use_rows if x[2]] + [x for x in use_rows if not x[2]]
        _in = {m['id'] for m in ms}
        use_rows += [(m, '', t) for m in menus if m['id'] not in _in for t in [ing_usage(k, d, m)] if t]   # 재료표엔 없지만 만드는 법에 나오는 메뉴
        if use_rows:
            body += (f'<section class="sec lx"><h2>메뉴별로 {E(k)} 이렇게 써요</h2><p>내시간에 메뉴 만드는 법에서 {E(k + jo(k, "이", "가"))} 나오는 부분만 모았어요. 메뉴마다 쓰는 양과 넣는 때가 달라요.</p>'
                     + ''.join(f'<h3><a href="{E(m["url"])}">{E(re.sub(r"\s*\+.*$", "", m["n"]))}</a> · {E(m["sv"])} {E(q)}</h3>' + ''.join(f'<p>{E(t)}</p>' for t in ts) for m, q, ts in use_rows[:16] if ts or q)
                     + '</section>')
            body += f'<section class="sec"><h2>{E(k)} 들어가는 메뉴</h2><p class="sub">재료비와 만드는 법을 메뉴마다 정리했어요.</p>' + ''.join(card(m) for m in ms[:12]) + '</section>'
        body += (f'<section class="sec lx" id="faq"><h2>{E(k)} 자주 묻는 질문</h2><dl class="rxq">' + ''.join(f'<dt>Q. {E(a)}</dt><dd>{E(b)}</dd>' for a, b in d['faq']) + '</dl></section>'
                 '<section class="sec"><h2>다른 재료 손질·보관법</h2><div class="tags" style="margin-top:10px">'
                 + ''.join(f'<a href="{E(url_path("메뉴추천", "재료", x))}">{E(x)}</a>' for x in names if x != k) + '</div></section>'
                 f'<section class="sec"><a class="{AB} ab-line w100" style="margin-top:0" href="{E(url_path("메뉴추천"))}#i">냉장고 재료로 메뉴 찾기</a></section>'
                 + LIC + '</div>')
        _top = [x.replace(k, '', 1).strip() for x, _ in dish[:2]]
        title = f"{k} 보관법·손질법·고르는 법" + (f" - {k}{_top[0]}·{_top[1]}까지" if len(_top) == 2 else '') + ' | 내시간에'
        desc = f"{k} 고르는 법, 손질법, 냉장·냉동·실온 보관법과 자주 하는 실수까지 정리했어요." + (f" {k}{jo(k, "이", "가")} 들어가는 메뉴 {len(ms)}개의 재료비와 만드는 법도 함께 봐요." if ms else '')
        ld = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': a, 'acceptedAnswer': {'@type': 'Answer', 'text': b}} for a, b in d['faq']]}]
        vj = (PH.VIDEO_JS if (vs and PH) else '')
        write(path, page(title, desc, path, body + vj, [('홈', '/'), ('아침·점심·저녁 메뉴', url_path('메뉴추천')), ('재료 사전', url_path('메뉴추천', '재료')), (k, path)], jsonld=ld,
                         extra_head=CSS + (('<style>' + PH.VIDEO_CSS + '</style>') if (vs and PH) else '')))
        urls.append(path)
    # 재료 사전 첫 쪽
    path = url_path('메뉴추천', '재료')
    grid = ''.join(f'<a class="pgc" href="{E(url_path("메뉴추천", "재료", k))}"><span class="pgi"><img src="{E((iphoto(k) or {}).get("i") or "")}" alt="{E(k)}" loading="lazy" referrerpolicy="no-referrer"></span><b>{E(k)}</b><small>들어가는 메뉴 {len(uses[k])}개</small></a>' for k in names)
    body = ('<div class="mn"><section class="hero" style="padding-bottom:0"><h1>재료 사전 · 손질법과 보관법</h1>'
            f'<p class="sub">집밥에 자주 쓰는 재료 {len(names)}가지의 고르는 법, 손질법, 냉장·냉동·실온 보관법을 재료마다 정리했어요. 메뉴 재료표에서 "손질·보관"을 누르면 이 페이지로 와요.</p></section>'
            f'<section class="sec"><div class="pgr">{grid}</div></section>'
            f'<section class="sec"><a class="{AB} ab-line w100" style="margin-top:0" href="{E(url_path("메뉴추천"))}#i">냉장고 재료로 메뉴 찾기</a></section>' + LIC + '</div>')
    write(path, page('재료 사전 - 손질법·보관법·고르는 법 40가지 | 내시간에', '감자·양파·두부·계란·대파 등 집밥 재료 40가지의 손질법, 냉장·냉동 보관법, 고르는 법을 정리했어요.', path, body,
                     [('홈', '/'), ('아침·점심·저녁 메뉴', url_path('메뉴추천')), ('재료 사전', path)], extra_head=CSS))
    urls.append(path)
    try:
        _o = os.path.join(H['OUT'], 'menu'); os.makedirs(_o, exist_ok=True)
        json.dump(used, open(os.path.join(_o, 'related_ing.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    except Exception:
        pass
    print(f'재료 사전: {len(names)}개 · 사진 {sum(1 for k in names if iphoto(k))}개 · 영상 {sum(1 for k in names if ing_videos(k))}개')
    return urls
