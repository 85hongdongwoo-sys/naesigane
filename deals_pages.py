"""내시간에 생필품 핫딜 페이지 (/핫딜/, /핫딜/<품목>/)

데이터
- data/deals/catalog.json : 품목 목록과 품목마다 다른 설명·FAQ
- data/deals/live/deals.json : 매일 새벽 tools/deals_fetch.py 가 만든 결과 (pages.yml 이 data-deals 브랜치에서 받아 와요)
- data/deals/toss.json : 직접 고른 토스쇼핑 특가 (쉐어링크·가격·마감시간)
build.py 의 main() 이 build_deals(H) 를 불러요. H 는 build.py 의 도우미 함수 모음이에요.
"""
import datetime, json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
KST = datetime.timezone(datetime.timedelta(hours=9))


def _load(p, default):
    try:
        return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))
    except Exception:
        return default


def won(v):
    return f'{int(round(v)):,}원' if v is not None else '-'


def uwon(v):
    if v is None:
        return '-'
    return f'{v:,.1f}원' if v < 100 else f'{int(round(v)):,}원'


# ---------------------------------------------------------------- 상품 이름에서 용량·개수 읽기 (카드·목록 표시용)
_SN = r'(\d+(?:[.,]\d+)?)'
_S_VOL = re.compile(_SN + r'\s*(ml|㎖|mL|ML|l|L|ℓ|리터)(?![a-zA-Z가-힣])')
_S_WT = re.compile(_SN + r'\s*(kg|KG|Kg|㎏|킬로|g|G|그램)(?![a-zA-Z가-힣])')
_S_CNT = re.compile(r'(\d+)\s*(개입|개|병|입|팩|캔|ea|EA|Ea|p|P|봉지|봉|구|매입|매|박스|BOX|box|세트|묶음|판|통|알|롤|캡슐|스틱|포|정|장)(?![a-wyzA-WYZ가-힣])')
_S_MUL = re.compile(r'(?<![\d.])[x×X\*]\s*(\d+)(?!\s*(?:ml|mL|L|l|g|kg|cm|mm|m|매|롤)(?![a-zA-Z]))')
_S_LEN = re.compile(_SN + r'\s*m(?![a-zA-Z])')
# 안쪽 단위(낱개를 세는 단위) — 있으면 이것으로 1개당 값을 내요
_S_IN = {'롤': '롤', '매': '매', '매입': '매', '캡슐': '캡슐', '스틱': '스틱', '알': '알', '구': '구', '봉': '봉', '봉지': '봉', '캔': '캔', '병': '병', '포': '포', '정': '정', '장': '매'}


def _sf(s):
    return float(s.replace(',', '.')) if s.count(',') == 1 and len(s.split(',')[1]) != 3 else float(s.replace(',', ''))


def _sfmt(v):
    return (f'{v:.1f}'.rstrip('0').rstrip('.')) if v % 1 else f'{int(v):,}'


def spec(name, price=None):
    """'삼다수 2L, 12개' → {'t': '2L × 12개', 'u': [('1L당', 375.0), ('1개당', 750.0)]}. 못 읽으면 None (숫자를 만들지 않아요)"""
    t = (name or '').replace('，', ',')
    if '+' in t or '&' in t:  # '라면 5봉 + 짜장 4봉'처럼 섞인 묶음은 읽지 않아요
        return None
    vols = {round(_sf(n) * (1 if u.lower() in ('ml', '㎖') else 1000)) for n, u in _S_VOL.findall(t)}
    vols = {v for v in vols if 10 <= v <= 20000}
    wts = {round(_sf(n) * (1000 if u.lower() in ('kg', '㎏', '킬로') else 1)) for n, u in _S_WT.findall(t)}
    wts = {w for w in wts if 1 <= w <= 40000}
    vol = vols.pop() if len(vols) == 1 else None
    wt = wts.pop() if len(wts) == 1 and not vol else None
    toks = list(dict.fromkeys((int(n), u) for n, u in _S_CNT.findall(t) if 0 < int(n) <= 5000))
    muls = [int(n) for n in _S_MUL.findall(t) if 0 < int(n) <= 200]
    inner = [(n, _S_IN[u]) for n, u in toks if u in _S_IN]
    iu = None
    if len({u for _, u in inner}) > 1:  # 안쪽 단위가 둘 이상이면 우선순위 높은 것
        for want in ('롤', '매', '캡슐', '스틱', '알', '포', '정', '구', '봉', '캔', '병'):
            if any(u == want for _, u in inner):
                inner = [(n, u) for n, u in inner if u == want]; break
    if inner:
        if len({n for n, _ in inner}) > 1:  # '500매 400매'처럼 옵션이 섞이면 읽지 않아요
            return None
        iu = inner[0][1]
        n_in = inner[0][0]
    outer = list(dict.fromkeys(v for v in [n for n, u in toks if u not in _S_IN] + muls if not inner or v != n_in))
    mult = 1
    for v in outer:
        mult *= v
    if mult > 5000:
        return None
    pieces = (n_in * mult) if inner else mult
    unit = iu or '개'
    parts = []
    if vol:
        parts.append(f'{_sfmt(vol / 1000)}L' if vol >= 1000 else f'{vol}ml')
    elif wt:
        parts.append(f'{_sfmt(wt / 1000)}kg' if wt >= 1000 else f'{wt}g')
    if inner:
        parts.append(f'{n_in:,}{iu}' + (f' × {mult}' if mult > 1 else ''))
    elif mult > 1:
        parts.append(f'{mult:,}개')
    if not parts or (not (vol or wt) and pieces <= 1):
        return None
    ln = [_sf(n) for n in _S_LEN.findall(t)]
    if iu == '롤' and len(set(ln)) == 1 and 5 <= ln[0] <= 300:
        parts.insert(0, f'{_sfmt(ln[0])}m')
    txt = ' · '.join(parts) if not (vol or wt) else ' × '.join(parts)
    if (vol or wt) and pieces > 1:
        tot = (vol or wt) * pieces
        txt += f' (총 {_sfmt(tot / 1000)}{"L" if vol else "kg"})' if tot >= 1000 else f' (총 {_sfmt(tot)}{"ml" if vol else "g"})'
    elif inner and mult > 1:
        txt += f' (총 {pieces:,}{iu})'
    ups = []
    if price and (toks or muls):  # 개수가 이름에 없으면 묶음인지 몰라서 단가를 내지 않아요
        if vol and vol * pieces >= 100:
            ups.append(('1L당', price / (vol * pieces / 1000)))
        if wt and wt >= 1000:
            ups.append(('1kg당', price / (wt * pieces / 1000)))
        elif wt and wt * pieces >= 10:
            ups.append(('100g당', price / (wt * pieces / 100)))
        if pieces > 1:
            pu = ('100매당', price / pieces * 100) if iu == '매' and pieces >= 300 else (f'1{unit}당', price / pieces)
            if not (ups and round(ups[-1][1]) == round(pu[1])):
                ups.append(pu)
    return {'t': txt, 'u': ups}


def spec_html(name, price, skip=''):
    """카드·목록에 붙이는 '용량·개수 + 단가' 줄. skip: 이미 보여 준 단가 이름(예: '1L당')은 빼요"""
    r = spec(name, price)
    if not r:
        return ''
    us = ' · '.join(f'{a} {uwon(b)}' for a, b in r['u'] if a != skip)
    return f'<span class="spc"><span class="sx">{_E(r["t"])}</span>' + (f'<span class="su">{us}</span>' if us else '') + '</span>'


def _E(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def kdate(iso, t=''):
    try:
        d = datetime.date.fromisoformat(iso)
        return f'{d.month}월 {d.day}일' + (f' {t}' if t else '')
    except Exception:
        return iso


def timeline(end_iso, label):
    import html as _h
    E = lambda x: _h.escape(str(x))
    """토스처럼: 날짜 칩 + 실시간 남은 시간"""
    if not end_iso:
        return ''
    try:
        d = datetime.datetime.fromisoformat(end_iso)
        chip = f'{d.month}.{d.day} {"월화수목금토일"[d.weekday()]}'
    except Exception:
        chip = ''
    return (f'<div class="tl"><span class="dch">{E(chip)}</span><span style="font-weight:700;color:#4E5968">{E(label)}</span>'
            f'<span class="big" data-end="{E(end_iso)}"></span></div>')


OG = '<meta property="og:image" content="https://naesigane.co.kr/img/og-hotdeal.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'

HUBCSS = """<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Gowun+Dodum&family=Nanum+Pen+Script&display=swap" rel="stylesheet">
<style>
body:has(.mhub){background:#FFFFFF}
.mhub{--pa:#FFFFFF;--ik:#1B1F4B;--cb:#3B3FB6;--ln:#D6D9EE;--rd:#D9302C;--mt:#5D6283;font-family:'Gowun Dodum',system-ui,sans-serif;color:var(--ik)}
.mhub h2{font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-weight:700;letter-spacing:-.3px}
.mhub .card{background:#fff;border:1px solid var(--ln);box-shadow:none}
.mh{display:grid;gap:36px;padding:8px 6px 30px;overflow-x:clip}
@media(min-width:640px){.mh{grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);align-items:center;gap:32px}}
.slip{position:relative;background:#fff;border:1px solid var(--ln);padding:34px 20px 50px;transform:rotate(-1.2deg);box-shadow:0 18px 40px -24px rgba(27,31,75,.45)}
.slip .no{position:absolute;right:18px;top:6px;font-family:'Nanum Pen Script',cursive;color:var(--cb);font-size:22px}
.slip h1{margin:0;font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-weight:700;font-size:clamp(28px,4.6vw,38px);line-height:1.15;letter-spacing:-1px;color:var(--ik)}
.slip .by{margin:6px 0 0;color:var(--mt);font-size:14.5px;line-height:1.5}
.slip ul{list-style:none;margin:16px 0 10px;padding:0;border-top:2px solid var(--ik)}
.slip li a{display:grid;grid-template-columns:22px minmax(0,1fr) auto;gap:8px;align-items:baseline;padding:8px 0;border-bottom:1px dashed var(--ln);font-family:'Nanum Pen Script',cursive;color:var(--cb);font-size:clamp(22px,4.6vw,27px);line-height:1.15;text-decoration:none}
.slip .sm{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.slip .sp{white-space:nowrap}.slip .sp s{color:#9A9DBA;font-size:.72em}
.slip .tot{display:flex;justify-content:space-between;align-items:baseline;gap:10px;color:var(--mt);font-size:14.5px}
.slip .tot b{font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-weight:700;color:var(--rd);font-size:clamp(24px,4.5vw,30px);white-space:nowrap}
.slip .seal{position:absolute;right:10px;bottom:-34px;width:78px;height:78px;border:4px solid var(--rd);border-radius:50%;color:var(--rd);font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-size:14px;line-height:1.1;display:flex;align-items:center;justify-content:center;text-align:center;transform:rotate(-14deg);opacity:.85;background:rgba(255,255,255,.55);pointer-events:none}
.who{margin:0}
.who video{display:block;width:100%;max-width:460px;margin:0 auto;aspect-ratio:4/5;object-fit:cover;border-radius:18px;background:#F3F3F3}
.who figcaption{font-family:'Nanum Pen Script',cursive;font-size:23px;color:var(--cb);text-align:center;margin-top:6px}
.who p{margin:2px auto 0;max-width:460px;color:var(--mt);font-size:15px;line-height:1.6;text-align:center}
.mhub .dt .sq{border-radius:6px 6px 6px 22px;border-color:var(--ln)}
.mhub .dt .pr{font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-weight:700;font-size:21px;color:var(--rd)}
.mhub .dt .pr .pc{color:#fff;background:var(--ik);font-size:14px;padding:1px 7px;border-radius:0 6px 6px 0;vertical-align:3px}
.mhub .dt .pr s{font-family:'Gowun Dodum',sans-serif}
.dt .stp{position:absolute;right:8px;bottom:8px;z-index:2;width:52px;height:52px;border:2.5px solid #D9302C;border-radius:50%;color:#D9302C;font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-size:11.5px;line-height:1.1;display:flex;align-items:center;justify-content:center;text-align:center;transform:rotate(-12deg);background:rgba(255,255,255,.7)}
.mb{margin:22px 0;background:#1B1F4B;color:#fff;border-radius:22px;padding:22px 18px}
.mb h2{margin:0;color:#fff;font-size:26px}.mb>p{margin:2px 0 8px;color:#B9BCE0;font-size:14.5px}
.mbg{display:grid;column-gap:42px}@media(min-width:760px){.mb{padding:28px 32px}.mbg{grid-template-columns:repeat(2,minmax(0,1fr))}}
.mbg a{display:flex;align-items:baseline;gap:8px;padding:12px 2px;border-bottom:1px solid rgba(255,255,255,.14);color:#fff;text-decoration:none;min-width:0}
.mbg b{font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-weight:700;font-size:20px;white-space:nowrap}
.mbg i{flex:1 1 12px;min-width:12px;border-bottom:2px dotted rgba(255,255,255,.35);transform:translateY(-5px)}
.mbg span{color:#C9CBEA;font-size:14px;text-align:right}
.mbg a:hover b,.mbg a:focus-visible b{color:#FEE500}
.dv{display:grid;grid-template-columns:auto minmax(0,1fr);gap:16px;align-items:center;margin:22px 0;padding:18px;border:2px dashed #3B3FB6;border-radius:22px;background:#fff;color:#1B1F4B;text-decoration:none}
.dv img{width:76px;height:76px;border-radius:50%;object-fit:cover;object-position:60% 75%}
.dv b{display:block;font-family:'Pretendard Variable','Pretendard','Noto Sans KR',system-ui,sans-serif;font-weight:700;font-size:20px;line-height:1.3}
.dv span span{display:block;color:#5D6283;font-size:14.5px;margin-top:3px}
.dv em{display:block;font-style:normal;font-family:'Nanum Pen Script',cursive;font-size:22px;color:#3B3FB6}
.dv strong{grid-column:1/-1;background:#FEE500;color:#191600;border-radius:12px;padding:13px;text-align:center;font-size:15.5px}
@media(min-width:760px){.dv{grid-template-columns:auto minmax(0,1fr) auto}.dv strong{grid-column:auto;padding:13px 20px;white-space:nowrap}}
</style>"""

CSS = """<style>
.dl{--ink:#191F28;--mut:#6B7684;--line:#E5E8EB;--soft:#FFFFFF;--blue:#3182F6;--vio:#6B5CFF;--hot:#F04452;--up:#F04452;--down:#3182F6}
.dl-hero{margin-top:14px;padding:26px 22px;border-radius:22px;background:linear-gradient(135deg,#2B3A8C 0%,#5B4BD6 100%);color:#fff}
.dl-hero .ey{margin:0 0 8px;font-size:12.5px;font-weight:700;letter-spacing:.08em;color:#C9D4FF}
.dl-hero h1{margin:0;font-size:clamp(24px,5.4vw,32px);line-height:1.3;font-weight:700;letter-spacing:-.02em}
.dl-hero p{margin:10px 0 0;font-size:14.5px;line-height:1.65;color:#E4E8FF}
.dl-stats{margin-top:12px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
@media(min-width:560px){.dl-stats{grid-template-columns:repeat(4,minmax(0,1fr))}}
.dl-stats div{padding:14px 10px;background:#fff;border-radius:16px;text-align:center;min-width:0}
.dl-stats b{display:block;font-size:19px;font-weight:700;color:var(--ink);overflow-wrap:anywhere}
.dl-stats span{display:block;margin-top:2px;font-size:12.5px;color:var(--mut)}
.dl h2{margin:0 0 4px;font-size:19px;font-weight:700;line-height:1.4}
.dl .sub{margin:0 0 12px;font-size:13.5px;color:var(--mut)}
.dl-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
@media(min-width:560px){.dl-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.dt{display:flex;flex-direction:column;min-width:0;text-decoration:none;color:var(--ink)}
.dt .sq{position:relative;aspect-ratio:1/1;border-radius:20px;background:#fff;border:1px solid var(--line);overflow:hidden;display:flex;align-items:center;justify-content:center;transition:transform .2s ease,box-shadow .2s ease}
.dt:hover .sq{transform:translateY(-3px);box-shadow:0 14px 30px -18px rgba(25,31,40,.45)}
.dt .sq img{position:absolute;left:8%;top:8%;width:84%;height:84%;object-fit:contain;background:#fff}
.dt .sq .dph{font-size:34px;color:#B0B8C1}
.dt .bd{position:absolute;left:8px;top:8px;max-width:calc(100% - 16px);padding:4px 9px;border-radius:999px;background:var(--hot);color:#fff;font-size:11.5px;font-weight:700;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dt .bd.blue{background:var(--vio)}
.dt .bd.grey{background:#8B95A1}
.dt .rk{position:absolute;right:8px;top:8px;min-width:24px;height:24px;padding:0 6px;border-radius:12px;background:rgba(25,31,40,.85);color:#fff;font-size:12px;font-weight:700;display:flex;align-items:center;justify-content:center}
.dt .nm{margin:9px 2px 0;font-size:13.5px;font-weight:600;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.8em}
.dt .pr{margin:4px 2px 0;font-size:17px;font-weight:700}
.dt .pr .pc{font-style:normal;color:var(--hot);margin-right:5px}
.dt .cd{display:block;margin:3px 2px 0;font-size:13px}
.tl{display:flex;align-items:center;flex-wrap:wrap;gap:8px 12px;margin:2px 0 10px}
.tl .dch{display:inline-block;background:#191F28;color:#fff;font-weight:700;font-size:14px;padding:5px 12px;border-radius:999px}
.tl .big{font-size:26px;font-weight:700;color:var(--hot);font-variant-numeric:tabular-nums;letter-spacing:-.5px}
.tl .big small{font-size:14px;font-weight:700;color:#4E5968;margin-left:4px}
.dt .pr s{display:inline-block;white-space:nowrap;margin-left:6px;font-size:12px;font-weight:500;color:var(--mut)}
.dt .up{margin:1px 2px 0;font-size:12.5px;color:var(--vio);font-weight:700}
.dt .ml{margin:1px 2px 0;font-size:12px;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dt.off{opacity:.55}
.gtabs{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:12px}
.gtab{box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;gap:6px;height:40px;padding:0 15px;border:1px solid #D6D9EE;border-radius:999px;background:#fff;color:#191F28;font-size:15px;font-weight:600;line-height:1;white-space:nowrap;text-decoration:none;vertical-align:middle}
.gtab .gi{display:inline-flex;align-items:center;justify-content:center;width:18px;height:18px;font-size:16px;line-height:1}
.gtab.on{background:#4F46E5;border-color:#4F46E5;color:#fff}
@media(max-width:560px){.gtabs{flex-wrap:nowrap;gap:6px;padding:10px}.gtab{flex:1 1 auto;min-width:0;padding:0 10px;font-size:14px;gap:5px}.gtab .gi{width:16px;font-size:15px}}
.dl .spc{display:flex;flex-wrap:wrap;align-items:center;gap:3px 6px;margin:4px 2px 0;font-size:12px;line-height:1.4;min-width:0;color:#4E5378;font-weight:500;text-align:left}
.dl .spc .sx{display:inline-block;margin:0;max-width:100%;padding:1px 7px;border-radius:6px;background:#EEF0FF;color:#3B3FB6;font-weight:600;font-size:11.5px;overflow-wrap:anywhere}
.dl .spc .su{display:inline;margin:0;font-size:12px;color:#5B4BD6;font-weight:600;overflow-wrap:anywhere}
.dl .pd-spc{margin:6px 0 10px;font-size:14px}.dl .pd-spc .su{font-size:14px}.dl .pd-spc .sx{font-size:13.5px;padding:2px 9px}
.cats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}
@media(min-width:560px){.cats{grid-template-columns:repeat(4,minmax(0,1fr))}}
.cat{aspect-ratio:1/1;border-radius:20px;background:#fff;border:1px solid var(--line);padding:12px;display:flex;flex-direction:column;justify-content:space-between;text-decoration:none;color:var(--ink);min-width:0;transition:transform .2s ease}
.cat:hover{transform:translateY(-3px)}
.cat b{font-size:15px;font-weight:700;line-height:1.3;overflow-wrap:anywhere}
.cat span{font-size:12px;color:var(--mut);line-height:1.35}
.cat .hn{color:var(--hot);font-weight:700}
.cat:has(.cim){aspect-ratio:auto;justify-content:flex-start;gap:2px}
.cat .cim{position:relative;flex:0 0 auto;height:clamp(56px,15vw,84px);margin:6px 0;display:flex;align-items:center;justify-content:center}
.cat .cim .ce{font-size:clamp(28px,8vw,40px);line-height:1}
.cat .cim img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;background:#fff;border-radius:10px}
.chart{width:100%;height:auto;display:block}
.chart text{font-size:17px;font-weight:600;fill:#8B95A1}
.rtab{width:100%;border-collapse:collapse;font-size:13.5px}
.rtab th{text-align:left;font-size:12px;color:var(--mut);font-weight:700;padding:6px 4px;border-bottom:1px solid var(--line)}
.rtab td:first-child{white-space:nowrap;color:#8B95A1;font-weight:700;font-size:12.5px}
.rtab td{padding:9px 4px;border-bottom:1px solid #EEF0FA;vertical-align:middle}
.rtab td.n{width:100%}
.rtab td.n a{color:var(--ink);text-decoration:none;font-weight:600;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.rtab td.n small{display:block;color:var(--mut);font-size:11.5px;margin-top:2px}
.rtab td.p{text-align:right;white-space:nowrap;font-weight:700}
.rtab td.p small{display:block;font-weight:700;color:var(--vio);font-size:12px}
.rtab .th{width:44px;height:44px;border-radius:12px;border:1px solid var(--line);background:#fff;object-fit:contain;display:block}
.chg{display:inline-block;margin-left:4px;padding:1px 6px;border-radius:999px;font-size:11px;font-weight:700}
.chg.up{background:#FFEDEF;color:var(--up)}.chg.down{background:#E8F3FF;color:var(--down)}
.kbox{padding:16px;border-radius:18px;background:#FEE500;color:#191919}
.kbox h2{color:#191919}
.kbox textarea{width:100%;min-height:150px;margin-top:8px;padding:12px;border:0;border-radius:12px;font:inherit;font-size:13px;line-height:1.55;resize:vertical;background:#fff;color:#191F28}
.kbtn{display:flex;align-items:center;justify-content:center;width:100%;min-height:48px;margin-top:10px;border:0;border-radius:14px;background:#191919;color:#fff;font:inherit;font-size:15px;font-weight:700;cursor:pointer;text-decoration:none}
.kbtn.ghost{background:#fff;color:#191919}
.cd{font-variant-numeric:tabular-nums;color:var(--hot);font-weight:700}
.kbar{position:fixed;left:50%;bottom:14px;z-index:30;transform:translateX(-50%);width:min(92vw,520px);display:flex;align-items:center;gap:10px;padding:10px 10px 10px 16px;border-radius:999px;background:#FEE500;color:#191919;box-shadow:0 10px 30px -10px rgba(0,0,0,.35);text-decoration:none}
.kbar b{flex:1;min-width:0;font-size:14px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kbar span{flex:0 0 auto;padding:8px 14px;border-radius:999px;background:#191919;color:#fff;font-size:13px;font-weight:700}
.dl{padding-bottom:0}
.dl-note{margin-top:14px;font-size:12.5px;color:var(--mut);line-height:1.65}
.tips li{margin:6px 0}
.fb{display:grid;grid-template-columns:1fr;gap:12px;margin-top:14px}
@media(min-width:760px){.fb{grid-template-columns:minmax(0,1.9fr) minmax(0,1fr)}}
.fb-main{position:relative;border-radius:24px;overflow:hidden;background:linear-gradient(120deg,#3B49DF 0%,#5B4BD6 55%,#7A5CFF 100%);color:#fff;min-height:300px;padding:26px 22px 22px;display:flex;flex-direction:column;justify-content:space-between}
.fb-main .chip{align-self:flex-start;color:#fff;padding:5px 11px;border-radius:999px;background:rgba(15,20,60,.55);font-size:12px;font-weight:700}
.fb-main .txt{position:relative;z-index:2;max-width:54%}
.fb-main .txt p{margin:0 0 6px;font-size:clamp(15px,3.6vw,21px);font-weight:600;opacity:.92}
.fb-main .txt h1{margin:0;color:#fff;font-size:clamp(24px,6vw,34px);line-height:1.22;font-weight:700;letter-spacing:-.03em}
.fb-main .txt small{display:block;margin-top:10px;font-size:clamp(12px,2.8vw,14.5px);opacity:.88;line-height:1.5}
.fb-main .icon{position:relative;z-index:2;width:58px;height:58px;border-radius:16px;box-shadow:0 8px 20px -6px rgba(0,0,0,.45);border:3px solid #fff;background:#fff}
.fb-phone{position:absolute;right:-6%;top:78px;width:46%;max-width:290px;aspect-ratio:9/17;border-radius:36px;background:#111;padding:9px;box-shadow:0 24px 50px -18px rgba(10,10,40,.7)}
@media(min-width:560px){.fb-phone{top:84px}}
@media(min-width:760px){.fb-phone{right:5%;width:40%}}
.fb-scr{width:100%;height:100%;border-radius:28px;background:#F4F5FA;overflow:hidden;color:#191F28;display:flex;flex-direction:column}
.fb-notch{width:36%;height:16px;margin:6px auto 4px;border-radius:999px;background:#111}
.fb-hd{display:flex;align-items:center;gap:6px;padding:4px 12px 8px;font-size:12px;font-weight:700;color:#3B49DF}
.fb-hd img{width:16px;height:16px;border-radius:4px}
.fb-row{margin:0 8px 7px;padding:8px 9px;border-radius:12px;background:#fff;display:flex;gap:7px;align-items:center;min-width:0}
.fb-row i{flex:0 0 26px;height:26px;border-radius:8px;background:#EEF0FF;display:flex;align-items:center;justify-content:center;font-style:normal;font-size:14px}
.fb-row span{min-width:0;display:flex;flex-direction:column}
.fb-row b{font-size:10.5px;line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fb-row em{font-style:normal;font-size:10px;font-weight:700;color:#F04452}
.fb-stamp{position:absolute;right:14px;top:12px;z-index:3;width:80px;height:80px;border-radius:50%;border:3px solid #fff;color:#fff;background:#F04452;box-shadow:0 10px 24px -6px rgba(120,0,20,.55);display:flex;align-items:center;justify-content:center;text-align:center;font-size:15px;font-weight:700;line-height:1.15;letter-spacing:-.03em;transform:rotate(-12deg)}
@media(min-width:560px){.fb-stamp{right:3%;top:12px;width:88px;height:88px;font-size:17px}}
.fb-side{display:flex;flex-direction:column;gap:10px}
.fb-card{display:flex;align-items:center;gap:12px;padding:14px;border-radius:18px;background:#fff;border:1px solid #E5E8EB;text-decoration:none;color:#191F28;min-width:0}
.fb-card .ic{flex:0 0 52px;height:52px;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:25px}
.fb-card b{display:block;font-size:15px;font-weight:700;color:#191F28}
.fb-card span{display:block;font-size:12.5px;color:#6B7684;line-height:1.4}
.fb-dark{padding:16px;border-radius:18px;background:linear-gradient(135deg,#141A3A,#2E2A6B);color:#fff;text-decoration:none;display:block}
.fb-dark small{display:inline-block;padding:3px 9px;border-radius:999px;background:rgba(255,255,255,.14);font-size:11px;font-weight:700}
.fb-dark b{display:block;color:#fff;margin-top:8px;font-size:17px;line-height:1.35;font-weight:700}
.fb-dark b em{font-style:normal;color:#FEE500}
.fb-dark span{display:inline-block;margin-top:10px;padding:7px 12px;border-radius:999px;background:#fff;color:#191F28;font-size:12.5px;font-weight:700}
@media(min-width:560px){.fb-main .txt h1{font-size:28px}}
.fb-cap{margin:8px 4px 0;font-size:12.5px;color:#6B7684;font-weight:600}
.th2{display:flex;align-items:baseline;justify-content:space-between;gap:8px;flex-wrap:wrap}
.th2 h2{margin:0 0 8px}
.nx{font-size:13px;color:var(--mut);font-weight:700}
.tfs{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 10px}
.tf{border:1px solid var(--line);background:#fff;color:var(--ink);border-radius:999px;padding:7px 13px;font:inherit;font-size:14px;font-weight:700;cursor:pointer;min-height:36px}
.tf.on{background:#EEEDFE;border-color:#AFA9EC;color:#3C3489}
.dt .bd.ok{background:#0F6E56}
.dt[hidden]{display:none}
.tempty{margin:6px 0 0;color:var(--mut);font-size:14px}
.tnone,.tmiss{display:flex;flex-direction:column;gap:2px;margin:10px 0 0;padding:12px 14px;border-radius:14px}
.tnone{background:#F4F3FF}.tnone span,.tmiss span{font-size:13px;color:var(--mut);line-height:1.5}
.tmiss{border:1px dashed #B0B8C1}
.tkk{display:flex;flex-direction:column;align-items:center;gap:2px;margin:10px 0 0;padding:12px;border-radius:14px;background:#FEE500;color:#191919;text-decoration:none;text-align:center}
.tkk b{font-size:15px}.tkk span{font-size:13px;font-weight:700}
</style>"""

JS = """<script>
(function(){
  function pad(n){return n<10?'0'+n:n}
  function tick(){
    var now=Date.now();
    document.querySelectorAll('[data-end]').forEach(function(el){
      var end=Date.parse(el.getAttribute('data-end')),left=end-now,t=el.closest('.dt');
      if(isNaN(end))return;
      if(left<=0){el.textContent='마감됐어요';if(t)t.classList.add('off');return}
      var h=Math.floor(left/3600000),m=Math.floor(left%3600000/60000),sc=Math.floor(left%60000/1000);
      var txt=(h>=24?Math.floor(h/24)+'일 ':'')+pad(h%24)+':'+pad(m)+':'+pad(sc);
      if(el.classList.contains('big'))el.innerHTML=txt+'<small>남음</small>';else el.textContent='⏰ '+txt+' 남음';
    });
  }
  tick();setInterval(tick,1000);
  var nx=document.getElementById('nx');
  if(nx){var k=new Date(Date.now()+9*3600000),h=k.getUTCHours(),nh=[12,20,22].filter(function(x){return x>h})[0];nx.textContent='다음 업데이트 '+(nh?nh+':00':'내일 12:00')}
  var tg=document.getElementById('tgrid');
  document.querySelectorAll('.tf').forEach(function(b){b.addEventListener('click',function(){
    document.querySelectorAll('.tf').forEach(function(o){o.classList.toggle('on',o===b)});
    var f=b.getAttribute('data-f'),n=0;
    tg.querySelectorAll('.dt').forEach(function(t){var k=t.getAttribute('data-k'),o=+t.getAttribute('data-o'),p=+t.getAttribute('data-p');
      var ok=f==='all'||(f==='half'&&o>=50)||(f===k)||(f==='cheap'&&p>0&&p<=10000);t.hidden=!ok;if(ok)n++});
    document.getElementById('tempty').hidden=n>0;
  })});
  document.querySelectorAll('.kc').forEach(function(b){var ta=document.getElementById(b.getAttribute('data-t')),lab=b.textContent;
  if(ta){b.addEventListener('click',function(){
    ta.select();var ok=false;
    try{navigator.clipboard.writeText(ta.value);ok=true}catch(e){try{ok=document.execCommand('copy')}catch(_){}}
    b.textContent='복사됐어요! 카톡방에 붙여넣기 하세요';setTimeout(function(){b.textContent=lab},2500);if(navigator.vibrate)navigator.vibrate(30);
  })}});
})();

(function(){
  // 토스 특가는 토스 앱 전용: PC에서 누르면 QR 화면이 나오니 먼저 안내해요
  var mob=/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  if(mob) return;
  document.addEventListener('click',function(e){
    var a=e.target.closest&&e.target.closest('a[href*="toss.im"],a[href*="toss.shopping"]');
    if(!a) return;
    e.preventDefault();
    var o=document.getElementById('tossq');
    if(!o){o=document.createElement('div');o.id='tossq';
      o.setAttribute('role','dialog');o.setAttribute('aria-modal','true');
      o.style.cssText='position:fixed;inset:0;z-index:60;background:rgba(27,31,75,.45);display:flex;align-items:center;justify-content:center;padding:20px';
      o.innerHTML='<div style="background:#fff;border-radius:22px;max-width:420px;width:100%;padding:24px 22px;font-family:Gowun Dodum,sans-serif;color:#1B1F4B">'
        +'<b style="display:block;font-family:Pretendard Variable,Pretendard,Noto Sans KR,system-ui,sans-serif;font-weight:400;font-size:24px;margin-bottom:8px">토스 특가는 휴대폰에서 사요</b>'
        +'<p style="margin:0 0 14px;line-height:1.6">토스 선착순 특가는 <b>토스 앱에서만 결제</b>돼요. 다음 화면에 나오는 <b>QR코드를 휴대폰 카메라로 찍으면</b> 토스 앱에서 바로 열려요. 휴대폰으로 이 사이트에 들어와 누르면 QR 없이 바로 열려요.</p>'
        +'<a id="tossgo" target="_blank" rel="nofollow sponsored noopener" style="display:block;text-align:center;background:#3B3FB6;color:#fff;border-radius:14px;padding:14px;font-weight:700;text-decoration:none">QR 화면 열기</a>'
        +'<button type="button" id="tossx" style="display:block;width:100%;margin-top:8px;background:#fff;border:1px solid #D6D9EE;border-radius:14px;padding:12px;font-size:15px;color:#1B1F4B;cursor:pointer">닫기</button></div>';
      document.body.appendChild(o);
      o.addEventListener('click',function(ev){if(ev.target===o||ev.target.id==='tossx'||ev.target.id==='tossgo'){o.style.display='none'}});
    }
    o.querySelector('#tossgo').href=a.href;o.style.display='flex';
  },true);
})();
</script>"""


SCN_CAP = {'daily': '휴지 쟁일 땐 1롤당 가격부터', 'food': '라면도 1봉당으로 따져 봐요', 'car': '와이퍼는 규격부터 확인', 'amazon': '관세 0%면 직구가 이득',
           'ali': '택배 뜯는 재미가 쏠쏠', 'travel': '예약 전에 총액부터', 'local': '급할 땐 전화 한 통이면 돼요', 'fix': '버리기 전에 한 번 고쳐 봐요'}


SCN_CSS = """.scn{float:right;width:40%;max-width:230px;margin:0 0 10px 14px}.scn .scm{aspect-ratio:4/5;border-radius:16px 16px 16px 44px;overflow:hidden;background:#F3F3F3}.scn img,.scn video{display:block;width:100%;height:100%;object-fit:cover}.scn img.kb{animation:kb 14s ease-in-out infinite alternate;transform-origin:50% 40%}@keyframes kb{from{transform:scale(1)}to{transform:scale(1.09)}}@media (prefers-reduced-motion:reduce){.scn img.kb{animation:none}}.scn figcaption{font-family:'Nanum Pen Script',cursive;font-size:20px;line-height:1.15;color:#3B3FB6;text-align:center;margin-top:5px;word-break:keep-all}.card.sh{display:flow-root}"""



# ---------------------------------------------------------------- 설 차례상 비용 (시즌 도구)
CHARYE_ITEMS = [  # (분류, 이름, 4인 기준 양, 쿠팡 검색어)
    ('과일', '사과', '5개', '차례용 사과'), ('과일', '배', '5개', '차례용 배'), ('과일', '곶감', '10개', '곶감'),
    ('과일', '밤', '1kg', '깐밤'), ('과일', '대추', '400g', '대추'),
    ('채소·나물', '도라지', '400g', '도라지 나물'), ('채소·나물', '고사리', '400g', '고사리'), ('채소·나물', '시금치', '400g', '시금치'),
    ('채소·나물', '대파', '1단', '대파'), ('채소·나물', '무', '1개', '무'),
    ('고기·생선', '소고기 (산적용)', '600g', '산적용 소고기'), ('고기·생선', '돼지고기 (수육용)', '1kg', '수육용 돼지고기'),
    ('고기·생선', '닭 (육계)', '1마리', '생닭'), ('고기·생선', '동태포', '800g', '동태포'), ('고기·생선', '조기', '3마리', '참조기'),
    ('고기·생선', '계란', '10개', '계란'),
    ('가공식품', '떡국떡', '1kg', '떡국떡'), ('가공식품', '두부', '2모', '두부'), ('가공식품', '부침가루', '1kg', '부침가루'),
    ('가공식품', '식혜', '1.5L', '식혜'), ('가공식품', '약과', '1봉', '약과'), ('가공식품', '청주', '1병', '차례주 청주'),
    ('간편하게', '냉동 모둠전', '1kg', '냉동 모둠전'), ('간편하게', '손질 나물 세트', '1세트', '삼색나물'),
]
CHARYE_KWS = [it[3] for it in CHARYE_ITEMS]


def slip_hero(no, h1, by, rows, tot_l, tot_v, seal, cap, quote, key='', alt='내시간에'):
    """메인과 같은 구성: 왼쪽 주문 전표(번호 매긴 3줄 + 합계 + 도장), 오른쪽 진만수 사진·영상 + 한마디"""
    import html as _h
    E = lambda x: _h.escape(str(x))
    b = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'v', 'scene', key) if key else ''
    if key and os.path.exists(b + '.mp4'):
        med = f'<video src="/v/scene/{key}.mp4" poster="/v/scene/{key}.jpg" autoplay muted loop playsinline preload="metadata" aria-label="{E(alt)}"></video>'
    elif key and os.path.exists(b + '.jpg'):
        med = f'<img src="/v/scene/{key}.jpg" alt="{E(alt)}" width="720" height="894" decoding="async" style="display:block;width:100%;max-width:460px;margin:0 auto;aspect-ratio:4/5;object-fit:cover;border-radius:18px">'
    else:
        med = f'<video src="/v/hero.mp4" poster="/v/hero.jpg" autoplay muted loop playsinline preload="metadata" aria-label="{E(alt)}"></video>'
    li = ''.join(
        f'<li><a href="{E(u)}"' + (' target="_blank" rel="nofollow sponsored noopener"' if ext else '') + f'><span class="sn">{i}</span><span class="sm">{E(n)}</span>'
        f'<span class="sp">' + (f'<s>{E(w)}</s> ' if w else '') + f'{E(pz)}</span></a></li>'
        for i, (n, w, pz, u, ext) in enumerate(rows[:3], 1))
    return (f'<section class="mh"><div class="slip"><span class="no">{E(no)}</span><h1>{h1}</h1><p class="by">{E(by)}</p>'
            + (f'<ul>{li}</ul>' if li else '')
            + (f'<div class="tot"><span>{E(tot_l)}</span><b>{E(tot_v)}</b></div>' if tot_v else '')
            + f'<span class="seal" aria-hidden="true">{seal}</span></div></section>')

def scene(key):
    """(2026-12-19 캐릭터 삭제) 카테고리 맨 위 장면 — 지금은 쓰지 않아요"""
    return ''
    b = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'v', 'scene', key)
    if os.path.exists(b + '.mp4'):
        m = (f'<video src="/v/scene/{key}.mp4" poster="/v/scene/{key}.jpg" autoplay muted loop playsinline preload="metadata" '
             f'aria-label="내시간에와 웰시코기 콩떡이"></video>')
    elif os.path.exists(b + '.jpg'):
        m = f'<img class="kb" src="/v/scene/{key}.jpg" alt="내시간에와 웰시코기 콩떡이" width="720" height="894" decoding="async">'
    else:
        return ''
    return ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nanum+Pen+Script&display=swap"><style>' + SCN_CSS + '</style>'
            f'<figure class="scn"><div class="scm">{m}</div><figcaption>{SCN_CAP.get(key, "")}</figcaption></figure>')


# 상품 이름 → 어울리는 그림 (앞에 있는 낱말이 먼저예요)
PEMOJI = [('트리트먼트', '🧴'), ('린스', '🧴'), ('마이크', '🎤'), ('이어폰', '🎧'), ('KF', '😷'), ('타이어', '🚗'), ('공기압', '🚗'), ('자동차', '🚗'), ('차량', '🚗'), ('와이퍼', '🚗'), ('컵라면', '🥡'), ('라면', '🍜'), ('탄산수', '🫧'), ('생수', '💧'), ('즉석밥', '🍚'), ('햇반', '🍚'), ('쌀', '🌾'), ('참치', '🐟'), ('굴비', '🐟'), ('고등어', '🐟'),
          ('스팸', '🥫'), ('통조림', '🥫'), ('두유', '🫘'), ('우유', '🥛'), ('계란', '🥚'), ('달걀', '🥚'), ('삼겹', '🥓'), ('돼지', '🥓'), ('닭', '🍗'), ('소고기', '🥩'), ('한우', '🥩'),
          ('돈까스', '🍖'), ('돈가스', '🍖'), ('동그랑땡', '🍳'), ('만두', '🥟'), ('캡슐', '☕'), ('커피', '☕'), ('라떼', '☕'), ('할리스', '☕'), ('스타벅스', '☕'), ('녹차', '🍵'), ('보리차', '🍵'), ('즙', '🥤'), ('주스', '🧃'),
          ('팝콘', '🍿'), ('고구마', '🍠'), ('칩', '🍟'), ('과자', '🍪'), ('초콜릿', '🍫'), ('사과', '🍎'), ('햇배', '🍐'), ('귤', '🍊'), ('딸기', '🍓'), ('바나나', '🍌'), ('양배추', '🥬'), ('김치', '🥬'),
          ('물티슈', '💦'), ('화장지', '🧻'), ('휴지', '🧻'), ('키친타월', '🧻'), ('티슈', '🤧'), ('섬유유연제', '👕'), ('세탁', '🧺'), ('주방세제', '🧽'), ('락스', '🧽'), ('세제', '🧽'),
          ('샴푸', '🧴'), ('헤어', '🧴'), ('폼클렌', '🧴'), ('클렌징', '🧴'), ('로션', '🧴'), ('칫솔', '🪥'), ('치약', '🪥'), ('기저귀', '👶'), ('생리대', '🌸'),
          ('지퍼백', '🫙'), ('쓰레기', '🗑'), ('건전지', '🔋'), ('배터리', '🔋'), ('수세미', '🧽'), ('바디', '🧴'), ('워시', '🧴'), ('팩트', '💄'), ('쿠션', '💄'), ('파운데이션', '💄'), ('립', '💄'), ('마스크', '💆'),
          ('사운드북', '📖'), ('그림책', '📖'), ('장난감', '🧸'), ('놀이', '🧸'), ('블록', '🧸'), ('인형', '🧸'), ('패치', '🩹'), ('파스', '🩹'), ('영양제', '💊'), ('비타민', '💊'),
          ('견과', '🥜'), ('아몬드', '🥜'), ('넛츠', '🥜'), ('아이스크림', '🍦'), ('카메라', '📷'), ('패딩', '🧥'), ('점퍼', '🧥'), ('자켓', '🧥'), ('재킷', '🧥'), ('코트', '🧥'),
          ('양말', '🧦'), ('드라이버', '🔧'), ('공구', '🔧'), ('이어폰', '🎧'), ('충전', '🔌'), ('케이블', '🔌'), ('이불', '🛏'), ('베개', '🛏'), ('오일', '🧴'), ('마스카라', '💄'), ('특란', '🥚'), ('왕란', '🥚'), ('프라이팬', '🍳'), ('냄비', '🍲'), ('찜질', '♨️'), ('스파', '♨️'), ('온천', '♨️'),
          ('이용권', '🎟'), ('입장권', '🎟'), ('평(', '🏨'), ('호텔', '🏨'), ('리조트', '🏨'), ('펜션', '🏨'), ('강아지', '🐶'), ('고양이', '🐱'), ('사료', '🐾'), ('타이어', '🚗'), ('공기압', '🚗'), ('자동차', '🚗'), ('차량', '🚗'), ('와이퍼', '🚗')]


def pemoji(name):
    n = name or ''
    return next((e for k, e in PEMOJI if k in n), '🛒')


TRAVEL_GUIDES = {'오사카', '도쿄', '후쿠오카', '교토', '삿포로', '오키나와', '다낭', '나트랑', '싱가포르', '홍콩', '상하이', '마카오', '괌', '방콕', '발리', '세부', '푸꾸옥', '타이베이', '하노이', '치앙마이', '코타키나발루', '호찌민', '사이판', '하와이', '파리', '런던', '로마', '바르셀로나'}   # tools/travel_city.py 로 만든 도시 가이드


def build_deals(H):
    """H: page, E, url_path, faq_html, faq_ld, abs_url, write, DISCLOSURE, CFG → 만든 페이지 경로 목록(검색 등록용) 돌려줘요"""
    page, E, url_path, write = H['page'], H['E'], H['url_path'], H['write']
    cat = _load('data/deals/catalog.json', {'items': []})['items']
    GUIDE = _load('data/deals/guides.json', {})
    D = _load('data/deals/live/deals.json', {})
    toss = [t for t in _load('data/deals/toss.json', {'items': []}).get('items', []) if t.get('url')]
    # 카톡 '내시간에 핫딜방' 안내는 2026-12-26 사이트에서 뺐어요 (config 의 kakao_room_url 은 영상 설명용으로만 남겨 둬요)
    room = ''
    toss_page = (H['CFG'].get('toss_sale_url') or '').strip()
    live = bool(D.get('total'))
    when = kdate(D.get('date', ''), D.get('time', '')) if live else ''
    now = datetime.datetime.now(KST)
    hub = '/'
    urls = []

    def img(src, alt=''):
        ic = pemoji(alt)
        if not src:
            return f'<span class="dph" aria-hidden="true">{ic}</span>'
        return f'<span class="dph" aria-hidden="true">{ic}</span><img src="{E(src)}" alt="{E(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">'

    def tile(name, href, price, was=None, up=None, per_label='', badge='', badge_cls='', mall='', image='', rank=None, extra='', rel='nofollow sponsored noopener'):
        return (f'<a class="dt" href="{E(href)}" target="_blank" rel="{rel}"><span class="sq">{img(image, name)}'
                + (f'<span class="bd {badge_cls}">{E(badge)}</span>' if badge else '')
                + (f'<span class="rk">{rank}</span>' if rank else '')
                + f'</span><span class="nm">{E(name)}</span><span class="pr">' + (f'<i class="pc">-{int((1 - price / was) * 100)}%</i>' if was and was > price else '') + f'{won(price)}' + (f'<s>{won(was)}</s>' if was and was > price else '') + '</span>'
                + spec_html(name, price, per_label if up else '')
                + (f'<span class="up">{E(per_label)} {uwon(up)}</span>' if up else '')
                + (f'<span class="ml">{E(mall)}</span>' if mall else '') + extra + '</a>')

    def room_btn(where):
        if not room:  # 핫딜방 없이 SNS 안내만 작게
            return ('<p class="sns dl-note" style="margin:14px 0 0;font-size:13.5px;line-height:1.7">영상으로도 매일 올려요 · '
                    '<a href="https://www.instagram.com/naesigane/" target="_blank" rel="noopener">인스타그램</a> · '
                    '<a href="https://www.threads.com/@naesigane" target="_blank" rel="noopener">스레드</a> · '
                    '<a href="https://www.youtube.com/@naesigane" target="_blank" rel="noopener">유튜브</a></p>')
        msg = ('<b>한국 먹거리·생활용품만</b>, <b>-50% 이상일 때만</b> 골라서 <b>낮 12시·저녁 8시·밤 10시 하루 세 번</b> 카톡방에 올려 드려요. 토스 선착순 특가도 마감 전에 알려 드려요. 들어오고 나가는 건 언제든 자유예요.')
        return (f'<section class="card kbox"><h2>내시간에 핫딜방</h2><p>{msg}</p>'
                f'<a class="kbtn" href="{E(room)}" target="_blank" rel="noopener">내시간에 핫딜방 들어가기 (무료)</a>'
                '<p class="sns" style="margin:12px 0 0;font-size:14px;line-height:1.7">영상으로도 매일 올려요 · '
                '<a href="https://www.instagram.com/naesigane/" target="_blank" rel="noopener">인스타그램</a> · '
                '<a href="https://www.threads.com/@naesigane" target="_blank" rel="noopener">스레드</a> · '
                '<a href="https://www.youtube.com/@naesigane" target="_blank" rel="noopener">유튜브</a></p></section>'
                + (f'<a class="kbar" href="{E(room)}" target="_blank" rel="noopener"><b>💬 내시간에 핫딜방</b><span>무료 입장</span></a>' if where in ('hub', 'cat', 'abroad') else ''))

    def toss_tiles():
        out = []
        for t in toss:
            ends = t.get('ends', '')
            try:
                if ends and datetime.datetime.fromisoformat(ends) < now:
                    continue
            except ValueError:
                pass
            badge, cls = ('품절', 'grey') if t.get('soldout') else (('30일 내 최저가', '') if t.get('low') else ('토스 선착순', 'blue'))
            if t.get('price'):
                out.append(tile(t.get('name', ''), t['url'], t.get('price'), t.get('was'), t.get('up'), t.get('per_label', ''), badge, cls, '', t.get('img', ''), extra=(f'<span class="cd" data-end="{E(ends)}"></span>' if ends and not t.get('soldout') else '')))
            else:
                extra = (f'<span class="ml">★ {E(t["rating"][0])} ({E(t["rating"][1])})</span>' if t.get('rating') else '') + (f'<span class="cd" data-end="{E(ends)}"></span>' if ends else '')
                out.append(f'<a class="dt{" off" if t.get("soldout") else ""}" href="{E(t["url"])}" target="_blank" rel="nofollow sponsored noopener"><span class="sq">{img(t.get("img", ""), t.get("name", ""))}'
                           f'<span class="bd {cls}">{E(badge)}</span></span><span class="nm">{E(t.get("name", ""))}</span>'
                           f'<span class="pr" style="font-size:15px;color:#3182F6">토스 앱 특가 보기 ›</span>{extra}</a>')
        return out

    CATMAP = {c['slug']: c for c in cat}

    ICON = {'생수': '💧', '탄산수': '🫧', '라면': '🍜', '컵라면': '🥡', '즉석밥': '🍚', '참치캔': '🐟', '통조림햄': '🥫', '우유': '🥛', '두유': '🫘', '계란': '🥚', '쌀': '🌾',
            '삼겹살': '🥓', '닭가슴살': '🍗', '커피믹스': '🥄', '캡슐커피': '☕', '물티슈': '💦', '화장지': '🧻', '키친타월': '🍳', '각티슈': '🤧', '세탁세제': '🧺',
            '섬유유연제': '👕', '주방세제': '🧽', '샴푸': '🧴', '치약': '🪥', '기저귀': '👶', '생리대': '🌸', '지퍼백': '🫙', '쓰레기봉투': '🗑', '건전지': '🔋'}

    def cimg(slug):
        cc = (D.get('cats') or {}).get(slug) or {}
        src = next((x.get('i') for x in cc.get('items', []) if x.get('i')), '')
        return (f'<span class="cim" aria-hidden="true"><span class="ce">{ICON.get(slug, "🛒")}</span>'
                + (f'<img src="{E(src)}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if src else '') + '</span>')

    def banner(hub_items, tt, cp_all):
        rows = []
        for x in hub_items[:5]:
            rows.append((ICON.get(x['c'], '🛒'), x['n'], x.get('hot') or f"{x.get('pl', '')} {uwon(x.get('up'))}"))
        if len(rows) < 5:
            for c in cat:
                if len(rows) >= 5: break
                cc = (D.get('cats') or {}).get(c['slug']) or {}
                rows.append((ICON.get(c['slug'], '🛒'), f"{c['name']} {c['per_label']} 최저", uwon(cc['min']) if cc.get('min') else '매일 비교'))
        phone = ''.join(f'<div class="fb-row"><i>{ic}</i><span><b>{E(n)}</b><em>{E(t)}</em></span></div>' for ic, n, t in rows)
        tc = len(tt); cc = len(cp_all)
        side = (f'<a class="fb-card" href="{E(toss_page) if toss_page else "#toss"}"' + (' target="_blank" rel="nofollow sponsored noopener"' if toss_page else '') + '><span class="ic" style="background:#E8F3FF">⏰</span><span><b>토스 선착순 특가</b><span>' + (f'지금 {tc}개 · 남은 시간 실시간 표시' if tc else '수량·시간 한정 특가를 모아요') + '</span></span></a>'
                f'<a class="fb-card" href="#cats"><span class="ic" style="background:#F1EEFF">📊</span><span><b>품목별 최저가 {len(cat)}가지</b><span>1L당·1봉당으로 바꿔 한 줄로 비교</span></span></a>'
                + (f'<a class="fb-dark" href="{E(room)}" target="_blank" rel="noopener"><small>내시간에 핫딜방</small><b><em>-50% 이상일 때만</em><br>하루 3번(12·20·22시) 알려 드려요</b><span>핫딜방 들어가기 →</span></a>' if room else
                   ''))
        return (f'<div class="fb"><div><section class="fb-main"><span class="chip">오늘의 핫딜</span>'
                f'<div class="txt"><p>장보기 전에</p><h1>생필품 최저가는<br>내시간에 하나로</h1><small>생수·라면·물티슈 · 1L당 가격 비교<br>오른 가격·품절 표시</small></div>'
                f'<img class="icon" src="/favicon.svg" alt="" width="58" height="58">'
                f'<div class="fb-phone" aria-hidden="true"><div class="fb-scr"><div class="fb-notch"></div><div class="fb-hd"><img src="/favicon.svg" alt="">내시간에 핫딜</div>{phone}</div></div>'
                f'<div class="fb-stamp" aria-hidden="true">평소보다<br>저렴해요</div></section>'
                f'<p class="fb-cap">생활 · 생필품 최저가 · {E(when) + " 확인" if when else "매일 새벽 확인"}</p></div><div class="fb-side">{side}</div></div>')

    # ------------------------------------------------ 품목 페이지
    cat_tiles = []
    for c in cat:
        slug = c['slug']
        cc = (D.get('cats') or {}).get(slug) or {}
        items = cc.get('items', [])
        p = url_path('핫딜', slug)
        hot_ids = set(cc.get('hot', []))
        hot = [x for x in items if x['id'] in hot_ids] or []
        n_hot = len(hot)
        cat_tiles.append(f'<a class="cat" href="{E(p)}"><b>{E(c["name"])}</b>{cimg(slug)}<span>'
                         + (f'{E(c["per_label"])} 최저<br><b style="font-size:14px">{uwon(cc.get("min"))}</b>' if cc.get('min') else '가격 모으는 중')
                         + (f'<br><span class="hn">핫딜 {n_hot}개</span>' if n_hot else '') + '</span></a>')
        ups = [x for x in items if x.get('up')]
        stats = (f'<div class="dl-stats"><div><b>{uwon(cc.get("min"))}</b><span>오늘 {E(c["per_label"])} 최저</span></div>'
                 f'<div><b>{uwon(cc.get("typical")) if cc.get("typical") else "모으는 중"}</b><span>평소 {E(c["per_label"])}(최저 중간값)</span></div>'
                 f'<div><b>{cc.get("n", 0):,}개</b><span>오늘 비교한 상품</span></div>'
                 f'<div><b>{E(kdate(cc["d"], cc.get("t", ""))) if cc.get("d") else "모으는 중"}</b><span>마지막 확인</span></div></div>') if live else ''
        # 가격 흐름 (세로 막대)
        chart = ''
        ser = [s for s in cc.get('series', []) if s[1]]
        if len(ser) >= 2:
            w, h, pad = 640, 220, 30
            mx = max(v for _, v in ser) * 1.1
            bw = (w - pad * 2) / len(ser)
            bars = ''
            for i, (d, v) in enumerate(ser):
                bh = (h - 56) * v / mx
                x = pad + i * bw + bw * .15
                last = i == len(ser) - 1
                bars += f'<rect x="{x:.1f}" y="{h - 26 - bh:.1f}" width="{bw * .7:.1f}" height="{bh:.1f}" rx="3" fill="{"#6B5CFF" if last else "#C9CFF7"}"><title>{kdate(d)} {uwon(v)}</title></rect>'
                if i in (0, len(ser) - 1) or (len(ser) > 8 and i == len(ser) // 2):
                    bars += f'<text x="{x + bw * .35:.1f}" y="{h - 4}" text-anchor="middle">{kdate(d)}</text>'
            bars += f'<text x="{w - pad}" y="20" text-anchor="end">{E(c["per_label"])} 최저 {uwon(ser[-1][1])}</text>'
            chart = (f'<section class="card"><h2>{E(c["name"])} {E(c["per_label"])} 최저가 흐름</h2><p class="sub">날마다 확인한 {E(c["per_label"])} 가장 저렴한 값이에요. 진한 막대가 오늘이에요.</p>'
                     f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="{E(c["name"])} 날짜별 {E(c["per_label"])} 최저가">{bars}</svg></section>')
        hot_html = ''
        if hot:
            hot_html = ('<section class="card"><h2>오늘 평소보다 저렴한 상품</h2><p class="sub">같은 상품의 지난 2주 가격 또는 이 품목의 평소 '
                        + E(c['per_label']) + ' 값보다 확실히 낮은 것만 골랐어요.</p><div class="dl-grid">'
                        + ''.join(tile(x['n'], x['l'], x['p'], x.get('usual'), x.get('up'), c['per_label'], x.get('hot', ''), '', x.get('m', ''), x.get('i', ''), rel='nofollow sponsored noopener') for x in hot[:9])
                        + '</div></section>')
        cp_html = ''
        table = ''
        if items:
            rows = ''
            for i, x in enumerate(items[:60], 1):
                ch = x.get('ch')
                chg = '<span class="chg up">올랐어요</span>' if ch == 'up' else ('<span class="chg down">내렸어요</span>' if ch == 'down' else '')
                rows += (f'<tr><td>{i}</td><td><img class="th" src="{E(x.get("i", ""))}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()"></td>'
                         f'<td class="n"><a href="{E(url_path("상품", str(x["id"])))}">{E(x["n"])}</a> <a class="cpgo" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡</a>{spec_html(x["n"], x["p"], c["per_label"] if x.get("up") else "")}<small>{E(x.get("m", ""))}{chg}</small></td>'
                         f'<td class="p">{won(x["p"])}' + (f'<small>{E(c["per_label"])} {uwon(x["up"])}</small>' if x.get('up') else '') + '</td></tr>')
            table = (f'<section class="card"><h2>{E(c["name"])} {E(c["per_label"])} 가격 순위</h2><p class="sub">상품 이름에 적힌 용량·개수로 계산했어요. 이름에 양이 없거나 읽기 어려운 상품은 아래쪽에 두었어요. '
                     f'어제보다 5% 넘게 바뀐 상품은 ‘올랐어요·내렸어요’로 표시해요.</p><div style="overflow-x:auto"><table class="rtab"><thead><tr><th>#</th><th></th><th>상품</th><th style="text-align:right">가격</th></tr></thead><tbody>{rows}</tbody></table></div></section>')
        # 브랜드별 최저 (폴센트식 '브랜드별 가격비교')
        brand_html = ''
        pl = c['per_label']
        bitems = []
        for x in items:
            u = x.get('up')
            if not u:
                sp = spec(x['n'], x['p']) or {}
                u = next((v for l, v in sp.get('u', []) if l == pl), None)
            if u:
                bitems.append(dict(x, up=u))
        if bitems:
            bmap = {}
            for x in bitems:
                w = re.findall(r'[가-힣A-Za-z]+', re.sub(r'^\[[^\]]*\]\s*', '', x['n']))
                b = w[0] if w else ''
                if not b or b in (c['name'], '국내산', '무라벨', '대용량', '로켓프레시', '프리미엄', '기타'):
                    continue
                if b not in bmap or x['up'] < bmap[b]['up']:
                    bmap[b] = dict(x, _cnt=bmap.get(b, {}).get('_cnt', 0))
                bmap[b]['_cnt'] = bmap[b].get('_cnt', 0) + 1
            br = sorted(bmap.items(), key=lambda kv: kv[1]['up'])[:12]
            if len(br) >= 2:
                b0 = br[0][1]['up']
                brand_html = (f'<section class="card"><h2>{E(c["name"])} 브랜드별 {E(c["per_label"])} 가격비교</h2><p class="sub">브랜드마다 오늘 {E(c["per_label"])} 가장 저렴한 상품이에요. 같은 {E(c["name"])}{"이라도" if (ord(c["name"][-1]) - 0xAC00) % 28 else "라도"} 브랜드와 묶음에 따라 차이가 커요.</p>'
                              '<div style="overflow-x:auto"><table class="rtab"><thead><tr><th>브랜드</th><th>가장 저렴한 상품</th><th style="text-align:right">' + E(c['per_label']) + '</th><th style="text-align:right">차이</th></tr></thead><tbody>'
                              + ''.join(f'<tr><td><b>{E(b)}</b><small>{v["_cnt"]}개 비교</small></td><td class="n"><a href="{E(url_path("상품", str(v["id"])))}">{E(v["n"])}</a></td><td class="p">{uwon(v["up"])}</td><td class="p">' + ('가장 저렴' if v['up'] == b0 else f'+{round((v["up"] / b0 - 1) * 100)}%') + '</td></tr>' for b, v in br)
                              + '</tbody></table></div></section>')
        gone = cc.get('gone') or []
        gone_html = ''
        if gone:
            gone_html = ('<section class="card"><h2>어제 핫딜, 오늘은 목록에서 사라졌어요</h2><p class="sub">품절됐거나 판매가 끝났을 수 있어요.</p><ul class="plain">'
                         + ''.join(f'<li>{E(g["n"])}' + (f' <span class="muted">(마지막 {won(g["p"])})</span>' if g.get('p') else '') + '</li>' for g in gone) + '</ul></section>')
        tips = '<section class="card"><h2>' + E(c['name']) + ' 저렴하게 사는 법</h2><ul class="plain tips">' + ''.join(f'<li>{E(t)}</li>' for t in c['tips']) + '</ul></section>'
        faqs = [tuple(f) for f in c['faq']]
        if live and cc.get('min'):
            best = ups[0] if ups else None
            faqs.insert(0, (f'오늘 {c["name"]} 가장 저렴한 건 얼마예요?',
                            f'{when} 기준으로 {c["per_label"]} 가장 저렴한 값은 {uwon(cc["min"])}이에요' + (f'({best["n"]}, {won(best["p"])})' if best else '') + '. 가격은 수시로 바뀌니 판매처에서 꼭 다시 확인하세요.'))
        G_ = GUIDE.get(slug, {})
        faqs += [tuple(f) for f in G_.get('faq', [])]
        faqs.append((f'{c["name"]} 가격은 언제 다시 확인해요?', f'{c["name"]}은(는) 매일 새벽 쿠팡 파트너스 API로 {c["per_label"]} 가격을 새로 계산해요. 확인한 날짜와 시각을 위쪽에 함께 적어 둬요.'))
        tips += ''.join(f'<section class="card"><h2>{E(h)}</h2><p>{E(t)}</p></section>' for h, t in G_.get('sec', []))
        intro = (f'<section class="dl-hero"><p class="ey">생필품 핫딜 · {E(c["group"])}</p><h1>{E(c["name"])} 언제 사야 저렴할까?<br>오늘 {E(c["per_label"])} 최저가·브랜드별 비교</h1><p>{E(c["intro"])}</p></section>')
        body = (f'<div class="dl">{intro}<p class="dl-note" style="margin:10px 4px 0;color:#4E5968">※ {E(CP_DIS)}</p>{stats}{hot_html}{room_btn("cat")}{cp_html}{chart}{brand_html}{table}{gone_html}{tips}{H["faq_html"](faqs)}'
                + (f'<section class="card"><h2>다른 생필품 최저가</h2><div class="cats">' + ''.join(
                    f'<a class="cat" href="{E(url_path("핫딜", o["slug"]))}"><b>{E(o["name"])}</b>{cimg(o["slug"])}<span>{E(o["per_label"])} 비교</span></a>' for o in cat if o['group'] == c['group'] and o['slug'] != slug) + '</div></section>')
                + f'<p class="dl-note">{E(H["DISCLOSURE"])} 가격은 쿠팡 파트너스 API로 확인한 값이며, 실제 결제 금액(쿠폰·배송비)과 다를 수 있어요.</p></div>')
        title = f'{c["name"]} 언제 사야 저렴할까? {c["per_label"]} 최저가·브랜드별 가격비교' + (f' ({kdate(D["date"])})' if live else '')
        desc = f'{c["name"]} 상품 {cc.get("n", 0):,}개의 {c["per_label"]} 가격을 매일 비교해요.' + (f' 오늘 {c["per_label"]} 최저 {uwon(cc["min"])}.' if cc.get('min') else '') + ' 평소보다 저렴한 핫딜, 오른 상품, 품절 표시까지 한눈에.'
        ld = [H['faq_ld'](faqs)]
        if ups:
            ld.append({'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'{c["name"]} {c["per_label"]} 최저가 순위', 'itemListElement': [
                {'@type': 'ListItem', 'position': i + 1, 'item': {'@type': 'Product', 'name': x['n'], 'image': x.get('i') or None,
                 'offers': {'@type': 'Offer', 'price': x['p'], 'priceCurrency': 'KRW', 'url': x['l']}}} for i, x in enumerate(ups[:10])]})
        index_ok = live and cc.get('n', 0) >= 5
        write(p, page(title, desc, p, body, crumbs=[('생필품 핫딜', hub), (c['name'], p)], jsonld=ld,
                      extra_head=OG + CSS, noindex=not index_ok, scripts=JS))
        if index_ok:
            urls.append(p)

    # ------------------------------------------------ 허브 /핫딜/
    tt = toss_tiles()
    _te = [t.get('ends', '') for t in toss if t.get('ends') and not t.get('soldout')]
    toss_end = ''
    for _e in sorted(_te):
        try:
            if datetime.datetime.fromisoformat(_e) >= now:
                toss_end = _e; break
        except ValueError:
            pass
    _by = {}
    for x in D.get('hub', []):
        _by.setdefault(x['c'], []).append(x)
    hub_items, _k = [], 0
    while len(hub_items) < 24 and any(_by.values()):
        for c0 in list(_by):
            if _by[c0] and len(_by[c0]) > _k:
                pass
        for c0 in sorted(_by, key=lambda c0: -(_by[c0][0]['s'] if _by[c0] else -1)):
            if _by[c0]:
                hub_items.append(_by[c0].pop(0))
            if len(hub_items) >= 24:
                break
    hub_tiles = [tile(x['n'], x['l'], x['p'], x.get('usual'), x.get('up'), x.get('pl', ''), x.get('hot', ''), '', f"{x.get('cn', '')} · {x.get('m', '')}", x.get('i', ''), rel='nofollow noopener') for x in hub_items]
    _gtoday = (D.get('gold') or {}).get('d', '') == now.strftime('%Y-%m-%d')   # 오늘 골드박스만(지난 특가는 안 보여 줌)
    gold = [x for x in (D.get('gold') or {}).get('items', []) if _gtoday and 'AFFTDP' not in x.get('l', '') and '체크인' not in x.get('n', '')]
    cp_all = gold
    _gd = (D.get('gold') or {}).get('d', '')
    gold_end = f'{_gd}T23:59:59+09:00' if _gd else ''
    cp_tiles = [tile(x['n'], x['l'], x['p'], x.get('usual'), None, '', ('평소보다 ' + str(x['drop']) + '% 저렴해요') if (x.get('drop') or 0) >= 5 else '골드박스', '' if (x.get('drop') or 0) >= 5 else 'blue', x.get('m', '쿠팡'), x.get('i', ''), extra=(f'<span class="cd" data-end="{gold_end}"></span>' if gold_end else '')) for x in gold[:12]]
    best_html = ''
    for cid, B in ((D.get('best') or {}).get('cats') or {}).items():
        if cid not in ('1012', '1014', '1013', '1011'):
            continue
        best_html += (f'<h3 class="sub" style="margin:14px 0 8px;font-size:15px;color:#191F28;font-weight:700">{E(B["name"])} 많이 팔리는 TOP 6</h3><div class="dl-grid">'
                      + ''.join(tile(x['n'], x['l'], x['p'], None, None, '', f'{k}위', 'grey', x.get('m', '쿠팡'), x.get('i', ''), rank=None) for k, x in enumerate(B['items'][:6], 1)) + '</div>')
    # 카톡방용 글 — 평소(정가)보다 50% 이상 저렴한 것만
    def _off(price, ref):
        try:
            return int((1 - float(price) / float(ref)) * 100) if price and ref and float(ref) > float(price) else 0
        except (TypeError, ValueError):
            return 0
    pool = []
    for t in toss:
        try:
            if t.get('ends') and datetime.datetime.fromisoformat(t['ends']) < now:
                continue
        except ValueError:
            pass
        if t.get('soldout'):
            continue
        o = _off(t.get('price'), t.get('was'))
        if o >= 50:
            pool.append((o, 'toss', t))
    for x in list(hub_items) + list(gold):
        o = _off(x.get('p'), x.get('usual'))
        if o >= 50:
            pool.append((o, 'cp', x))
    pool.sort(key=lambda z: -z[0])
    seen = set(); picks = []
    for o, kind, x in pool:
        key = x.get('url') or x.get('l')
        if key in seen:
            continue
        seen.add(key); picks.append((o, kind, x))
    def _lines(sel, head):
        L = [head, '']
        for i, (o, kind, x) in enumerate(sel, 1):
            if kind == 'toss':
                L += [f'{i}. [{o}% ↓] {x.get("name", "")[:45]}', f'   {won(x.get("price"))} (정가 {won(x.get("was"))})', f'   👉 {x["url"]}', '']
            else:
                L += [f'{i}. [{o}% ↓] {x["n"][:40]}', f'   {won(x["p"])} (평소 {won(x["usual"])})', f'   👉 {x["l"]}', '']
        L += ['-50% 이상인 것만 골랐어요 · 가격은 수시로 바뀌니 구매 전에 확인하세요.', '※ ' + CP_DIS, '※ ' + TOSS_DIS]
        return '\n'.join(L)
    _d = kdate(D.get("date", now.date().isoformat()))
    ktext = _lines(picks[:6], f'🔥 오늘 -50% 이상 생필품 ({_d})') if picks else ''
    etext = _lines(picks[6:12] or picks[:6], f'🌙 저녁에 다시 보는 반값 특가 ({_d})') if picks else ''
    total = D.get('total', 0)
    jm = ''
    _menu = [('🔥', '오늘 특가', '#toss', '선착순·골드박스'), ('🧻', '생필품', url_path('생필품'), '휴지·세제·물티슈'), ('🍚', '먹거리', url_path('먹거리'), '생수·라면·쌀'),
             ('🗽', '아마존 직구(면세)', url_path('아마존'), '면세 200달러'), ('🛍', '알리 최저가', url_path('알리'), '소품·케이블'), ('✈️', '여행지 추천', url_path('여행'), '일본·동남아·제주'),
             ('🏘️', '우리동네 업체', url_path('우리동네'), '전화·지도'), ('🔧', '고치는 물건', url_path('고치기'), '혼자 고치기')]
    toc = ('<nav class="card" aria-label="카테고리" style="padding:14px"><h2 style="margin:0 0 10px;font-size:18px">무엇을 찾으세요?</h2>'
           '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px">'
           + ''.join((f'<a href="{E(u)}" style="' if u else '<div aria-disabled="true" style="opacity:.45;')
                     + 'display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;min-height:86px;border-radius:16px;background:#F4F3FF;text-decoration:none;color:#191F28;text-align:center;padding:8px 4px">'
                     + f'<span style="font-size:26px;line-height:1">{ic}</span><b style="font-size:14.5px;line-height:1.3">{E(n)}</b><span style="font-size:11.5px;color:#6B7684;line-height:1.3">{E(d)}</span>'
                     + ('</a>' if u else '</div>') for ic, n, u, d in _menu)
           + '</div></nav>')
    # 오늘 특가: 선착순 + 골드박스를 한 칸에 (할인율 순, 필터, 할배 검사 도장, 놓친 특가)
    def _pct(price, ref):
        try:
            return int((1 - float(price) / float(ref)) * 100) if price and ref and float(ref) > float(price) else 0
        except (TypeError, ValueError):
            return 0
    tday, missed = [], []
    for t in toss:
        exp = False
        try:
            exp = bool(t.get('ends')) and datetime.datetime.fromisoformat(t['ends']) < now
        except ValueError:
            pass
        o = _pct(t.get('price'), t.get('was'))
        if exp:
            if t.get('price'):
                missed.append((o, t))
            continue
        if t.get('soldout'):
            continue
        if not t.get('price'):
            # 가격은 토스 앱에서만 보여요 → 가격 대신 '토스에서 가격 확인' + 조회 수 + 남은 시간
            ends = t.get('ends', '')
            _b, _c = ('30일 내 최저가', 'ok') if t.get('low') else ('선착순', 'blue')
            _v = f'<span class="ml">👀 {E(t["views"])}명이 봤어요</span>' if t.get('views') else ''
            tday.append((-1, 'toss', 0, f'<a class="dt" href="{E(t["url"])}" target="_blank" rel="nofollow sponsored noopener"><span class="sq">{img(t.get("img", ""), t.get("name", ""))}'
                         f'<span class="bd {_c}">{E(_b)}</span></span><span class="nm">{E(t.get("name", ""))}</span>'
                         f'<span class="pr" style="font-size:15px;color:#3B3FB6">토스에서 가격 확인 ›</span>{_v}'
                         + (f'<span class="cd" data-end="{E(ends)}"></span>' if ends else '') + '</a>'))
            continue
        ok = bool(t.get('low'))
        ends = t.get('ends', '')
        tday.append((o, 'toss', t.get('price'), tile(t.get('name', ''), t['url'], t.get('price'), t.get('was'), t.get('up'), t.get('per_label', ''),
                     '가격 검사 통과' if ok else '선착순', 'ok' if ok else 'blue', '선착순 특가 · 수량 한정', t.get('img', ''),
                     extra=(f'<span class="cd" data-end="{E(ends)}"></span>' if ends else ''))))
    for x in gold[:16]:
        o = _pct(x.get('p'), x.get('usual'))
        ok = (x.get('drop') or 0) >= 5 and o > 0
        tday.append((o, 'gold', x.get('p'), tile(x['n'], x['l'], x['p'], x.get('usual'), None, '', '가격 검사 통과' if ok else '골드박스', 'ok' if ok else 'blue',
                     '쿠팡 골드박스 · 오늘만', x.get('i', ''), extra=(f'<span class="cd" data-end="{gold_end}"></span>' if gold_end else ''))))
    tday.sort(key=lambda z: -z[0])
    grid = ''.join(h.replace('<a class="dt"', f'<a class="dt{" hv" if o >= 50 else ""}" data-k="{k}" data-o="{o}" data-p="{int(pr or 0)}"', 1).replace('<span class="sq">', '<span class="sq"><span class="stp" aria-label="가격 검인">가격<br>검인</span>' if o >= 50 else '<span class="sq">', 1) for o, k, pr, h in tday)
    # 메인 맨 위: 만수반점 주문 전표 (오늘 가장 많이 내린 3개)
    _slip = []
    for t in toss:
        try:
            if t.get('ends') and datetime.datetime.fromisoformat(t['ends']) < now:
                continue
        except ValueError:
            pass
        # 뻥튀기 없음: 30일 최저가가 확인된 것만, 판매처 정가 대비 80% 넘는 할인은 정가가 부풀려졌을 수 있어 빼요
        if t.get('price') and t.get('was') and not t.get('soldout') and t.get('low'):
            _slip.append((_pct(t['price'], t['was']), t.get('name', ''), t['price'], t['was'], t['url']))
    for x in gold:
        if x.get('p') and x.get('usual') and (x.get('drop') or 0) >= 5:
            _slip.append((_pct(x['p'], x['usual']), x['n'], x['p'], x['usual'], x['l']))
    _slip.sort(key=lambda z: -z[0]); _slip = [z for z in _slip if 0 < z[0] <= 80][:3]
    _sum = sum(int(z[2]) for z in _slip)
    _wd = '월화수목금토일'[now.weekday()]
    slip_li = ''.join(f'<li><a href="{E(u)}" target="_blank" rel="nofollow sponsored noopener"><span class="sn">{i}</span><span class="sm">{E(n.split(",")[0].strip()[:16])}</span><span class="sp"><s>{p2:,}</s> {p1:,}</span></a></li>'
                      for i, (o, n, p1, p2, u) in enumerate(((z[0], z[1], int(z[2]), int(z[3]), z[4]) for z in _slip), 1))
    hero = ('<section class="mh"><div class="slip"><span class="no">No. ' + now.strftime('%m%d') + '</span>'
            '<h1>오늘 진짜 저렴한 것만<br>골라 뒀어요</h1>'
            f'<p class="by">내시간에 · {now.month}월 {now.day}일 {_wd}요일</p>'
            + (f'<ul>{slip_li}</ul><div class="tot"><span>세 개 다 담아도</span><b>{_sum:,}원</b></div>' if _slip else
               '<p class="by" style="margin-top:14px">다음 선착순 특가는 밤 12시에 열려요. 열리면 여기에 제일 저렴한 것부터 적어 둘게요.</p>')
            + '<span class="seal" aria-hidden="true">뻥튀기<br>없음</span></div>'
            '<figure class="who"><video src="/v/hero.mp4" poster="/v/hero.jpg" autoplay muted loop playsinline preload="metadata" aria-label="내시간에와 웰시코기 콩떡이가 춤추는 영상"></video>'
            '<figcaption>웍 대신 장바구니 든 지 3년째</figcaption>'
            '<p>40년 짜장 볶던 손으로 이제 가격을 볶습니다. 정가 부풀린 할인은 피노키오 같아서 질색이에요.</p></figure></section>')
    _menu2 = [('오늘 특가', '#toss', '선착순·골드박스, 밤 12시 마감'), ('설 차례상 비용', url_path('설-차례상-비용'), '인원수별 얼마, 장보기 목록'), ('카테고리별 상품', url_path('카테고리'), '식품·생활·가전 많이 팔리는 순위'), ('생필품 최저가', url_path('생필품'), '휴지·세제·물티슈'), ('먹거리', url_path('먹거리'), '생수·라면·쌀'),
              ('아마존 직구(면세)', url_path('아마존'), '관세 0% 노트북·면세 200달러'), ('알리 최저가', url_path('알리'), '소품·케이블·정리함'),
              ('여행지 추천', url_path('여행'), '일본·동남아·제주'), ('우리동네 업체', url_path('우리동네'), '전화·지도로 바로'), ('착한가격 가게', url_path('착한가격업소'), '짜장면 5,000원·커트 8,000원 동네 가게'), ('고치는 물건', url_path('고치기'), '혼자 고치는 법')]
    board = ('<nav class="mb" aria-label="카테고리"><h2>장 보는 메뉴판</h2><p>필요한 걸 골라 들어가세요.</p><div class="mbg">'
             + ''.join(f'<a href="{E(u)}"><b>{E(n)}</b><i aria-hidden="true"></i><span>{E(d)}</span></a>' for n, u, d in _menu2) + '</div></nav>')
    deliver = (f'<a class="dv" href="{E(room)}" target="_blank" rel="noopener"><img src="/v/hero.jpg" alt="" loading="lazy"><span><b>-50% 이상일 때만 카톡으로 배달해 드려요</b>'
               '<span>하루 세 번, 낮 12시·저녁 8시·밤 10시. 철가방 대신 카톡방으로.</span></span><strong>내시간에 핫딜방 무료 입장</strong></a>') if room else ''
    missed.sort(key=lambda z: -z[0])
    _end = toss_end or gold_end
    chips = ''.join(f'<button type="button" class="tf{" on" if i == 0 else ""}" data-f="{f}">{n}</button>' for i, (f, n) in enumerate(
        (('all', '전체'), ('half', '반값 이상'), ('toss', '선착순'), ('gold', '골드박스'), ('cheap', '1만원 이하'))))
    today_html = (f'<section class="card" id="toss"><div class="th2"><h2>🔥 오늘 특가</h2><span class="nx" id="nx">다음 업데이트 12:00</span></div>'
                  + (timeline(_end, '선착순 특가 오늘 밤 12시 마감' if toss_end else '골드박스 오늘 밤 12시 마감') if _end and tday else '')
                  + (f'<div class="tfs" role="group" aria-label="오늘 특가 거르기">{chips}</div>'
                     '<p class="sub" style="margin:0 0 10px">할인율이 큰 순서예요. <b style="color:#0F6E56">가격 검사 통과</b>는 쿠팡 가격 기록이나 30일 최저가 표시로 진짜 저렴한지 확인한 상품이에요.</p>'
                     f'<div class="dl-grid" id="tgrid">{grid}</div><p class="tempty" id="tempty" hidden>이 조건에 맞는 특가가 지금은 없어요. 다른 버튼을 눌러 보세요.</p>'
                     if tday else
                     '<div class="tnone"><b>다음 선착순 특가는 밤 12시에 열려요</b><span>새 특가가 열리면 여기에 할인율 큰 순서로 바로 올려 둘게요.</span></div>')
                  + (('<div class="tmiss"><b>어제 놓친 특가 ' + str(len(missed)) + '개</b><span>'
                      + ' · '.join(f'{E(t.get("name", "").split(",")[0][:16])} {o}%' for o, t in missed[:4]) + ' (마감)</span></div>') if missed else '')
                  + (f'<a class="tkk" href="{E(room)}" target="_blank" rel="noopener"><b>-50% 이상일 때만 카톡으로 먼저 알려 드려요</b><span>내시간에 핫딜방 무료 입장 →</span></a>' if room else '')
                  + (f'<p class="dl-note" style="margin:10px 0 0">※ {E(TOSS_DIS)}<br>※ {E(CP_DIS)}</p>' if tday else '')
                  + '</section>')
    # 토스에서 지금 많이 팔리는 BEST (쉐어링크, 가격은 토스 앱에서만 보여요)
    _tb = _load('data/deals/toss_best.json', {'items': []}).get('items', [])[:24]
    toss_best_html = ''
    if _tb:
        _cells = ''.join(
            f'<a class="dt" href="{E(t["url"])}" target="_blank" rel="nofollow sponsored noopener"><span class="sq">{img(t.get("img", ""), t.get("name", ""))}'
            f'<span class="bd {"ok" if t.get("low") else "blue"}">{"30일 내 최저가" if t.get("low") else "BEST " + str(i + 1)}</span></span>'
            f'<span class="nm">{E(t.get("name", ""))}</span><span class="pr" style="font-size:15px;color:#3B3FB6">토스에서 가격 확인 ›</span>'
            + (f'<span class="ml">👀 {E(t["views"])}명이 봤어요</span>' if t.get('views') else '') + '</a>'
            for i, t in enumerate(_tb))
        toss_best_html = ('<section class="card" id="tossbest"><div class="th2"><h2>토스에서 지금 많이 팔리는 것</h2></div>'
                          '<p class="sub" style="margin:0 0 10px">토스쇼핑 판매량 순위예요. 가격은 토스 앱에서 확인할 수 있어요.</p>'
                          f'<div class="dl-grid">{_cells}</div><p class="dl-note" style="margin:10px 0 0">※ {E(TOSS_DIS)}</p></section>')
    # ---------- 새 메인 (2026-12 시안: 다나와·트립닷컴·폴센트 구성) ----------
    _pu = lambda pid: url_path('상품', str(pid))
    _unit = {'생수': '1L', '탄산수': '1L', '라면': '1개', '컵라면': '1개'}
    per1 = []
    for slug, C in (D.get('cats') or {}).items():
        if slug in _unit:
            its = sorted([x for x in C.get('items', []) if x.get('up') and x.get('id')], key=lambda x: x['up'])
            if its:
                per1.append((slug, its[0]))
    def nh_card(x, badge, note):
        return (f'<a class="nhc" href="{E(_pu(x["id"]))}"><span class="im">' + (f'<img src="{E(x["i"])}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if x.get('i') else '')
                + f'<em>{E(badge)}</em></span><span class="nt">{E(note)}</span><span class="nm">{E(x["n"])}</span><b>{won(x["p"])}</b>{spec_html(x["n"], x["p"], note.split(" ")[0])}</a>')
    per_html = ''.join(nh_card(x, f'{sl} 1위', f'{_unit[sl]}당 {uwon(x["up"])}') for sl, x in per1)
    _qk = [('계란 한 판', url_path('카테고리', '식품')), ('설 차례상 비용', url_path('설-차례상-비용')), ('생수 1L당', url_path('생필품')), ('기저귀', url_path('카테고리', '출산-유아')),
           ('라면', url_path('카테고리', '식품')), ('아마존 면세', url_path('아마존')), ('보일러 고장', url_path('우리동네'))]
    nh_search = ('<section class="nhs"><form class="nhq" role="search" onsubmit="return false"><label class="sr" for="nhq">무엇을 사려고요?</label>'
                 '<input id="nhq" type="search" placeholder="무엇을 사려고요? 생수, 라면, 기저귀, 물티슈…" autocomplete="off">'
                 '<button type="submit">확인</button></form><div class="nhr" id="nhr" hidden></div>'
                 '<div class="nhk"><b>많이 찾는</b>' + ''.join(f'<a href="{E(u)}">{E(k)}</a>' for k, u in _qk) + f'<span>{E(when)} 기준</span></div></section>')
    nh_hero = ('<section class="nhh nhph"><div class="nht"><span class="nhb">설 시즌</span><h1>생필품 최저가·핫딜,<br>사기 전에 10초 확인하세요</h1>'
               '<p>생수·라면·휴지·물티슈 같은 생필품 가격을 매일 기록해서 1개당 최저가와 오늘 핫딜을 알려 드려요. 밤 12시 마감 선착순 특가와 100원딜도 한눈에 볼 수 있어요.</p>'
               f'<a class="nhgo" href="{E(url_path("설-차례상-비용"))}">설 차례상 비용 보기</a></div>'
               '</section>')
    _sc = [('deal', '오늘 특가', '밤 12시 마감 선착순', '#toss'), ('living', '생필품 1개당 얼마', '휴지·생수·세제', url_path('생필품')),
           ('food', '먹거리', '과일·쌀·고기', url_path('먹거리')), ('free', '1000원·공짜', '1,000원 선착순·샘플·나눔', url_path('공짜')),
           ('airport', '여행', '항공·숙소 특가', url_path('여행')), ('direct', '해외직구', '아마존 면세', url_path('아마존')),
           ('market', '장터', '회원끼리 직거래', url_path('장터')), ('local', '동네 업체', '수리·정비 바로 전화', url_path('우리동네')),
           ('seollal', '설 차례상 비용', '인원수별 얼마', url_path('설-차례상-비용'))]
    nh_scene = ('<section class="nsc"><h2>무엇을 찾으세요?</h2><div class="nscg">'
                + ''.join(f'<a href="{E(u)}"><img src="/img/scene/{k}.webp" alt="" width="720" height="402" loading="lazy" decoding="async"><b>{E(t)}</b><span>{E(d)}</span></a>' for k, t, d, u in _sc)
                + '</div></section>')
    nh_promo = ('<section class="nhp">'
                f'<a href="#toss" class="r"><span>⏰ 토스 선착순 · 골드박스</span><b>오늘 밤 12시 마감 특가</b><i>아래 오늘 특가에서 보기</i></a>'
                f'<a href="{E(url_path("카테고리"))}"><span>🏆 카테고리별 상품</span><b>많이 팔리는 순위 {sum(len(B.get("items", [])) for B in ((D.get("best") or {}).get("cats") or {}).values()):,}개</b><i>식품·생활·가전·반려동물</i></a>'
                + (f'<a href="{E(room)}" target="_blank" rel="noopener" class="k"><span>💬 내시간에 핫딜방</span><b>-50% 이상만 하루 3번</b><i>무료 입장</i></a>' if room else '')
                + '</section>')
    nh_town = ('<section class="card"><div class="nhh2"><h2>📞 우리동네 업체 바로 전화</h2><a href="' + E(url_path('우리동네')) + '">전체 보기 ›</a></div>'
               '<p class="sub">전화번호 모은 업체 3만 곳 넘게 · 공공데이터 기준</p><div class="nhtw">'
               + ''.join(f'<a href="{E(url_path("우리동네"))}"><i>{ic}</i>{nm}</a>' for ic, nm in [('♨', '보일러'), ('❄', '수도 동파'), ('⤓', '하수구'), ('🔑', '열쇠'), ('🚗', '자동차 정비'), ('💊', '약국'), ('🩺', '병원'), ('🍗', '음식점')])
               + '</div></section>')
    nh_trust = ('<section class="nhtr">' + ''.join(f'<div><b>{a}</b><span>{b}</span></div>' for a, b in [
                ('⚖ 근거를 보여 줘요', '매일 모은 가격 기록과 1개당 가격으로 판단하고, 확인한 시각을 적어요'),
                ('🧾 광고가 아닌 가격순', '순서는 가격과 판매 순위로 정해요. 수수료는 받지만 순서를 바꾸지 않아요'),
                ('🔗 같은 가격', '쿠팡·토스 같은 상품 페이지로 연결돼요. 여기서 사도 내는 값은 같아요')]) + '</section>')
    # ---------- 뽐뿌식 메인 (2026-12-26: 머리말 검색 + 메뉴줄 + 촘촘한 목록 상자 + 오른쪽 칸) ----------
    def ppbox(title, more_url, inner, sid='', sub='', more='더보기'):
        return (f'<section class="ppb"' + (f' id="{sid}"' if sid else '') + f'><div class="ppbh"><h2>{title}</h2>'
                + (f'<span class="pps">{sub}</span>' if sub else '') + (f'<a href="{E(more_url)}">{more} ›</a>' if more_url else '') + f'</div>{inner}</section>')
    _wd2 = '월화수목금토일'[now.weekday()]
    pp_head = (f'<div class="pph"><h1>오늘의 생필품 핫딜·최저가</h1><span>{now.month}월 {now.day}일 {_wd2}요일 · ' + (f'{E(when)} 기준 · ' if when else '') + '매일 밤 12시 새 특가</span></div>')
    pp_today = today_html.replace('<section class="card" id="toss">', '<section class="ppb pptoday" id="toss">', 1).replace('class="dl-grid" id="tgrid"', 'class="pp-list" id="tgrid"', 1).replace('<p class="tempty" id="tempty" hidden>', (f'<button type="button" class="ppmore" onclick="document.getElementById(\'tgrid\').classList.add(\'all\');this.remove()">오늘 특가 {len(tday)}개 모두 보기 ▾</button>' if len(tday) > 30 else '') + '<p class="tempty" id="tempty" hidden>', 1)
    pp_best = toss_best_html.replace('<section class="card" id="tossbest">', '<section class="ppb" id="tossbest">', 1).replace('class="dl-grid"', 'class="pp-list"', 1)
    pp_board = ppbox('🔥 핫딜 게시판 <small>회원 제보</small>', url_path('핫딜'),
                     '<ol class="pp-rows" id="pphot"><li class="ppe">불러오는 중…</li></ol>'
                     f'<a class="ppw" href="{E(url_path("핫딜"))}?w=1">✏ 특가 제보하기 <small>+30P</small></a>')
    pp_market = ppbox('🤝 장터 새 글', url_path('장터'), '<ol class="pp-rows" id="ppmk"><li class="ppe">불러오는 중…</li></ol>')
    pp_per = ppbox('1개당 얼마? 오늘 단가 1위', url_path('생필품'), f'<div class="pp-list pp-per">{per_html}</div>', sub='용량·개수로 나눈 진짜 가격') if per_html else ''
    pp_cpbest = ppbox('쿠팡 카테고리 베스트', url_path('카테고리'), best_html.replace('class="dl-grid"', 'class="pp-list"')) if best_html else ''
    pp_cats = ppbox('품목별 최저가', '', f'<div class="cats pp-cats">{"".join(cat_tiles)}</div>', sid='cats', sub='누르면 단위 가격 순위·가격 흐름')
    pp_town = ppbox('📞 우리동네 업체 바로 전화', url_path('우리동네'), '<div class="pp-tags">'
                    + f'<a href="{E(url_path("착한가격업소"))}" style="border-color:#2E3192;color:#2E3192;font-weight:700">🏷 우리 동네 착한가격 가게</a>' + ''.join(f'<a href="{E(url_path("우리동네"))}">{ic} {nm}</a>' for ic, nm in [('♨', '보일러'), ('❄', '수도 동파'), ('⤓', '하수구'), ('🔑', '열쇠'), ('🚗', '자동차 정비'), ('💊', '약국'), ('🩺', '병원'), ('🍗', '음식점')])
                    + '</div>', sub='전화번호 모은 업체 3만 곳 넘게')
    side_login = ('<div class="ppb ppme"><b>내시간에 회원</b><p>특가 제보 +30P · 댓글 +2P · 출석 +10P</p>'
                  f'<a class="ppk" href="{E(url_path("핫딜"))}">카카오로 시작 · 출석체크</a></div>')
    side_room = (f'<a class="ppb ppkk" href="{E(room)}" target="_blank" rel="noopener"><b>💬 내시간에 핫딜방</b><span>-50% 이상만 하루 3번<br>낮 12시·저녁 8시·밤 10시</span><i>무료 입장 ›</i></a>') if room else ''
    side_rank = ('<div class="ppb"><div class="ppbh"><h2>많이 찾는 검색어</h2></div><ol class="pp-rank">'
                 + ''.join(f'<li><a href="{E(u)}"><i>{i}</i>{E(k)}</a></li>' for i, (k, u) in enumerate(_qk, 1)) + '</ol></div>')
    side_menu = ('<nav class="ppb" aria-label="바로가기"><div class="ppbh"><h2>바로가기</h2></div><ul class="pp-menu2">'
                 + ''.join(f'<li><a href="{E(u)}"><b>{E(n)}</b><span>{E(d)}</span></a></li>' for n, u, d in _menu2) + '</ul></nav>')
    side_note = ('<div class="ppb"><div class="ppbh"><h2>알려 드려요</h2></div><ul class="pp-note">'
                 + ''.join(f'<li><b>{a}</b> {b}</li>' for a, b in [('근거', '매일 모은 가격 기록·1개당 가격으로 판단해요'), ('순서', '광고가 아닌 가격·판매 순위로 정해요'), ('가격', '쿠팡·토스 같은 상품 페이지로 연결돼요. 내는 값은 같아요')]) + '</ul></div>')
    pp_js = ("<script>(function(){var N=window.NSG||{};function esc(t){return String(t==null?'':t).replace(/[&<>\"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]})}"
             "function when(s){var d=new Date(s),n=new Date();return d.toDateString()===n.toDateString()?d.toTimeString().slice(0,5):(d.getMonth()+1)+'/'+d.getDate()}"
             "function load(id,path,row,empty){var el=document.getElementById(id);if(!el)return;if(!N.api){el.innerHTML='<li class=\"ppe\">'+empty+'</li>';return}"
             "fetch(N.api+'/rest/v1/'+path,{headers:{apikey:N.key,Authorization:'Bearer '+N.key}}).then(function(r){return r.json()}).then(function(R){"
             "var ok=Array.isArray(R)&&R.length;el.innerHTML=ok?R.map(row).join(''):'<li class=\"ppe\">'+(empty||'불러오는 중…')+'</li>';if(!ok&&!empty)el.innerHTML='<li class=\"ppe\">아직 회원 제보가 없어요. 오늘 찾은 특가를 첫 번째로 올려 주세요! (+30P)</li>'}).catch(function(){el.innerHTML='<li class=\"ppe\">'+(empty||'아직 회원 제보가 없어요. 오늘 찾은 특가를 첫 번째로 올려 주세요! (+30P)')+'</li>'})}"
             "load('pphot','deals_public?select=id,mall,title,price,ship,up,comments,created_at&ended=is.false&order=id.desc&limit=10',function(d){return '<li'+(d.up>=10?' class=\"hot\"':'')+'><a href=\"/핫딜/글/'+d.id+'/\">'+(d.up>=10?'<em class=\"tg r\">인기</em>':'')+'<b class=\"ml\">['+esc(d.mall)+']</b> '+esc(d.title)+' <span class=\"pc\">('+(+d.price||0).toLocaleString('ko-KR')+'원/'+esc(d.ship)+')</span>'+(d.comments?' <b class=\"cm\">'+d.comments+'</b>':'')+'</a><span class=\"mt\">'+when(d.created_at)+(d.up?' · 추천 '+d.up:'')+'</span></li>'},'');function auto(){var el=document.getElementById('pphot');if(!el||el.querySelector('li:not(.ppe)'))return;fetch('/auto-deals/').then(function(r){return r.json()}).then(function(j){var A=(j.items||[]).slice(0,10);if(!A.length){el.innerHTML='<li class=\"ppe\">아직 제보가 없어요. 첫 특가를 올려 주세요!</li>';return}el.innerHTML=A.map(function(d){return '<li><a href=\"'+esc(d.u)+'\" target=\"_blank\" rel=\"nofollow sponsored noopener\"><em class=\"tg\">자동</em><b class=\"ml\">['+esc(d.m)+']</b> '+esc(d.n)+(d.p?' <span class=\"pc\">('+d.p.toLocaleString('ko-KR')+'원)</span>':'')+'</a><span class=\"mt\">'+esc(d.k)+'</span></li>'}).join('')}).catch(function(){})}setTimeout(auto,2500);"
             "load('ppmk','market_public?select=*&order=id.desc&limit=6',function(d){return '<li><a href=\"/장터/글/'+d.id+'/\"><b class=\"ml\">['+esc(d.cat)+']</b> '+esc(d.title)+' <span class=\"pc\">'+(+d.price||0).toLocaleString('ko-KR')+'원</span></a><span class=\"mt\">'+esc(d.region||'지역 미정')+' · '+when(d.bumped_at||d.created_at)+'</span></li>'},'아직 글이 없어요.')"
             "})()</script>")
    body = (f'<div class="dl pp-home">{pp_head}<div class="ppg"><div class="ppm">'
            + pp_today
            + f'<div class="pp2"><div>{pp_per}{pp_board}{pp_market}</div><div>{pp_best}</div></div>'
            + pp_cpbest + pp_cats + pp_town
            + ('<section class="ppb ppintro"><div class="ppbh"><h2>내시간에는 이런 곳이에요</h2></div><div class="ppit">'
               '<p><b>내시간에</b>는 생수·라면·휴지·물티슈·세제 같은 생필품 가격을 매일 기록해서 <b>1개당 최저가</b>와 <b>오늘 핫딜</b>을 한곳에 모은 사이트예요. '
               '토스쇼핑 선착순 특가(매일 밤 12시 마감), 쿠팡 골드박스, 1,000원·공짜 딜을 날마다 새로 올리고, 회원들이 직접 찾은 특가는 <a href="/핫딜/">핫딜 게시판</a>에서 추천·댓글로 함께 확인해요.</p>'
               '<p>용량과 개수가 다른 상품도 1L당·1롤당·100매당 가격으로 바꿔 줄을 세우기 때문에 어느 쪽이 진짜 저렴한지 바로 보여요. '
               '해외직구(아마존 면세 200달러), 여행 특가, 동네 수리·정비 업체 전화번호도 함께 찾을 수 있어요.</p></div></section>')
            + H['faq_html'](HUB_FAQ)
            + f'<p class="dl-note">{E(H["DISCLOSURE"])} 토스쇼핑 링크는 쉐어링크 활동의 일환으로 일정액의 수수료를 받을 수 있어요. 쿠팡 가격은 쿠팡 파트너스 API로 확인한 값이에요.</p></div>'
            + f'<aside class="pps2">{side_login}{side_room}{side_rank}{side_menu}{side_note}</aside></div></div>' + pp_js)
    # 핫딜 게시판·메인 게시판 상자에 붙일 '자동' 특가 (내시간에가 찾은 것, 회원 글과 구분해 표시)
    _auto = []
    for t in toss:
        try:
            if t.get('ends') and datetime.datetime.fromisoformat(t['ends']) < now:
                continue
        except ValueError:
            pass
        if t.get('soldout') or not t.get('url'):
            continue
        _auto.append({'m': '토스쇼핑', 'n': t.get('name', ''), 'u': t['url'], 'p': int(t.get('price') or 0), 'w': int(t.get('was') or 0), 'i': t.get('img', ''), 'v': t.get('views', ''), 'k': '선착순', 's': '토스 앱'})
    for x in gold[:16]:
        _auto.append({'m': '쿠팡', 'n': x['n'], 'u': x['l'], 'p': int(x.get('p') or 0), 'w': int(x.get('usual') or 0), 'i': x.get('i', ''), 'v': '', 'k': '골드박스', 's': '로켓배송' if x.get('r') else '판매자 배송'})
    # 카테고리 오른쪽 칸 '오늘 특가'용: 평소보다 많이 내린 상품 (가격 기록 기준)
    _sd = []
    for x in (D.get('hub') or []):
        if not (x.get('l') and x.get('p') and x.get('s')):
            continue
        _sd.append({'n': x.get('n', ''), 'c': x.get('cn') or x.get('c', ''), 'u': x['l'], 'p': int(x['p']), 'd': int(x['s']), 'i': x.get('i', ''), 'm': x.get('m', '쿠팡')})
    write(url_path('side-deals'), json.dumps({'d': now.strftime('%Y-%m-%d'), 'items': _sd[:80]}, ensure_ascii=False, separators=(',', ':')))
    write(url_path('auto-deals'), json.dumps({'d': now.strftime('%Y-%m-%d'), 'items': _auto[:40]}, ensure_ascii=False, separators=(',', ':')))
    # 핫딜 게시판 위 '인기 검색어' 칩 (키워드 검색량 순서만 쓰고 숫자는 넣지 않아요)
    try:
        _pk = list(dict.fromkeys(w for w in (_load('data/keywords/keywords.json', {}).get('popular') or []) if w))[:12]
    except Exception:
        _pk = []
    write(url_path('hot-kw'), json.dumps({'d': now.strftime('%Y-%m-%d'), 'kw': _pk}, ensure_ascii=False, separators=(',', ':')))
    # 메인 검색용 목록 (상품 페이지 + 주요 페이지)
    _idx = [[x['n'], _pu(x['id']), int(x['p'])] for x in {**{y['id']: y for C in (D.get('cats') or {}).values() for y in C.get('items', []) if y.get('id')},
                                                          **{y['id']: y for B in ((D.get('best') or {}).get('cats') or {}).values() for y in B.get('items', []) if y.get('id')},
                                                          **{y['id']: y for y in (D.get('gold') or {}).get('items', []) if y.get('id')}}.values() if x.get('p')]
    _idx += [[n, u, 0] for n, u in [('설 차례상 비용', url_path('설-차례상-비용')), ('카테고리별 상품', url_path('카테고리')), ('생필품 최저가 1개당 가격', url_path('생필품')),
                                    ('아마존 직구 면세', url_path('아마존')), ('알리 최저가', url_path('알리')), ('여행지 추천', url_path('여행')), ('우리동네 업체 전화', url_path('우리동네'))]]
    write(url_path('nh-index'), json.dumps(_idx, ensure_ascii=False, separators=(',', ':')))
    _tp = sorted([t for t in toss if t.get('price') and t.get('was') and t['price'] < t['was']], key=lambda t: t['price'] / t['was'])[:20]
    _tn = ', '.join(f"{__import__('re').split(r'[,(/]', t['name'])[0].strip()[:16].strip()} {t['price']:,}원" for t in _tp[:3])
    _ld_today = ({'@context': 'https://schema.org', '@type': 'ItemList', 'name': '오늘 생필품 핫딜·최저가 특가', 'numberOfItems': len(_tp), 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'item': {'@type': 'Product', 'name': t['name'], **({'image': t['img']} if t.get('img') else {}),
         'offers': {'@type': 'Offer', 'price': t['price'], 'priceCurrency': 'KRW', 'url': t['url'], 'availability': 'https://schema.org/InStock'}}} for i, t in enumerate(_tp)]}
                 if len(_tp) >= 3 else None)
    write(hub, page('생필품 최저가·핫딜 오늘 특가 모음 - 100원딜·1개당 가격 비교 | 내시간에',
                    (f'오늘 핫딜: {_tn} 등. ' if _tn else '') + f'생수·라면·물티슈·휴지 등 생필품 {len(cat)}가지 최저가를 매일 1개당 가격으로 비교하고, 밤 12시 마감 선착순 특가·100원딜·쿠팡 골드박스 핫딜을 모았어요.',
                    hub, body, crumbs=None, jsonld=[x for x in [H['faq_ld'](HUB_FAQ), {'@context': 'https://schema.org', '@type': 'WebSite', 'name': '내시간에', 'url': H['abs_url']('/'),
                    'potentialAction': {'@type': 'SearchAction', 'target': H['abs_url']('/') + '?q={search_term_string}', 'query-input': 'required name=search_term_string'}}, _ld_today] if x], extra_head=OG + CSS + HUBCSS + NHCSS, scripts=JS + NHJS))
    # 방장용: 오늘 카톡방 글 한 번에 복사 (/카톡글/, 검색 제외)
    _ap = (os.environ.get('ADMIN_PATH') or '').strip().strip('/')
    kp = url_path(_ap) if _ap else None
    print('방장 페이지:', ('있음 len=%d h=%s' % (len(_ap), __import__('hashlib').sha1(_ap.encode()).hexdigest()[:8])) if _ap else '없음')
    def kbox(title, tid, txt):
        if not txt:
            return f'<section class="card kbox" style="margin-top:14px"><h2>{title}</h2><p>아직 글이 없어요. 새벽에 가격을 모은 뒤 생겨요.</p></section>'
        return (f'<section class="card kbox" style="margin-top:14px"><h2>{title}</h2><p>원하는 대로 고친 뒤 버튼을 누르면 고친 그대로 복사돼요. ({E(when)} 기준)</p>'
                f'<button type="button" class="kbtn kc" data-t="{tid}" style="min-height:60px;font-size:18px">{title} 복사하기</button>'
                f'<a class="kbtn ghost" href="kakaotalk://launch">카카오톡 열기</a>'
                f'<textarea id="{tid}" aria-label="{title}" style="min-height:380px">{E(txt)}</textarea></section>')
    kbody = '<div class="dl">' + kbox('아침 글', 'ktext', ktext) + kbox('저녁 글', 'etext', etext) + '</div>'
    if kp: write(kp, page('오늘의 카톡방 글 | 내시간에', '오늘의 생필품 핫딜 카톡방 글', kp, kbody, extra_head=OG + CSS, noindex=True, scripts=JS))
    # ------------------------------------------------ 카테고리 페이지 (생필품 · 먹거리 · 차량용품)
    def gtab(href, ic, lab, on=False):
        return (f'<a class="gtab{" on" if on else ""}" href="{E(href)}"' + (' aria-current="page"' if on else '') + f'><span class="gi" aria-hidden="true">{ic}</span><span>{E(lab)}</span></a>')

    def gchips(cur):
        return ('<nav class="card gtabs" aria-label="최저가 분류">' + ''.join(gtab(url_path(n), ic, n, n == cur) for ic, n in (('🧻', '생필품'), ('🍚', '먹거리')))
                + gtab('/#cats', '🔥', '품목별 최저가') + '</nav>')
    GROUPS = [('생필품', ('생활용품', '주방', '육아'), '휴지·물티슈·세제·샴푸', '두루마리 화장지, 물티슈, 액체 세탁세제, 주방세제, 샴푸, 치약, 기저귀, 지퍼백, 쓰레기봉투처럼 떨어지면 바로 사야 하는 생필품'),
              ('먹거리', ('먹거리',), '생수·라면·쌀·고기', '생수, 라면, 즉석밥, 쌀, 계란, 우유, 삼겹살, 닭가슴살, 커피믹스처럼 매주 장바구니에 들어가는 먹거리')]
    for gname, gset, short, longd in GROUPS:
        gp = url_path(gname)
        gcats = [c for c in cat if c['group'] in gset]
        hot_all, tiles_g = [], []
        for c in gcats:
            cc = (D.get('cats') or {}).get(c['slug']) or {}
            hid = set(cc.get('hot', []))
            for x in cc.get('items', []):
                if x['id'] in hid:
                    hot_all.append((c, x))
            tiles_g.append(cat_tiles[cat.index(c)])
        hot_all.sort(key=lambda t: -((t[1].get('usual') or t[1]['p']) - t[1]['p']) / max(t[1].get('usual') or t[1]['p'], 1))
        hot_html = ''.join(tile(x['n'], x['l'], x['p'], x.get('usual'), x.get('up'), c['per_label'], x.get('hot', '') or c['name'], '', x.get('m', ''), x.get('i', '')) for c, x in hot_all[:12])
        gfaq = GFAQ[gname]
        if not hot_all:
            for c in gcats:
                for x in (((D.get('cats') or {}).get(c['slug']) or {}).get('items') or [])[:1]:
                    if x.get('p'):
                        hot_all.append((c, x))
        _gr = [(x['n'].split(',')[0].strip()[:16], f"{int(x['usual']):,}" if x.get('usual') and x['usual'] > x['p'] else '', f"{int(x['p']):,}", x['l'], 1) for c, x in hot_all[:3]]
        _gsum = sum(int(x['p']) for c, x in hot_all[:3])
        gbody = (f'<div class="dl mhub">' + slip_hero(f'No. {now.strftime("%m%d")}', f'{gname} 오늘 최저가<br>단위 가격으로 골랐어요',
                                                   f'{"1롤당·100매당·1L당" if gname == "생필품" else "1L당·1봉당·1kg당"} 가격으로 줄 세움 · {now.month}월 {now.day}일',
                                                   _gr, '세 개 다 담아도', f'{_gsum:,}원' if _gr else '', '단위가격<br>검사',
                                                   '휴지 쟁일 땐 1롤당 가격부터' if gname == '생필품' else '라면도 1봉당으로 따져 봐요',
                                                   '묶음 개수가 달라도 1개당 값으로 바꿔 보면 진짜 저렴한 게 보여요. 속지 않아요.',
                                                   {"생필품": "daily", "먹거리": "food"}[gname])
                 + f'{gchips(gname)}<section class="card"><p style="margin:0">{GINTRO[gname]}</p><p class="dl-note" style="margin:8px 0 0;color:#4E5968">※ {E(CP_DIS)}</p></section>'
                 + (f'<section class="card"><h2>{GHOT[gname]}</h2><p class="sub">{E(when)} 확인.</p><div class="dl-grid">{hot_html}</div></section>' if hot_html else '')
                 + room_btn('hub')
                 + f'<section class="card"><h2>{GLIST[gname]} {len(gcats)}가지</h2><div class="cats">{"".join(tiles_g)}</div></section>'
                 + H['faq_html'](gfaq) + f'<p class="dl-note">{E(H["DISCLOSURE"])}</p></div>')
        write(gp, page(f'{gname} 최저가 - {short} 오늘 단위 가격 비교 | 내시간에',
                       f'{short} 등 {gname} {len(gcats)}가지를 매일 단위 가격으로 비교해 평소보다 저렴한 상품만 모았어요. 오늘 핫딜과 품목별 최저가 순위.',
                       gp, gbody, crumbs=[('내시간에', '/'), (gname, gp)], jsonld=[H['faq_ld'](gfaq)], extra_head=OG + CSS + HUBCSS, scripts=JS))
        urls.append(gp)
    # 차량용품: 쿠팡 검색(파트너스) 링크 + 고르는 법
    cp_href = H.get('cp_href')
    # 차량용품 칸은 뺐어요 (해외직구로 대신) — 예전 주소로 들어오면 알리 직구로 보내요
    _cp_old = url_path('차량용품')
    _to = url_path('알리')
    H['write'](_cp_old, f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{H["abs_url"](_to)}"><meta http-equiv="refresh" content="0;url={_to}"><title>알리 최저가로 옮겼어요 | 내시간에</title></head><body><p><a href="{_to}">알리 최저가로 이동</a></p></body></html>')
    if False:
        cp_ = url_path('차량용품')
        cards = ''.join(
            f'<section class="card"><h2>{E(n)}</h2><p>{E(why)}</p><p class="sub">고를 때: {E(tip)}</p>'
            f'<a class="kbtn" style="background:#3182F6" href="{E(cp_href(kw))}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 {E(n)} 가격 보기</a></section>'
            for n, kw, why, tip in CAR_ITEMS)
        cfaq = [('차량용품은 어디서 사는 게 저렴해요?', '와이퍼·엔진오일·방향제처럼 규격이 정해진 소모품은 온라인이 대체로 저렴해요. 내 차 연식과 규격(와이퍼 길이, 오일 점도)을 먼저 확인하고 같은 규격끼리 가격을 비교하세요.'),
                ('와이퍼는 얼마나 자주 바꿔요?', '보통 6개월~1년이에요. 유리에 줄무늬가 남거나 소리가 나면 바꿀 때예요. 운전석과 조수석 길이가 다르니 차종별 규격표를 확인하세요.'),
                ('겨울에 꼭 챙길 차량용품은요?', '배터리가 약해지는 계절이라 점프스타터, 성에 제거용 스크래퍼, 김서림 방지제가 있으면 든든해요.')]
        cbody = (f'<div class="dl">{gchips("차량용품")}<section class="card sh">{scene("car")}<h1 style="font-size:24px;margin:0 0 8px">차량용품 고르는 법과 최저가</h1><p>와이퍼·엔진오일·블랙박스·방향제처럼 자주 사는 차량용품을 고르는 기준과 함께 모았어요. 버튼을 누르면 쿠팡 최신 가격을 바로 볼 수 있어요.</p><p class="dl-note" style="margin:8px 0 0;color:#4E5968">※ {E(CP_DIS)}</p></section>'
                 + cards + room_btn('hub') + H['faq_html'](cfaq) + f'<p class="dl-note">{E(H["DISCLOSURE"])}</p></div>')
        write(cp_, page('차량용품 최저가 - 와이퍼·엔진오일·블랙박스·방향제 고르는 법 | 내시간에',
                        '와이퍼, 엔진오일, 블랙박스, 차량용 방향제, 휴대폰 거치대, 점프스타터 등 차량용품 고르는 기준과 쿠팡 최저가를 한 곳에서 확인하세요.',
                        cp_, cbody, crumbs=[('내시간에', '/'), ('차량용품', cp_)], jsonld=[H['faq_ld'](cfaq)], extra_head=OG + CSS, scripts=JS))
        urls.append(cp_)
    # 해외직구·여행 (아마존 · 알리 · 여행) — 제휴 코드는 config에 넣으면 모든 링크에 붙어요
    CFG = H['CFG']
    from urllib.parse import quote
    def aff(kind, u):
        if u.startswith('coupang:') and cp_href:
            return cp_href(u[8:])
        if kind == 'amz':
            tag = (CFG.get('amazon_tag') or '').strip()
            return u + ('&tag=' + quote(tag) if tag else '')
        w = (CFG.get('ali_aff' if kind == 'ali' else 'travel_aff') or '')
        if isinstance(w, dict):
            w = w.get(kind, '')
        return w.replace('{u}', quote(u, safe='')) if w and '{u}' in w else u
    def xchips(cur):
        return ('<nav class="card gtabs" aria-label="해외직구·여행">' + ''.join(gtab(url_path(n), ic, lab, n == cur)
                for ic, n, lab in (('🗽', '아마존', '아마존 직구'), ('🛍', '알리', '알리 직구'), ('✈️', '여행', '여행 특가'))) + '</nav>')
    def steps_html(kind):
        st = {'ali': ('알리 상품 사는 순서', ALI_STEPS), 'amz': ('아마존 상품 사는 순서', AMZ_STEPS)}.get(kind)
        if not st:
            return ''
        li = ''.join(f'<li style="margin:0 0 12px"><b>{E(h)}</b><br><span style="color:#5D6283">{E(t)}</span></li>' for h, t in st[1])
        return f'<section class="card" id="how"><h2>{st[0]}</h2><p class="sub">처음 직구해도 이 순서대로 하면 돼요.</p><ol style="margin:8px 0 0;padding-left:22px;line-height:1.6">{li}</ol></section>'
    def tour_html():
        T = _load('data/tour.json', {})
        regs = [dict(r, group='국내') for r in T.get('regions', []) if r.get('items')] + [r for r in T.get('world', []) if r.get('items')]
        if not regs:
            return ''
        groups = list(dict.fromkeys(r['group'] for r in regs))
        tiles = ''
        for g in groups:
            tl = ''.join(f'<a class="trtile" href="#tr-{i}"><img src="{E(r["items"][0]["th"])}" alt="{E(r["name"])}" loading="lazy" referrerpolicy="no-referrer"><b>{E(r["name"])}</b></a>'
                         for i, r in enumerate(regs) if r['group'] == g)
            tiles += f'<h3 class="trk">{E(g)}</h3><div class="trtiles">{tl}</div>'
        secs = ''
        for i, r in enumerate(regs):
            ah = E(aff('agoda', r['agoda']))
            vids = _PR.travel_videos(_os.path.dirname(_os.path.abspath(__file__)), r['name']) if _PR else []
            def pcount(it):
                n = len(it.get('g') or [])
                return f' · 사진 {n}장' if n > 1 else ''
            def rows(lst, go):
                return ''.join(
                    f'<li><a class="trr" href="{ah}" target="_blank" rel="nofollow sponsored noopener" data-big="{E(it["i"])}" data-go="{E(go)} 보기">'
                    f'<span class="trp"><img src="{E(it["th"])}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.style.visibility=\'hidden\'"></span>'
                    f'<span class="trx"><b>{E(it["t"])}</b><em>{E(it["a"])}{pcount(it)}</em>' + (f'<small class="trcr">사진: {E(it["cr"])}</small>' if it.get('cr') else '') + f'</span><span class="trgo">{E(go)}</span>'
                    + (f'<span class="trgal">' + ''.join(f'<img class="trth" data-src="{E(u)}" alt="" referrerpolicy="no-referrer">' for u in (it.get('g') or [])[:8] if len(it.get('g') or []) > 1)
                       + ''.join(f'<span class="trvd" data-yt="{E(v[0])}" data-ytt="{E(v[1][:60] + " · " + v[3])}" title="{E(v[1])}"><img class="trvdi" data-src="https://i.ytimg.com/vi/{E(v[0])}/mqdefault.jpg" alt="영상"><i>▶</i></span>' for v in vids[:4]) + '</span>' if len(it.get('g') or []) > 1 or vids else '')
                    + '</a></li>'
                    for it in lst[:12])
            stay = r.get('stay') or []
            vids = _PR.travel_videos(_os.path.dirname(_os.path.abspath(__file__)), r['name']) if _PR else []
            secs += (f'<section class="card trs" id="tr-{i}"><div class="trh"><h2 data-g="{E(r["group"])}">{E(r["name"])}</h2>'
                     f'<a class="kbtn trb" href="{ah}" target="_blank" rel="nofollow sponsored noopener">{E(r["name"])} 숙소 전체 보기</a>'
                     + (f'<a class="kbtn trb" style="background:#2f3790" href="{E(url_path("여행", r["name"]))}">{E(r["name"])} 여행 가이드</a>' if r['name'] in TRAVEL_GUIDES else '') + '</div>'
                     f'<h3 class="trk">가볼 만한 곳</h3><ul class="trl">{rows(r["items"], "근처 숙소" if r["group"] == "국내" else "숙소")}</ul>'
                     + (f'<h3 class="trk">▶ {E(r["name"])} 여행 영상 {len(vids)}개 <small>누르면 이 페이지에서 재생 · 휴대폰은 옆으로 넘겨 보세요</small></h3>' + _PR.video_cards(vids, r['name']) if vids else '')
                     + (f'<h3 class="trk">묵을 만한 곳 <small>사진을 누르면 크게 보여요</small></h3><ul class="trl">{rows(stay, "숙소 가격")}</ul>' if stay else '')
                     + '</section>')
        css = ('<style>.trtiles{display:flex;gap:10px;overflow-x:auto;padding:2px 0 6px;scroll-snap-type:x mandatory}.trtile{position:relative;flex:none;width:150px;aspect-ratio:4/5;border-radius:3px;overflow:hidden;background:#E9EAF8;scroll-snap-align:start}.trtile img{width:100%;height:100%;object-fit:cover;display:block}.trtile:after{content:"";position:absolute;inset:0;background:linear-gradient(0deg,rgba(10,20,40,.75),rgba(10,20,40,0) 55%)}.trtile b{position:absolute;left:10px;bottom:10px;z-index:1;color:#fff;font-size:16px}.trcr{display:none;font-size:11px;color:#8A8EA8;margin-top:4px;white-space:normal}.trr.big .trcr{display:block}'
               '.trtabs{display:flex;gap:6px;overflow-x:auto;margin:0 0 4px;padding:2px 0}.trtabs a{flex:none;padding:8px 14px;border:1px solid #DADCE6;border-radius:999px;background:#fff;color:#1B1F4B;text-decoration:none;font-size:14px;font-weight:600}'
               '.trh{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:0 0 6px}.trh h2{margin:0;font-size:19px;white-space:nowrap}.trb{flex:none;display:inline-flex!important;width:auto!important;min-height:0!important;margin:0!important;padding:8px 14px!important;font-size:13.5px!important;background:#0E7C86!important}.trk{margin:14px 0 4px;font-size:15px;color:#1B1F4B}.trk small{font-weight:400;font-size:12px;color:#8A8EA8;margin-left:6px}'
               '.trl{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:18px}'
               '.trl li{border-top:1px solid #ECEDF3}.trr{display:flex;align-items:center;gap:12px;padding:10px 2px;text-decoration:none;color:#1B1F4B}'
               '.trp{flex:none;width:120px;height:90px;border-radius:3px;overflow:hidden;background:#E9EAF8}.trp img{width:100%;height:100%;object-fit:cover;display:block}'
               '.trx{flex:1;min-width:0}.trx b{display:block;font-size:15px;font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.trx em{display:block;font-style:normal;font-size:12.5px;color:#8A8EA8;margin-top:3px}'
               '.trgo{flex:none;font-size:12.5px;color:#0E7C86;font-weight:700}.trgo:after{content:" ›"}'
               '.trl li:has(.big){grid-column:1/-1}.trr.big{flex-wrap:wrap}.trgal{display:none}.trr.big .trgal{display:flex;gap:6px;width:100%;overflow-x:auto;order:2}.trgal img{flex:none;width:64px;height:48px;object-fit:cover;border-radius:3px;border:2px solid transparent;cursor:pointer}.trgal img.on{border-color:#0E7C86}.trvd{position:relative;flex:none;width:86px;height:48px;cursor:pointer;margin-left:2px}.trvd img{width:86px!important;height:48px!important}.trvd i{position:absolute;inset:0;display:grid;place-items:center;font-style:normal;color:#fff;font-size:15px;text-shadow:0 0 6px #000;pointer-events:none}.trvd:first-of-type{margin-left:10px}.trr.big .trx,.trr.big .trgo{order:3}.trr.big .trp{width:100%;max-width:760px;height:auto;aspect-ratio:16/10}.trr.big .trgo{padding:6px 12px;border-radius:3px;background:#0E7C86;color:#fff}'
               '@media (max-width:720px){.trl{grid-template-columns:1fr}.trp{width:104px;height:78px}}''section.trs .trh h2{font-size:24px!important;font-weight:700!important;color:#fff!important;letter-spacing:-.3px}''section.trs h3.trk{display:flex;align-items:center;gap:8px;margin:22px 0 8px!important;padding:6px 10px!important;border-left:4px solid #FFD43B;background:rgba(255,212,59,.08);border-radius:0 6px 6px 0;font-size:14px!important;font-weight:600!important;color:#FFD43B!important}''section.trs h3.trk small{color:#b9bdd9!important}''section.trs .trx b{font-size:15px;font-weight:500!important;color:#e9ebff!important}section.trs .trx em{color:#9aa0c8!important}''section.trs+section.trs{margin-top:22px}</style>')
        js = ('<script>document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest(".trr");if(!a)return;'
              'var th=e.target.closest(".trth");if(th){e.preventDefault();a.querySelector(".trp img").src=th.src;a.querySelectorAll(".trth").forEach(function(o){o.classList.toggle("on",o===th)});return;}'
              'if(a.classList.contains("big"))return;e.preventDefault();'
              'document.querySelectorAll(".trr.big").forEach(function(o){o.classList.remove("big")});'
              'var im=a.querySelector(".trp img");if(im&&a.dataset.big)im.src=a.dataset.big;'
              'a.querySelectorAll(".trth").forEach(function(o,k){if(!o.src)o.src=o.dataset.src;o.classList.toggle("on",k===0)});a.querySelectorAll(".trvdi").forEach(function(o){if(!o.src)o.src=o.dataset.src});a.classList.add("big");'
              'a.querySelector(".trgo").textContent=a.dataset.go||"보기";},true);</script>')
        return (css + '<section class="card"><h2>여행지 사진으로 고르기</h2><p class="sub">국내는 한국관광공사, 해외는 위키미디어 공용 사진으로 가볼 만한 곳을 모았어요. 사진을 누르면 크게 보이고, 한 번 더 누르면 숙소로 가요.</p>'
                f'<nav aria-label="여행지 고르기">{tiles}</nav></section>' + secs + js + ('<style>' + _PR.VIDEO_CSS + '</style>' + _PR.VIDEO_JS if _PR else '')
                + f'<p class="dl-note">국내 사진·관광지 정보 출처: 한국관광공사 (공공누리) · 해외 사진: 위키미디어 공용(사진마다 저작자·라이선스 표시) · {E(T.get("date", ""))} 기준</p>')

    for X in ABROAD:
        if X.get('custom') or X['slug'] == '아마존':
            continue
        if X['kind'] == 'trv':
            X['top'] = tour_html() + X.get('top', '')
        xp = url_path(X['slug'])
        on = (X['kind'] == 'amz' and (CFG.get('amazon_tag') or '').strip()) or (X['kind'] != 'amz' and CFG.get('ali_aff' if X['kind'] == 'ali' else 'travel_aff'))
        cards = ''.join(
            f'<section class="card"><h2>{E(n)}</h2><p>{E(why)}</p><p class="sub">고를 때: {E(tip)}</p>'
            f'<a class="kbtn" style="background:{X["color"]}" href="{E(aff(X["kind"] if X["kind"] != "trv" else pk, url))}" target="_blank" rel="nofollow sponsored noopener">{E(btn)}</a></section>'
            for n, why, tip, btn, url, pk in X['items'])
        guide = ''.join(f'<section class="card"><h2>{E(h)}</h2><p>{E(t)}</p></section>' for h, t in X['sec'])
        _xa = {'ali': ('중국발 면세 한도', '150달러', '알리<br>검인', '급하지 않은 소품은 알리에서', '국내에서 몇 배 비싸게 파는 작은 물건은 알리에서 먼저 찾아봅니다. 대신 아이 물건은 국내 인증품으로!', '면세'),
               'trv': ('예약 전에 꼭', '총액 비교', '무료취소<br>먼저', '저렴하게 떠나는 여행', '같은 방도 어디서 예약하냐에 따라 값이 달라요. 세금 포함 총액으로 비교하는 게 내시간에 원칙이에요.', '보기')}[X['kind']]
        _xr = [(n.split('(')[0].strip()[:16], '', _xa[5], aff(X['kind'] if X['kind'] != 'trv' else pk, url), 1) for n, why, tip, btn, url, pk in X['items'][:3]]
        xbody = (f'<div class="dl mhub">' + slip_hero(X['crumb'], E(X['h1']), f'내시간에 추천 · {now.month}월 {now.day}일', _xr, _xa[0], _xa[1], _xa[2], _xa[3], _xa[4],
                                                    {"ali": "ali", "trv": "travel"}[X["kind"]])
                 + f'<section class="card"><p style="margin:0">{E(X["intro"])}</p>'
                 + (f'<p class="dl-note" style="margin:8px 0 0;color:#4E5968">※ {E(X["dis"])}</p>' if on else '') + '</section>'
                 + X.get('top', '') + cards + guide + steps_html(X['kind']) + room_btn('cat' if X['kind'] == 'trv' else 'abroad') + H['faq_html'](X['faq'])
                 + '<p class="dl-note">가격·배송비·세금은 판매처와 환율에 따라 바뀌어요. 결제 전에 판매처 화면에서 최종 금액을 꼭 확인하세요.</p></div>')
        write(xp, page(X['title'], X['desc'], xp, xbody, crumbs=[('내시간에', '/'), (X['crumb'], xp)],
                       jsonld=[H['faq_ld'](X['faq'])], extra_head=OG + CSS + HUBCSS, scripts=JS))
        urls.append(xp)
    # 미국차 순정부품 — 브랜드별 세부 카테고리(브랜드 → 차종 → 부품) · 메인과 같은 디자인
    UX = next(X for X in ABROAD if X.get('custom'))
    ux_root = url_path(UX['slug'])
    ux_on = bool((CFG.get('amazon_tag') or '').strip())
    def uwk(usd):
        v = usd * USD_KRW
        return (f'{v / 10000:.1f}'.rstrip('0').rstrip('.') + '만') if v >= 10000 else f'{int(round(v, -2)):,}'
    def tile(ic, pb, nm, q, lo, hi):
        free = hi <= 200
        return (f'<a class="dt" href="{E(aff("amz", _amz(q)))}" target="_blank" rel="nofollow sponsored noopener">'
                f'<div class="sq"><span class="bd{"" if free else " blue"}">{"🇰🇷 한국 면세" if free else "🇰🇷 FTA 관세 0%"}</span><span style="font-size:52px">{ic}</span>'
                + ('<span class="stp">관세<br>0원</span>' if free else '') + '</div>'
                f'<div class="nm">{E(nm)}</div><div class="pr">가격은 아마존에서 확인</div>'
                f'<span class="cdn" style="display:block;font-size:12px;color:#bdbdcf">{"200달러 안이면 면세" if free else "200달러 넘으면 부가세"}</span></a>')
    def mkhow(st):
        li = ''.join(f'<li style="margin:0 0 12px"><b style="font-family:\'Pretendard Variable\',\'Pretendard\',\'Noto Sans KR\',system-ui,sans-serif;font-weight:400;font-size:19px">{E(h)}</b><br><span style="color:#5D6283">{E(t)}</span></li>' for h, t in st)
        return (f'<section class="card" id="how"><h2>아마존 상품 사는 순서</h2><p class="sub">처음 직구해도 이 순서대로 하면 돼요.</p>'
                f'<ol style="margin:8px 0 0;padding-left:22px;line-height:1.6">{li}</ol></section>')
    howto = mkhow(AMZ_STEPS)
    howto_car = mkhow(AMZ_STEPS[:4] + [CAR_FIT_STEP] + AMZ_STEPS[4:])
    note = ('<p class="dl-note">가격은 미국 아마존에서 흔히 팔리는 가격대를 1달러 ' + f'{USD_KRW:,}' + '원으로 바꾼 대략값이에요. 실제 가격과 배송비는 아마존 화면에서 확인하세요.'
            + (f' {E(UX["dis"])}' if ux_on else '') + '</p>')
    def board(cur):
        return ('<section class="mb"><h2>브랜드별로 찾기</h2><p>타는 차 브랜드를 누르면 차종별 순정 부품이 나와요.</p><div class="mbg">' + ''.join(
            f'<a href="{E(url_path(UX["slug"], b))}"><b>{E(b)}</b><i></i><span>{E(info["pb"])} · {len(info["models"])}개 차종</span></a>'
            for b, info in USCAR.items()) + '</div></section>')
    def hero(h1, by, picks, cap='순정은 부품 번호부터!', quote='센터 부품값이 미국 두세 배면 너무 비싸요. 부품 번호 들고 직구하면 200달러까지 세금 0원이에요.', key='car'):
        return slip_hero('직구 메모', h1, by, [(n, '', pz, u, 0) for n, pz, u in picks], '미국발 면세 한도', '200달러', '가격<br>검인', cap, quote, key)
    guide = ''.join(f'<section class="card"><h2>{E(h)}</h2><p>{E(t)}</p></section>' for h, t in UX['sec'])
    picks = [('익스플로러 순정 오일필터', '가격 보기', url_path(UX['slug'], '포드') + '#m0'),
             ('랭글러 모파 에어필터', '가격 보기', url_path(UX['slug'], '지프') + '#m0'),
             ('모델Y 올웨더 매트', '가격 보기', url_path(UX['slug'], '테슬라') + '#m0')]
    top = ''.join(tile(ic, info['pb'], f'{b} {info["models"][0][0]} {pn}', f'{qb} {qe} {info["mk"]} {info["models"][0][1]}', lo, hi)
                  for b, info in USCAR.items() for ic, pn, qb, qe, lo, hi in info['parts'][:1])
    body = ('<div class="dl mhub">' + hero('미국차 순정부품<br>아마존 직구', '포드·링컨·지프·쉐보레·캐딜락·테슬라. 국내 센터보다 저렴하게, 200달러까지 관세 0원.', picks)
            + board('') + f'<section class="card"><h2>브랜드별 한국 면세 대표템</h2><p class="sub">🇰🇷 한국 면세 = 200달러 안이라 관세·부가세 0원. 면세 상품부터 보여 드려요.</p><div class="dl-grid">{top}</div></section>'
            + guide + howto_car + room_btn('abroad') + H['faq_html'](UX['faq']) + note + '</div>')
    write(ux_root, page(UX['title'], UX['desc'], ux_root, body, crumbs=[('내시간에', '/'), ('아마존 직구', url_path('아마존')), (UX['crumb'], ux_root)],
                        jsonld=[H['faq_ld'](UX['faq'])], extra_head=OG + CSS + HUBCSS, scripts=JS))
    urls.append(ux_root)
    for b, info in USCAR.items():
        bp = url_path(UX['slug'], b)
        chips = '<nav class="card" style="display:flex;gap:8px;flex-wrap:wrap;padding:12px">' + ''.join(
            f'<a href="#m{i}" style="padding:8px 13px;border-radius:999px;background:#fff;border:1px solid #D6D9EE;color:#1B1F4B;text-decoration:none;font-weight:700">{E(m)}</a>'
            for i, (m, _, _) in enumerate(info['models'])) + '</nav>'
        secs = ''.join(
            f'<section class="card" id="m{i}"><h2>{E(b)} {E(m)} 순정 부품</h2><p class="sub">{E(yr)} · 한국 면세 상품 먼저 · {E(info["pb"])} 기준</p><div class="dl-grid">'
            + ''.join(tile(ic, info['pb'], f'{m} {pn}', f'{qb} {qe} {info["mk"]} {me}', lo, hi) for ic, pn, qb, qe, lo, hi in info['parts'])
            + '</div></section>' for i, (m, me, yr) in enumerate(info['models']))
        mnames = '·'.join(m for m, _, _ in info['models'][:5])
        faq = [(f'{b} 순정 부품을 아마존에서 사도 되나요?', f'네. {info["pb"]}는 {b} 순정 부품 브랜드라 아마존에서도 팔아요. 기존 부품 번호로 검색하고 아마존 차량 호환 확인에 연식을 넣으면 정확해요.'),
               (f'{b} 부품 직구하면 관세가 있어요?', '미국에서 보내는 물건은 200달러까지 관세와 부가세가 없어요. 넘으면 부가세 10%가 붙고, 미국에서 만든 부품은 한미 FTA로 관세 0%가 될 수 있어요.')] + UX['faq'][4:6]
        bbody = ('<div class="dl mhub">' + hero(f'{b} 순정부품<br>직구로 반값', f'{mnames} 오너를 위한 {info["pb"]} 순정 필터·와이퍼·매트. 200달러까지 관세 0원.',
                                                 [(f'{m} {info["parts"][0][1]}', '가격 보기', f'#m{i}') for i, (m, _, _) in enumerate(info['models'][:3])])
                 + chips + secs + board(b) + howto_car + room_btn('abroad') + H['faq_html'](faq) + note + '</div>')
        write(bp, page(f'{b} 순정부품 직구 - {mnames} 필터·와이퍼·매트 아마존 가격 | 내시간에',
                       f'{b} {mnames} 순정 부품({info["pb"]})을 아마존에서 사는 법. 차종별 오일필터·에어필터·와이퍼·브레이크패드·매트 가격대를 원화로, 200달러 면세 기준과 구매 순서까지.',
                       bp, bbody, crumbs=[('내시간에', '/'), (UX['crumb'], ux_root), (b, bp)], jsonld=[H['faq_ld'](faq)], extra_head=OG + CSS + HUBCSS, scripts=JS))
        urls.append(bp)
    # 관세 0% 아마존 고가템 — 한미 FTA 미국산 + IT 협정 전자기기
    zp = url_path('아마존-관세0')
    def ztile(ic, nm, q, lo, hi, memo, asin=''):
        zu = f'https://www.amazon.com/dp/{asin}?th=1' if asin else _amz(q)
        return (f'<a class="dt" href="{E(aff("amz", zu))}" target="_blank" rel="nofollow sponsored noopener">'
                f'<div class="sq"><span class="bd{"" if hi <= 200 else " blue"}">{"🇰🇷 한국 면세" if hi <= 200 else "🇰🇷 관세 0%"}</span><span style="font-size:52px">{ic}</span>'
                + ('<span class="stp">세금<br>0원</span>' if hi <= 200 else '') + '</div>'
                f'<div class="nm">{E(nm)}</div><div class="pr">가격은 아마존에서 확인</div><span class="cd" style="color:#5D6283">{E(memo)}</span></a>')
    zsecs = ''.join(f'<section class="card" id="z{i}"><h2>{E(c)}</h2><p class="sub">{E(d)}</p><div class="dl-grid">'
                    + ''.join(ztile(*it) for it in sorted(items, key=lambda x: (x[4] > 200, -x[4]))) + '</div></section>' for i, (c, d, items) in enumerate(AMZ0))
    zchips = '<nav class="card" style="display:flex;gap:8px;flex-wrap:wrap;padding:12px">' + ''.join(
        f'<a href="#z{i}" style="padding:8px 13px;border-radius:999px;background:#fff;border:1px solid #D6D9EE;color:#1B1F4B;text-decoration:none;font-weight:700">{E(c)}</a>' for i, (c, _, _) in enumerate(AMZ0)) + (
        f'<a href="{E(ux_root)}" style="padding:8px 13px;border-radius:999px;background:#232F3E;color:#fff;text-decoration:none;font-weight:700">미국차 순정부품</a></nav>')
    zguide = ''.join(f'<section class="card"><h2>{E(h)}</h2><p>{E(t)}</p></section>' for h, t in (
        ('관세 0%와 면세는 달라요', '200달러 이하는 관세와 부가세가 모두 없어요(면세). 200달러가 넘으면 관세 0% 상품이라도 부가세 10%는 내요. 그래도 원래 관세 8~13%가 붙는 물건이 0%가 되니 비쌀수록 아끼는 돈이 커요.'),
        ('미국산(FTA)은 원산지 확인이 필요해요', '한미 FTA 관세 0%는 미국에서 만든 물건에만 적용돼요. 같은 브랜드라도 중국·베트남산 모델은 안 돼요. 상품 설명이나 상자의 Made in USA를 확인하고, 통관 때 세관이 원산지 자료를 요청할 수 있으니 주문 내역을 보관하세요. 자세한 건 관세청 고객지원센터(125)에 물어보면 정확해요.'),
        ('IT 협정 품목은 원산지 상관없이 0%', '노트북, 태블릿, 모니터, PC 부품, 게임기는 세계무역기구 정보기술협정(ITA)에 따라 어느 나라에서 만들었든 관세가 0%예요. 이어폰·헤드폰은 해당하지 않아 관세 8%예요.'),
        ('110V 가전은 변압기가 필요해요', '미국 가전은 110V라 한국 220V 콘센트에 바로 꽂으면 고장 나요. 정격 용량보다 넉넉한 변압기를 함께 준비하세요. 미국 보증은 국내에서 안 될 수 있어요.')))
    zfaq = [('아마존에서 관세가 안 붙는 상품은 뭐예요?', '미국에서 만든 제품(한미 FTA)과 노트북·태블릿·모니터·PC 부품·게임기(IT 협정)는 관세가 0%예요. 200달러를 넘으면 부가세 10%만 내요.'),
            ('바이타믹스·키친에이드를 직구하면 관세가 있어요?', '미국에서 만든 모델이면 FTA로 관세 0%, 부가세 10%만 내요. 110V 전용이라 변압기가 필요해요.'),
            ('뉴발란스 990을 직구하면 관세가 0%예요?', 'Made in USA 표시 모델만 FTA로 관세 0%예요. 신발 기본 관세는 13%라 원산지를 꼭 확인하세요.'),
            ('맥북 직구하면 세금이 얼마예요?', '노트북은 관세 0%라 200달러가 넘으면 부가세 10%만 내요. 영문 키보드와 미국 보증인 점을 확인하세요.'),
            ('여기 링크로 사면 더 비싸요?', '아니에요. 가격은 같아요. 내시간에가 아마존 제휴 수수료를 받을 수 있을 뿐이에요.')]
    AX = next(X for X in ABROAD if X['slug'] == '아마존')
    ap = url_path('아마존')
    carsec = (f'<section class="card" id="car"><h2>미국차 순정부품</h2><p class="sub">포드·링컨·지프·쉐보레·캐딜락·GMC·테슬라. 브랜드를 누르면 차종별 부품이 나와요.</p><div class="dl-grid">{top}</div></section>'
              + board(''))
    zchips2 = zchips.replace(f'href="{E(ux_root)}"', 'href="#car"')
    zbody = ('<div class="dl mhub">' + hero('아마존 직구<br>한국 면세템만 골랐어요', '200달러까지 관세·부가세 0원 · 미국산·관세 0% 전자기기·미국차 순정부품',
                                          [('롯지 무쇠 스킬렛', '가격 보기', '#z0'), ('올클래드 D3 프라이팬', '가격 보기', '#z0'), ('미국차 순정 오일필터', '가격 보기', '#car')],
                                          '관세 0원이면 직구가 이득', '국내에서 안 만드는 미국산은 FTA로 관세 0%. 200달러 안이면 부가세도 없어요. 계산은 미리 해 뒀어요.', 'main')
             + zchips2 + zsecs + carsec + zguide + howto + room_btn('abroad') + H['faq_html'](zfaq + AX['faq'][:3]) + note + '</div>')
    write(ap, page(AX['title'], AX['desc'], ap, zbody, crumbs=[('내시간에', '/'), (AX['crumb'], ap)],
                   jsonld=[H['faq_ld'](zfaq + AX['faq'][:3])], extra_head=OG + CSS + HUBCSS, scripts=JS))
    urls.append(ap)
    H['write'](zp, f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{H["abs_url"](ap)}"><meta http-equiv="refresh" content="0;url={ap}"><title>아마존 직구로 옮겼어요 | 내시간에</title></head><body><p><a href="{ap}">아마존 직구로 이동</a></p></body></html>')
    # 사이트 검색 (맨 위 돋보기) — 오늘 특가·품목별 최저가·직구·여행·동네 업체·고치기를 한 번에
    sx = []
    for t in toss:
        try:
            if t.get('ends') and datetime.datetime.fromisoformat(t['ends']) < now:
                continue
        except ValueError:
            pass
        if t.get('price'):
            sx.append([t.get('name', ''), t['url'], int(t['price']), '선착순 특가', 1])
    for x in gold:
        sx.append([x['n'], x['l'], int(x.get('p') or 0), '골드박스', 1])
    for c in cat:
        sx.append([c['name'] + ' 최저가 순위', url_path('핫딜', c['slug']), 0, '품목별 최저가', 0])
        for x in ((D.get('cats') or {}).get(c['slug']) or {}).get('items', [])[:8]:
            sx.append([x['n'], x['l'], int(x.get('p') or 0), c['name'], 1])
    for X in ABROAD:
        sx.append([X['crumb'] + ' 추천템', url_path(X['slug']), 0, X['crumb'], 0])
        for it in X.get('items', []):
            sx.append([str(it[0]), url_path(X['slug']), 0, X['crumb'], 0])
    for n, u, tg in (('우리동네 업체 찾기 (보일러·하수구·누수·열쇠·정비소)', url_path('우리동네') + '#q', '우리동네 업체'),
                     ('혼자 고치는 법 (고장 났을 때 먼저 해볼 것)', url_path('고치기'), '고치는 물건'),
                     ('생필품 최저가', url_path('생필품'), '생필품'), ('먹거리 최저가', url_path('먹거리'), '먹거리'), ('오늘 특가 전체', '/#toss', '오늘 특가')):
        sx.append([n, u, 0, tg, 0])
    sp = url_path('찾기')
    sbody = ('<div class="dl"><section class="card"><h1 style="font-size:24px;margin:0 0 10px">무엇을 찾으세요?</h1>'
             '<input id="sq" type="search" placeholder="예: 물티슈, 라면, 노트북, 보일러" autocomplete="off" enterkeyhint="search" '
             'style="width:100%;box-sizing:border-box;font-size:18px;padding:14px 16px;border:2px solid #3B3FB6;border-radius:14px;outline:none">'
             '<div style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0 0">' + ''.join(
                 f'<button type="button" class="sqk" style="padding:8px 14px;border-radius:999px;border:1px solid #D6D9EE;background:#fff;font-size:15px;cursor:pointer">{k}</button>'
                 for k in ('물티슈', '라면', '휴지', '생수', '세제', '노트북', '여행', '보일러')) + '</div></section>'
             '<section class="card"><p class="sub" id="sinfo" style="margin:0 0 8px">오늘 특가와 품목별 최저가에서 찾아 드려요.</p><div id="sres"></div></section></div>')
    sjs = ('<script>(function(){var D=' + json.dumps(sx, ensure_ascii=False).replace('</', '<\\/') + ';'
           'var q=document.getElementById("sq"),R=document.getElementById("sres"),I=document.getElementById("sinfo");'
           'function n(s){return (s||"").toLowerCase().replace(/\\s+/g,"")}'
           'function esc(s){return s.replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]})}'
           'function run(){var v=q.value.trim(),t=v.split(/\\s+/).map(n).filter(Boolean);if(!t.length){R.innerHTML="";I.textContent="오늘 특가와 품목별 최저가에서 찾아 드려요.";return}'
           'var h=D.filter(function(d){var x=n(d[0]+" "+d[3]);return t.every(function(w){return x.indexOf(w)>=0})}).slice(0,40);'
           'I.textContent=h.length?("\\""+v+"\\" "+h.length+"개"):("\\""+v+"\\" 결과가 없어요. 동네 업체에서 찾아볼까요?");'
           'R.innerHTML=h.map(function(d){var ext=d[4]===1;return \'<a href="\'+esc(d[1])+\'"\'+(ext?\' target="_blank" rel="nofollow sponsored noopener"\':"")+\' style="display:flex;justify-content:space-between;gap:10px;padding:12px 2px;border-bottom:1px solid #E5E8EB;text-decoration:none;color:#191F28"><span style="min-width:0"><b style="display:block;font-size:15.5px;line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">\'+esc(d[0])+\'</b><small style="color:#6B7684">\'+esc(d[3])+\'</small></span>\'+(d[2]?\'<b style="white-space:nowrap;color:#D9302C">\'+d[2].toLocaleString()+\'원</b>\':"")+"</a>"}).join("")'
           '+(h.length?"":\'<a class="kbtn" style="display:block;text-align:center" href="/%EC%9A%B0%EB%A6%AC%EB%8F%99%EB%84%A4/#q">우리동네 업체에서 찾기</a>\')}'
           'q.addEventListener("input",run);document.querySelectorAll(".sqk").forEach(function(b){b.onclick=function(){q.value=b.textContent;run()}});'
           'var u=new URLSearchParams(location.search).get("q");if(u){q.value=u;run()}q.focus()})();</script>')
    write(sp, page('찾기 - 오늘 특가·생필품 최저가 검색 | 내시간에', '물티슈, 라면, 노트북처럼 찾는 물건을 입력하면 오늘 특가와 품목별 최저가, 직구 추천템, 동네 업체를 한 번에 찾아 드려요.',
                   sp, sbody, crumbs=[('내시간에', '/'), ('찾기', sp)], extra_head=OG + CSS, noindex=True, scripts=sjs))

    # ---------------------------------------------------------------- 카테고리별 상품 (쿠팡 카테고리 베스트, 왼쪽 목차)
    CL_ORDER = ['1012', '1014', '1013', '1024', '1011', '1010', '1016', '1015', '1029', '1017', '1018', '1020', '1021', '1002', '1001', '1030', '1019']
    CL_IC = {'1012': '🍚', '1014': '🧻', '1013': '🍳', '1024': '💊', '1011': '🍼', '1010': '💄', '1016': '📺', '1015': '🛋', '1029': '🐶',
             '1017': '⛺', '1018': '🚗', '1020': '🧸', '1021': '✏️', '1002': '👔', '1001': '👗', '1030': '🧒', '1019': '📚'}
    CL_DESC = {'1012': '쌀·라면·생수·과일·고기', '1014': '휴지·세제·물티슈·샴푸', '1013': '냄비·프라이팬·밀폐용기', '1024': '영양제·유산균·단백질',
               '1011': '기저귀·분유·물티슈', '1010': '스킨케어·클렌징·선크림', '1016': '이어폰·청소기·충전기', '1015': '이불·수납·조명',
               '1029': '사료·간식·배변패드', '1017': '캠핑·등산·운동용품', '1018': '세차·방향제·블랙박스', '1020': '장난감·보드게임·레고',
               '1021': '필기구·노트·사무용품', '1002': '티셔츠·바지·속옷', '1001': '원피스·니트·속옷', '1030': '아동복·신발', '1019': '베스트셀러 도서'}
    BC = (D.get('best') or {}).get('cats') or {}
    CL = [(cid, BC[cid]) for cid in CL_ORDER if (BC.get(cid) or {}).get('items')]
    if CL:
        cl_root = url_path('카테고리')
        def cl_url(B):
            return url_path('카테고리', B['name'].replace('·', '-'))
        CLCSS = ('<style>main:has(.cl){max-width:1120px}'
                 '.cl{display:grid;grid-template-columns:210px minmax(0,1fr);gap:20px;align-items:start}'
                 '.cl-side{position:sticky;top:80px;max-height:calc(100vh - 96px);overflow:auto;background:#fff;border:1px solid #D6D9EE;border-radius:16px;padding:8px}'
                 '.cl-side b.h{display:block;padding:8px 10px 6px;font-size:13px;color:#5B5F86}'
                 '.cl-side a{display:flex;align-items:center;gap:8px;padding:9px 10px;border-radius:10px;text-decoration:none;color:#1B1F4B;font-weight:700;font-size:15px;line-height:1.3}'
                 '.cl-side a i{font-style:normal;font-size:18px;width:22px;text-align:center;flex:none}'
                 '.cl-side a small{margin-left:auto;color:#8B8FB0;font-weight:400;font-size:12px}'
                 '.cl-side a:hover{background:#EEF0FA}.cl-side a.on{background:#3B3FB6;color:#fff}.cl-side a.on small{color:#D6D9EE}'
                 '.cl-main{min-width:0}.cl-sec{background:#fff;border:1px solid #D6D9EE;border-radius:16px;padding:16px;margin:0 0 16px;scroll-margin-top:84px}'
                 '.cl-sec h2{margin:0 0 4px;font-size:20px}.cl-sec .sub{margin:0 0 12px;color:#5B5F86;font-size:14px}'
                 '.cp{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:12px}'
                 '.cp a{position:relative;display:flex;flex-direction:column;gap:5px;text-decoration:none;color:#1B1F4B;min-width:0}'
                 '.cp .im{position:relative;aspect-ratio:1;border-radius:12px;overflow:hidden;background:#F5F6FC;border:1px solid #EEF0FA}'
                 '.cp .im img{width:100%;height:100%;object-fit:cover;display:block}'
                 '.cp .rk{position:absolute;left:6px;top:6px;background:#3B3FB6;color:#fff;font-size:12px;font-weight:700;border-radius:8px;padding:2px 7px}'
                 '.cp .nm{font-size:14px;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;word-break:keep-all;overflow-wrap:anywhere}'
                 '.cp .pr{font-size:16px;font-weight:700;color:#D9302C}.cp .rc{font-size:12px;color:#3182F6;font-weight:700}'
                 '.cl-more{display:block;margin:14px 0 0;text-align:center;padding:12px;border-radius:12px;background:#EEF0FA;color:#3B3FB6;font-weight:700;text-decoration:none}'
                 '@media (max-width:720px){.cl{grid-template-columns:78px minmax(0,1fr);gap:10px}'
                 '.cl-side{padding:4px;border-radius:12px;top:100px;max-height:calc(100vh - 180px)}.cl-side b.h{display:none}'
                 '.cl-side a{flex-direction:column;gap:2px;padding:8px 2px;font-size:11.5px;text-align:center;word-break:keep-all}'
                 '.cl-side a i{font-size:22px;width:auto}.cl-side a small{display:none}'
                 '.cl-sec{padding:12px;border-radius:12px}.cl-sec h2{font-size:17px}'
                 '.cp{grid-template-columns:1fr;gap:0}.cp a{display:grid;grid-template-columns:76px minmax(0,1fr);grid-template-rows:auto auto auto;column-gap:10px;row-gap:2px;padding:10px 0;border-bottom:1px solid #EEF0FA}'
                 '.cp .im{grid-row:1/4;width:76px}.cp .rk{font-size:11px;padding:1px 5px;left:4px;top:4px}.cp .nm{font-size:13.5px}.cp .pr{font-size:15px}}'
                 '</style>')
        def cl_side(cur):
            return ('<nav class="cl-side" aria-label="카테고리 목차"><b class="h">카테고리</b>'
                    + f'<a href="{E(cl_root)}"' + (' class="on" aria-current="page"' if cur == '' else '') + '><i>🛒</i>전체</a>'
                    + ''.join(f'<a href="{E(cl_url(B))}"' + (' class="on" aria-current="page"' if cid == cur else '') + f'><i>{CL_IC.get(cid, "🛒")}</i>{E(B["name"])}<small>{len(B["items"])}</small></a>' for cid, B in CL)
                    + '</nav>')
        def cl_cards(items, start=1):
            return '<div class="cp">' + ''.join(
                f'<a href="{E(url_path("상품", str(x["id"])) if x.get("id") else x["l"])}"><span class="im">'
                + (f'<img src="{E(x["i"])}" alt="{E(x["n"])}" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if x.get('i') else '')
                + f'<span class="rk">{k}위</span></span><span class="nm">{E(x["n"])}</span><span class="pr">{won(x["p"])}</span>{spec_html(x["n"], x["p"])}'
                + ('<span class="rc">로켓배송</span>' if x.get('r') else '') + '</a>'
                for k, x in enumerate(items, start) if x.get('l') and x.get('p')) + '</div>'
        n_all = sum(len(B['items']) for _, B in CL)
        cl_when = when or ''
        cl_dis = f'<p class="dl-note" style="color:#4E5968">※ {E(CP_DIS)} 가격과 순위는 {E(cl_when)} 기준이며 수시로 바뀌어요. 구매 전에 판매처에서 꼭 확인하세요.</p>'
        # 전체(허브)
        secs = ''.join(
            f'<section class="cl-sec" id="c{cid}"><h2>{CL_IC.get(cid, "")} {E(B["name"])} 많이 팔리는 순위</h2><p class="sub">{E(CL_DESC.get(cid, ""))} · {len(B["items"])}개 중 1~8위</p>'
            + cl_cards(B['items'][:8]) + f'<a class="cl-more" href="{E(cl_url(B))}">{E(B["name"])} {len(B["items"])}개 전부 보기 ›</a></section>'
            for cid, B in CL)
        cfaq = [('이 순위는 어떻게 정해져요?', '쿠팡에서 카테고리별로 지금 가장 많이 팔리는 상품 순서를 그대로 가져와요. 하루에 한 번 다시 받아서 순위와 가격을 새로 고쳐요.'),
                ('가격이 쿠팡에서 본 것과 달라요.', '쿠팡 가격은 하루에도 여러 번 바뀌어요. 이 페이지 가격은 마지막으로 확인한 때의 값이라, 결제 전에 쿠팡 화면의 가격을 꼭 확인하세요.'),
                ('여기서 사면 더 비싸지나요?', '아니요. 같은 쿠팡 상품 페이지로 연결돼요. 이 사이트는 쿠팡 파트너스 활동으로 판매 수수료 일부를 받지만, 사는 사람이 내는 값은 같아요.'),
                ('로켓배송 표시는 뭐예요?', '쿠팡이 직접 보관·배송하는 상품이에요. 보통 다음 날 도착하고, 와우 회원이면 무료배송·무료반품을 받을 수 있어요.')]
        hbody = ('<div class="dl"><section class="card"><h1 style="margin:0 0 6px">카테고리별 많이 팔리는 상품</h1>'
                 f'<p style="margin:0">식품·생활용품부터 가전·반려동물까지 {len(CL)}개 카테고리, 쿠팡에서 지금 가장 많이 팔리는 상품 {n_all:,}개를 순위대로 모았어요. 왼쪽 목차에서 카테고리를 고르세요.</p></section>'
                 f'<div class="cl">{cl_side("")}<div class="cl-main">{secs}{room_btn("cat")}{H["faq_html"](cfaq)}{cl_dis}</div></div></div>')
        write(cl_root, page(f'카테고리별 쿠팡 베스트 - 식품·생활용품·가전 많이 팔리는 순위 {n_all:,}개 | 내시간에',
                            f'식품, 생활용품, 주방용품, 건강식품, 가전, 뷰티, 반려동물 등 {len(CL)}개 카테고리에서 쿠팡이 지금 가장 많이 파는 상품 {n_all:,}개를 순위와 가격으로 한눈에 봐요.',
                            cl_root, hbody, crumbs=[('내시간에', '/'), ('카테고리별 상품', cl_root)], jsonld=[H['faq_ld'](cfaq)], extra_head=OG + CSS + CLCSS, scripts=JS))
        urls.append(cl_root)
        for cid, B in CL:
            cp_ = cl_url(B)
            its = [x for x in B['items'] if x.get('l') and x.get('p')]
            top3 = ', '.join(x['n'].split(',')[0].strip()[:24] for x in its[:3])
            lo = min((x['p'] for x in its), default=0)
            bfaq = [(f'{B["name"]} 1위 상품은 뭐예요?', f'{cl_when} 기준 쿠팡 {B["name"]} 판매 1위는 "{its[0]["n"]}"이고 가격은 {won(its[0]["p"])}이에요.' if its else '아직 순위를 받지 못했어요.'),
                    (f'{B["name"]} 순위는 언제 바뀌어요?', '쿠팡 판매량에 따라 매일 바뀌어요. 이 페이지는 하루 한 번 새 순위로 고쳐요.'),
                    (f'{B["name"]} 가장 저렴한 상품은 얼마예요?', f'이 목록에서 가장 낮은 가격은 {won(lo)}이에요. 묶음 개수와 용량이 달라서, 비교할 땐 1개당 값도 같이 보세요.' if lo else '가격 정보를 받는 중이에요.')] + cfaq[1:3]
            ld_list = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'쿠팡 {B["name"]} 많이 팔리는 순위', 'numberOfItems': len(its),
                       'itemListElement': [{'@type': 'ListItem', 'position': k, 'name': x['n']} for k, x in enumerate(its[:30], 1)]}
            body = ('<div class="dl"><section class="card"><h1 style="margin:0 0 6px">' + f'{CL_IC.get(cid, "")} {E(B["name"])} 많이 팔리는 순위 {len(its)}개</h1>'
                    f'<p style="margin:0">{E(CL_DESC.get(cid, ""))} 같은 {E(B["name"])} 상품을 쿠팡 판매 순위대로 보여 드려요. 지금 1~3위는 {E(top3)}이에요.</p></section>'
                    f'<div class="cl">{cl_side(cid)}<div class="cl-main"><section class="cl-sec"><h2>{E(B["name"])} 1~{len(its)}위</h2><p class="sub">{E(cl_when)} 확인 · 눌러서 쿠팡에서 바로 보기</p>{cl_cards(its)}</section>'
                    f'{room_btn("cat")}{H["faq_html"](bfaq)}{cl_dis}</div></div></div>')
            write(cp_, page(f'{B["name"]} 쿠팡 베스트 순위 {len(its)}개 - {CL_DESC.get(cid, "")} 오늘 가격 | 내시간에',
                            f'쿠팡 {B["name"]} 카테고리에서 지금 가장 많이 팔리는 상품 {len(its)}개를 1위부터 순서대로, 오늘 가격과 로켓배송 여부까지 보여 드려요. 1위: {its[0]["n"][:40] if its else ""}',
                            cp_, body, crumbs=[('내시간에', '/'), ('카테고리별 상품', cl_root), (B['name'], cp_)], jsonld=[H['faq_ld'](bfaq), ld_list], extra_head=OG + CSS + CLCSS, scripts=JS))
            urls.append(cp_)

    # ---------------------------------------------------------------- 상품 상세 (상품마다 1페이지, 같은 틀)
    urls += build_products(H, D, OG, CSS, JS, room_btn, when)

    # ---------------------------------------------------------------- 설 차례상 비용 (시즌 도구)
    cy = url_path('설-차례상-비용')
    cp_href = H.get('cp_href') or (lambda k: 'https://www.coupang.com/np/search?q=' + k)
    groups = []
    for g in dict.fromkeys(it[0] for it in CHARYE_ITEMS):
        rows = ''.join(f'<li><label><input type="checkbox" checked data-c> <b>{E(n)}</b> <span class="q">{E(q)}</span></label>'
                       f'<a href="{E(cp_href(kw))}" target="_blank" rel="nofollow sponsored noopener">쿠팡 가격</a></li>'
                       for gg, n, q, kw in CHARYE_ITEMS if gg == g)
        groups.append(f'<h3>{E(g)}</h3><ul class="cy-l">{rows}</ul>')
    cyfaq = [('2026년 설 차례상 비용은 얼마였어요?', 'aT(한국농수산식품유통공사)가 설 직전에 조사한 4인 가족 차례상 평균 비용은 20만 2,691원이었고, 전통시장이 대형유통업체보다 약 19% 저렴했어요. 한국물가정보 조사로는 전통시장 약 29만 6,500원, 대형마트 약 40만 6,880원이었어요. 조사 기관마다 품목과 양이 달라 금액이 차이 나요.'),
             ('2027년 설 차례상 비용은 언제 나와요?', '보통 설 2~3주 전에 aT와 한국물가정보 등이 조사 결과를 발표해요. 발표되면 이 페이지 숫자를 바로 바꿔 둘게요.'),
             ('인원이 늘면 비용도 그대로 늘어나요?', '과일·고기처럼 양이 늘어나는 품목은 비슷하게 늘지만, 술·약과·제기처럼 인원과 상관없는 품목도 있어서 정확히 비례하지는 않아요. 여기 숫자는 4인 기준을 인원수만큼 늘린 대략적인 값이에요.'),
             ('전통시장과 마트 중 어디가 저렴해요?', '2026년 설 조사에서는 전통시장이 대체로 저렴했어요. 다만 과일·계란은 마트가, 고기·나물은 전통시장이 유리한 경우가 많다는 조사도 있으니 품목별로 나눠 사면 더 아낄 수 있어요.'),
             ('차례상을 간소하게 차려도 되나요?', '최근에는 음식 가짓수를 줄이고 전은 사서 쓰는 집이 많아요. 냉동 모둠전, 손질된 나물 세트를 쓰면 장보는 양과 시간이 크게 줄어요.')]
    cjs = ('<script>(function(){var B=[202691,296500,406880],n=4,b=document.querySelectorAll(".cy-n button");'
           'function f(v){return Math.round(v/1000)*1000}function w(v){return (v/10000).toFixed(1).replace(/\\.0$/,"")+"만원"}'
           'function r(){var k=n/4;document.getElementById("cy-a").textContent="약 "+w(f(B[0]*k));'
           'document.getElementById("cy-m").textContent=w(f(B[1]*k));document.getElementById("cy-t").textContent=w(f(B[2]*k));'
           'document.getElementById("cy-p").textContent=n+"명";b.forEach(function(x){x.setAttribute("aria-pressed",x.dataset.n==n?"true":"false")})}'
           'b.forEach(function(x){x.onclick=function(){n=+x.dataset.n;r()}});'
           'var c=document.querySelectorAll("[data-c]"),o=document.getElementById("cy-cnt");function u(){var k=0;c.forEach(function(x){if(x.checked)k++});o.textContent=k+"가지"}'
           'c.forEach(function(x){x.onchange=u});u();r()})();</script>')
    CYCSS = ('<style>.cy-n{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:8px 0}'
             '.cy-n button{height:48px;border:1px solid #D6D9EE;border-radius:12px;background:#fff;color:#1B1F4B;font:inherit;font-size:16px;cursor:pointer}'
             '.cy-n button[aria-pressed=true]{border:2px solid #3B3FB6;background:#EEF0FA;color:#3B3FB6;font-weight:700}'
             '.cy-r{background:#1B1F4B;color:#fff;border-radius:18px;padding:18px}.cy-r p{margin:0;color:#C9CCF2;font-size:15px}'
             '.cy-r .big{font-family:"Pretendard Variable","Pretendard",sans-serif;font-weight:700;font-size:40px;line-height:1.15;color:#fff;margin:4px 0}'
             '.cy-g{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:12px}.cy-g div{background:#2A2F66;border-radius:12px;padding:10px 12px}'
             '.cy-g b{display:block;font-size:20px;color:#fff}.cy-l{list-style:none;margin:0 0 8px;padding:0}'
             '.cy-l li{display:flex;align-items:center;gap:10px;justify-content:space-between;padding:10px 0;border-bottom:1px solid #EEF0FA}'
             '.cy-l label{display:flex;align-items:center;gap:8px;min-width:0;flex-wrap:wrap}.cy-l input{width:20px;height:20px;accent-color:#3B3FB6}'
             '.cy-l .q{color:#4A4F7A;font-size:14px}.cy-l a{flex:none;font-weight:700;font-size:14px;color:#3B3FB6;white-space:nowrap}'
             '.cy-t{list-style:none;margin:0;padding:0}.cy-t li{display:grid;grid-template-columns:92px 1fr;gap:10px;padding:8px 0}.cy-t b{color:#3B3FB6}</style>')
    cbody = (f'<div class="dl"><section class="card"><h1 style="margin:0 0 6px">설 차례상 비용 얼마? 인원수별로 바로 확인</h1>'
             '<p style="margin:0">2026년 설 aT·한국물가정보 조사 금액을 기준으로, 우리 집 인원수에 맞춰 대략 얼마 드는지 보여 드려요. 2027년 설 조사가 발표되면 바로 바꿔 둘게요.</p></section>'
             '<section class="card"><h2>몇 명이 드세요?</h2><div class="cy-n">'
             + ''.join(f'<button type="button" data-n="{k}">{k}명</button>' for k in (2, 4, 6, 8)) + '</div>'
             '<div class="cy-r"><p><span id="cy-p">4명</span> 차례상 예상 비용 (aT 평균 기준)</p><div class="big" id="cy-a">약 20.3만원</div>'
             '<p>2026년 설 직전 aT 조사 평균 202,691원(4인)을 인원수만큼 늘린 대략적인 값이에요.</p>'
             '<div class="cy-g"><div><p>전통시장 (한국물가정보)</p><b id="cy-m">29.7만원</b></div><div><p>대형마트 (한국물가정보)</p><b id="cy-t">40.7만원</b></div></div></div></section>'
             f'<section class="card"><h2>장보기 목록 · <span id="cy-cnt">0가지</span></h2><p class="sub">집에 있는 건 체크를 풀어 두세요. "쿠팡 가격"을 누르면 그 재료의 오늘 가격을 볼 수 있어요.</p>{"".join(groups)}</section>'
             '<section class="card"><h2>언제 무엇을 살까</h2><ul class="cy-t"><li><b>설 2주 전</b><span>곶감·밤·대추, 약과·청주 같은 상온 재료와 제기</span></li>'
             '<li><b>설 1주 전</b><span>사과·배 같은 과일, 떡국떡</span></li><li><b>설 2~3일 전</b><span>고기·생선, 나물·두부·계란 같은 신선 재료</span></li></ul></section>'
             '<section class="card"><h2>이렇게 하면 아껴요</h2><ul style="margin:0;padding-left:20px;line-height:1.8">'
             '<li>과일은 차례에 올릴 것만 큰 것으로, 나머지는 실속형으로 사세요.</li><li>전과 나물은 냉동 모둠전·손질 나물 세트로 바꾸면 재료비와 시간이 같이 줄어요.</li>'
             '<li>고기·나물은 전통시장, 과일·계란은 마트가 유리했다는 조사가 많아요. 나눠 사 보세요.</li></ul></section>'
             + room_btn('cat') + H['faq_html'](cyfaq)
             + '<p class="dl-note" style="color:#4E5968">출처: 한국농수산식품유통공사(aT) 2026년 설 차례상 비용 조사, 한국물가정보 2026년 설 차례상 비용 조사(4인 기준). 금액은 조사 기관·품목·양에 따라 달라요.</p>'
             f'<p class="dl-note">{E(H["DISCLOSURE"])}</p></div>')
    write(cy, page('설 차례상 비용 얼마? 2027 설 인원수별 장보기 목록 | 내시간에',
                   '설 차례상 비용을 2명·4명·6명·8명 인원수별로 바로 확인하세요. 2026년 aT 조사 평균 20만 2천원, 전통시장·대형마트 비교, 장보기 목록과 사는 시기까지.',
                   cy, cbody, crumbs=[('내시간에', '/'), ('설 차례상 비용', cy)], jsonld=[H['faq_ld'](cyfaq)], extra_head=OG + CSS + CYCSS, scripts=JS + cjs))
    urls.append(cy)
    urls.insert(0, hub)
    return urls

GINTRO = {
    '생필품': '휴지·물티슈·세제는 용량과 롤 수가 제각각이라 상품 가격만 보면 어느 쪽이 저렴한지 헷갈려요. 그래서 두루마리 화장지는 1롤당, 물티슈는 100매당, 세제·샴푸는 1L당 가격으로 바꿔 줄을 세웠어요. 떨어지기 전에 쟁여 두기 좋은 날을 알려 드려요.',
    '먹거리': '생수는 1L당, 라면은 1봉당, 쌀은 1kg당, 고기는 100g당 가격으로 바꿔서 매일 아침 순위를 다시 매겨요. 묶음 개수와 중량이 달라도 장바구니에 무엇을 담아야 덜 쓰는지 바로 보여요.'}
GHOT = {'생필품': '휴지·세제, 지금 평소보다 내린 상품', '먹거리': '장보기 전에 볼 오늘 내린 먹거리'}
GLIST = {'생필품': '롤당·매당·L당으로 본 생활용품', '먹거리': 'L당·봉당·kg당으로 본 먹거리'}
GFAQ = {
    '생필품': [('두루마리 화장지는 몇 롤짜리가 제일 저렴해요?', '보통 30롤 묶음이 1롤당 가격이 가장 낮게 나오지만, 롤 길이(m)와 겹수가 상품마다 달라요. 같은 3겹·같은 길이끼리 비교하면 정확해요.'),
              ('세탁세제는 가루와 액체 중 뭐가 저렴해요?', '1회 사용량 기준으로는 가루가 대체로 저렴하지만, 요즘은 액체 대용량 리필 제품이 1L당 가격이 많이 내려왔어요. 이 페이지는 액체 세제 1L당 가격으로 비교해요.'),
              ('물티슈 평량은 뭐예요?', '평량(g/㎡)은 원단 두께예요. 숫자가 클수록 두껍고 잘 안 찢어져요. 같은 100매당 가격이라도 평량이 높으면 쓰는 양이 줄어요.')],
    '먹거리': [('생수는 2L와 500ml 중 뭐가 저렴해요?', '1L당으로 보면 2L 묶음이 대부분 더 저렴해요. 다만 들고 다닐 일이 많으면 500ml가 버리는 양이 적어 실제로는 이득일 수 있어요.'),
              ('쌀은 언제 사는 게 좋아요?', '햅쌀이 나오는 가을 이후 가격이 내려가는 경우가 많아요. 도정일이 최근일수록 밥맛이 좋으니 10kg 이하로 자주 사는 것도 방법이에요.'),
              ('냉동 삼겹살과 냉장 삼겹살 가격 차이가 왜 커요?', '냉동은 수입산이 많고 보관 기간이 길어 100g당 가격이 낮아요. 원산지와 냉장·냉동 표시를 함께 보고 비교하세요.')]}

CAR_ITEMS = [
    ('와이퍼', '자동차 와이퍼', '비 오는 날 시야가 흐리면 위험해요. 6개월~1년마다 바꾸는 소모품이에요.', '내 차 운전석·조수석 길이(예: 650mm·400mm)를 먼저 확인하세요.'),
    ('엔진오일', '엔진오일 5W30', '직접 갈지 않더라도 정비소에 가져가면 공임만 내고 바꿀 수 있어요.', '차량 설명서의 점도(5W-30 등)와 규격(API·ACEA)을 맞추세요.'),
    ('블랙박스', '블랙박스 2채널', '사고 났을 때 가장 확실한 증거예요. 앞뒤 2채널이 기본이에요.', '야간 화질, 주차 녹화, 메모리 카드 용량을 함께 보세요.'),
    ('차량용 휴대폰 거치대', '차량용 휴대폰 거치대 무선충전', '내비를 보면서 운전하려면 시선이 덜 가는 위치에 고정하는 게 중요해요.', '송풍구형·대시보드형 중 내 차 구조에 맞는 걸 고르세요.'),
    ('차량용 방향제', '차량용 방향제', '좁은 차 안 냄새를 잡아 줘요. 송풍구에 꽂는 형태가 가장 많이 팔려요.', '향이 너무 강하면 멀미가 날 수 있어 은은한 향을 추천해요.'),
    ('점프스타터', '점프스타터', '겨울 아침 배터리가 방전됐을 때 혼자서 시동을 걸 수 있어요.', '내 차 배기량에 맞는 최대 전류(A)인지 확인하세요.'),
    ('무선 타이어 공기주입기', '무선 타이어 공기주입기', '공기압 경고등이 떴을 때 주유소까지 가지 않아도 바로 채울 수 있어요.', '목표 압력을 설정하면 자동으로 멈추는 제품이 편해요.'),
    ('차량용 무선 청소기', '차량용 무선 청소기', '시트 틈새 과자 부스러기와 모래를 빠르게 치워요.', '흡입력(Pa)과 틈새 노즐 포함 여부를 보세요.'),
    ('세차 타월·세차용품', '세차 타월 극세사', '셀프 세차장에서 물기 제거만 잘해도 물때가 덜 생겨요.', '두툼한 극세사 타월이 흠집이 덜 나요.'),
    ('김서림 방지제', '자동차 김서림 방지제', '겨울과 장마철 유리 안쪽 김서림을 줄여 줘요.', '유리 안쪽을 깨끗이 닦은 뒤 발라야 효과가 오래가요.'),
]
CAR_KWS = [kw for _, kw, _, _ in CAR_ITEMS]


TOSS_DIS = '이 포스팅은 토스쇼핑 쉐어링크 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'
CP_DIS = '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'

HUB_FAQ = [
    ('핫딜은 어떻게 골라요?', '같은 상품의 지난 2주 가격보다 15% 넘게 내렸거나, 그 품목의 평소 단위 가격(1L당·1봉당 등)보다 10% 넘게 저렴한 상품만 핫딜로 표시해요. 그냥 할인 표시가 붙은 상품이 아니라 실제 기록과 비교한 값이에요.'),
    ('가격은 언제 확인해요?', '매일 새벽 쿠팡 골드박스·카테고리 베스트·품목별 가격을 모아요. 토스 특가는 남은 시간이 화면에서 실시간으로 줄어들어요. 모든 가격 옆에 확인한 날짜를 적어 둬요.'),
    ('단위 가격은 어떻게 계산해요?', '상품 이름에 적힌 용량과 개수(예: 2L 12병, 120g 40봉)를 읽어서 총량으로 나눠요. 이름만으로 양을 알 수 없는 상품은 단위 가격 없이 따로 보여 줘요.'),
    ('‘올랐어요’, ‘목록에서 사라졌어요’는 무슨 뜻이에요?', '어제보다 5% 넘게 비싸지면 ‘올랐어요’, 어제 핫딜이었던 상품이 오늘 검색 결과에 없으면 ‘목록에서 사라졌어요’로 알려 드려요. 품절이나 판매 종료일 수 있어요.'),
    ('여기서 사면 더 비싸요?', '아니에요. 링크를 눌러 사도 가격은 같아요. 일부 링크(쿠팡·토스)는 제휴 링크라서 내시간에가 판매처에서 일정액의 수수료를 받을 수 있어요.'),
]


def _amz(kw):
    from urllib.parse import quote_plus
    return 'https://www.amazon.com/s?k=' + quote_plus(kw)


def _ali(kw):
    from urllib.parse import quote
    return 'https://ko.aliexpress.com/w/wholesale-' + quote(kw.replace(' ', '-')) + '.html'



USD_KRW = 1450
_ICE = [  # (아이콘, 부품, 검색 접두, 검색어, 최저$, 최고$)
    ('🛢️', '오일필터', '{pb}', 'oil filter', 8, 15), ('🌬️', '엔진 에어필터', '{pb}', 'engine air filter', 15, 35),
    ('😷', '에어컨(캐빈) 필터', '{pb}', 'cabin air filter', 15, 35), ('🌧️', '와이퍼', '{pb}', 'wiper blade', 15, 40),
    ('⚡', '점화 플러그', '{pb}', 'spark plug', 8, 20), ('🛑', '브레이크 패드', '{pb}', 'brake pads', 40, 110),
    ('🧹', '올웨더 매트', 'WeatherTech', 'FloorLiner', 120, 260), ('📦', '트렁크 매트', 'WeatherTech', 'cargo liner', 100, 180),
    ('🚿', '머드가드', '{pb}', 'splash guards mud flaps', 50, 140), ('🔑', '키 케이스', '', 'key fob cover', 8, 25),
    ('🧰', '전문가용 진단 스캐너', 'Autel', 'MaxiSys diagnostic scanner', 300, 1500), ('🔋', '순정 알터네이터', '{pb}', 'alternator', 200, 450),
    ('🧭', '쇼크 업소버·스트럿', '{pb}', 'shock absorber strut', 100, 300), ('🏕️', '루프랙 크로스바', 'Thule', 'roof rack crossbars', 300, 650),
    ('🛡️', '맞춤 차량 커버', 'Covercraft', 'custom car cover', 180, 420)]
_TES = [('🧹', '올웨더 매트', '3D MAXpider', 'all weather floor mats', 90, 230), ('📦', '트렁크·프렁크 매트', '', 'trunk frunk mat', 40, 120),
        ('📱', '화면 보호필름', 'Spigen', 'screen protector', 15, 40), ('🗂️', '센터 콘솔 정리함', '', 'center console organizer', 15, 35),
        ('😷', 'HEPA 에어필터', '', 'HEPA cabin air filter', 20, 45), ('🌧️', '와이퍼', '', 'wiper blades', 20, 45),
        ('☂️', '루프 선쉐이드', '', 'glass roof sunshade', 30, 70), ('🚿', '머드가드', '', 'mud flaps', 25, 60),
        ('💺', '시트 커버', '', 'seat covers', 100, 250), ('🔌', '충전 케이블 정리', '', 'charging cable organizer', 10, 30),
        ('🏕️', '루프랙', 'Thule', 'roof rack', 300, 650), ('🛏️', '차박 매트리스', '', 'camping air mattress', 150, 320),
        ('🛞', '휠 커버', '', 'wheel covers', 80, 250), ('🛡️', '맞춤 차량 커버', 'Covercraft', 'car cover', 200, 450)]
def _br(pb, mk, models, parts):
    return {'pb': pb, 'mk': mk, 'models': models, 'parts': sorted([(a, b, c.replace('{pb}', pb), d, e, f) for a, b, c, d, e, f in parts], key=lambda x: (x[5] > 200, -x[5]))}
USCAR = {
    '포드': _br('Motorcraft', 'Ford', [('익스플로러', 'Explorer', '2011년 이후'), ('브롱코', 'Bronco', '2021년 이후'), ('레인저', 'Ranger', '2019년 이후'),
                                     ('머스탱', 'Mustang', '2015년 이후'), ('F-150', 'F-150', '2015년 이후'), ('익스페디션', 'Expedition', '2018년 이후'), ('쿠가(이스케이프)', 'Escape', '2013년 이후')], _ICE),
    '링컨': _br('Motorcraft', 'Lincoln', [('에비에이터', 'Aviator', '2020년 이후'), ('노틸러스', 'Nautilus', '2019년 이후'), ('코세어', 'Corsair', '2020년 이후'),
                                        ('내비게이터', 'Navigator', '2018년 이후'), ('MKZ', 'MKZ', '2013~2020년')], _ICE),
    '지프': _br('Mopar', 'Jeep', [('랭글러', 'Wrangler JL', '2018년 이후'), ('그랜드체로키', 'Grand Cherokee', '2014년 이후'), ('글래디에이터', 'Gladiator', '2020년 이후'),
                                ('컴패스', 'Compass', '2017년 이후'), ('레니게이드', 'Renegade', '2015년 이후')], _ICE),
    '쉐보레': _br('ACDelco', 'Chevrolet', [('타호', 'Tahoe', '2015년 이후'), ('트래버스', 'Traverse', '2018년 이후'), ('콜로라도', 'Colorado', '2015년 이후'),
                                        ('실버라도', 'Silverado', '2014년 이후'), ('카마로', 'Camaro', '2016년 이후')], _ICE),
    '캐딜락': _br('ACDelco', 'Cadillac', [('에스컬레이드', 'Escalade', '2015년 이후'), ('XT4', 'XT4', '2019년 이후'), ('XT5', 'XT5', '2017년 이후'),
                                       ('XT6', 'XT6', '2020년 이후'), ('CT5', 'CT5', '2020년 이후')], _ICE),
    'GMC': _br('ACDelco', 'GMC', [('시에라', 'Sierra', '2014년 이후'), ('유콘', 'Yukon', '2015년 이후')], _ICE),
    '테슬라': _br('테슬라 호환', 'Tesla', [('모델Y', 'Model Y', '주니퍼 포함'), ('모델3', 'Model 3', '하이랜드 포함'), ('모델S', 'Model S', '2021년 이후'), ('모델X', 'Model X', '2021년 이후')], _TES),
}
ALI_STEPS = [
    ('개인통관고유부호 받기 (사는 사람 본인, 5분)', '관세청 개인통관고유부호 사이트(unipass.customs.go.kr)에서 [신규발급] → 휴대폰 본인인증을 하면 P로 시작하는 13자리 번호가 바로 나와요. 알리 주문에도 꼭 필요해요.'),
    ('알리익스프레스 가입하기', '알리익스프레스 앱이나 ko.aliexpress.com에서 [로그인/회원가입]을 누르고 이메일, 구글, 카카오 계정 중 하나로 가입해요. 한국어 화면이라 어렵지 않아요.'),
    ('배송지와 통관부호 등록하기', '[계정] → [배송지 주소]에서 이름, 휴대폰 번호, 주소를 한국어로 넣고 통관부호 칸에 P로 시작하는 번호를 넣어요. 이름·휴대폰 번호가 통관부호 정보와 같아야 통관이 빨라요.'),
    ('내시간에에서 상품 누르고 고르기', '이 페이지 버튼을 누르면 알리 상품 화면이 열려요. 색상·사이즈 같은 옵션을 고르고, 구매자가 직접 올린 사진 리뷰와 판매자 평점, 예상 도착일을 확인하세요.'),
    ('쿠폰 적용하고 결제하기', '장바구니에서 [구매하기]를 누르면 쓸 수 있는 쿠폰이 자동으로 나와요. 원화로 표시되고, 국내 카드나 간편결제로 결제할 수 있어요. 결제 전에 상품값과 배송비를 더한 총액을 확인하세요.'),
    ('배송 조회하고 받기', '[주문] → [배송 조회]에서 위치를 볼 수 있어요. 한국에 들어오면 관세청 UNI-PASS 화물진행정보로 통관 단계를 볼 수 있고, 국내 택배로 집까지 와요. 150달러를 넘으면 세금 납부 안내 문자가 와요.'),
    ('문제가 생기면 환불 요청하기', '물건이 안 오거나 설명과 다르면 [주문] → 주문 상세 → [환불/반품 요청]을 눌러 사진이나 영상을 올리세요. [구매 확정]을 누르기 전에 해야 해요.'),
]
CAR_FIT_STEP = ('차량 부품은 내 차에 맞는지 확인하기', '차량 부품을 살 때만 하는 단계예요. 상품 페이지 위쪽 [Check fit]에 연식·모델·엔진을 넣어 "This fits your vehicle"이 뜨는지 보세요. 기존 부품에 적힌 번호와 상품 설명의 부품 번호가 같은지도 확인하세요.')
AMZ_STEPS = [
    ('개인통관고유부호 받기 (사는 사람 본인, 5분)', '관세청 개인통관고유부호 사이트(unipass.customs.go.kr)에 들어가 [신규발급]을 누르고 휴대폰 본인인증을 하면 P로 시작하는 13자리 번호가 바로 나와요. 이 번호를 메모해 두세요. 2026년 이후 새로 받은 번호는 유효기간이 1년이라, 기간이 지나면 같은 사이트에서 갱신해야 해요.'),
    ('아마존 회원가입 (사는 사람 본인)', 'amazon.com 오른쪽 위 [Account & Lists] → [Start here]를 누르고 영문 이름, 이메일, 비밀번호를 넣어요. 이메일로 온 인증번호를 입력하면 가입이 끝나요. [Your Account] → [Your Payments] → [Add a payment method]에서 해외 결제가 되는 비자·마스터 카드를 등록하세요.'),
    ('배송지를 한국으로 바꾸기', '아마존 화면 왼쪽 위 [Deliver to]를 누르고 [Ship outside the US]에서 Korea를 고르세요. 그러면 상품마다 한국으로 바로 보내 주는지(직배송) 표시가 나와요. "cannot be shipped"가 뜨면 직배송이 안 되는 상품이에요.'),
    ('내시간에에서 상품 누르고 확인하기', '이 페이지의 상품 버튼을 누르면 아마존 상품 페이지가 열려요. 색상·사이즈 같은 옵션을 고르고 별점과 리뷰 수를 확인하세요. 판매자가 "Ships from Amazon, Sold by Amazon"이면 한국 직배송이 되는 경우가 많아요.'),
    ('영문 주소와 통관부호 입력하기', '장바구니에서 [Proceed to checkout] → [Add a new address]를 눌러요. 나라는 Korea, 이름은 여권 영문 이름, 주소는 도로명주소 안내시스템(juso.go.kr)에서 찾은 영문 주소, 우편번호 5자리, 휴대폰 번호(+82)를 넣어요. 주문 화면에 통관부호 칸(Personal Customs Clearance Code)이 나오면 P로 시작하는 번호를 넣으세요. 이름·휴대폰 번호가 통관부호 정보와 다르면 통관이 멈춰요.'),
    ('결제 전에 총액 확인하고 결제하기', '주문 화면에 상품값, 배송비, 수입 관련 비용 예치금(Import Fees Deposit)이 따로 나와요. 예치금은 세금을 미리 걷는 돈이라, 실제 세금이 더 적으면 아마존이 나중에 차액을 돌려줘요. 결제 통화 선택(Currency)이 나오면 원화 대신 미국 달러(USD)를 고르세요. 아마존 환율보다 카드사 환율이 유리한 경우가 많아요.'),
    ('직배송이 안 되면 배송대행지 이용하기', '배송대행 업체(배대지)에 가입하면 미국 주소를 받아요. 그 주소를 아마존 배송지로 넣어 주문하고, 배대지 사이트에 주문한 물건 이름·가격·수량을 적은 배송 신청서를 내요. 미국 창고에 도착하면 무게만큼 배송비를 내고 한국으로 받아요.'),
    ('배송 조회하고 세금 내기', '아마존 [Your Orders] → [Track package]에서 운송장 번호를 확인하세요. 한국에 도착하면 관세청 UNI-PASS의 화물진행정보에서 통관 단계를 볼 수 있어요. 200달러를 넘어 세금이 나오면 문자나 카카오톡으로 납부 안내가 와요. 세금을 내면 국내 택배로 집까지 와요. 보통 주문부터 1~2주 걸려요.'),
]


AMZ0 = [  # (세부 카테고리, 설명, [(아이콘, 상품, 검색어, 최저$, 최고$, 메모, ASIN)])
    ('영양제·생활용품 (200달러 아래)', '물건값이 작아서 미국발 면세 한도 안에 들어가는 인기 생활용품이에요. 영양제(건강기능식품)는 개인 사용으로 6병까지만 들여올 수 있어요.', [
        ('💊', '커클랜드 오메가3 피쉬오일', 'Kirkland Signature Fish Oil', 15, 30, '영양제는 6병까지', ''),
        ('💊', '센트룸 멀티비타민', 'Centrum Multivitamin', 15, 35, '영양제는 6병까지', ''),
        ('💄', '버츠비 립밤 세트', "Burt's Bees Lip Balm pack", 9, 16, '여러 개 묶음이 싸요', ''),
        ('🧴', '바세린 오리지널 퓨어 젤리', 'Vaseline Original Petroleum Jelly', 5, 12, '대용량이 국내보다 싸요', ''),
    ]),
    ('미국산 주방 가전·조리도구', '미국 공장에서 만든 제품은 한미 FTA로 관세가 0%예요. 국내 판매가가 미국보다 크게 비싼 대표 품목이에요.', [
        ('🥤', '바이타믹스 A3500 블렌더', 'Vitamix A3500', 350, 650, '110V 전용, 변압기 필요', 'B09TS1KKHV'),
        ('🥣', '키친에이드 아티산 스탠드 믹서 5쿼트', 'KitchenAid KSM150PS', 300, 450, '110V 전용, 변압기 필요', 'B00005UP2L'),
        ('🍳', '올클래드 D3 프라이팬 10인치 (뚜껑 포함)', 'All-Clad D3 fry pan', 100, 180, '미국산 D3 라인', 'B00FUF5OIS'),
        ('🍲', '롯지 무쇠 스킬렛 12인치', 'Lodge cast iron skillet 12', 25, 45, '미국 테네시산', 'B00006JSUB'),
    ]),
    ('미국산 신발·가방·아웃도어', '옷·신발은 원래 관세가 13%로 높아요. 미국산이면 FTA로 관세 0%라 직구 이득이 가장 커요.', [
        ('🥾', '레드윙 아이언 레인저 8111', 'Red Wing Iron Ranger 8111', 330, 420, '반 치수 작게 신는 경우 많음', 'B001IOLGIW'),
        ('👟', '뉴발란스 990v6 메이드 인 USA', 'New Balance 990v6 Made in USA', 200, 260, '"Made in USA" 모델', 'B0CJB2NZZL'),
        ('🥾', '대너 마운틴 라이트 II 고어텍스', 'Danner Mountain Light II', 400, 480, '미국 오리건산', 'B0002L4N0K'),
        ('🎒', '필슨 오리지널 브리프케이스', 'Filson Original Briefcase', 350, 600, '미국산 표시 확인', 'B01AB2350S'),
        ('🔪', '벤치메이드 버그아웃 535', 'Benchmade Bugout 535', 150, 200, '칼은 통관 보류될 수 있어 길이 확인', 'B0CVQZ8H1Y'),
        ('🔧', '레더맨 서지 멀티툴', 'Leatherman Surge', 100, 150, '미국산, 칼날 길이 확인', 'B000BS03YY'),
    ]),
    ('관세 0% 전자기기 (IT 협정)', '노트북·태블릿·모니터·PC 부품·게임기는 어느 나라에서 만들었든 관세가 0%예요. 200달러를 넘으면 부가세 10%만 내요.', [
        ('🎮', '에이수스 ROG 스트릭스 G18 (RTX 5070)', 'ASUS ROG Strix G18 RTX 5070', 1800, 2400, '영문 키보드', 'B0H7QWMD17'),
        ('💻', '맥북 프로 14 (M5)', 'MacBook Pro 14 M5', 1500, 1900, '영문 키보드, 미국 보증', 'B0FWD623D1'),
        ('📱', '아이패드 프로 11 (M5) 256GB', 'iPad Pro 11 M5', 1000, 1200, '와이파이 모델', 'B0FWD1K669'),
        ('🖥️', '에이수스 TUF RTX 5070 Ti 그래픽카드', 'ASUS TUF RTX 5070 Ti', 800, 1100, '파워 용량 확인', 'B0DS6WTXGP'),
        ('🖥️', 'LG 울트라기어 27 OLED 480Hz', 'LG 27GX790A-B', 650, 900, '크고 무거워 배송비 큼', 'B0DMPTN8DG'),
        ('🕹️', '휴대용 게임기 (스팀덱 등)', 'Steam Deck OLED', 450, 700, '아마존 판매처·정품 여부 확인', ''),
        ('💾', '삼성 990 PRO 4TB SSD', 'Samsung 990 PRO 4TB', 300, 450, '미국이 저렴할 때 많음', 'B0CHGT1KFJ'),
    ]),
]
ABROAD = [
    {'slug': '아마존', 'kind': 'amz', 'crumb': '아마존 직구(면세)', 'color': '#232F3E',
     'title': '아마존 직구 추천템 - 관세 0% 노트북·게임기, 200달러 면세 생활·차량용품 | 내시간에',
     'desc': '관세 0%라 부가세만 내는 노트북·태블릿·게임기, 아마존 직구로 사면 이득인 세차용품, OBD2 스캐너, 주방 수납, 공구, 영양제를 골랐어요. 미국발 200달러 면세 기준, 영양제 6병 제한, 배송대행지 쓰는 법까지.',
     'h1': '아마존 직구, 면세로 사는 추천템',
     'intro': '국내에서 비싸게 팔리거나 구하기 어려운 미국 브랜드 차량·생활용품을 골랐어요. 미국에서 보내는 물건은 목록통관 대상이면 물품 가격 200달러까지 관세와 부가세가 없어요. 버튼을 누르면 아마존 검색 결과가 열려요.',
     'dis': '내시간에는 아마존 어소시에이트로서 적격 구매에서 수익을 얻습니다.',
     'top': '<section class="card" style="border:2px solid #232F3E"><h2>🚙 미국차 오너라면: 순정부품 직구</h2><p>포드·링컨 모터크래프트, 지프 모파, 쉐보레·캐딜락 ACDelco 순정 필터·와이퍼와 테슬라 모델Y 매트·용품을 200달러 면세로 사는 법을 따로 모았어요.</p><a class="kbtn" style="background:#232F3E" href="/%EB%AF%B8%EA%B5%AD%EC%B0%A8-%EC%88%9C%EC%A0%95%EB%B6%80%ED%92%88/">미국차 순정부품 보기</a></section><section class="card" style="border:2px solid #D9302C"><h2>💸 관세 0% 고가템</h2><p>미국산이라 한미 FTA로 관세가 0%인 바이타믹스·키친에이드·레드윙, 관세 0% 전자기기 맥북·그래픽카드를 비싼 순으로 모았어요.</p><a class="kbtn" style="background:#D9302C" href="/%EC%95%84%EB%A7%88%EC%A1%B4-%EA%B4%80%EC%84%B80/">관세 0% 고가템 보기</a></section>',
     'items': [
         ('노트북·태블릿 (관세 0%)', '노트북과 태블릿은 관세가 0%라 200달러를 넘어도 부가세 10%만 내요. 미국 할인 시즌에는 국내가보다 훨씬 저렴한 경우가 많아요.', '키보드 자판이 영문 전용이에요. 국내 무상 수리가 되는지(글로벌 보증) 먼저 확인하세요.', '아마존에서 노트북 보기', _amz('laptop'), ''),
         ('게임기·모니터·PC 부품 (관세 0%)', '게임기, 모니터, 그래픽카드·SSD 같은 PC 부품도 관세가 0%예요. 비싼 물건일수록 아끼는 금액이 커요.', '모니터는 크고 무거워 배송비가 커요. 게임기는 지역 제한이 있는지 보세요.', '아마존에서 SSD·모니터 보기', _amz('ssd'), ''),
         ('세차 왁스·디테일러', '미국 세차용품 브랜드 제품은 국내 판매가가 현지보다 두 배 가까이 비싼 경우가 많아요.', '물왁스(스프레이)는 초보도 쉽고, 고체 왁스는 오래가요. 액체는 배송 중 샐 수 있어 리뷰를 보세요.', '아마존에서 세차 왁스 보기', _amz('car wax spray'), ''),
         ('차량 가죽 시트 클리너', '가죽 시트용 클리너와 컨디셔너가 한 번에 들어 있는 세트가 많아요.', '천연 가죽용인지 인조 가죽용인지 먼저 확인하세요.', '아마존에서 가죽 클리너 보기', _amz('leather cleaner conditioner car'), ''),
         ('OBD2 블루투스 스캐너', '엔진 경고등이 떴을 때 고장 코드를 휴대폰으로 바로 볼 수 있어요. 정비소 가기 전에 원인을 짐작할 수 있어요.', '블루투스·무선 기기는 개인이 쓸 1대만 인증 없이 들여올 수 있어요.', '아마존에서 OBD2 스캐너 보기', _amz('OBD2 scanner bluetooth'), ''),
         ('주방 밀폐 수납용기', '버튼 하나로 잠기는 미국 브랜드 밀폐용기 세트는 직구가가 훨씬 낮은 편이에요.', '세트 구성(개수·용량)과 식기세척기 사용 가능 여부를 보세요.', '아마존에서 밀폐용기 보기', _amz('airtight food storage containers set'), ''),
         ('손공구 세트', '라쳇·소켓 세트처럼 미국에서 흔한 공구가 저렴해요.', '공구는 무거워서 배송비가 커져요. 물건값 말고 배송비까지 더한 총액으로 비교하세요.', '아마존에서 공구 세트 보기', _amz('mechanics tool set'), ''),
         ('영양제(비타민·오메가3)', '대용량 병이 많아 1알당 값이 낮아요.', '건강기능식품은 미국발이라도 150달러, 6병까지만 면세예요. 병 수를 꼭 세어 보세요.', '아마존에서 영양제 보기', _amz('multivitamin'), ''),
         ('영어 원서·어린이 그림책', '국내에 없는 원서와 보드북을 고를 수 있어요.', '여러 권을 한 번에 사면 배송비 부담이 줄어요.', '아마존에서 원서 보기', _amz('children board books'), ''),
         ('반려동물 장난감·용품', '노즈워크 장난감, 튼튼한 씹기 장난감 브랜드가 다양해요.', '사료·간식은 동물 검역 대상이라 들여오기 어려워요. 장난감과 용품 위주로 사세요.', '아마존에서 반려동물 용품 보기', _amz('dog puzzle toy'), ''),
     ],
     'sec': [
         ('관세 0% 품목: 비싸도 부가세 10%만', '노트북, 태블릿, 스마트폰, 게임기, 모니터, 컴퓨터 부품은 정보기술협정(ITA)에 따라 관세가 0%예요. 200달러 면세를 넘어도 부가세 10%만 붙어요. 반대로 이어폰·헤드폰은 관세 8%, 옷·신발은 13%라 면세 한도를 넘으면 세금이 크게 늘어요. 디지털카메라처럼 자료마다 세율이 다르게 나오는 품목은 관세청 예상세액 조회에서 품목을 골라 확인하세요.'),
         ('미국 직구 면세는 200달러, 예외도 있어요', '미국에서 보내는 물건은 목록통관 대상이면 물품 가격 200달러까지 세금이 없어요. 건강기능식품·의약품처럼 일반통관 품목은 미국발이라도 150달러가 기준이에요. 기준을 1달러라도 넘으면 초과분이 아니라 전체 금액에 관세와 부가세가 붙어요.'),
         ('같은 날 여러 개 사면 합쳐서 봐요', '같은 판매자에게 같은 날 산 물건은 따로 와도 합산될 수 있어요. 배송대행지에서 여러 주문을 합배송하면 합계가 기준을 넘을 수 있으니 신청 전에 금액을 더해 보세요.'),
         ('한국으로 바로 오는지, 배송대행지가 필요한지', '아마존은 상품마다 한국 직배송 여부가 달라요. 상품 페이지에 한국 배송 가능 표시가 있으면 결제 때 수입 관련 비용 예치금이 함께 표시돼요. 직배송이 안 되면 미국 배송대행지 주소로 받아 한국으로 보내야 해요.'),
         ('개인통관고유부호는 미리 받아 두세요', '해외직구 물건을 받으려면 관세청 개인통관고유부호가 필요해요. 주문할 때 받는 사람 이름, 휴대폰 번호와 일치해야 통관이 늦어지지 않아요.'),
     ],
     'faq': [
         ('아마존 직구 면세 한도는 얼마예요?', '미국에서 보내는 목록통관 물품은 200달러, 건강기능식품·의약품 같은 일반통관 물품은 150달러까지 면세예요. 기준은 관세청 안내로 한 번 더 확인하세요.'),
         ('관세가 0%인 직구 품목은 뭐예요?', '노트북, 태블릿, 스마트폰, 게임기, 모니터, 컴퓨터 부품이 대표적이에요. 면세 한도를 넘으면 관세 없이 부가세 10%만 내요. 이어폰은 관세 8%라 헷갈리지 마세요.'),
         ('면세 한도를 넘으면 세금이 얼마나 붙어요?', '한도를 넘으면 물건 전체 가격에 품목별 관세와 부가세 10%가 붙어요. 관세청 해외직구 예상세액 조회로 미리 계산할 수 있어요.'),
         ('아마존 영양제는 몇 병까지 살 수 있어요?', '건강기능식품은 자가사용으로 6병까지, 미국발이라도 150달러 이하일 때 면세예요.'),
         ('블루투스 기기를 직구해도 되나요?', '전파 인증이 없는 무선 기기는 개인이 쓸 목적으로 1대만 들여올 수 있어요. 되팔면 안 돼요.'),
         ('아마존 상품을 눌러서 사면 더 비싸요?', '아니에요. 가격은 같아요. 내시간에가 제휴 수수료를 받을 수 있을 뿐이에요.'),
     ]},
    {'slug': '미국차-순정부품', 'kind': 'amz', 'crumb': '미국차 순정부품 직구', 'color': '#232F3E',
     'title': '미국차 순정부품 직구 - 포드·링컨·지프·쉐보레 순정, 테슬라 모델Y 용품 아마존에서 | 내시간에',
     'desc': '익스플로러·브롱코·머스탱 포드 순정 모터크래프트 필터, 지프 모파 순정, 쉐보레·캐딜락 ACDelco, 테슬라 모델Y·모델3 용품과 웨더텍 매트를 아마존에서 사는 법. 미국발 200달러 면세, 한미 FTA, 부품 번호 찾는 법까지.',
     'custom': 1,
     'h1': '미국차 순정부품, 아마존 직구로 사는 법',
     'intro': '포드·링컨·지프·쉐보레·캐딜락·테슬라처럼 미국 브랜드 차를 타면 국내 센터 부품값이 미국 현지 값의 두세 배인 경우가 많아요. 필터·와이퍼·매트 같은 소모품은 아마존에서 순정 부품 번호로 찾아 직구하면 200달러까지 관세와 부가세 없이 들어와요. 버튼을 누르면 아마존 검색 결과가 열려요.',
     'dis': '내시간에는 아마존 어소시에이트로서 적격 구매에서 수익을 얻습니다.',
     'items': [
         ('포드·링컨 순정 오일필터 (모터크래프트)', '모터크래프트(Motorcraft)는 포드가 만드는 순정 부품 브랜드예요. 익스플로러·레인저·브롱코·머스탱·링컨 에비에이터 오너들이 엔진오일 교환 때 몇 개씩 사 두는 대표 품목이에요.', '차량 설명서나 기존 필터에 적힌 번호(예: FL-910S, FL-500S)로 검색하면 정확해요. 정비소에 가져가면 공임만 내고 갈 수 있어요.', '아마존에서 모터크래프트 오일필터 보기', _amz('Motorcraft oil filter genuine'), ''),
         ('포드·링컨 순정 에어컨(캐빈) 필터·에어필터', '실내 공기를 걸러 주는 캐빈 필터와 엔진 에어필터는 1년에 한 번씩 바꾸는 소모품이에요. 순정 번호로 사면 크기가 딱 맞아요.', '모델·연식·엔진(2.3 에코부스트, 3.0 등)을 함께 넣어 검색하세요. 같은 익스플로러도 연식마다 번호가 달라요.', '아마존에서 모터크래프트 필터 보기', _amz('Motorcraft cabin air filter'), ''),
         ('포드 순정 와이퍼·브레이크 패드', '모터크래프트 와이퍼와 브레이크 패드는 순정과 같은 규격이라 소음과 마모가 적어요. 국내 센터보다 저렴한 경우가 많아요.', '브레이크 패드는 앞·뒤 구분과 부품 번호를 꼭 확인하고, 교환은 정비소에 맡기세요.', '아마존에서 모터크래프트 와이퍼·패드 보기', _amz('Motorcraft wiper blade brake pads'), ''),
         ('지프 순정 부품 (모파)', '모파(Mopar)는 지프·크라이슬러 순정 부품 브랜드예요. 랭글러·그랜드체로키 오너들이 필터, 몰딩, 액세서리를 직구로 많이 사요.', '랭글러는 JL·JK처럼 세대 코드로 검색하면 맞는 부품이 잘 나와요.', '아마존에서 모파 순정 보기', _amz('Mopar genuine Jeep Wrangler'), ''),
         ('쉐보레·캐딜락 순정 부품 (ACDelco)', 'ACDelco는 GM 순정 부품 브랜드예요. 타호·트래버스·콜로라도·캐딜락 에스컬레이드 오너들이 필터, 점화 플러그를 직구해요.', '국내 생산 쉐보레(트랙스·트레일블레이저)는 부품 번호가 다를 수 있어요. 기존 부품 번호로 검색하세요.', '아마존에서 ACDelco 순정 보기', _amz('ACDelco GM genuine parts'), ''),
         ('테슬라 모델Y·모델3 올웨더 매트', '모델Y는 국내에서 가장 많이 팔리는 수입 전기차예요. 미국 브랜드 3D 맥스파이더·웨더텍 매트는 국내 판매가보다 직구가 훨씬 저렴한 편이에요.', '주니퍼(2025년 이후 신형)와 이전 모델은 매트 모양이 달라요. 연식과 5인승·7인승을 확인하세요.', '아마존에서 모델Y 매트 보기', _amz('Tesla Model Y all weather floor mats 3D MAXpider'), ''),
         ('테슬라 화면 보호필름·센터 콘솔 정리함', '15인치 화면 보호필름, 콘솔 정리함, 컵홀더 같은 소품은 테슬라 오너들이 제일 먼저 사는 액세서리예요.', '테슬라 공식몰 정품이 아닌 호환 제품이에요. 모델·연식(하이랜드·주니퍼) 표시를 확인하세요.', '아마존에서 테슬라 용품 보기', _amz('Tesla Model Y screen protector center console organizer'), ''),
         ('웨더텍 플로어 라이너 (미국산)', '웨더텍(WeatherTech)은 미국에서 만드는 차량 바닥 매트예요. 포드·지프·테슬라 등 차종별로 레이저로 재서 만들어 빈틈이 없어요.', '앞좌석·뒷좌석 세트는 200달러를 넘을 수 있어요. 미국산이라 FTA로 관세는 0%가 될 수 있지만 부가세 10%는 붙어요.', '아마존에서 웨더텍 보기', _amz('WeatherTech FloorLiner'), ''),
         ('포드 퍼포먼스·브롱코 액세서리', '브롱코·머스탱·레인저 전용 액세서리(그릴 엠블럼, 몰딩, 수납)는 국내에서 구하기 어려워 직구가 거의 유일한 길이에요.', '외관 부품은 크고 무거워 배송비가 커요. 상품값과 배송비를 더한 총액으로 비교하세요.', '아마존에서 포드 액세서리 보기', _amz('Ford Bronco genuine accessories'), ''),
     ],
     'top': '',
     'sec': [
         ('순정 부품 번호부터 찾으세요', '가장 확실한 방법은 지금 차에 달린 부품이나 정비 명세서에 적힌 번호로 검색하는 거예요. 번호를 모르면 아마존 상품 페이지의 차량 호환 확인(연식·모델·엔진 입력)을 이용하세요. 미국판과 한국판은 같은 모델이라도 사양이 다른 부품이 있어요.'),
         ('미국발 200달러까지 면세', '미국에서 보내는 차량 부품과 용품은 목록통관 대상이면 물품 가격 200달러까지 관세와 부가세가 없어요. 필터 여러 개처럼 작은 부품은 한 번에 사도 면세 안에 들어오는 경우가 많아요. 200달러를 넘으면 전체 금액에 세금이 붙어요.'),
         ('200달러를 넘으면 한미 FTA 확인', '자동차 부품의 기본 관세는 8%지만, 미국에서 만든 물건은 한미 FTA로 관세가 0%가 될 수 있어요. 상품 상세의 원산지(Made in USA)를 확인하세요. 이때도 부가세 10%는 내야 해요. 미국 판매처에서 팔아도 중국산이면 FTA가 적용되지 않아요.'),
         ('직구가 어려운 물건', '엔진오일·부동액 같은 액체와 배터리는 항공 배송이 막히거나 배송대행지에서 받아 주지 않는 경우가 많아요. 전기 충전기는 한국 전압·충전 규격과 맞지 않을 수 있어요. 이런 물건은 국내에서 사는 편이 나아요.'),
         ('테슬라 정품은 공식몰, 아마존은 호환품', '테슬라 순정 액세서리는 주로 테슬라 공식몰에서 팔고, 아마존에는 매트·필름·정리함 같은 호환 액세서리가 많아요. 품질은 리뷰 수와 사진 리뷰를 보고 고르세요.'),
     ],
     'faq': [
         ('포드 순정 부품을 아마존에서 사도 되나요?', '네. 모터크래프트는 포드 순정 부품 브랜드라 아마존에서도 팔아요. 판매자가 Amazon.com이거나 평점 높은 판매자인지 확인하고, 부품 번호로 검색하면 정확해요.'),
         ('익스플로러 오일필터 번호는 뭐예요?', '연식과 엔진마다 달라요. 기존 필터 몸통에 적힌 번호나 정비 명세서를 보고, 아마존 차량 호환 확인에 연식·엔진을 넣어 확인하세요.'),
         ('차량 부품 직구 면세 한도는 얼마예요?', '미국에서 보내는 목록통관 물품은 200달러까지 관세와 부가세가 없어요. 넘으면 전체 금액에 세금이 붙어요.'),
         ('200달러가 넘으면 관세가 얼마예요?', '자동차 부품의 기본 관세는 8%예요. 미국에서 만든 물건은 한미 FTA로 0%가 될 수 있고, 부가세 10%는 따로 붙어요. 정확한 금액은 관세청 해외직구 예상세액 조회로 확인하세요.'),
         ('테슬라 모델Y 매트는 어떤 걸 사야 해요?', '주니퍼(신형)와 이전 모델은 매트 모양이 달라요. 연식과 좌석 수(5인승·7인승)를 맞춰 고르세요.'),
         ('직구한 부품은 어디서 달아요?', '필터·와이퍼는 직접 갈 수 있고, 브레이크 패드처럼 안전과 관련된 부품은 일반 정비소에 가져가 공임만 내고 교환하세요.'),
         ('여기 링크로 사면 더 비싸요?', '아니에요. 가격은 같아요. 내시간에가 아마존 제휴 수수료를 받을 수 있을 뿐이에요.'),
     ]},
    {'slug': '알리', 'kind': 'ali', 'crumb': '알리 최저가', 'color': '#E43225',
     'title': '알리 최저가 - 알리익스프레스 추천템, 차량 소품·정리함·충전 케이블 저렴하게 사는 법 | 내시간에',
     'desc': '알리익스프레스에서 사면 이득인 차량 소품, 수납 정리함, 케이블, 휴대폰 케이스, 캠핑 소품을 골랐어요. 중국발 150달러 면세, 배송 기간, 어린이 제품 주의점까지.',
     'h1': '알리 최저가 추천템',
     'intro': '국내에서 몇 배 비싸게 파는 소품을 알리익스프레스에서 고르는 방법을 모았어요. 중국에서 보내는 물건은 물품 가격 150달러까지 면세예요. 급하지 않고 자주 쓰는 작은 물건일수록 이득이 커요.',
     'dis': '이 페이지의 알리익스프레스 링크는 어필리에이트 링크로, 구매 시 내시간에가 일정액의 수수료를 받을 수 있어요.',
     'items': [
         ('차량용 정리 소품', '컵홀더 확장, 시트 틈새 쿠션, 트렁크 정리함처럼 국내 판매가가 높은 작은 소품이 많아요.', '차종에 맞는 크기인지 상세 사진의 치수(cm)를 꼭 보세요.', '알리에서 차량 소품 보기', _ali('car organizer'), ''),
         ('충전 케이블·고속 충전기', 'C타입 케이블처럼 자주 잃어버리는 물건을 여러 개 사 두기 좋아요.', '충전기는 정격 출력(W) 표시와 리뷰의 실제 측정값을 함께 보세요.', '알리에서 케이블 보기', _ali('usb c cable fast charging'), ''),
         ('휴대폰 케이스·보호필름', '같은 디자인이 국내 오픈마켓의 몇 분의 1 값에 올라와요.', '기종 이름(예: 갤럭시 S25 울트라)을 정확히 넣어 검색하세요.', '알리에서 휴대폰 케이스 보기', _ali('phone case'), ''),
         ('수납·정리함', '서랍 칸막이, 케이블 정리함, 냉장고 정리 용기를 한 번에 맞출 수 있어요.', '음식에 닿는 용기는 재질(PP·실리콘) 표시가 있는 상품을 고르세요.', '알리에서 정리함 보기', _ali('drawer organizer'), ''),
         ('공구 비트·소형 공구', '정밀 드라이버 세트, 육각 비트처럼 쓸 일은 가끔인데 국내가는 비싼 공구가 저렴해요.', '강도가 중요한 공구는 재질(S2·CR-V) 표시를 확인하세요.', '알리에서 정밀 드라이버 보기', _ali('precision screwdriver set'), ''),
         ('캠핑 소품', '랜턴, 감성 조명, 접이식 컵처럼 가벼운 캠핑 소품이 다양해요.', '배터리가 들어 있는 제품은 배송이 더 오래 걸릴 수 있어요.', '알리에서 캠핑 소품 보기', _ali('camping lantern'), ''),
         ('자전거 용품', '라이트, 휴대폰 거치대, 안장 커버를 저렴하게 바꿀 수 있어요.', '자전거 라이트는 밝기(루멘)와 충전 방식(C타입)을 보세요.', '알리에서 자전거 용품 보기', _ali('bike light'), ''),
         ('반려동물 장난감', '고양이 낚싯대, 공 장난감처럼 금방 망가지는 장난감을 여러 개 사기 좋아요.', '작은 부품이 떨어질 수 있는지 리뷰 사진을 확인하세요.', '알리에서 반려동물 장난감 보기', _ali('cat toy'), ''),
     ],
     'sec': [
         ('중국 직구 면세는 150달러', '중국에서 보내는 물건은 물품 가격 150달러까지 관세와 부가세가 없어요. 같은 날 같은 판매자에게 산 물건은 합쳐서 볼 수 있으니 큰 주문은 날을 나눠도 소용없는 경우가 있어요.'),
         ('배송은 얼마나 걸려요?', '빠른 배송 표시가 있는 상품은 일주일 안팎, 일반 배송은 2~3주까지 걸릴 수 있어요. 급한 물건은 국내에서 사고, 미리 쟁여 둘 소모품을 알리에서 사는 게 좋아요.'),
         ('어린이 제품과 피부에 닿는 제품은 조심하세요', '해외 직구 어린이 제품에서 유해 물질이 나온 사례가 여러 번 보도됐어요. 아이 장난감, 장신구, 음식 용기처럼 입과 피부에 닿는 물건은 국내 인증 제품을 사는 편이 안전해요.'),
         ('리뷰는 사진 리뷰부터 보세요', '상품 사진과 실제 물건이 다른 경우가 있어요. 구매자가 직접 올린 사진, 판매자 평점, 판매 수를 같이 보면 실패가 줄어요.'),
     ],
     'faq': [
         ('알리익스프레스 면세 한도는 얼마예요?', '중국 등 미국 외 나라에서 보내는 물건은 물품 가격 150달러까지 면세예요.'),
         ('알리 배송은 며칠 걸려요?', '빠른 배송 상품은 일주일 안팎, 일반 배송은 2~3주까지 걸릴 수 있어요. 상품 페이지의 예상 도착일을 확인하세요.'),
         ('알리에서 사면 안 되는 물건이 있어요?', '의약품, 동식물 제품, 모조품은 통관이 막힐 수 있어요. 어린이 제품과 음식에 닿는 용기는 국내 인증 제품을 권해요.'),
         ('환불은 어떻게 받아요?', '물건이 안 오거나 설명과 다르면 주문 내역에서 분쟁(환불 요청)을 열 수 있어요. 받은 물건 사진을 꼭 남겨 두세요.'),
         ('여기 링크로 사면 더 비싸요?', '아니에요. 가격은 같아요. 내시간에가 제휴 수수료를 받을 수 있을 뿐이에요.'),
     ]},
    {'slug': '여행', 'kind': 'trv', 'crumb': '여행지 추천', 'color': '#0E7C86',
     'title': '여행지 추천 - 일본·동남아·제주 여행 저렴하게 가는 법, 항공권·숙소 예약 팁 | 내시간에',
     'desc': '항공권, 호텔, 일본·동남아·제주 여행, 투어 입장권, eSIM을 저렴하게 예약하는 방법을 모았어요. 무료 취소, 수하물, 세금 포함 총액 비교까지 한 번에.',
     'h1': '여행지 추천과 저렴하게 예약하는 법',
     'intro': '항공권과 숙소는 같은 날짜라도 어디서 언제 예약하느냐에 따라 값이 크게 달라요. 예약 전에 확인할 것과 자주 가는 여행지별로 아끼는 방법을 정리했어요. 내시간에도 곧 여행 특가를 들고 찾아올 거예요.',
     'dis': '이 페이지의 여행 예약 링크는 제휴 링크로, 예약 시 내시간에가 일정액의 수수료를 받을 수 있어요.',
     'items': [
         ('항공권', '출발일을 앞뒤 며칠 바꿔 보거나, 가는 편과 오는 편을 다른 항공사로 묶으면 더 저렴해지는 경우가 많아요.', '저비용 항공은 위탁 수하물이 빠진 가격이 많아요. 짐 값까지 더한 총액으로 비교하세요.', '항공권 가격 보기', 'https://flight.myrealtrip.com/', 'myrealtrip'),
         ('호텔·숙소', '같은 방도 예약 사이트마다 값이 달라요. 세금과 봉사료가 포함된 최종 금액으로 비교해야 해요.', '일정이 바뀔 수 있으면 무료 취소 가능한 요금을 고르세요.', '숙소 가격 보기', 'https://www.agoda.com/ko-kr/', 'agoda'),
         ('일본 여행 (오사카·후쿠오카·도쿄)', '가까워서 주말 여행으로 많이 가요. 교통 패스와 입장권을 미리 사면 현장보다 저렴한 경우가 많아요.', '교통 패스는 동선에 따라 오히려 손해일 수 있어요. 하루 이동 횟수를 먼저 세어 보세요.', '일본 여행 상품 보기', 'https://www.myrealtrip.com/', 'myrealtrip'),
         ('동남아 여행 (다낭·나트랑·방콕)', '숙소 값이 저렴해서 가족 여행지로 인기예요. 공항 픽업과 투어를 묶은 상품이 편해요.', '우기와 건기를 확인하고, 리조트는 조식 포함 여부를 보세요.', '동남아 여행 상품 보기', 'https://www.myrealtrip.com/', 'myrealtrip'),
         ('제주 여행', '항공권과 렌터카를 같이 예약하면 할인되는 상품이 많아요.', '렌터카는 보험(완전 자차) 포함 가격으로 비교하세요.', '제주 여행 상품 보기', 'https://www.myrealtrip.com/', 'myrealtrip'),
         ('렌터카', '해외·제주 렌터카는 같은 차라도 예약 사이트와 보험 조건에 따라 값이 크게 달라요. 공항에서 바로 받는 상품이 편해요.', '완전 자차 보험 포함 가격인지, 국제운전면허가 필요한 나라인지, 주행 거리 제한이 있는지 확인하세요.', '렌터카 가격 보기', 'https://www.myrealtrip.com/rentacar', 'myrealtrip'),
         ('테마파크·투어 입장권', '유니버설 스튜디오, 디즈니처럼 인기 입장권은 미리 사 두면 줄을 덜 서요.', '날짜 지정권인지, 날짜 변경이 되는지 확인하세요.', '입장권 가격 보기', 'https://www.klook.com/ko/', 'klook'),
         ('eSIM·유심', '로밍보다 훨씬 저렴하게 데이터를 쓸 수 있어요. eSIM은 공항에서 줄 설 필요도 없어요.', '내 휴대폰이 eSIM을 지원하는지 먼저 확인하세요.', '쿠팡에서 해외 eSIM 보기', 'coupang:해외 eSIM', 'coupang'),
     ],
     'sec': [
         ('예약 전에 꼭 볼 세 가지', '첫째, 세금·수수료가 포함된 최종 금액인지 봐요. 둘째, 무료 취소가 언제까지인지 봐요. 셋째, 항공권은 수하물, 숙소는 조식이 포함됐는지 봐요. 이 세 가지만 맞춰 비교해도 저렴해 보이던 상품의 함정을 피할 수 있어요.'),
         ('언제 예약해야 저렴해요?', '연휴와 방학처럼 사람이 몰리는 기간은 일찍 예약할수록 유리해요. 평일 출발은 막판 특가가 나오기도 해요. 원하는 날짜의 가격을 며칠 지켜보면 평소 가격대가 보여요.'),
         ('가족 여행은 방 크기와 인원 기준을 확인하세요', '숙소 가격은 보통 2인 기준이라 아이가 있으면 추가 요금이 붙을 수 있어요. 엑스트라 베드와 아이 나이 기준을 예약 전에 확인하세요.'),
     ],
     'faq': [
         ('항공권은 언제 사는 게 제일 저렴해요?', '정해진 요일은 없어요. 성수기는 일찍, 비수기 평일 출발은 막판 특가를 노리는 게 일반적이에요. 날짜를 앞뒤로 바꿔 가격을 비교해 보세요.'),
         ('숙소 예약 사이트마다 가격이 왜 달라요?', '사이트별 할인 쿠폰, 회원 가격, 세금 표시 방식이 달라서예요. 세금 포함 최종 금액으로 비교하세요.'),
         ('무료 취소 요금이 더 비싼데 괜찮을까요?', '일정이 확실하지 않으면 조금 비싸도 무료 취소 요금이 안전해요. 일정이 확실하면 환불 불가 요금이 저렴해요.'),
         ('eSIM과 유심 중 뭐가 나아요?', 'eSIM은 칩을 갈 필요가 없어 편하고, 유심은 eSIM을 지원하지 않는 휴대폰에서 써요. 데이터 용량과 기간이 같다면 값을 비교해 고르세요.'),
         ('여기 링크로 예약하면 더 비싸요?', '아니에요. 가격은 같아요. 내시간에가 제휴 수수료를 받을 수 있을 뿐이에요.'),
     ]},
]


NHCSS = ('<style>main:has(.nhub){max-width:1080px}'
         '.nhub .nhh{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:18px;align-items:center;border-radius:22px;padding:26px 28px 60px;color:#fff;'
         'background:linear-gradient(120deg,#2A2F6B 0%,#4A4FC0 58%,#7A6AD8 100%);margin:0 0 0}'
         '.nhub .nhh.nhph{position:relative;overflow:hidden;display:block;min-height:330px;background:#2E2F7A url(/img/scene/hero.webp) right center/cover no-repeat}'
         '.nhub .nhh.nhph:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(38,38,118,.93) 0%,rgba(50,48,148,.8) 40%,rgba(60,58,170,.18) 72%,rgba(0,0,0,0) 100%)}'
         '.nhub .nhh.nhph .nht{position:relative;z-index:1;max-width:min(520px,56%)}@media (max-width:720px){.nhub .nhh.nhph .nht{max-width:none}}'
         '.nhub .nsc{margin:6px 0 18px}.nhub .nsc h2{font-size:21px;margin:0 0 10px}'
         '.nhub .nscg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}'
         '.nhub .nscg a{position:relative;display:block;border-radius:16px;overflow:hidden;aspect-ratio:16/10;text-decoration:none;background:#E9EAF8}'
         '.nhub .nscg img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .3s}.nhub .nscg a:hover img{transform:scale(1.04)}'
         '.nhub .nscg a:after{content:"";position:absolute;inset:0;background:linear-gradient(0deg,rgba(24,24,78,.8),rgba(24,24,78,0) 62%)}'
         '.nhub .nscg b{position:absolute;left:14px;right:10px;bottom:30px;z-index:1;color:#fff;font-size:17px;font-weight:600;word-break:keep-all}'
         '.nhub .nscg span{position:absolute;left:14px;right:10px;bottom:10px;z-index:1;color:#E3E5FF;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}'
         '@media (max-width:720px){.nhub .nhh.nhph{min-height:0;padding-bottom:60px;background-position:68% center}.nhub .nhh.nhph:before{background:linear-gradient(180deg,rgba(38,38,118,.55),rgba(38,38,118,.9))}'
         '.nhub .nscg{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.nhub .nscg b{font-size:15px;bottom:26px;left:10px}.nhub .nscg span{font-size:12px;left:10px;bottom:8px}.nhub .nscg a:last-child{grid-column:span 2;aspect-ratio:16/7}}'
         '.nhub .nhb{display:inline-block;font-size:13px;background:rgba(255,255,255,.18);padding:2px 10px;border-radius:999px}'
         '.nhub .nhh h1{font-size:34px;line-height:1.25;margin:10px 0 8px;color:#fff;word-break:keep-all}.nhub .nhh p{margin:0 0 14px;color:#E6E8FF;line-height:1.6}'
         '.nhub .nhgo{display:inline-flex;align-items:center;height:36px;padding:0 14px;border-radius:9px;background:rgba(255,255,255,.92);color:#1B1F4B;font-weight:700;font-size:14px;text-decoration:none}'
         '.nhub .nhv{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.nhub .nhv span{aspect-ratio:1;background:rgba(255,255,255,.92);border-radius:14px;overflow:hidden;padding:4px}.nhub .nhv img{width:100%;height:100%;object-fit:contain;mix-blend-mode:multiply}'
         '.nhub .nhv figcaption{font-size:12px;color:#DDE0FF;margin-top:6px}'
         '.nhub .nhs{position:relative;margin:-40px 18px 16px;background:#fff;border:1px solid #D6D9EE;border-radius:16px;padding:12px 14px;box-shadow:0 10px 28px rgba(27,31,75,.12)}'
         '.nhub .nhq{display:flex;border:2px solid #C9CCF2;border-radius:12px;overflow:hidden}.nhub .nhq input{flex:1;min-width:0;border:0;height:46px;padding:0 14px;font:inherit;font-size:16px;outline:none}'
         '.nhub .nhq button{border:0;border-left:1px solid #D6D9EE;background:#EEF0FA;color:#3B3FB6;font:inherit;font-weight:700;padding:0 18px}'
         '.nhub .nhr{margin-top:6px;border:1px solid #EEF0FA;border-radius:10px;max-height:320px;overflow:auto}.nhub .nhr a{display:flex;gap:10px;justify-content:space-between;padding:9px 12px;border-top:1px solid #F5F6FC;color:#1B1F4B;text-decoration:none;font-size:14px}'
         '.nhub .nhr a:hover{background:#F5F6FC}.nhub .nhr a b{white-space:nowrap}.nhub .nhr .no{padding:10px 12px;color:#5B5F86;font-size:13px}'
         '.nhub .nhk{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px;font-size:12px}.nhub .nhk b{color:#B3261E}.nhub .nhk a{padding:4px 10px;border-radius:999px;background:#EEF0FA;color:#1B1F4B;text-decoration:none}'
         '.nhub .nhk span{margin-left:auto;color:#5B5F86}'
         '.nhub .nhp{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:0 0 16px}.nhub .nhp a{display:flex;flex-direction:column;gap:2px;padding:14px 16px;border-radius:16px;border:1px solid #D6D9EE;background:#fff;color:#1B1F4B;text-decoration:none}'
         '.nhub .nhp a span{font-size:12px;color:#5B5F86}.nhub .nhp a b{font-size:17px}.nhub .nhp a i{font-style:normal;font-size:13px;color:#3B3FB6}'
         '.nhub .nhp a.r{border-color:#F3C5C5;background:#FFF7F7}.nhub .nhp a.r b{color:#B3261E}.nhub .nhp a.k{border-color:#F2E27A;background:#FFFBE0}'
         '.nhub .nhh2{display:flex;align-items:baseline;gap:10px}.nhub .nhh2 h2{margin:0}.nhub .nhh2 a{margin-left:auto;font-size:14px;color:#3B3FB6;text-decoration:none}'
         '.nhub .nhg{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:12px}.nhub .nhc{display:flex;flex-direction:column;gap:3px;color:#1B1F4B;text-decoration:none;min-width:0}'
         '.nhub .nhc .im{position:relative;aspect-ratio:1;border:1px solid #EEF0FA;border-radius:12px;overflow:hidden;background:#fff}.nhub .nhc img{width:100%;height:100%;object-fit:contain}'
         '.nhub .nhc em{position:absolute;left:6px;top:6px;font-style:normal;background:#E3F4EA;color:#13693F;font-size:11px;font-weight:700;border-radius:6px;padding:1px 6px}'
         '.nhub .nhc .nt{font-size:12px;color:#13693F;font-weight:700}.nhub .nhc .nm{font-size:13px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}'
         '.nhub .nhtw{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:8px}.nhub .nhtw a{display:flex;flex-direction:column;align-items:center;gap:2px;padding:10px 0;border-radius:12px;background:#F5F6FC;color:#1B1F4B;text-decoration:none;font-size:13px}'
         '.nhub .nhtw i{font-style:normal;font-size:20px}'
         '.nhub .nhtr{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:0 0 16px}.nhub .nhtr div{background:#fff;border:1px solid #D6D9EE;border-radius:14px;padding:12px 14px}'
         '.nhub .nhtr b{display:block}.nhub .nhtr span{font-size:13px;color:#5B5F86}'
         '.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}'
         '@media (max-width:720px){.nhub .nhh{grid-template-columns:1fr;padding:20px 18px 54px;border-radius:0 0 18px 18px}.nhub .nhh h1{font-size:25px}'
         '.nhub .nhv{display:none}.nhub .nhs{margin:-36px 8px 14px;padding:10px}.nhub .nhk span{display:none}'
         '.nhub .nhp{grid-template-columns:1fr;gap:8px}.nhub .nhg{grid-template-columns:repeat(2,minmax(0,1fr))}'
         '.nhub .nhtw{grid-template-columns:repeat(4,minmax(0,1fr))}.nhub .nhtr{grid-template-columns:1fr}}'
         '</style>')
NHJS = """<script>(function(){var q=document.getElementById('nhq'),r=document.getElementById('nhr');if(!q)return;var D=null,t;
function load(cb){if(D)return cb();fetch('/nh-index/').then(function(x){return x.json()}).then(function(j){D=j;cb()}).catch(function(){D=[];cb()})}
function show(){var v=q.value.trim().toLowerCase();if(!v){r.hidden=true;return}load(function(){var w=v.split(/\\s+/),out=[];for(var i=0;i<D.length&&out.length<12;i++){var n=D[i][0].toLowerCase();if(w.every(function(k){return n.indexOf(k)>-1}))out.push(D[i])}
r.innerHTML=out.length?out.map(function(d){return '<a href="'+d[1]+'"><span>'+d[0].replace(/[<>&]/g,'')+'</span>'+(d[2]?'<b>'+d[2].toLocaleString()+'원</b>':'')+'</a>'}).join(''):'<div class="no">아직 이 상품은 없어요. 카테고리별 상품에서 찾아보세요.</div>';r.hidden=false})}
q.addEventListener('input',function(){clearTimeout(t);t=setTimeout(show,150)});q.form.addEventListener('submit',function(){show();var a=r.querySelector('a');if(a)location.href=a.getAttribute('href')});})();</script>"""

# ==================================================================== 상품 상세 페이지
PD_UNIT = {'생수': ('1L', 'L'), '탄산수': ('1L', 'L'), '라면': ('1개', '개'), '컵라면': ('1개', '개'), '참치캔': ('100g', 'g'),
           '우유': ('1L', 'L'), '두유': ('1개', '개'), '커피믹스': ('1개', '개'), '캡슐커피': ('1개', '개'), '물티슈': ('100매', '매'),
           '화장지': ('1m', 'm'), '키친타월': ('1매', '매'), '각티슈': ('100매', '매'), '기저귀': ('1장', '장'), '생리대': ('1개', '개')}
PDCSS = ('<style>main:has(.pd){max-width:1120px}'
         '.pd-top{display:grid;grid-template-columns:280px minmax(0,1fr) 280px;gap:20px;align-items:start}'
         '.pd-img{aspect-ratio:1;border:1px solid #EEF0FA;border-radius:14px;overflow:hidden;background:#fff}.pd-img img{width:100%;height:100%;object-fit:contain;display:block}'
         '.pd h1{font-size:22px;line-height:1.35;margin:0 0 4px;word-break:keep-all;overflow-wrap:anywhere}.pd .spec{margin:0;color:#5B5F86;font-size:13px}'
         '.pd-price{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:14px 0 6px}.pd-price b{font-size:28px;color:#3B3FB6}'
         '.pd-go{display:inline-flex;align-items:center;height:38px;padding:0 14px;border-radius:9px;border:1px solid #C9CCF2;background:#EEF0FA;color:#3B3FB6;font-weight:700;text-decoration:none;font-size:14px}'
         '.pd-badge{display:inline-block;background:#EEF0FA;color:#3B3FB6;font-weight:700;font-size:13px;padding:3px 10px;border-radius:999px;margin:0 6px 6px 0}.pd-badge.g{background:#E3F4EA;color:#13693F}.pd-badge.r{background:#FDECEC;color:#B3261E}'
         '.pd-tbl{width:100%;border-collapse:collapse;font-size:14px;margin-top:8px}.pd-tbl td,.pd-tbl th{padding:8px 4px;border-top:1px solid #EEF0FA;text-align:left}.pd-tbl td.r{text-align:right}'
         '.pd-box{background:#fff;border:1px solid #D6D9EE;border-radius:14px;padding:12px 14px;margin:0 0 12px}.pd-box b.t{display:block;font-size:15px;margin-bottom:6px}'
         '.pd-3{display:grid;grid-template-columns:repeat(3,1fr);gap:4px;font-size:12px;text-align:center;margin-top:6px}.pd-3 div{border-radius:8px;padding:5px 2px;background:#F5F6FC}.pd-3 b{display:block;font-size:13px}'
         '.pd-end{background:#FDECEC;border:1px solid #F3C5C5;color:#B3261E;border-radius:12px;padding:10px 14px;margin:0 0 12px;font-weight:700}'
         '.pd-sim{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}.pd-sim a{display:flex;flex-direction:column;gap:3px;text-decoration:none;color:#1B1F4B;min-width:0;font-size:13px}'
         '.pd-sim .im{aspect-ratio:1;border:1px solid #EEF0FA;border-radius:10px;overflow:hidden;background:#fff}.pd-sim img{width:100%;height:100%;object-fit:contain}'
         '.pd-sim .nm{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}.pd-sim .u{color:#13693F;font-size:12px}'
         '.pd-note{color:#5B5F86;font-size:12px;margin:6px 0 0}'
         '.pd-bar{display:none}'
         '@media (max-width:860px){.pd-top{grid-template-columns:1fr}.pd-img{max-width:320px;margin:0 auto}.pd h1{font-size:19px}'
         '.pd-bar{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:30;gap:8px;padding:8px 12px calc(8px + env(safe-area-inset-bottom));background:#fff;border-top:1px solid #D6D9EE}'
         '.pd-bar a{flex:1;justify-content:center}body:has(.pd-bar){padding-bottom:calc(68px + env(safe-area-inset-bottom))}body:has(.pd-bar) .kbar{display:none}}'
         '</style>')


def _pd_series(hp):
    """가격 기록 {날짜: 가격} → 정렬된 목록"""
    return sorted((k, v) for k, v in (hp or {}).items() if v)


def _pd_svg(series):
    if len(series) < 2:
        return ('<svg viewBox="0 0 300 70" width="100%" height="70" role="img" aria-label="가격 기록 시작"><line x1="0" y1="35" x2="300" y2="35" stroke="#EEF0FA"/>'
                '<circle cx="290" cy="35" r="4" fill="#3B3FB6"/><text x="180" y="25" font-size="11" fill="#5B5F86">오늘부터 기록</text></svg>')
    ps = [v for _, v in series]; lo, hi = min(ps), max(ps); rng = (hi - lo) or 1
    n = len(series)
    pts = ' '.join(f'{round(i * 300 / (n - 1), 1)},{round(60 - (v - lo) / rng * 50, 1)}' for i, (_, v) in enumerate(series))
    return (f'<svg viewBox="0 0 300 70" width="100%" height="70" role="img" aria-label="최근 {n}일 가격 흐름">'
            f'<polyline points="{pts}" fill="none" stroke="#3B3FB6" stroke-width="2"/></svg>')


try:
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'tools'))
    import preview_dark as _PR
    _PR_TPL = open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'tools', 'preview_product.tpl.html'), encoding='utf-8').read()
except Exception as _e:
    print('새 상품 틀을 못 읽어 예전 틀로:', _e); _PR = None; _PR_TPL = None


_BASES = {}


def _base_key(name):
    '''같은 상품의 다른 묶음 찾기용: 숫자·단위·괄호·쉼표 뒤 옵션을 뺀 이름'''
    t = re.sub(r'\[[^\]]*\]|\([^)]*\)', ' ', name or '')
    t = t.split(',')[0]
    t = re.sub(r'\d+(\.\d+)?\s*(ml|mL|ML|l|L|g|kg|KG|G|개입|개|입|매|롤|봉|캔|팩|병|박스|세트|p|P|EA|ea|구|장|켤레|족|m|cm|mm)?', ' ', t)
    t = re.sub(r'[x×X\*+/]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t if len(t) >= 4 else ''


_PLEN = []


def build_products(H, D, OG, CSS, JS, room_btn, when):
    page, E, url_path, write = H['page'], H['E'], H['url_path'], H['write']
    _h = _load('data/deals/live/hist.json', {})
    # 단가 이름은 품목표(catalog)의 per_label 과 똑같이 (예전 PD_UNIT 은 화장지 '1m당'처럼 계산 단위와 달랐어요)
    PD_UNIT = {c['slug']: (c['per_label'][:-1], '') for c in _load('data/deals/catalog.json', {'items': []})['items'] if c.get('per_label', '').endswith('당')}
    hist, short = _h.get('items', {}), _h.get('short', {})
    # 오늘 있는 상품 모으기 (id → 상품, 묶음 이름)
    live, groups = {}, {}
    def add(x, gname, gkey, unit_cat=None):
        if not (x.get('id') and x.get('p') and x.get('l') and x.get('n')):
            return
        if x['id'] not in live:
            live[x['id']] = dict(x, _g=gname, _gk=gkey, _uc=unit_cat)
        groups.setdefault(gkey, (gname, []))[1].append(x['id'])
    for x in (D.get('gold') or {}).get('items', []):
        add(x, '오늘의 골드박스', 'gold')
    for cid, B in ((D.get('best') or {}).get('cats') or {}).items():
        for x in B.get('items', []):
            add(x, B.get('name', '카테고리'), 'b' + cid)
    for slug, C in (D.get('cats') or {}).items():
        for x in C.get('items', []):
            add(x, slug, 'c' + slug, slug)
    # 새로 찾은 상품 (검색어별). GitHub Pages 용량 때문에 Cloudflare로 옮기기 전까지는 최근 본 것부터 POOL_PAGES개만
    _cap = int(os.environ.get('POOL_PAGES') or 1500); _n = 0
    for x in (D.get('pool') or []):
        if _n >= _cap:
            break
        if x.get('id') in live or not ('link.coupang.com' in (x.get('l') or '')):
            continue
        add(dict(x, m='쿠팡' + (' 로켓배송' if x.get('r') else '')), x.get('k') or '추천 상품', 'k' + (x.get('k') or ''))
        _n += 1
    if not live:
        return []
    root = url_path('상품')
    cat_root = url_path('카테고리')
    urls = []

    def purl(pid):
        return url_path('상품', str(pid))

    def sim_cards(pid, gkey):
        ids = [i for i in groups.get(gkey, ('', []))[1] if i != pid][:8]
        out = ''
        for i in ids:
            y = live[i]
            uc = y.get('_uc'); unit = PD_UNIT.get(uc) if uc else None
            out += (f'<a href="{E(purl(i))}"><span class="im">' + (f'<img src="{E(y["i"])}" alt="" loading="lazy" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if y.get('i') else '')
                    + f'</span><span class="nm">{E(y["n"])}</span><b>{won(y["p"])}</b>'
                    + (f'<span class="u">{unit[0]}당 {uwon(y["up"])}</span>' if unit and y.get('up') else '')
                    + spec_html(y['n'], y['p'], f'{unit[0]}당' if unit and y.get('up') else '') + '</a>')
        return out

    def one(pid, x, ended=False):
        name = x['n']; p = x['p']; series = _pd_series((hist.get(pid) or {}).get('p'))
        if not series:
            series = [(D.get('date', ''), p)]
        days = len(series); ps = [v for _, v in series]
        hi, lo = max(ps), min(ps)
        mid = sorted(ps)[len(ps) // 2]
        uc = x.get('_uc'); unit = PD_UNIT.get(uc) if uc else None
        up = x.get('up') if unit else None
        # 같은 묶음 안 단가 순위
        rank_txt = ''
        if up:
            same = sorted((live[i]['up'] for i in groups[x['_gk']][1] if live[i].get('up')))
            if same:
                rk = same.index(up) + 1 if up in same else None
                if rk:
                    rank_txt = (f'오늘 {uc} {len(same)}개 중 {unit[0]}당 가장 저렴해요' if rk == 1 else f'오늘 {uc} {len(same)}개 중 {unit[0]}당 {rk}번째로 저렴해요')
        # 판정
        if days >= 14 and p <= lo:
            badge = ('g', f'⚖ 최근 {days}일 중 가장 저렴해요')
        elif days >= 14 and p > mid * 1.05:
            badge = ('r', f'⚖ 평소({won(mid)})보다 비싸요')
        elif days >= 14:
            badge = ('', f'⚖ 평소 가격이에요 (평소 {won(mid)})')
        else:
            badge = ('', f'⚖ 판정 준비 중 · 가격 기록 {days}일째')
        link = x['l']
        g_name = x['_g']
        crumbs = [('내시간에', '/'), ('카테고리별 상품', cat_root), (name[:30], purl(pid))]
        go = f'<a class="pd-go" href="{E(link)}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 {won(p)} 보기</a>'
        top = (f'<div class="pd-top"><div><div class="pd-img">' + (f'<img src="{E(x["i"])}" alt="{E(name)}" loading="eager" decoding="async" referrerpolicy="no-referrer" onerror="this.remove()">' if x.get('i') else '')
               + '</div><p class="pd-note">사진·상품 정보: 쿠팡 파트너스 제공</p></div>'
               + f'<div><h1>{E(name)}</h1><p class="spec">{E(g_name)}' + (f' · {unit[0]}당 {uwon(up)}' if up else '') + (' · 로켓배송' if x.get('r') else '') + f' · 상품번호 {E(str(pid))}</p>'
               + spec_html(name, p, f'{unit[0]}당' if up else '').replace('class="spc"', 'class="spc pd-spc"')
               + f'<div class="pd-price"><span>최저가</span><b>{won(p)}</b>{go}</div>'
               + f'<span class="pd-badge {badge[0]}">{E(badge[1])}</span>' + (f'<span class="pd-badge g">✔ {E(rank_txt)}</span>' if rank_txt else '')
               + '<table class="pd-tbl"><tr><th>판매처</th><th>가격</th><th>배송</th><th></th></tr>'
               + f'<tr><td>{E(x.get("m") or "쿠팡")}</td><td><b>{won(p)}</b></td><td>{"무료배송(로켓)" if x.get("r") else "판매처 확인"}</td><td class="r"><a href="{E(link)}" target="_blank" rel="nofollow sponsored noopener">사러 가기</a></td></tr>'
               + '<tr><td style="color:#8A8FB8">토스쇼핑·기타</td><td style="color:#8A8FB8">—</td><td style="color:#8A8FB8">제휴 연결 후 표시</td><td></td></tr></table>'
               + f'<p class="pd-note">{E(when)} 기준 · 쿠팡 가격은 하루에도 여러 번 바뀌어요. 결제 전에 꼭 확인하세요.</p></div>'
               + f'<div><div class="pd-box"><b class="t">가격 흐름</b>{_pd_svg(series)}'
               + f'<div class="pd-3"><div style="background:#FDECEC">▲ 기록 최고<b>{won(hi)}</b></div><div>평소<b>{won(mid) if days >= 7 else "기록 중"}</b></div><div style="background:#E3F4EA">▼ 기록 최저<b>{won(lo)}</b></div></div>'
               + f'<p class="pd-note">매일 가격을 기록해요 · 지금 {days}일째</p></div>'
               + '<div class="pd-box"><b class="t">후기</b><p class="pd-note" style="margin:0 0 6px">후기는 쿠팡에서 확인해요</p>'
               + f'<a class="pd-go" href="{E(link)}" target="_blank" rel="nofollow sponsored noopener">쿠팡 후기 보기</a></div></div></div>')
        # 상품마다 다른 설명
        para = f'{E(when)} 기준 쿠팡 가격은 {won(p)}이에요.'
        if up:
            para += f' 묶음 전체를 {unit[0]} 단위로 나누면 {unit[0]}당 {uwon(up)}이에요.'
        if rank_txt:
            para += f' {E(rank_txt)}.'
        if days >= 2:
            para += f' 내시간에가 기록한 {days}일 동안 가장 쌌을 때는 {won(lo)}, 가장 비쌌을 때는 {won(hi)}이었어요.'
        else:
            para += ' 오늘부터 가격을 매일 기록해서, 기록이 쌓이면 지금 사도 되는지 알려 드려요.'
        if x.get('r'):
            para += ' 로켓배송 상품이라 보통 다음 날 도착해요.'
        faqs = [(f'{name[:40]} 지금 가격은 얼마예요?', f'{when} 기준 {won(p)}이에요.' + (f' {unit[0]}당 {uwon(up)}이에요.' if up else '')),
                (f'{name[:40]} 가장 쌌을 때는 언제예요?', (f'기록한 {days}일 중 가장 낮은 가격은 {won(lo)}이에요.' if days >= 2 else '오늘부터 기록을 시작했어요. 기록이 쌓이면 여기에 가장 쌌던 날을 보여 드려요.')),
                ('여기서 사면 더 비싸지나요?', '아니요. 같은 쿠팡 상품 페이지로 연결돼요. 이 사이트는 쿠팡 파트너스 활동으로 수수료 일부를 받지만, 사는 사람이 내는 값은 같아요.')]
        sims = sim_cards(pid, x['_gk'])
        body = ('<div class="dl pd">' + ('<div class="pd-end">이 상품은 오늘 목록에서 빠졌어요. 품절이거나 판매가 끝났을 수 있어요. 아래 비슷한 상품을 확인해 보세요.</div>' if ended else '')
                + top
                + f'<section class="card" style="margin-top:16px"><h2 style="margin:0 0 6px;font-size:18px">{E(name[:40])}, 지금 사도 될까?</h2><p style="margin:0;line-height:1.8">{para}</p></section>'
                + (f'<section class="card"><h2 style="margin:0 0 10px;font-size:18px">비슷한 상품 · {E(g_name)}</h2><div class="pd-sim">{sims}</div></section>' if sims else '')
                + room_btn('cat') + H['faq_html'](faqs)
                + f'<p class="dl-note" style="color:#4E5968">※ {E(CP_DIS)}</p>'
                + f'<div class="pd-bar"><a class="pd-go" href="{E(link)}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 {won(p)} 보기</a></div></div>')
        ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': name, 'sku': str(pid)}
        if x.get('i'):
            ld['image'] = x['i']
        if not ended:
            ld['offers'] = {'@type': 'Offer', 'price': p, 'priceCurrency': 'KRW', 'availability': 'https://schema.org/InStock', 'url': H['abs_url'](purl(pid))}
        title = f'{name[:48]} 가격 {won(p)}' + (f' · {unit[0]}당 {uwon(up)}' if up else '') + ' | 내시간에'
        desc = (f'{name[:60]} 오늘 쿠팡 가격 {won(p)}' + (f', {unit[0]}당 {uwon(up)}' if up else '') + f'. 매일 기록한 가격 흐름(최저 {won(lo)})과 비슷한 상품을 같이 보여 드려요.')
        if _PR_TPL:   # 새 다크 가격 기록 틀 (2026-12-30)
            ok_idx = (not ended) and days >= 7
            au = H['abs_url'](purl(pid))
            head = (f'<link rel="canonical" href="{E(au)}"><meta property="og:type" content="product"><meta property="og:site_name" content="내시간에">'
                    f'<meta property="og:title" content="{E(name[:60])} 가격 기록"><meta property="og:url" content="{E(au)}">' + (f'<meta property="og:image" content="{E(x["i"])}">' if x.get('i') else '')
                    + '<meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90">'
                    + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={H["ga"]}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{H["ga"]}");</script>' if H.get('ga') else '')
                    + ('<meta name="hl-index" content="1">' if ok_idx else '<meta name="robots" content="noindex,follow">'))
            gids = [i for i in groups.get(x['_gk'], ('', []))[1] if i != pid]
            cmp_ = [{'pid': i, 'n': live[i]['n'], 'p': live[i]['p'], 'up': live[i]['up'], 'i': live[i].get('i'), 'url': purl(i)} for i in gids if live[i].get('up')] if up else []
            alts = [{'n': live[i]['n'], 'p': live[i]['p'], 'i': live[i].get('i'), 'url': purl(i)} for i in gids[:8]]
            bk = _base_key(name)
            variants = [{'n': live[i]['n'], 'p': live[i]['p'], 'up': live[i].get('up') if up else None, 'i': live[i].get('i'), 'url': purl(i)} for i in _BASES.get(bk, []) if i != pid][:10] if bk else []
            ctx = {'_uc': uc, 'variants': variants, 'pid': str(pid), 'n': name, 'p': p, 'l': link, 'i': x.get('i'), 'r': x.get('r'), 'cat': g_name, 'series': [list(t) for t in series],
                   'date': D.get('date'), 'time': D.get('time', ''), 'spec': spec(name, p), 'unit': (unit[0], up) if up else None, 'rank': rank_txt,
                   'compare': cmp_, 'alts': alts, 'ended': ended, 'head': head, 'home': '/', 'abs': au,
                   'crumb_ld': {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': k + 1, 'name': a, 'item': H['abs_url'](b)} for k, (a, b) in enumerate(crumbs)]}}
            write(purl(pid), _PR.render_product(ctx, _PR_TPL))
            _PLEN.append((ctx.get('_len', 0), ok_idx and not ctx.get('_thin'), ok_idx))
            if ok_idx and not ctx.get('_thin'):
                urls.append(purl(pid))
            return
        write(purl(pid), page(title, desc, purl(pid), body, crumbs=crumbs, jsonld=[ld, H['faq_ld'](faqs)], extra_head=OG + CSS + PDCSS,
                              noindex=ended, scripts=JS))
        if not ended:
            urls.append(purl(pid))

    try:   # 상품 페이지 보강용 품목 묶음 (tools/product_plus.py)
        import product_plus as _pp
        _pp.setup(D, live.keys(), _load('data/deals/catalog.json', {'items': []})['items'] + _load('data/deals/catalog_more.json', {'items': []})['items'])
    except Exception as _e:
        print('상품 보강 준비 실패:', _e)
    _PLEN.clear()
    _BASES.clear()
    for pid, x in live.items():
        bk = _base_key(x['n'])
        if bk:
            _BASES.setdefault(bk, []).append(pid)
    for pid, x in live.items():
        one(pid, x)
    # 오늘 목록에서 빠졌지만 30일 안에 본 상품 → "목록에서 빠졌어요" 페이지 (검색 제외)
    for pid, h in hist.items():
        if pid in live or not h.get('p') or not h.get('n'):
            continue
        last_d, last_p = _pd_series(h['p'])[-1]
        gk = 'c' + h.get('c', '') if ('c' + h.get('c', '')) in groups else next(iter(groups))
        lk = short.get(pid)
        if not lk:  # 제휴 링크가 없으면 페이지를 만들지 않아요 (수수료 안 생기는 링크 금지)
            continue
        one(pid, {'id': pid, 'n': h['n'], 'p': last_p, 'l': lk, '_g': groups[gk][0], '_gk': gk, '_uc': None}, ended=True)
    # 검색량 확인된 '브랜드+품목' 키워드 페이지 (2026-12-30)
    if _PR:
        try:
            prods = []
            for pid, x in live.items():
                ser = _pd_series((hist.get(pid) or {}).get('p'))
                uc = x.get('_uc'); unit = PD_UNIT.get(uc) if uc else None
                prods.append({'pid': str(pid), 'n': x['n'], 'p': x['p'], 'l': x['l'], 'i': x.get('i'), 'r': x.get('r'), 'cat': x.get('_g') or '상품',
                              'up': x.get('up') if unit else None, 'ul': unit[0] if unit and x.get('up') else None,
                              'lo': min([v for _, v in ser] + [x['p']]), 'days': len(ser) or 1, 'url': purl(pid), 'mid': sorted(v for _, v in ser)[len(ser) // 2] if ser else None, 'dk': x.get('dk'), 'mix': x.get('mix') or sum(1 for a_, b_ in zip([v for _, v in ser], [v for _, v in ser][1:]) if a_ and abs(b_ / a_ - 1) > 0.35) >= 2})
            urls += _PR.build_reco(_os.path.dirname(_os.path.abspath(__file__)), write, H['url_path'], H['abs_url'], prods, D.get('date'), D.get('time', ''), H.get('ga', ''))
            urls += _PR.build_lists(_os.path.dirname(_os.path.abspath(__file__)), write, H['url_path'], H['abs_url'], prods, D.get('date'), D.get('time', ''), H.get('ga', ''))
            urls += _PR.build_brands(_os.path.dirname(_os.path.abspath(__file__)), write, H['url_path'], H['abs_url'], prods, D.get('date'), D.get('time', ''), H.get('ga', ''))
        except Exception as _e:
            print('브랜드 페이지 실패:', _e)
    if _PLEN:
        _ls = sorted(l for l, *_ in _PLEN)
        print(f'상품 페이지 {len(_ls)}쪽: 글자 수 가운데 {_ls[len(_ls) // 2]:,}, 3,000자 이상 {sum(1 for l in _ls if l >= 3000)}쪽, 사이트맵에 넣은 것 {sum(1 for _, ok, _o in _PLEN if ok)}쪽 (검색 공개 기준은 넘지만 3,000자가 안 돼 사이트맵에서 뺀 것 {sum(1 for _, ok, o in _PLEN if o and not ok)}쪽)')
    return urls
