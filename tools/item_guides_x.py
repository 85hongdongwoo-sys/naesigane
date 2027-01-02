"""분야별 품목 가이드 글 모음 (생필품 밖 14분야 + 생필품 추가 품목).
X[품목] = dict(f=분야, q=[쿠팡 검색어], need/ban=이름 거르기, minp/maxp=가격 거르기, unit=None 또는 '1kg' 같은 단위(+cu·per),
              lead, how(4), use(4), faq, store, mist, terms, why). cat=1 이면 예전 생필품 검색 기록(deals.json 'cats')을 써요.
python3 tools/item_guides_x.py  → data/deals/catalog_more.json (deals_fetch.py 가 읽는 검색 목록)을 다시 만들어요."""
import json, os, sys

X = {}
for _m in ('item_guides_x1', 'item_guides_x2', 'item_guides_x3', 'item_guides_x4', 'item_guides_x6'):
    try:
        X.update(__import__(_m).X)
    except ImportError:
        pass

try:
    from item_guides_x5 import S as _S
    for _k, (_sv, _ck) in _S.items():
        if _k in X:
            X[_k]['save'], X[_k]['check'] = _sv, _ck
except ImportError:
    pass
try:
    from item_guides_x6 import S as _S6
    for _k, (_sv, _ck) in _S6.items():
        if _k in X:
            X[_k]['save'], X[_k]['check'] = _sv, _ck
except ImportError:
    pass
# 검색이 많은데 아직 가이드가 없거나 준비 중인 품목 → 가격 수집을 먼저 해요 (/상품/ 페이지가 큰 검색어를 대신 맡던 것 정리, 2027-01-02)
PRI = ['오메가3', '귤', '사과', '딸기', '정수기', '제습기', '무선이어폰', '스마트워치', '바디워시', '원두', '립밤', '마스크팩', '바디로션', '수분크림', '헤어에센스',
       '이유식', '의자', '책상', '자전거', '퍼즐', '칫솔', '워셔액', '강아지사료', '고양이사료', '맨투맨', '고양이간식', '클렌징폼', '토너', '헤어드라이어', '칼', '덤벨', '무드등', '락스', 'a4용지']

# 왼쪽 목록 순서 (검색이 많은 품목부터). 생필품 예전 품목도 분야에 넣어요.
ORDER = {
    '식품': ['닭가슴살', '귤', '사과', '딸기', '고구마', '생수', '라면', '김', '두유', '견과류', '쌀', '계란', '통조림햄', '컵라면', '원두', '참치캔', '우유', '캡슐커피', '커피믹스', '즉석밥'],
    '생활': ['물티슈', '샴푸', '치약', '세탁세제', '바디워시', '건전지', '칫솔', '섬유유연제', '면도기', '주방세제', '생리대', '화장지', '지퍼백', '각티슈', '키친타월', '락스', '쓰레기봉투'],
    '주방': ['텀블러', '전기포트', '프라이팬', '도마', '식기건조대', '냄비', '수세미', '고무장갑', '칼'],
    '유아': ['카시트', '기저귀', '유모차', '이유식', '분유', '젖병'],
    '건강': ['오메가3', '마그네슘', '비타민D', '유산균', '콜라겐', '밀크씨슬', '루테인', '프로틴'],
    '뷰티': ['핸드크림', '바디로션', '립밤', '마스크팩', '헤어에센스', '염색약', '수분크림', '선크림', '클렌징폼', '토너'],
    '가전': ['가습기', '에어프라이어', '전자레인지', '무선청소기', '로봇청소기', '정수기', '커피머신', '공기청정기', '제습기', '전기장판', '헤어드라이어'],
    '디지털': ['노트북', '보조배터리', '키보드', '무선이어폰', '모니터', '스마트워치', '마우스', '태블릿', 'sd카드', '고속충전기'],
    '인테리어': ['베개', '매트리스', '행거', '의자', '암막커튼', '책상', '이불', '러그', '무드등'],
    '반려동물': ['고양이사료', '강아지사료', '강아지간식', '고양이모래', '배변패드', '고양이간식'],
    '스포츠': ['등산화', '요가매트', '수영복', '자전거', '폼롤러', '캠핑의자', '덤벨'],
    '자동차': ['타이어', '차량용방향제', '블랙박스', '엔진오일', '와이퍼', '워셔액'],
    '완구': ['레고', '보드게임', '장난감', '인형', '퍼즐'],
    '문구': ['a4용지', '노트', '볼펜', '포스트잇', '프린터잉크'],
    '패션': ['경량패딩', '롱패딩', '운동화', '양말', '백팩', '슬리퍼', '맨투맨', '후드티'],
}
try:
    from item_guides_data import G as _G
except ImportError:
    _G = {}
FIELDS = [(f, [k for k in ks if k in X or k in _G]) for f, ks in ORDER.items()]
FIELDS = [(f, ks) for f, ks in FIELDS if ks]
FIELD_OF = {k: f for f, ks in ORDER.items() for k in ks}

if __name__ == '__main__':
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # 검색 순서: 분야를 번갈아 가며 검색량 많은 품목부터
    seq, i = [], 0
    while any(len(ks) > i for ks in ORDER.values()):
        for f, ks in ORDER.items():
            if len(ks) > i and ks[i] in X and not X[ks[i]].get('cat'):
                seq.append(ks[i])
        i += 1
    seq += [k for k in X if k not in seq and not X[k].get('cat')]
    seq = [k for k in PRI if k in seq] + [k for k in seq if k not in PRI]
    items = []
    for k in seq:
        x = X[k]
        items.append({'slug': k, 'name': k, 'group': x['f'], 'q': x.get('q') or [k], 'unit': x.get('cu') or 'none', 'per': x.get('per', 1),
                      'per_label': (x['unit'] + '당') if x.get('unit') else '', 'need': x.get('need') or [k], 'ban': x.get('ban') or [],
                      'minp': x.get('minp', 500), **({'pri': 1} if k in PRI else {}), **({'maxp': x['maxp']} if x.get('maxp') else {})})
    json.dump({'_note': '분야별 최저가 비교 품목 (tools/item_guides_x.py 가 만들어요. 직접 고치지 말고 그 파일을 고치세요)', 'items': items},
              open(os.path.join(ROOT, 'data', 'deals', 'catalog_more.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(items), '품목')
