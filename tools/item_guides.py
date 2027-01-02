"""'최저가 비교' 품목 가이드 — /생필품/<품목>/ (검색 공개 페이지).
틀(상단 메뉴·왼쪽 목차·오른쪽 칸)은 /생필품/ 페이지를 그대로 쓰고 본문만 품목마다 새로 채워요.
가격·순위·그래프는 매일 쿠팡 기록(deals.json·hist.json)에서, 글은 item_guides_data.G 에서 와요."""
import json
import os
import re
import urllib.parse as U
from html import escape as E

from item_guides_data import G
from item_guides_more import M, USE, WHY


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


CSS = ('<style>.gd-hero{display:grid;grid-template-columns:1.2fr 1fr;gap:14px;align-items:center}.gd-big{font-size:34px;font-weight:700;color:var(--price,#ff5c6c);letter-spacing:-.5px}.gd-big small{font-size:15px;color:#b9bdd9;margin-left:6px;font-weight:400}'
       '.gd-kp{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.gd-kp div{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:10px}.gd-kp b{display:block;font-size:19px;color:#fff;font-weight:600}.gd-kp span{font-size:12.5px;color:#9aa0c8}'
       '.gd-t{width:100%;border-collapse:collapse}.gd-t th{font-size:12.5px;color:#9aa0c8;text-align:left;font-weight:400;padding:6px}.gd-t td{border-top:1px solid rgba(255,255,255,.07);padding:8px 6px;vertical-align:middle;color:#dfe1f5;font-size:14px}'
       '.gd-rk{width:26px;color:#FFD43B;font-weight:600}.gd-it{display:flex;gap:10px;align-items:center;text-decoration:none;color:#e9ebff}.gd-it img{width:56px;height:56px;border-radius:10px;object-fit:cover;background:#fff;flex:none}.gd-it b{display:block;font-size:14px;font-weight:500;line-height:1.35;color:#e9ebff}.gd-it em{display:block;font-style:normal;font-size:12px;color:#9aa0c8;margin-top:2px}'
       '.gd-dn{display:inline-block;margin-top:3px;font-size:11.5px;color:#7fe08a}.gd-up b{color:var(--price,#ff5c6c);font-size:16px;white-space:nowrap}.gd-up small{display:block;font-size:11px;color:#9aa0c8}.gd-p{white-space:nowrap;color:#cfd2ee;font-size:13.5px}'
       '.gd-trs{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.gd-tr{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:12px}.gd-tr b{font-size:13.5px;font-weight:500;color:#e9ebff;display:block;margin-bottom:4px}.gd-tr p{display:flex;gap:10px;flex-wrap:wrap;margin:4px 0 0;font-size:12.5px;color:#9aa0c8}.gd-tr i{font-style:normal;color:var(--price,#ff5c6c)}.gd-vd{color:#FFD43B!important}'
       '.gd-how{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.gd-how div{background:rgba(255,255,255,.04);border-radius:12px;padding:12px}.gd-how b{color:#FFD43B;font-weight:600}.gd-how p{margin:6px 0 0;color:#cfd2ee;font-size:14px;line-height:1.65}'
       '.gd-txt{color:#cfd2ee;line-height:1.75;font-size:14.5px}.gd-q{border-top:1px solid rgba(255,255,255,.08);padding:10px 2px}.gd-q summary{cursor:pointer;color:#e9ebff}.gd-q p{color:#cfd2ee;line-height:1.65;margin:8px 0 0}'
       '.gd-rel{display:flex;flex-wrap:wrap;gap:8px}.gd-rel a{padding:6px 12px;border-radius:999px;background:rgba(138,147,255,.12);color:#c9ccff;text-decoration:none;font-size:13.5px}'
       '@media (max-width:720px){.gd-hero,.gd-trs,.gd-how{grid-template-columns:1fr}.gd-big{font-size:28px}.gd-p{display:none}.gd-t th:last-child{display:none}.gd-it img{width:48px;height:48px}}</style>')


def page(k, C, D, H, V, BASE, today):
    import preview_dark as pdk
    g = G[k]
    unit = g['unit']
    items = [x for x in C['items'] if x.get('up')]
    items.sort(key=lambda x: x['up'])
    if len(items) < 3:
        return None
    best = items[0]
    avg = sum(x['up'] for x in items) / len(items)
    hi = items[-1]
    rocket = sum(1 for x in items if x.get('r'))
    rest = [x for x in C['items'] if not x.get('up')]

    def row(i, x):
        drop = f'<span class="gd-dn">평소보다 {x["usual"] - x["p"]:,}원↓</span>' if x.get('usual') and x['usual'] > x['p'] else ''
        lo = f' · 기록 최저 {x["lo"]:,}원' if x.get('lo') and x['lo'] < x['p'] else ''
        return (f'<tr><td class="gd-rk">{i}</td><td><a class="gd-it" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener"><img src="{E(x["i"])}" alt="{E(x["n"][:40])}" loading="lazy" referrerpolicy="no-referrer">'
                f'<span><b>{E(x["n"])}</b><em>{"로켓배송" if x.get("r") else "일반배송"}{lo}</em>{drop}</span></a></td>'
                f'<td class="gd-up"><b>{round(x["up"]):,}원</b><small>{unit}당</small></td><td class="gd-p">{x["p"]:,}원</td></tr>')
    table = ''.join(row(i + 1, x) for i, x in enumerate(items))
    rtab = ''.join(f'<tr><td class="gd-rk">·</td><td><a class="gd-it" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener"><img src="{E(x["i"])}" alt="" loading="lazy" referrerpolicy="no-referrer"><span><b>{E(x["n"])}</b><em>용량은 쿠팡에서 확인</em></span></a></td>'
                   f'<td class="gd-up"><b>{x["p"]:,}원</b><small>판매가</small></td><td></td></tr>' for x in rest[:8])

    # 가격 흐름: 품목 전체 최저 단가(series) + 상품별 기록
    ser = C.get('series') or []
    trend = ''
    if len(ser) >= 3:
        ps = [p for _, p in ser]
        trend += (f'<div class="gd-tr"><b>{E(k)} 전체 최저 {unit}당 가격</b>{spark(ps)}<p><span>최저 {round(min(ps)):,}원</span><span>최고 {round(max(ps)):,}원</span><span>오늘 <i>{round(ps[-1]):,}원</i></span></p>'
                  f'<p class="gd-vd">{ser[0][0][5:].replace("-", "/")}~{ser[-1][0][5:].replace("-", "/")} {len(ser)}일 기록</p></div>')
    for x in items[:6]:
        h = H.get(x['id'])
        if not h or len(h['p']) < 4 or len(trend) > 2400:
            continue
        ds = sorted(h['p']); ps = [h['p'][d] for d in ds]
        lo, mx, now = min(ps), max(ps), ps[-1]
        vd = '지금이 기록 중 가장 싸요' if now == lo else ('지금은 비싼 쪽이에요. 조금 기다려 보세요' if mx > lo and now >= mx * 0.95 else '중간 가격이에요')
        trend += (f'<div class="gd-tr"><b>{E(x["n"][:34])}</b>{spark(ps)}<p><span>최저 {lo:,}원</span><span>최고 {mx:,}원</span><span>지금 <i>{now:,}원</i></span></p><p class="gd-vd">{vd} · {len(ds)}일 기록</p></div>')

    cheap = round((avg - best['up']) / avg * 100) if avg else 0
    summ = (f'오늘({today[5:].replace("-", "/")}) 쿠팡에서 모은 {k} {len(items)}개를 {unit}당으로 비교하면 가장 싼 건 {round(best["up"]):,}원, 가장 비싼 건 {round(hi["up"]):,}원이에요. '
            f'평균은 {round(avg):,}원이라, 1등 상품은 평균보다 약 {cheap}% 싸요. 비교한 상품 중 {rocket}개가 로켓배송이에요.')
    use = ''.join(f'<tr><td style="color:#FFD43B;white-space:nowrap">{E(a)}</td><td>{E(b)}</td></tr>' for a, b in g['use'])
    mm = M.get(k, {})
    def note(x):
        d = round((x['up'] - avg) / avg * 100) if avg else 0
        t = f'{unit}당 {round(x["up"]):,}원으로 평균보다 ' + (f'{-d}% 싸요' if d < 0 else (f'{d}% 비싸요' if d > 0 else '평균과 같아요'))
        if x.get('lo') and x['lo'] < x['p']:
            t += f'. 기록 최저가는 {x["lo"]:,}원이라 지금은 그보다 {x["p"] - x["lo"]:,}원 높아요'
        elif x.get('lo') and x['lo'] == x['p'] and x.get('days', 0) >= 3:
            t += f'. {x["days"]}일 기록 중 지금이 가장 싸요'
        if x.get('usual') and x['usual'] > x['p']:
            t += f'. 평소 {x["usual"]:,}원보다 내렸어요'
        return t + ('. 로켓배송이에요.' if x.get('r') else '. 일반배송이에요.')
    notes = ''.join(f'<li><b>{E(x["n"][:46])}</b> — {E(note(x))}</li>' for x in items)
    q1, q3 = items[len(items) // 4]['up'], items[(len(items) * 3) // 4]['up']
    band = (f'<tr><td style="color:#7fe08a;white-space:nowrap">싼 편</td><td>{unit}당 {round(q1):,}원 아래</td><td>보이면 사 두기 좋은 가격</td></tr>'
            f'<tr><td style="color:#FFD43B;white-space:nowrap">보통</td><td>{round(q1):,}~{round(q3):,}원</td><td>급하면 사고, 아니면 가격 흐름을 보며 기다려요</td></tr>'
            f'<tr><td style="color:#ff5c6c;white-space:nowrap">비싼 편</td><td>{round(q3):,}원 넘게</td><td>브랜드·기능 때문이 아니면 다른 상품을 봐요</td></tr>')
    more = (f'<section class="card" id="g2c"><h2>상품별 한 줄 분석</h2><ul class="gd-txt" style="padding-left:18px;margin:0">{notes}</ul></section>'
            f'<section class="card" id="g2d"><h2>{E(k)} 가격대 정리 (오늘 기준)</h2><table class="gd-t"><tbody>{band}</tbody></table>'
            f'<p class="sub" style="margin-top:8px">오늘 비교한 {len(items)}개 상품의 {unit}당 가격을 네 구간으로 나눠 아래쪽 4분의 1을 ‘싼 편’, 위쪽 4분의 1을 ‘비싼 편’으로 봤어요. 매일 가격이 바뀌면 구간도 같이 바뀌어요.</p></section>')
    mon = ''
    if k in USE:
        q, why_u = USE[k]
        rows = ''.join(f'<tr><td>{n}인</td><td>{q * n:g}{unit.lstrip("1") if unit[0] == "1" else ""}</td><td style="color:#7fe08a">{round(best["up"] * q * n / (100 if unit == "100매" else 1)):,}원</td><td>{round(avg * q * n / (100 if unit == "100매" else 1)):,}원</td><td style="color:#ff5c6c">{round(hi["up"] * q * n / (100 if unit == "100매" else 1)):,}원</td></tr>' for n in (1, 2, 4))
        mon = (f'<section class="card" id="g2e"><h2>{E(k)} 한 달에 얼마 들까?</h2><p class="gd-txt">{E(why_u)} 한 달 쓰는 양을 어림해서, 오늘 가장 싼 상품·평균·가장 비싼 상품으로 샀을 때 한 달 비용을 계산했어요. 집마다 쓰는 양이 다르니 참고용으로 보세요.</p>'
               f'<table class="gd-t"><thead><tr><th>가구</th><th>한 달 양</th><th>가장 싸게</th><th>평균</th><th>가장 비싸게</th></tr></thead><tbody>{rows}</tbody></table>'
               f'<p class="gd-txt" style="margin-top:8px">4인 가구라면 가장 싼 상품과 가장 비싼 상품의 한 달 차이가 {round((hi["up"] - best["up"]) * q * 4 / (100 if unit == "100매" else 1)):,}원, 1년이면 약 {round((hi["up"] - best["up"]) * q * 48 / (100 if unit == "100매" else 1)):,}원이에요.</p></section>')
    if k in WHY:
        mon += f'<section class="card" id="g3b"><h2>{E(k)} 가격이 오르내리는 이유</h2><p class="gd-txt">{E(WHY[k])}</p><p class="gd-txt">그래서 급하지 않다면 아래 가격 흐름 그래프에서 오늘 가격(빨간 점)이 바닥 근처인지 보고 사는 게 좋아요. 가격이 기록 중 가장 낮을 때는 ‘지금이 기록 중 가장 싸요’라고 따로 표시해 줘요.</p></section>'
    if mm:
        more2 = (f'<section class="card" id="g4b"><h2>{E(k)} 보관하고 쓰는 법</h2>' + ''.join(f'<p class="gd-txt">{E(t)}</p>' for t in mm['store']) + '</section>'
                 f'<section class="card" id="g4c"><h2>{E(k)} 살 때 자주 하는 실수</h2><div class="gd-how">' + ''.join(f'<div><b>{E(a)}</b><p>{E(b)}</p></div>' for a, b in mm['mist']) + '</div></section>'
                 f'<section class="card" id="g4d"><h2>알아 두면 좋은 말</h2><table class="gd-t"><tbody>' + ''.join(f'<tr><td style="color:#FFD43B;white-space:nowrap">{E(a)}</td><td>{E(b)}</td></tr>' for a, b in mm['terms']) + '</tbody></table></section>')
    else:
        more2 = ''
    how = ''.join(f'<div><b>{i + 1}. {E(a)}</b><p>{E(b)}</p></div>' for i, (a, b) in enumerate(g['how']))
    faq = list(g['faq']) + [(f'이 페이지 {k} 가격은 언제 바뀌어요?', f'쿠팡 가격을 하루 여러 번 확인해 자동으로 바꿔요. 마지막 확인은 {today} {C.get("t", "")} 기준이에요. 구매 전 쿠팡 화면의 가격이 최종이에요.')]
    faq_h = ''.join(f'<details class="gd-q"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)
    ld = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
          {'@context': 'https://schema.org', '@type': 'ItemList', 'name': f'{k} {unit}당 싼 순서', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': x['n']} for i, x in enumerate(items[:10])]}]
    vids = V.get(k) or []
    _all = [o for o in G if o in D['cats']]
    _i = _all.index(k) if k in _all else 0
    others = [_all[(_i + j) % len(_all)] for j in (1, 2, 3, 5) if _all[(_i + j) % len(_all)] != k]
    rel = ''.join(f'<a href="/생필품/{U.quote(o)}/">{E(o)} 최저가</a>' for o in others)
    secs = [('g1', '오늘 한 줄 결론'), ('g2', f'{unit}당 싼 순서'), ('g2c', '상품별 분석'), ('g2d', '가격대 정리'), ('g2e', '한 달 비용'), ('g3b', '가격이 바뀌는 이유'), ('g3', '가격 흐름'), ('g4', '고르는 법'), ('g4b', '보관·쓰는 법'), ('g4c', '자주 하는 실수'), ('g4d', '알아 둘 말'), ('g5', '상황별 추천'), ('g6', '영상'), ('g7', '자주 묻는 질문'), ('g8', '같이 보는 품목')]
    main = (CSS + f'<h1>{E(k)} 최저가 · {unit}당 가격 비교 (오늘 {len(items)}개)</h1><p class="sub">{E(g["lead"])}</p>'
            f'<section class="card" id="g1"><h2>오늘 한 줄 결론</h2><div class="gd-hero"><div><div class="gd-big">{round(best["up"]):,}원<small>{unit}당 최저</small></div>'
            f'<p class="gd-txt" style="margin:8px 0">{E(best["n"])} — {best["p"]:,}원이에요. 평균보다 {unit}당 {round(avg - best["up"]):,}원 싸요.</p>'
            f'<a class="btn cp" href="{E(best["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 보기</a></div>'
            f'<div class="gd-kp"><div><b>{round(avg):,}원</b><span>{unit}당 평균</span></div><div><b>{len(items)}개</b><span>비교한 상품</span></div><div><b>{rocket}개</b><span>로켓배송</span></div></div></div>'
            f'<p class="gd-txt" style="margin-top:10px">{E(summ)}</p></section>'
            f'<section class="card" id="g2"><h2>{unit}당 싼 순서</h2><table class="gd-t"><thead><tr><th></th><th>상품</th><th>{unit}당</th><th>판매가</th></tr></thead><tbody>{table}</tbody></table>'
            + (f'<h3 class="lt" style="margin-top:14px">용량 표시가 없는 인기 상품</h3><table class="gd-t"><tbody>{rtab}</tbody></table>' if rtab else '')
            + '<p class="sub" style="margin-top:8px">가격은 쿠팡 기준이고 바뀔 수 있어요. 누르면 쿠팡 상품 화면이 새 창으로 열려요. 이 링크로 사면 내시간에가 쿠팡 파트너스 수수료를 받을 수 있어요.</p></section>'
            + more + mon
            + (f'<section class="card" id="g3"><h2>지금 사도 될까? 가격 흐름</h2><p class="sub">매일 기록한 가격이에요. 빨간 점이 오늘이에요.</p><div class="gd-trs">{trend}</div></section>' if trend else '')
            + f'<section class="card" id="g4"><h2>{E(k)} 고르는 법 4가지</h2><div class="gd-how">{how}</div></section>'
            + more2 +
            f'<section class="card" id="g5"><h2>이럴 땐 이렇게 고르세요</h2><table class="gd-t"><tbody>{use}</tbody></table></section>'
            + (f'<section class="card" id="g6"><h2>▶ {E(k)} 영상 {len(vids)}개</h2><p class="sub">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>{pdk.video_cards(vids, k)}</section>' if vids else '')
            + f'<section class="card" id="g7"><h2>자주 묻는 질문</h2>{faq_h}</section>'
            f'<section class="card" id="g8"><h2>같이 많이 보는 품목</h2><div class="gd-rel">{rel}</div></section>'
            + ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld))
    toc = ''.join(f'<a href="#{h}" style="--c:{pdk._COLS[i % 8]}"><i></i><span>{t}</span></a>' for i, (h, t) in enumerate(secs) if (h != 'g3' or trend) and (h != 'g6' or vids) and (not h.startswith('g4') or h == 'g4' or mm))
    return main, toc, f'{k} 최저가 {unit}당 가격 비교 · 오늘 싼 순서 | 내시간에', f'{k} {len(items)}개를 {unit}당 가격으로 매일 비교해요. 오늘 최저 {round(best["up"]):,}원, 평균 {round(avg):,}원. 가격 흐름·고르는 법·영상·자주 묻는 질문.'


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
    urls = []
    import preview_dark as pdk
    for k in G:
        C = D['cats'].get(k)
        if not C:
            continue
        r = page(k, C, D, H, V, BASE, today)
        if not r:
            continue
        main, toc, title, desc = r
        s = shell
        a, b = s.find('<main class="in">'), s.find('</main>')
        s = s[:a] + '<main class="in">' + main + s[b:]
        s = re.sub(r'(<nav class="lnav" id="unav">).*?(</nav>)', lambda m: m.group(1) + toc + m.group(2), s, count=1, flags=re.S)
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
    # /생필품/ 허브에 품목 가이드 링크 칸
    if urls:
        box = ('<section class="card" id="guides"><h2>품목별 최저가 가이드</h2><p class="sub">품목마다 단위당 가격 순위·가격 흐름·고르는 법을 정리했어요.</p><div class="gd-rel" style="display:flex;flex-wrap:wrap;gap:8px">'
               + ''.join(f'<a href="{U.quote(p)}" style="padding:6px 12px;border-radius:999px;background:rgba(138,147,255,.12);color:#c9ccff;text-decoration:none;font-size:13.5px">{E(p.split("/")[2])} 최저가</a>' for p in urls) + '</div></section>')
        if 'id="guides"' not in shell:
            j = shell.find('</main>')
            open(shell_p, 'w', encoding='utf-8').write(shell[:j] + box + shell[j:])
    try:
        import guide_filter as _gf
        k = '물티슈'; C = D['cats'].get(k)
        r = page(k, C, D, H, V, BASE, today) if C else None
        if r:
            main, toc, title, desc = r
            a1 = main.find('<section class="card" id="g2">'); a2 = main.find('</section>', a1) + 10
            its = sorted([x for x in C['items']], key=lambda x: x.get('up') or 1e9)
            main = main[:a1] + _gf.block(its, G[k]['unit']) + main[a2:]
            s = shell; a, b = s.find('<main class="in">'), s.find('</main>')
            s = s[:a] + '<main class="in"><p class="sub" style="color:#FFD43B">시안 · 검색에는 안 나와요</p>' + main + s[b:]
            TREE = [('먹거리', ['생수', '우유', '계란', '쌀', '참치캔', '닭가슴살', '라면', '즉석밥']), ('휴지·티슈', ['물티슈', '화장지', '키친타월', '각티슈']),
                    ('세제·청소', ['세탁세제', '주방세제', '섬유유연제']), ('생활용품', ['건전지', '샴푸', '치약', '지퍼백', '쓰레기봉투'])]
            tree = ''
            for gi, (gname, ks) in enumerate(TREE):
                have = [q for q in ks if q in D['cats']]
                tree += (f'<details class="lgrp" open><summary><b>{gname}</b><em>{len(have)}개</em></summary>'
                         + ''.join(f'<a href="/생필품/{U.quote(q)}/"' + (' class="on"' if q == k else '') + f' style="--c:{pdk._COLS[(gi + j) % 8]}"><i></i><span>{q}' + (' 최저가' if q in G else ' (준비 중)') + '</span></a>' for j, q in enumerate(have)) + '</details>')
            tree = ('<style>.lgrp summary{cursor:pointer;list-style:none;padding:7px 10px;font-size:13px;color:#9aa0c8}.lgrp summary::-webkit-details-marker{display:none}.lgrp summary b{font-weight:500;color:#e9ebff}.lgrp summary em{font-style:normal;margin-left:4px;font-size:12px}</style>'
                    + tree + '<details class="lgrp"><summary><b>이 페이지 목차</b></summary>' + toc + '</details>')
            s = re.sub(r'<div class="lt">이 페이지</div>', '<div class="lt">최저가 비교 분야</div>', s, count=1)
            s = re.sub(r'(<nav class="lnav" id="unav">).*?(</nav>)', lambda m: m.group(1) + tree + m.group(2), s, count=1, flags=re.S)
            s = re.sub(r'<title>.*?</title>', '<title>물티슈 최저가 (다나와식 필터 시안) | 내시간에</title>', s, count=1, flags=re.S)
            s = re.sub(r'<link rel="canonical"[^>]*>', '', s).replace('<meta name="hl-index" content="1">', '').replace('<head>', '<head><meta name="robots" content="noindex,nofollow">', 1)
            s = s.replace('</body>', '<style>' + pdk.VIDEO_CSS + '</style>' + pdk.VIDEO_JS + '</body>', 1)
            d = os.path.join(OUT, 'preview', 'guide-물티슈-v2'); os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s)
    except Exception:
        import traceback; traceback.print_exc()
    print('품목 가이드:', len(urls), '쪽')
    return urls
