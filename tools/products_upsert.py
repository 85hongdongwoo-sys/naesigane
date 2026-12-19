"""모아둔 상품(deals-out/deals.json의 pool)을 Supabase products / product_prices 에 넣어요.
환경변수: SUPABASE_URL, SUPABASE_SERVICE_KEY (GitHub 비밀값). 없으면 그냥 건너뛰어요.
사용: python3 tools/products_upsert.py deals-out/deals.json deals-out/hist.json"""
import json, os, sys, urllib.request, datetime

URL = os.environ.get('SUPABASE_URL') or json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.json'))).get('supabase_url')
KEY = os.environ.get('SUPABASE_SERVICE_KEY')
if not (URL and KEY):
    print('SUPABASE_SERVICE_KEY 가 없어서 상품 DB 넣기를 건너뛰어요'); sys.exit(0)
D = json.load(open(sys.argv[1], encoding='utf-8'))
H = json.load(open(sys.argv[2], encoding='utf-8')).get('items', {}) if len(sys.argv) > 2 else {}
TODAY = D.get('date') or datetime.date.today().isoformat()

def post(table, rows):
    req = urllib.request.Request(f'{URL}/rest/v1/{table}?on_conflict=' + ('id' if table == 'products' else 'id,d'),
                                 data=json.dumps(rows, ensure_ascii=False).encode(), method='POST',
                                 headers={'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json',
                                          'Prefer': 'resolution=merge-duplicates,return=minimal'})
    urllib.request.urlopen(req, timeout=60).read()

# 오늘 본 상품만 넣어요 (매시간 돌아도 같은 상품은 덮어쓰기)
rows, prices = [], []
for x in D.get('pool') or []:
    if x.get('s') != TODAY or 'link.coupang.com' not in (x.get('l') or ''):
        continue
    ps = list((H.get(x['id']) or {}).get('p', {}).values()) or [x['p']]
    rows.append({'id': x['id'], 'name': x['n'], 'price': x['p'], 'url': x['l'], 'img': x.get('i') or None, 'rocket': bool(x.get('r')),
                 'kw': x.get('k'), 'first_seen': x.get('f') or TODAY, 'last_seen': TODAY, 'lo': min(ps), 'hi': max(ps), 'days': len(ps),
                 'updated_at': datetime.datetime.now(datetime.timezone.utc).isoformat()})
    prices.append({'id': x['id'], 'd': TODAY, 'price': x['p']})
ok = 0
for i in range(0, len(rows), 500):
    try:
        post('products', rows[i:i + 500]); post('product_prices', prices[i:i + 500]); ok += len(rows[i:i + 500])
    except Exception as e:
        print('상품 DB 넣기 실패:', e); break
print(f'상품 DB: 오늘 본 상품 {len(rows)}개 중 {ok}개 넣음')
