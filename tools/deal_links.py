"""핫딜 게시판에 올라온 쿠팡 주소를 내 쿠팡 파트너스 링크로 바꿔요 (매시간, 쿠팡 호출 1번까지).
환경변수: SUPABASE_SERVICE_KEY, COUPANG_ACCESS_KEY, COUPANG_SECRET_KEY"""
import datetime, hashlib, hmac, json, os, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = json.load(open(os.path.join(ROOT, 'config.json')))['supabase_url']
SK = os.environ.get('SUPABASE_SERVICE_KEY'); AK, CS = os.environ.get('COUPANG_ACCESS_KEY'), os.environ.get('COUPANG_SECRET_KEY')
if not (SK and AK and CS):
    print('키가 없어서 건너뛰어요'); raise SystemExit
H = {'apikey': SK, 'Authorization': 'Bearer ' + SK, 'Content-Type': 'application/json'}
q = 'deals?select=id,url&aff_url=is.null&url=ilike.' + urllib.parse.quote('*coupang.com*') + '&order=id.desc&limit=20'
rows = json.load(urllib.request.urlopen(urllib.request.Request(f'{URL}/rest/v1/{q}', headers=H), timeout=30))
rows = [r for r in rows if 'link.coupang.com' not in r['url']]
if not rows:
    print('바꿀 쿠팡 주소 없음'); raise SystemExit
path = '/v2/providers/affiliate_open_api/apis/openapi/v1/deeplink'
dt = datetime.datetime.now(datetime.timezone.utc).strftime('%y%m%dT%H%M%SZ')
sig = hmac.new(CS.encode(), (dt + 'POST' + path).encode(), hashlib.sha256).hexdigest()
req = urllib.request.Request('https://api-gateway.coupang.com' + path, data=json.dumps({'coupangUrls': [r['url'] for r in rows]}).encode(), method='POST',
                             headers={'Authorization': f'CEA algorithm=HmacSHA256, access-key={AK}, signed-date={dt}, signature={sig}', 'Content-Type': 'application/json;charset=UTF-8'})
by = {d['originalUrl']: d['shortenUrl'] for d in (json.load(urllib.request.urlopen(req, timeout=30)).get('data') or []) if d.get('shortenUrl')}
n = 0
for r in rows:
    if by.get(r['url']):
        urllib.request.urlopen(urllib.request.Request(f"{URL}/rest/v1/deals?id=eq.{r['id']}", data=json.dumps({'aff_url': by[r['url']]}).encode(), method='PATCH', headers=H), timeout=30); n += 1
print(f'핫딜 게시판 쿠팡 링크 {n}/{len(rows)}개 제휴 링크로 바꿈')
