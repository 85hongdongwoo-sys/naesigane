"""한국관광공사 국문 관광정보(KorService2)에서 지역별 관광지(사진 있는 것)를 받아 tour.json 으로 저장.
TOUR_API_KEY (없으면 DATA_GO_KR_KEY) 필요. 사용: python3 tools/tour_fetch.py out.json [지난.json]
사진 저작권: 공공누리 1·3유형 — 출처(한국관광공사) 표시, 사진을 바꾸지 않고 그대로 써요."""
import json, urllib.request, urllib.parse, os, sys, time, urllib.parse, urllib.request, datetime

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


WIKI = 'https://en.wikipedia.org/w/api.php'


def wiki(params):
    q = dict(params, format='json', formatversion=2)
    req = urllib.request.Request(WIKI + '?' + urllib.parse.urlencode(q), headers={'User-Agent': 'naesigane.co.kr travel page (bot@naesigane.co.kr)'})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            print('위키 다시 시도', i + 1, e, flush=True)
            time.sleep(3 * (i + 1))
    return {}


def strip_html(t):
    import re
    return re.sub(r'<[^>]+>', '', t or '').strip()


def fetch_world(old):
    """해외 명소 사진: 영어 위키백과 대표 사진(위키미디어 공용, 자유 이용 사진)과 저작자·라이선스."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from world_spots import WORLD
    titles = [t for *_, spots in WORLD for _, t in spots]
    page_img = {}
    for i in range(0, len(titles), 40):
        j = wiki({'action': 'query', 'titles': '|'.join(titles[i:i + 40]), 'prop': 'pageimages', 'piprop': 'name', 'redirects': 1})
        qd = j.get('query') or {}
        back = {}
        for n in (qd.get('normalized') or []) + (qd.get('redirects') or []):
            back[n['to']] = back.get(n['from'], n['from'])
        for pg in qd.get('pages') or []:
            if pg.get('pageimage'):
                src = pg['title']
                while src in back:
                    src = back[src]
                page_img[src] = pg['pageimage']
                page_img[pg['title']] = pg['pageimage']
        time.sleep(1)
    files = sorted(set(page_img.values()))
    info = {}
    for i in range(0, len(files), 40):
        j = wiki({'action': 'query', 'titles': '|'.join('File:' + f for f in files[i:i + 40]), 'prop': 'imageinfo',
                  'iiprop': 'url|extmetadata', 'iiurlwidth': 900})
        for pg in (j.get('query') or {}).get('pages') or []:
            ii = (pg.get('imageinfo') or [{}])[0]
            md = ii.get('extmetadata') or {}
            lic = strip_html((md.get('LicenseShortName') or {}).get('value'))
            if not ii.get('thumburl') or not lic:
                continue
            info[pg['title'].split(':', 1)[1].replace(' ', '_')] = {
                'i': ii['thumburl'], 'cr': (strip_html((md.get('Artist') or {}).get('value'))[:40] + ' / ' + lic + ' · Wikimedia Commons').strip(' /'),
                'u': ii.get('descriptionurl', '')}
        time.sleep(1)
    out = []
    for grp, city, ag, spots in WORLD:
        items = []
        for ko, t in spots:
            f = page_img.get(t)
            m = info.get((f or '').replace(' ', '_'))
            if m:
                items.append({'t': ko, 'a': city, 'i': m['i'], 'th': m['i'], 'g': [m['i']], 'cr': m['cr'], 'src': m['u']})
        print(f'{city}: 명소 사진 {len(items)}/{len(spots)}', flush=True)
        out.append({'group': grp, 'name': city, 'agoda': f'https://www.agoda.com/ko-kr/city/{ag}.html', 'items': items})
    if sum(len(r['items']) for r in out) < 20 and old:
        print('해외 사진을 거의 못 받아서 지난 것을 그대로 써요')
        return old
    return out


def fetch_photos(old):
    """사이트 곳곳에 쓰는 실물 사진 (photo_list.PHOTOS) — 위키미디어 공용 자유 이용 사진"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from photo_list import PHOTOS
    titles = sorted(set(v for v in PHOTOS.values() if not v.startswith(('q:', 'f:'))))
    page_img = {v: v[2:] for v in PHOTOS.values() if v.startswith('f:')}
    for q in sorted(set(v for v in PHOTOS.values() if v.startswith('q:'))):   # 공용 파일 검색: 맨 위 사진 파일
        j = wiki({'action': 'query', 'list': 'search', 'srsearch': q[2:] + ' filetype:bitmap', 'srnamespace': 6, 'srlimit': 5}, ) if False else None
        try:
            j = json.loads(urllib.request.urlopen(urllib.request.Request('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'list': 'search', 'srsearch': q[2:] + ' filetype:bitmap', 'srnamespace': 6, 'srlimit': 5, 'format': 'json', 'formatversion': 2}), headers={'User-Agent': 'naesigane-bot/1.0 (bot@naesigane.co.kr)'}), timeout=30).read())
            hit = [r['title'].split(':', 1)[1] for r in (j.get('query') or {}).get('search') or [] if r['title'].lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
            if hit:
                page_img[q] = hit[0]
        except Exception as e:
            print('공용 검색 실패', q, e)
        time.sleep(1)
    for i in range(0, len(titles), 40):
        j = wiki({'action': 'query', 'titles': '|'.join(titles[i:i + 40]), 'prop': 'pageimages', 'piprop': 'name', 'redirects': 1})
        qd = j.get('query') or {}
        back = {}
        for n in (qd.get('normalized') or []) + (qd.get('redirects') or []):
            back[n['to']] = back.get(n['from'], n['from'])
        for pg in qd.get('pages') or []:
            if pg.get('pageimage'):
                src = pg['title']
                while src in back:
                    src = back[src]
                page_img[src] = pg['pageimage']; page_img[pg['title']] = pg['pageimage']
        time.sleep(1)
    files = sorted(set(page_img.values()))
    info = {}
    for i in range(0, len(files), 40):
        j = wiki({'action': 'query', 'titles': '|'.join('File:' + f for f in files[i:i + 40]), 'prop': 'imageinfo', 'iiprop': 'url|extmetadata', 'iiurlwidth': 900})
        for pg in (j.get('query') or {}).get('pages') or []:
            ii = (pg.get('imageinfo') or [{}])[0]
            md = ii.get('extmetadata') or {}
            lic = strip_html((md.get('LicenseShortName') or {}).get('value'))
            if not ii.get('thumburl') or not lic or ii['thumburl'].lower().endswith(('.svg.png',)):
                continue
            info[pg['title'].split(':', 1)[1].replace(' ', '_')] = {'i': ii['thumburl'], 'cr': (strip_html((md.get('Artist') or {}).get('value'))[:40] + ' / ' + lic + ' · Wikimedia Commons').strip(' /'), 'u': ii.get('descriptionurl', '')}
        time.sleep(1)
    out = {}
    for k, t in PHOTOS.items():
        m = info.get((page_img.get(t) or '').replace(' ', '_'))
        if m:
            out[k] = dict(m, t=t)
        elif (old or {}).get(k, {}).get('t') == t:
            out[k] = old[k]
    print(f'실물 사진: {len(out)}/{len(PHOTOS)}', [k for k in PHOTOS if k not in out], flush=True)
    return out


def main():
    out_p = sys.argv[1]
    try:
        old = json.load(open(sys.argv[2], encoding='utf-8')) if len(sys.argv) > 2 else {}
    except Exception:
        old = {}
    old_by = {r['name']: r for r in old.get('regions', [])}
    regions = []
    for name, area, sig, must, agoda in ([] if os.environ.get('WORLD_ONLY') else REGIONS):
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
    world = fetch_world(old.get('world') or [])
    if os.environ.get('WORLD_ONLY'):
        regions = old.get('regions') or []
    if sum(len(r['items']) for r in regions) < 10:
        print('받은 관광지가 너무 적어서 저장하지 않아요'); sys.exit(1)
    photos = fetch_photos(old.get('photos') or {})
    json.dump({'date': datetime.date.today().isoformat(), 'src': '한국관광공사', 'regions': regions, 'world': world, 'photos': photos},
              open(out_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
