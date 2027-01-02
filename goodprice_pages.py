"""착한가격업소 페이지 — 행정안전부 '착한가격업소 등록현황'(공공데이터포털, 이용허락범위 제한 없음)
- /착한가격업소/                 : 전국 시·도별 목록 + 메뉴별 최저가
- /착한가격업소/<시도>-<시군구>/  : 동네 착한가격 가게와 메뉴 가격 (뽐뿌식 한 줄 목록, 업종 거르기)
- /착한가격업소/메뉴/<메뉴>/      : 메뉴(짜장면·김치찌개·커트…) 전국 최저가 순위와 지역별 최저가
data/goodprice.csv 가 없으면 아무 페이지도 만들지 않아요 (tools/goodprice_fetch.py 가 빌드 때 받아요).
"""
import csv, io, json, os, re, statistics

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'data', 'goodprice.csv')

SIDO_SHORT = {'서울특별시': '서울', '부산광역시': '부산', '대구광역시': '대구', '인천광역시': '인천', '광주광역시': '광주', '대전광역시': '대전',
              '울산광역시': '울산', '세종특별자치시': '세종', '경기도': '경기', '강원특별자치도': '강원', '충청북도': '충북', '충청남도': '충남',
              '전북특별자치도': '전북', '전라남도': '전남', '전남광주통합특별시': '전남광주', '경상북도': '경북', '경상남도': '경남', '제주특별자치도': '제주'}
SIDO_ORDER = list(SIDO_SHORT)

# 메뉴 이름 묶기 (먼저 맞는 것)
MENUS = [
    ('짜장면', r'짜장|자장'), ('짬뽕', r'짬뽕'), ('김치찌개', r'김치\s*찌[개게]'), ('된장찌개', r'된장\s*찌[개게]'),
    ('순두부찌개', r'순두부'), ('칼국수', r'칼국수'), ('국수', r'국수'), ('김밥', r'김밥'), ('라면', r'라면'), ('냉면', r'냉면'),
    ('돈가스', r'돈[가까]스'), ('백반·정식', r'백반|정식|한상'), ('국밥', r'국밥|해장국'), ('삼겹살', r'삼겹'),
    ('아메리카노', r'아메리카노'), ('커트·이발', r'커트|컷트|이발|컷$'), ('파마', r'파마|펌'), ('염색', r'염색'),
    ('목욕', r'목욕|입욕|사우나'), ('세탁', r'세탁|드라이'),
]
MENU_RE = [(n, re.compile(p)) for n, p in MENUS]
MENU_SLUG = {n: n.replace('·', '-') for n, _ in MENUS}

# 거르기 버튼 (업종1 → 묶음)
GROUPS = [('한식', {'한식'}), ('중식', {'중식'}), ('양식·일식', {'양식', '일식'}), ('카페·빵', {'베이커리', '기타요식업'}),
          ('미용·이발', {'미용업', '이용업'}), ('세탁', {'세탁업'}), ('목욕·숙박', {'목욕업', '숙박업'}), ('기타', {'기타비요식업'})]
G_OF = {k: g for g, ks in GROUPS for k in ks}

def menu_of(item):
    for n, rx in MENU_RE:
        if rx.search(item):
            return n
    return None

def won(v):
    return f'{int(v):,}원'

def load():
    if not os.path.exists(SRC):
        return []
    t = open(SRC, encoding='utf-8').read()
    rows = []
    for r in csv.reader(io.StringIO(t)):
        if len(r) < 9 or r[0] in ('광역', '') or not r[5].strip():
            continue
        sido, sgg = r[0].strip(), r[1].strip()
        if sido not in SIDO_SHORT:
            continue
        menus = []
        for k in range(4):
            i = 9 + k * 2
            if i + 1 < len(r) and r[i].strip():
                try:
                    p = int(float(re.sub(r'[^\d.]', '', r[i + 1]) or 0))
                except ValueError:
                    p = 0
                if p > 0:
                    menus.append((r[i].strip(), p))
        rows.append({'sido': sido, 'sgg': sgg, 'kind': r[2].strip(), 'c1': r[3].strip(), 'c2': r[4].strip().replace('_', '·'),
                     'name': re.sub(r'\s+', ' ', r[5]).strip(), 'addr': re.sub(r'\s+', ' ', r[6]).strip(), 'menus': menus})
    return rows

_PH_SRC = os.path.join(ROOT, 'data', 'goodprice_phone.json')
PHONE_META = {}


def _norm(t):
    return re.sub(r"[\s·.,\-_'\"]", '', re.sub(r'\(.*?\)|\[.*?\]', '', t or '')).lower()


def attach_phones(rows):
    """지자체가 올린 착한가격업소 파일의 전화번호를 업소명 + 주소로 맞춰 붙여요 (둘 다 맞을 때만, 한 곳만 맞을 때만)."""
    try:
        D = json.load(open(_PH_SRC, encoding='utf-8'))
    except Exception:
        return 0
    PHONE_META.update({'date': D.get('_fetched', ''), 'n_src': len(D.get('_src', {}))})
    by = {}
    for i, x in enumerate(rows):
        by.setdefault(_norm(x['name']), []).append(i)
    src = D.get('_src', {})
    n = 0
    for name, addr, tel, pk in D.get('rows', []):
        c = by.get(_norm(name))
        if not c:
            continue
        la = (addr or '') + ' ' + src.get(pk, '')
        pick = [i for i in c if rows[i]['sgg'] in la or sum(1 for t in rows[i]['addr'].split()[1:4] if len(t) > 1 and t in la) >= 2]
        if len(pick) == 1 and not rows[pick[0]].get('tel'):
            rows[pick[0]]['tel'] = tel; n += 1
    PHONE_META['n'] = n
    return n


def build_goodprice(H):
    E, url_path, page, write = H['E'], H['url_path'], H['page'], H['write']
    rows = load()
    attach_phones(rows)
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location('biz_photos', os.path.join(ROOT, 'tools', 'biz_photos.py')); BP = _iu.module_from_spec(_sp); _sp.loader.exec_module(BP)
    if not rows:
        print('착한가격업소: 데이터 없음 (준비 중 페이지만)')
        p = url_path('착한가격업소')
        write(p, page('착한가격업소 - 준비 중 | 내시간에', '착한가격업소 동네별 메뉴 가격을 준비하고 있어요.', p,
                      '<div class="dl pp-home"><div class="pph"><h1>착한가격업소 · 준비 중</h1></div><section class="ppb"><p style="padding:14px">동네별 착한가격 가게와 메뉴 가격을 곧 올려 드려요. '
                      f'그동안 <a href="{E(url_path("우리동네"))}">우리동네 업체</a>를 이용해 주세요.</p></section></div>', noindex=True))
        return []
    urls = []
    by = {}
    for x in rows:
        by.setdefault((x['sido'], x['sgg']), []).append(x)
    reg_slug = lambda s, g: f'{s}-{g}'.replace(' ', '-')
    reg_url = lambda s, g: url_path('착한가격업소', reg_slug(s, g))
    menu_url = lambda n: url_path('착한가격업소', '메뉴', MENU_SLUG[n])
    short = lambda s, g: f'{SIDO_SHORT[s]} {g}'
    # 메뉴별 모으기
    M = {}
    for x in rows:
        for it, p in x['menus']:
            n = menu_of(it)
            if n:
                M.setdefault(n, []).append((p, it, x))
    TOT = len(rows)

    def map_link(x):
        q = x['name'] + ' ' + ' '.join(x['addr'].split()[:3])
        return 'https://map.naver.com/p/search/' + __import__('urllib.parse').parse.quote(q)

    def pkey(x):
        for it, _p in x['menus']:
            n = menu_of(it)
            if n and BP.get('m:' + n):
                return 'm:' + n
        return 'g:' + G_OF.get(x['c1'], '기타')

    def row_html(x, extra=''):
        g = G_OF.get(x['c1'], '기타')
        mm = ' · '.join(f'{E(it)} <b>{won(p)}</b>' for it, p in x['menus']) or '메뉴 정보 없음'
        tel = x.get('tel')
        tl = (f'<div class="gp-tel">☎ <a href="tel:{E(re.sub(r"[^0-9]", "", tel))}">{E(tel)}</a></div>') if tel else ''
        return (f'<li class="gp-r" data-g="{E(g)}">{BP.thumb(pkey(x))}<div class="gp-t"><b class="ml">[{E(x["c2"] or x["c1"])}]</b> <span class="gp-n">{E(x["name"])}</span>{extra}</div>'
                f'<div class="gp-m">{mm}</div><div class="gp-a">{E(x["addr"])}</div>{tl}<div class="gp-a"><a href="{E(map_link(x))}" target="_blank" rel="noopener">지도에서 보기</a></div></li>')

    def lb_ld(L):
        items = [{'@type': 'LocalBusiness', 'name': x['name'], 'address': {'@type': 'PostalAddress', 'streetAddress': x['addr'], 'addressRegion': x['sido'], 'addressLocality': x['sgg'], 'addressCountry': 'KR'},
                  'telephone': x['tel']} for x in L if x.get('tel')][:40]
        return {'@context': 'https://schema.org', '@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'item': it} for i, it in enumerate(items)]} if items else None

    CSS = BP.CSS + ('<style>.gp-r{display:block!important;padding:9px 12px!important;overflow:hidden}.gp-tel{margin-top:3px;font-size:14px}.gp-tel a{color:#7fd1ff;font-weight:600;text-decoration:none;white-space:nowrap}.gp-t{font-size:14px}.gp-n{font-weight:700}.gp-m{margin-top:2px;font-size:13.5px;color:#3A3F5C}'
           '.gp-m b{color:#D9302C}.gp-a{margin-top:2px;font-size:12px;color:#8A8EA8}.gp-a a{color:#2E3192}'
           '.gp-f{display:flex;flex-wrap:wrap;gap:4px;padding:8px 12px;border-bottom:1px solid #EEEFF4}.gp-f button{min-height:28px;padding:3px 10px;border:1px solid #DADCE6;border-radius:2px;background:#fff;font:inherit;font-size:12.5px;cursor:pointer}'
           '.gp-f button.on{background:#2E3192;border-color:#2E3192;color:#fff}.gp-tb{width:100%;border-collapse:collapse;font-size:13.5px}.gp-tb th,.gp-tb td{padding:7px 12px;border-bottom:1px solid #EEEFF4;text-align:left}'
           '.gp-tb th{background:#FBFBFD;font-weight:600;color:#5A5E80;font-size:12.5px}.gp-tb td.p{color:#D9302C;font-weight:700;white-space:nowrap}.gp-tb a{color:#1F2340}'
           '.gp-lead{padding:10px 14px;font-size:13.5px;line-height:1.7;color:#3A3F5C;margin:0}.gp-sum{display:flex;flex-wrap:wrap;gap:6px;padding:0 14px 12px}.gp-sum span{padding:3px 8px;border-radius:2px;background:#F1F2F8;font-size:12.5px}'
           '.gp-reg{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));border-top:1px solid #EEEFF4}.gp-reg a{padding:8px 12px;border-right:1px solid #EEEFF4;border-bottom:1px solid #EEEFF4;font-size:13px;color:#1F2340;text-decoration:none}'
           '.gp-reg a:hover{background:#F6F7FD}.gp-reg small{color:#8A8EA8;margin-left:4px}.gp-note{font-size:12px;color:#8A8EA8;margin:10px 2px}</style>')
    FJS = ('<script>(function(){var b=[].slice.call(document.querySelectorAll(".gp-f button"));b.forEach(function(x){x.onclick=function(){b.forEach(function(y){y.classList.toggle("on",y===x)});'
           'var g=x.getAttribute("data-g");document.querySelectorAll(".gp-r").forEach(function(r){r.hidden=!(g==="all"||r.getAttribute("data-g")===g)})}})})()</script>')
    SRC_NOTE = ('<p class="gp-note">자료: 공공데이터포털 「행정안전부_착한가격업소 등록현황」(분기마다 갱신, 이용 제한 없음). '
                + (f'전화번호는 시·도·시·군·구가 공공데이터포털에 올린 착한가격업소 자료 {PHONE_META.get("n_src", 0)}개에서 업소명·주소가 맞는 곳만 붙였어요({PHONE_META.get("date", "")} 받음). 번호가 없는 가게는 지도에서 확인해 주세요. ' if PHONE_META.get('n') else '')
                + '정보가 바뀌었을 수 있으니 가기 전에 전화로 확인해 주세요. '
                f'정보가 다르면 <a href="{E(url_path("정보-수정-삭제-요청"))}">수정·삭제 요청</a>을 보내 주세요.</p>')
    FAQ = [('착한가격업소가 뭐예요?', '행정안전부와 지자체가 지역 평균보다 값이 저렴하고 위생·서비스가 좋은 가게를 골라 지정한 곳이에요. 식당·미용실·이발소·세탁소·목욕탕 등이 있어요.'),
           ('가격은 언제 기준이에요?', '공공데이터포털에 올라온 행정안전부 자료(분기마다 갱신)를 그대로 옮겼어요. 가게 사정으로 바뀌었을 수 있으니 가기 전에 확인해 주세요.'),
           ('착한가격업소는 어떻게 지정돼요?', '가게가 시·군·구청에 신청하면 가격, 위생, 서비스 등을 심사해 지정해요. 지정된 가게에는 문 앞에 착한가격업소 표찰이 붙어 있어요.'),
           ('우리 가게 정보가 틀려요.', '아래 수정·삭제 요청으로 알려 주시면 확인해서 고쳐 드려요. 공공데이터 원본은 해당 시·군·구청에서 고칠 수 있어요.')]

    def gp_page(title, desc, path, body, crumbs, L=None):
        ld = [H['faq_ld'](FAQ)] + ([lb_ld(L)] if L and lb_ld(L) else [])
        return page(title, desc, path, '<div class="dl pp-home">' + body + '</div>', crumbs=crumbs, jsonld=ld, extra_head=CSS, scripts=FJS)

    def box(title, inner, more=None, sub=''):
        return (f'<section class="ppb"><div class="ppbh"><h2>{title}</h2>' + (f'<span class="pps">{sub}</span>' if sub else '')
                + (f'<a href="{E(more[1])}">{E(more[0])} ›</a>' if more else '') + f'</div>{inner}</section>')

    # ---- 동네 페이지
    for (s, g), L in by.items():
        L.sort(key=lambda x: (G_OF.get(x['c1'], '기타') != '한식', min([p for _, p in x['menus']] or [10 ** 9])))
        nm = short(s, g)
        cnt = {}
        for x in L:
            k = G_OF.get(x['c1'], '기타'); cnt[k] = cnt.get(k, 0) + 1
        best = []
        for n, _ in MENUS:
            c = [(p, it, x) for x in L for it, p in x['menus'] if menu_of(it) == n]
            if c:
                p, it, x = min(c, key=lambda z: z[0])
                best.append((n, p, it, x, len(c)))
        btab = ('<table class="gp-tb"><thead><tr><th>메뉴</th><th>가장 저렴한 곳</th><th>가격</th></tr></thead><tbody>'
                + ''.join(f'<tr><td><a href="{E(menu_url(n))}">{E(n)}</a></td><td>{E(x["name"])} <small style="color:#8A8EA8">({E(it)})</small></td><td class="p">{won(p)}</td></tr>' for n, p, it, x, k in best[:14])
                + '</tbody></table>') if best else ''
        chips = '<div class="gp-f" role="group" aria-label="업종 거르기"><button type="button" class="on" data-g="all">전체 ' + str(len(L)) + '</button>' + ''.join(
            f'<button type="button" data-g="{E(gn)}">{E(gn)} {cnt[gn]}</button>' for gn, _ in GROUPS if cnt.get(gn)) + '</div>'
        sibs = sorted([(gg, len(v)) for (ss, gg), v in by.items() if ss == s and gg != g], key=lambda z: -z[1])[:24]
        _top = ', '.join(f'{n} {won(p)}' for n, p, it, x, k in best[:3])
        _tk = max(cnt, key=lambda k: cnt[k]) if cnt else '한식'
        _ntel = sum(1 for x in L if x.get('tel'))
        body = (f'<div class="pph"><h1>{E(nm)} 착한가격업소 {len(L)}곳</h1><span>메뉴·가격·주소·전화 · 행정안전부 지정</span></div>'
                + BP.hero('g:' + _tk, '이 동네에 많은 업종을 보여 주는 사진이에요. 실제 가게 사진이 아니에요.')
                + box('이 동네 착한가격 가게는', f'<p class="gp-lead">{E(nm)}에는 행정안전부·지자체가 지정한 착한가격업소가 <b>{len(L)}곳</b> 있어요.'
                      + (f' 이 동네 최저가는 {E(_top)}이에요.' if _top else '') + (f' 전화번호가 공개된 곳은 {_ntel}곳이에요.' if _ntel else '') + ' 업종 버튼으로 거르고, 지도 버튼으로 바로 위치를 볼 수 있어요.</p>'
                      + '<div class="gp-sum">' + ''.join(f'<span>{E(k)} {v}곳</span>' for k, v in sorted(cnt.items(), key=lambda z: -z[1])) + '</div>')
                + (box('메뉴별 이 동네 최저가', btab, sub='누르면 전국 순위') if btab else '')
                + box(f'{E(nm)} 착한가격업소 목록', chips + '<ol class="pp-rows">' + ''.join(row_html(x) for x in L) + '</ol>')
                + (box(f'{E(SIDO_SHORT[s])} 다른 동네', '<div class="gp-reg">' + ''.join(f'<a href="{E(reg_url(s, gg))}">{E(gg)}<small>{n}</small></a>' for gg, n in sibs) + '</div>',
                       more=('전국 보기', url_path('착한가격업소'))) if sibs else '')
                + H['faq_html'](FAQ) + SRC_NOTE)
        p = reg_url(s, g)
        write(p, gp_page(f'{nm} 착한가격업소 {len(L)}곳 - 메뉴 가격·위치 한눈에 | 내시간에',
                         f'{nm} 착한가격업소 {len(L)}곳의 메뉴와 가격, 주소를 모았어요.' + (f' 최저가: {_top}.' if _top else '') + ' 식당·미용실·이발소·세탁소까지 업종별로 볼 수 있어요.',
                         p, body + BP.credits(['g:' + _tk] + [pkey(x) for x in L]), [('내시간에', '/'), ('착한가격업소', url_path('착한가격업소')), (nm, p)], L))
        urls.append(p)

    # ---- 메뉴 페이지
    for n, _ in MENUS:
        c = sorted(M.get(n, []), key=lambda z: z[0])
        if len(c) < 5:
            continue
        ps = [z[0] for z in c]
        med = int(statistics.median(ps))
        rr = {}
        for p_, it, x in c:
            k = (x['sido'], x['sgg'])
            if k not in rr or p_ < rr[k][0]:
                rr[k] = (p_, it, x)
        rtab = ('<table class="gp-tb"><thead><tr><th>지역</th><th>가장 저렴한 곳</th><th>가격</th></tr></thead><tbody>'
                + ''.join(f'<tr><td><a href="{E(reg_url(*k))}">{E(short(*k))}</a></td><td>{E(x["name"])} <small style="color:#8A8EA8">({E(it)})</small></td><td class="p">{won(p_)}</td></tr>'
                          for k, (p_, it, x) in sorted(rr.items(), key=lambda z: (SIDO_ORDER.index(z[0][0]), z[1][0])))
                + '</tbody></table>')
        top = '<ol class="pp-rows">' + ''.join(row_html(x, f' <span class="pc" style="color:#D9302C;font-weight:700">{E(it)} {won(p_)}</span> <span class="mt" style="font-size:12px;color:#8A8EA8">{E(short(x["sido"], x["sgg"]))}</span>')
                                               for p_, it, x in c[:50]) + '</ol>'
        body = (f'<div class="pph"><h1>{E(n)} 싼 집 · 전국 착한가격업소 {len(c)}곳</h1><span>가운데 값 {won(med)} · 가장 저렴한 곳 {won(ps[0])}</span></div>'
                + BP.hero('m:' + n, f'{n}을(를) 보여 주는 사진이에요. 실제 가게 음식 사진이 아니에요.')
                + box(f'{E(n)} 가격은 얼마쯤?', f'<p class="gp-lead">전국 착한가격업소의 {E(n)} 가격은 가장 저렴한 곳 <b>{won(ps[0])}</b>, 가운데 값 <b>{won(med)}</b>이에요. '
                      f'{len(rr)}개 시·군·구에 {E(n)} 착한가격 가게가 있어요. 아래에서 가장 저렴한 순서와 우리 동네 최저가를 볼 수 있어요.</p>')
                + box(f'{E(n)} 전국 최저가 50곳', top)
                + box(f'지역별 {E(n)} 최저가', rtab)
                + box('다른 메뉴', '<div class="pp-tags">' + ''.join(f'<a href="{E(menu_url(m))}">{E(m)}</a>' for m, _ in MENUS if m != n and len(M.get(m, [])) >= 5) + '</div>')
                + H['faq_html'](FAQ) + SRC_NOTE)
        p = menu_url(n)
        write(p, gp_page(f'{n} 싼 집 전국 착한가격업소 {len(c)}곳 - 가장 싼 {won(ps[0])} | 내시간에',
                         f'전국 착한가격업소 {n} 가격: 가장 저렴한 곳 {won(ps[0])}, 가운데 값 {won(med)}. {len(rr)}개 지역의 {n} 최저가 가게와 주소를 모았어요.',
                         p, body + BP.credits(['m:' + n] + [pkey(x) for _p, _i, x in c[:50]]), [('내시간에', '/'), ('착한가격업소', url_path('착한가격업소')), (n, p)], [x for _p, _i, x in c[:50]]))
        urls.append(p)

    # ---- 전국 첫 페이지
    msum = []
    for n, _ in MENUS:
        c = M.get(n, [])
        if len(c) >= 5:
            msum.append((n, min(z[0] for z in c), int(statistics.median([z[0] for z in c])), len(c)))
    mtab = ('<table class="gp-tb"><thead><tr><th>메뉴</th><th>가장 저렴한 곳</th><th>가운데 값</th><th>가게 수</th></tr></thead><tbody>'
            + ''.join(f'<tr><td><a href="{E(menu_url(n))}">{E(n)}</a></td><td class="p">{won(lo)}</td><td>{won(md)}</td><td>{k:,}</td></tr>' for n, lo, md, k in msum) + '</tbody></table>')
    sido_html = ''
    for s in SIDO_ORDER:
        gs = sorted([(g, len(v)) for (ss, g), v in by.items() if ss == s], key=lambda z: z[0])
        if gs:
            sido_html += box(f'{E(s)} <small>{sum(n for _, n in gs):,}곳</small>', '<div class="gp-reg">' + ''.join(f'<a href="{E(reg_url(s, g))}">{E(g)}<small>{n}</small></a>' for g, n in gs) + '</div>')
    body = (f'<div class="pph"><h1>착한가격업소 전국 {TOT:,}곳 · 우리 동네 싼 가게</h1><span>행정안전부 지정 · 메뉴 가격까지</span></div>'
            + box('착한가격업소란?', f'<p class="gp-lead">착한가격업소는 지역 평균보다 값이 저렴하면서 위생·서비스가 좋은 가게를 행정안전부와 지자체가 골라 지정한 곳이에요. '
                  f'전국 {TOT:,}곳의 메뉴와 가격을 동네별로 모았어요. 짜장면·김치찌개·커트처럼 메뉴별로 가장 저렴한 곳도 찾아볼 수 있어요.</p>')
            + box('메뉴별 전국 최저가', mtab, sub='누르면 가장 저렴한 순서')
            + sido_html + H['faq_html'](FAQ) + SRC_NOTE)
    p = url_path('착한가격업소')
    write(p, gp_page(f'착한가격업소 전국 {TOT:,}곳 - 동네별 메뉴 가격·위치 | 내시간에',
                     f'행정안전부 지정 착한가격업소 전국 {TOT:,}곳을 시·군·구별로 모았어요. 짜장면·김치찌개·칼국수·커트 등 메뉴별 최저가와 주소를 한눈에 볼 수 있어요.',
                     p, body, [('내시간에', '/'), ('착한가격업소', p)]))
    urls.append(p)
    print(f'착한가격업소: {TOT}곳 / 동네 {len(by)}쪽 / 메뉴 {len(msum)}쪽')
    return urls
