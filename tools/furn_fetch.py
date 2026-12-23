"""홍라이프 3D 인테리어용 가구·전자제품 상품 모으기 (쿠팡 파트너스 검색 API)
- 실행마다 검색어 몇 개만 차례로 불러요 (쿠팡: 1시간 30회 넘으면 24시간 정지 — 핫딜 수집과 합쳐 넘지 않게 FURN_MAX_CALLS로 제한)
- 상품명에서 크기(가로×세로 cm)를 읽어 3D 가구 크기에 씀. 사진은 쿠팡이 준 주소(productImage) 그대로, 링크는 제휴 링크(productUrl)
사용: python3 tools/furn_fetch.py 이전파일.json 새파일.json"""
import datetime, hashlib, hmac, json, os, re, sys, urllib.parse, urllib.request

MAXC = int(os.environ.get('FURN_MAX_CALLS', '5'))
# (검색어, 3D 종류)
Q = [('퀸 침대 프레임','bed'),('슈퍼싱글 침대','bed'),('킹 침대 프레임','bed'),('저상형 침대','bed'),('패브릭 3인 소파','sofa'),('가죽 소파 3인','sofa'),('2인 소파','sofa'),('카우치 소파','sofa'),('모듈 소파','sofa'),
     ('4인 식탁','table'),('6인 식탁','table'),('원형 식탁','table'),('소파 테이블','table'),('컴퓨터 책상','desk'),('모션데스크','desk'),('학생 책상','desk'),('사무용 의자','chair'),('식탁 의자','chair'),
     ('옷장 붙박이','wardrobe'),('수납장 거실','storage'),('서랍장','storage'),('책장 5단','storage'),('TV 거실장','tvstand'),('신발장','storage'),('화장대','desk'),
     ('러그 거실','rug'),('암막 커튼','curtain'),('스탠드 조명','lamp'),('펜던트 조명','lamp'),('인테리어 화분','plant'),
     ('65인치 TV','tv'),('55인치 TV','tv'),('양문형 냉장고','fridge'),('김치냉장고','kfridge'),('드럼 세탁기','washer'),('건조기','dryer'),('스탠드 에어컨','ac'),('벽걸이 에어컨','wac'),
     ('공기청정기','purifier'),('전자레인지','microwave'),('정수기','water'),('로봇청소기','robot'),('모니터 27인치','monitor'),('사운드바','speaker')]

def cp_get(path, params):
    ak, sk = os.environ.get('COUPANG_ACCESS_KEY'), os.environ.get('COUPANG_SECRET_KEY')
    if not (ak and sk): return None
    full = '/v2/providers/affiliate_open_api/apis/openapi/v1' + path
    qs = urllib.parse.urlencode(params)
    dt = datetime.datetime.now(datetime.timezone.utc).strftime('%y%m%dT%H%M%SZ')
    sig = hmac.new(sk.encode(), (dt + 'GET' + full + qs).encode(), hashlib.sha256).hexdigest()
    req = urllib.request.Request('https://api-gateway.coupang.com' + full + '?' + qs,
                                 headers={'Authorization': f'CEA algorithm=HmacSHA256, access-key={ak}, signed-date={dt}, signature={sig}'})
    try: return json.load(urllib.request.urlopen(req, timeout=20))
    except Exception as e: print('쿠팡 호출 건너뜀:', e); return None

BED = {'싱글':(100,200),'슈퍼싱글':(110,200),'ss':(110,200),'더블':(140,200),'퀸':(150,200),'q':(150,200),'킹':(160,200),'k':(160,200),'라지킹':(180,200)}
def size(name, t):
    n = name.replace(',', ' ')
    m = re.search(r'(\d{2,4}(?:\.\d)?)\s*(mm|cm)?\s*[x×X*]\s*(\d{2,4}(?:\.\d)?)\s*(mm|cm)?', n)
    if m:
        a, b = float(m.group(1)), float(m.group(3)); unit = m.group(2) or m.group(4) or ('mm' if max(a, b) > 400 else 'cm')
        if unit == 'mm': a, b = a / 10, b / 10
        if 20 <= a <= 400 and 20 <= b <= 400: return [round(max(a, b)), round(min(a, b))] if t != 'bed' else [round(min(a, b)), round(max(a, b))]
    if t == 'bed':
        for k in ['라지킹', '슈퍼싱글', '싱글', '더블', '퀸', '킹']:
            if k in n: return list(BED[k])
        m = re.search(r'(?<![A-Za-z])(SS|Q|K)(?![A-Za-z])', n)
        if m: return list(BED[m.group(1).lower()])
    if t == 'sofa':
        m = re.search(r'([1-5])\s*인', n)
        if m: return [{1: 90, 2: 160, 3: 210, 4: 260, 5: 300}[int(m.group(1))], 90]
    if t == 'tv':
        m = re.search(r'(\d{2,3})\s*(인치|형)', n)
        if m: i = int(m.group(1)); return [round(i * 2.21), 8]
    return None

def main(src, dst):
    db = json.load(open(src)) if src and os.path.exists(src) and os.path.getsize(src) else {'cur': 0, 'items': {}}
    cur, calls = db.get('cur', 0), 0
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y-%m-%d %H:%M')
    while calls < MAXC:
        q, t = Q[cur % len(Q)]; cur += 1; calls += 1
        r = cp_get('/products/search', {'keyword': q, 'limit': 10})
        prods = ((r or {}).get('data') or {}).get('productData') or []
        for it in prods:
            pid = str(it.get('productId') or '')
            if not pid: continue
            nm = (it.get('productName') or '')[:90]
            db['items'][pid] = {'t': t, 'q': q, 'n': nm, 'p': it.get('productPrice'), 'l': it.get('productUrl', ''), 'i': it.get('productImage', ''),
                                'r': bool(it.get('isRocket')), 's': size(nm, t) or size(q, t), 'at': now}
        print(q, len(prods))
    db['cur'] = cur % len(Q); db['upd'] = now; db['n'] = len(db['items'])
    json.dump(db, open(dst, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('총', db['n'], '개')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '', sys.argv[2] if len(sys.argv) > 2 else 'furn.json')
