"""한국관광공사 국문 관광정보(KorService2)에서 지역별 관광지(사진 있는 것)를 받아 tour.json 으로 저장.
TOUR_API_KEY (없으면 DATA_GO_KR_KEY) 필요. 사용: python3 tools/tour_fetch.py out.json [지난.json]
사진 저작권: 공공누리 1·3유형 — 출처(한국관광공사) 표시, 사진을 바꾸지 않고 그대로 써요."""
import json, os, sys, time, urllib.parse, urllib.request, datetime

KEY = (os.environ.get('TOUR_API_KEY') or os.environ.get('DATA_GO_KR_KEY') or '').strip()
URL = 'https://apis.data.go.kr/B551011/KorService2/areaBasedList2'
IMG_URL = 'https://apis.data.go.kr/B551011/KorService2/detailImage2'
# (지역 이름, areaCode, sigunguCode, 주소에 들어가야 할 말, 아고다 도시 주소)
# (지역 이름, 법정동 시도 코드, 법정동 시군구 코드, 주소에 들어가야 할 말, 아고다 도시 주소)
# 새로 올라온 자료는 예전 지역코드(areaCode)가 비어 있어서 법정동 코드로 불러요.
REGIONS = [
    ('제주', 50, None, '제주', 'https://www.agoda.com/ko-kr/city/jeju-kr.html'),
    ('부산', 26, None, '부산', 'https://www.agoda.com/ko-kr/city/busan-kr.html'),
    ('서울', 11, None, '서울', 'https://www.agoda.com/ko-kr/city/seoul-kr.html'),
    ('강릉', 51, 150, '강릉', 'https://www.agoda.com/ko-kr/city/gangneung-si-kr.html'),
    ('경주', 47, 130, '경주', 'https://www.agoda.com/ko-kr/city/gyeongju-si-kr.html'),
    ('여수', 46, 130, '여수', 'https://www.agoda.com/ko-kr/city/yeosu-si-kr.html'),
    ('인천', 28, None, '인천', 'https://www.agoda.com/ko-kr/city/incheon-kr.html'),
]
PER = 12


def get(params, url=None):
    q = dict(params, serviceKey=KEY, MobileOS='ETC', MobileApp='naesigane', _type='json')
    req = urllib.request.Request((url or URL) + '?' + urllib.parse.urlencode(q), headers={'User-Agent': 'Mozilla/5.0 (naesigane.co.kr)'})
    for i in range(2):
        try:
            t0 = time.time()
            with urllib.request.urlopen(req, timeout=45) as r:
                j = json.load(r)
            print(f"  {params.get('contentTypeId') or 'img'} p{params.get('pageNo')} {time.time() - t0:.1f}초 {len(((j.get('response') or {}).get('body') or {}).get('items') or {} and (j['response']['body']['items'].get('item') or []))}개", flush=True)
            items = ((j.get('response') or {}).get('body') or {}).get('items') or {}
            return items.get('item') or [] if isinstance(items, dict) else []
        except Exception as e:
            print('다시 시도', i + 1, e, flush=True)
            time.sleep(3 * (i + 1))
    return None


def https(u):
    return ('https://' + u[len('http://'):]) if u.startswith('http://') else u


def main():
    out_p = sys.argv[1]
    try:
        old = json.load(open(sys.argv[2], encoding='utf-8')) if len(sys.argv) > 2 else {}
    except Exception:
        old = {}
    old_by = {r['name']: r for r in old.get('regions', [])}
    regions = []
    for name, area, sig, must, agoda in REGIONS:
        got = {}
        for key, ctype in (('items', 12), ('stay', 32)):
            rows = []
            for page in range(1, 9):  # 넉넉히 받아 사진 있는 것만 골라요
                q = {'lDongRegnCd': area, 'contentTypeId': ctype, 'arrange': 'Q', 'numOfRows': 40, 'pageNo': page}
                if sig:
                    q['lDongSignguCd'] = sig
                part = get(q)
                if not part:
                    break
                rows += part
                if sum(1 for it in rows if it.get('firstimage') and must in (it.get('addr1') or '')) >= PER:
                    break
            lst = []
            for it in rows or []:
                img = it.get('firstimage') or ''
                if not img or must not in (it.get('addr1') or ''):
                    continue
                lst.append({'id': it.get('contentid'), 't': (it.get('title') or '').strip(), 'a': ' '.join((it.get('addr1') or '').split()[:3]),
                            'i': https(img), 'th': https(it.get('firstimage2') or img), 'c': it.get('cpyrhtDivCd') or ''})
                if len(lst) >= PER:
                    break
            if not lst and name in old_by:  # 이번에 못 받으면 지난 것을 그대로
                lst = old_by[name].get(key) or []
            for x in lst:  # 사진 여러 장 (대표 사진 + 최대 7장)
                prev = next((y for y in (old_by.get(name, {}).get(key) or []) if y.get('id') == x['id'] and y.get('g')), None)
                if prev and old.get('date', '') >= (datetime.date.today() - datetime.timedelta(days=28)).isoformat():
                    x['g'] = prev['g']; continue
                ims = get({'contentId': x['id'], 'imageYN': 'Y', 'numOfRows': 10, 'pageNo': 1}, IMG_URL) or []
                g = [https(m.get('originimgurl') or '') for m in ims if m.get('originimgurl')]
                x['g'] = [u for u in dict.fromkeys([x['i']] + g) if u][:8]
                time.sleep(0.15)
            got[key] = lst
            time.sleep(0.4)
        items = got['items']
        print(f"{name}: 관광지 {len(items)}곳, 숙소 {len(got['stay'])}곳")
        regions.append({'name': name, 'agoda': agoda, 'items': items, 'stay': got['stay']})
    if sum(len(r['items']) for r in regions) < 10:
        print('받은 관광지가 너무 적어서 저장하지 않아요'); sys.exit(1)
    json.dump({'date': datetime.date.today().isoformat(), 'src': '한국관광공사', 'regions': regions},
              open(out_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
