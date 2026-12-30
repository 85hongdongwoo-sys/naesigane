"""유사도 5% 미만 페이지만 검색에 남긴다 (배포 마지막 단계).
data-sim 브랜치 sim.json 의 keep 목록(이미 남긴 페이지 모두와 겹침 5% 미만)에 없는 페이지는
robots noindex,follow + hl-sim-hold 표시를 달고, sitemap*.xml·rss.xml 에서 뺀다.
다음 유사도 측정 때 hl-sim-hold 페이지도 다시 재므로, 고쳐서 5% 미만이 되면 자동으로 풀린다.
사용: python3 build/patch_simgate.py _site sim.json"""
import json, os, re, sys, urllib.parse
root, simf = sys.argv[1], sys.argv[2]
B = 'https://naesigane.co.kr'
try:
    d = json.load(open(simf, encoding='utf-8'))
    keep = {urllib.parse.unquote(u) for u in d['keep']}
except Exception as e:
    print('simgate: no keep list, skipped', e); sys.exit(0)
if len(keep) < 50:
    print('simgate: keep list too small, skipped'); sys.exit(0)
# 자료가 페이지마다 다른 곳은 유사도와 상관없이 검색에 남긴다 (2026-12-26)
#  - 수익 페이지(고치기·진단·정보·핫딜 품목·여행·카테고리·직구·생필품·먹거리)
#  - 목록 페이지는 제목의 'N곳'이 충분할 때만: 음식점·정비소 20곳+, 착한가격업소 5곳+
REV = ('/고치기/', '/진단/', '/정보/', '/여행/', '/카테고리/', '/아마존/', '/알리/', '/생필품/', '/먹거리/', '/미국차-순정부품/', '/비교/', '/메뉴추천/', '/키워드/')
CNT = re.compile(r'<title>[^<]*?([\d,]+)곳')
def exempt(u, s):
    if 'name="hl-index"' in s[:8000]:   # 가격 기록이 7일 넘게 쌓인 상품 페이지 = 페이지마다 숫자가 다름
        return True
    if u.startswith(REV) or (u.startswith('/핫딜/') and u.count('/') == 3):
        return True
    m = CNT.search(s)
    n = int(m.group(1).replace(',', '')) if m else 0
    if u.startswith('/착한가격업소/'):
        return n >= 5
    if u.startswith(('/음식점/', '/자동차정비/')):
        return n >= 20
    return False
exempted = 0
ROB = re.compile(r'<meta\s+name=["\'](robots|googlebot)["\'][^>]*>\s*', re.I)
held = 0; kept = 0
for dd, _, fs in os.walk(root):
    rel0 = os.path.relpath(dd, root).split(os.sep)[0]
    if rel0 in ('assets', 'widget', 'embed', '.well-known'):
        continue
    for fn in fs:
        if not fn.endswith('.html') or fn == '404.html':
            continue
        f = os.path.join(dd, fn)
        rel = '/' + os.path.relpath(f, root).replace(os.sep, '/')
        u = rel[:-10] if rel.endswith('/index.html') else rel
        s = open(f, encoding='utf-8', errors='ignore').read()
        if 'http-equiv="refresh"' in s.lower() or '<head' not in s:
            continue
        if u in keep or rel in keep:
            kept += 1; continue
        if exempt(u, s):
            keep.add(u); kept += 1; exempted += 1; continue
        s2 = ROB.sub('', s)
        s2 = re.sub(r'(<head[^>]*>)', r'\1<meta name="robots" content="noindex,follow"><meta name="hl-sim-hold" content="1">', s2, count=1)
        open(f, 'w', encoding='utf-8').write(s2); held += 1
def keep_url(loc):
    p = urllib.parse.unquote(loc[len(B):] if loc.startswith(B) else loc)
    return (p or '/') in keep or (p + 'index.html') in keep
for fn in os.listdir(root):
    fp = os.path.join(root, fn)
    if fn.startswith('sitemap') and fn.endswith('.xml'):
        s = open(fp, encoding='utf-8').read()
        s2 = re.sub(r'\s*<url>\s*<loc>([^<]+)</loc>.*?</url>', lambda m: m.group(0) if keep_url(m.group(1).strip()) else '', s, flags=re.S)
        open(fp, 'w', encoding='utf-8').write(s2)
    elif fn == 'rss.xml':
        s = open(fp, encoding='utf-8').read()
        s2 = re.sub(r'<item>.*?<link>([^<]+)</link>.*?</item>', lambda m: m.group(0) if keep_url(m.group(1).strip()) else '', s, flags=re.S)
        open(fp, 'w', encoding='utf-8').write(s2)
print('simgate: kept', kept, '(exempt', exempted, ') held (noindex)', held)
