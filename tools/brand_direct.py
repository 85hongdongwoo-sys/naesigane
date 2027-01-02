"""해외직구·브랜드 페이지 — 브랜드마다 그 브랜드만의 내용(사이즈표·종류 비교·한국판/미국판 차이·관세·정품·관리·영상·사진).
먼저 검색 제외(noindex) 시안 /preview/brand-<이름>/ 으로 보여 드리고, 확인 뒤 공개.
아마존: 사진·가격 저장/표시 안 함(검색 링크만). 쿠팡: 파트너스 상품만(link.coupang.com)."""
import os, re, json, html

E = lambda s: html.escape(str(s), quote=True)
AMZ = lambda q: 'https://www.amazon.com/s?k=' + re.sub(r'\s+', '+', q) + '&tag=naesigane-20'

SHOE_M = [('6', 240), ('6.5', 245), ('7', 250), ('7.5', 255), ('8', 260), ('8.5', 265), ('9', 270), ('9.5', 275), ('10', 280), ('10.5', 285), ('11', 290), ('12', 300)]
SHOE_W = [('5', 220), ('5.5', 225), ('6', 230), ('6.5', 235), ('7', 240), ('7.5', 245), ('8', 250), ('8.5', 255), ('9', 260), ('10', 270)]
TAX_SHOE = ('신발', 13)
TAX_CLOTH = ('옷', 13)

BRANDS = {
 '어그': {
  'ads': [['W6wnA2lw2rU', 'UGG 공식 캠페인 · 첫걸음부터 아이코닉', 151268, 'UGG 공식', '1:21'], ['Co2d9WhSwHA', 'UGG 공식 캠페인 · 나를 표현하는 신발', 46733, 'UGG 공식', '1:01'], ['4RiMEH9q-mM', 'UGG 2022 가을 캠페인', 20203, 'UGG 공식', '1:43']],
  'en': 'UGG', 'kw': '어그', 'tax': TAX_SHOE, 'origin': '중국·베트남 등 (대부분)',
  'title': '어그 사이즈표·종류 비교(타스만·울트라 미니)·직구 관세 계산',
  'desc': '어그(UGG) 미국 사이즈를 mm로 바꾼 표, 타스만·타즈·울트라 미니·슬리퍼 비교, 미국 어그와 호주 어그 차이, 직구 관세 계산, 정품 확인법까지.',
  'h1': '어그(UGG) 사이즈표·종류 비교·직구 관세<br>타스만·울트라 미니·슬리퍼 고르는 법',
  'lead': '어그를 사기 전에 헷갈리는 것만 모았어요. 미국 사이즈를 mm로 바꾼 표, 종류별 장단점, 미국 어그와 호주 어그 차이, 직구할 때 관세가 얼마 붙는지 계산까지 이 페이지에서 끝내고 가세요.',
  'alt': '어그 양털 부츠',
  'sizes': [('여성 사이즈 (US)', [(f'US 여성 {u}', f'{mm}mm') for u, mm in [(5, 220), (6, 230), (7, 240), (8, 250), (9, 260), (10, 270), (11, 280)]]),
            ('남성 사이즈 (US)', [(f'US 남성 {u}', f'{mm}mm') for u, mm in [(7, 250), (8, 260), (9, 270), (10, 280), (11, 290), (12, 300), (13, 310)]])],
  'size_note': '아마존·미국 사이트는 US 사이즈로 팔아요. 같은 발 길이라도 남성 숫자가 여성보다 2 작아요 (260mm = 여성 9 = 남성 8).',
  'tips': [('반 사이즈는 한 치수 작게', '클래식 라인은 반 사이즈가 없어요. 245mm라면 240mm(US 여성 7)를 많이 골라요. 양털이 눌리면서 조금 커져요.'),
           ('두꺼운 양말을 신을 거라면 정사이즈', '양말까지 신는다면 평소 사이즈 그대로가 편해요.'),
           ('발볼이 넓다면', '타스만·슬리퍼는 발볼 여유가 적은 편이라 정사이즈를 추천해요.'),
           ('아이 사이즈', 'Toddler·Kids(Big Kids) 표기가 따로 있어요. 아이는 발이 금방 자라니 5~10mm 여유 있게 고르세요.')],
  'types': [('클래식 미니', 'Classic Mini', '발목 위까지 오는 가장 기본 부츠. 처음 사는 사람에게 무난해요.', '발목이 덮여 가장 따뜻해요', '눈·비에 약해요 (방수 스프레이 필요)', 'UGG Classic Mini II', '어그클래식미니'),
            ('클래식 울트라 미니', 'Classic Ultra Mini', '복숭아뼈 아래까지 오는 짧은 부츠. 바지 위로 보여 요즘 가장 많이 찾아요.', '신고 벗기 편해요', '바지 밑단에 따라 발목이 시려요', 'UGG Classic Ultra Mini', '어그울트라미니'),
            ('타스만', 'Tasman', '자수 테두리가 있는 슬리퍼형. 뒤꿈치가 막혀 있어 밖에서도 신어요.', '바닥이 고무라 외출용으로 써요', '양말 없이 신으면 땀이 차요', 'UGG Tasman', '어그타스만'),
            ('타즈', 'Tazz', '타스만에 두꺼운 플랫폼 밑창을 붙인 모델. 키가 3~5cm 커 보여요.', '키 높이 효과', '무게가 있어요', 'UGG Tazz', '어그타즈'),
            ('코케트·디스케트 슬리퍼', 'Coquette / Disquette', '뒤가 뚫린 털 슬리퍼. 실내·가까운 외출용이에요.', '집에서 신기 가장 편해요', '오래 걷기엔 불편해요', 'UGG Coquette', '어그슬리퍼'),
            ('귀마개', 'Earmuff', '양털 귀마개. 겨울 선물로 많이 사요.', '가볍고 선물용으로 좋아요', '사이즈 조절 폭이 작아요', 'UGG earmuff', '어그귀마개')],
  'vs': ('미국 어그 vs 호주 어그, 뭐가 달라요?',
         '<p><b>UGG(어그)</b>는 미국 회사 데커스 브랜즈(Deckers Brands)가 상표를 가진 브랜드예요. 한국·미국·유럽 매장과 아마존의 UGG 공식 스토어에서 파는 게 이 제품이에요.</p>'
         '<p>호주에서는 <b>ugg</b>가 양털 부츠를 부르는 보통 이름이라, 여러 호주 회사가 자기 양털 부츠를 어그라고 불러요. 그래서 \'호주 어그\'는 한 회사가 아니라 여러 회사 제품이에요.</p>',
         [('', '미국 UGG', '호주 어그(여러 회사)'), ('만든 곳', '주로 중국·베트남 등', '회사마다 다름 (호주 생산 내세우는 곳 많음)'), ('사는 곳', '국내 매장, 아마존 공식 스토어', '각 회사 홈페이지, 호주 직구'),
          ('디자인', '타스만·울트라 미니 등 유행 모델', '클래식 부츠 위주'), ('A/S·반품', '국내 매장 기준 확인 쉬움', '해외 반품이라 배송비가 커요')]),
  'real': [('판매자 확인', '아마존에서는 \'Ships from Amazon, Sold by Amazon\' 또는 UGG 공식 스토어인지 보세요.'), ('보안 라벨', '정품 안쪽에는 QR 코드·홀로그램이 있는 라벨이 붙어 있어요.'),
           ('값이 너무 싸면 의심', '정가의 절반 아래, 처음 보는 판매자, 리뷰가 거의 없는 상품은 피하세요.'), ('바닥·박음질', '정품 밑창에는 UGG 로고가 깔끔하게 찍혀 있고, 털이 고르게 촘촘해요.')],
  'care': [('처음 신기 전 방수 스프레이', '스웨이드는 물에 약해요. 2~3번 얇게 뿌리고 말리세요.'), ('얼룩은 스웨이드 솔로', '마른 상태에서 결 방향으로 솔질하고, 진한 얼룩은 스웨이드 전용 클리너를 써요.'),
           ('물빨래는 피하기', '젖으면 그늘에서 신문지를 넣어 말리세요. 드라이어·난로 앞은 가죽이 줄어요.'), ('보관', '여름엔 신문지를 넣어 모양을 잡고, 습기 없는 곳에 두세요.')],
  'faq': [('어그 사이즈는 어떻게 골라요?', '어그 클래식 라인은 반 사이즈가 없어요. 평소 반 사이즈(예: 245mm)라면 한 치수 작게(240mm, US 여성 7) 고르는 게 일반적이에요. 양털이 신을수록 눌려 조금 커지기 때문이에요. 타스만·슬리퍼는 정사이즈로 많이 신어요.'),
          ('어그 남자 사이즈와 여자 사이즈는 어떻게 달라요?', '같은 발 길이라도 US 남성 사이즈 숫자가 여성보다 2 작아요. 예를 들어 260mm는 US 여성 9, US 남성 8이에요. 아마존에서는 Women/Men 표시를 꼭 확인하세요.'),
          ('미국 어그랑 호주 어그는 뭐가 달라요?', '우리가 아는 UGG 브랜드는 미국 회사(데커스 브랜즈)가 상표를 가진 브랜드예요. 호주에서는 어그가 양털 부츠를 부르는 보통 이름이라, 여러 호주 회사가 각자 만든 양털 부츠를 어그라고 팔아요.'),
          ('어그 직구하면 관세가 붙어요?', '미국에서 보내는 물건은 200달러까지 관세·부가세가 없어요. 넘으면 신발 관세와 부가세가 붙어요. 어그는 대부분 중국·베트남 등에서 만들어서, 미국산에만 주는 한미 FTA 관세 0%를 받기 어려워요.'),
          ('정품인지 어떻게 확인해요?', '아마존에서는 판매자가 Amazon.com 또는 UGG 공식 스토어인지 먼저 보세요. 정품 안쪽에는 보안 라벨(QR 코드·홀로그램)이 붙어 있어요.'),
          ('어그는 물빨래해도 돼요?', '물에 담가 빨면 스웨이드가 뻣뻣해지고 얼룩이 생기기 쉬워요. 겉은 스웨이드 전용 솔과 클리너로 닦고, 처음 신기 전에 방수 스프레이를 뿌려 두세요.'),
          ('타스만과 타즈 중 뭐가 나아요?', '타스만은 밑창이 얇아 가볍고 편하고, 타즈는 두꺼운 플랫폼이라 키가 커 보이지만 무게가 있어요. 오래 걷는다면 타스만, 코디가 중요하면 타즈를 많이 골라요.')],
  'vids': [['ThaHachbPfE', '어그 종류별 완전 분석 · 타즈 vs 타스만 vs 클래식', 123575, 'haeyoo 해유', '12:17'],
           ['uot9dTZhejE', '어그 타스만 장단점 리뷰 · 코디 및 사이즈 추천', 46450, '키모프 KIMOFF', '4:22'],
           ['vWHg1_CXvdo', '남자 어그부츠 리뷰 (사이즈·착용감)', 116192, '핏더사이즈', '11:23'],
           ['gj242LHk1WY', '미국 어그, 호주 어그 뭐가 다른 걸까', 39728, '자유로운 자유네', '3:38'],
           ['d1N7JdMsJfE', '어그 종류별 추천, 장단점·사이즈·싸게 사는 법', 30776, '매일사는여자 가비', '20:08']],
  'rail': [('230mm', 'US 여성 6'), ('240mm', 'US 여성 7'), ('250mm', '여성 8 · 남성 7'), ('260mm', '여성 9 · 남성 8'), ('270mm', 'US 남성 9')],
  'cp_rx': r'\bUGG\b|어그\s*오스트레일리아|어그\(UGG\)',
 },
 '노스페이스': {
  'ads': [['W9hJNGpSJIU', '노스페이스 공식 광고 · 재킷 그 이상', 11683485, 'The North Face 공식', '1:29'], ['vgM4jfii4B8', '노스페이스 공식 광고 · Have You Ever?', 138476, 'The North Face 공식', '1:00'], ['EgRZL85SO2U', '노스페이스 X 세실리에 반센 25 가을 컬렉션', 6097, 'The North Face 공식', '1:38']],
  'en': 'The North Face', 'kw': '노스페이스', 'tax': TAX_CLOTH, 'origin': '베트남·중국 등 (대부분)',
  'title': '노스페이스 눕시 사이즈·패딩 종류 비교·한국판 미국판 차이',
  'desc': '노스페이스 눕시·에코 눕시·경량패딩·롱패딩 비교, 한국 사이즈(90·95·100)와 미국 사이즈(S·M·L) 바꾸기, 한국판과 미국판 차이, 직구 관세 계산까지.',
  'h1': '노스페이스 눕시 사이즈·패딩 종류 비교<br>한국판 vs 미국판, 직구하면 얼마?',
  'lead': '노스페이스 패딩은 이름이 비슷한 모델이 많고, 한국판과 미국판이 서로 달라서 헷갈려요. 모델별 차이, 사이즈 바꾸기, 직구할 때 세금까지 정리했어요.',
  'alt': '노스페이스 패딩',
  'sizes': [('상의 사이즈 (남성)', [('85 (한국)', 'XS'), ('90', 'S (아시아)'), ('95', 'M (아시아) · 미국 S 정도'), ('100', 'L (아시아) · 미국 M 정도'), ('105', 'XL (아시아) · 미국 L 정도'), ('110', 'XXL (아시아) · 미국 XL 정도')]),
            ('상의 사이즈 (여성)', [('80 (한국)', 'XS'), ('85', 'S'), ('90', 'M · 미국 S 정도'), ('95', 'L · 미국 M 정도'), ('100', 'XL · 미국 L 정도')])],
  'size_note': '한국 노스페이스는 85·90·95처럼 숫자로, 미국판은 S·M·L로 팔아요. 미국판은 같은 글자라도 한 치수 정도 크게 나온다는 후기가 많아요. 정확한 치수는 상품 상세의 가슴둘레(cm·인치)로 비교하세요.',
  'tips': [('가슴둘레로 비교', '평소 입는 패딩을 펼쳐 겨드랑이 끝에서 끝까지 잰 값 × 2와, 상품 상세 가슴둘레를 비교하면 가장 정확해요.'),
           ('미국판은 한 치수 작게', '미국 노스페이스는 품이 넉넉한 편이라, 한국 100을 입는다면 미국 M을 많이 골라요.'),
           ('눕시는 짧은 기장', '눕시는 허리 위로 오는 짧은 기장이에요. 엉덩이까지 덮고 싶다면 롱패딩이나 다른 모델을 보세요.'),
           ('안에 두껍게 입는다면', '니트·후리스를 겹쳐 입을 거라면 평소 사이즈 그대로가 편해요.')],
  'types': [('1996 레트로 눕시', 'Nuptse 1996', '박스형 짧은 기장의 대표 모델. 미국판·한국판 모두 있어요.', '가장 따뜻하고 상징적인 디자인', '부피가 커요', 'North Face 1996 Retro Nuptse', '노스페이스눕시'),
            ('에코 눕시', 'Eco Nuptse (한국)', '한국 노스페이스(화이트라벨 등)에서 나오는 친환경 충전재 눕시.', '국내 매장에서 사이즈 교환이 쉬워요', '미국판과 디자인·충전재가 달라요', 'North Face Nuptse', '노스페이스에코눕시'),
            ('경량패딩', 'Light Down', '얇고 가벼운 패딩. 가을·초겨울이나 겨울 이너로 입어요.', '가볍고 접어서 들고 다녀요', '한겨울 단독으로는 추워요', 'North Face light down jacket', '노스페이스경량패딩'),
            ('롱패딩', 'Long Down', '무릎 근처까지 오는 긴 패딩. 학생·출퇴근용으로 많이 사요.', '하체까지 따뜻해요', '앉을 때 불편, 무거워요', 'North Face long down parka', '노스페이스롱패딩'),
            ('히말라얀', 'Himalayan', '두꺼운 원정용 패딩. 아주 추운 날 입어요.', '가장 따뜻한 라인', '값이 비싸고 부피가 커요', 'North Face Himalayan down', '노스페이스히말라얀'),
            ('후리스', 'Fleece (Denali 등)', '털 소재 재킷. 봄·가을 겉옷이나 패딩 이너로 입어요.', '가볍고 관리 쉬워요', '바람이 잘 통해요', 'North Face Denali fleece', '노스페이스후리스')],
  'vs': ('한국 노스페이스 vs 미국 노스페이스, 뭐가 달라요?',
         '<p><b>노스페이스</b>는 미국 브랜드예요. 한국에서는 국내 회사(영원아웃도어)가 운영하면서, 한국에서만 파는 <b>화이트라벨</b> 같은 라인과 한국 체형에 맞춘 사이즈를 따로 만들어요.</p>'
         '<p>그래서 같은 \'눕시\'라도 한국판과 미국판은 핏·충전재·색이 다를 수 있어요. 미국판을 사려면 미국 공식몰·아마존을, 한국판은 국내 매장·온라인몰을 이용해요.</p>',
         [('', '한국판', '미국판'), ('사이즈 표기', '85·90·95·100 (숫자)', 'XS·S·M·L (글자)'), ('핏', '한국 체형 기준', '품이 넉넉한 편'),
          ('라인', '화이트라벨·에코 눕시 등 한국 전용', '레트로 눕시·히말라얀 등'), ('교환·A/S', '국내 매장에서 쉬움', '해외 반품, 배송비 큼')]),
  'real': [('판매자 확인', '아마존에서는 \'Sold by Amazon\' 또는 The North Face 공식 스토어인지 보세요. 국내는 공식 매장·공식 온라인몰이 안전해요.'),
           ('라벨·태그', '정품은 안쪽 라벨 글씨가 깔끔하고, 제품 정보 태그(품번)가 붙어 있어요. 품번을 검색하면 같은 상품이 나와요.'),
           ('로고 자수', '가슴·등 로고 자수가 고르고 실밥이 깔끔해요. 글자 간격이 어색하면 의심하세요.'),
           ('값이 너무 싸면 의심', '눕시가 정가의 절반 아래라면 가품일 가능성이 커요.')],
  'care': [('다운 전용 세제로 손세탁·울코스', '일반 세제는 털의 기름기를 빼서 보온력이 떨어져요.'), ('말릴 때 두드리기', '건조기 저온이나 그늘에서 말리면서 손으로 두드리면 털이 다시 부풀어요.'),
           ('드라이클리닝은 피하기', '드라이 용제가 다운의 기름을 빼앗아요. 제품 라벨을 먼저 확인하세요.'), ('보관', '압축하지 말고 넉넉한 곳에 걸어 두세요.')],
  'faq': [('노스페이스 눕시 사이즈는 어떻게 골라요?', '한국판은 평소 입는 숫자 사이즈(95·100 등)대로, 미국판은 품이 넉넉한 편이라 한 치수 작게 고르는 사람이 많아요. 가장 정확한 건 상품 상세의 가슴둘레를 평소 입는 옷과 비교하는 거예요.'),
          ('한국 노스페이스랑 미국 노스페이스는 뭐가 달라요?', '한국은 국내 회사가 운영하면서 화이트라벨 같은 한국 전용 라인과 한국 체형 사이즈를 따로 만들어요. 같은 이름이라도 핏·충전재·색이 다를 수 있어요.'),
          ('노스페이스 직구하면 관세가 붙어요?', '미국에서 보내면 200달러까지 관세·부가세가 없어요. 넘으면 옷 관세와 부가세가 붙어요. 대부분 베트남·중국 등에서 만들어서 한미 FTA 관세 0%는 받기 어려워요.'),
          ('눕시와 롱패딩 중 뭐가 따뜻해요?', '같은 충전량이라면 몸을 더 많이 덮는 롱패딩이 따뜻하게 느껴져요. 눕시는 짧아서 활동하기 편하고, 상체 보온력은 높은 편이에요.'),
          ('노스페이스 패딩 세탁은 어떻게 해요?', '다운 전용 세제로 손세탁하거나 세탁기 울코스로 빨고, 말릴 때 두드려 털을 살려 주세요. 드라이클리닝은 보온력이 떨어질 수 있어요.'),
          ('경량패딩은 한겨울에도 입을 수 있어요?', '단독으로는 추워요. 한겨울엔 코트·두꺼운 패딩 안에 이너로 입으면 좋아요.')],
  'vids': [['uvp6wVM5jjI', '한국 노스페이스 패딩은 미국과 다릅니다', 430685, '다나옷', '5:30'],
           ['y0u3tJVXklg', '눕시 사기 전 꼭 보세요, 눕시 모델별 비교 (1992·1996·노벨티)', 272164, '페플TV', '15:24'],
           ['uEf7S8E94Lk', '노스페이스 눕시 패딩 성능 비교', 329421, '다나옷', '6:30'],
           ['cC6HxY9PgN4', '노스페이스 눕시 사이즈·색·라인별 리뷰', 103048, '워니하우스', '11:24'],
           ['4S3-0h2o4zs', '노스페이스 에코 눕시 사이즈·스타일링', 77022, '허율', '3:48']],
  'rail': [('한국 95', '미국 S 정도'), ('한국 100', '미국 M 정도'), ('한국 105', '미국 L 정도')],
  'cp_rx': r'노스페이스|NORTH\s*FACE',
 },
 '나이키': {
  'ads': [['rKo-vh1GNM8', '나이키 코리아 광고 · 너라는 위대함을 믿어', 10761745, 'NIKE KOREA 공식', '1:01'], ['-SBsT032jVI', '나이키 코리아 광고 · 새로운 미래', 5652306, 'NIKE KOREA 공식', '1:44'], ['0bD2O2NpKdc', '나이키 코리아 광고 · 너만의 무늬가 우리의 무기', 956927, 'NIKE KOREA 공식', '1:11']],
  'en': 'Nike', 'kw': '나이키', 'tax': TAX_SHOE, 'origin': '베트남·중국·인도네시아 등',
  'title': '나이키 사이즈표(US→mm)·에어포스·보메로 사이즈 팁·직구 관세',
  'desc': '나이키 신발 US 사이즈를 mm로 바꾼 표(남성·여성·GS), 에어포스1·덩크·보메로 사이즈 고르는 요령, 우먼스·GS 차이, 직구 관세 계산까지.',
  'h1': '나이키 사이즈표 (US → mm)<br>에어포스·덩크·보메로 사이즈 고르는 법',
  'lead': '나이키는 모델마다 발 느낌이 달라서 같은 사이즈라도 크거나 작게 느껴져요. US 사이즈를 mm로 바꾼 표, 모델별 사이즈 요령, 우먼스·GS 차이, 직구 세금까지 정리했어요.',
  'alt': '나이키 운동화',
  'sizes': [('남성 사이즈 (US Men)', [(f'US 남성 {u}', f'{mm}mm') for u, mm in SHOE_M]), ('여성 사이즈 (US Women)', [(f'US 여성 {u}', f'{mm}mm') for u, mm in SHOE_W])],
  'size_note': '나이키는 같은 발 길이라도 여성 숫자가 남성보다 1.5 커요 (250mm = 남성 7 = 여성 8.5). GS(Grade School)는 3.5Y~7Y로 225~250mm 정도예요.',
  'tips': [('에어포스1은 크게 나와요', '앞코가 넉넉해 평소보다 5mm 작게 신는 사람이 많아요. 발볼이 넓다면 정사이즈가 편해요.'),
           ('덩크는 정사이즈', '덩크는 폭이 좁은 편이라 대부분 정사이즈, 발볼이 넓으면 5mm 크게 골라요.'),
           ('러닝화(보메로 등)는 정사이즈~5mm 크게', '달릴 때 발이 부어서, 앞코에 엄지손톱만큼 여유가 있는 게 좋아요.'),
           ('남자가 우먼스·GS를 살 때', '우먼스·GS에만 나오는 색이 있어요. 남성 260mm라면 우먼스 9.5, GS는 7Y(250mm)가 가장 커요.')],
  'types': [('에어포스 1', 'Air Force 1', '흰색 가죽 농구화 디자인의 대표 모델.', '어디에나 잘 어울려요', '무겁고 크게 나와요', 'Nike Air Force 1', '나이키에어포스'),
            ('덩크 로우', 'Dunk Low', '색 조합이 많은 인기 모델.', '색이 다양해요', '폭이 좁은 편이에요', 'Nike Dunk Low', '나이키덩크'),
            ('보메로', 'Vomero', '쿠션이 두꺼운 러닝화.', '오래 걸어도 편해요', '무게가 있어요', 'Nike Vomero', '나이키보메로'),
            ('에어맥스', 'Air Max', '뒤꿈치에 에어가 보이는 쿠션 운동화.', '쿠션이 좋아요', '모델마다 사이즈 느낌이 달라요', 'Nike Air Max', '나이키에어맥스'),
            ('코르테즈', 'Cortez', '얇은 밑창의 클래식 러닝화.', '가볍고 날렵해요', '쿠션이 얇아요', 'Nike Cortez', '나이키코르테즈'),
            ('패딩·점퍼', 'Jacket', '나이키 윈터 재킷·패딩.', '운동복과 잘 어울려요', '아시아·미국 사이즈가 달라요', 'Nike puffer jacket', '나이키패딩')],
  'vs': ('우먼스 · GS · 남성, 뭐가 달라요?',
         '<p>나이키는 같은 모델을 <b>남성(Men)</b>, <b>여성(Women, 우먼스)</b>, <b>GS(Grade School, 큰 아이)</b>로 나눠 팔아요. 디자인은 같아도 사이즈 표기와 값이 달라요.</p>'
         '<p>GS는 7Y(250mm)까지 나오고 값이 싼 편이라, 발이 작은 어른이 많이 사요. 다만 소재나 쿠션이 성인용과 조금 다를 수 있어요.</p>',
         [('', '남성', '여성(우먼스)', 'GS'), ('250mm', 'US 7', 'US 8.5', '7Y'), ('240mm', 'US 6', 'US 7.5', '6Y'), ('230mm', '-', 'US 6', '5Y'), ('특징', '사이즈 폭 넓음', '여성 전용 색', '값이 싼 편')]),
  'real': [('판매처', '나이키 공식몰, 아마존 \'Sold by Amazon\'·Nike 공식 스토어, 국내 공식 매장이 안전해요. 한정판은 리셀 가품이 많아요.'),
           ('박스 라벨', '박스 라벨의 품번(예: CW2288-111)과 신발 안쪽 태그의 품번이 같아야 해요.'), ('박음질·로고', '스우시 로고 모양과 박음질이 고르게 마감돼 있어요.'),
           ('값이 너무 싸면 의심', '인기 한정판이 정가보다 싸다면 의심하세요.')],
  'care': [('흰 가죽은 바로 닦기', '에어포스처럼 흰 가죽은 더러워지면 바로 젖은 천으로 닦아요.'), ('세탁기는 피하기', '접착이 약해질 수 있어요. 솔과 운동화 클리너로 손세탁해요.'),
           ('주름 방지', '신지 않을 땐 슈트리나 신문지를 넣어 두세요.'), ('그늘에서 말리기', '직사광선·드라이어는 변색과 변형의 원인이에요.')],
  'faq': [('나이키 사이즈는 mm로 몇이에요?', 'US 남성 8은 260mm, US 남성 9는 270mm예요. 여성은 같은 길이에 숫자가 1.5 커서 250mm가 US 여성 8.5예요. 위 표에서 바로 확인하세요.'),
          ('에어포스1은 정사이즈로 사요?', '에어포스1은 크게 나온다는 후기가 많아 평소보다 5mm 작게 신는 사람이 많아요. 발볼이 넓다면 정사이즈가 편해요.'),
          ('남자가 우먼스를 사도 돼요?', '네, 디자인이 같다면 길이만 맞추면 돼요. 남성 260mm라면 우먼스 9.5를 고르세요. 폭이 조금 좁게 느껴질 수 있어요.'),
          ('GS는 어른이 신어도 돼요?', 'GS는 7Y(250mm)까지 나와서 발이 작은 어른도 신어요. 값이 싼 대신 소재·쿠션이 성인용과 조금 다를 수 있어요.'),
          ('나이키 직구하면 관세가 붙어요?', '미국에서 보내면 200달러까지 관세·부가세가 없어요. 넘으면 신발 관세와 부가세가 붙어요. 나이키는 대부분 베트남·중국·인도네시아에서 만들어서 FTA 관세 0%는 받기 어려워요.'),
          ('러닝화 사이즈는 어떻게 골라요?', '달릴 때 발이 부어서 앞코에 엄지손톱만큼 여유가 있는 게 좋아요. 평소 사이즈나 5mm 크게 고르세요.')],
  'vids': [['ZDhhMiNK9GE', '나이키 에어포스 1 내 사이즈는? 정사이즈? 반업?', 64073, 'Perfitt', '4:32'],
           ['BkOf5zTwwbo', '에어포스 GS & 우먼스 사이즈 비교', 95497, '지람TV', '3:08'],
           ['8iI8zeuen0M', '남자가 나이키 우먼스 살 때 사이즈 선택 요령', 65604, 'b급TV', '3:55'],
           ['yir0GfbU3Ls', '나이키 보메로 플러스 2개월 실착, 단점부터', 63299, '요즘 아빠, Mr.5AM', '7:38'],
           ['qaFC9pfz90s', '좋다는 러닝화인데 불편했습니다 (보메로 플러스)', 91618, '보통러너, 김보통', '11:02']],
  'rail': [('250mm', '남성 7 · 여성 8.5'), ('260mm', '남성 8 · 여성 9.5'), ('270mm', 'US 남성 9'), ('280mm', 'US 남성 10')],
  'cp_rx': r'나이키|NIKE',
 },
 '뉴발란스': {
  'ads': [['QjUiywy1aNQ', '뉴발란스 역사 · 회색이 대표색이 된 이야기 (Grey Days)', 2184375, 'New Balance 공식', '7:13'], ['ThjleyszaCc', '뉴발란스 메이드 인 UK 공장 영상', 20086, 'New Balance 공식', '1:00'], ['7omx62s9wio', '뉴발란스 코리아 CRT300 광고', 118686, '뉴발란스 코리아 공식', '2:10'], ['leOp-ttjhm4', '뉴발란스 코리아 2024 Run your way 캠페인', 22953, '뉴발란스 코리아 공식', '1:35']],
  'en': 'New Balance', 'kw': '뉴발란스', 'tax': TAX_SHOE, 'origin': '모델마다 다름 (990·992·993 일부는 미국산)',
  'title': '뉴발란스 사이즈표·발볼(D·2E·4E)·530·993 사이즈 팁·미국산 FTA 관세',
  'desc': '뉴발란스 US 사이즈를 mm로 바꾼 표, 발볼 D·2E·4E 고르는 법, 530·993·990 사이즈 팁, 메이드 인 USA 모델은 FTA 관세 0% 되는지까지.',
  'h1': '뉴발란스 사이즈표 · 발볼 고르는 법<br>530·993·990 사이즈와 미국산 관세',
  'lead': '뉴발란스는 길이만큼 발볼(폭) 선택이 중요하고, 990·993처럼 미국에서 만든 모델은 직구 세금이 달라질 수 있어요. 사이즈·발볼·모델 비교와 세금 계산까지 정리했어요.',
  'alt': '뉴발란스 운동화',
  'sizes': [('남성 사이즈 (US Men)', [(f'US 남성 {u}', f'{mm}mm') for u, mm in SHOE_M]), ('여성 사이즈 (US Women)', [(f'US 여성 {u}', f'{mm}mm') for u, mm in SHOE_W]),
            ('발볼(폭) 표기', [('B', '여성 보통'), ('D', '남성 보통 · 여성 넓음'), ('2E (EE)', '남성 넓음'), ('4E (EEEE)', '남성 아주 넓음')])],
  'size_note': '같은 길이라도 여성 숫자가 남성보다 1.5 커요 (260mm = 남성 8 = 여성 9.5). 사이즈 옆 글자(D·2E 등)는 발볼 폭이에요.',
  'tips': [('발볼이 넓으면 2E', '평소 신발이 옆으로 조이면 길이를 키우지 말고 2E(넓은 폭)를 고르세요.'),
           ('530은 정사이즈~5mm 작게', '530은 넉넉하다는 후기가 많아 정사이즈나 5mm 작게 고르는 사람이 많아요.'),
           ('993·990은 정사이즈', '993·990은 대부분 정사이즈로 신고, 발볼이 넓으면 2E를 봐요.'),
           ('키즈 사이즈', '키즈는 GS처럼 큰 아이 사이즈가 있어 발 작은 어른도 많이 사요.')],
  'types': [('530', 'MR530', '은색 포인트의 레트로 러닝화. 가장 많이 찾는 모델이에요.', '가볍고 코디가 쉬워요', '쿠션이 얇은 편', 'New Balance 530', '뉴발란스530'),
            ('993', 'MR993', '미국에서 만드는 프리미엄 러닝화.', '쿠션과 착화감이 좋아요', '값이 비싸요', 'New Balance 993 Made in USA', '뉴발란스993'),
            ('990 (v6 등)', 'M990', '990 시리즈 최신 모델. 미국산 라인이에요.', '오래 신어도 편해요', '값이 비싸요', 'New Balance 990v6', '뉴발란스990'),
            ('2002R', 'M2002R', '쿠션 좋은 레트로 러닝화.', '쿠션·통기성', '부피감이 있어요', 'New Balance 2002R', '뉴발란스2002'),
            ('327', 'MS327', '큰 N 로고의 캐주얼 모델.', '디자인이 독특해요', '밑창이 딱딱한 편', 'New Balance 327', '뉴발란스327'),
            ('키즈', 'Kids', '아이·큰 아이용 사이즈.', '값이 싸요', '소재가 성인용과 달라요', 'New Balance kids sneakers', '뉴발란스키즈')],
  'vs': ('메이드 인 USA 모델은 직구 세금이 달라요',
         '<p>뉴발란스는 미국 브랜드이고, <b>990·992·993</b> 등 일부 모델은 미국 공장에서 만들어요 (상품명에 \'Made in USA\'). 미국산이면 200달러를 넘어도 한미 FTA로 <b>관세 0%</b>를 받을 수 있어요 (부가세 10%는 붙어요).</p>'
         '<p>다만 같은 990이라도 상품마다 원산지가 다를 수 있어요. 상품 상세의 원산지(Country of Origin)를 꼭 확인하고, 판매처가 원산지 증명을 해 주는지 보세요. 한국에서는 국내 회사(이랜드)가 운영해요.</p>',
         [('', '미국산 (Made in USA)', '그 밖의 나라'), ('해당 모델', '990·992·993 등 일부', '530·327·2002R 등 대부분'), ('200달러 넘으면', '관세 0% (FTA) + 부가세', '관세 13% + 부가세'), ('확인할 것', '원산지 표기·증명', '-')]),
  'real': [('판매처', '뉴발란스 공식몰, 아마존 \'Sold by Amazon\'·공식 스토어, 국내 공식 매장이 안전해요.'), ('품번 확인', '신발 안쪽 태그와 박스 라벨의 품번·사이즈가 같아야 해요.'),
           ('미국산 표기', '993·990 정품은 안쪽 태그와 깔창에 Made in USA 표기가 있어요.'), ('값이 너무 싸면 의심', '993·990이 정가보다 훨씬 싸면 의심하세요.')],
  'care': [('스웨이드는 마른 솔로', '993·990의 스웨이드는 물에 약해요. 마른 솔로 결 따라 털어요.'), ('방수 스프레이', '처음 신기 전에 뿌려 두면 얼룩이 덜 생겨요.'),
           ('메쉬는 중성세제', '메쉬 부분은 중성세제를 묻힌 칫솔로 살살 닦아요.'), ('그늘에서 말리기', '젖으면 신문지를 넣어 그늘에서 말려요.')],
  'faq': [('뉴발란스 사이즈는 mm로 몇이에요?', 'US 남성 8은 260mm, US 남성 9는 270mm예요. 여성은 같은 길이에 숫자가 1.5 커서 250mm가 US 여성 8.5예요.'),
          ('뉴발란스 D와 2E는 뭐가 달라요?', '발볼(폭) 표기예요. 남성은 D가 보통, 2E가 넓은 폭, 4E가 아주 넓은 폭이에요. 발볼이 넓다면 길이를 키우지 말고 2E를 고르세요.'),
          ('530은 정사이즈로 사요?', '530은 넉넉하다는 후기가 많아 정사이즈나 5mm 작게 고르는 사람이 많아요.'),
          ('993·990은 관세가 안 붙어요?', '미국에서 만든 모델이라면 200달러를 넘어도 한미 FTA로 관세 0%를 받을 수 있어요. 부가세 10%는 붙어요. 원산지가 미국인지, 원산지 증명이 되는지 꼭 확인하세요.'),
          ('뉴발란스 키즈는 어른이 신어도 돼요?', '큰 아이 사이즈는 250mm 정도까지 나와서 발이 작은 어른도 신어요. 소재·쿠션이 성인용과 조금 달라요.'),
          ('한국 뉴발란스와 미국 뉴발란스는 같아요?', '같은 브랜드지만 한국은 국내 회사가 운영해서 한국 한정 색이나 모델이 있어요. 미국산 모델은 미국 공식몰·아마존에서 종류가 더 많아요.')],
  'vids': [['F3HCc_zRhfU', '뉴발란스 993 사이즈, 정사이즈 vs 반업? 발볼? 맨즈 우먼즈?', 294064, '뉴발이', '16:00'],
           ['j7u4qMZlH-c', '뉴발란스 993 솔직 후기 및 사이즈 팁', 68064, '디니버스 Deaniverse', '4:06'],
           ['wcYKXOTVKog', '뉴발란스 530 화이트 리뷰, 사이즈 꿀팁', 67652, '언더쿠로 underkkuro', '5:17'],
           ['nAjwuj_tu_M', '뉴발란스 MR530 전 컬러 비교', 115603, '꽃나나', '7:52'],
           ['vcXmo7QXgcM', '뉴발란스 990 vs 993 비교 (디자인·착용샷·사이즈·가격)', 59736, 'BAEKstage 백스테이지', '18:39']],
  'rail': [('250mm', '남성 7 · 여성 8.5'), ('260mm', '남성 8 · 여성 9.5'), ('270mm', 'US 남성 9'), ('발볼 넓음', '2E')],
  'cp_rx': r'뉴발란스|NEW\s*BALANCE',
 },
}

CSS = ('.bdt{width:100%;border-collapse:collapse;font-size:14.5px;margin:6px 0}.bdt th,.bdt td{padding:9px 10px;border-bottom:1px solid #33333f;text-align:left;vertical-align:top}'
       '.bdt th{color:#bdbdcf;font-weight:400;font-size:13px;white-space:nowrap}.bdt td b{font-weight:500;color:#f6f6fa}.bdt .n{text-align:right;white-space:nowrap}'
       '.tw{overflow-x:auto}.bfig{margin:0 0 14px;border-radius:16px;overflow:hidden;position:relative}.bfig img{width:100%;height:300px;object-fit:cover;display:block}'
       '.bfig figcaption{position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.55);color:#e6e6f0;padding:2px 8px;border-radius:6px}.bfig a{color:#e6e6f0}'
       '.calc{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:8px 0}.calc label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#bdbdcf}'
       '.calc input,.calc select{height:40px;border:1px solid #33333f;border-radius:10px;background:#17171f;color:#f6f6fa;padding:0 10px;font:inherit;font-size:15px}'
       '.cres{margin-top:10px;padding:12px 14px;border-radius:12px;background:#24242f;font-size:15px;line-height:1.7}.cres b{color:#ff5c6c;font-weight:500}'
       '.tps{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}.tp{background:#1c1c26;border:1px solid #33333f;border-radius:14px;padding:14px}'
       '.tp h3{margin:0 0 4px;font-size:16.5px;font-weight:500}.tp h3 small{color:#bdbdcf;font-weight:400;font-size:12.5px;margin-left:6px}.tp p{margin:4px 0;font-size:14px;line-height:1.6}'
       '.tp .pl{color:#5fd4c4}.tp .mi{color:#ffb0c8}.tp .vol{font-size:12.5px;color:#bdbdcf}.tp a.go{display:inline-block;margin-top:8px;font-size:13px;padding:5px 11px;border-radius:9px;background:#2c2a45;color:#e6e6f0;text-decoration:none}'
       '.ck li{margin:0 0 8px;line-height:1.6}.kw2 a small{margin-left:4px;color:#bdbdcf}')


try:
    import brand_more as _bm
except ImportError:
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location('brand_more', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brand_more.py'))
    _bm = _iu.module_from_spec(_sp); _sp.loader.exec_module(_bm)
for _n, _x in _bm.EXTRA.items():
    if _n in BRANDS:
        BRANDS[_n].setdefault('more', []).extend(_x.get('more', []))
        BRANDS[_n]['faq'] = BRANDS[_n]['faq'] + _x.get('faq2', [])
BRANDS.update(_bm.B)
SUMS = _bm.SUMS


def build_one(ROOT, write, name, kwA, pool, pdk, path=None, live=False, head=''):
    B = BRANDS[name]
    path = path or f'/preview/brand-{name}/'
    def vol(k):
        v = (kwA.get(k) or [0])[0]
        return v if isinstance(v, int) else 0
    ph = pdk.photo(ROOT, 'b:' + name)
    kws = sorted([(v[0], k) for k, v in kwA.items() if k.startswith(B['kw']) and isinstance(v[0], int) and v[0] >= 200], reverse=True)[:30]
    size_kw = sum(v for v, k in kws if '사이즈' in k)
    cp = [x for x in (pool or []) if re.search(B['cp_rx'], x.get('n', ''), re.I) and str(x.get('l', '')).startswith('https://link.coupang.com/')][:8]
    tps = ''.join(f'<article class="tp" id="t{i}"><h3>{E(k)}<small>{E(en)}</small></h3><p>{E(d)}</p><p class="pl">좋은 점 · {E(g)}</p><p class="mi">아쉬운 점 · {E(b)}</p>'
                  + f'<a class="go" href="{E(AMZ(q))}" target="_blank" rel="nofollow sponsored noopener">아마존에서 보기 ↗</a></article>' for i, (k, en, d, g, b, q, kk) in enumerate(B['types']))
    sizes = ''.join(f'<h3>{E(t)}</h3><div class="tw"><table class="bdt"><tbody>' + ''.join(f'<tr><td>{E(a)}</td><td class="n">{E(c)}</td></tr>' for a, c in rows) + '</tbody></table></div>' for t, rows in B['sizes'])
    vt, vhtml, vrows = B['vs']
    vtab = '<div class="tw"><table class="bdt"><thead><tr>' + ''.join(f'<th>{E(c)}</th>' for c in vrows[0]) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{E(c)}</td>' for c in r) + '</tr>' for r in vrows[1:]) + '</tbody></table></div>'
    li = lambda L: '<ul class="ck">' + ''.join(f'<li><b>{E(a)}:</b> {E(b)}</li>' for a, b in L) + '</ul>'
    tnm, trate = B['tax']
    calc_js = ('<script>(function(){var u=document.getElementById("cu"),r=document.getElementById("cr"),o=document.getElementById("co"),t=document.getElementById("ct");'
               f'function f(){{var usd=+u.value||0,rate=+r.value||0,us=o.value==="us";var won=usd*rate;var free=usd<=200;var duty=free||us?0:won*{trate / 100};var vat=free?0:(won+duty)*0.1;'
               't.innerHTML=free?"<b>"+Math.round(won).toLocaleString()+"원</b> · 200달러 이하라 관세·부가세 없음":"상품값 "+Math.round(won).toLocaleString()+"원 + 관세 "+Math.round(duty).toLocaleString()+"원 + 부가세 "+Math.round(vat).toLocaleString()+"원 = <b>"+Math.round(won+duty+vat).toLocaleString()+"원</b>"+(us?" (미국산 FTA 관세 0%)":"")}'
               '[u,r,o].forEach(function(e){e.oninput=f;e.onchange=f});f();'
               'fetch("https://open.er-api.com/v6/latest/USD").then(function(x){return x.json()}).then(function(j){var k=j&&j.rates&&j.rates.KRW;if(k){r.value=Math.round(k);var n=document.getElementById("fxn");if(n)n.textContent="오늘 환율 1달러 = "+Math.round(k).toLocaleString()+"원 ("+(j.time_last_update_utc||"").slice(5,16)+" 기준, 자동 반영)";f()}}).catch(function(){})})()</script>')
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read().replace('</style>', pdk.RECO_CSS + CSS + pdk.VIDEO_CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    fig = (f'<figure class="bfig"><img src="{E(ph["i"])}" alt="{E(B["alt"])}" referrerpolicy="no-referrer"><figcaption><a href="{E(ph["u"])}" target="_blank" rel="noopener">사진 {E(ph["cr"])}</a></figcaption></figure>' if ph else '')
    kp = (f'<div class="kp4"><div><b>{len(B["sizes"][0][1])}칸</b><span>사이즈 바꾸기 표</span></div><div><b>{len(B["faq"])}개</b><span>자주 묻는 질문</span></div>'
          + f'<div><b>200달러</b><span>미국발 면세 한도</span></div><div><b>{len(B["types"])}가지</b><span>모델·종류 비교</span></div></div>')
    body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <a href="/아마존/">해외직구</a> › <span>{E(name)}</span></nav>' + fig
            + f'<section class="bh"><h1>{B["h1"]}</h1><p>{E(B["lead"])}</p>{kp}</section>'
            + f'<section class="rs" id="size"><h2>{E(name)} {E(B.get("size_h", "사이즈표"))}</h2><p class="s">{E(B["size_note"])}</p>{sizes}<h3>{E(B.get("tips_h", "사이즈 고르는 요령"))}</h3>{li(B["tips"])}</section>'
            + f'<section class="rs" id="types"><h2>{E(name)} 모델·종류 비교 · 어떤 게 맞을까</h2><p class="s">많이 찾는 {len(B["types"])}가지를 장단점으로 비교했어요.</p><div class="tps">{tps}</div></section>'
            + f'<section class="rs" id="vs"><h2>{E(vt)}</h2><div class="gd">{vhtml}</div>{vtab}</section>'
            + ''.join(f'<section class="rs" id="m{i}"><h2>{E(t)}</h2><div class="gd">{h}</div></section>' for i, (t, h) in enumerate(B.get('more', [])))
            + f'<section class="rs" id="tax"><h2>{E(name)} 직구 관세 계산</h2><p class="s">미국에서 사면 200달러까지 관세·부가세가 없어요. 넘으면 {tnm} 관세 {trate}%와 부가세 10%가 붙어요 (원산지가 미국이면 FTA로 관세 0%). 이 브랜드 원산지: {E(B["origin"])}.</p>'
            '<div class="calc"><label>상품값 (달러)<input id="cu" type="number" inputmode="decimal" value="150" min="0"></label><label>환율 (원/달러)<input id="cr" type="number" inputmode="decimal" value="1450"></label>'
            '<label>원산지<select id="co"><option value="etc">미국 아닌 나라</option><option value="us">미국 (Made in USA)</option></select></label></div><div class="cres" id="ct"></div><p class="s" id="fxn" style="font-size:12.5px">환율은 오늘 값으로 바꿔 넣어 보세요.</p><p class="s" style="font-size:11.5px">환율 자료: <a href="https://www.exchangerate-api.com" target="_blank" rel="noopener">ExchangeRate-API</a> · 카드 결제 환율과 조금 다를 수 있어요.</p>'
            + li([('200달러는 물건값 기준', '미국 안에서 드는 세금·배송비가 붙으면 넘을 수 있으니 결제 화면 합계를 보세요.'), ('같은 날 들어오면 합쳐질 수 있어요', '같은 날 한국에 들어오는 물건은 합쳐서 세금을 매길 수 있어요.'),
                  ('원산지 확인', '상품 상세의 Country of Origin이나 안쪽 라벨에서 봐요. 정확한 세율은 관세청 관세 계산에서 다시 확인하세요.')]) + '</section>'
            + f'<section class="rs" id="real"><h2>{E(name)} 정품 확인하는 법</h2>{li(B["real"])}</section>'
            + f'<section class="rs" id="care"><h2>{E(name)} 관리법 · 오래 쓰는 법</h2>{li(B["care"])}</section>'
            + f'<section class="rs" id="v"><h2>▶ {E(name)} 영상 {len(B["vids"])}개 · 사이즈·모델 후기</h2><p class="s">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>'
            + pdk.video_cards(B['vids'], name) + ('<ul class="ck">' + ''.join(f'<li><b>{E(v[3])}:</b> {E(SUMS[v[0]])}</li>' for v in B['vids'] if v[0] in SUMS) + '</ul>' if any(v[0] in SUMS for v in B['vids']) else '') + '<p class="s">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요. 조회수와 광고 수익은 원래 채널로 가요.</p></section>'
            + (f'<section class="rs" id="ad"><h2>▶ {E(name)} 공식 광고·캠페인 영상</h2><p class="s">브랜드 공식 유튜브 채널에 올라온 광고·캠페인·컬렉션 영상이에요. 누르면 이 페이지에서 재생돼요.</p>' + pdk.video_cards(B['ads'], '공식') + '</section>' if B.get('ads') else '')
            + ('<section class="rs" id="buy"><h2>쿠팡에서 바로 사기</h2><div class="tps">' + ''.join(f'<a class="tp" href="{E(x["l"])}" target="_blank" rel="sponsored nofollow noopener"><p>{E(x["n"])}</p><p><b style="color:#ff5c6c;font-weight:500">{int(x["p"]):,}원</b></p></a>' for x in cp) + '</div></section>' if cp else '')
            + f'<section class="rs" id="where"><h2>{E(name)} 어디서 사면 좋을까</h2><div class="tw"><table class="bdt"><thead><tr><th></th><th>좋은 점</th><th>확인할 것</th></tr></thead><tbody>'
            '<tr><td>국내 매장·쿠팡</td><td>사이즈 교환이 쉽고 빨리 와요</td><td>직구보다 비쌀 때가 많아요</td></tr>'
            '<tr><td>아마존 (미국)</td><td>세일 때 싸고 종류가 많아요</td><td>200달러 넘으면 세금, 반품 배송비</td></tr></tbody></table></div>'
            f'<p><a class="go" style="display:inline-block;padding:6px 12px;font-size:13px;border-radius:9px;background:#2c2a45;color:#e6e6f0;text-decoration:none" href="{E(AMZ(B["en"]))}" target="_blank" rel="nofollow sponsored noopener">아마존 {E(B["en"])} 전체 보기 ↗ (새 창)</a></p></section>'
            + (f'<section class="rs" id="kw"><h2>{E(name)} 관련 많이 찾는 검색어</h2><p class="s">누르면 그 검색어로 찾아볼 수 있어요.</p><div class="kw2">' + ''.join(f'<a href="/키워드/#/?q={E(k)}">{E(k)}</a>' for v, k in kws) + '</div></section>' if kws else '')
            + f'<section class="rs faq" id="f"><h2>{E(name)} 자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in B['faq']) + '</section>'
            + (pdk.credits_html([(B['alt'], ph)]) if ph else '')
            + '<p class="disc">아마존 링크는 아마존 어소시에이트, 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로 일정액의 수수료를 받을 수 있어요. 사이즈·세율·환율은 바뀔 수 있으니 구매 전에 꼭 확인하세요.</p></main>'
            + calc_js)
    out = tpl[:ms] + body + tpl[me:]
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in B['faq']]}, ensure_ascii=False)
    for kk, v in {'{{TITLE}}': E(B['title'] + ' | 내시간에'), '{{DESC}}': E(B['desc']),
                  '{{HEAD}}': head if live else '<meta name="robots" content="noindex,nofollow">', '{{HOME}}': '/', '<!--LD-->': f'<script type="application/ld+json">{ld}</script>'}.items():
        out = out.replace(kk, v)
    out = out.replace('</body>', pdk.VIDEO_JS + '</body>', 1)
    others = [(live_path(n), n, '') for n in BRANDS if n != name]
    side = [(f'{name} 모델', [(f'#t{i}', t[0], '') for i, t in enumerate(B['types'])]), ('다른 브랜드', others)]
    rt = ('<div class="bx"><h3>사이즈 바로 보기</h3><dl class="kv">' + ''.join(f'<dt>{E(a)}</dt><dd>{E(b)}</dd>' for a, b in B['rail']) + '</dl><a class="btn" href="#size">사이즈표 전체</a></div>'
          f'<div class="bx"><h3>직구 세금</h3><dl class="kv"><dt>200달러 이하</dt><dd>관세·부가세 없음</dd><dt>200달러 넘으면</dt><dd>관세 {trate}% + 부가세 10%</dd></dl><a class="btn" href="#tax">관세 계산하기</a></div>')
    write(path, pdk.unify(out, '/아마존/', side, rt))
    return len(cp)


def live_path(n):
    return f'/아마존/브랜드/{n}/'


def hub_html(ROOT):
    """해외직구 첫 화면에 넣는 브랜드 바로 가기 (실물 사진 카드)"""
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    def im(n):
        p = pdk.photo(ROOT, 'b:' + n)
        return f'<img src="{E(p["i"])}" alt="{E(BRANDS[n]["alt"])}" loading="lazy" referrerpolicy="no-referrer" style="display:block;width:calc(100% + 28px);height:130px;object-fit:cover;margin:-12px -14px 10px;background:#24242f">' if p else ''
    items = ''.join(f'<a href="{E(live_path(n))}" style="display:block;overflow:hidden;padding:12px 14px;border:1px solid #33333f;border-radius:12px;background:#1c1c26;color:#f6f6fa;text-decoration:none">' + im(n) +
                    f'<b style="font-weight:500">{E(n)}</b> <small style="color:#bdbdcf">{E(B["en"])}</small><br><span style="font-size:13px;color:#bdbdcf">{E(B["title"].split("·")[0])} · 관세 계산</span></a>' for n, B in BRANDS.items())
    return ('<section class="card" id="brands"><h2>브랜드별 사이즈·직구 가이드</h2><p class="sub">사이즈표(US→mm), 모델 비교, 관세 계산, 정품 확인, 영상까지 브랜드마다 정리했어요.</p>'
            f'<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px">{items}</div></section>')


def build(ROOT, write, path, kwA, pool=None, base='', ga=''):
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    urls = []
    for n in BRANDS:
        lp = live_path(n)
        au = base + lp
        head = (f'<link rel="canonical" href="{E(au)}"><meta property="og:type" content="article"><meta property="og:site_name" content="내시간에"><meta property="og:url" content="{E(au)}">'
                '<meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90"><meta name="hl-index" content="1">'
                + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>' if ga else ''))
        build_one(ROOT, write, n, kwA, pool, pdk, path=lp, live=True, head=head)
        urls.append(lp)
    # 처음 알려 드린 시안 주소는 공개 페이지로 넘겨 주기
    for n in BRANDS:
        rd = f'<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><link rel="canonical" href="{E(base + live_path(n))}"><meta http-equiv="refresh" content="0;url={E(live_path(n))}"><a href="{E(live_path(n))}">{E(n)} 페이지로 이동</a>'
        write(f'/preview/brand-{n}/', rd)
    write('/preview/brand-ugg/', f'<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={E(live_path("어그"))}">')
    return urls


TILE_KEYS = [('올클래드', 'a:올클래드'), ('롯지', 'a:롯지'), ('바이타믹스', 'a:바이타믹스'), ('키친에이드', 'a:키친에이드'), ('벤치메이드', 'a:벤치메이드'), ('레더맨', 'a:레더맨'),
             ('필슨', 'a:필슨'), ('대너', 'a:대너'), ('레드윙', 'a:레드윙'), ('뉴발란스', 'a:뉴발란스'), ('ROG', 'a:ROG'), ('맥북', 'a:맥북'), ('아이패드', 'a:아이패드'),
             ('그래픽카드', 'a:그래픽카드'), ('울트라기어', 'a:울트라기어'), ('게임기', 'a:게임기'), ('SSD', 'a:SSD'), ('커클랜드', 'a:커클랜드'), ('센트룸', 'a:센트룸'), ('버츠비', 'a:버츠비'), ('바세린', 'a:바세린'),
             ('오일필터', 'p:오일필터'), ('에어필터', 'p:에어필터'), ('필터', 'p:필터'), ('플러그', 'p:플러그'), ('브레이크 패드', 'p:패드'), ('패드', 'p:패드'), ('와이퍼', 'p:와이퍼'),
             ('업소버', 'p:업소버'), ('스트럿', 'p:업소버'), ('알터네이터', 'p:알터네이터'), ('스캐너', 'p:스캐너'),
             ('익스플로러', 'c:포드'), ('에비에이터', 'c:링컨'), ('랭글러', 'c:지프'), ('타호', 'c:쉐보레'), ('에스컬레이드', 'c:캐딜락'), ('시에라', 'c:GMC'), ('모델Y', 'c:테슬라'),
             ('포드', 'c:포드'), ('링컨', 'c:링컨'), ('지프', 'c:지프'), ('쉐보레', 'c:쉐보레'), ('캐딜락', 'c:캐딜락'), ('GMC', 'c:GMC'), ('테슬라', 'c:테슬라')]
TILE_CSS = ('<style>.dt .sq{position:relative;overflow:hidden}.dt .sq img.tph{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:inherit;background:#24242f}'
            '.dt .sq .bd,.dt .sq .stp{position:relative;z-index:1}'
            '@media(max-width:700px){.pp-list a.dt.dt.dt,.dl-grid a.dt.dt.dt{grid-template-columns:88px minmax(0,1fr)!important;grid-template-rows:auto auto auto!important;column-gap:12px!important;row-gap:3px!important;align-items:start!important}'
            '.pp-list a.dt.dt.dt>.sq,.dl-grid a.dt.dt.dt>.sq{width:88px!important;height:88px!important;grid-column:1!important;grid-row:1/span 3!important}'
            '.pp-list a.dt.dt.dt>.nm,.dl-grid a.dt.dt.dt>.nm{grid-column:2!important;grid-row:1!important;height:auto!important;max-height:none!important;overflow:visible!important;white-space:normal!important;-webkit-line-clamp:unset!important;display:block!important;word-break:keep-all}'
            '.pp-list a.dt.dt.dt>.pr,.dl-grid a.dt.dt.dt>.pr{grid-column:2!important;grid-row:2!important;text-align:left!important;justify-self:start!important}'
            '.pp-list a.dt.dt.dt>.cdn,.dl-grid a.dt.dt.dt>.cdn,.pp-list a.dt.dt.dt>.cd,.dl-grid a.dt.dt.dt>.cd{grid-column:2!important;grid-row:3!important;text-align:left!important;justify-self:start!important}}</style>')


def photoize_tiles(ROOT, OUT):
    """해외직구·미국차 상품 칸의 그림문자를 실물 사진으로 (사진 없으면 그대로)"""
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    ph = {k: pdk.photo(ROOT, k) for _, k in TILE_KEYS}
    n_all = 0
    for top in ('아마존', '아마존-관세0', '미국차-순정부품'):
        base = os.path.join(OUT, top)
        if not os.path.isdir(base):
            continue
        for dp, _, fs in os.walk(base):
            if 'index.html' not in fs:
                continue
            fp = os.path.join(dp, 'index.html')
            s = open(fp, encoding='utf-8').read()
            used = []
            def fix(m):
                t = m.group(0)
                nm = re.search(r'<div class="nm">([^<]*)', t)
                if not nm or '<span style="font-size:52px">' not in t:
                    return t
                key = next((k for w, k in TILE_KEYS if w in nm.group(1)), None) or ('c:' + os.path.basename(dp) if ('c:' + os.path.basename(dp)) in ph else None)
                p = ph.get(key) if key else None
                if not p:
                    return t
                used.append((nm.group(1), p))
                return re.sub(r'<span style="font-size:52px">[^<]*</span>', f'<img class="tph" src="{E(p["i"])}" alt="{E(nm.group(1))}" loading="lazy" referrerpolicy="no-referrer">', t, count=1)
            s2 = re.sub(r'<a class="dt".*?</a>', fix, s, flags=re.S)
            if used:
                seen = {}
                for a, p in used:
                    seen.setdefault(p['u'], (a, p))
                cr = ''.join(f'<li>{E(a)}: <a href="{E(p["u"])}" target="_blank" rel="noopener">{E(p["cr"])}</a></li>' for a, p in seen.values())
                s2 = s2.replace('</head>', TILE_CSS + '</head>', 1)
                k = s2.rfind('</main>')
                note = f'<details class="pcr" style="margin:12px 0;font-size:12px;color:#bdbdcf"><summary>사진 출처 (같은 종류 상품 사진일 수 있어요)</summary><ul>{cr}</ul></details>'
                s2 = s2[:k] + note + s2[k:] if k > 0 else s2.replace('</body>', note + '</body>', 1)
                open(fp, 'w', encoding='utf-8').write(s2)
                n_all += len(used)
    return n_all
