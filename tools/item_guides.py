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
import guide_filter as GF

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


HEALTH_NOTE = '건강 상태에 따라 전문가와 상담하세요. 이 페이지는 가격 비교 정보예요. 병을 고치거나 막는다는 뜻이 아니고, 먹는 양·함께 먹는 약은 제품 표시와 전문가 안내를 따르세요.'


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
       '@media (max-width:720px){.gd-hero,.gd-trs,.gd-how{grid-template-columns:1fr}.gd-big{font-size:28px}}</style>')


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
    if len(items) < 3:
        return None
    best, hi = items[0], items[-1]
    vals = [val(x) for x in items]
    avg = sum(vals) / len(vals)
    midv = statistics.median(vals)
    rocket = sum(1 for x in items if x.get('r'))
    disc = [x for x in items if x.get('usual') and x['usual'] > x['p']]
    won = lambda v: f'{round(v):,}원'
    is_h = fld == '건강'

    # 가격 흐름: 품목 전체(단위 최저 또는 가운데 가격) + 상품별 기록
    ser = C.get('series') or []
    trend = ''
    if len(ser) >= 3:
        ps = [p for _, p in ser]
        trend += (f'<div class="gd-tr"><b>{E(k)} {"전체 최저 " + lab if unit else "상품 가운데 가격"}</b>{spark(ps)}<p><span>최저 {won(min(ps))}</span><span>최고 {won(max(ps))}</span><span>오늘 <i>{won(ps[-1])}</i></span></p>'
                  f'<p class="gd-vd">{ser[0][0][5:].replace("-", "/")}~{ser[-1][0][5:].replace("-", "/")} {len(ser)}일 기록</p></div>')
    for x in items[:8]:
        h = H.get(x['id'])
        if not h or len(h['p']) < 4 or trend.count('gd-tr"') >= 6:
            continue
        ds = sorted(h['p']); ps = [h['p'][d] for d in ds]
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
    secs = [('g1', '오늘 한 줄 결론'), ('g2', f'{lab} 싼 순서' if unit else '싼 순서'), ('g2c', '상품별 분석'), ('g2d', '가격대 정리'), ('g2s', '사양별 가격'), ('g2f', '평소보다 내린 상품'), ('g2r', '조건별 최저가'), ('g2e', '한 달 비용'), ('g3b', '가격이 바뀌는 이유'),
            ('g3', '가격 흐름'), ('g4', '고르는 법'), ('g4b', '보관·쓰는 법'), ('g4c', '자주 하는 실수'), ('g4d', '알아 둘 말'), ('g4e', '돈 아끼는 법'), ('g5', '상황별 추천'), ('g6', '영상'), ('g7', '자주 묻는 질문'), ('g8', '같이 보는 품목')]
    hnote = f'<p class="gd-note">※ {E(HEALTH_NOTE)}</p>' if is_h else ''
    title_h1 = (f'{E(k)} 최저가 · {unit}당 가격 비교 (오늘 {len(items)}개)' if unit else f'{E(k)} 최저가 · 오늘 싼 순서 {len(items)}개 비교')
    main = (CSS + f'<h1>{title_h1}</h1><p class="sub">{E(g["lead"])}</p>{hnote}'
            f'<section class="card" id="g1"><h2>오늘 한 줄 결론</h2><div class="gd-hero"><div><div class="gd-big">{won(val(best))}<small>{lab + " 최저" if unit else "오늘 최저가"}</small></div>'
            f'<p class="gd-txt" style="margin:8px 0">{E(best["n"])} — {best["p"]:,}원이에요. ' + (f'평균보다 {lab} {won(avg - val(best))} 싸요.' if unit else f'가운데 가격({won(midv)})보다 {won(midv - best["p"])} 싸지만, 가장 싼 상품은 기본형일 때가 많으니 사양을 확인하세요.') + '</p>'
            f'<a class="btn cp" href="{E(best["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 보기</a></div>'
            + (f'<div class="gd-kp"><div><b>{won(avg)}</b><span>{lab} 평균</span></div><div><b>{len(items)}개</b><span>비교한 상품</span></div><div><b>{rocket}개</b><span>로켓배송</span></div></div></div>' if unit else
               f'<div class="gd-kp"><div><b>{won(midv)}</b><span>가운데 가격</span></div><div><b>{len(disc)}개</b><span>평소보다 내림</span></div><div><b>{rocket}개</b><span>로켓배송</span></div></div></div>')
            + f'<p class="gd-txt" style="margin-top:10px">{E(summ)}</p></section>'
            + GF.block(items + rest[:8], unit, k, fld, f'{lab} 싼 순서' if unit else '싼 순서', extra=[('많이 찾는 조건', [(mod, r'\s*'.join(map(re.escape, mod))) for _, mod, _ in rm])] if rm else None)
            + more + mon
            + (f'<section class="card" id="g3"><h2>지금 사도 될까? 가격 흐름</h2><p class="sub">매일 기록한 가격이에요. 빨간 점이 오늘이에요.</p><div class="gd-trs">{trend}</div></section>' if trend else '')
            + f'<section class="card" id="g4"><h2>{E(k)} {"종류와 " if ("종류" in rinfo or "차이" in rinfo) else ""}고르는 법 {len(g["how"])}가지</h2><div class="gd-how">{how}</div></section>'
            + more2
            + f'<section class="card" id="g5"><h2>{(E(k) + " 추천: ") if (k + "추천") in rinfo.replace(" ", "") else ""}이럴 땐 이렇게 고르세요</h2><table class="gd-t"><tbody>{use}</tbody></table></section>'
            + (f'<section class="card" id="g6"><h2>▶ {E(k)} 영상 {len(vids)}개</h2><p class="sub">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>{pdk.video_cards(vids, k)}</section>' if vids else '')
            + f'<section class="card" id="g7"><h2>자주 묻는 질문</h2>{faq_h}</section>'
            '@@REL@@'
            + ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld))
    _txt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', '', main, flags=re.S)))
    if len(_txt) < 4000:   # 글이 4,000자보다 짧으면(상품이 너무 적으면) 아직 안 만들어요 → 왼쪽 목록에 (준비 중)
        return None
    have = set(re.findall(r'id="(g\w+)"', main))
    toc = ''.join(f'<a href="#{h}" style="--c:{pdk._COLS[i % 8]}"><i></i><span>{t}</span></a>' for i, (h, t) in enumerate(secs) if h in have or h == 'g8')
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
                + ''.join((f'<a href="/생필품/{U.quote(q)}/"' + (' class="on"' if q == k else '') + f' style="--c:{pdk._COLS[(gi + j) % 8]}"><i></i><span>{E(q)} 최저가</span></a>') if q in built else
                          f'<span class="loff"><i></i><span>{E(q)} (준비 중)</span></span>' for j, q in enumerate(ks)) + '</details>')
    mob = ''
    if cur:
        mob += ''.join(f'<a href="/생필품/{U.quote(q)}/"' + (' class="on"' if q == k else '') + f'><span>{E(q)}</span></a>' for q in cur[1] if q in built)
    mob += ''.join(f'<a href="/생필품/{U.quote(next(q for q in ks if q in built))}/"><span>{E(f2)}</span></a>'
                   for f2, ks in FIELDS if (not cur or f2 != cur[0]) and any(q in built for q in ks))
    return ('<style>.lgrp summary{cursor:pointer;list-style:none;padding:7px 10px;font-size:13px;color:#9aa0c8}.lgrp summary::-webkit-details-marker{display:none}.lgrp summary b{font-weight:500;color:#e9ebff}.lgrp summary em{font-style:normal;margin-left:4px;font-size:12px}'
            '.lgrp .loff{display:flex;align-items:center;gap:9px;padding:8px 10px;font-size:15px;line-height:1.35;color:#6f7498}.lgrp .loff i{width:8px;height:8px;border-radius:50%;background:#555a7a;flex:none}.lmob{display:none}'
            '@media (max-width:900px){#unav .lgrp{display:none}#unav .lmob{display:contents}}</style>' + out + f'<div class="lmob">{mob}</div>')


def build(ROOT, OUT, BASE):
    shell_p = os.path.join(OUT, '생필품', 'index.html')
    dp = os.path.join(ROOT, 'data', 'deals', 'live', 'deals.json')
    if not (os.path.exists(shell_p) and os.path.exists(dp)):
        return []
    D = json.load(open(dp, encoding='utf-8'))
    hp = os.path.join(ROOT, 'data', 'deals', 'live', 'hist.json')
    H = json.load(open(hp, encoding='utf-8')).get('items', {}) if os.path.exists(hp) else {}
    vp = os.path.join(ROOT, 'data', 'item_videos.json')
    V = json.load(open(vp, encoding='utf-8')) if os.path.exists(vp) else {}
    shell = open(shell_p, encoding='utf-8').read()
    today = D.get('date', '')
    import preview_dark as pdk
    C2 = D.get('cats2') or {}
    res = {}
    for k in list(G) + [q for q in X if q not in G]:
        C = D['cats'].get(k) if (k in G or X[k].get('cat')) else C2.get(k)
        if (not C or len(C.get('items') or []) < 3) and k in X:
            C = pool_cat(k, D, H, today) or C
        if not C:
            continue
        try:
            r = page(k, C, D, H, V, BASE, today)
        except Exception:
            import traceback; traceback.print_exc(); r = None
        if r:
            res[k] = r
    built = set(res)
    urls = []
    for k, (main, toc, title, desc, fld) in res.items():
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
        box = ('<section class="card" id="guides"><h2>분야별 최저가 비교</h2><p class="sub">품목마다 싼 순서·평소보다 내린 상품·가격 흐름·고르는 법을 정리했어요.</p>' + rows + '</section>')
        if 'id="guides"' not in shell:
            j = shell.find('</main>')
            open(shell_p, 'w', encoding='utf-8').write(shell[:j] + box + shell[j:])
    # 시안 페이지 (예전 주소 유지)
    try:
        if '물티슈' in res:
            main, toc, title, desc, fld = res['물티슈']
            s = shell; a, b = s.find('<main class="in">'), s.find('</main>')
            s = s[:a] + '<main class="in"><p class="sub" style="color:#FFD43B">시안 · 검색에는 안 나와요</p>' + main.replace('@@REL@@', '') + s[b:]
            s = re.sub(r'(<nav class="lnav" id="unav">).*?(</nav>)', lambda m: m.group(1) + tree_html('물티슈', built, pdk) + m.group(2), s, count=1, flags=re.S)
            s = re.sub(r'<title>.*?</title>', '<title>물티슈 최저가 (다나와식 필터 시안) | 내시간에</title>', s, count=1, flags=re.S)
            s = re.sub(r'<link rel="canonical"[^>]*>', '', s).replace('<meta name="hl-index" content="1">', '').replace('<head>', '<head><meta name="robots" content="noindex,nofollow">', 1)
            d = os.path.join(OUT, 'preview', 'guide-물티슈-v2'); os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s)
    except Exception:
        import traceback; traceback.print_exc()
    print('품목 가이드:', len(urls), '쪽', '/ 준비 중:', ', '.join(q for _, ks in FIELDS for q in ks if q not in built))
    return urls
