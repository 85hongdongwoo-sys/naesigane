"""업종×지역 페이지(/안내/·/음식점/·/병원/·/전문가/ <종류>/<시도-시군구>/) 정리 — 빌드 맨 끝에 실행
1) 그 지역에만 있는 정보 칸 '○○ 한눈에': 업체 수와 시·도 안 순위, 많은 동네·길 이름, 세부 종류, 가까운 지역(좌표로 잰 거리)과 큰 지역 링크
2) 업체 수가 5곳 미만이거나, 글이 같은 종류 다른 지역과 거의 같은 페이지는 sitemap.xml 에서 빼요 (페이지·색인 허용은 그대로, noindex 안 함)
3) 빼기 전·후 사이트맵 수를 out/sitemap_trim.json 에 남겨요"""
import os, re, json, math, html as _h, collections
from urllib.parse import quote, unquote

E = lambda s: _h.escape(str(s), quote=True)
CATS = ('안내', '음식점', '병원', '전문가')
DONG = re.compile(r'(동|읍|면|가|리)$')
LABEL = {'음식점': '가게', '병원': '병원', '전문가': '사무소', '안내': '업체'}


def _km(a, b):
    la1, lo1 = map(math.radians, a); la2, lo2 = map(math.radians, b)
    return 6371 * 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))


def _text(m):
    m = re.sub(r'<script.*?</script>|<style.*?</style>', '', m, flags=re.S)
    m = re.sub(r'<article class="shop".*?</article>', '', m, flags=re.S)
    return re.sub(r'\s+', ' ', _h.unescape(re.sub(r'<[^>]+>', ' ', m)))


def run(OUT):
    pages = {}
    for cat in CATS:
        base = os.path.join(OUT, cat)
        if not os.path.isdir(base):
            continue
        for typ in os.listdir(base):
            d = os.path.join(base, typ)
            if not os.path.isdir(d):
                continue
            for reg in os.listdir(d):
                fp = os.path.join(d, reg, 'index.html')
                if '-' not in reg or not os.path.exists(fp):
                    continue
                s = open(fp, encoding='utf-8').read()
                ms, me = s.find('<main'), s.rfind('</main>')
                m = s[ms:me]
                cards = re.findall(r'<article class="shop".*?</article>', m, re.S)
                pts, dongs, subs, roads = [], collections.Counter(), collections.Counter(), collections.Counter()
                for c in cards:
                    ll = re.search(r'data-lat="([\d.]+)" data-lng="([\d.]+)"', c)
                    if ll:
                        pts.append((float(ll.group(1)), float(ll.group(2))))
                    for ch in re.findall(r'<span class="chip">([^<]+)</span>', c):
                        ch = _h.unescape(ch)
                        (dongs if DONG.search(ch) else subs)[ch] += 1
                    a = re.search(r'<p class="addr">([^<]*)</p>', c)
                    if a:
                        w = [x for x in _h.unescape(a.group(1)).split() if re.search(r'(로|길)$', x)]
                        if w:
                            roads[w[-1]] += 1
                sido, gu = reg.split('-', 1)
                tm = re.search(r'<title>[^<]*?([\d,]+)곳', s)
                pages[(cat, typ, reg)] = dict(fp=fp, n=len(cards), tn=int(tm.group(1).replace(',', '')) if tm else len(cards), pts=pts, dongs=dongs, subs=subs, roads=roads, sido=sido, gu=gu.replace('-', ' '),
                                              c=(sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) if pts else None)
    # 같은 종류 안 시·도별 순위
    grp = collections.defaultdict(list)
    for k, v in pages.items():
        grp[(k[0], k[1], v['sido'])].append((v['n'], k))
    done = 0
    for (cat, typ, reg), v in pages.items():
        s = open(v['fp'], encoding='utf-8').read()
        if 'class="ru-box"' in s:
            continue
        sib = sorted(grp[(cat, typ, v['sido'])], key=lambda z: -z[0])
        rank = next(i for i, (_, k) in enumerate(sib) if k == (cat, typ, reg)) + 1
        tname = typ.replace('-', '·')
        lab = LABEL[cat]
        li = [f'{E(v["sido"])} {len(sib)}개 시·군·구 가운데 {E(tname)} 수가 <b>{rank}번째로 많아요</b> ({v["n"]}곳 확인).']
        if v['dongs']:
            li.append('많은 동네: ' + ', '.join(f'{E(d)} {n}곳' for d, n in v['dongs'].most_common(4)) + '.')
        if len(v['roads']) >= 2:
            li.append('많이 모인 길: ' + ', '.join(f'{E(r)} {n}곳' for r, n in v['roads'].most_common(3)) + '.')
        if len(v['subs']) >= 2:
            li.append('세부 종류: ' + ', '.join(f'{E(x)} {n}곳' for x, n in v['subs'].most_common(4)) + '.')
        near = []
        if v['c']:
            for (_, k) in sib:
                o = pages[k]
                if k != (cat, typ, reg) and o['c']:
                    near.append((_km(v['c'], o['c']), k))
            near.sort()
        if near:
            li.append('가까운 지역: ' + ', '.join(f'<a href="/{quote(k[0])}/{quote(k[1])}/{quote(k[2])}/">{E(pages[k]["gu"])}</a> (약 {d:.0f}km, {pages[k]["n"]}곳)' for d, k in near[:3]) + '.')
        big = sib[0][1]
        if big != (cat, typ, reg):
            li.append(f'{E(v["sido"])}에서 {E(tname)}이(가) 가장 많은 곳은 <a href="/{quote(big[0])}/{quote(big[1])}/{quote(big[2])}/">{E(pages[big]["gu"])}</a>({pages[big]["n"]}곳)예요.')
        box = (f'<section class="card ru-box"><h2>{E(v["gu"])} {E(tname)} 한눈에</h2><ul class="plain" style="line-height:1.7">' + ''.join(f'<li>{x}</li>' for x in li) + '</ul>'
               '<p class="muted" style="font-size:12.5px">공공데이터 목록을 세어 만든 정보예요. 목록 순서는 추천 순위가 아니에요.</p></section>')
        # 주소가 도로명만이면 시·도·시·군·구를 붙여 한 줄로
        pre = f'{v["sido"]} {v["gu"]} '
        s = re.sub(r'<p class="addr">([^<]*)</p>', lambda mm: f'<p class="addr">{mm.group(1) if mm.group(1).startswith(v["sido"]) else E(pre) + mm.group(1)}</p>', s)
        ms = s.find('<main')
        k = s.find('class="bz-note"', ms)
        k = s.find('</p>', k) + 4 if k > 0 else s.find('</section>', ms) + len('</section>')
        s = s[:k] + box + s[k:]
        open(v['fp'], 'w', encoding='utf-8').write(s)
        done += 1
    # 같은 종류 페이지끼리 겹치는 문장 비율 (5어절 묶음이 그 종류 페이지 절반 넘게 나오면 '틀 문장')
    share = {}
    bytype = collections.defaultdict(list)
    for k in pages:
        bytype[(k[0], k[1])].append(k)
    for t, ks in bytype.items():
        sh = {}
        for k in ks:
            s = open(pages[k]['fp'], encoding='utf-8').read()
            w = _text(s[s.find('<main'):s.rfind('</main>')]).split()
            sh[k] = set(' '.join(w[i:i + 5]) for i in range(max(0, len(w) - 4)))
        cnt = collections.Counter(x for k in ks for x in sh[k])
        lim = max(2, len(ks) * 0.5)
        for k in ks:
            share[k] = (sum(1 for x in sh[k] if cnt[x] >= lim) / len(sh[k])) if sh[k] else 1
    # 사이트맵에서 빼기
    smp = os.path.join(OUT, 'sitemap.xml')
    sm = open(smp, encoding='utf-8').read()
    locs = re.findall(r'<url><loc>([^<]+)</loc>.*?</url>\n?', sm)
    def cat_of(u):
        p = unquote(u).split('naesigane.co.kr', 1)[-1].strip('/').split('/')
        return p[0] if p else ''
    before = collections.Counter(cat_of(u) for u in locs)
    drop, why = set(), collections.Counter()
    for k, v in pages.items():
        url = '/' + '/'.join(quote(x) for x in k) + '/'
        if v['n'] < 5:
            drop.add(url); why[(k[0], '5곳 미만')] += 1
        elif k[0] == '음식점' and (v['tn'] < 30 or share.get(k, 0) >= 0.6):   # 음식점은 가게가 충분하고 틀 문장이 적은 곳만
            drop.add(url); why[(k[0], '30곳 미만 또는 글이 비슷함')] += 1
        elif share.get(k, 0) > 0.7 or (share.get(k, 0) >= 0.6 and v['n'] < 10):
            drop.add(url); why[(k[0], '글이 거의 같음')] += 1
    def keep(mm):
        u = mm.group(1).split('naesigane.co.kr', 1)[-1]
        return '' if u in drop else mm.group(0)
    sm2 = re.sub(r'<url><loc>([^<]+)</loc>.*?</url>\n?', keep, sm)
    open(smp, 'w', encoding='utf-8').write(sm2)
    after = collections.Counter(cat_of(u) for u in re.findall(r'<loc>([^<]+)</loc>', sm2))
    rep = {'before': sum(before.values()), 'after': sum(after.values()), 'by_cat': {c: [before[c], after[c]] for c in CATS},
           'why': {f'{a}:{b}': n for (a, b), n in why.items()}, 'share_hist': collections.Counter(f'{int(x * 10) / 10:.1f}' for x in share.values())}
    os.makedirs(os.path.join(os.path.dirname(OUT), 'out'), exist_ok=True)
    json.dump(rep, open(os.path.join(os.path.dirname(OUT), 'out', 'sitemap_trim.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('지역 페이지 한눈에 칸:', done, '· 사이트맵', rep['before'], '→', rep['after'], rep['by_cat'], rep['why'])
    return rep
