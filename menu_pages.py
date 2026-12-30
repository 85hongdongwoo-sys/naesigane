"""점심·저녁 메뉴 추천 (/메뉴추천/)

- 메뉴 자료: data/menus/menus.json (사람이 쓴 것)
- 재료 가격·쿠팡 파트너스 링크: deals 작업이 쿠팡 API로 받아 hist.json 의 'menu' 에 저장 (검색어마다 하루 한 번)
  아직 없으면 hist.json 'pool'(이미 받아 둔 쿠팡 상품)에서 이름으로 찾아 쓰고, 그것도 없으면 버튼을 달지 않아요.
- 토스: data/deals/toss.json (토스 쉐어링크로 발급된 링크만)
- 착한가격업소: goodprice_pages 의 자료(행정안전부)로 메뉴별 전국 최저·가운데 값
버튼·칩: SEED Design(Apache-2.0, static/menu/SEED-*.txt) · 음식 그림: Microsoft Fluent Emoji(MIT)
"""
import datetime, json, os, random, re, statistics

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


def mphoto(m):
    """메뉴 실물 사진 (위키미디어 공용) — 없으면 None"""
    global _MPH
    if _MPH is None:
        try:
            import importlib.util as _u
            _s = _u.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py')); _p = _u.module_from_spec(_s); _s.loader.exec_module(_p)
            _MPH = _p
        except Exception:
            _MPH = False
    return _MPH.photo(ROOT, 'm:' + m['id']) if _MPH else None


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
        m['kit_it'] = None
        if m.get('kit'):
            it = pick_item(api_rows(m['kit']) or from_pool(m['kit']))
            if it:
                m['kit_it'] = {'n': it['n'][:60], 'p': it['p'], 'l': it['l'], 'i': it.get('i', ''), 'r': bool(it.get('r'))}
    return menus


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
.tags{display:flex;flex-wrap:wrap;gap:6px}.tags a{padding:7px 12px;border:1px solid #DDD;border-radius:999px;color:#333;font-size:14px;text-decoration:none}
#res,#detail,#ask{scroll-margin-top:132px}.lic{font-size:11.5px;color:#8B95A1;margin-top:8px}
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
        b = ''
        if m['t']: b += badge(f"{m['t']}분")
        if m.get('cost'): b += ' ' + badge(f"{m['sv']} 재료 {'약 ' if not m['cost_full'] else ''}{won(m['cost'])}")
        if m.get('gp'): b += ' ' + badge(f"착한가격 {won(m['gp']['min'])}~", 'bdg-b')
        tag = 'a' if link else 'button'
        href = f' href="{E(m["url"])}"' if link else ''
        return (f'<{tag} class="mc{" on" if on else ""}" data-id="{E(m["id"])}"{href}><img src="{E(mimg(m))}" alt="{E(m["n"])}" width="72" height="72" loading="lazy" referrerpolicy="no-referrer" style="object-fit:cover;border-radius:12px">'
                f'<span><b>{E(m["n"])}</b><span class="why">{E(m["why"])}</span>{b}</span></{tag}>')

    def shop_html(m):
        h = ''
        if any(i['k'] for i in m['ing']):
            h += f'<h3 id="ing">{E(m["sv"])} 장보기 <small style="font-weight:400;color:#8B95A1;font-size:12.5px">재료마다 누르면 그 상품으로 가요</small></h3><table class="ing">'
            for i in m['ing']:
                it = i['it']
                if not i['k']:
                    price = '<span class="hm">집에 있는 것</span>'; nm = ''
                elif it:
                    price = f'<a class="ingb" href="{E(it["l"])}" target="_blank" rel="sponsored nofollow noopener">{won(it["p"])}<small>쿠팡 ›</small></a>'
                    nm = f'<span class="pn">{E(it["n"])}</span>'
                else:
                    price = '<span class="hm">가격 준비 중</span>'; nm = ''
                th = (f'<a class="ingi" href="{E(it["l"])}" target="_blank" rel="sponsored nofollow noopener"><img src="{E(it["i"])}" alt="" loading="lazy" referrerpolicy="no-referrer"></a>' if it and it.get('i') else '<span class="ingi">🥢</span>')
                h += f'<tr><td class="it">{th}</td><td>{E(i["n"])}{nm}</td><td class="q">{E(i["q"])}</td><td class="p">{price}</td></tr>'
            h += '</table>'
            if not m.get('cost') and any(i.get('it') for i in m['ing']):
                h += '<p class="sub" style="font-size:12.5px;margin-top:8px">나머지 재료 가격은 매일 조금씩 채워져요. 모든 재료 가격이 나오면 합계를 보여 드려요.</p>'
            if m.get('cost'):
                h += f'<div class="sum"><span>재료비 합계 · {TODAY.month}/{TODAY.day} 쿠팡 가격</span><b>{"약 " if not m["cost_full"] else ""}{won(m["cost"])}</b></div>'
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
            h += f'<h3>만드는 법 · {len(R["steps"])}단계 · 약 {m["t"]}분</h3>'
            if R.get('intro'):
                h += f'<p class="rxi">{E(R["intro"])}</p>'
            h += '<ol class="rx">' + ''.join(
                f'<li><span class="rxe" aria-hidden="true">{E(st.get("e", "🍳"))}<i>{n}</i></span><div><b>{E(st["t"])}</b>'
                + (f'<em class="rxf">{E(st["fire"])}</em>' if st.get('fire') else '') + (f'<em class="rxm">⏱ {st["m"]}분</em>' if st.get('m') else '')
                + f'<p>{E(st["d"])}</p>' + (f'<p class="rxt">💡 {E(st["tip"])}</p>' if st.get('tip') else '') + '</div></li>'
                for n, st in enumerate(R['steps'], 1)) + '</ol>'
            h += mvideos(m)
            if R.get('tips'):
                h += '<h3>맛있게 만드는 요령</h3><ul class="rxl">' + ''.join(f'<li>{E(t)}</li>' for t in R['tips']) + '</ul>'
            if R.get('fail'):
                h += '<h3>이럴 땐 이렇게</h3><dl class="rxq">' + ''.join(f'<dt>😥 {E(a)}</dt><dd>{E(b)}</dd>' for a, b in R['fail']) + '</dl>'
            if R.get('swap'):
                h += '<h3>재료가 없으면</h3><ul class="rxl">' + ''.join(f'<li><b>{E(a)}</b> 대신 {E(b)}</li>' for a, b in R['swap']) + '</ul>'
            if R.get('keep'):
                h += f'<p class="rxk">🧊 남으면 · {E(R["keep"])}</p>'
        elif m['steps']:
            h += f'<h3>만드는 순서 · {m["t"]}분</h3><ol class="steps">' + ''.join(f'<li>{E(s)}</li>' for s in m['steps']) + '</ol>'
        if not h:
            h = '<p class="sub" style="margin-top:12px">이 메뉴는 집에서 만들기보다 배달·포장이 나아요. 위 \'특가·포장\'을 눌러 보세요.</p>'
        return h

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

    # 미리 그려 둔 HTML (JS가 이걸 갈아 끼워요) — 메뉴별 세 칸
    pre = {m['id']: {t: detail(m, t) for t in ('home', 'deli', 'out')} for m in menus}
    lite = [{k: m[k] for k in ('id', 'n', 'e', 'meal', 'who', 'how', 'w', 't', 'why', 'sv')} | {'c': m.get('cost'), 'cf': m['cost_full'],
             'g': (m['gp'] or {}).get('min'), 'ni': sum(1 for i in m['ing'] if i.get('it')),
             'fl': next((i['it']['l'] for i in m['ing'] if i.get('it')), ''), 'kp': (m.get('kit_it') or {}).get('p'),
             'kl': (m.get('kit_it') or {}).get('l', ''), 'gu': (m['gp'] or {}).get('url', ''), 'tl': (m['toss'][0]['l'] if m['toss'] else '')} for m in menus]

    _o = os.path.join(H['OUT'], 'menu'); os.makedirs(_o, exist_ok=True)
    json.dump(pre, open(os.path.join(_o, 'pre.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    hour = NOW.hour
    meal0 = 'lunch' if hour < 15 else 'dinner'
    first3 = pick(menus, {'meal': meal0, 'who': 2, 'how': 'home'}, 3)
    m0 = first3[0]

    def app_page(path, h1, desc_t, f, title):
        f = dict(f)
        meal = f.get('meal', meal0)
        L = pick(menus, dict(f, meal=meal) if 'meal' not in f else f, 3, path)
        m1 = L[0]
        tab = {'deli': 'deli', 'out': 'out'}.get(f.get('how'), 'home')
        seg = (f'<div class="{SEG}" style="--segment-count:2;--segment-index:{0 if meal == "lunch" else 1};max-width:220px" data-k="meal">'
               '<div class="seed-segmented-control__indicator"></div>'
               f'<button class="seed-segmented-control__item" data-v="lunch"{" data-checked" if meal == "lunch" else ""}>점심</button>'
               f'<button class="seed-segmented-control__item" data-v="dinner"{" data-checked" if meal == "dinner" else ""}>저녁</button></div>')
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
                '<script src="/menu/menu.js?v=1" defer></script>')
        return page(title, desc_t + ' · ' + ', '.join(m['n'] for m in L) + ' 등 오늘 추천 메뉴와 재료비, 착한가격 가게 값을 한 번에 보여 드려요.',
                    path, body, [('홈', '/'), ('점심·저녁 메뉴', url_path('메뉴추천'))] + ([(h1, path)] if path != url_path('메뉴추천') else []),
                    extra_head=CSS)

    p = url_path('메뉴추천')
    write(p, app_page(p, '오늘 ' + ('점심' if meal0 == 'lunch' else '저녁') + ' 뭐 먹지?', '오늘 점심·저녁 메뉴 고민될 때.', {},
                      f'오늘 점심·저녁 메뉴 추천 ({TODAY.month}/{TODAY.day}) - 재료비·착한가격 가게까지 | 내시간에'))
    urls.append(p)
    for slug, t, d, f in SCEN:
        p = url_path('메뉴추천', slug)
        write(p, app_page(p, t, d + '.', f, f'{t} ({TODAY.month}/{TODAY.day}) - 오늘 고른 메뉴 3개와 재료비 | 내시간에'))
        urls.append(p)

    # 메뉴별 쪽 (검색: '김치찌개 재료', '김치찌개 2인분 재료비')
    for m in menus:
        rel = [BYID[x['id']] for x in pick([y for y in menus if y['id'] != m['id']], {'meal': m['meal'][0], 'how': m['how'][0]}, 6, m['id'])]
        _mp = mphoto(m)
        body = ((f'<figure style="margin:0 0 14px;border-radius:18px;overflow:hidden;position:relative"><img src="{E(_mp["i"])}" alt="{E(m["n"])}" referrerpolicy="no-referrer" style="width:100%;height:300px;object-fit:cover;display:block"><figcaption style="position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.55);color:#e6e6f0;padding:2px 8px;border-radius:6px"><a href="{E(_mp.get("u") or _mp["i"])}" target="_blank" rel="noopener">사진 {E(_mp["cr"])}</a></figcaption></figure>' if _mp else '') + f'<div class="mn"><section class="hero" style="padding-bottom:0"><div class="dh"><img src="{img(m["e"])}" alt="" width="56" height="56">'
                f'<div><h1 style="margin:0">{E(m["n"])} {"재료·장보기" if m["steps"] else "추천"}</h1><p class="sub">{E(m["why"])}</p></div></div>'
                f'<div class="row" style="margin:10px 0 2px">{badge(date_s + " 가격")}{badge(m["sv"]) if m["steps"] else ""}{badge(str(m["t"]) + "분") if m["t"] else ""}</div>'
                f'<p class="ad">{E(AD_NOTE)}</p></section>'
                f'<section class="sec">{shop_html(m)}</section>'
                + (f'<section class="sec">{deal_html(m)}</section>' if (m['toss'] or coupons or m.get('kit_it')) else '') +
                f'<section class="sec">{out_html(m)}</section>'
                '<section class="sec"><h2>같이 보면 좋은 메뉴</h2>' + ''.join(card(r) for r in rel) + '</section>'
                f'<section class="sec"><a class="{AB} ab-line w100" style="margin-top:0" href="{E(url_path("메뉴추천"))}">다른 메뉴 추천받기</a></section>'
                + LIC + bar_html(m) + '</div>')
        cost = f" {m['sv']} 재료비 {'약 ' if not m['cost_full'] else ''}{won(m['cost'])}" if m.get('cost') else ''
        title = (f"{m['n']} 재료{cost} - 장보기 목록·만드는 순서 | 내시간에" if m['steps'] else f"{m['n']} 추천 - 오늘 특가·밀키트 | 내시간에")
        desc = (f"{m['n']} {m['sv']} 재료 {', '.join(i['n'] for i in m['ing'])}." + (f" 오늘 쿠팡 가격으로 재료비{' 약' if not m['cost_full'] else ''} {won(m['cost'])}." if m.get('cost') else '')
                + (f" 착한가격업소 {m['gp']['name']} 가장 저렴한 곳 {won(m['gp']['min'])}." if m.get('gp') else '') + ' 만드는 순서까지 정리했어요.')
        write(m['url'], page(title, desc, m['url'], body + (_MPH.VIDEO_JS if (_MPH and m['n'] in (_MV or {})) else ''), [('홈', '/'), ('점심·저녁 메뉴', url_path('메뉴추천')), (m['n'], m['url'])], extra_head=CSS + (('<style>' + _MPH.VIDEO_CSS + '</style>') if (_MPH and m['n'] in (_MV or {})) else '')))
        urls.append(m['url'])
    print(f'점심·저녁 메뉴: 메뉴 {len(menus)}개 · 재료 가격 {sum(1 for m in menus for i in m["ing"] if i.get("it"))}/{sum(1 for m in menus for i in m["ing"] if i["k"])} · 페이지 {len(urls)}쪽')
    return urls
