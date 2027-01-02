"""여행 도시 가이드 보강 자료 (tools/travel_city.py 가 불러 써요).

- 날짜·인원으로 숙소 찾기 검색창 (아고다 검색 URL로 새 창, 달력: 주말·한국 공휴일 빨간 날)
- 여행 정보 카드: 전압·플러그(IEC 세계 플러그 자료와 같은 값, worldstandards.eu·미국 상무부 ITA 표로 교차 확인), 통화·환율(빌드 때 공개 환율 API), 결제수단(도시 '돈' 항목), 통신사, 이번 달 날씨(평년값)
- 숙소 지역 장점 3줄 채우기 (AREA_PLUS)
- 여행 스타일별 숙소 (5성급·온천·풀빌라·가족·가성비·비즈니스) → 아고다 검색
- 교통 표 (TRANSIT): 공항·철도 운영사나 공항·관광청 공식 페이지에서 확인한 시간만, 출처 링크
- 숙소 롱테일 FAQ 15개 이상 (FAQPage JSON-LD)
검색량 숫자는 화면에 쓰지 않아요 (검색어 고르기에만 써요).
"""
import json, re, urllib.parse, urllib.request, html, hashlib

E = lambda s: html.escape(str(s), quote=True)

# ── 나라별 전기 (IEC World Plugs 기준 값) ──
# (전압, 플러그 형태, 한국 플러그(C·F형)가 그대로 맞는지: 'y' 대부분 맞음 / 'p' 일부만 / 'n' 안 맞음)
PLUG = {
    '일본': ('100V', 'A·B', 'n'), '베트남': ('220V', 'A·B·C', 'p'), '싱가포르': ('230V', 'G', 'n'), '홍콩': ('220V', 'G', 'n'),
    '중국': ('220V', 'A·I', 'n'), '마카오': ('220V', 'G', 'n'), '괌': ('110~120V', 'A·B', 'n'), '태국': ('230V', 'A·B·C·O', 'p'),
    '인도네시아': ('230V', 'C·F', 'y'), '필리핀': ('230V', 'A·B·C', 'p'), '대만': ('110V', 'A·B', 'n'), '말레이시아': ('240V', 'G', 'n'),
    '사이판': ('110~120V', 'A·B', 'n'), '미국': ('120V', 'A·B', 'n'), '프랑스': ('230V', 'C·E', 'p'), '영국': ('230V', 'G', 'n'),
    '이탈리아': ('230V', 'C·F·L', 'y'), '스페인': ('230V', 'C·F', 'y'),
}
PLUG_SRC = 'https://www.iec.ch/world-plugs'

# ── 나라별 주요 통신사 ──
TEL = {
    '일본': 'NTT 도코모·au(KDDI)·소프트뱅크·라쿠텐 모바일', '베트남': '비엣텔(Viettel)·비나폰(Vinaphone)·모비폰(MobiFone)',
    '싱가포르': '싱텔(Singtel)·스타허브(StarHub)·M1', '홍콩': 'CSL·스마톤(SmarTone)·3HK·차이나모바일 홍콩',
    '중국': '차이나모바일·차이나유니콤·차이나텔레콤', '마카오': 'CTM·3 마카오·차이나텔레콤 마카오',
    '괌': '도코모 퍼시픽(Docomo Pacific)·GTA·IT&E', '태국': 'AIS·트루(True)·dtac',
    '인도네시아': '텔콤셀(Telkomsel)·인도삿(Indosat)·XL', '필리핀': '글로브(Globe)·스마트(Smart)·DITO',
    '대만': '중화전신(Chunghwa Telecom)·타이완모바일·원전전신(FarEasTone)', '말레이시아': '맥시스(Maxis)·셀콤디지(CelcomDigi)·유모바일(U Mobile)',
    '사이판': 'IT&E·도코모 퍼시픽', '미국': 'AT&T·버라이즌(Verizon)·T-모바일', '프랑스': '오랑주(Orange)·SFR·부이그(Bouygues)·프리(Free)',
    '영국': 'EE·보다폰(Vodafone)·O2·쓰리(Three)', '이탈리아': 'TIM·보다폰·윈드트레(WindTre)·일리아드(Iliad)', '스페인': '모비스타(Movistar)·보다폰·오랑주',
}

# ── 통화: (코드, 이름, 환율 표시 단위) ──
CUR = {
    '일본': ('JPY', '엔', 100), '베트남': ('VND', '동', 10000), '싱가포르': ('SGD', '싱가포르 달러', 1), '홍콩': ('HKD', '홍콩 달러', 1),
    '중국': ('CNY', '위안', 1), '마카오': ('MOP', '파타카', 1), '괌': ('USD', '미국 달러', 1), '태국': ('THB', '바트', 1),
    '인도네시아': ('IDR', '루피아', 10000), '필리핀': ('PHP', '페소', 1), '대만': ('TWD', '대만 달러', 1), '말레이시아': ('MYR', '링깃', 1),
    '사이판': ('USD', '미국 달러', 1), '미국': ('USD', '미국 달러', 1), '프랑스': ('EUR', '유로', 1), '영국': ('GBP', '파운드', 1),
    '이탈리아': ('EUR', '유로', 1), '스페인': ('EUR', '유로', 1),
}
FX_URL = 'https://open.er-api.com/v6/latest/KRW'
import sys as _sys
_FX = _sys.__dict__.setdefault('_travel_fx', {})   # 도시마다 모듈을 새로 불러도 한 번만 받아요

# 한국 공휴일 (대체공휴일 포함, python holidays 패키지 KR 기준으로 뽑아 둔 값). 빌드 때 패키지가 있으면 더 먼 해까지 채워요.
KR_HOL = {'2027-01-01': '신정', '2027-02-06': '설날 연휴', '2027-02-07': '설날', '2027-02-08': '설날 연휴', '2027-02-09': '대체공휴일', '2027-03-01': '삼일절',
          '2027-05-01': '노동절', '2027-05-03': '대체공휴일', '2027-05-05': '어린이날', '2027-05-13': '부처님오신날', '2027-06-06': '현충일', '2027-07-17': '제헌절',
          '2027-07-19': '대체공휴일', '2027-08-15': '광복절', '2027-08-16': '대체공휴일', '2027-09-14': '추석 연휴', '2027-09-15': '추석', '2027-09-16': '추석 연휴',
          '2027-10-03': '개천절', '2027-10-04': '대체공휴일', '2027-10-09': '한글날', '2027-10-11': '대체공휴일', '2027-12-25': '성탄절', '2027-12-27': '대체공휴일',
          '2028-01-01': '신정', '2028-01-26': '설날 연휴', '2028-01-27': '설날', '2028-01-28': '설날 연휴', '2028-03-01': '삼일절', '2028-04-12': '국회의원 선거일',
          '2028-05-01': '노동절', '2028-05-02': '부처님오신날', '2028-05-05': '어린이날', '2028-06-06': '현충일', '2028-07-17': '제헌절', '2028-08-15': '광복절',
          '2028-10-02': '추석 연휴', '2028-10-03': '개천절·추석', '2028-10-04': '추석 연휴', '2028-10-05': '대체공휴일', '2028-10-09': '한글날', '2028-12-25': '성탄절'}


def kr_holidays():
    d = dict(KR_HOL)
    try:
        import holidays, datetime
        y = datetime.date.today().year
        for k, v in holidays.KR(years=range(y, y + 3)).items():
            d.setdefault(k.isoformat(), v)
    except Exception:
        pass
    return d


def country_key(C):
    c = C.get('country', '일본')
    for k in PLUG:
        if c.startswith(k):
            return k
    if '하와이' in c or c.startswith('미국'):
        return '미국'
    return c


def fx():
    """빌드 때 한 번만 받아요. 못 받으면 빈 값 → 화면엔 '환율 확인' 링크만."""
    if 'r' not in _FX:
        _FX['r'] = {}
        try:
            with urllib.request.urlopen(urllib.request.Request(FX_URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=10) as f:
                j = json.load(f)
            if j.get('result') == 'success' and j.get('rates'):
                _FX['r'] = j['rates']
                try:
                    import email.utils as _eu
                    _t = _eu.parsedate_to_datetime(j.get('time_last_update_utc') or '')
                    _FX['d'] = f'{_t.year}년 {_t.month}월 {_t.day}일'
                except Exception:
                    _FX['d'] = ''
        except Exception as e:
            print('환율 받기 실패 (환율 확인 링크로 대신):', e)
    return _FX['r'], _FX.get('d', '')


# ── 숙소 지역 장점 3줄 채우기: 도시 → 지역 → 더할 장점 ──
AREA_PLUS = {
 '오사카': {'난바·도톤보리': ['지하철·사철 노선이 여럿 만나요'], '신사이바시': ['미도스지선 한 번에 우메다·난바로 가요'], '우메다': ['지하상가가 넓어 비 오는 날 다니기 편해요'],
          '텐노지': ['동물원·공원이 가까워 아이와 걷기 좋아요'], '베이 지역': ['바다 쪽이라 시내보다 한적해요'], '신세카이': ['텐노지까지 걸어서 가요']},
 '도쿄': {'신주쿠': ['하코네 가는 특급 열차가 출발해요'], '시부야': ['사철·지하철 노선이 여럿 모여요'], '긴자·도쿄역': ['공항버스가 도쿄역에서 출발해요'],
         '우에노·아사쿠사': ['우에노 공원 박물관·동물원이 가까워요'], '오다이바·마이하마': ['바다 쪽 전망 객실이 많아요', '디즈니 공식·제휴 호텔이 모여 있어요']},
 '후쿠오카': {'하카타역': ['신칸센으로 다른 규슈 도시에 가기 편해요'], '텐진': ['포장마차 거리도 가까워요'], '나카스': ['캐널시티가 걸어서 가까워요'], '모모치': ['후쿠오카 타워·해변 공원이 바로 앞이에요']},
 '교토': {'교토역': ['역 빌딩에 식당·상점이 많아요'], '가와라마치·기온': ['니시키 시장이 걸어서 가까워요'], '아라시야마': ['대나무 숲·도게츠교가 걸어서 가까워요'], '니조 주변': ['니조성이 걸어서 가까워요']},
 '삿포로': {'삿포로역': ['오타루 가는 JR도 여기서 타요'], '오도리': ['TV 타워·시계탑이 걸어서 가까워요'], '스스키노': ['오도리까지 걸어서·지하로 이동해요']},
 '오키나와': {'나하 국제거리': ['슈리성까지 모노레일로 가요'], '중부 온나': ['서쪽 바다라 노을이 보여요'], '북부 모토부': ['고우리섬 같은 북부 드라이브가 편해요']},
 '다낭': {'미케 해변': ['해변 산책로를 아침저녁 걸어요'], '한강 시내': ['용다리·한강 야경이 가까워요'], '호이안': ['구시가 골목 맛집·카페가 많아요', '안방 해변도 가까워요'], '남쪽 리조트 단지': ['오행산·호이안 가는 길목이에요']},
 '나트랑': {'쩐푸 해변 시내': ['마사지·카페 가게가 많아요'], '북쪽 해변': ['포나가르 탑이 가까워요', '시내보다 숙소값이 낮은 편이에요'], '깜란 반도 리조트': ['리조트 안에서 하루를 다 보내기 좋아요']},
 '싱가포르': {'마리나 베이': ['가든스 바이 더 베이·멀라이언이 가까워요', '루프톱 야경 명소가 모여 있어요'], '오차드': ['MRT 오차드역이 거리 가운데 있어요', '큰 호텔이 많아요'],
           '차이나타운·클락키': ['강변 식당·바가 많아요', 'MRT로 어디든 가까워요'], '센토사': ['해변 리조트가 많아요', '유니버설 스튜디오 싱가포르가 섬 안에 있어요']},
 '홍콩': {'침사추이': ['스타페리로 홍콩섬에 바로 건너가요'], '센트럴·셩완': ['공항철도 홍콩역이 가까워요', '란콰이퐁 바 거리가 가까워요'], '코즈웨이베이': ['트램(딩딩)이 지나가요', '식당이 밤늦게까지 열어요'],
         '란타우': ['옹핑 케이블카·대불이 가까워요', '시내보다 조용해요']},
 '상하이': {'와이탄·난징루': ['지하철 2·10호선이 지나가요'], '루자쭈이': ['동방명주 전망대가 걸어서 가까워요', '고층 호텔이 많아요'], '신톈디·옛 프랑스 조계지': ['신톈디 식당·바 거리가 가까워요', '지하철 1·10호선이 지나가요'],
          '훙차오': ['출장용 비즈니스 호텔이 많아요', '늦은 도착·이른 출발에 편해요']},
 '마카오': {'코타이 스트립': ['리조트 수영장·쇼가 한곳에 있어요'], '마카오 반도 구시가': ['에그타르트·육포 가게가 많아요', '홍콩행 페리 터미널이 가까워요'], '타이파 빌리지': ['코타이 리조트까지 가까워요', '골목 산책하기 좋아요']},
 '괌': {'투몬 중심': ['바다 앞 호텔이 많아요', '저녁 먹으러 걸어서 나가요'], '투몬 북쪽 언덕': ['사랑의 절벽이 가까워요', '리조트 수영장에서 쉬기 좋아요'], '타무닝·하갓냐': ['공항이 가까워요']},
 '방콕': {'스쿰빗 (아속·프롬퐁)': ['큰 쇼핑몰이 역과 이어져요'], '실롬·사톤': ['룸피니 공원이 가까워요'], '리버사이드': ['강변 쇼핑몰이 가까워요'], '카오산·옛 도심': ['왓 아룬까지 배로 건너가요']},
 '발리': {'스미냑': ['노을 보기 좋은 해변이에요', '편집숍·쇼핑 거리가 있어요'], '꾸따·레기안': ['쇼핑몰·식당이 많아요'], '우붓': ['요가·쿠킹 클래스가 많아요'], '누사두아·울루와뚜': ['울루와뚜 사원 노을이 가까워요']},
 '세부': {'막탄 리조트': ['호핑 투어 배 타는 곳이 가까워요'], '세부 시내 (IT파크·아얄라)': ['산토니뇨 성당 같은 시내 명소가 가까워요'], '남부 (모알보알·오슬롭)': ['다이빙 숍이 많아요']},
 '푸꾸옥': {'즈엉동 주변': ['공항이 가까운 편이에요'], '롱비치 남쪽 리조트': ['해변이 길게 이어져요'], '남쪽 안터이': ['섬 남쪽 바다 투어 출발이 편해요', '리조트 안에서 쉬기 좋아요']},
 '타이베이': {'타이베이역 주변': ['지하상가로 비 오는 날도 이동해요'], '시먼딩': ['룽산쓰(용산사)까지 가까워요'], '신이·101 주변': ['쇼핑몰끼리 육교로 이어져요'], '중산': ['단수이·베이터우 가는 지하철이 지나가요']},
 '하노이': {'구시가': ['주말 밤 야시장 거리가 가까워요'], '호안끼엠 호수 남쪽': ['호수 산책로가 가까워요', '오페라하우스 주변이 깔끔해요'], '서호(떠이호)': ['호수 전망 숙소가 있어요', '관광지보다 한적해요'],
          '바딘·문묘 쪽': ['호찌민 묘소·한기둥 사원이 가까워요', '구시가보다 조용해요']},
 '치앙마이': {'올드시티': ['성벽·해자를 따라 걷기 좋아요'], '님만해민': ['디저트·브런치 가게가 많아요'], '나이트 바자 주변': ['올드시티까지 가까워요'], '시내 바깥 숲·논 쪽': ['자연 속에서 조용히 쉬어요', '넓은 방·빌라형 숙소가 있어요']},
 '코타키나발루': {'시내·워터프런트': ['쇼핑몰이 가까워요'], '탄중아루': ['리조트 해변이 넓어요'], '북쪽 해변 리조트': ['조용한 해변이에요', '리조트 안 식당이 많아 나갈 일이 적어요'], '섬 리조트': ['스노클링을 바로 할 수 있어요', '밤바다가 조용해요']},
 '호찌민': {'1군 중심 (동커이)': ['응우옌후에 보행자 거리가 가까워요'], '벤탄 시장·부이비엔 주변': ['벤탄 시장이 걸어서 가까워요'], '3군': ['1군보다 숙소값이 낮은 편이에요'], '빈탄·타오디엔': ['랜드마크 81 전망대가 가까워요']},
 '사이판': {'가라판': ['해변 산책로가 있어요'], '산안토니오 남쪽 리조트': ['공항에서 가까운 편이에요'], '섬 북쪽 언덕': ['만세 절벽·새섬 전망대가 가까워요', '한적한 드라이브 길이 좋아요']},
 '하와이': {'와이키키 중심': ['서핑 강습이 해변 바로 앞이에요', '트롤리·버스 타기 편해요'], '와이키키 동쪽 (다이아몬드 헤드 쪽)': ['다이아몬드 헤드 가는 길이 가까워요', '카피올라니 공원 잔디밭이 가까워요'],
          '알라모아나': ['알라모아나 비치 파크가 가까워요'], '코올리나 리조트': ['리조트 안 수영장에서 하루를 보내요', '서쪽 바다라 노을이 예뻐요']},
 '파리': {'마레 지구 (3·4구)': ['피카소 미술관 같은 작은 박물관이 가까워요'], '생제르맹 (6구)': ['뤽상부르 공원이 가까워요'], '에펠탑 주변 (7·15구)': ['센강 유람선 선착장이 가까워요'],
         '오페라·9구': ['오페라 가르니에가 바로 앞이에요'], '몽마르트르 (18구)': ['사크레쾨르 대성당 야경이 가까워요']},
 '런던': {'웨스트엔드·코벤트가든': ['지하철 노선이 촘촘해요'], '사우스뱅크': ['테이트 모던이 가까워요'], '켄싱턴': ['자연사·V&A 박물관이 걸어서 가까워요'], '패딩턴': ['하이드 파크가 가까워요'], '타워힐·시티': ['런던탑이 바로 앞이에요']},
 '로마': {'테르미니역 주변': ['공항버스도 여기서 출발해요'], '구시가 (판테온·나보나)': ['트레비 분수까지 걸어가요'], '스페인 광장 주변': ['보르게세 공원이 가까워요'], '바티칸 쪽 (프라티)': ['산탄젤로성이 가까워요'],
         '트라스테베레': ['옛 골목 분위기가 좋아요', '다리 건너 구시가까지 걸어가요']},
 '바르셀로나': {'에이샴플레': ['지하철 노선이 많이 지나가요'], '고딕 지구·보른': ['피카소 미술관이 가까워요', '바르셀로네타 해변까지 걸어가요'], '바르셀로네타': ['해산물 식당이 많아요', '해변 산책로가 길어요'],
           '그라시아': ['그라시아 거리 쇼핑가와 이어져요'], '스페인 광장·산츠': ['몬주익 분수·미술관이 가까워요']},
}


def area_pros(city, name, goods):
    xs = list(goods) + [x for x in AREA_PLUS.get(city, {}).get(name, []) if x not in goods]
    return xs[:3]


# ── 교통 (공식 페이지에서 확인한 것만): (출발, 도착, 수단, 걸리는 시간, 출처 이름, 출처 주소) ──
_KIX = ('간사이공항 공식 안내', 'https://www.kansai-airport.or.jp/en/access/from-airport/train')
_HND = ('하네다공항 공식 안내', 'https://tokyo-haneda.com/en/access/train')
_FUK = ('일본정부관광국(JNTO)', 'https://www.japan.travel/en/plan/airport-access/fukuoka-airport/')
_CTS = ('일본정부관광국(JNTO)', 'https://www.japan.travel/en/plan/airport-access/new-chitose-airport/')
_TPE = ('타이베이시 관광 공식 사이트', 'https://travel.taipei/en/information/taoyuanmetro')
_LHR = ('히스로공항 공식 안내', 'https://www.heathrow.com/transport-and-directions/getting-to-central-london')
TRANSIT = {
 '오사카': [('간사이공항', '난바역', '난카이 특급 라피트', '약 34~39분', *_KIX), ('간사이공항', '텐노지역', 'JR 특급 하루카', '약 30분', *_KIX),
          ('간사이공항', '신오사카역', 'JR 특급 하루카', '약 50분', *_KIX), ('간사이공항', '오사카역(우메다)', 'JR 간쿠쾌속', '약 65분', *_KIX)],
 '교토': [('간사이공항', '교토역', 'JR 특급 하루카', '약 75분', *_KIX)],
 '도쿄': [('하네다공항', '시나가와역', '게이큐 전철', '약 18분', *_HND), ('하네다공항', '하마마쓰초역', '도쿄 모노레일', '약 20분', *_HND),
         ('나리타공항(공항제2빌딩역)', '닛포리역', '게이세이 스카이라이너', '가장 빠르면 36분', '게이세이 전철', 'https://www.keisei.co.jp/keisei/tetudou/skyliner/jp/skyliner/index.php')],
 '후쿠오카': [('후쿠오카공항 (국내선 터미널 지하철역)', '하카타역', '지하철 공항선', '약 5분', *_FUK), ('후쿠오카공항 (국내선 터미널 지하철역)', '텐진역', '지하철 공항선', '약 11분', *_FUK)],
 '삿포로': [('신치토세공항', '삿포로역', 'JR 직통 열차', '40분 조금 안 돼요', *_CTS), ('신치토세공항', '삿포로 시내', '공항버스', '약 1시간 15분', *_CTS)],
 '홍콩': [('홍콩국제공항', '홍콩역(센트럴)', '에어포트 익스프레스', '약 24분', '홍콩국제공항 공식 안내', 'https://www.hongkongairport.com/en/transport/to-from-airport/airport-express.page')],
 '싱가포르': [('창이공항', '시내', '택시 (요금 약 25~45 싱가포르 달러)', '약 30분', '창이공항 공식 안내', 'https://www.changiairport.com/en/at-changi/transport-and-directions/leaving-the-airport.html')],
 '타이베이': [('타오위안공항 제1터미널', '타이베이역', '공항철도 직통열차', '약 35분', *_TPE), ('타오위안공항 제2터미널', '타이베이역', '공항철도 직통열차', '약 38분', *_TPE),
           ('타오위안공항 제1터미널', '타이베이역', '공항철도 보통열차', '약 50분', *_TPE)],
 '런던': [('히스로공항', '패딩턴역', '히스로 익스프레스', '약 15분', *_LHR), ('히스로공항', '런던 중심', '엘리자베스선', '45분 안쪽', *_LHR), ('히스로공항', '런던 중심', '지하철(언더그라운드)', '1시간 안쪽', *_LHR)],
 '파리': [('샤를드골공항', '파리 시내 (북역·샤틀레)', 'RER B선', '약 30분', '파리교통공사(RATP)', 'https://www.bonjour-ratp.fr/en/aeroports/roissy-charles-de-gaulle/acces/rer/')],
 '로마': [('피우미치노공항', '테르미니역', '레오나르도 익스프레스', '약 32분', '트렌이탈리아', 'https://www.trenitalia.com/en/services/leonardo-express.html')],
}

ONSEN = {'오사카', '도쿄', '후쿠오카', '교토', '삿포로'}
POOLVILLA = {'다낭', '나트랑', '발리', '세부', '푸꾸옥', '코타키나발루', '괌', '사이판', '하와이', '치앙마이', '방콕', '오키나와'}
BIZ = {'도쿄', '오사카', '후쿠오카', '삿포로', '싱가포르', '홍콩', '상하이', '방콕', '타이베이', '호찌민', '하노이', '런던', '파리'}
AG_REL = 'nofollow sponsored noopener'
AG_SEARCH = 'https://www.agoda.com/ko-kr/search'


# 아고다 도시 ID (아고다 도시 페이지에서 직접 확인한 값). 검색은 ?city=ID&checkIn=&los=&rooms=&adults=&children= 형식만 날짜가 들어가요.
AG_CITY = {'괌': 6126, '교토': 1784, '나트랑': 2679, '다낭': 16440, '도쿄': 5085, '런던': 233, '로마': 16594, '마카오': 21397, '바르셀로나': 2002, '발리': 17193,
           '방콕': 9395, '사이판': 16932, '삿포로': 3435, '상하이': 3987, '세부': 4001, '싱가포르': 4064, '오사카': 9590, '오키나와': 717899, '치앙마이': 7401,
           '코타키나발루': 5070, '타이베이': 4951, '파리': 15470, '푸꾸옥': 17188, '하노이': 2758, '하와이': 10921, '호찌민': 13170, '홍콩': 16808, '후쿠오카': 16527}


def default_dates():
    import datetime
    t = datetime.date.today()
    ci = t + datetime.timedelta(days=((5 - t.weekday()) % 7) or 7)   # 다가오는 토요일
    return ci.isoformat(), 2


def agoda_search(city, star5=False):
    """도시 ID 검색 (기본: 다가오는 토~월, 객실 1·성인 2). 페이지 안 스크립트가 열 때마다 날짜를 다시 맞춰요."""
    ci, los = default_dates()
    return AG_SEARCH + f'?city={AG_CITY[city]}&checkIn={ci}&los={los}&rooms=1&adults=2&children=0' + ('&hotelStarRating=5' if star5 else '')


# 정적 링크(명소·지역·스타일 버튼)의 날짜를 오늘 기준 '다가오는 토~월'로 다시 맞춰요
DATE_JS = ('<script>(function(){var t=new Date();t.setHours(0,0,0,0);var c=new Date(t);c.setDate(t.getDate()+((6-t.getDay()+7)%7||7));'
           'var s=c.getFullYear()+"-"+("0"+(c.getMonth()+1)).slice(-2)+"-"+("0"+c.getDate()).slice(-2);'
           '[].forEach.call(document.querySelectorAll("a.agd"),function(a){a.href=a.href.replace(/checkIn=[0-9-]+/,"checkIn="+s)})})();</script>')


class Pick:
    def __init__(self, N):
        self.h, self.n = int(hashlib.md5(('x' + N).encode()).hexdigest(), 16), 0

    def __call__(self, *xs):
        self.n += 1
        return xs[(self.h // (5 ** self.n)) % len(xs)]


def _eun(w):   # 은/는
    c = re.sub(r'[\s)\]]+$', '', w)[-1:]
    if '가' <= c <= '힣':
        return w + ('은' if (ord(c) - 0xAC00) % 28 else '는')
    return w + '는'


def _i(w):   # 이/가 (지역 이름 뒤)
    c = re.sub(r'[\s)\]]+$', '', w)[-1:]
    if '가' <= c <= '힣':
        return w + ('이' if (ord(c) - 0xAC00) % 28 else '가')
    return w + '이'


def find_area(C, *keys):
    for n, pt, fit, g, b in C['areas']:
        if any(k in fit for k in keys):
            return n, fit
    return None


CSS = """
.ic{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:12px}.ic>div{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;min-width:0}
.ic b{display:block;font-size:14px;color:var(--mute);font-weight:400}.ic strong{display:block;font-size:18px;font-weight:500;margin-top:2px;color:#fff;overflow-wrap:anywhere}.ic p{font-size:14.5px;color:var(--sub);margin-top:4px;overflow-wrap:anywhere}.ic a,.trt td a{color:#a9b4ff;text-decoration:underline}
.h3x{margin-top:22px;font-size:18px;font-weight:500}
.sc a.go,.stc a.go{display:inline-block;margin-top:10px;font-size:14px;padding:7px 12px;border-radius:10px;background:#2c2a45;border:1px solid #4a4678}
.stl{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px;margin-top:12px}.stc{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;min-width:0;display:flex;flex-direction:column}.stc h3{font-size:17px;font-weight:500}.stc p{font-size:14.5px;color:var(--sub);margin-top:4px;flex:1}.stc a.go{align-self:flex-start}
.trw{overflow-x:auto}.trt{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;font-size:15px}.trt th,.trt td{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}.trt thead th{color:var(--mute);font-weight:400;background:var(--bg2)}.trt td a{font-size:13.5px}
.ac li.b2{font-size:13.5px;color:var(--mute);margin-top:4px}.ac li.b2:before{content:"－";color:#ffb4a8}
.hs{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;margin-top:14px}.hs h2{font-size:18px;font-weight:500;margin:0 0 10px}
.hs .f{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end}.hs .f>div{flex:1 1 140px;min-width:0}.hs .f>div:first-child{flex:2 1 220px}.hs .f>div:last-child{flex:0 1 auto}.hs label{display:block;font-size:12.5px;color:var(--mute);margin-bottom:4px}
.hs .in{width:100%;height:46px;border-radius:10px;border:1px solid #3a3a52;background:#15151d;color:#fff;padding:0 12px;font-size:15px;text-align:left;font-family:inherit;box-sizing:border-box;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.hs .in.on{border-color:#6b70d6}
.hs .go2{height:46px;padding:0 18px;border-radius:10px;border:1px solid #6b70d6;background:#2a2c5a;color:#fff;font-size:15px;white-space:nowrap;display:inline-flex;align-items:center}
.hs .cal{display:none;margin-top:12px;background:#15151d;border:1px solid var(--line);border-radius:12px;padding:14px}.hs .cal.on{display:block}
.hs .ch{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:14px;color:var(--sub)}.hs .ch button{width:34px;height:34px;border-radius:8px;border:1px solid #3a3a52;color:#fff}
.hs .ms{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}.hs .mt{font-size:15px;margin-bottom:6px;color:#fff}
.hs .g7{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:3px;text-align:center;font-size:13.5px}.hs .g7 span{color:var(--mute);font-size:12px;padding:4px 0}.hs .g7 span.r{color:#ff8e8e}
.hs .g7 button{height:36px;border-radius:8px;color:#e9e9f1;font-size:14px;padding:0}.hs .g7 button.r{color:#ff8e8e}.hs .g7 button:disabled{opacity:.3}.hs .g7 button.md{background:#22244a}.hs .g7 button.sel{background:#4a4fb0;color:#fff}
.hs .gp{display:none;margin-top:12px;background:#15151d;border:1px solid var(--line);border-radius:12px;padding:14px;max-width:420px}.hs .gp.on{display:block}.hs .gp .row{display:flex;justify-content:space-between;align-items:center;padding:6px 0;font-size:15px}
.hs .gp .st{display:flex;align-items:center;gap:10px}.hs .gp .st button{width:32px;height:32px;border-radius:8px;border:1px solid #3a3a52;color:#fff;font-size:17px}.hs .gp select{height:34px;border-radius:8px;background:#15151d;color:#fff;border:1px solid #3a3a52;margin:4px 6px 0 0}
.hs .nt{font-size:13px;color:var(--mute);margin-top:10px}.hs .nt b{color:#ff8e8e;font-weight:400}
@media(max-width:860px){.ic{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:600px){.hs .f>div:first-child,.hs .f>div:nth-child(4),.hs .f>div:last-child{flex:1 1 100%}.hs .go2{width:100%;justify-content:center;box-sizing:border-box}}
@media(max-width:600px){.ic{grid-template-columns:1fr}.hs .ms{grid-template-columns:1fr}.hs .ms>div+div{display:none}.trt thead{display:none}.trt,.trt tbody,.trt tr,.trt td{display:block;width:100%;box-sizing:border-box}.trt tr{border-bottom:1px solid var(--line);padding:8px 0}.trt td{border:0;padding:3px 12px}.trt td:before{content:attr(data-l) " · ";color:var(--mute);font-size:13px}}
"""


# ── 0) 날짜·인원으로 숙소 찾기 ──
def search_box(C):
    N = C['name']
    hol = json.dumps(kr_holidays(), ensure_ascii=False)
    return ('<section class="hs" id="hs" aria-label="날짜·인원으로 숙소 찾기"><h2>날짜·인원으로 숙소 찾기</h2><div class="f">'
            f'<div class="w"><label for="hsA">지역</label><div id="hsA" class="in" style="display:flex;align-items:center">{E(N)} 전체</div></div>'
            '<div><label for="hsI">체크인</label><button type="button" id="hsI" class="in"></button></div>'
            '<div><label for="hsO">체크아웃</label><button type="button" id="hsO" class="in"></button></div>'
            '<div class="w"><label for="hsG">객실·인원</label><button type="button" id="hsG" class="in"></button></div>'
            f'<div class="w"><a id="hsGo" class="go2" href="{E(agoda_search(N))}" target="_blank" rel="{AG_REL}">{E(N)} 숙소 보기 ↗</a></div></div>'
            '<div class="cal" id="hsC"><div class="ch"><button type="button" id="hsP" aria-label="이전 달">‹</button><span id="hsT"></span><button type="button" id="hsN" aria-label="다음 달">›</button></div><div class="ms" id="hsM"></div></div>'
            '<div class="gp" id="hsGP"><div class="row"><span>객실</span><span class="st"><button type="button" data-k="r" data-d="-1" aria-label="객실 빼기">−</button><b id="hsr">1</b><button type="button" data-k="r" data-d="1" aria-label="객실 더하기">+</button></span></div>'
            '<div class="row"><span>성인</span><span class="st"><button type="button" data-k="a" data-d="-1" aria-label="성인 빼기">−</button><b id="hsa">2</b><button type="button" data-k="a" data-d="1" aria-label="성인 더하기">+</button></span></div>'
            '<div class="row"><span>어린이 (17세 이하)</span><span class="st"><button type="button" data-k="c" data-d="-1" aria-label="어린이 빼기">−</button><b id="hsc">0</b><button type="button" data-k="c" data-d="1" aria-label="어린이 더하기">+</button></span></div><div id="hsAg"></div></div>'
            '<p class="nt" id="hsX"></p><p class="nt">달력의 <b>빨간 날</b>은 주말과 한국 공휴일이에요. 버튼을 누르면 아고다에서 ' + E(N) + ' 전체 숙소를 같은 날짜·인원으로 새 창에 열어요. 동네는 아고다 지도에서 골라 보세요. 가격·평점은 아고다 화면에서 확인하세요.</p></section>'
            '<script>(function(){var H=' + hol + ',$=function(i){return document.getElementById(i)},W="일월화수목금토",T=new Date();T.setHours(0,0,0,0);'
            'var ci=new Date(T);ci.setDate(T.getDate()+((6-T.getDay()+7)%7||7));var co=new Date(ci);co.setDate(ci.getDate()+2);var pick=0,base=new Date(ci.getFullYear(),ci.getMonth(),1),g={r:1,a:2,c:0,ag:[]};'
            'function iso(d){return d.getFullYear()+"-"+("0"+(d.getMonth()+1)).slice(-2)+"-"+("0"+d.getDate()).slice(-2)}function lab(d){return (d.getMonth()+1)+"월 "+d.getDate()+"일 ("+W[d.getDay()]+")"}'
            'function red(d){return d.getDay()===0||d.getDay()===6||H[iso(d)]}'
            'function month(m){var y=m.getFullYear(),mo=m.getMonth(),f=new Date(y,mo,1).getDay(),n=new Date(y,mo+1,0).getDate(),h="<div><div class=\\"mt\\">"+y+"년 "+(mo+1)+"월</div><div class=\\"g7\\">";'
            'for(var i=0;i<7;i++)h+="<span"+(i===0||i===6?" class=\\"r\\"":"")+">"+W[i]+"</span>";for(i=0;i<f;i++)h+="<i></i>";'
            'for(var d=1;d<=n;d++){var x=new Date(y,mo,d),c=[];if(red(x))c.push("r");if(+x===+ci||+x===+co)c.push("sel");else if(x>ci&&x<co)c.push("md");'
            'h+="<button type=\\"button\\" data-d=\\""+iso(x)+"\\" class=\\""+c.join(" ")+"\\""+(x<T?" disabled":"")+(H[iso(x)]?" title=\\""+H[iso(x)]+"\\"":"")+">"+d+"</button>"}return h+"</div></div>"}'
            'function draw(){var m2=new Date(base.getFullYear(),base.getMonth()+1,1);$("hsM").innerHTML=month(base)+month(m2);$("hsT").textContent=(pick?"체크아웃":"체크인")+" 날짜를 골라 주세요";'
            '$("hsI").textContent=lab(ci);$("hsO").textContent=lab(co);$("hsI").classList.toggle("on",$("hsC").classList.contains("on")&&!pick);$("hsO").classList.toggle("on",$("hsC").classList.contains("on")&&pick);'
            'var los=Math.round((co-ci)/864e5);$("hsG").textContent="객실 "+g.r+" · 성인 "+g.a+(g.c?" · 어린이 "+g.c:"");'
            'var hs=[],d=new Date(ci);for(;d<co;d.setDate(d.getDate()+1))if(H[iso(d)])hs.push(H[iso(d)]);$("hsX").textContent=los+"박"+(hs.length?" · 한국 공휴일 포함("+hs.filter(function(v,i,a){return a.indexOf(v)===i}).join(", ")+")":"");'
            'var u="' + AG_SEARCH + '?city=' + str(AG_CITY[N]) + '&checkIn="+iso(ci)+"&los="+los+"&rooms="+g.r+"&adults="+g.a+"&children="+g.c+(g.c?"&childages="+g.ag.join(","):"");$("hsGo").href=u}'
            'function ages(){var h="";for(var i=0;i<g.c;i++){h+="<select aria-label=\\"어린이 "+(i+1)+" 나이\\" data-i=\\""+i+"\\">";for(var a=0;a<18;a++)h+="<option"+(a===(g.ag[i]||0)?" selected":"")+" value=\\""+a+"\\">"+a+"세</option>";h+="</select>"}$("hsAg").innerHTML=g.c?"<div style=\\"font-size:13px;color:var(--mute);margin-top:6px\\">어린이 나이 (숙소 요금이 달라져요)</div>"+h:""}'
            '$("hsM").addEventListener("click",function(e){var b=e.target.closest("button[data-d]");if(!b)return;var p=b.dataset.d.split("-"),d=new Date(+p[0],p[1]-1,+p[2]);'
            'if(!pick||d<=ci){ci=d;co=new Date(d);co.setDate(d.getDate()+1);pick=1}else{co=d;pick=0;$("hsC").classList.remove("on")}draw()});'
            '$("hsI").onclick=function(){pick=0;$("hsGP").classList.remove("on");$("hsC").classList.add("on");base=new Date(ci.getFullYear(),ci.getMonth(),1);draw()};'
            '$("hsO").onclick=function(){pick=1;$("hsGP").classList.remove("on");$("hsC").classList.add("on");draw()};'
            '$("hsP").onclick=function(){var b=new Date(base.getFullYear(),base.getMonth()-1,1);if(b>=new Date(T.getFullYear(),T.getMonth(),1)){base=b;draw()}};$("hsN").onclick=function(){base=new Date(base.getFullYear(),base.getMonth()+1,1);draw()};'
            '$("hsG").onclick=function(){$("hsC").classList.remove("on");$("hsGP").classList.toggle("on");draw()};'
            '$("hsGP").addEventListener("click",function(e){var b=e.target.closest("button[data-k]");if(!b)return;var k=b.dataset.k,v=g[k]+(+b.dataset.d),mn={r:1,a:1,c:0}[k],mx={r:9,a:20,c:6}[k];g[k]=Math.max(mn,Math.min(mx,v));if(g.r>g.a)g.a=g.r;while(g.ag.length<g.c)g.ag.push(0);g.ag.length=g.c;ages();draw()});'
            '$("hsAg").addEventListener("change",function(e){g.ag[+e.target.dataset.i]=+e.target.value;draw()});draw()})();</script>')


# ── 1) 여행 정보 카드 ──
def info_card(C, mon):
    N, ck = C['name'], country_key(C)
    p = Pick(N + 'i')
    fact = dict(C['facts'])
    cells = []
    if ck in PLUG:
        v, t, ok = PLUG[ck]
        tip = {'y': '한국 둥근 두 핀 플러그가 대부분 그대로 꽂혀요.', 'p': '한국 플러그가 맞는 콘센트도 있지만 모양이 섞여 있어 멀티 어댑터가 있으면 안심이에요.', 'n': '한국 플러그가 맞지 않아 변환 플러그(멀티 어댑터)가 필요해요.'}[ok]
        if v.startswith('1'):
            tip += ' 휴대폰·노트북 충전기는 대부분 100~240V 겸용이지만 드라이어·고데기는 표시를 확인하세요.'
        cells.append(('전압·플러그', f'{v} · {t}형', E(tip) + f' <a href="{PLUG_SRC}" target="_blank" rel="noopener">IEC 세계 플러그 자료</a>'))
    if ck in CUR:
        code, nm, unit = CUR[ck]
        rates, d = fx()
        r = rates.get(code)
        link = f'<a href="https://search.naver.com/search.naver?query={urllib.parse.quote(nm + " 환율")}" target="_blank" rel="noopener">오늘 환율 확인</a>'
        if r:
            won = unit / r
            val = f'{unit:,}{nm} ≈ ' + (f'{won:,.0f}원' if won >= 10 else f'{won:,.1f}원')
            cells.append(('통화·환율', f'{E(nm)}({code})', f'{E(val)} ({E(d)} 기준 공개 환율 · 카드 결제 환율과는 조금 달라요). {link}'))
        else:
            cells.append(('통화·환율', f'{E(nm)}({code})', f'환율은 매일 바뀌어요. {link}'))
    pay = fact.get('돈', '')
    if '·' in pay:
        cells.append(('주로 쓰는 결제수단', E(p('현지 결제', '결제 방법', '돈 내는 법')), E(pay.split('·', 1)[1].strip()) + '.'))
    if ck in TEL:
        cells.append(('주요 통신사·eSIM', E(TEL[ck].split('·')[0]) + ' 외', E(TEL[ck]) + '. ' + E(p('한국 통신사 로밍이나 여행용 eSIM을 쓰면 도착하자마자 인터넷이 돼요. 휴대폰이 eSIM을 지원하는지 먼저 확인하세요.',
                                                                                          '여행용 eSIM은 출발 전에 설치해 두고 도착해서 켜기만 하면 돼요. 휴대폰 eSIM 지원 여부부터 확인하세요.',
                                                                                          '로밍, 여행용 eSIM, 현지 유심 중에 고르면 돼요. eSIM은 휴대폰 기종마다 지원 여부가 달라요.'))))
    m0 = next((w for w in C['wx'] if w[0] == mon), None)
    if m0:
        cells.append((f'{mon}월 날씨 (평년)', f'낮 {m0[1]}° · 밤 {m0[2]}°', f'한 달 강수량 {m0[3]}mm. ' + E(C['wx_tip'].get(mon, ''))))
    if '시차' in fact:
        cells.append(('시차·비행', E(fact['시차'].split('(')[0].strip()), E(fact.get('비행시간', ''))))
    return (f'<h3 class="h3x">{E(p(f"{N} 여행 정보 카드", f"{N} 가기 전 알아 둘 것", f"{N} 현지 생활 정보"))}</h3><div class="ic">'
            + ''.join(f'<div><b>{E(a)}</b><strong>{b}</strong><p>{c}</p></div>' for a, b, c in cells) + '</div>')


# ── 4) 여행 스타일별 숙소 ──
def style_cards(C):
    N = C['name']
    p = Pick(N + 's')
    out = [('5성급 호텔', p(f'{N} 5성급 호텔만 모아 보려면 별 5개 숙소를 먼저 걸러 보세요.', f'특별한 날이라면 별 5개 호텔부터 비교해 보세요. 5성급으로 거른 {N} 목록이 열려요.', f'{N}에서 고급 호텔을 찾는다면 5성급만 걸러 보고 위치를 비교하세요.'), agoda_search(N, True), '5성급')]
    if N in ONSEN:
        out.append(('온천·료칸', p('숙소 종류를 료칸으로, 편의시설을 온천으로 걸러 보세요.', '객실 온천이나 대욕장이 있는지 숙소 설명의 편의시설 칸에서 확인하세요.', '료칸은 저녁·아침 식사 포함 요금인지 먼저 보세요. 온천 시설은 편의시설에서 걸러요.'), agoda_search(N), '료칸'))
    if N in POOLVILLA:
        out.append(('풀빌라·스파 리조트', p('개인 수영장이 딸린 객실은 방 종류 이름에 풀빌라(Pool Villa)라고 적혀 있어요.', '스파·수영장 시설은 편의시설에서 거르고, 객실 전용 풀이 있는지는 방 설명에서 봐요.', '리조트형 숙소는 해변 접근성과 수영장 크기를 사진으로 먼저 확인하세요.'), agoda_search(N), '리조트'))
    fa = find_area(C, '가족', '아이')
    out.append(('가족·아이 동반', (f'{_i(fa[0])} {fa[1]} 일정에 맞는 지역이에요. ' if fa else '') + p('객실 최대 인원과 엑스트라 베드 가능 여부를 꼭 봐요.', '아이 나이를 넣고 검색하면 추가 요금이 붙는지 바로 보여요.', '패밀리룸·커넥팅룸이 있는지 방 종류에서 확인하세요.'), agoda_search(N), '가족'))
    ba = find_area(C, '가성비', '예산', '저예산', '배낭')
    out.append(('가성비 숙소', (f'{_i(ba[0])} {ba[1]} 여행에 맞는 지역이에요. ' if ba else '') + p('가격 낮은 순으로 정렬한 뒤 역·해변까지 거리를 같이 보세요.', '세금·봉사료가 포함된 최종 가격으로 비교해야 정확해요.', '무료 취소 조건을 걸어 두고 값이 내리면 다시 잡는 방법도 있어요.'), agoda_search(N), '가성비'))
    if N in BIZ:
        out.append(('비즈니스·역 근처', p('공항철도나 큰 역 근처 숙소가 이동 시간이 가장 짧아요.', '짧은 일정이면 역에서 걸어서 5~10분 안쪽 숙소가 편해요.', '업무 일정이면 책상·와이파이 후기를 먼저 확인하세요.'), agoda_search(N), '비즈니스'))
    return (f'<h3 class="h3x">{E(p(f"여행 스타일별 {N} 숙소 찾기", f"{N} 숙소, 스타일로 고르기", f"이런 숙소를 찾는다면 ({N})"))}</h3><div class="stl">'
            + ''.join(f'<div class="stc"><h3>{E(t)}</h3><p>{E(d)}</p><a class="go agd" href="{E(u)}" target="_blank" rel="{AG_REL}">' + (f'아고다에서 {E(N)} 5성급 보기' if lbl == '5성급' else f'아고다에서 {E(N)} 전체 숙소 보기 (필터로 {E(lbl)} 고르기)') + '</a></div>' for t, d, u, lbl in out) + '</div>')


# ── 5) 교통 표 ──
def transit(C):
    N = C['name']
    rows = TRANSIT.get(N)
    if not rows:
        return ''
    p = Pick(N + 't')
    body = ''.join(f'<tr><td data-l="출발">{E(a)}</td><td data-l="도착">{E(b)}</td><td data-l="이동 수단">{E(m)}</td><td data-l="걸리는 시간">{E(t)}</td><td data-l="출처"><a href="{E(u)}" target="_blank" rel="noopener">{E(s)}</a></td></tr>' for a, b, m, t, s, u in rows)
    return (f'<section class="rs" id="tr"><h2>{E(N)} 공항에서 시내 가는 법</h2><p class="s">'
            + E(p('공항·철도 운영사가 공식 안내에 적은 대략적인 시간이에요. 요금과 시간표는 출처 링크에서 최신 값을 확인하세요.',
                  '출처(공항·교통 공식 안내)에 나온 시간만 옮겼어요. 시간표와 요금은 바뀔 수 있어요.',
                  '공식 안내 기준 어림 시간이에요. 환승·대기 시간은 빠져 있어요.'))
            + f'</p><div class="trw"><table class="trt"><thead><tr><th>출발</th><th>도착</th><th>이동 수단</th><th>걸리는 시간</th><th>출처</th></tr></thead><tbody>{body}</tbody></table></div></section>')


# ── 6) 숙소 롱테일 FAQ ──
def hotel_faq(C, kwA, spots_in):
    N = C['name']
    p = Pick(N + 'f')
    ks = {k.replace(' ', '') for k in kwA if N in k}
    has = lambda *w: any((N + x) in ks for x in w)
    fact = dict(C['facts'])
    A = C['areas']
    ck = country_key(C)
    ar = lambda *keys: find_area(C, *keys)
    q = []
    first = ar('처음')
    rest = [f'{n}({fit})' for n, _, fit, _, _ in A if not first or n != first[0]]
    q.append((p(f'{N} 처음 가면 숙소는 어디가 좋아요?', f'{N} 첫 여행 숙소 위치 추천해 주세요', f'{N}에 처음 가는데 어느 동네에 묵을까요?'),
              (f'{_i(first[0])} 처음 가는 사람에게 가장 무난해요. ' if first else f'{_i(A[0][0])} 무난해요. ') + p('명소와 식당이 가깝고 길을 익히기 쉬워서예요.', '이동이 단순해 첫날부터 헤매지 않아요.', '대부분의 일정이 이 지역에서 출발하기 편해요.')
              + (' 목적이 따로 있다면 ' + ', '.join(rest) + p(' 중에서 고르세요.', '도 비교해 보세요.') if rest else '')))
    fam = ar('가족', '아이')
    q.append((p(f'{N} 가족 호텔은 어느 지역이 좋아요?', f'{N} 아이랑 묵기 좋은 숙소 지역은?', f'{N} 가족여행 숙소는 어디에 잡아요?') if has('가족호텔', '가족숙소', '대가족숙소') else p(f'{N} 아이와 함께라면 숙소는 어디가 편해요?', f'{N} 가족 숙소 고르는 기준이 있나요?'),
              (f'{_i(fam[0])} {fam[1]} 여행에 맞춰 고른 지역이에요. ' if fam else '') + p('아이가 있으면 객실 최대 인원, 엑스트라 베드, 욕조 여부를 먼저 보세요.', '패밀리룸이나 커넥팅룸이 있는지, 아이 요금이 따로 붙는지 확인하세요.', '대가족이면 방 2개짜리 아파트형 숙소나 커넥팅룸을 찾는 게 편해요.')))
    bud = ar('가성비', '예산', '저예산', '배낭')
    q.append((p(f'{N} 가성비 숙소는 어디에 많아요?', f'{N} 싼 숙소 잡기 좋은 동네는?', f'{N} 저렴한 호텔은 어느 지역이에요?'),
              (f'{bud[0]} 쪽을 먼저 보세요({bud[1]}). ' if bud else '') + p('가격 낮은 순으로 정렬한 뒤 세금이 포함된 최종 가격과 역까지 거리를 같이 비교하세요.', '같은 값이면 역이나 해변까지 걷는 시간이 짧은 곳이 결국 교통비를 아껴 줘요.', '성수기에는 값이 크게 오르니 무료 취소 요금으로 일찍 잡아 두는 게 좋아요.')))
    shop = ar('쇼핑')
    if shop:
        sg = next(a[3] for a in A if a[0] == shop[0])
        q.append((p(f'{N}에서 쇼핑하기 좋은 숙소 위치는?', f'{N} 쇼핑 위주면 어디에 묵어요?'), f'{_i(shop[0])} 쇼핑이 목적인 일정에 맞아요. ' + '. '.join(area_pros(N, shop[0], sg)) + '.'))
    q.append((p(f'{N} 5성급 호텔은 어떻게 찾아요?', f'{N} 고급 호텔 고르는 팁이 있나요?', f'{N}에서 별 5개 호텔을 찾으려면?'),
              p('이 페이지 \'여행 스타일별 숙소\'의 5성급 버튼으로 아고다 목록을 연 뒤 별점 필터가 5성인지 확인하세요. ', '아고다 목록에서 별점을 5성으로 거르면 고급 호텔만 남아요. ') + p('같은 5성급이라도 위치에 따라 이동 시간이 크게 달라지니 지도 보기로 동선을 확인하세요.', '조식·라운지 포함 여부에 따라 값 차이가 크니 요금 조건을 꼭 비교하세요.')))
    if N in ONSEN:
        q.append((p(f'{N} 료칸은 어떻게 골라요?', f'{N} 온천 료칸 예약할 때 볼 것은?') if has('료칸', '온천료칸') else p(f'{N}에 온천 료칸이 있어요?', f'{N} 온천 숙소는 어떻게 찾아요?'),
                  p('숙소 종류를 료칸으로, 편의시설을 온천으로 걸러 찾으면 돼요. 료칸은 저녁·아침 식사 포함 요금이 많아 1인 가격으로 비교해야 정확해요.', '객실 전용 노천탕이 있는 방은 방 이름에 따로 적혀 있어요. 대욕장만 있는 곳과 값 차이가 커요.')))
    elif N in POOLVILLA:
        rz = [n for n, _, fit, _, _ in A if any(w in fit for w in ('리조트', '휴양', '풀빌라', '바다'))]
        q.append((p(f'{N} 풀빌라는 어디에 많아요?', f'{N} 풀빌라 리조트 고르는 법은?', f'{N}에서 수영장 있는 숙소 찾는 법은?'),
                  (f'리조트가 모인 {", ".join(rz)} 쪽에 많아요. ' if rz else '') + p('방 이름에 풀빌라가 적혀 있는지, 수영장이 개인용인지 공용인지 확인하세요.', '개인 수영장인지 공용 풀인지는 방 설명과 사진에서 확인하세요.')))
    else:
        q.append((p(f'{N} 수영장 있는 호텔 찾을 수 있어요?', f'{N} 호텔 수영장은 어떻게 확인해요?'), p('편의시설에서 수영장을 거르면 돼요. 실내인지 실외인지, 운영 계절이 있는지도 숙소 설명에 적혀 있어요.', '수영장 여부는 편의시설 필터로 거르고, 겨울에도 여는지 숙소에 확인하세요.')))
    q.append((p(f'{N} 반려동물 동반 숙소가 있어요?', f'{N}에 강아지와 묵을 수 있는 호텔은?', f'{N} 애견 동반 호텔 찾는 법은?'),
              p('숙소마다 반려동물 규정이 달라요. 숙소 상세의 반려동물 항목과 추가 요금을 확인하고, 예약 전에 숙소에 직접 물어보면 확실해요.', '반려동물 허용 여부는 숙소 설명의 정책 칸에 나와요. 크기·마릿수 제한이 있는 곳이 많아요.')
              + p(' 출국·입국 검역은 농림축산검역본부와 현지 규정을 따로 준비해야 해요.', ' 동물과 함께 나가려면 검역 서류를 먼저 챙겨야 해요(농림축산검역본부 안내).')))
    q.append((p(f'{N} 호텔 조식 포함이 나아요?', f'{N} 숙소 조식은 추가하는 게 좋아요?'),
              p('조식 포함 요금과 미포함 요금의 차이를 1인 기준으로 나눠 보세요. ', '아침 일찍 나가는 일정이면 조식을 빼고 근처 식당을 쓰는 게 나을 수 있어요. ') + p(f'{A[0][0]}처럼 식당이 많은 동네라면 조식을 빼도 아침 먹을 곳이 있어요.', f'{A[-1][0]} 같은 곳은 주변 식당이 적을 수 있어 조식 포함이 편해요.', '연박이면 하루 이틀만 조식을 넣는 방법도 있어요.', f'{N} 첫날 아침은 숙소에서, 나머지는 시장·카페에서 먹는 식으로 섞어도 좋아요.')))
    apt = [n for n, _, _, g, _ in A if any('공항' in x for x in g)]
    tr = TRANSIT.get(N)
    q.append((p(f'{N} 공항 가까운 숙소는 어디예요?', f'{N} 공항셔틀 있는 호텔은?', f'{N} 늦게 도착하면 어디서 자요?'),
              (f'{", ".join(apt)} 쪽이 공항 이동이 편한 지역이에요. ' if apt else '') + p('공항셔틀은 숙소 편의시설의 공항 이동 항목에서 유료·무료를 확인하세요. ', '셔틀은 시간이 정해져 있거나 예약제인 경우가 많아요. ')
              + (f'{tr[0][0]}에서 {tr[0][1]}까지 {tr[0][2]}로 {tr[0][3]} 걸려요({tr[0][4]}).' if tr else fact.get('공항 → 시내', ''))))
    if spots_in:
        s2 = spots_in[:3]
        q.append((p(f'{s2[0]} 근처 호텔을 찾고 있어요', f'{N} 명소 근처 숙소는 어떻게 찾아요?', f'{s2[0]} 가까운 숙소 있어요?'),
                  p('가볼만한 곳 카드마다 \'근처 숙소 보기\' 버튼을 달았어요. 아고다 도시 검색이 열리면 지도에서 명소 주변으로 좁혀 보세요. ', '명소 카드 아래 버튼을 누르면 아고다 도시 검색이 열려요. 지도 보기로 명소 주변을 좁혀 보세요. ') + '·'.join(s2) + p(' 같은 곳을 기준으로 지도에서 가까운 숙소를 골라 보세요.', ' 주변 숙소를 지도로 비교해 보세요.')))
    best = fact.get('여행하기 좋은 때', '')
    q.append((p(f'{N} 숙소는 언제 예약하는 게 좋아요?', f'{N} 호텔 예약 시기가 있나요?'), p('사람이 몰리는 철에는 일찍 잡을수록 선택지가 넓어요. ', '성수기에는 좋은 위치부터 먼저 찹니다. ') + (f'여행 철 참고: {best}.' if best else '') + ' 위쪽 날짜 검색창에서 한국 공휴일이 낀 날짜를 바로 확인할 수 있어요.'))
    if ck in PLUG:
        v, t, ok = PLUG[ck]
        q.append((p(f'{N} 호텔 콘센트는 한국 것 그대로 써요?', f'{N} 숙소에서 충전하려면 돼지코가 필요해요?'),
                  f'{_eun(N)} {v}, {t}형 콘센트를 써요. ' + {'y': '한국 플러그가 대부분 그대로 맞아요.', 'p': '한국 플러그가 맞는 곳도 있지만 모양이 섞여 있어 멀티 어댑터를 챙기면 안심이에요.', 'n': '한국 플러그가 맞지 않아 변환 플러그가 필요해요.'}[ok]))
    if '·' in fact.get('돈', ''):
        q.append((p(f'{N} 숙소 결제는 카드로 해요?', f'{N} 호텔에서 현금이 필요해요?'), p('숙소는 예약할 때 카드로 내는 경우가 많고, 현지에선 ', '예약은 카드로 하고, 도착해서는 ') + fact['돈'].split('·', 1)[1].strip() + p('. 도시세나 보증금을 체크인 때 따로 받는 곳도 있어요.', '. 체크인 때 보증금(디파짓)을 잡는 숙소가 있으니 카드 한도를 남겨 두세요.')))
    wet = max(C['wx'], key=lambda w: w[3])
    q.append((p(f'{N} 비 많이 오는 달에는 숙소를 어떻게 골라요?', f'{N} 우기에 묵기 좋은 숙소는?'),
              f'{_eun(N)} {wet[0]}월 강수량이 가장 많아요(평년 {wet[3]}mm). ' + p('비 오는 날엔 역이나 쇼핑몰과 이어진 숙소가 움직이기 편해요.', '이 철엔 실내에서 시간을 보낼 수 있는 시설이 있는 숙소가 좋아요.')))
    pk = list(C['plans'])
    q.append((p(f'{N} 숙소를 두 곳으로 나눠도 돼요?', f'{N} 일정 중 숙소를 옮기는 게 나아요?'),
              p(f'{pk[-1]}처럼 길게 머문다면 ', '일정이 길면 ') + p('도심 숙소와 휴양 숙소를 나눠 묵는 사람도 많아요. 짐 옮기는 시간을 반나절 정도 잡으세요.', '근교 당일치기가 많은 날은 역 근처, 쉬는 날은 전망 좋은 숙소로 나누는 방법이 있어요.')))
    q.append((p(f'{N} 에어비앤비 말고 호텔이 나아요?', f'{N} 아파트형 숙소도 괜찮아요?', f'{N}에서 레지던스형 숙소는 어때요?'), p(f'{pk[0]}처럼 짧은 일정이면 프런트가 있는 호텔이 짐 맡기기·체크인이 편해요.', '아파트형 숙소는 세탁기·주방이 있어 장기 여행에 좋아요.', '인원이 많으면 방이 둘인 레지던스가 호텔 방 두 개보다 나을 때가 있어요.') + ' ' + p('현지 숙박 규정상 단기 임대를 제한하는 곳도 있으니 등록된 숙소인지 확인하세요.', '늦게 도착한다면 24시간 프런트가 있는지 보세요.', f'{N} 공항 도착 시간이 늦다면 셀프 체크인 방법을 미리 받아 두세요.')))
    q.append((p(f'{N} 체크인 전에 짐을 맡길 수 있어요?', f'{N} 숙소 체크아웃 뒤 짐 보관돼요?', f'{N} 마지막 날 짐은 어디에 둬요?'), (f'{tr[0][1]}처럼 큰 역에는 짐 보관함이 있는 경우가 많아요. ' if tr else '') + p('대부분의 호텔은 체크인 전·체크아웃 뒤에 프런트에서 짐을 맡아 줘요. 무인 숙소나 아파트형은 안 되는 곳이 있으니 미리 물어보세요.', '프런트가 있는 호텔은 보통 짐을 맡아 줘요. 셀프 체크인 숙소는 근처 짐 보관소를 찾아야 할 수 있어요.')))
    night = ar('야경', '전망', '노을')
    if night:
        q.append((p(f'{N}에서 전망 좋은 숙소는 어디예요?', f'{N} 야경 보이는 호텔 지역은?'), f'{_i(night[0])} {night[1]}에 맞는 지역이에요. ' + p('방 종류 이름에 전망(뷰)이 적혀 있는지 확인하고 층수 요청을 남겨 보세요.', '같은 호텔도 전망 객실은 값이 따로니 방 이름을 꼼꼼히 보세요.')))
    return q


def faq_ld(faq):
    strip = lambda s: re.sub(r'<[^>]+>', '', html.unescape(str(s)))
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": strip(q), "acceptedAnswer": {"@type": "Answer", "text": strip(a)}} for q, a in faq]}, ensure_ascii=False) + '</script>'
