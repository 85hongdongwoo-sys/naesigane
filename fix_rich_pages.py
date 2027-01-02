"""혼자 고치기 자세한 상황 페이지 (/고치기/<상황>/) — 자동차 소모품 교체주기, 가전 에러코드(삼성·LG), 집 고치기.
글은 tools/fix_rich_car.py · fix_rich_appl.py · fix_rich_home.py 의 P 목록, 영상은 data/fix_rich_videos.json,
맨 위 실물 사진은 data/fix_rich_photos.json (위키미디어 공용).
틀은 경고등 페이지(tools/car_warn.py)와 같은 다크 틀(brand.tpl + preview_dark.unify).
에러코드 뜻은 제조사 공식 고객지원 페이지에서 확인한 것만 싣고, 출처 주소를 페이지에 적어요."""
import re, html
import json
import os
import sys

E = lambda s: html.escape(str(s), quote=True)
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, 'tools'))

GROUPS = [('car', '자동차 소모품·관리'), ('appl', '가전 에러코드 (삼성·LG)'), ('home', '집 고치기')]


_PS = None


def pages():
    global _PS
    if _PS is None:
        _PS = []
        for m in ('fix_rich_car', 'fix_rich_appl', 'fix_rich_more', 'fix_rich_home'):
            try:
                mod = __import__(m)
            except ImportError:
                continue
            for P in mod.P:
                P = dict(P)
                ex = getattr(mod, 'MORE', {}).get(P['slug'])
                if ex:   # 덧붙이는 자세한 칸 (FAQ 바로 앞 본문 끝에)
                    P['secs'] = list(P['secs']) + list(ex)
                fx = getattr(mod, 'MOREFAQ', {}).get(P['slug'])
                if fx:
                    P['faq'] = list(P['faq']) + list(fx)
                _PS.append(P)
        try:   # 네이버 연관 검색어 반영 (tools/fix_rich_kw.py)
            from fix_rich_kw import KW
        except ImportError:
            KW = {}
        for P in _PS:
            k = KW.get(P['slug'])
            if not k:
                continue
            if k.get('title'):
                P['title'] = k['title']
            if k.get('info'):
                P['secs'] = list(P['secs']) + [(f'{P["name"]}, 많이 찾는 것 바로 답해요', [b for _, h, a in k['info'] for b in (('h3', h), ('p', [a]))])]
            if k.get('buy'):
                P['picks'] = list(P.get('picks', [])) + [(n, q, w) for _, n, q, w in k['buy']]
            if k.get('faq'):
                P['faq'] = list(P['faq']) + [(q, a) for _, q, a in k['faq']]
        for P in _PS:   # 출처 없는 금액(어림값)은 빼요
            P['faq'] = [(q, _clean(a)) for q, a in P['faq']]
            P['secs'] = [(h, [_clean_blk(b) for b in bl]) for h, bl in P['secs']]
            P.pop('cost', None)
    return _PS


_MONEY = re.compile(r'\d[\d,.]*\s*(만|천)?\s*원(?!\s*(짜리\s*)?동전)')
_ASK = '업체 비용은 공식 요금표가 없어요. 같은 조건으로 2~3곳 견적을 받아 비교하세요.'


def _clean(t):
    if not isinstance(t, str) or not _MONEY.search(t):
        return t
    keep = ' '.join(x for x in re.split(r'(?<=[.?!요])\s+', t) if x and not _MONEY.search(x))
    return (keep + ' ' + _ASK).strip() if len(keep) > 8 else _ASK


def _clean_blk(b):
    k = b[0]
    if k in ('p', 'ul', 'ol'):
        return (k, [_clean(x) for x in b[1]])
    if k == 'steps':
        return (k, [(t, _clean(d)) for t, d in b[1]])
    if k == 'table':
        return (k, b[1], [tuple(_clean(c) for c in r) for r in b[2]]) + tuple(b[3:])
    return b


def kws():
    """쿠팡 파트너스 링크로 바꿀 검색어 (build.py coupang_deeplinks 에 넘겨요)"""
    return [k for P in pages() for _, k, _ in P.get('picks', [])]


def path_of(P):
    return f'/고치기/{P["slug"]}/'


CSS = ('.wrap2 .rs>h2,.rs>h2{color:#FFD43B}.rs h3{font-size:17.5px;font-weight:500;margin:16px 0 6px;color:#f6f6fa}'
       '.rs p{color:#e6e6f0;line-height:1.75;margin:6px 0}.rs ul.ck,.rs ol.ck{padding-left:20px}.rs .ck li{margin:0 0 8px;line-height:1.7;color:#e6e6f0}'
       '.kf{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:14px}.kf div{background:#17171f;border:1px solid #33333f;border-radius:14px;padding:12px 14px}'
       '.kf b{display:block;font-size:18px;font-weight:500;color:#fff;word-break:keep-all}.kf span{font-size:13.5px;color:#bdbdcf}'
       '.wn{margin-top:18px;padding:14px 16px;border-radius:14px;background:#2a1a20;border:1px solid #5a2a36;color:#ffd6dc;line-height:1.7}.wn b{color:#ffb3bc;font-weight:500}'
       '.st{list-style:none;padding:0;margin:0;counter-reset:s}.st li{position:relative;padding:12px 0 12px 44px;border-bottom:1px solid #33333f;counter-increment:s}'
       '.st li:before{content:counter(s);position:absolute;left:0;top:12px;width:30px;height:30px;border-radius:9px;background:#2c2a45;color:#fff;display:grid;place-items:center;font-size:14px}'
       '.st b{display:block;font-weight:500;color:#fff;margin-bottom:3px}.st span{color:#e6e6f0;line-height:1.7}'
       '.tw{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid #33333f;border-radius:14px}.tb{width:100%;border-collapse:collapse;font-size:14.5px;min-width:520px}'
       '.tb th{background:#17171f;color:#bdbdcf;font-weight:400;text-align:left;padding:10px 12px;border-bottom:1px solid #33333f;white-space:nowrap}'
       '.tb td{padding:10px 12px;border-bottom:1px solid #33333f;vertical-align:top;color:#e6e6f0;line-height:1.6}.tb tr:last-child td{border-bottom:0}'
       '.tb td:first-child{color:#fff;white-space:nowrap}.tb td.c{font-family:ui-monospace,Menlo,monospace;color:#FFD43B;font-size:15px}'
       '.src{font-size:13px;color:#bdbdcf;margin-top:8px}.src a{color:#9cc3ff;text-decoration:underline}'
       '.cost{width:100%;border-collapse:collapse;font-size:14.5px}.cost td{padding:9px 10px;border-bottom:1px solid #33333f;color:#e6e6f0}.cost td:last-child{text-align:right;white-space:nowrap;color:#ff5c6c}'
       '.pk3{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}.pk3 div{background:#1c1c26;border:1px solid #33333f;border-radius:14px;padding:12px 14px;display:flex;flex-direction:column;gap:6px}'
       '.pk3 b{font-weight:500;color:#fff}.pk3 p{margin:0;font-size:14px;color:#bdbdcf;line-height:1.6;flex:1}'
       '.pk3 a{align-self:flex-start;font-size:13px;padding:5px 12px;border-radius:9px;background:#2c2a45;border:1px solid #3d3a60;color:#e6e6f0;text-decoration:none}'
       '.aff{font-size:12.5px;color:#bdbdcf;margin-top:10px;line-height:1.6}'
       '.rl{display:flex;flex-wrap:wrap;gap:8px}.rl a{padding:7px 12px;border:1px solid #33333f;border-radius:10px;background:#1c1c26;color:#f6f6fa;text-decoration:none;font-size:14px}'
       '.bfig{margin:0 0 14px;border-radius:16px;overflow:hidden;position:relative;background:#0c0c10}.bfig img{width:100%;height:280px;object-fit:cover;display:block}'
       '.bfig figcaption{position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.6);color:#e6e6f0;padding:2px 8px;border-radius:6px;max-width:calc(100% - 20px);line-height:1.4}.bfig a{color:#e6e6f0}'
       '.faq details{border-bottom:1px solid #33333f;padding:10px 0}.faq summary{cursor:pointer;color:#fff;line-height:1.6}.faq details p{margin:8px 0 2px}'
       '@media(max-width:600px){.kf{grid-template-columns:repeat(2,minmax(0,1fr))}.tw{border:0;overflow:visible}.tb{min-width:0}.tb thead{display:none}.tb tr{display:block;background:#1c1c26;border:1px solid #33333f;border-radius:12px;margin-bottom:8px;padding:6px 0}.tb td{display:block;border:0;padding:4px 14px;white-space:normal!important}.tb td[data-l]:not(:first-child):before{content:attr(data-l);display:block;font-size:12.5px;color:#bdbdcf}.tb td:first-child{font-size:16px}.cost td:last-child{white-space:normal;min-width:6.5em}.bfig img{height:200px}.tb{font-size:14px}.kf b{font-size:16.5px}}')


def _blk(b):
    k = b[0]
    if k == 'p':
        return ''.join(f'<p>{E(x)}</p>' for x in b[1])
    if k == 'h3':
        return f'<h3>{E(b[1])}</h3>'
    if k == 'ul':
        return '<ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in b[1]) + '</ul>'
    if k == 'ol':
        return '<ol class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in b[1]) + '</ol>'
    if k == 'steps':
        return '<ol class="st">' + ''.join(f'<li><b>{E(t)}</b><span>{E(d)}</span></li>' for t, d in b[1]) + '</ol>'
    if k == 'table':
        head, rows = b[1], b[2]
        code = len(b) > 3 and b[3] == 'code'
        return ('<div class="tw"><table class="tb"><thead><tr>' + ''.join(f'<th scope="col">{E(h)}</th>' for h in head) + '</tr></thead><tbody>'
                + ''.join('<tr>' + ''.join(f'<td{" class=c" if code and i == 0 else ""} data-l="{E(head[i] if i < len(head) else "")}">{E(c)}</td>' for i, c in enumerate(r)) + '</tr>' for r in rows) + '</tbody></table></div>')
    if k == 'src':
        return '<p class="src">출처: ' + ' · '.join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(n)}</a>' for n, u in b[1]) + '</p>'
    return ''


def _text_len(P):
    """본문 글자 수 (검토용)"""
    t = [P['lead'], P.get('warn', '')] + [x for q in P['faq'] for x in q] + [x for c in P.get('call', []) for x in [c]]
    for _, blocks in P['secs']:
        for b in blocks:
            if b[0] in ('p', 'ul', 'ol'):
                t += b[1]
            elif b[0] == 'steps':
                t += [x for s in b[1] for x in s]
            elif b[0] == 'table':
                t += [c for r in b[2] for c in r]
            elif b[0] == 'h3':
                t.append(b[1])
    t += [x for c in P.get('cost', []) for x in c] + [x for pk in P.get('picks', []) for x in (pk[0], pk[2])]
    return sum(len(x) for x in t)


def build(ROOT, write, base='', ga='', cp_href=None):
    import importlib.util as _iu
    sp_ = _iu.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    pdk = _iu.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    cp = cp_href or (lambda k: 'https://www.coupang.com/np/search?q=' + __import__('urllib.parse').parse.quote(k))
    try:
        V = json.load(open(os.path.join(ROOT, 'data', 'fix_rich_videos.json'), encoding='utf-8'))
    except Exception:
        V = {}
    try:
        PH = json.load(open(os.path.join(ROOT, 'data', 'fix_rich_photos.json'), encoding='utf-8'))['p']
    except Exception:
        PH = {}
    PS = pages()
    by = {P['slug']: P for P in PS}
    tpl0 = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read().replace('</style>', pdk.RECO_CSS + CSS + pdk.VIDEO_CSS + '</style>', 1)
    urls = []
    side = [(nm, [(path_of(P), P['name'], '') for P in PS if P['grp'] == g]) for g, nm in GROUPS]
    side.append(('함께 보기', [('/고치기/자동차-경고등/', '자동차 경고등', ''), ('/고치기/보일러-에러코드/', '보일러 에러코드', ''), ('/고치기/', '혼자 고치기 전체', '')]))
    for P in PS:
        path = path_of(P)
        au = base + path
        head = (f'<link rel="canonical" href="{E(au)}"><meta property="og:type" content="article"><meta property="og:site_name" content="내시간에"><meta property="og:url" content="{E(au)}">'
                f'<meta property="og:title" content="{E(P["title"])}"><meta property="og:description" content="{E(P["desc"])}">'
                '<meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90"><meta name="hl-index" content="1">'
                + (f'<meta property="og:image" content="{E(PH[P["slug"]]["i"])}">' if P['slug'] in PH else '')
                + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>' if ga else ''))
        ph = PH.get(P['slug'])
        fig = (f'<figure class="bfig"><img src="{E(ph["i"])}" alt="{E(P["name"])}" referrerpolicy="no-referrer"><figcaption><a href="{E(ph["u"])}" target="_blank" rel="noopener">사진 {E(ph["cr"])}</a></figcaption></figure>' if ph else '')
        crumb = f'<nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <a href="/고치기/">혼자 고치기</a> › <span>{E(P["name"])}</span></nav>'
        kf = ('<div class="kf">' + ''.join(f'<div><b>{E(a)}</b><span>{E(b)}</span></div>' for a, b in P.get('quick', [])) + '</div>') if P.get('quick') else ''
        secs = ''
        vs = V.get(P['slug']) or []
        vbox = (f'<section class="rs" id="v"><h2>▶ {E(P["name"])} 영상 {len(vs)}개</h2><p class="s">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>'
                + pdk.video_cards(vs, P['vtag']) + '<p class="s" style="font-size:12.5px">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요. 조회수와 광고 수익은 원래 채널로 가요.</p></section>') if vs else ''
        for i, (h2, blocks) in enumerate(P['secs']):
            secs += f'<section class="rs" id="s{i + 1}"><h2>{E(h2)}</h2>' + ''.join(_blk(b) for b in blocks) + '</section>'
            if i == P.get('vafter', 1):
                secs += vbox; vbox = ''
        secs += vbox
        picks = ''
        if P.get('picks'):
            picks = (f'<section class="rs" id="buy"><h2>{E(P["name"])}에 필요한 물건</h2><p class="s">사기 전에 규격(크기·종류)을 먼저 확인하세요. 버튼을 누르면 쿠팡 검색 결과가 새 창으로 열려요.</p><div class="pk3">'
                     + ''.join(f'<div><b>{E(n)}</b><p>{E(w)}</p><a href="{E(cp(k))}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기</a></div>' for n, k, w in P['picks'])
                     + '</div><p class="aff">이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받아요. 수수료는 구매 가격에 더해지지 않아요.</p></section>')
        cost = ''
        _m = __import__('sys').modules.get('__main__')
        if _m is not None and hasattr(_m, 'diy_cost_html'):
            _off = P['slug'] in ('삼성-세탁기-에러코드', 'LG-세탁기-에러코드', '건조기-에러코드', '식기세척기-에러코드', '에어컨-에러코드', '냉장고-에러코드', '인덕션-에러코드')
            cost = _m.diy_cost_html(P['name'], [(n, k) for n, k, w in P.get('picks', [])], 'rs', _off)
        call = (f'<section class="rs" id="pro"><h2>이럴 땐 혼자 하지 말고 전문가에게</h2><ul class="ck">' + ''.join(f'<li>{E(c)}</li>' for c in P['call']) + '</ul>'
                + (f'<p class="s">{E(P["call_note"])}</p>' if P.get('call_note') else '') + '</section>') if P.get('call') else ''
        rel = [by[s] for s in P.get('rel', []) if s in by] + [G for G in PS if G['grp'] == P['grp'] and G is not P and G['slug'] not in P.get('rel', [])]
        rel_html = ('<section class="rs" id="more"><h2>함께 보면 좋은 혼자 고치기</h2><div class="rl">' + ''.join(f'<a href="{E(path_of(G))}">{E(G["name"])}</a>' for G in rel[:10])
                    + ''.join(f'<a href="{E(u)}">{E(t)}</a>' for u, t in P.get('ext', [])) + '</div></section>')
        faq = P['faq']
        inner = (f'<main class="in">{crumb}{fig}<section class="bh"><h1>{P["h1"]}</h1><p>{E(P["lead"])}</p>{kf}</section>'
                 + (f'<div class="wn">{P["warn"]}</div>' if P.get('warn') else '')
                 + secs + picks + cost + call
                 + '<section class="rs faq" id="f"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
                 + rel_html + (pdk.credits_html([(P['name'], ph)]) if ph else '')
                 + f'<p class="disc">{E(P.get("disc") or "일반적인 안내예요. 제품·차종·집 상태에 따라 방법이 다를 수 있으니 설명서를 함께 확인하고, 위험하다고 느껴지면 전문가를 부르세요. 내시간에는 제품을 직접 시험하지 않았어요.")} 2027년 1월 확인.</p></main>')
        ld = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]},
              {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': base + u} for i, (n, u) in enumerate([('홈', '/'), ('혼자 고치기', '/고치기/'), (P['name'], path)])]}]
        st = [b for _, bl in P['secs'] for b in bl if b[0] == 'steps']
        if st:
            ld.append({'@context': 'https://schema.org', '@type': 'HowTo', 'name': P['title'], 'description': P['desc'],
                       'step': [{'@type': 'HowToStep', 'name': t, 'text': d} for t, d in st[0][1]]})
        ms, me = tpl0.find('<main'), tpl0.find('</main>') + 7
        out = tpl0[:ms] + inner + tpl0[me:]
        for kk, v in {'{{TITLE}}': E(P['title'] + ' | 내시간에'), '{{DESC}}': E(P['desc']), '{{HEAD}}': head, '{{HOME}}': '/',
                      '<!--LD-->': ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)}.items():
            out = out.replace(kk, v)
        if vs or 'data-yt' in out:
            out = out.replace('</body>', pdk.VIDEO_JS + '</body>', 1)
        rt = '<div class="bx"><h3>한눈에</h3><dl class="kv">' + ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for b, a in P.get('quick', [])[:4]) + '</dl></div>' if P.get('quick') else ''
        write(path, pdk.unify(out, '/고치기/', side, rt))
        urls.append(path)
    return urls


def hub_html():
    """/고치기/ 첫 화면에 붙이는 새 상황 목록"""
    PS = pages()
    h = '<section class="card" id="more-fix"><h2>상황별로 더 자세히 · 영상과 함께</h2><p class="sub">교체 주기, 삼성·LG 가전 에러코드, 집에서 자주 고치는 것까지 순서·비용·영상을 한 페이지에 모았어요.</p>'
    for g, nm in GROUPS:
        xs = [P for P in PS if P['grp'] == g]
        if xs:
            h += (f'<h3 style="margin:14px 0 8px;font-size:16px;color:#FFD43B">{E(nm)}</h3><div style="display:flex;flex-wrap:wrap;gap:8px">'
                  + ''.join(f'<a href="{E(path_of(P))}" style="display:inline-flex;align-items:center;gap:6px;padding:7px 12px;border:1px solid #33333f;border-radius:10px;background:#1c1c26;color:#f6f6fa;text-decoration:none;font-size:14px">'
                            f'<span aria-hidden="true">{P["icon"]}</span>{E(P["name"])}</a>' for P in xs) + '</div>')
    if any(P['grp'] == 'appl' for P in PS):
        h += '<p class="sub" style="margin-top:12px">보일러 에러코드는 <a href="/고치기/보일러-에러코드/" style="color:#9cc3ff">경동나비엔·귀뚜라미·대성쎌틱·린나이 에러코드</a>에서 찾아보세요.</p>'
    return h + '</section>'


# 기존(검색 유입이 많은) 페이지 → 새 페이지로 가는 링크
LINKS_FROM = {
    '고치기/자동차-경고등': ['자동차-소모품-교체주기', '엔진오일-교환주기', '타이어-교체주기', '브레이크패드-교체'],
    '고치기/자동차-경고등/엔진오일-경고등': ['엔진오일-교환주기', '자동차-소모품-교체주기'],
    '고치기/자동차-경고등/엔진-경고등': ['엔진오일-교환주기', '자동차-소모품-교체주기'],
    '고치기/자동차-경고등/타이어-공기압-경고등': ['타이어-교체주기'],
    '고치기/자동차-경고등/브레이크-경고등': ['브레이크패드-교체', '자동차-소모품-교체주기'],
    '고치기/자동차-경고등/배터리-경고등': ['자동차-배터리-교체'],
    '고치기/차-배터리-방전': ['자동차-배터리-교체', '자동차-소모품-교체주기'],
    '고치기/와이퍼-교체': ['자동차-소모품-교체주기', '자동차-에어컨필터-교체', '타이어-교체주기'],
    '고치기/하수구-막힘': ['변기-막힘', '싱크대-막힘', '싱크대-냄새'],
    '고치기/세탁기-청소': ['삼성-세탁기-에러코드', 'LG-세탁기-에러코드', '건조기-에러코드'],
    '고치기/결로-곰팡이': ['곰팡이-제거', '타일-줄눈-보수'],
    '고치기/욕실-실리콘': ['타일-줄눈-보수', '곰팡이-제거'],
    '고치기/수도꼭지-물샘': ['싱크대-수전-교체', '변기-물이-안-차요'],
    '고치기/외풍-문풍지': ['방충망-보수-교체', '방문-손잡이-교체'],
    '고치기/도어락-배터리': ['방문-손잡이-교체'],
    '고치기/변기-막힘': ['비데-고장'],
    '고치기/싱크대-수전-교체': ['정수기-고장'],
    '고치기/누전-차단기': ['LED-전등-교체', '에어컨-에러코드', '인덕션-에러코드'],
    '고치기/보일러-에러코드': ['에어컨-에러코드', '삼성-세탁기-에러코드', 'LG-세탁기-에러코드'],
}


def inject(OUT):
    """사이트 전체 틀을 입힌 뒤: /고치기/ 첫 화면에 새 목록, 기존 인기 페이지에 관련 링크"""
    PS = {P['slug']: P for P in pages()}
    n = 0
    hp = os.path.join(OUT, '고치기', 'index.html')
    if os.path.exists(hp):
        t = open(hp, encoding='utf-8').read()
        if 'id="more-fix"' not in t:
            k = t.find('<section class="card" id="warn"')
            if k < 0:
                k = t.find('<div id="fixpage">')
            if k > 0:
                t = t[:k] + hub_html() + t[k:]
                open(hp, 'w', encoding='utf-8').write(t); n += 1
    for rel, slugs in LINKS_FROM.items():
        fp = os.path.join(OUT, rel, 'index.html')
        xs = [PS[s] for s in slugs if s in PS]
        if not xs or not os.path.exists(fp):
            continue
        t = open(fp, encoding='utf-8').read()
        if 'id="fixrel"' in t:
            continue
        box = ('<section class="card rs" id="fixrel"><h2>이것도 혼자 해 볼 수 있어요</h2><div style="display:flex;flex-wrap:wrap;gap:8px">'
               + ''.join(f'<a href="{E(path_of(P))}" style="padding:7px 12px;border:1px solid #33333f;border-radius:10px;background:#1c1c26;color:#f6f6fa;text-decoration:none;font-size:14px">{P["icon"]} {E(P["name"])}</a>' for P in xs)
               + '</div></section>')
        j = t.rfind('</main>')
        if j < 0:
            continue
        k = t.rfind('<section class="rs faq"', 0, j)
        k = k if k > 0 else t.rfind('<div id="faq">', 0, j)
        at = k if k > 0 else j
        open(fp, 'w', encoding='utf-8').write(t[:at] + box + t[at:]); n += 1
    try:   # 기존 페이지에 제조사별 칸 (tools/fix_rich_brand.py)
        from fix_rich_brand import EXTRA
    except ImportError:
        EXTRA = {}
    for rel, box in EXTRA.items():
        fp = os.path.join(OUT, rel, 'index.html')
        if not os.path.exists(fp):
            continue
        t = open(fp, encoding='utf-8').read()
        if 'id="brand"' in t:
            continue
        j = t.rfind('</main>')
        k = max(t.rfind('<div id="faq">', 0, j), t.rfind('<section class="rs faq"', 0, j), t.rfind('<section class="rs" id="other"', 0, j))
        at = k if k > 0 else j
        if at > 0:
            open(fp, 'w', encoding='utf-8').write(t[:at] + box + t[at:]); n += 1
    print('혼자 고치기 새 페이지 링크 붙임:', n)
