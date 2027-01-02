"""핫딜 게시판 글 가격 다시 보기 (매시간 deals.yml): 쿠팡 상품 번호가 있는 글만, 오늘 쿠팡 가격 기록(hist.json)과 비교해
제보 가격보다 10% 넘게 오른 글은 '종료'로 바꿔요 (목록에서 회색·아래로). 확인할 수 없는 글은 그대로 둬요.
사용: python3 tools/deal_recheck.py deals-out/hist.json   (환경변수 SUPABASE_SERVICE_KEY)"""
import datetime, json, os, re, sys, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = json.load(open(os.path.join(ROOT, 'config.json')))['supabase_url']
SK = os.environ.get('SUPABASE_SERVICE_KEY')
if not SK or len(sys.argv) < 2 or not os.path.exists(sys.argv[1]):
    print('키나 가격 기록이 없어서 건너뛰어요'); raise SystemExit
H = {'apikey': SK, 'Authorization': 'Bearer ' + SK, 'Content-Type': 'application/json'}
hist = json.load(open(sys.argv[1], encoding='utf-8')).get('items', {})
since = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
recent = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
q = 'deals?select=id,url,price&ended=is.false&created_at=gte.' + since + '&order=id.desc&limit=200'
rows = json.load(urllib.request.urlopen(urllib.request.Request(f'{URL}/rest/v1/{q}', headers=H), timeout=30))
n = chk = 0
for r in rows:
    m = re.search(r'/products/(\d+)', r.get('url') or '')
    if not m or not r.get('price'):
        continue
    h = hist.get(m.group(1))
    if not h or not h.get('p'):
        continue
    d = max(h['p']); now = h['p'][d]
    if d < recent:
        continue
    chk += 1
    if now > r['price'] * 1.10:
        urllib.request.urlopen(urllib.request.Request(f"{URL}/rest/v1/deals?id=eq.{r['id']}", data=json.dumps({'ended': True}).encode(), method='PATCH', headers=H), timeout=30)
        n += 1
        print(f"종료: {r['id']} 제보 {r['price']:,}원 → 지금 {now:,}원")
print(f'핫딜 게시판 가격 다시 보기: 확인 {chk}개 중 {n}개 종료 표시')
