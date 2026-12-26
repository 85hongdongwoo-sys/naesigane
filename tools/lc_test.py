"""지역화폐 가맹점 시험: 한 시군구 가맹점을 받아 음식점 목록과 맞춰 본다."""
import json, os, re, sys, urllib.parse, urllib.request, time
KEY = os.environ['DATA_GO_KR_KEY'].strip()
RGN = sys.argv[1] if len(sys.argv) > 1 else '28185'   # 인천 연수구
REGION = sys.argv[2] if len(sys.argv) > 2 else '인천광역시 연수구'
URL = 'https://apis.data.go.kr/B190001/localFranchisesV3/franchiseV3'
rows, page = [], 1
while True:
    q = {'serviceKey': KEY, 'page': page, 'perPage': 1000, 'returnType': 'JSON', 'cond[usage_rgn_cd::EQ]': RGN}
    raw = None
    for base in (URL, URL.replace('https://', 'http://')):
        try:
            with urllib.request.urlopen(urllib.request.Request(base + '?' + urllib.parse.urlencode(q), headers={'User-Agent': 'Mozilla/5.0 (naesigane.co.kr build)', 'Accept': 'application/json'}), timeout=40) as r:
                raw = r.read().decode('utf-8'); print('연결됨:', base.split('/')[0]); break
        except Exception as e:
            print('연결 실패:', base.split('/')[0], type(e).__name__, e)
    if raw is None: sys.exit(1)
    try:
        j = json.loads(raw)
    except Exception:
        print('응답이 JSON이 아님:', re.sub(r'\s+',' ',re.sub(r'<script.*?</script>|<style.*?</style>|<[^>]+>',' ',raw,flags=re.S))[:800]); sys.exit(1)
    data = j.get('data') or j.get('body', {}).get('items') or []
    if page == 1:
        print('키 목록:', list(j)[:10], '총', j.get('totalCount') or j.get('matchCount'))
        if data: print('첫 줄:', json.dumps(data[0], ensure_ascii=False)[:600])
    rows += data
    if len(data) < 1000 or page > 60: break
    page += 1; time.sleep(0.3)
print('받은 가맹점', len(rows))
def norm(s): return re.sub(r'[\s\(\)\[\]·.,\-_/]', '', str(s or '')).lower()
names = {}
for r in rows:
    n = norm(r.get('frcs_nm'))
    if n: names.setdefault(n, []).append(r)
food = json.load(open('data/food.json', encoding='utf-8'))['groups']
tot = hit = 0; sample = []
for g, regs in food.items():
    lst = (regs.get(REGION) or {}).get('list', [])
    for s in lst:
        tot += 1
        n = norm(s[0]); m = names.get(n)
        if not m:
            m = [r for k, v in names.items() if len(n) >= 3 and (n in k or k in n) for r in v if norm(s[1])[:6] and norm(s[1])[:6] in norm(r.get('frcs_addr'))]
        if m:
            hit += 1
            if len(sample) < 15: sample.append([g, s[0], s[1], m[0].get('frcs_nm'), m[0].get('frcs_addr')])
print(f'음식점 {tot}곳 중 가맹점으로 맞춰진 곳 {hit}곳 ({hit*100//max(tot,1)}%)')
for x in sample: print(' ·', x)
os.makedirs('out', exist_ok=True)
json.dump({'rgn': RGN, 'count': len(rows), 'food_total': tot, 'food_hit': hit, 'sample': sample, 'fields': list(rows[0]) if rows else []},
          open('out/lc_test.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
