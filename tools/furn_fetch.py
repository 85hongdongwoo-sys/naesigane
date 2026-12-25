"""홍라이프 3D 인테리어용 가구·전자제품 상품 모으기 (쿠팡 파트너스 검색 API)
- 실행마다 검색어 몇 개만 차례로 불러요 (쿠팡: 1시간 30회 넘으면 24시간 정지 — 핫딜 수집과 합쳐 넘지 않게 FURN_MAX_CALLS로 제한)
- 상품명에서 크기(가로×세로 cm)를 읽어 3D 가구 크기에 씀. 사진은 쿠팡이 준 주소(productImage) 그대로, 링크는 제휴 링크(productUrl)
사용: python3 tools/furn_fetch.py 이전파일.json 새파일.json"""
import datetime, hashlib, hmac, json, os, re, sys, urllib.parse, urllib.request

MAXC = int(os.environ.get('FURN_MAX_CALLS', '5'))
# (검색어, 3D 종류)
BASE = [('침대','bed',['퀸 침대 프레임','슈퍼싱글 침대','킹 침대 프레임','싱글 침대','저상형 침대','수납 침대','LED 침대','원목 침대','패브릭 침대','호텔 침대','2층 침대','아기 침대','데이베드','접이식 침대','철제 침대']),
 ('소파','sofa',['3인 소파','2인 소파','4인 소파','1인 소파','카우치 소파','모듈 소파','리클라이너 소파','가죽 소파','패브릭 소파','아쿠아텍스 소파','저상형 소파','소파베드','빈백','안락의자','오토만 스툴']),
 ('테이블','table',['4인 식탁','6인 식탁','2인 식탁','원형 식탁','세라믹 식탁','원목 식탁','확장형 식탁','소파 테이블','거실 테이블','사이드 테이블','좌식 테이블','접이식 테이블','바 테이블','아일랜드 식탁']),
 ('책상','desk',['컴퓨터 책상','모션데스크','학생 책상','L자 책상','1200 책상','1600 책상','독서실 책상','화장대','콘솔 테이블','노트북 책상']),
 ('의자','chair',['사무용 의자','게이밍 의자','식탁 의자','학생 의자','바 의자','스툴','패브릭 의자','라운지 체어']),
 ('옷장','wardrobe',['옷장','붙박이장','시스템 행거','드레스룸 장','슬라이딩 옷장']),
 ('수납','storage',['서랍장','5단 서랍장','책장','5단 책장','수납장','거실 수납장','신발장','협탁','장식장','주방 수납장','렌지대','틈새 수납장','행거','벽선반','욕실 수납장']),
 ('TV장','tvstand',['TV 거실장','낮은 거실장','TV 스탠드']),
 ('러그','rug',['거실 러그','원형 러그','사각 러그','주방 매트','놀이방 매트']),
 ('커튼','curtain',['암막 커튼','쉬폰 커튼','블라인드']),
 ('조명','lamp',['장스탠드','스탠드 조명','펜던트 조명','무드등','LED 방등']),
 ('식물','plant',['인테리어 화분','대형 화분','조화 식물']),
 ('전자','tv',['65인치 TV','55인치 TV','75인치 TV','43인치 TV','스마트 TV']),
 ('전자','fridge',['양문형 냉장고','4도어 냉장고','소형 냉장고','미니 냉장고']),
 ('전자','kfridge',['김치냉장고 스탠드','뚜껑형 김치냉장고']),
 ('전자','washer',['드럼 세탁기','통돌이 세탁기','미니 세탁기','세탁기 건조기 세트']),
 ('전자','dryer',['의류 건조기','소형 건조기']),
 ('전자','ac',['스탠드 에어컨','2in1 에어컨','이동식 에어컨']),
 ('전자','wac',['벽걸이 에어컨','창문형 에어컨']),
 ('전자','purifier',['공기청정기','대형 공기청정기','가습기']),
 ('전자','microwave',['전자레인지','에어프라이어','오븐']),
 ('전자','water',['정수기','냉온수기']),
 ('전자','robot',['로봇청소기','무선 청소기']),
 ('전자','monitor',['27인치 모니터','32인치 모니터','노트북']),
 ('전자','speaker',['사운드바','블루투스 스피커'])]
Q = [(k, t) for _, t, L in BASE for k in L]
# 색·소재별로 한 번 더 (같은 검색어는 늘 같은 10개라, 색을 붙여 다른 상품을 받음)
COLORS = ['화이트', '그레이', '베이지', '월넛', '블랙']
HOT = [('퀸 침대 프레임','bed'),('슈퍼싱글 침대','bed'),('수납 침대','bed'),('3인 소파','sofa'),('2인 소파','sofa'),('모듈 소파','sofa'),('4인 식탁','table'),('6인 식탁','table'),('거실 테이블','table'),('컴퓨터 책상','desk'),('화장대','desk'),('사무용 의자','chair'),('식탁 의자','chair'),('옷장','wardrobe'),('서랍장','storage'),('책장','storage'),('수납장','storage'),('신발장','storage'),('협탁','storage'),('TV 거실장','tvstand'),('거실 러그','rug'),('암막 커튼','curtain'),('장스탠드','lamp'),('양문형 냉장고','fridge'),('드럼 세탁기','washer'),('스탠드 에어컨','ac'),('공기청정기','purifier'),('전자레인지','microwave')]
Q += [(c + ' ' + k, t) for k, t in HOT for c in COLORS]
# 2026-12-25 상품 더 늘리기: 가구 검색어 전부에 색 5가지를 붙여 한 바퀴 더 (전자제품은 색 대신 브랜드)
_hot = set(k for k, _ in HOT)
Q += [(c + ' ' + k, t) for _, t, L in BASE if t in ('bed','sofa','table','desk','chair','wardrobe','storage','tvstand','rug','curtain','lamp','plant') for k in L if k not in _hot for c in COLORS]
BRANDS = ['삼성', 'LG', '위니아', '쿠쿠', '샤오미']
Q += [(b + ' ' + k, t) for _, t, L in BASE if t in ('tv','fridge','kfridge','washer','dryer','ac','wac','purifier','microwave','water','robot','monitor','speaker') for k in L for b in BRANDS]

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
    # 2026-12-25 가구 종류별로 나눈 가벼운 파일 (사이트는 필요한 종류만 받음): t/종류.json
    sd = os.environ.get('FURN_SPLIT_DIR')
    if sd:
        os.makedirs(sd, exist_ok=True); by = {}
        for pid, x in db['items'].items():
            by.setdefault(x.get('t') or 'etc', {})[pid] = {k: x[k] for k in ('n', 'p', 'i', 'r', 's') if k in x}
        for t, d in by.items():
            json.dump({'t': t, 'upd': now, 'n': len(d), 'items': d}, open(os.path.join(sd, t + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
        json.dump({'upd': now, 'n': len(db['items']), 'types': {t: len(d) for t, d in by.items()}}, open(os.path.join(sd, 'index.json'), 'w'), ensure_ascii=False)
        print('종류별 파일', len(by), '개')
    print('총', db['n'], '개')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '', sys.argv[2] if len(sys.argv) > 2 else 'furn.json')
