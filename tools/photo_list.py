"""사이트 곳곳에 쓰는 실물 사진 목록 — 키: 영어 위키백과 문서 제목 (대표 사진을 위키미디어 공용에서 받아요, 저작자·라이선스 함께)
m:<메뉴 id>, t:<업종 slug>, s:<장면>"""
PHOTOS = {
 # 메뉴
 'm:김치찌개': 'Kimchi-jjigae', 'm:된장찌개': 'Doenjang-jjigae', 'm:순두부찌개': 'Sundubu-jjigae', 'm:부대찌개': 'Budae-jjigae', 'm:어묵탕': 'Eomuk',
 'm:미역국': 'Miyeok-guk', 'm:소고기무국': 'Muguk', 'm:콩나물국': 'Kongnamul-guk', 'm:떡국': 'Tteokguk', 'm:만둣국': 'Mandu-guk', 'm:육개장': 'Yukgaejang',
 'm:감자탕': 'Gamja-tang', 'm:갈비탕': 'Galbi-tang', 'm:삼계탕': 'Samgye-tang', 'm:청국장': 'Cheonggukjang', 'm:고추장찌개': 'Gochujang-jjigae',
 'm:닭볶음탕': 'Dak-bokkeum-tang', 'm:동태찌개': 'Saengseon-jjigae', 'm:칼국수': 'Kalguksu', 'm:잔치국수': 'Janchi-guksu', 'm:비빔국수': 'Bibim-guksu',
 'm:라면': 'Ramyeon', 'm:짜장면': 'Jajangmyeon', 'm:짬뽕': 'Jjamppong', 'm:우동': 'Udon', 'm:냉면': 'Naengmyeon', 'm:쫄면': 'Jjolmyeon',
 'm:토마토파스타': 'Pasta al pomodoro', 'm:크림파스타': 'Fettuccine Alfredo', 'm:볶음우동': 'Yaki udon', 'm:비빔밥': 'Bibimbap', 'm:김치볶음밥': 'Kimchi fried rice',
 'm:계란볶음밥': 'Egg fried rice', 'm:제육덮밥': 'Jeyuk-bokkeum', 'm:오므라이스': 'Omurice', 'm:카레라이스': 'Japanese curry', 'm:규동': 'Gyūdon',
 'm:마파두부': 'Mapo tofu', 'm:김밥': 'Gimbap', 'm:유부초밥': 'Inarizushi', 'm:주먹밥': 'Jumeok-bap', 'm:삼겹살': 'Samgyeop-sal', 'm:닭갈비': 'Dak-galbi',
 'm:불고기': 'Bulgogi', 'm:수육': 'Suyuk', 'm:돈가스': 'Tonkatsu', 'm:스테이크': 'Steak', 'm:찜닭': 'Jjimdak', 'm:고등어구이': 'Godeungeo-gui',
 'm:떡볶이': 'Tteok-bokki', 'm:군만두': 'Mandu (food)', 'm:토스트': 'Gilgeori toast', 'm:샐러드': 'Chicken salad', 'm:김치전': 'Kimchijeon', 'm:해물파전': 'Pajeon',
 'm:오징어볶음': 'Ojingeo-bokkeum', 'm:두부조림': 'Dubu-jorim', 'm:월남쌈': 'Gỏi cuốn', 'm:사케동': 'Kaisendon', 'm:치킨': 'Korean fried chicken', 'm:피자': 'Pizza',
 'm:족발': 'Jokbal', 'm:햄버거': 'Hamburger', 'm:마라탕': 'Malatang', 'm:초밥': 'Sushi', 'm:탕수육': 'Tangsuyuk', 'm:참치마요덮밥': 'Donburi',
 # 동네 업체 업종
 't:보일러-고장': 'Boiler', 't:수도-동파': 'Frost', 't:하수구-막힘': 'Drain cleaner', 't:누수-탐지': 'Leak', 't:열쇠-도어락': 'Locksmithing',
 't:전기-고장': 'Distribution board', 't:유리-파손': 'Glazier', 't:에어컨-고장': 'Air conditioning', 't:가전-수리': 'Home appliance', 't:수전-교체': 'Tap (valve)',
 't:창호-샷시': 'Window', 't:집수리': 'Handyman', 't:방수': 'Waterproofing', 't:입주청소': 'Housekeeping', 't:줄눈-탄성코트': 'Grout', 't:유품정리': 'Estate sale',
 't:폐기물-철거': 'Demolition', 't:방역-해충': 'Pest control', 't:타이어-출동': 'Tire', 't:동물병원': 'Veterinary medicine', 't:약국': 'Pharmacy (shop)',
 't:사다리차': 'Aerial work platform', 't:셔터-자동문': 'Roller shutter', 't:업소용-냉장고': 'Refrigerator', 't:간판-수리': 'Signage', 't:팝업-인테리어': 'Pop-up retail',
 # 장면 (머리 사진·오른쪽 타일)
 's:hero': 'Supermarket', 's:living': 'Hypermarket', 's:food': 'Korean cuisine', 's:local': 'Plumber', 's:airport': 'Incheon International Airport',
 's:direct': 'Parcel (package)', 's:market': 'Namdaemun Market', 's:free': 'Gift', 's:seollal': 'Korean New Year', 's:deal': 'Shopping',
 's:dinner': 'Korean table d\'hôte', 's:travel': 'Dōtonbori',
}
# 문서 대표 사진이 엉뚱한 것은 위키미디어 공용 '파일 검색'으로 (q:검색어)
PHOTOS.update({
 't:보일러-고장': 'q:wall mounted gas boiler', 't:수도-동파': 'q:frozen water pipe', 't:열쇠-도어락': 'q:digital door lock', 't:누수-탐지': 'q:water leak ceiling stain',
 't:전기-고장': 'q:circuit breaker panel', 't:유리-파손': 'q:broken window glass', 't:창호-샷시': 'q:window installation', 't:입주청소': 'q:cleaning floor mop',
 't:유품정리': 'q:moving boxes', 't:방역-해충': 'q:pest control spraying', 't:간판-수리': 'q:shop signs Seoul street', 't:동물병원': 'q:veterinarian examining dog',
 's:hero': 'q:Emart supermarket Korea', 's:living': 'q:Lotte Mart interior', 's:deal': 'q:Myeongdong shopping street',
 'm:소고기무국': 'q:soegogi muguk', 'm:콩나물국': 'q:kongnamul guk', 'm:고추장찌개': 'q:gochujang jjigae', 'm:동태찌개': 'q:dongtae jjigae',
 'm:제육덮밥': 'q:jeyuk bokkeum', 'm:수육': 'q:bossam pork', 'm:고등어구이': 'q:grilled mackerel Korean', 'm:오징어볶음': 'q:ojingeo bokkeum', 'm:두부조림': 'q:dubu jorim',
})

# 직접 고른 공용 파일 (f:파일 이름)
PHOTOS.update({
 't:보일러-고장': 'f:Wall_mounted_boiler_in_kitchen.jpg', 't:열쇠-도어락': 'f:Schlage_Door_Lock_Keypad_System_Installed.jpg', 't:수도-동파': 'f:Wien_Frozen_Pipes_(2311358162).jpg',
 't:창호-샷시': 'f:A_joiner_prepares_a_window_for_installation.jpg', 't:방역-해충': 'f:Fogging.jpg', 't:간판-수리': 'f:SK_南韓_Korea_tour_明洞_Myeong-dong_July-2013_shop_signs.JPG',
 't:유품정리': 'f:Some_old_moving_boxes_from_Sweden.jpg',
 's:hero': 'f:이마트_광주점.jpg', 's:living': 'f:E-mart_Gwangju_branch_20190521_102824.jpg', 's:deal': 'f:Myeong-dong_street_by_night.JPG',
})
for _k in ('t:입주청소', 't:유리-파손', 't:동물병원', 't:누수-탐지', 't:전기-고장'):   # 맞는 사진이 없으면 아이콘
    PHOTOS.pop(_k, None)
for _k in ('m:어묵탕', 'm:라면', 'm:볶음우동', 'm:유부초밥', 'm:사케동', 'm:참치마요덮밥', 'm:계란볶음밥'):   # 다른 음식 사진이 와서 뺌
    PHOTOS.pop(_k, None)

# 미국차 (브랜드 칸·차종 칸) — 차 실물 사진
PHOTOS.update({
 'c:포드': 'Ford Explorer', 'c:링컨': 'Lincoln Aviator', 'c:지프': 'Jeep Wrangler', 'c:쉐보레': 'Chevrolet Tahoe',
 'c:캐딜락': 'Cadillac Escalade', 'c:GMC': 'GMC Sierra', 'c:테슬라': 'Tesla Model Y',
})

# 해외직구 브랜드 — 상품 실물 사진
PHOTOS.update({'b:어그': 'Ugg boots'})
PHOTOS.update({'b:노스페이스': 'f:The North Face Mountain Light Triclimate Down Jacket.jpg', 'b:나이키': 'f:Nike air Force 1 white on white.jpg', 'b:뉴발란스': "f:New Balance Women's 990 Running Shoes.jpg"})
import importlib.util as _iu2, os as _os2
_bs = _iu2.spec_from_file_location('brand_more_ph', _os2.path.join(_os2.path.dirname(_os2.path.abspath(__file__)), 'brand_more.py')); _bmm = _iu2.module_from_spec(_bs); _bs.loader.exec_module(_bmm)
PHOTOS.update(_bmm.PHOTOS)
PHOTOS.update({'t:누수-탐지': 'f:Ceiling water damage.jpg', 't:전기-고장': 'f:Inside a residential electrical control panel.jpg', 't:유리-파손': 'f:Broken window glass in Esbjerg, 1.jpg'})
PHOTOS.update({'c:계기판': 'f:Dashboard display showing warning lights in a vehicle during nighttime driving.jpg', 'c:엔진경고등': 'f:Check-Engine-Light.jpg', 'c:브레이크경고등': 'f:A parking brake warning light glows amber on a car dashboard, indicating that the parking brake is engaged.jpg'})
# 해외직구 상품 칸 — 상품(또는 같은 종류) 실물 사진, 위키미디어 공용
PHOTOS.update({'a:올클래드': 'f:Stainless Steel Frying Pan.jpg', 'a:롯지': 'f:Lodge skillet.jpg', 'a:바이타믹스': 'f:Vitamix 5200 Classic Blender.jpg', 'a:키친에이드': 'f:Red KitchenAid Artisan.jpg',
 'a:벤치메이드': 'f:Benchmade 551.JPG', 'a:레더맨': 'f:Leatherman Wave 060407 115706.jpg', 'a:필슨': 'f:Faire Leather Briefcase.jpg', 'a:대너': 'f:Danner boots VOA image.jpg',
 'a:레드윙': 'f:Red Wing Iron Rangers.jpg', 'a:뉴발란스': "f:New Balance Women's 990 Running Shoes.jpg", 'a:ROG': 'f:ROG Strix G16 2026-08-08 ASUS 01.jpg', 'a:맥북': 'f:MacBook Pro (14-inch, M5, Space Black).jpg',
 'a:아이패드': 'f:About iPad Pro 11-inch (M4).jpg', 'a:그래픽카드': 'f:Nvidia GeForce RTX 5060 Ti 16GB, PNY Overclocked Dual Fan, front.jpg', 'a:울트라기어': 'f:Dual monitor setup in a gaming room with keyboard and mouse in focus.jpg',
 'a:게임기': 'f:Steam Deck LCD.png', 'a:SSD': 'f:SAMSUNG M.2 NVMe SSD 990 PRO 4TB.jpg'})
# 차 부품 종류 실물 사진
PHOTOS.update({'p:오일필터': 'f:Bosch Oil Filter.JPG', 'p:에어필터': 'f:2014 Filtr powietrza DEMCiflex.jpg', 'p:필터': 'f:A dirty cabin filter.jpg', 'p:플러그': 'f:Spark plug.jpg',
 'p:패드': 'f:Brake pad.jpg', 'p:와이퍼': 'f:Windshield wiper arm rests on a car windshield in daylight.jpg', 'p:업소버': 'f:Close-up of a car mechanic holding a shock absorber.jpg',
 'p:알터네이터': 'f:Car alternator on a workbench surrounded by various auto parts in a garage setting.jpg', 'p:스캐너': 'f:MaxScan OE509 img06.jpg'})
PHOTOS.update({'a:커클랜드': 'f:Fish Oil Capsules.jpg', 'a:센트룸': 'f:Centrum multivitamin pills.jpg', 'a:버츠비': 'f:Burts Bees Lip Balm.jpg', 'a:바세린': 'f:Vaseline Drug Facts.jpg'})

# 메뉴 추가분 (2027-01, 위키미디어 공용에서 눈으로 확인하고 고른 파일)
PHOTOS.update({
 'm:참치김치찌개': 'f:Tuna kimchi-jjigae.jpg',
 'm:김치찜': 'f:Gimchi-jjim.jpg',
 'm:배추된장국': 'f:Doenjang-guk 1.jpg',
 'm:계란국': 'f:Chinese gyeran-tang.jpg',
 'm:북엇국': 'f:Bugeo-guk.jpg',
 'm:콩나물국밥': 'f:Kongnamul gukbap 20230408 001.jpg',
 'm:만두전골': 'f:Mandu-jeongol.jpg',
 'm:수제비': 'f:Korean.cuisine-Sujebi-01.jpg',
 'm:돼지갈비찜': 'f:Dwaeji-galbi-jjim.jpg',
 'm:순대볶음': 'f:Sundae-bokkeum 1.jpg',
 'm:오삼불고기': 'f:Korean cuisine-Osam bulgogi-01.jpg',
 'm:감바스': 'f:Gambas al ajillo.jpg',
 'm:함박스테이크': 'f:Hambagu 3.jpg',
 'm:잡채': 'f:Korean cuisine japchae.jpg',
 'm:두부김치': 'f:Dubu-kimchi.jpg',
 'm:계란찜': 'f:Gyeran-jjim.jpg',
 'm:계란말이': 'f:Gyeran-mari.jpg',
 'm:콩나물무침': 'f:Kongnamul-muchim.jpg',
 'm:감자조림': 'f:Gamja jorim Korean.jpg',
 'm:애호박볶음': 'f:Aehobak-bokkeum.jpg',
 'm:시금치나물': 'f:Sigeumchi-namul.jpg',
 'm:어묵볶음': 'f:Eomuk-bokkeum 1.jpg',
 'm:멸치볶음': 'f:Myeolchi-bokkeum.jpg',
 'm:소시지야채볶음': 'f:Stir-Fried Cabbage and Mixed Vegetables with Sliced Sausages.jpg',
 'm:메추리알장조림': 'f:Mechuri-al-jang-jorim.jpg',
 'm:진미채볶음': 'f:Ojingeo-chae-bokkeum.jpg',
 'm:고등어조림': 'f:Korean.cuisine-Godeungeo.jorim-01.jpg',
 'm:감자전': 'f:Gamja-jeon.jpg',
 'm:부추전': 'f:Buchujeon(garlic chive pancake).jpg',
 'm:나시고랭': 'f:Nasi goreng indonesia.jpg',
 'm:꼬마김밥': 'f:Mayak-gimbap (31896881761).jpg',
 'm:알리오올리오': 'f:Spaghetti aglio e olio KB.jpg',
 'm:에어프라이어군고구마': 'f:Gun-goguma.jpg',
 'm:에어프라이어통삼겹': 'f:Crispy Roasted Pork Belly with Rice.jpg',
 'm:토마토달걀볶음': 'f:Hunan cuisine, stir-fried tomato with eggs.jpg',
 'm:프렌치토스트': 'f:French toast 001.jpg',
 'm:소고기야채죽': 'f:Korean cuisine-Juk-01.jpg',
 'm:오트밀죽': 'f:Oatmeal porridge 1-minute with additional ingredients.jpg',
 'm:계란샌드위치': 'f:Japanese egg sandwich in a sandwich case.jpg',
 'm:그릭요거트볼': 'f:Yogurt, fruit, granola bowl (34999358091).jpg',
 'm:스크램블에그': 'f:Scrambled eggs on toast - Floral Cafe 2026-02-25.jpg',
 'm:누룽지탕': 'f:Making sungnyung 4 sungnyung in dolsot.jpg',
})
PHOTOS.update({'m:스팸마요덮밥': 'f:SPAM and Eggs.jpg'})   # 2027-01 다시 찾음 (닭곰탕은 가게 이름 든 파일이라 뺌 · 밀푀유나베·소고기무국은 photos_extra.json 플리커 CC · 차돌숙주볶음은 없음)
# 최저가 비교 품목 가이드 대표 사진 (tools/photo_items.py, 2027-01-02)
try:
    import importlib.util as _iu3, os as _os3
    _sp3 = _iu3.spec_from_file_location('photo_items', _os3.path.join(_os3.path.dirname(_os3.path.abspath(__file__)), 'photo_items.py')); _mi3 = _iu3.module_from_spec(_sp3); _sp3.loader.exec_module(_mi3)
    PHOTOS.update(_mi3.ITEM_PHOTOS)
except Exception:
    pass
# 메뉴 재료 사전 실물 사진 (/메뉴추천/재료/, 2027-01-02)
PHOTOS.update({'j:감자': 'Potato', 'j:양파': 'Onion', 'j:두부': 'Tofu', 'j:계란': 'Egg as food', 'j:대파': 'Welsh onion', 'j:애호박': 'Zucchini',
 'j:당근': 'Carrot', 'j:양배추': 'Cabbage', 'j:무': 'Daikon', 'j:콩나물': 'Soybean sprout', 'j:숙주': 'Mung bean sprout', 'j:시금치': 'q:spinach leaves',
 'j:배추': 'Napa cabbage', 'j:김치': 'Kimchi', 'j:마늘': 'f:Garlic.jpg', 'j:청양고추': 'q:green chili peppers korean', 'j:버섯': 'Shiitake', 'j:오이': 'Cucumber',
 'j:토마토': 'Tomato', 'j:가지': 'Eggplant', 'j:깻잎': 'q:perilla leaves', 'j:고구마': 'Sweet potato', 'j:파프리카': 'Bell pepper',
 'j:돼지고기': 'q:raw pork', 'j:삼겹살': 'Pork belly', 'j:소고기': 'q:raw beef', 'j:닭고기': 'q:raw chicken thighs', 'j:오징어': 'q:fresh squid',
 'j:새우': 'Shrimp and prawn as food', 'j:바지락': 'Venerupis philippinarum', 'j:고등어': 'q:mackerel fish', 'j:멸치': 'q:dried anchovy',
 'j:어묵': 'q:fish cake skewers', 'j:떡': 'Tteok', 'j:쌀': 'q:white rice grains', 'j:소면': 'Sōmen', 'j:우유': 'Milk', 'j:치즈': 'Cheese', 'j:참치캔': 'q:canned tuna', 'j:부추': 'Allium tuberosum'})
