"""기상청 단기예보를 시군구마다 받아 동파 위험 페이지용으로 줄여 저장해요 (하루 1번).
나오는 것: weather-out/weather.json
  {"base": "20261226 0500", "regions": {"서울특별시 종로구": {"20261226": [최저, 최고, 영하10도이하시간, 최대강수확률, 눈비]}}}
"""
import os, json, time, datetime, urllib.parse, urllib.request
KEY = os.environ['DATA_GO_KR_KEY'].strip()
URL = 'https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst'
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
if now.hour < 6:  # 05시 발표는 05:10쯤 올라와요
    b = now - datetime.timedelta(days=1); base_date, base_time = b.strftime('%Y%m%d'), '2300'
else:
    base_date, base_time = now.strftime('%Y%m%d'), '0500'
geo = json.load(open('data/regions_geo.json', encoding='utf-8'))['regions']
grids = {}
for r, (la, lo, nx, ny) in geo.items():
    grids.setdefault((nx, ny), []).append(r)

def get(nx, ny):
    q = {'serviceKey': KEY, 'pageNo': 1, 'numOfRows': 1000, 'dataType': 'JSON', 'base_date': base_date, 'base_time': base_time, 'nx': nx, 'ny': ny}
    for t in range(2):
        base = URL
        try:
            req = urllib.request.Request(base + '?' + urllib.parse.urlencode(q), headers={'User-Agent': 'Mozilla/5.0 (naesigane.co.kr build)'})
            with urllib.request.urlopen(req, timeout=10) as r:
                j = json.loads(r.read().decode('utf-8'))
            if j['response']['header']['resultCode'] == '00':
                return j['response']['body']['items']['item']
            print('응답 오류', nx, ny, j['response']['header'])
        except Exception as e:
            print('연결 실패', nx, ny, base[:5], type(e).__name__, str(e)[:80])
        time.sleep(2)
    return None

# 한꺼번에 여러 개를 부르면 서버가 한동안 응답을 멈춰서, 하나씩 천천히 받아요.
# 연결이 안 되는 곳은 건너뛰고, 세 바퀴까지 다시 돌아요 (모두 합쳐 최대 45분).
t0, got = time.time(), {}
for rnd in range(3):
    todo = [g for g in grids if not got.get(g)]
    if not todo or time.time() - t0 > 2700:
        break
    if rnd:
        print(f'{rnd + 1}바퀴: 남은 {len(todo)}곳, 2분 쉬고 다시'); time.sleep(120)
    miss = 0
    for i, g in enumerate(todo):
        if time.time() - t0 > 2700:
            break
        got[g] = get(*g)
        miss = 0 if got[g] else miss + 1
        time.sleep(0.5)
        if miss >= 8:  # 연달아 안 되면 서버가 막힌 것 → 이번 바퀴는 그만
            print('연달아 8번 안 돼서 이번 바퀴를 멈춰요'); break
        if i % 25 == 0:
            print(f'{i + 1}/{len(todo)} · {time.time() - t0:.0f}초 · 성공 {sum(1 for v in got.values() if v)}')
print(f'받기 {time.time() - t0:.0f}초')

out, fail = {}, 0
for (nx, ny), regs in grids.items():
    items = got.get((nx, ny))
    if not items:
        fail += 1; continue
    days = {}
    for it in items:
        d = days.setdefault(it['fcstDate'], {'TMP': [], 'TMN': None, 'TMX': None, 'POP': 0, 'PTY': 0})
        c, v = it['category'], it['fcstValue']
        try:
            v = float(v)
        except ValueError:
            continue
        if c == 'TMP': d['TMP'].append(v)
        elif c in ('TMN', 'TMX'): d[c] = v
        elif c == 'POP': d['POP'] = max(d['POP'], int(v))
        elif c == 'PTY' and v > 0: d['PTY'] = max(d['PTY'], int(v))  # 1비 2비/눈 3눈 4소나기
    row = {}
    for dt, d in sorted(days.items()):
        if not d['TMP']: continue
        tmn = d['TMN'] if d['TMN'] is not None else min(d['TMP'])
        tmx = d['TMX'] if d['TMX'] is not None else max(d['TMP'])
        row[dt] = [round(tmn, 1), round(tmx, 1), sum(1 for x in d['TMP'] if x <= -10), d['POP'], d['PTY']]
    for r in regs:
        out[r] = row
# 못 받은 곳은 20km 안의 가장 가까운 지역 예보로 채워요
import math
near, fetched = 0, list(out)
for r, (la, lo, nx, ny) in geo.items():
    if r in out: continue
    best = min(((math.hypot((la - geo[o][0]) * 111, (lo - geo[o][1]) * 88), o) for o in fetched), default=None)
    if best and best[0] <= 20:
        out[r] = out[best[1]]; near += 1
print(f'가까운 지역으로 채움 {near}곳')
print(f'기준 {base_date} {base_time} · 격자 {len(grids)}곳 중 실패 {fail} · 지역 {len(out)}곳')
if len(out) < len(geo) * 0.5:
    raise SystemExit('받은 지역이 너무 적어서 저장하지 않아요.')
os.makedirs('weather-out', exist_ok=True)
json.dump({'base': f'{base_date} {base_time}', 'regions': out}, open('weather-out/weather.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
