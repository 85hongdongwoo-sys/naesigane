"""쿠팡 품목 가이드 시안 (물티슈) — /preview/guide-물티슈/ 에만 만들고 검색에는 안 걸게 해요(noindex).
기존 '최저가 비교' 페이지 틀(상단 메뉴·왼쪽 목차·오른쪽 칸)을 그대로 쓰고 가운데 본문만 바꿔요."""
import json
import os
import re
from html import escape as E

VIDS = [['a0CmLgx1ZBw', '물티슈 고민 끝내드리겠습니다 (크기·두께·가성비·성분·재활용 비교)', 354107, '노써치', '13:02'],
        ['u0Pl0vsz0Q8', '우리 아이가 쓰는 물티슈 안전할까? 소아 전문의가 보는 물티슈', 49177, '키앤키즈 성장클리닉', '14:40'],
        ['nn7nAkzQwNw', '화학자가 말하는 물티슈·키친타월 이야기', 109031, '리틀약사', '4:34']]


def _walk(o, acc):
    if isinstance(o, dict):
        if 'n' in o and 'p' in o and 'l' in o and '물티슈' in str(o['n']):
            acc[o.get('id', o['n'])] = o
        for v in o.values():
            _walk(v, acc)
    elif isinstance(o, list):
        for v in o:
            _walk(v, acc)


def spark(pts, w=260, h=54):
    if len(pts) < 2:
        return ''
    lo, hi = min(pts), max(pts)
    rg = (hi - lo) or 1
    xs = [round(i * (w - 8) / (len(pts) - 1) + 4, 1) for i in range(len(pts))]
    ys = [round(h - 8 - (p - lo) / rg * (h - 16), 1) for p in pts]
    d = ' '.join(f'{x},{y}' for x, y in zip(xs, ys))
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}" aria-hidden="true"><polyline points="{d}" fill="none" stroke="#8a93ff" stroke-width="2.2" stroke-linejoin="round"/>'
            f'<circle cx="{xs[-1]}" cy="{ys[-1]}" r="3.6" fill="#ff5c6c"/></svg>')


def build(ROOT, OUT):
    import preview_dark as pdk
    shell_p = os.path.join(OUT, '생필품', 'index.html')
    dp = os.path.join(ROOT, 'data', 'deals', 'live', 'deals.json')
    hp = os.path.join(ROOT, 'data', 'deals', 'live', 'hist.json')
    if not (os.path.exists(shell_p) and os.path.exists(dp)):
        return
    acc = {}
    _walk(json.load(open(dp, encoding='utf-8')), acc)
    def sheets(n):
        m = re.search(r'(\d+)\s*매', n) or re.search(r'(\d+)\s*개입', n); k = re.search(r'(\d+)\s*(?:개|팩)(?!\s*[매입])', n) or re.search(r'x\s*(\d+)', n)
        return int(m.group(1)) * (int(k.group(1)) if k else 1) if m else 0
    for x in acc.values():
        if not x.get('a'):
            x['a'] = sheets(x['n'])
            if x['a'] >= 100:
                x['up'] = x['p'] / x['a'] * 100
    items = [x for x in acc.values() if x.get('up') and x.get('a', 0) >= 100]
    items.sort(key=lambda x: x['up'])
    if len(items) < 5:
        return
    H = json.load(open(hp, encoding='utf-8')).get('items', {}) if os.path.exists(hp) else {}
    best = items[0]
    avg = sum(x['up'] for x in items) / len(items)
    rocket = [x for x in items if x.get('r')]

    def row(i, x):
        drop = f'<span class="gd-dn">평소보다 {x["usual"] - x["p"]:,}원↓</span>' if x.get('usual') and x['usual'] > x['p'] else ''
        return (f'<tr><td class="gd-rk">{i}</td><td><a class="gd-it" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener"><img src="{E(x["i"])}" alt="" loading="lazy" referrerpolicy="no-referrer">'
                f'<span><b>{E(x["n"])}</b><em>{x["a"]:,}매 · {"로켓배송" if x.get("r") else "일반배송"}</em>{drop}</span></a></td>'
                f'<td class="gd-up"><b>{round(x["up"]):,}원</b><small>100매당</small></td><td class="gd-p">{x["p"]:,}원</td></tr>')
    table = ''.join(row(i + 1, x) for i, x in enumerate(items[:12]))
    baby = sorted([x for x in acc.values() if not x.get('up') and x.get('p')], key=lambda x: x['p'])[:12]
    btab = ''.join(f'<tr><td class="gd-rk">{i + 1}</td><td><a class="gd-it" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener"><img src="{E(x["i"])}" alt="" loading="lazy" referrerpolicy="no-referrer">'
                   f'<span><b>{E(x["n"])}</b><em>매수는 쿠팡에서 확인 · {"로켓배송" if x.get("r") else "일반배송"}</em></span></a></td><td class="gd-up"><b>{x["p"]:,}원</b><small>판매가</small></td><td></td></tr>' for i, x in enumerate(baby))

    # 가격 흐름: 기록이 가장 긴 물티슈 3개
    hs = sorted([(k, v) for k, v in H.items() if '물티슈' in v['n'] and len(v['p']) >= 6], key=lambda kv: -len(kv[1]['p']))[:3]
    trend = ''
    for k, v in hs:
        ds = sorted(v['p']); ps = [v['p'][d] for d in ds]
        lo, hi, now = min(ps), max(ps), ps[-1]
        verdict = '지금이 기록 중 가장 싸요' if now == lo else ('지금은 비싼 쪽이에요. 조금 기다려 보세요' if now >= hi * 0.95 and hi > lo else '중간 가격이에요')
        trend += (f'<div class="gd-tr"><b>{E(v["n"])}</b>{spark(ps)}<p><span>최저 {lo:,}원</span><span>최고 {hi:,}원</span><span>지금 <i>{now:,}원</i></span></p>'
                  f'<p class="gd-vd">{verdict} · {ds[0][5:].replace("-", "/")}~{ds[-1][5:].replace("-", "/")} {len(ds)}일 기록</p></div>')

    faq = [('물티슈는 100매당 얼마면 싼 거예요?', f'오늘 쿠팡에서 모은 물티슈 {len(items)}개의 100매당 평균은 약 {round(avg):,}원이에요. 700원 아래면 싼 편, 1,000원을 넘으면 비싼 편으로 보면 돼요.'),
           ('캡형과 리필형 중 뭐가 싸요?', '같은 매수라면 뚜껑 없는 리필형이 조금 싸요. 캡형 하나를 두고 리필만 사서 옮겨 쓰면 마르지 않으면서 값도 아낄 수 있어요.'),
           ('평량(g)은 뭐예요?', '물티슈 한 장 천의 무게(1㎡당 g)예요. 숫자가 클수록 도톰해서 잘 안 찢어져요. 아기 손·입은 50g 이상 도톰한 것을, 청소용은 얇은 것도 괜찮아요.'),
           ('아기용 물티슈는 뭘 봐야 해요?', '포장에 적힌 전성분과 ‘어린이용품 안전확인’ 표시를 보세요. 향이 없는 제품이 무난해요. 성분이 걱정되면 영상 칸의 전문가 설명을 참고하세요.'),
           ('물티슈는 변기에 버려도 돼요?', '대부분 플라스틱 섬유가 섞여 있어 물에 잘 안 풀려요. 변기가 막히는 흔한 원인이라 휴지통에 버리세요.'),
           ('언제 사면 제일 싸요?', '쿠팡 가격은 며칠 간격으로 오르내려요. 위 가격 흐름 그래프에서 빨간 점(오늘)이 바닥 근처일 때 사는 게 가장 좋아요.')]
    faq_h = ''.join(f'<details class="gd-q"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq)
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}

    css = ('<style>.gd-hero{display:grid;grid-template-columns:1.2fr 1fr;gap:14px;align-items:center}.gd-big{font-size:34px;font-weight:700;color:var(--price,#ff5c6c);letter-spacing:-.5px}.gd-big small{font-size:15px;color:#b9bdd9;margin-left:6px;font-weight:400}'
           '.gd-kp{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.gd-kp div{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:10px}.gd-kp b{display:block;font-size:19px;color:#fff}.gd-kp span{font-size:12.5px;color:#9aa0c8}'
           '.gd-t{width:100%;border-collapse:collapse}.gd-t th{font-size:12.5px;color:#9aa0c8;text-align:left;font-weight:400;padding:6px}.gd-t td{border-top:1px solid rgba(255,255,255,.07);padding:8px 6px;vertical-align:middle}'
           '.gd-rk{width:26px;color:#FFD43B;font-weight:600}.gd-it{display:flex;gap:10px;align-items:center;text-decoration:none;color:#e9ebff}.gd-it img{width:56px;height:56px;border-radius:10px;object-fit:cover;background:#fff;flex:none}.gd-it b{display:block;font-size:14px;font-weight:500;line-height:1.35}.gd-it em{display:block;font-style:normal;font-size:12px;color:#9aa0c8;margin-top:2px}'
           '.gd-dn{display:inline-block;margin-top:3px;font-size:11.5px;color:#7fe08a}.gd-up b{color:var(--price,#ff5c6c);font-size:16px;white-space:nowrap}.gd-up small{display:block;font-size:11px;color:#9aa0c8}.gd-p{white-space:nowrap;color:#cfd2ee;font-size:13.5px}'
           '.gd-trs{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.gd-tr{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:12px}.gd-tr b{font-size:13.5px;font-weight:500;color:#e9ebff;display:block;margin-bottom:4px}.gd-tr p{display:flex;gap:10px;flex-wrap:wrap;margin:4px 0 0;font-size:12.5px;color:#9aa0c8}.gd-tr i{font-style:normal;color:var(--price,#ff5c6c)}.gd-vd{color:#FFD43B!important}'
           '.gd-how{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.gd-how div{background:rgba(255,255,255,.04);border-radius:12px;padding:12px}.gd-how b{color:#FFD43B;font-weight:600}.gd-how p{margin:6px 0 0;color:#cfd2ee;font-size:14px;line-height:1.6}'
           '.gd-q{border-top:1px solid rgba(255,255,255,.08);padding:10px 2px}.gd-q summary{cursor:pointer;color:#e9ebff}.gd-q p{color:#cfd2ee;line-height:1.65;margin:8px 0 0}.gd-tag{display:inline-block;background:#3a2f12;color:#FFD43B;border-radius:6px;padding:2px 8px;font-size:12px;margin-bottom:8px}'
           '@media (max-width:720px){.gd-hero,.gd-trs,.gd-how{grid-template-columns:1fr}.gd-big{font-size:28px}.gd-p{display:none}.gd-t th:last-child{display:none}.gd-it img{width:48px;height:48px}}</style>')
    main = (css + f'<span class="gd-tag">시안 · 검색에는 안 나와요</span><h1>물티슈 최저가 · 100매당 가격 비교 (오늘 {len(items)}개)</h1>'
            f'<p class="sub">쿠팡에서 매일 모은 물티슈 가격을 100매당으로 바꿔 비교했어요. 캡형·리필·아기용을 한 번에 보고, 지금 사도 되는지 가격 기록으로 알려 줘요.</p>'
            f'<section class="card" id="g1"><h2>오늘 한 줄 결론</h2><div class="gd-hero"><div><div class="gd-big">{round(best["up"]):,}원<small>100매당 최저</small></div>'
            f'<p style="color:#cfd2ee;line-height:1.6;margin:8px 0 0">{E(best["n"])} — {best["a"]:,}매에 {best["p"]:,}원이에요. 평균보다 100매당 {round(avg - best["up"]):,}원 싸요.</p>'
            f'<a class="btn cp" href="{E(best["l"])}" target="_blank" rel="nofollow sponsored noopener">쿠팡에서 보기</a></div>'
            f'<div class="gd-kp"><div><b>{round(avg):,}원</b><span>100매당 평균</span></div><div><b>{len(items)}개</b><span>비교한 상품</span></div><div><b>{len(rocket)}개</b><span>로켓배송</span></div></div></div></section>'
            f'<section class="card" id="g2"><h2>100매당 싼 순서 TOP 12</h2><table class="gd-t"><thead><tr><th></th><th>상품</th><th>100매당</th><th>판매가</th></tr></thead><tbody>{table}</tbody></table>'
            f'<p class="sub" style="margin-top:8px">가격은 쿠팡 기준이고 바뀔 수 있어요. 누르면 쿠팡 상품 화면이 새 창으로 열려요.</p></section>'
            + (f'<section class="card" id="g2b"><h2>아기 물티슈 인기 상품 {len(baby)}개 (판매가 순)</h2><p class="sub">이름에 매수가 없어서 100매당 계산은 못 했어요. 상세 화면에서 매수를 꼭 확인하세요.</p><table class="gd-t"><tbody>{btab}</tbody></table></section>' if baby else '')
            + (f'<section class="card" id="g3"><h2>지금 사도 될까? 가격 흐름</h2><p class="sub">매일 기록한 가격이에요. 빨간 점이 오늘이에요.</p><div class="gd-trs">{trend}</div></section>' if trend else '')
            + '<section class="card" id="g4"><h2>물티슈 고르는 법 4가지</h2><div class="gd-how">'
            '<div><b>1. 100매당 가격</b><p>봉지 값이 아니라 100매당으로 비교해야 진짜 싼 걸 알 수 있어요. 위 표가 자동으로 계산해 줘요.</p></div>'
            '<div><b>2. 두께(평량)</b><p>평량 g이 클수록 도톰해요. 아기 얼굴·손은 도톰한 것, 청소·식탁용은 얇고 싼 것이 좋아요.</p></div>'
            '<div><b>3. 캡형 vs 리필</b><p>캡형은 잘 안 마르고, 리필은 더 싸요. 캡형 1개와 리필 묶음을 같이 사는 게 가장 경제적이에요.</p></div>'
            '<div><b>4. 성분 표시</b><p>아기용은 전성분과 어린이용품 안전확인 표시를 보세요. 향이 없는 제품이 무난해요.</p></div></div></section>'
            f'<section class="card" id="g5"><h2>▶ 물티슈 고르는 영상 {len(VIDS)}개</h2><p class="sub">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>{pdk.video_cards(VIDS, "물티슈")}</section>'
            f'<section class="card" id="g6"><h2>자주 묻는 질문</h2>{faq_h}</section>'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>')
    s = open(shell_p, encoding='utf-8').read()
    a, b = s.find('<main class="in">'), s.find('</main>')
    s = s[:a] + '<main class="in">' + main + s[b:]
    toc = ''.join(f'<a href="#{h}" style="--c:{c}"><i></i><span>{t}</span></a>' for h, t, c in
                  (('g1', '오늘 한 줄 결론', '#8a93ff'), ('g2', '100매당 싼 순서', '#5fd4c4'), ('g2b', '아기 물티슈', '#7fe08a'), ('g3', '가격 흐름', '#ff5c6c'), ('g4', '고르는 법', '#ffc58a'), ('g5', '영상', '#9cc3ff'), ('g6', '자주 묻는 질문', '#c79bff')))
    s = re.sub(r'(<nav class="lnav" id="unav">).*?(</nav>)', lambda m: m.group(1) + toc + m.group(2), s, count=1, flags=re.S)
    s = re.sub(r'<title>.*?</title>', '<title>물티슈 최저가 100매당 가격 비교 (시안) | 내시간에</title>', s, count=1, flags=re.S)
    s = re.sub(r'<meta name="robots"[^>]*>', '', s)
    s = s.replace('<head>', '<head><meta name="robots" content="noindex,nofollow">', 1).replace('<meta name="hl-index" content="1">', '')
    s = re.sub(r'<link rel="canonical"[^>]*>', '', s)
    s = s.replace('</body>', '<style>' + pdk.VIDEO_CSS + '</style>' + pdk.VIDEO_JS + '</body>', 1)
    d = os.path.join(OUT, 'preview', 'guide-물티슈')
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s)
    print('품목 가이드 시안: /preview/guide-물티슈/', len(items), '개')
