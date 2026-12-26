"""공공데이터 활용신청 승인된 API가 실제로 열리는지 한 번씩 불러 본다."""
import os, json, urllib.parse, urllib.request, datetime
KEY = os.environ['DATA_GO_KR_KEY'].strip()
TKEY = (os.environ.get('TOUR_API_KEY') or '').strip() or KEY  # 관광정보는 다른 아이디의 키일 수 있어요
KST = datetime.datetime.utcnow() + datetime.timedelta(hours=9)
today = KST.strftime('%Y%m%d')
ym = (KST.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y%m')
TOUR = {'MobileOS': 'ETC', 'MobileApp': 'naesigane', '_type': 'json', 'numOfRows': 3, 'pageNo': 1}
TESTS = {
 '강원 Q': ('https://apis.data.go.kr/B551011/KorService2/areaBasedList2', dict(TOUR, arrange='Q', contentTypeId=12, areaCode=32, numOfRows=2)),
 '강원 A': ('https://apis.data.go.kr/B551011/KorService2/areaBasedList2', dict(TOUR, arrange='A', contentTypeId=12, areaCode=32, numOfRows=2)),
 '강원 법정동 51': ('https://apis.data.go.kr/B551011/KorService2/areaBasedList2', dict(TOUR, arrange='Q', contentTypeId=12, lDongRegnCd=51, numOfRows=2)),
 '강릉 법정동 51-150': ('https://apis.data.go.kr/B551011/KorService2/areaBasedList2', dict(TOUR, arrange='Q', contentTypeId=12, lDongRegnCd=51, lDongSignguCd=150, numOfRows=2)),
 '부산 숙박 Q': ('https://apis.data.go.kr/B551011/KorService2/areaBasedList2', dict(TOUR, arrange='Q', contentTypeId=32, areaCode=6, numOfRows=2)),
 '부산 숙박 searchStay': ('https://apis.data.go.kr/B551011/KorService2/searchStay2', dict(TOUR, arrange='Q', areaCode=6, numOfRows=2)),
}
_OLD = {
 **{f'단기예보 {n}줄': ('https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst', {'pageNo': 1, 'numOfRows': n, 'dataType': 'JSON', 'base_date': today, 'base_time': '0500', 'nx': 73, 'ny': 134}) for n in (50, 150, 300, 600, 1000)},
 '상가(상권)정보': ('https://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong', {'divId': 'signguCd', 'key': '11680', 'numOfRows': 3, 'pageNo': 1, 'type': 'json'}),
 '단기예보': ('https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst', {'pageNo': 1, 'numOfRows': 12, 'dataType': 'JSON', 'base_date': today, 'base_time': '0500', 'nx': 60, 'ny': 127}),
 '조폐공사 가맹점': ('https://apis.data.go.kr/B190001/localFranchisesV3/franchiseV3', {'page': 1, 'perPage': 3, 'returnType': 'JSON', 'cond[usage_rgn_cd::EQ]': '28185'}),
 '아파트 전월세': ('https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent', {'LAWD_CD': '11110', 'DEAL_YMD': ym, 'pageNo': 1, 'numOfRows': 3}),
 '아파트 매매 상세': ('https://apis.data.go.kr/1613000/RTMSDataSvcAptTradeDev/getRTMSDataSvcAptTradeDev', {'LAWD_CD': '11110', 'DEAL_YMD': ym, 'pageNo': 1, 'numOfRows': 3}),
}
out = {}
for name, (url, q) in TESTS.items():
    q = dict(q, serviceKey=TKEY if 'B551011' in url else KEY)
    t0 = __import__('time').time()
    try:
        req = urllib.request.Request(url + '?' + urllib.parse.urlencode(q), headers={'User-Agent': 'Mozilla/5.0 (naesigane.co.kr build)'})
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read().decode('utf-8', 'replace'); code = r.status
    except urllib.error.HTTPError as e:
        code, body = e.code, e.read().decode('utf-8', 'replace')
    except Exception as e:
        code, body = 'ERR', f'{type(e).__name__} {e}'
    out[name] = {'status': code, 'head': body[:700]}
    print('==', name, code, f"{__import__('time').time()-t0:.1f}초", len(body)); print(body[:700]); print()
os.makedirs('out', exist_ok=True)
json.dump(out, open('out/api_probe.json', 'w'), ensure_ascii=False, indent=1)
