"""'최저가 비교' 품목 가이드 — /생필품/<품목>/ (검색 공개 페이지).
틀(상단 메뉴·왼쪽 목차·오른쪽 칸)은 /생필품/ 페이지를 그대로 쓰고 본문만 품목마다 새로 채워요.
가격·순위·그래프는 매일 쿠팡 기록(deals.json 'cats'·'cats2'·hist.json)에서, 글은 item_guides_data.G(생필품)와 item_guides_x.X(분야별 품목)에서 와요.
단위 가격이 뜻이 없는 품목(가전·디지털·패션 …)은 unit=None 으로 두고 판매가·평소 대비 할인·가격 기록·이름에서 읽은 사양으로 비교해요.
상품이 3개보다 적은 품목은 페이지를 만들지 않고 왼쪽 분야 목록에 '(준비 중)'으로만 보여요."""
import datetime
import json
import os
import re
import statistics
import urllib.parse as U
from html import escape as E

from item_guides_data import G
from item_guides_more import M, USE, WHY
from item_guides_x import X, FIELDS, FIELD_OF
from item_guides_care import CARE, FIXW
import guide_filter as GF
import ui2 as UI2
import item_guides_types as TY

try:   # 네이버 연관 검색어 (tools/item_guides_rel.py 가 만들어요. 검색량 숫자는 없어요)
    REL = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'deals', 'guide_related.json'), encoding='utf-8'))['items']
except Exception:
    REL = {}
_nz = lambda t: re.sub(r'\s+', '', t or '').lower()


def rel_match(k, items):
    """구매형 연관어 중 오늘 상품 이름에 그 말이 든 것만: [(보여 줄 말, 찾을 말, 상품들)]"""
    out = []
    for w, mod in (REL.get(k) or {}).get('buy', []):
        if len(mod) < 2:
            continue
        ps = [x for x in items if _nz(mod) in _nz(x['n'])]
        if ps:
            show = f'{mod} {k}' if _nz(w).startswith(_nz(mod)) else f'{k} {mod}'
            out.append((show, mod, ps))
        if len(out) >= 6:
            break
    return out


def type_of(k, n):
    t = TY.TYPES.get(k)
    if not t:
        return None
    if t.get('rx'):
        m = re.search(t['rx'], n.replace(',', ''))
        if m:
            v = float(m.group(1))
            for lab, rg, *_ in t['types']:
                if rg[0] <= v <= rg[1]:
                    return lab
        return '기타'
    for lab, rx, *_ in t['types']:
        if re.search(rx, n):
            return lab
    return '기타'


def brand_list(k, fld):
    if k in TY.BRANDS:
        return TY.BRANDS[k]
    return TY.BRANDS.get(fld) if fld in TY.BRAND_FIELDS else None


def brand_of(bl, n):
    best = None   # 이름 앞쪽에 나온 회사 이름을 씀 ('호환'처럼 뒤에 붙은 다른 회사 이름은 무시)
    for lab, rx in bl or []:
        m = re.search(rx, n)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), lab)
    return best[1] if best else '기타'


def jo(w, a='은', b='는'):
    c = (w or ' ')[-1]
    if '가' <= c <= '힣':
        return a if (ord(c) - 0xAC00) % 28 else b
    return a if c.isdigit() and c in '013678' else b


def _aid(t):
    return 'b-' + re.sub(r'[^0-9A-Za-z가-힣]+', '-', t).strip('-')


HEALTH_NOTE = '건강 상태에 따라 전문가와 상담하세요. 이 페이지는 가격 비교 정보예요. 병을 고치거나 막는다는 뜻이 아니고, 먹는 양·함께 먹는 약은 제품 표시와 전문가 안내를 따르세요.'


def _clean_pts(S, ref=None):
    """[[날짜, 값], …]에서 튀는 점(기준의 2배 넘거나 절반 아래) 빼기. 기준: 오늘 값(ref)이 있으면 그것, 없으면 최근 15번 가운데 값"""
    if ref:
        return [x for x in S if ref / 2 <= x[1] <= ref * 2]
    if len(S) < 3:
        return S
    ref = statistics.median([v for _, v in S[-15:]])
    K = [x for x in S if ref / 2 <= x[1] <= ref * 2]
    if len(K) < len(S) * 0.6:
        ref = S[-1][1]; K = [x for x in S if ref / 2 <= x[1] <= ref * 2]
    return K


def spark(pts, w=300, h=70):
    if len(pts) < 2:
        return ''
    lo, hi = min(pts), max(pts)
    rg = (hi - lo) or 1
    xs = [round(i * (w - 8) / (len(pts) - 1) + 4, 1) for i in range(len(pts))]
    ys = [round(h - 10 - (p - lo) / rg * (h - 20), 1) for p in pts]
    d = ' '.join(f'{x},{y}' for x, y in zip(xs, ys))
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" role="img" aria-label="가격 흐름"><polyline points="{d}" fill="none" stroke="#8a93ff" stroke-width="2.2" stroke-linejoin="round"/>'
            f'<circle cx="{xs[-1]}" cy="{ys[-1]}" r="3.8" fill="#ff5c6c"/></svg>')


CSS = ('<style>.gd-hero{display:grid;grid-template-columns:1.2fr 1fr;gap:14px;align-items:center}.gd-hero>div{min-width:0}.gd-big{font-size:34px;font-weight:700;color:var(--price,#ff5c6c);letter-spacing:-.5px}.gd-big small{font-size:15px;color:#b9bdd9;margin-left:6px;font-weight:400}'
       '.gd-kp{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.gd-kp div{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:10px;min-width:0}.gd-kp b{display:block;font-size:19px;color:#fff;font-weight:600;overflow-wrap:anywhere}.gd-kp span{font-size:12.5px;color:#9aa0c8}'
       '.gd-t{width:100%;border-collapse:collapse}.gd-t th{font-size:12.5px;color:#9aa0c8;text-align:left;font-weight:400;padding:6px}.gd-t td{border-top:1px solid rgba(255,255,255,.07);padding:8px 6px;vertical-align:middle;color:#dfe1f5;font-size:14px;overflow-wrap:anywhere}'
       '.gd-trs{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.gd-tr{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:12px;min-width:0}.gd-tr b{font-size:13.5px;font-weight:500;color:#e9ebff;display:block;margin-bottom:4px}.gd-tr p{display:flex;gap:10px;flex-wrap:wrap;margin:4px 0 0;font-size:12.5px;color:#9aa0c8}.gd-tr i{font-style:normal;color:var(--price,#ff5c6c)}.gd-vd{color:#FFD43B!important}'
       '.gd-how{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.gd-how div{background:rgba(255,255,255,.04);border-radius:12px;padding:12px;min-width:0}.gd-how b{color:#FFD43B;font-weight:600}.gd-how p{margin:6px 0 0;color:#cfd2ee;font-size:14px;line-height:1.65}'
       '.gd-txt{color:#cfd2ee;line-height:1.75;font-size:14.5px}.gd-q{border-top:1px solid rgba(255,255,255,.08);padding:10px 2px}.gd-q summary{cursor:pointer;color:#e9ebff}.gd-q p{color:#cfd2ee;line-height:1.65;margin:8px 0 0}'
       '.gd-rel{display:flex;flex-wrap:wrap;gap:8px}.gd-rel a{padding:6px 12px;border-radius:999px;background:rgba(138,147,255,.12);color:#c9ccff;text-decoration:none;font-size:13.5px}'
       '.gd-note{border:1px solid rgba(255,212,59,.35);background:rgba(255,212,59,.07);border-radius:12px;padding:10px 12px;color:#f3e7b0;font-size:13.5px;line-height:1.6;margin:10px 0}'
       '.gd-ty{border-top:1px solid rgba(255,255,255,.08);padding:12px 2px}.gd-ty h3{margin:0 0 6px;font-size:16px;font-weight:500;color:#e9ebff}.gd-ty p{margin:4px 0;color:#cfd2ee;font-size:14px;line-height:1.65}.gd-ty p b{color:#FFD43B;font-weight:500;margin-right:6px}.gd-ty ol{margin:6px 0 0;padding-left:20px;color:#cfd2ee;font-size:13.5px;line-height:1.7}'
       '@media (max-width:720px){.gd-wv{grid-template-columns:repeat(2,minmax(0,1fr))}.gd-hero,.gd-trs,.gd-how{grid-template-columns:1fr}.gd-him{max-width:260px;margin:0 auto}.gd-pic{flex-direction:column}.gd-pic img.rep{width:100%;height:auto;aspect-ratio:4/3}.gd-big{font-size:28px}}</style>')


SUBS = {}     # 품목 → 왼쪽 목록 하위 바로가기 [(이름, #앵커)]
RELC = {'fix': None, 'menu': None}   # 관련 콘텐츠 (혼자 고치기·메뉴) 목록
import unit_guard as _UG
UCATS = {}    # 품목 설정(단위·기준량) — 예전 기록을 새 단위 읽기 규칙으로 다시 계산할 때 씀
HCAT = {}     # 품목 → 날짜별 품목 가격(단위 최저 또는 가운데 값) 기록 (hist.json 'cat')
ALT = {}      # 상품 번호 → 그 상품의 다른 사진 주소들 (깨질 때 대신)
ROOT_ = ''
PH_USED = []  # 이 페이지에 쓴 위키미디어 사진 (출처 표시)


def ph(key):
    import preview_dark as pdk
    p = pdk.photo(ROOT_, key) if ROOT_ else None
    if p:
        PH_USED.append((key.split(':', 1)[1].replace(':', ' · '), p))
    return p


def build_alt(D):
    ALT.clear()
    def add(y):
        if y.get('id') and y.get('i'):
            L = ALT.setdefault(str(y['id']), [])
            if y['i'] not in L:
                L.append(y['i'])
    for C in list((D.get('cats') or {}).values()) + list((D.get('cats2') or {}).values()):
        for y in C.get('items', []):
            add(y)
    for B in ((D.get('best') or {}).get('cats') or {}).values():
        for y in B.get('items', []):
            add(y)
    for y in (D.get('gold') or {}).get('items', []) + (D.get('pool') or []):
        add(y)


# 다른 품목이 섞여 들어오는 것 막기: 상품 이름에 '더 구체적인 다른 품목 이름'이 있으면 빼요 (예: 무선청소기 ← 로봇청소기)
MIX_BAN = {'무선청소기': ['로봇', '차량용', '물걸레청소기만'], '가습기': ['필터', '가습기용', '세정제'], '노트북': ['가방', '파우치', '거치대', '스탠드', '쿨러', '키스킨'],
           '타이어': ['광택', '코팅제', '왁스', '공기압'], '로봇청소기': ['필터', '브러시', '걸레패드', '소모품', '교체용'], '스마트워치': ['스트랩', '필름', '충전기만'], '무선이어폰': ['케이스', '이어팁', '필름'],
           '모니터': ['암', '받침'], '키보드': ['키캡', '키스킨'], '정수기': ['필터'], '공기청정기': ['필터'], '제습기': ['제습제'], '커피머신': ['캡슐', '원두', '세척'], '에어프라이어': ['종이', '용기', '호일']}


def mixed(k, n, others):
    if any(w in n for w in MIX_BAN.get(k, [])):
        return True
    for o in others:
        if o != k and len(o) >= 3 and o in n and k not in o and k not in n.replace(o, ''):
            return True   # 다른 품목 이름만 있고 이 품목 이름은 그 안에만 있을 때
    return False


def info(k):
    """품목 글 묶음: (글, 보관·실수·용어, 가격 이유, 분야)"""
    if k in G:
        return G[k], M.get(k) or {}, WHY.get(k), FIELD_OF.get(k, '생활')
    x = X[k]
    return x, {kk: x[kk] for kk in ('store', 'mist', 'terms') if x.get(kk)}, x.get('why'), x['f']


def page(k, C, D, H, V, BASE, today, tree=''):
    import preview_dark as pdk
    g, mm, why, fld = info(k)
    unit = g.get('unit')
    if unit:
        items = sorted([x for x in C['items'] if x.get('up')], key=lambda x: x['up'])
        rest = [x for x in C['items'] if not x.get('up')]
        val = lambda x: x['up']
        lab = f'{unit}당'
    else:
        items = sorted([x for x in C['items'] if x.get('p')], key=lambda x: x['p'])
        rest = []
        val = lambda x: x['p']
        lab = '판매가'
    if len(items) < 3 and not (unit and len(items) >= 2 and len(items) + len(rest) >= 3):   # 1개당 가격을 숨긴 상품도 총가격으로는 보여 줘요
        return None
    PH_USED.clear()
    _fbp = ph('g:' + k)
    for x in items + rest:
        x['_alt'] = [u for u in ALT.get(str(x.get('id')), []) if u != x.get('i')][:3]
        x['_fb'] = _fbp['i'] if _fbp else ''
        try:
            import product_plus as _pp0
            x['_fu'] = f'/상품/{U.quote(str(x["id"]))}/' if str(x.get('id')) in _pp0.LIVE else x.get('l')
        except Exception:
            x['_fu'] = x.get('l')
    best, hi = items[0], items[-1]
    vals = [val(x) for x in items]
    avg = sum(vals) / len(vals)
    midv = statistics.median(vals)
    rocket = sum(1 for x in items if x.get('r'))
    disc = [x for x in items if x.get('usual') and x['usual'] > x['p']]
    won = lambda v: f'{round(v):,}원'
    is_h = fld == '건강'

    # 가격 흐름: 품목 전체(단위 최저 또는 가운데 가격) + 상품별 기록
    # 품목 기록: 단위 읽기 규칙이 바뀌기 전 기록은 새 규칙 값과 맞는 것만 + 오늘 값
    _gser = dict(_UG.align_old(HCAT.get(k), val(best)) if unit else (HCAT.get(k) or {}))
    _tv = val(best) if unit else (statistics.median([x['p'] for x in items]) if items else None)
    if _tv and C.get('d') and C['d'] not in _gser:
        _gser[C['d']] = _tv
    ser = [list(x) for x in (C.get('series') or []) if x and x[1] and (x[0] in _gser)]
    if _tv and C.get('d') and C['d'] not in [a for a, _ in ser]:   # '오늘' 점은 오늘 값으로
        ser = sorted(ser + [[C['d'], _tv]])
    ser = _clean_pts(ser, val(best) if unit else None)
    trend = ''
    if len(ser) >= 3:
        ps = [p for _, p in ser]
        trend += (f'<div class="gd-tr"><b>{E(k)} {"전체 최저 " + lab if unit else "상품 가운데 가격"}</b>{spark(ps)}<p><span>최저 {won(min(ps))}</span><span>최고 {won(max(ps))}</span><span>오늘 <i>{won(ps[-1])}</i></span></p>'
                  f'<p class="gd-vd">{ser[0][0][5:].replace("-", "/")}~{ser[-1][0][5:].replace("-", "/")} {len(ser)}일 기록</p></div>')
    for x in items[:8]:
        h = H.get(x['id'])
        if not h or len(h['p']) < 4 or trend.count('gd-tr"') >= 6:
            continue
        _pp = _clean_pts([[d, h['p'][d]] for d in sorted(h['p']) if h['p'][d] and d < today] + [[today, x['p']]], x['p'])
        if len(_pp) < 4:
            continue
        ds = [d for d, _ in _pp]; ps = [v for _, v in _pp]
        lo, mx, now = min(ps), max(ps), ps[-1]
        vd = '지금이 기록 중 가장 싸요' if now == lo else ('지금은 비싼 쪽이에요. 조금 기다려 보세요' if mx > lo and now >= mx * 0.95 else '중간 가격이에요')
        trend += (f'<div class="gd-tr"><b>{E(x["n"][:34])}</b>{spark(ps)}<p><span>최저 {lo:,}원</span><span>최고 {mx:,}원</span><span>지금 <i>{now:,}원</i></span></p><p class="gd-vd">{vd} · {len(ds)}일 기록</p></div>')

    cheap = round((avg - val(best)) / avg * 100) if avg else 0
    d8 = today[5:].replace('-', '/')
    if unit:
        summ = (f'오늘({d8}) 쿠팡에서 모은 {k} {len(items)}개를 {lab}으로 비교하면 가장 싼 건 {won(val(best))}, 가장 비싼 건 {won(val(hi))}이에요. '
                f'평균은 {won(avg)}이라, 1등 상품은 평균보다 약 {cheap}% 싸요. 비교한 상품 중 {rocket}개가 로켓배송이에요.')
    else:
        summ = (f'오늘({d8}) 쿠팡에서 모은 {k} {len(items)}개의 판매가는 {won(val(best))}부터 {won(val(hi))}까지예요. 가운데 가격은 {won(midv)}, 평균은 {won(avg)}이에요. '
                + (f'{len(disc)}개가 지난 기록의 평소 가격보다 내렸고, ' if disc else '지난 기록의 평소 가격보다 뚜렷하게 내린 상품은 아직 없고, ') + f'{rocket}개가 로켓배송이에요. 값 차이는 대부분 용량·기능·구성 차이라서 아래 사양 버튼으로 같은 조건끼리 묶어 보면 비교가 쉬워요.')

    def note(x):
        d = round((val(x) - avg) / avg * 100) if avg else 0
        t = (f'{lab} {won(val(x))}으로 평균보다 ' if unit else f'{won(x["p"])}으로 평균보다 ') + (f'{-d}% 싸요' if d < 0 else (f'{d}% 비싸요' if d > 0 else '평균과 같아요'))
        _, raw = GF.specs(x['n'], k, fld)
        if raw and not unit:
            t += ' (' + ', '.join(f'{a} {b}' for a, b in raw.items()) + ')'
        if x.get('lo') and x['lo'] < x['p']:
            t += f'. 기록 최저가는 {x["lo"]:,}원이라 지금은 그보다 {x["p"] - x["lo"]:,}원 높아요'
        elif x.get('lo') and x['lo'] == x['p'] and x.get('days', 0) >= 3:
            t += f'. {x["days"]}일 기록 중 지금이 가장 싸요'
        if x.get('usual') and x['usual'] > x['p']:
            t += f'. 평소 {x["usual"]:,}원보다 {round((1 - x["p"] / x["usual"]) * 100)}% 내렸어요'
        return t + ('. 로켓배송이에요.' if x.get('r') else '. 일반배송이에요.')
    notes = ''.join(f'<li><b>{E(x["n"][:46])}</b> — {E(note(x))}</li>' for x in items)
    q1, q3 = vals[len(vals) // 4], vals[(len(vals) * 3) // 4]
    band = (f'<tr><td style="color:#7fe08a;white-space:nowrap">싼 편</td><td>{lab} {won(q1)} 아래</td><td>{"보이면 사 두기 좋은 가격" if unit else "입문용·기본형이 많은 구간. 사양을 꼭 확인해요"}</td></tr>'
            f'<tr><td style="color:#FFD43B;white-space:nowrap">보통</td><td>{won(q1)}~{won(q3)}</td><td>{"급하면 사고, 아니면 가격 흐름을 보며 기다려요" if unit else "많이 팔리는 가격대. 평소 가격보다 내렸는지 봐요"}</td></tr>'
            f'<tr><td style="color:#ff5c6c;white-space:nowrap">비싼 편</td><td>{won(q3)} 넘게</td><td>{"브랜드·기능 때문이 아니면 다른 상품을 봐요" if unit else "기능·용량이 큰 상품이 많아요. 그 기능이 꼭 필요한지 따져요"}</td></tr>')
    more = (f'<section class="card" id="g2c"><h2>상품별 한 줄 분석</h2><ul class="gd-txt" style="padding-left:18px;margin:0">{notes}</ul></section>'
            f'<section class="card" id="g2d"><h2>{E(k)} 가격대 정리 (오늘 기준)</h2><table class="gd-t"><tbody>{band}</tbody></table>'
            f'<p class="sub" style="margin-top:8px">오늘 비교한 {len(items)}개 상품의 {lab}을 네 구간으로 나눠 아래쪽 4분의 1을 ‘싼 편’, 위쪽 4분의 1을 ‘비싼 편’으로 봤어요. 매일 가격이 바뀌면 구간도 같이 바뀌어요.</p></section>')
    # 사양별 가격 (이름에서 읽은 사양마다 상품 수·최저·평균)
    sp_rows = ''
    for gname in GF.groups(k, fld):
        by = {}
        for x in items:
            t, _ = GF.specs(x['n'], k, fld)
            if gname in t:
                by.setdefault(t[gname], []).append(val(x))
        for v, ps in by.items():
            sp_rows += f'<tr><td style="color:#FFD43B;white-space:nowrap">{E(gname)}</td><td>{E(v)}</td><td>{len(ps)}개</td><td>{won(min(ps))}</td><td>{won(sum(ps) / len(ps))}</td></tr>'
    if sp_rows:
        more += (f'<section class="card" id="g2s"><h2>{E(k)} 사양별 가격</h2><p class="gd-txt">상품 이름에 적힌 사양으로 묶어 본 오늘 가격이에요. 같은 사양끼리 비교해야 ‘싸다·비싸다’가 정확해요.</p>'
                 f'<table class="gd-t"><thead><tr><th>사양</th><th>값</th><th>상품</th><th>최저</th><th>평균</th></tr></thead><tbody>{sp_rows}</tbody></table>'
                 '<p class="sub" style="margin-top:8px">이름에 사양이 안 적힌 상품은 빠져 있어요.</p></section>')
    if disc:
        top = max(disc, key=lambda x: 1 - x['p'] / x['usual'])
        more += (f'<section class="card" id="g2f"><h2>{E(k)} 평소보다 내린 상품</h2><p class="gd-txt">지난 기록의 평소 가격(중간값)보다 오늘 값이 낮은 상품이 {len(disc)}개예요. 가장 많이 내린 건 {E(top["n"][:40])}으로, 평소 {top["usual"]:,}원에서 지금 {top["p"]:,}원이에요'
                 f'(약 {round((1 - top["p"] / top["usual"]) * 100)}% 내림). 할인 폭이 큰 날은 오래가지 않는 경우가 많아서, 필요한 상품이면 이런 날 사는 게 좋아요.</p></section>')
    rm = rel_match(k, items)
    rinfo = ' '.join((REL.get(k) or {}).get('info', []))
    if rm:
        blk = ''
        for show, mod, ps in rm:
            c = min(ps, key=val)
            blk += (f'<h3 style="margin:14px 0 4px;font-size:15.5px;color:#e9ebff;font-weight:500">{E(show)} 최저가</h3><p class="gd-txt" style="margin:0">오늘 비교한 {E(k)} {len(items)}개 중 상품 이름에 ‘{E(mod)}’ 표시가 있는 건 {len(ps)}개예요. '
                    f'가장 싼 건 <a href="{E(c["l"])}" target="_blank" rel="nofollow sponsored noopener" style="color:#c9ccff">{E(c["n"][:44])}</a>, ' + (f'{lab} {won(val(c))}(판매가 {c["p"]:,}원)' if unit else f'{c["p"]:,}원') + '이에요'
                    + (f'. 같은 조건에서 가장 비싼 건 {won(max(val(x) for x in ps))}이라 {won(max(val(x) for x in ps) - val(c))} 차이가 나요' if len(ps) > 1 else '')
                    + f'. 위 싼 순서 목록의 ‘많이 찾는 조건’ 줄에서 ‘{E(mod)}’ 버튼을 누르면 이 상품들만 모아 볼 수 있어요.</p>')
        more += f'<section class="card" id="g2r"><h2>많이 찾는 {E(k)} 조건별 최저가</h2><p class="sub">검색을 많이 하는 조건으로 오늘 상품을 다시 묶었어요. 상품 이름에 적힌 말로 찾은 거라 정확한 사양은 쿠팡 화면에서 확인하세요.</p>{blk}</section>'
    # ---- 종류별 비교 (상품 이름에서 판별, 못 하면 '기타')
    T = TY.TYPES.get(k)
    bl = brand_list(k, fld)
    tsec = bsec = ''
    if T:
        by = {}
        for x in items:
            by.setdefault(type_of(k, x['n']), []).append(x)
        cards = ''
        for lab, _rg, who, pro, con in T['types']:
            ps = sorted(by.get(lab, []), key=val)
            if ps:
                rk = ''.join(f'<li>{GF.IMG(x, size=56)}<span><a href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener" style="color:#e9ebff">{E(x["n"][:46])}</a> — <b style="color:var(--price,#ff5c6c);font-weight:500">{won(val(x))}</b></span></li>' for x in ps[:5])
                pv = [val(x) for x in ps]
                rng = (f'오늘 이 종류는 {len(ps)}개이고 {won(min(pv))}부터 {won(max(pv))}까지예요' + (f', 가운데는 {won(statistics.median(pv))}이에요.' if len(ps) > 2 else '.'))
            else:
                rk = ''; rng = f'오늘 목록에는 이름에 ‘{lab}’ 표시가 있는 {k}가 없어서 순위를 내지 못했어요. 이 종류가 필요하면 쿠팡에서 ‘{lab} {k}’로 따로 찾아보세요.'
            _tp = ph(f'gt:{k}:{lab}')
            _tpimg = (f'<div><img class="rep" src="{E(_tp["i"])}" alt="{E(lab)} {E(k)} 사진" loading="lazy"><div class="gd-cap">{E(lab)} {E(k)} 예시 사진 · 위키미디어 공용</div></div>' if _tp else '')
            cards += (f'<div class="gd-ty"><h3 id="{_aid(k + "-" + lab)}">{E(lab)} {E(k)}</h3>' + (f'<div class="gd-pic">{_tpimg}<div>' if _tpimg else '') + f'<p><b>이런 사람에게</b> {E(who)}</p><p><b>좋은 점</b> {E(pro)}</p><p><b>아쉬운 점</b> {E(con)}</p>'
                      f'<p><b>가격대</b> {E(rng)}</p>' + ('</div></div>' if _tpimg else '') + (f'<ol>{rk}</ol>' if rk else '') + '</div>')
        etc = sorted(by.get('기타', []), key=val)
        if etc:
            cards += (f'<div class="gd-ty"><h3>기타 (이름으로 종류를 알 수 없는 상품)</h3><p>오늘 {len(etc)}개예요. ' + ', '.join(f'{E(x["n"][:30])} {won(val(x))}' for x in etc[:4]) + '. 종류는 쿠팡 상세 화면에서 확인하세요.</p></div>')
        tsec = (f'<section class="card" id="g2t"><h2>{E(k)} {E(T["name"])}별 비교</h2><p class="gd-txt">{E(k)}{jo(k)} {E(T["name"])}에 따라 맞는 사람과 가격이 크게 달라요. 종류마다 장단점과 오늘 상품 순위를 따로 정리했어요. 위 목록의 ‘종류’ 버튼으로도 나눠 볼 수 있어요.</p>{cards}</section>')
    if bl:
        byb = {}
        for x in items:
            byb.setdefault(brand_of(bl, x['n']), []).append(x)
        named = sorted([(b, ps) for b, ps in byb.items() if b != '기타'], key=lambda z: (-len(z[1]), min(val(x) for x in z[1])))
        if named:
            rows = ''
            relw = _nz(' '.join(w for w, _ in (REL.get(k) or {}).get('buy', [])))
            for b, ps in named:
                c = min(ps, key=val); pv = [val(x) for x in ps]
                main_t = ''
                if T:
                    tc = {}
                    for x in ps:
                        tt = type_of(k, x['n'])
                        if tt != '기타':
                            tc[tt] = tc.get(tt, 0) + 1
                    if tc:
                        main_t = f' 오늘 상품 기준으로는 {max(tc, key=tc.get)} 제품이 가장 많아요.'
                big = len(ps) >= 8 and _nz(b) in relw
                rows += (f'<div class="gd-ty"><h3 id="{_aid(b + "-" + k)}">{E(b)} {E(k)}</h3><div style="display:flex;gap:12px;align-items:center">{GF.IMG(c, size=80)}<div><p>오늘 {len(ps)}개, ' + (f'{won(min(pv))}~{won(max(pv))}' if len(ps) > 1 else won(pv[0])) + f'이에요.{E(main_t)} 가장 싼 건 <a href="{E(c["l"])}" target="_blank" rel="nofollow sponsored noopener" style="color:#c9ccff">{E(c["n"][:44])}</a>, {won(val(c))}이에요.</p></div></div>'
                         '</div>')
            dom = [b for b, _ in named if TY.ORIGIN.get(b) == '국내']; fo = [b for b, _ in named if TY.ORIGIN.get(b) == '해외']; unk = [b for b, _ in named if not TY.ORIGIN.get(b)]
            svc = ''
            if dom:
                svc += f'<p><b>국내 브랜드({E("·".join(dom))})</b> 본사가 국내에 있어 서비스센터·부품 문의처를 찾기 쉬운 편이에요. 그래도 보증 기간과 무상 수리 조건은 제품마다 달라요.</p>'
            if fo:
                svc += f'<p><b>해외 브랜드({E("·".join(fo))})</b> 국내 정식 판매품인지, 병행수입·해외직구인지에 따라 A/S 창구와 부품 구하기가 달라져요. 상세 화면의 A/S 안내를 먼저 보세요.</p>'
            if unk:
                svc += f'<p><b>그 밖의 브랜드({E("·".join(unk))})</b> 수리를 제조사·수입사·판매자 중 누가 맡는지 상세 화면에서 확인하세요.</p>'
            rows += f'<div class="gd-ty"><h3>브랜드별 A/S·부품 확인할 점</h3>{svc}</div>'
            ne = len(byb.get('기타', []))
            bsec = (f'<section class="card" id="g2b"><h2>{E(k)} 브랜드별 비교</h2><p class="gd-txt">상품 이름에 적힌 회사 이름으로 오늘 상품을 나눴어요. 브랜드마다 상품 수·가격대·가장 싼 상품과 A/S 확인할 점을 적었어요.'
                    + (f' 이름으로 브랜드를 알 수 없는 상품 {ne}개는 ‘기타’로 묶었어요.' if ne else '') + f'</p>{rows}</section>')
    SUBS[k] = ([(f'{lab}', '#' + _aid(k + '-' + lab)) for lab, *_ in T['types'] if by.get(lab)] if T else []) + \
              ([(f'{b} {k}', '#' + _aid(b + '-' + k)) for b, _ in named][:6] if (bl and named) else [])
    # ---- 같이 많이 보는 상품 (같은 종류·브랜드·비슷한 가격대 규칙으로 골라요)
    try:
        import product_plus as _pp
        _live = _pp.LIVE
    except Exception:
        _live = set()
    _tb0 = type_of(k, best['n']) if T else None
    _pick, _seen = [], {str(best.get('id'))}
    for x in sorted(items, key=lambda x: (0 if (T and type_of(k, x['n']) == _tb0) else 1, abs(val(x) - val(best)))):
        if str(x.get('id')) in _seen:
            continue
        _seen.add(str(x.get('id'))); _pick.append(x)
        if len(_pick) >= 6:
            break
    if len(_pick) >= 3:
        def _card(x):
            href = f'/상품/{U.quote(str(x["id"]))}/' if str(x.get('id')) in _live else x['l']
            rel_ = '' if str(x.get('id')) in _live else ' target="_blank" rel="nofollow sponsored noopener"'
            why = ' · '.join(v for v in ((type_of(k, x['n']) if T else None), (brand_of(bl, x['n']) if bl else None)) if v and v != '기타')
            return (f'<a class="gd-wc" href="{E(href)}"{rel_}{UI2.fav_attrs(x.get("id"), x["n"], x["p"], x.get("i"), href)}>{GF.IMG(x)}<span class="nm">{E(x["n"][:40])}</span><b>{won(x["p"])}</b>' + (f'<small>{E(why)}</small>' if why else '') + '</a>')
        more += (f'<section class="card" id="g2w"><h2>같이 많이 보는 상품</h2><p class="sub">오늘 가장 싼 상품과 같은 종류·비슷한 가격대의 {E(k)}{jo(k, "을", "를")} 골랐어요. 누르면 가격 기록 페이지(또는 쿠팡)로 가요.</p>'
                 f'<div class="gd-wv">{"".join(_card(x) for x in _pick)}</div></section>')
    more += tsec + bsec
    # ---- 전기요금 어림 (가전)
    if k in TY.POWER_HOURS:
        hrs = TY.POWER_HOURS[k]
        ws = [(x, int(m.group(1))) for x in items for m in [re.search(r'(\d{2,4})\s*W(?![a-zA-Z])', x['n'])] if m and 5 <= int(m.group(1)) <= 3000]
        def kwh(w):
            return w / 1000 * hrs * 30
        if ws:
            lines = ''.join(f'<tr><td>{E(x["n"][:34])}</td><td>{w:,}W</td><td>{kwh(w):.1f}kWh</td><td>{round(kwh(w) * TY.ELEC["t1"]):,}~{round(kwh(w) * TY.ELEC["t2"]):,}원</td></tr>' for x, w in ws[:6])
            tb = f'<table class="gd-t"><thead><tr><th>상품</th><th>이름에 적힌 소비전력</th><th>한 달 전기</th><th>한 달 전기요금 어림</th></tr></thead><tbody>{lines}</tbody></table>'
        else:
            tb = (f'<p class="gd-txt">오늘 상품 이름에는 소비전력(W)이 적힌 게 없어서, 예를 들어 소비전력 100W 제품이라면 한 달 {kwh(100):.1f}kWh, '
                  f'약 {round(kwh(100) * TY.ELEC["t1"]):,}~{round(kwh(100) * TY.ELEC["t2"]):,}원이에요. 실제 소비전력은 제품 상세 화면이나 본체 라벨에서 확인해 같은 방법으로 계산하세요.</p>')
        more += (f'<section class="card" id="g2k"><h2>{E(k)} 전기요금 얼마나 나올까?</h2><p class="gd-txt">계산 방법: 소비전력(W) ÷ 1,000 × 하루 {hrs:g}시간 × 30일 = 한 달 전기(kWh), 여기에 kWh당 단가를 곱해요. '
                 f'하루 {hrs:g}시간 쓴다고 가정했고, 단가는 {E(TY.ELEC["src"])}를 썼어요. 집 전체 사용량이 어느 단계에 드느냐에 따라 같은 제품도 더 드는 범위로 적었어요. 기본요금·기후환경요금·연료비조정·부가세는 빠져 있어요.</p>{tb}'
                 '<p class="sub" style="margin-top:8px">제품은 늘 최대 소비전력으로 돌지 않아서 실제로는 이보다 적게 나오는 경우가 많아요. 요금 단가는 바뀔 수 있으니 한전 요금표에서 다시 확인하세요.</p></section>')
    # ---- 내 차 규격 (자동차)
    if k in ('타이어', '와이퍼', '엔진오일'):
        rows = ''
        for mk, cars in TY.CAR_TIRE:
            unk = []
            for car, val_t, src in cars:
                if k == '타이어' and val_t:
                    rows += f'<tr><td style="white-space:nowrap">{E(mk)}</td><td style="white-space:nowrap">{E(car)}</td><td>{E(val_t)}</td><td style="font-size:12.5px;color:#9aa0c8">{E(src)}</td></tr>'
                else:
                    unk.append(car)
            if unk:
                rows += (f'<tr><td style="white-space:nowrap">{E(mk)}</td><td>{E(" · ".join(unk))}</td><td colspan="2" style="color:#b9bdd9">공식 자료로 숫자를 확인하지 못했어요. 차량 설명서, 운전석 문 옆 라벨'
                         + (' 또는 ' + E(mk) + ' 누리집의 차량 정보' if TY.CAR_SRC.get(mk) else '') + '에서 확인하세요.</td></tr>')
        what = {'타이어': '출고 타이어 규격', '와이퍼': '와이퍼 길이(운전석·조수석)와 장착 방식', '엔진오일': '권장 점도·규격과 오일 양'}[k]
        head = '<th>회사</th><th>차</th><th>출고 타이어 규격</th><th>출처</th>' if k == '타이어' else '<th>회사</th><th>차</th><th colspan="2">확인하는 곳</th>'
        more += (f'<section class="card" id="g6c"><h2>내 차에 맞는 {E(k)} 규격</h2><p class="gd-txt">{E(k)}{jo(k)} 값보다 내 차에 맞는 {E(what)}이 먼저예요. 많이 타는 차를 회사별로 묶었어요. '
                 + ('숫자는 제조사 공식 제원 페이지에 적힌 출고 타이어 규격만 옮겼어요(2027년 1월 확인). 같은 차라도 연식·트림·휠 옵션마다 달라서 지금 끼워진 타이어 옆면 숫자(예: 205/55R16)와 꼭 맞춰 보세요. 공식 자료로 확인하지 못한 차는 숫자를 적지 않았어요.' if k == '타이어'
                    else '이 값은 차마다, 연식·엔진마다 달라서 여기에는 숫자를 적지 않았어요. 차량 설명서나 제조사 누리집의 차량 정보에서 확인한 뒤 같은 값의 상품을 고르세요.') + '</p>'
                 f'<div style="overflow-x:auto"><table class="gd-t"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
                 '<p class="sub" style="margin-top:8px">규격을 잘못 고르면 장착이 안 되거나 안전에 문제가 생길 수 있어요. 헷갈리면 정비소에 차량 번호로 확인을 부탁하세요.</p></section>')
    mon = ''
    _use = USE.get(k) if k in G else g.get('mon')
    if unit and _use:
        q, why_u = _use
        dv = 100 if unit == '100매' else 1
        rows = ''.join(f'<tr><td>{n}인</td><td>{q * n:g}{unit.lstrip("1") if unit[0] == "1" else ""}</td><td style="color:#7fe08a">{round(val(best) * q * n / dv):,}원</td><td>{round(avg * q * n / dv):,}원</td><td style="color:#ff5c6c">{round(val(hi) * q * n / dv):,}원</td></tr>' for n in (1, 2, 4))
        mon = (f'<section class="card" id="g2e"><h2>{E(k)} 한 달에 얼마 들까?</h2><p class="gd-txt">{E(why_u)} 한 달 쓰는 양을 어림해서, 오늘 가장 싼 상품·평균·가장 비싼 상품으로 샀을 때 한 달 비용을 계산했어요. 집마다 쓰는 양이 다르니 참고용으로 보세요.</p>'
               f'<table class="gd-t"><thead><tr><th>가구</th><th>한 달 양</th><th>가장 싸게</th><th>평균</th><th>가장 비싸게</th></tr></thead><tbody>{rows}</tbody></table>'
               f'<p class="gd-txt" style="margin-top:8px">4인 가구라면 가장 싼 상품과 가장 비싼 상품의 한 달 차이가 {round((val(hi) - val(best)) * q * 4 / dv):,}원, 1년이면 약 {round((val(hi) - val(best)) * q * 48 / dv):,}원이에요.</p></section>')
    if why:
        mon += f'<section class="card" id="g3b"><h2>{E(k)} 가격이 오르내리는 이유</h2><p class="gd-txt">{E(why)}</p><p class="gd-txt">그래서 급하지 않다면 아래 가격 흐름 그래프에서 오늘 가격(빨간 점)이 바닥 근처인지 보고 사는 게 좋아요. 가격이 기록 중 가장 낮을 때는 ‘지금이 기록 중 가장 싸요’라고 따로 표시해 줘요.</p></section>'
    if mm:
        more2 = ((f'<section class="card" id="g4b"><h2>{E(k)} {E("세척·관리하는 법" if ("세척" in rinfo or "청소" in rinfo) else (g.get("store_t") or "보관하고 쓰는 법"))}</h2>' + ''.join(f'<p class="gd-txt">{E(t)}</p>' for t in mm['store']) + '</section>' if mm.get('store') else '')
                 + (f'<section class="card" id="g4c"><h2>{E(k)} 살 때 자주 하는 실수</h2><div class="gd-how">' + ''.join(f'<div><b>{E(a)}</b><p>{E(b)}</p></div>' for a, b in mm['mist']) + '</div></section>' if mm.get('mist') else '')
                 + (f'<section class="card" id="g4d"><h2>알아 두면 좋은 말</h2><table class="gd-t"><tbody>' + ''.join(f'<tr><td style="color:#FFD43B;white-space:nowrap">{E(a)}</td><td>{E(b)}</td></tr>' for a, b in mm['terms']) + '</tbody></table></section>' if mm.get('terms') else ''))
    else:
        more2 = ''
    if g.get('save'):
        more2 += (f'<section class="card" id="g4e"><h2>{E(k)} 돈 아끼는 법</h2><ul class="gd-txt" style="padding-left:18px;margin:0">' + ''.join(f'<li>{E(t)}</li>' for t in g['save']) + '</ul>'
                  + (f'<p class="gd-txt" style="margin-top:10px"><b style="color:#FFD43B;font-weight:500">사기 전 확인할 것</b> — ' + ' · '.join(f'{i + 1}) {E(c)}' for i, c in enumerate(g.get('check') or [])) + '</p>' if g.get('check') else '') + '</section>')
    how = ''.join(f'<div><b>{i + 1}. {E(a)}</b><p>{E(b)}</p></div>' for i, (a, b) in enumerate(g['how']))
    use = ''.join(f'<tr><td style="color:#FFD43B;white-space:nowrap">{E(a)}</td><td>{E(b)}</td></tr>' for a, b in g['use'])
    faq = list(g['faq']) + [(f'이 페이지 {k} 가격은 언제 바뀌어요?', f'쿠팡 가격을 하루 여러 번 확인해 자동으로 바꿔요. 마지막 확인은 {C.get("d") or today} {C.get("t", "")} 기준이에요. 구매 전 쿠팡 화면의 가격이 최종이에요.')]
    # 오늘 가격으로 답하는 질문 (날마다 숫자가 바뀌어요)
    top3 = ', '.join(f'{x["n"][:28]}({x["p"]:,}원)' for x in items[:3])
    faq.append((f'오늘 {k} 가장 싼 건 얼마예요?', f'{d8} 기준 쿠팡에서 비교한 {k} {len(items)}개 중 ' + (f'{lab} 가장 싼 건 {best["n"][:40]}으로 {lab} {won(val(best))}, 판매가 {best["p"]:,}원이에요.' if unit else f'가장 싼 건 {best["n"][:40]}으로 {best["p"]:,}원이에요.') + f' 싼 순서로 1~3위는 {top3}예요.'))
    faq.append((f'{k} 가격은 보통 얼마예요?' if '가격' in rinfo else f'{k} 보통 얼마 정도 해요?', (f'오늘 비교한 상품의 {lab} 평균은 {won(avg)}, 가운데 값은 {won(midv)}이에요. ' if unit else f'오늘 비교한 상품의 가운데 가격은 {won(midv)}, 평균은 {won(avg)}이에요. ') + f'아래쪽 4분의 1은 {won(q1)} 아래, 위쪽 4분의 1은 {won(q3)} 넘게 팔려요. 용량·기능이 다르면 값도 달라서 같은 조건끼리 비교하세요.'))
    if disc:
        faq.append((f'{k} 지금 할인하는 상품이 있어요?', f'지난 기록의 평소 가격보다 오늘 값이 낮은 상품이 {len(disc)}개예요. ' + ', '.join(f'{x["n"][:26]} 평소 {x["usual"]:,}원 → {x["p"]:,}원' for x in sorted(disc, key=lambda x: x['p'] / x['usual'])[:3]) + '. 할인은 금방 끝날 수 있어요.'))
    else:
        faq.append((f'{k} 지금 할인하는 상품이 있어요?', f'오늘은 지난 기록의 평소 가격보다 뚜렷하게 내린 상품이 없어요. 급하지 않다면 아래 가격 흐름을 보며 며칠 기다려 보는 것도 방법이에요.'))
    faq.append((f'{k} 로켓배송 되는 상품은요?', f'오늘 비교한 {len(items)}개 중 {rocket}개가 로켓배송이에요. ' + ('싼 순서 목록에서 ‘로켓배송만’ 버튼을 누르면 로켓배송 상품만 볼 수 있어요.' if rocket else '오늘은 일반배송 상품만 잡혔어요. 배송비와 도착일을 쿠팡 화면에서 확인하세요.')))
    if is_h:
        faq.append((f'{k}, 먹으면 병이 낫나요?', '이 페이지는 가격을 비교할 뿐, 병을 고치거나 막는다고 말하지 않아요. 건강기능식품은 약이 아니에요. 건강 상태에 따라 전문가와 상담하세요.'))
    faq_h = ''.join(f'<details class="gd-q"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)
    ld = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
          {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'{k} {lab + " " if unit else ""}싼 순서', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': x['n']} for i, x in enumerate(items[:10])]}]
    vids = V.get(k) or []
    secs = [('g1', '오늘 한 줄 결론'), ('g3p', '가격 흐름 그래프'), ('g2', f'{lab} 싼 순서' if unit else '싼 순서'), ('g2c', '상품별 분석'), ('g2d', '가격대 정리'), ('g2s', '사양별 가격'), ('g2f', '평소보다 내린 상품'), ('g2r', '조건별 최저가'), ('g2w', '같이 많이 보는 상품'), ('g2t', '종류별 비교'), ('g2b', '브랜드별 비교'), ('g2k', '전기요금'), ('g6c', '내 차 규격'), ('g2e', '한 달 비용'), ('g3b', '가격이 바뀌는 이유'),
            ('g3', '가격 흐름'), ('g4', '고르는 법'), ('g4b', '보관·쓰는 법'), ('g4c', '자주 하는 실수'), ('g4d', '알아 둘 말'), ('g4e', '돈 아끼는 법'), ('g4f', '사용·관리·고장'), ('g5', '상황별 추천'), ('g6', '영상'), ('g7', '자주 묻는 질문'), ('g9', '관련 글'), ('g8', '같이 보는 품목')]
    hnote = f'<p class="gd-note">※ {E(HEALTH_NOTE)}</p>' if is_h else ''
    title_h1 = (f'{E(k)} 최저가 · {unit}당 가격 비교 (오늘 {len(items)}개)' if unit else f'{E(k)} 최저가 · 오늘 싼 순서 {len(items)}개 비교')
    main = (CSS + f'<h1>{title_h1}</h1><p class="sub">{E(g["lead"])}</p>{hnote}'
            f'<section class="card" id="g1"><h2>오늘 한 줄 결론</h2><div class="gd-hero"><div class="gd-him"><a href="{E(best["l"])}" target="_blank" rel="nofollow sponsored noopener">{GF.IMG(best)}</a></div><div><div class="gd-big">{won(val(best))}<small>{lab + " 최저" if unit else "오늘 최저가"}</small></div>'
            f'<p class="gd-txt" style="margin:8px 0">{E(best["n"])} — {best["p"]:,}원이에요. ' + (f'평균보다 {lab} {won(avg - val(best))} 싸요.' if unit else f'가운데 가격({won(midv)})보다 {won(midv - best["p"])} 싸지만, 가장 싼 상품은 기본형일 때가 많으니 사양을 확인하세요.') + '</p>'
            f'<a class="btn cp" href="{E(best["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 보기</a></div>'
            + (f'<div class="gd-kp"><div><b>{won(avg)}</b><span>{lab} 평균</span></div><div><b>{len(items)}개</b><span>비교한 상품</span></div><div><b>{rocket}개</b><span>로켓배송</span></div></div></div>' if unit else
               f'<div class="gd-kp"><div><b>{won(midv)}</b><span>가운데 가격</span></div><div><b>{len(disc)}개</b><span>평소보다 내림</span></div><div><b>{rocket}개</b><span>로켓배송</span></div></div></div>')
            + f'<p class="gd-txt" style="margin-top:10px">{E(summ)}</p></section>'
            + UI2.price_graph(sorted(_gser.items()), f'{k} 가격 흐름 ' + (f'({lab} 최저)' if unit else '(상품 가운데 가격)'), f' ({lab})' if unit else '', round(val(best)) if unit else None, show_empty=True)
            + GF.block(items + rest[:8], unit, k, fld, f'{lab} 싼 순서' if unit else '싼 순서', extra=[('많이 찾는 조건', [(mod, r'\s*'.join(map(re.escape, mod))) for _, mod, _ in rm if not (bl and brand_of(bl, mod) != '기타')])] if rm else None,
                       tagfn=(lambda x: {**({'종류': type_of(k, x['n'])} if T else {}), **({'브랜드': brand_of(bl, x['n'])} if bl else {})}) if (T or bl) else None,
                       tagg=(['종류'] if T else []) + (['브랜드'] if bl else []), drop=tuple(T.get('drop', [])) if T else ())
            + more + mon
            + (f'<section class="card" id="g3"><h2>지금 사도 될까? 가격 흐름</h2><p class="sub">매일 기록한 가격이에요. 빨간 점이 오늘이에요.</p><div class="gd-trs">{trend}</div></section>' if trend else '')
            + f'<section class="card" id="g4"><h2>{E(k)} {"종류와 " if ("종류" in rinfo or "차이" in rinfo) else ""}고르는 법 {len(g["how"])}가지</h2>'
            + (f'<div class="gd-pic" style="margin-bottom:12px"><div><img class="rep" src="{E(_fbp["i"])}" alt="{E(k)} 실물 사진" loading="lazy"><div class="gd-cap">{E(k)} 실물 사진 · 위키미디어 공용 (출처는 맨 아래)</div></div><p class="gd-txt" style="margin:0">{E(k)}{jo(k, "을", "를")} 고를 때는 아래 네 가지를 차례로 보면 실수가 줄어요. 오늘 상품 목록의 사진·이름과 함께 비교해 보세요.</p></div>' if _fbp else '')
            + f'<div class="gd-how">{how}</div></section>'
            + (f'<section class="card" id="g4f"><h2>{E(k)} 사용·관리·고장 대처</h2><div class="gd-how"><div><b>처음 쓸 때</b><p>{E(CARE[k][0])}</p></div><div><b>평소 관리</b><p>{E(CARE[k][1])}</p></div>'
               f'<div><b>고장 같을 때 먼저 볼 것</b><p>{E(CARE[k][2])}</p></div><div><b>그래도 안 되면</b><p>보증 기간 안이면 제조사 서비스센터에 먼저 문의하세요. 직접 분해하면 무상 수리를 못 받을 수 있어요.</p></div></div>@@FIX@@</section>' if k in CARE else '')
            + more2
            + f'<section class="card" id="g5"><h2>{(E(k) + " 추천: ") if (k + "추천") in rinfo.replace(" ", "") else ""}이럴 땐 이렇게 고르세요</h2><table class="gd-t"><tbody>{use}</tbody></table></section>'
            + (f'<section class="card" id="g6"><h2>▶ {E(k)} 영상 {len(vids)}개</h2><p class="sub">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>{pdk.video_cards([v[:5] for v in vids], k)}'
               + '<ul class="gd-txt" style="padding-left:18px;margin:10px 0 0">' + ''.join(f'<li><b style="font-weight:500;color:#e9ebff">{E(v[1][:60])}</b> — {E(v[5] if len(v) > 5 else v[3] + " 채널 영상이에요.")}</li>' for v in vids) + '</ul>'
               '<p class="sub" style="font-size:12.5px">영상은 각 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요. 광고·협찬 표시가 있는 영상은 넣지 않았어요.</p></section>' if vids else '')
            + f'<section class="card" id="g7"><h2>자주 묻는 질문</h2>{faq_h}</section>'
            '@@RELC@@@@REL@@'
            + ('<section class="card" id="gcr"><h2>사진 출처</h2><p class="sub">상품 사진: 쿠팡 파트너스 제공. 품목·종류 예시 사진은 위키미디어 공용의 자유 이용 사진이에요.</p>' + pdk.credits_html(list(PH_USED)) + '</section>' if PH_USED else '')
            + GF.IMGFIX + (f'<script>window.HLFB={json.dumps(_fbp["i"])}</script>' if _fbp else '')
            + ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld))
    _txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', '', main, flags=re.S)))
    if len(_txt) < 4000:   # 글이 4,000자보다 짧으면(상품이 너무 적으면) 아직 안 만들어요 → 왼쪽 목록에 (준비 중)
        return None
    have = set(re.findall(r'id="(g\w+)"', main))
    toc = ''.join(f'<a href="#{h}" style="--c:{pdk._COLS[i % 8]}"><i></i><span>{t}</span></a>' for i, (h, t) in enumerate(secs) if h in have or h in ('g8', 'g9'))
    if unit:
        title = f'{k} 최저가 {unit}당 가격 비교 · ' + (f'{rm[0][0]} | 내시간에' if rm else '오늘 싼 순서 | 내시간에')
        desc = f'{k} {len(items)}개를 {unit}당 가격으로 매일 비교해요. 오늘 최저 {won(val(best))}, 평균 {won(avg)}. 가격 흐름·고르는 법·자주 묻는 질문.'
    else:
        title = (f'{k} 최저가 · ' + '·'.join(x[0] for x in rm[:2]) + ' 오늘 싼 순서 | 내시간에') if rm else f'{k} 최저가 · 오늘 싼 순서 가격 비교 | 내시간에'
        desc = f'{k} {len(items)}개 오늘 가격 비교: 최저 {won(val(best))}, 가운데 {won(midv)}. 평소보다 내린 상품·사양별 가격·가격 흐름·고르는 법.'
    if rm:
        desc += ' ' + '·'.join(x[0] for x in rm[:2]) + ' 최저가도 따로 모았어요.'
    return main, toc, title, desc, fld


def pool_cat(k, D, H, today):
    """CI 검색 기록이 아직 없는 분야별 품목(단위 없음)은 최근 3일 안에 본 '모아둔 상품'에서 조건에 맞는 것으로 채워요."""
    x = X.get(k)
    if not x or x.get('unit'):
        return None
    cut = (datetime.date.fromisoformat(today) - datetime.timedelta(days=2)).isoformat() if today else ''
    need, ban = x.get('need') or [k], x.get('ban') or []
    minp, maxp = x.get('minp', 500), x.get('maxp')
    rows, seen = [], set()
    for p in D.get('pool') or []:
        n = (p.get('n') or '') + ' '
        if p.get('s', '') < cut or not p.get('l') or not p.get('p') or p['id'] in seen:
            continue
        if not any(w in n for w in need) or any(w in n for w in ban) or p['p'] < minp or (maxp and p['p'] > maxp):
            continue
        r = {kk: p.get(kk) for kk in ('id', 'n', 'p', 'l', 'i', 'r')}
        h = H.get(p['id'])
        if h and h.get('p'):
            ds = sorted(h['p']); ps = [h['p'][d] for d in ds]
            prev = [h['p'][d] for d in ds if d < today][-14:]
            if len(prev) >= 3 and not any(abs(b / a - 1) > .35 for a, b in zip(ps, ps[1:]) if a):
                r['usual'] = round(statistics.median(prev))
            r['lo'] = min(ps); r['days'] = len(ps)
        rows.append(r); seen.add(p['id'])
        if len(rows) >= 10:
            break
    if len(rows) < 3:
        return None
    d = max(p.get('s', '') for p in D['pool'] if p['id'] in seen)
    return {'d': d, 't': '', 'items': sorted(rows, key=lambda r: r['p']), 'series': []}


def tree_html(k, built, pdk):
    """왼쪽 '최저가 비교 분야' 목록: 15분야, 페이지가 있으면 링크, 없으면 (준비 중). 휴대폰에서는 가로 한 줄(같은 분야 품목 + 다른 분야)로 바뀌어요."""
    out, cur = '', None
    for gi, (fname, ks) in enumerate(FIELDS):
        nb = sum(1 for q in ks if q in built)
        if k in ks:
            cur = (fname, ks)
        out += (f'<details class="lgrp"{" open" if k in ks else ""}><summary><b>{fname}</b><em>{nb}개</em></summary>'
                + ''.join((f'<a href="/생필품/{U.quote(q)}/"' + (' class="on"' if q == k else '') + f' style="--c:{pdk._COLS[(gi + j) % 8]}"><i></i><span>{E(q)} 최저가</span></a>'
                           + (''.join(f'<a class="lsub" href="{E(h)}"><span>└ {E(t)}</span></a>' for t, h in SUBS.get(q, [])[:10]) if q == k else '')) if q in built else
                          f'<span class="loff"><i></i><span>{E(q)} (준비 중)</span></span>' for j, q in enumerate(ks)) + '</details>')
    mob = ''
    if cur:
        mob += ''.join(f'<a href="/생필품/{U.quote(q)}/"' + (' class="on"' if q == k else '') + f'><span>{E(q)}</span></a>' for q in cur[1] if q in built)
    mob += ''.join(f'<a href="/생필품/{U.quote(next(q for q in ks if q in built))}/"><span>{E(f2)}</span></a>'
                   for f2, ks in FIELDS if (not cur or f2 != cur[0]) and any(q in built for q in ks))
    return ('<style>.lgrp summary{cursor:pointer;list-style:none;padding:7px 10px;font-size:13px;color:#9aa0c8}.lgrp summary::-webkit-details-marker{display:none}.lgrp summary b{font-weight:500;color:#e9ebff}.lgrp summary em{font-style:normal;margin-left:4px;font-size:12px}'
            '.lgrp .loff{display:flex;align-items:center;gap:9px;padding:8px 10px;font-size:15px;line-height:1.35;color:#6f7498}.lgrp .loff i{width:8px;height:8px;border-radius:50%;background:#555a7a;flex:none}.lmob{display:none}#unav a.lsub{padding:4px 10px 4px 30px;font-size:13px;color:#9aa0c8}'
            '@media (max-width:900px){#unav .lgrp{display:none}#unav .lmob{display:contents}}</style>' + out + f'<div class="lmob">{mob}</div>')


def build(ROOT, OUT, BASE):
    shell_p = os.path.join(OUT, '생필품', 'index.html')
    dp = os.path.join(ROOT, 'data', 'deals', 'live', 'deals.json')
    if not (os.path.exists(shell_p) and os.path.exists(dp)):
        return []
    D = json.load(open(dp, encoding='utf-8'))
    hp = os.path.join(ROOT, 'data', 'deals', 'live', 'hist.json')
    _HA0 = json.load(open(hp, encoding='utf-8')) if os.path.exists(hp) else {}
    H = _HA0.get('items', {})
    HCAT.clear(); HCAT.update(_HA0.get('cat') or {})
    UCATS.clear(); UCATS.update(_UG.load_cats(ROOT))
    vp = os.path.join(ROOT, 'data', 'item_videos.json')
    V = json.load(open(vp, encoding='utf-8')) if os.path.exists(vp) else {}
    shell = open(shell_p, encoding='utf-8').read()
    today = D.get('date', '')
    import preview_dark as pdk
    C2 = D.get('cats2') or {}
    global ROOT_
    ROOT_ = ROOT
    build_alt(D)
    _names = list(G) + [q for q in X if q not in G]
    res = {}
    mixlog = {}
    for k in list(G) + [q for q in X if q not in G]:
        C = D['cats'].get(k) if (k in G or X[k].get('cat')) else C2.get(k)
        if (not C or len(C.get('items') or []) < 3) and k in X:
            C = pool_cat(k, D, H, today) or C
        if not C:
            continue
        drop = [y['n'] for y in C.get('items', []) if mixed(k, y.get('n') or '', _names)]
        if drop:
            mixlog[k] = drop
            C = dict(C, items=[y for y in C.get('items', []) if not mixed(k, y.get('n') or '', _names)])
        try:
            r = page(k, C, D, H, V, BASE, today)
        except Exception:
            import traceback; traceback.print_exc(); r = None
        if r:
            res[k] = r
    built = set(res)
    urls = []
    # 관련 글: 혼자 고치기·메뉴 페이지 (이미 만든 페이지만)
    fixes = []
    fd = os.path.join(OUT, '고치기')
    if os.path.isdir(fd):
        for dn in sorted(os.listdir(fd)):
            fp = os.path.join(fd, dn, 'index.html')
            if os.path.exists(fp):
                m_ = re.search(r'<title>([^<|]*)', open(fp, encoding='utf-8').read(30000))
                fixes.append((dn, (m_.group(1).strip() if m_ else dn.replace('-', ' '))))
    try:
        MN = json.load(open(os.path.join(ROOT, 'data', 'menus', 'menus.json'), encoding='utf-8'))['menus']
    except Exception:
        MN = []
    def relc(k):
        words = [k] + FIXW.get(k, [])
        fx = [(dn, t) for dn, t in fixes if any(w in dn or w in t for w in words)][:6]
        mn = [m for m in MN if os.path.exists(os.path.join(OUT, '메뉴추천', m['id'], 'index.html')) and any(k in (i.get('n', '') + i.get('k', '')) for i in m.get('ing', []))][:6]
        rc = os.path.exists(os.path.join(OUT, '추천', k, 'index.html'))
        if not (fx or mn or rc):
            return ''
        h = f'<section class="card" id="g9"><h2>{E(k)} 관련 글 모음</h2>'
        if fx:
            h += '<h3 class="lt" style="margin:6px 0;color:#FFD43B;font-size:14px;font-weight:500">혼자 고치기</h3><div class="gd-lk">' + ''.join(f'<a href="/고치기/{U.quote(dn)}/">{E(t[:34])}</a>' for dn, t in fx) + '</div>'
        if mn:
            h += f'<h3 class="lt" style="margin:12px 0 6px;color:#FFD43B;font-size:14px;font-weight:500">{E(k)}{jo(k, "으로", "로")} 만드는 메뉴</h3><div class="gd-lk">' + ''.join(f'<a href="/메뉴추천/{U.quote(m["id"])}/">{E(m["n"])}</a>' for m in mn) + '</div>'
        if rc:
            h += f'<h3 class="lt" style="margin:12px 0 6px;color:#FFD43B;font-size:14px;font-weight:500">쇼핑 가이드</h3><div class="gd-lk"><a href="/추천/{U.quote(k)}/">{E(k)} 추천 상품 모음</a></div>'
        return h + '</section>'
    for k, (main, toc, title, desc, fld) in res.items():
        _fx = [(dn, t) for dn, t in fixes if any(w in dn or w in t for w in [k] + FIXW.get(k, []))][:3]
        main = main.replace('@@FIX@@', ('<p class="gd-txt" style="margin-top:10px">관련 혼자 고치기: ' + ' · '.join(f'<a href="/고치기/{U.quote(dn)}/" style="color:#c9ccff">{E(t[:30])}</a>' for dn, t in _fx) + '</p>') if _fx else '')
        main = main.replace('@@RELC@@', relc(k))
        same = [q for q in dict(FIELDS)[fld] if q in built and q != k] if fld in dict(FIELDS) else []
        other = [q for f2, ks in FIELDS if f2 != fld for q in ks[:1] if q in built]
        rel = ''.join(f'<a href="/생필품/{U.quote(o)}/">{E(o)} 최저가</a>' for o in (same[:8] + other[:6]))
        main = main.replace('@@REL@@', f'<section class="card" id="g8"><h2>같이 많이 보는 품목</h2><div class="gd-rel">{rel}</div></section>')
        tree = tree_html(k, built, pdk) + '<details class="lgrp"><summary><b>이 페이지 목차</b></summary>' + toc + '</details>'
        s = shell
        a, b = s.find('<main class="in">'), s.find('</main>')
        s = s[:a] + '<main class="in">' + main + s[b:]
        s = re.sub(r'<div class="lt">이 페이지</div>', '<div class="lt">최저가 비교 분야</div>', s, count=1)
        s = re.sub(r'(<nav class="lnav" id="unav">).*?(</nav>)', lambda m: m.group(1) + tree + m.group(2), s, count=1, flags=re.S)
        path = f'/생필품/{k}/'
        url = BASE + U.quote(path)
        s = re.sub(r'<title>.*?</title>', f'<title>{E(title)}</title>', s, count=1, flags=re.S)
        s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{E(desc)}">', s, count=1)
        s = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', s, count=1)
        s = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', s, count=1)
        s = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{E(title)}">', s, count=1)
        s = s.replace('</body>', '<style>' + pdk.VIDEO_CSS + '</style>' + pdk.VIDEO_JS + '</body>', 1) if V.get(k) else s
        d = os.path.join(OUT, '생필품', k)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s)
        urls.append(path)
    # /생필품/ 허브에 분야별 품목 가이드 링크 칸
    if urls:
        chip = 'padding:6px 12px;border-radius:999px;background:rgba(138,147,255,.12);color:#c9ccff;text-decoration:none;font-size:13.5px'
        rows = ''
        for fname, ks in FIELDS:
            hv = [q for q in ks if q in built]
            if hv:
                rows += (f'<h3 class="lt" style="margin:12px 0 6px;color:#FFD43B;font-size:14px;font-weight:500">{E(fname)}</h3><div class="gd-rel" style="display:flex;flex-wrap:wrap;gap:8px">'
                         + ''.join(f'<a href="{U.quote(f"/생필품/{q}/")}" style="{chip}">{E(q)} 최저가</a>' for q in hv) + '</div>')
        box = ('<section class="card" id="guides"><h2>분야별 최저가 비교</h2><p class="sub">품목마다 싼 순서·평소보다 내린 상품·가격 흐름·고르는 법을 정리했어요. 오늘 할인만 모아 보려면 <a href="/쿠폰/" style="color:#c9ccff">오늘 쿠폰·할인 모음</a>을 보세요.</p>' + rows + '</section>')
        if 'id="guides"' not in shell:
            j = shell.find('</main>')
            open(shell_p, 'w', encoding='utf-8').write(shell[:j] + box + shell[j:])
    # 시안 페이지 (예전 주소 유지)
    try:
        if '물티슈' in res:
            main, toc, title, desc, fld = res['물티슈']
            s = shell; a, b = s.find('<main class="in">'), s.find('</main>')
            s = s[:a] + '<main class="in"><p class="sub" style="color:#FFD43B">시안 · 검색에는 안 나와요</p>' + main.replace('@@REL@@', '').replace('@@RELC@@', '').replace('@@FIX@@', '') + s[b:]
            s = re.sub(r'(<nav class="lnav" id="unav">).*?(</nav>)', lambda m: m.group(1) + tree_html('물티슈', built, pdk) + m.group(2), s, count=1, flags=re.S)
            s = re.sub(r'<title>.*?</title>', '<title>물티슈 최저가 (다나와식 필터 시안) | 내시간에</title>', s, count=1, flags=re.S)
            s = re.sub(r'<link rel="canonical"[^>]*>', '', s).replace('<meta name="hl-index" content="1">', '').replace('<head>', '<head><meta name="robots" content="noindex,nofollow">', 1)
            d = os.path.join(OUT, 'preview', 'guide-물티슈-v2'); os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s)
    except Exception:
        import traceback; traceback.print_exc()
    # /상품/ 페이지의 '품목 최저가 비교' 링크: 아직 준비 중인 가이드면 /생필품/ 으로 (없는 주소로 보내지 않게)
    pd = os.path.join(OUT, '상품'); fixed = 0
    if os.path.isdir(pd):
        rx = re.compile(r'<a class="go" data-guide="([^"]+)" href="[^"]*"([^>]*)>([^<]*)</a>')
        for dn in os.listdir(pd):
            fp = os.path.join(pd, dn, 'index.html')
            if not os.path.exists(fp):
                continue
            t = open(fp, encoding='utf-8').read()
            if 'data-guide="' not in t:
                continue
            t2 = rx.sub(lambda m: m.group(0) if m.group(1) in built else f'<a class="go" data-guide="{m.group(1)}" href="/생필품/"{m.group(2)}>품목별 최저가 비교 보러 가기 →</a>', t)
            if t2 != t:
                open(fp, 'w', encoding='utf-8').write(t2); fixed += 1
    print('상품 페이지 가이드 링크를 /생필품/ 으로 돌린 것:', fixed)
    try:   # '오늘 쿠폰·할인' 페이지 (/쿠폰/)
        import coupon_page as _cp
        _HA = json.load(open(hp, encoding='utf-8')) if os.path.exists(hp) else {}
        urls += _cp.build(ROOT, OUT, BASE, shell, D, _HA)
    except Exception:
        import traceback; traceback.print_exc()
    try:   # 2단계 화면: 찜·최근 본·검색 자동완성 (모든 페이지)
        UI2.finish(OUT)
    except Exception:
        import traceback; traceback.print_exc()
    print('다른 품목이 섞여 빼낸 상품:', sum(len(v) for v in mixlog.values()), {k: len(v) for k, v in mixlog.items()})
    print('품목 가이드:', len(urls), '쪽', '/ 준비 중:', ', '.join(q for _, ks in FIELDS for q in ks if q not in built))
    return urls
