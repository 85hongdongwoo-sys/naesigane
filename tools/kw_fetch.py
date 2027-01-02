"""네이버 검색광고 키워드 도구로 생필품 키워드 월간 검색량을 받아 data/keywords/keywords.json 에 저장.

필요한 GitHub 비밀: NAVER_AD_API_KEY, NAVER_AD_SECRET (계정 번호 3903952는 코드에 적음)
하루 한 번 돌리면 충분합니다(키워드 도구는 최근 30일 합계를 줍니다).
"""
import base64, hashlib, hmac, json, os, sys, time, urllib.parse, urllib.request, datetime, re

CID = '3903952'   # 광고 계정 번호(비밀값 아님)
def _clean(v):   # 붙여 넣을 때 딸려 온 이름표·공백·줄바꿈을 떼고 키 글자만 남김
    toks = re.findall(r'[A-Za-z0-9+/=_-]{16,}', v or '')
    return max(toks, key=len) if toks else ''
KEY = _clean(os.environ.get('NAVER_AD_API_KEY', ''))
SEC = _clean(os.environ.get('NAVER_AD_SECRET', ''))
BASE = 'https://api.searchad.naver.com'
EXTRA = {
 '재료 사전': '감자보관법 양파보관법 두부보관법 계란보관법 대파보관법 애호박보관법 당근보관법 양배추보관법 무보관법 콩나물보관법 숙주보관법 시금치보관법 배추보관법 김치보관법 마늘보관법 청양고추보관법 버섯보관법 오이보관법 토마토보관법 가지보관법 깻잎보관법 고구마보관법 파프리카보관법 돼지고기보관법 삼겹살보관법 소고기보관법 닭고기보관법 오징어보관법 새우보관법 바지락보관법 고등어보관법 멸치보관법 어묵보관법 떡보관법 쌀보관법 소면보관법 우유보관법 치즈보관법 참치캔보관법 부추보관법 감자손질 양파손질 두부손질 계란손질 대파손질 애호박손질 당근손질 양배추손질 무손질 콩나물손질 숙주손질 시금치손질 배추손질 김치손질 마늘손질 청양고추손질 버섯손질 오이손질 토마토손질 가지손질 깻잎손질 고구마손질 파프리카손질 돼지고기손질 삼겹살손질 소고기손질 닭고기손질 오징어손질 새우손질 바지락손질 고등어손질 멸치손질 어묵손질 떡손질 쌀손질 소면손질 우유손질 치즈손질 참치캔손질 부추손질',
 '여행': '여행 해외여행 국내여행 제주도여행 일본여행 오사카여행 부산여행 호텔 펜션 항공권 캐리어 여행자보험 렌터카 캠핑',
 '외식·먹거리': '맛집 배달음식 치킨 피자 떡볶이 점심메뉴 저녁메뉴 밀키트 도시락 김치 과일 귤 사과 딸기 고구마 견과류 홍삼 비타민 유산균 프로틴 커피 녹차 과자 아이스크림 냉동만두 소고기 돼지고기 한우 연어 새우',
 '생활용품': '세탁세제 락스 수세미 칫솔 바디워시 핸드크림 로션 선크림 마스크 수건 이불 베개 수납함 방향제 제습제 핫팩 전기장판',
 '가전·디지털': '가습기 공기청정기 청소기 로봇청소기 선풍기 에어컨 정수기 전기밥솥 에어프라이어 커피머신 전자레인지 냉장고 세탁기 건조기 TV 노트북 모니터 이어폰 보조배터리 충전기 휴대폰케이스 태블릿',
 '집 고치기': '수도꼭지 변기막힘 싱크대막힘 전구교체 형광등 도배 장판 방충망 실리콘 곰팡이제거',
 '육아': '분유 이유식 유모차 카시트 장난감 아기옷',
 '반려동물': '사료 고양이모래 강아지간식 배변패드',
 '패션': '패딩 롱패딩 운동화 가방 양말 내복',
 '선물·명절': '선물세트 설선물 과일선물세트 차례상',
 '할인': '최저가 핫딜 특가 쿠폰 무료나눔',
 '동네 업체': '보일러고장 보일러수리 하수구막힘 하수구뚫기 누수탐지 누수 열쇠 도어락 정전 유리교체 입주청소 이사청소 에어컨청소 가전수리 수전교체 샷시교체 집수리 방수공사 줄눈시공 탄성코트 유품정리 폐기물처리 방역 사다리차 타이어펑크 동물병원 약국 수도동파',
 '해외직구 브랜드': '아마존직구 해외직구 직구관세 미국직구 폴로랄프로렌 랄프로렌 타미힐피거 캘빈클라인 리바이스 갭 아베크롬비 홀리스터 챔피온 칼하트 파타고니아 노스페이스 컬럼비아 아크테릭스 나이키 뉴발란스 컨버스 반스 크록스 어그 스케쳐스 코치 마이클코어스 케이트스페이드 토리버치 마크제이콥스 오클리 레이밴 지샥 카시오 세이코 티쏘 시티즌 로렉스 판도라 스와로브스키 센트룸 커클랜드 나우푸드 고투콜라 세타필 바세린 버츠비 키엘 에스티로더 크리니크 르크루제 스타우브 쿠진아트 바이타믹스 다이슨 보스 애플워치 에어팟',
 '가전·차 고장': '세탁기에러 삼성세탁기에러 엘지세탁기에러 LG세탁기에러코드 삼성세탁기에러코드 건조기에러 식기세척기에러 냉장고에러 삼성냉장고에러 엘지냉장고에러 에어컨에러 삼성에어컨에러 엘지에어컨에러 보일러에러코드 경동보일러에러 린나이보일러에러 귀뚜라미보일러에러 대성보일러에러 로봇청소기에러 정수기에러 인덕션에러 전기밥솥에러 쿠쿠밥솥에러 자동차경고등 엔진경고등 타이어공기압경고등 배터리경고등 에어백경고등 브레이크경고등 냉각수경고등 자동차소모품교체주기 엔진오일교체주기 브레이크패드교체 타이어교체주기 에어컨필터교체 자동차에어컨냄새 식기세척기고장 식기세척기배수 에어컨고장 에어컨CH05 냉장고고장 냉장고성에 건조기고장 세탁기고장 자동차배터리교체 차배터리교체 변기물이안차요 싱크대냄새',
 '쿠팡-식품': '생수 라면 컵라면 즉석밥 쌀 참치캔 스팸 우유 두유 계란 커피믹스 캡슐커피 원두 견과류 닭가슴살 냉동만두 김 귤 사과 고구마',
 '쿠팡-생활': '화장지 물티슈 키친타월 각티슈 세탁세제 섬유유연제 주방세제 샴푸 바디워시 치약 칫솔 면도기 생리대 지퍼백 쓰레기봉투 건전지 락스 제습제',
 '쿠팡-주방': '프라이팬 냄비 밀폐용기 도마 칼 텀블러 수세미 고무장갑 식기건조대 전기포트',
 '쿠팡-유아': '기저귀 분유 아기물티슈 이유식 유모차 카시트 젖병 아기로션 기저귀크림',
 '쿠팡-건강': '비타민 종합비타민 비타민D 유산균 오메가3 루테인 마그네슘 홍삼 프로틴 콜라겐 밀크씨슬',
 '쿠팡-뷰티': '선크림 클렌징폼 마스크팩 토너 수분크림 립밤 핸드크림 바디로션 헤어에센스 염색약',
 '쿠팡-가전': '공기청정기 가습기 제습기 로봇청소기 무선청소기 에어프라이어 전기밥솥 전자레인지 커피머신 정수기 선풍기 전기장판 온수매트 헤어드라이어 전동칫솔',
 '쿠팡-디지털': '무선이어폰 블루투스이어폰 보조배터리 충전기 고속충전기 usb허브 마우스 키보드 모니터 노트북 태블릿 스마트워치 휴대폰케이스 액정보호필름 sd카드',
 '쿠팡-인테리어': '매트리스 베개 이불 커튼 암막커튼 수납장 행거 러그 조명 무드등 책상 의자',
 '쿠팡-반려동물': '강아지사료 고양이사료 고양이모래 배변패드 강아지간식 고양이간식 츄르',
 '쿠팡-스포츠': '러닝화 요가매트 덤벨 폼롤러 캠핑의자 텐트 등산화 자전거 수영복',
 '쿠팡-자동차': '와이퍼 엔진오일 블랙박스 차량용방향제 차량용충전기 타이어 워셔액 세차용품 차량용청소기',
 '쿠팡-완구': '레고 보드게임 퍼즐 장난감 인형',
 '쿠팡-문구': '복사용지 볼펜 노트 포스트잇 a4용지 프린터잉크',
 '쿠팡-패션': '패딩 롱패딩 경량패딩 운동화 슬리퍼 양말 내복 기모바지 후드티 맨투맨 백팩',
 '여행 도시': '도쿄여행 후쿠오카여행 교토여행 삿포로여행 오키나와여행 방콕여행 푸켓여행 치앙마이여행 다낭여행 나트랑여행 푸꾸옥여행 하노이여행 세부여행 보라카이여행 코타키나발루여행 싱가포르여행 발리여행 대만여행 홍콩여행 마카오여행 상하이여행 괌여행 사이판여행 하와이여행 파리여행 런던여행 로마여행 바르셀로나여행 강릉여행 경주여행 전주여행 여수여행 속초여행',
 '아침·점심·저녁 메뉴': '김치찌개 된장찌개 순두부찌개 부대찌개 어묵탕 미역국 소고기무국 콩나물국 떡국 만둣국 육개장 감자탕 갈비탕 삼계탕 청국장찌개 고추장찌개 닭볶음탕 동태찌개 칼국수 잔치국수 비빔국수 짜장면 짬뽕 우동 냉면 쫄면 토마토파스타 크림파스타 볶음우동 비빔밥 김치볶음밥 계란볶음밥 제육덮밥 오므라이스 카레라이스 참치마요덮밥 규동 마파두부 김밥 유부초밥 주먹밥 삼겹살 닭갈비 불고기 수육 돈가스 스테이크 찜닭 고등어구이 군만두 토스트 닭가슴살샐러드 김치전 해물파전 오징어볶음 두부조림 월남쌈 사케동 족발 햄버거 마라탕 초밥 탕수육 참치김치찌개 김치찜 배추된장국 계란국 북엇국 콩나물국밥 닭곰탕 만두전골 밀푀유나베 수제비 돼지갈비찜 순대볶음 오삼불고기 감바스 함박스테이크 잡채 두부김치 차돌숙주볶음 계란찜 계란말이 콩나물무침 감자조림 애호박볶음 시금치나물 어묵볶음 멸치볶음 소시지야채볶음 메추리알장조림 진미채볶음 고등어조림 감자전 부추전 나시고랭 스팸마요덮밥 꼬마김밥 알리오올리오 에어프라이어군고구마 에어프라이어통삼겹 토마토달걀볶음 프렌치토스트 소고기야채죽 오트밀죽 계란샌드위치 그릭요거트볼 스크램블에그 누룽지탕',
}
B2B = re.compile(r'도매|OEM|제조|납품|업체|공장|대량구매|사업자|ODM|주문제작|인쇄')


def call(hints):
    path = '/keywordstool'
    ts = str(int(time.time() * 1000))
    sig = base64.b64encode(hmac.new(SEC.encode(), f'{ts}.GET.{path}'.encode(), hashlib.sha256).digest()).decode()
    q = urllib.parse.urlencode({'hintKeywords': ','.join(h.replace(' ', '') for h in hints), 'showDetail': '1'})
    req = urllib.request.Request(f'{BASE}{path}?{q}', headers={
        'X-Timestamp': ts, 'X-API-KEY': KEY, 'X-Customer': CID, 'X-Signature': sig})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get('keywordList', [])


def num(v):
    if isinstance(v, (int, float)):
        return int(v)
    return '< 10' if '<' in str(v) else int(re.sub(r'\D', '', str(v)) or 0)


def main():
    print('키 길이 확인:', len(KEY), len(SEC))
    if not (CID and KEY and SEC):
        print('네이버 검색광고 키가 없어 건너뜀'); return 0
    cat = json.load(open('data/deals/catalog.json', encoding='utf-8'))['items']
    seeds = [(c['name'], c.get('group') or '생필품') for c in cat]
    have = {n for n, _ in seeds}
    for g, ws in EXTRA.items():
        seeds += [(w, g) for w in ws.split() if w not in have]
    allkw = {}   # 받은 모든 키워드(필터 없이) → 검색창 조회용
    out, seen = [], set()
    for i in range(0, len(seeds), 1):          # 씨앗 하나씩: 연관어를 그 키워드 아래에 묶기 위해
        name, group = seeds[i]
        try:
            rows = call([name])
        except Exception as e:
            print('실패', name, e); time.sleep(1); continue
        time.sleep(0.4)
        if not rows:
            continue
        key = name.replace(' ', '')
        main_row = next((r for r in rows if r.get('relKeyword') == key), rows[0])
        for r in rows:
            k = r.get('relKeyword')
            if k and k not in allkw:
                allkw[k] = [num(r.get('monthlyPcQcCnt')), num(r.get('monthlyMobileQcCnt')), {'낮음': 0, '중간': 1, '높음': 2}.get(r.get('compIdx'), 2)]
        rel = []
        for r in rows:
            k = r.get('relKeyword')
            if not k or k == main_row.get('relKeyword'):
                continue
            d = {'keyword': k, 'pc': num(r.get('monthlyPcQcCnt')), 'mobile': num(r.get('monthlyMobileQcCnt')), 'comp': r.get('compIdx')}
            if B2B.search(k):
                d['b2b'] = True
            rel.append(d)
        tot = lambda d: (5 if d['pc'] == '< 10' else d['pc']) + (5 if d['mobile'] == '< 10' else d['mobile'])
        stems = {key[:2]} | {w.replace(' ', '')[:2] for w in ((cat[i].get('q') or []) if i < len(cat) else [])}
        rel = [d for d in rel if any(st in d['keyword'] for st in stems)]   # 씨앗과 상관없는 말(계산기·뽀로로 등) 빼기
        rel.sort(key=lambda d: -tot(d))
        out.append({'keyword': main_row['relKeyword'], 'category': group,
                    'pc': num(main_row.get('monthlyPcQcCnt')), 'mobile': num(main_row.get('monthlyMobileQcCnt')),
                    'comp': main_row.get('compIdx'), 'related': rel[:40]})
        seen.add(main_row['relKeyword'])
    if len(out) < 5:
        print('받아온 키워드가 너무 적어 저장 안 함:', len(out)); return 1
    t = lambda d: (5 if d['pc'] == '< 10' else d['pc']) + (5 if d['mobile'] == '< 10' else d['mobile'])
    os.makedirs('data/keywords', exist_ok=True)
    json.dump({'updatedAt': datetime.date.today().isoformat(), 'source': '네이버 검색광고 키워드 도구(최근 30일)',
               'keywords': out, 'popular': [d['keyword'] for d in sorted(out, key=lambda d: -t(d))][:20]},
              open('data/keywords/keywords.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    v = lambda a: (5 if a[0] == '< 10' else a[0]) + (5 if a[1] == '< 10' else a[1])
    big = sorted(((k, a) for k, a in allkw.items() if v(a) >= 30), key=lambda x: -v(x[1]))[:60000]
    json.dump({'updatedAt': datetime.date.today().isoformat(), 'k': {k: [v(a), 0 if a[0] == '< 10' else a[0], a[2]] for k, a in big}},
              open('data/keywords/all.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('조회용 키워드', len(big), '개')
    print('저장', len(out), '개 키워드, 연관어', sum(len(d['related']) for d in out), '개')
    print('예:', [(d['keyword'], d['pc'], d['mobile']) for d in out[:5]])
    return 0


if __name__ == '__main__':
    sys.exit(main())
