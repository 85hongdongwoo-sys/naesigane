"""'오늘 쿠폰·할인' 페이지 (/쿠폰/) — 공식 출처의 할인 정보만 모아요. 쿠폰 코드·할인율을 지어내지 않아요.
1) 쿠팡 골드박스: 쿠팡 파트너스 API로 받은 오늘의 골드박스 상품 (쿠팡 공식 일일 특가)
2) 평소보다 내린 상품: 내시간에가 매일 기록한 쿠팡 가격 기준 (쿠폰이 아니라 가격 기록이라고 밝혀요)
3) 공식 할인 페이지 바로가기: 쿠팡 골드박스(제휴 링크가 있을 때만), 알리익스프레스는 우리 /알리/ 안내 페이지로
틀은 /생필품/ 페이지를 그대로 써요. item_guides.build 끝에서 불러요."""
import json, os, re, urllib.parse as U
from html import escape as E


def _w(v):
    return f'{round(v):,}원'


def build(ROOT, OUT, BASE, shell, D, H_all):
    import preview_dark as pdk
    import guide_filter as GF
    gold = [x for x in (D.get('gold') or {}).get('items', []) if x.get('l') and x.get('p')]
    hub = [x for x in (D.get('hub') or []) if x.get('l') and x.get('p') and x.get('usual') and x['usual'] > x['p']]
    if len(gold) + len(hub) < 3:
        return []
    when = f"{D.get('date', '')[5:].replace('-', '/')} {(D.get('gold') or {}).get('t', '') or D.get('time', '')}"
    cpl = (H_all.get('cpl') or {}).get('https://www.coupang.com/np/goldbox')
    def card(x, note):
        return (f'<a class="gd-wc" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener">{GF.IMG(x)}<span class="nm">{E(x["n"][:44])}</span><b>{_w(x["p"])}</b>'
                + (f'<small>{E(note)}</small>' if note else '') + '</a>')
    g_cards = ''.join(card(x, (f'평소 {_w(x["usual"])}에서 {round((1 - x["p"] / x["usual"]) * 100)}% 내림' if x.get('usual') and x['usual'] > x['p'] else ('로켓배송' if x.get('r') else ''))) for x in gold[:24])
    hub = sorted(hub, key=lambda x: x['p'] / x['usual'])[:24]
    h_cards = ''.join(card(x, f'{x.get("cn") or ""} · 평소 {_w(x["usual"])} → {round((1 - x["p"] / x["usual"]) * 100)}% 내림'.strip(' ·')) for x in hub)
    faq = [('여기 있는 할인은 어디서 온 거예요?', '쿠팡 골드박스는 쿠팡 파트너스 API로 받은 쿠팡의 오늘 특가예요. ‘평소보다 내린 상품’은 내시간에가 매일 기록한 쿠팡 가격으로 계산한 거예요. 쿠폰 코드를 지어내거나 다른 사이트에서 긁어 오지 않아요.'),
           ('쿠폰 코드는 없어요?', '공식으로 확인한 쿠폰 코드만 올릴 거예요. 지금은 쿠팡·알리 앱 안의 쿠폰함·이벤트 화면에서 본인 계정 쿠폰을 확인하는 게 가장 정확해요.'),
           ('골드박스는 언제 바뀌어요?', '쿠팡 골드박스는 매일 바뀌어요. 이 페이지는 하루 여러 번 새로 만들어요. 결제 전 쿠팡 화면의 가격이 최종이에요.'),
           ('알리익스프레스 할인은요?', '알리익스프레스는 앱의 쿠폰·이벤트 화면에서 계정별 쿠폰을 줘요. 알리에서 사기 좋은 물건과 관세·배송 안내는 내시간에 알리 페이지에 정리했어요.')]
    main = ('<style>.gd-wv{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}.gd-wc{display:flex;flex-direction:column;gap:4px;text-decoration:none;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:12px;padding:8px;min-width:0}'
            '.gd-wc img{width:100%;aspect-ratio:1/1;object-fit:cover;border-radius:10px;background:#fff}.gd-wc .nm{color:#e9ebff;font-size:13.5px;line-height:1.35;overflow-wrap:anywhere}.gd-wc b{color:var(--price,#ff5c6c);font-weight:500}.gd-wc small{color:#9aa0c8;font-size:12px}'
            '.gd-lk{display:flex;flex-wrap:wrap;gap:8px}.gd-lk a{padding:8px 14px;border-radius:10px;background:rgba(138,147,255,.12);color:#e9ebff;text-decoration:none;font-size:14px}.gd-q{border-top:1px solid rgba(255,255,255,.08);padding:10px 2px}.gd-q summary{cursor:pointer;color:#e9ebff}.gd-q p{color:#cfd2ee;line-height:1.65;margin:8px 0 0}'
            '@media(max-width:720px){.gd-wv{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>'
            f'<h1>오늘 쿠폰·할인 모음</h1><p class="sub">{E(when)} 기준 · 쿠팡 공식 오늘의 특가(골드박스)와, 내시간에 가격 기록으로 평소보다 내린 상품만 모았어요. 쿠폰 코드를 지어내지 않아요.</p>'
            '<section class="card" id="c1"><h2>공식 할인 바로가기</h2><div class="gd-lk">'
            + (f'<a href="{E(cpl)}" target="_blank" rel="nofollow sponsored noopener">쿠팡 골드박스 (오늘의 특가)</a>' if cpl else '')
            + '<a href="/알리/">알리익스프레스 사기 좋은 물건·면세 안내</a><a href="/생필품/">품목별 최저가 비교</a><a href="/핫딜/">회원 핫딜 게시판</a></div>'
            '<p class="sub" style="margin-top:8px">쿠팡·알리 계정 쿠폰은 사람마다 달라서, 각 앱의 쿠폰함에서 확인하세요.</p></section>'
            + (f'<section class="card" id="c2"><h2>쿠팡 골드박스 오늘의 특가 {len(gold[:24])}개</h2><p class="sub">쿠팡 파트너스 API로 받은 오늘 골드박스 상품이에요. 누르면 쿠팡으로 가요.</p><div class="gd-wv">{g_cards}</div></section>' if g_cards else '')
            + (f'<section class="card" id="c3"><h2>평소보다 많이 내린 상품 {len(hub)}개</h2><p class="sub">쿠폰이 아니라 내시간에가 매일 기록한 쿠팡 가격으로 ‘평소 가격(지난 기록 가운데 값)’보다 오늘 싸진 상품이에요.</p><div class="gd-wv">{h_cards}</div></section>' if h_cards else '')
            + '<section class="card" id="c4"><h2>자주 묻는 질문</h2>' + ''.join(f'<details class="gd-q"><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
            + '<p class="sub">이 페이지의 쿠팡 링크로 사면 내시간에가 쿠팡 파트너스 수수료를 받을 수 있어요. 사는 사람이 내는 값은 같아요.</p>'
            + GF.IMGFIX
            + '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}, ensure_ascii=False) + '</script>')
    toc = ''.join(f'<a href="#{h}" style="--c:{pdk._COLS[i % 8]}"><i></i><span>{t}</span></a>' for i, (h, t) in enumerate([('c1', '공식 할인 바로가기'), ('c2', '쿠팡 골드박스'), ('c3', '평소보다 내린 상품'), ('c4', '자주 묻는 질문')]))
    s = shell
    a, b = s.find('<main class="in">'), s.find('</main>')
    s = s[:a] + '<main class="in">' + main + s[b:]
    s = re.sub(r'(<nav class="lnav" id="unav">).*?(</nav>)', lambda m: m.group(1) + toc + m.group(2), s, count=1, flags=re.S)
    path = '/쿠폰/'; url = BASE + U.quote(path)
    title = '오늘 쿠폰·할인 모음 · 쿠팡 골드박스 오늘의 특가 | 내시간에'
    desc = f'오늘 쿠팡 골드박스 특가 {len(gold[:24])}개와 평소보다 내린 상품 {len(hub)}개. 공식 출처와 가격 기록만 모았어요.'
    s = re.sub(r'<title>.*?</title>', f'<title>{E(title)}</title>', s, count=1, flags=re.S)
    s = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{E(desc)}">', s, count=1)
    s = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', s, count=1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', s, count=1)
    s = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{E(title)}">', s, count=1)
    d = os.path.join(OUT, '쿠폰'); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s)
    print('오늘 쿠폰·할인 페이지: 골드박스', len(gold[:24]), '· 내린 상품', len(hub))
    return [path]
