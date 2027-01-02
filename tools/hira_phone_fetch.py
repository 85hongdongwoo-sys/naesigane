"""건강보험심사평가원 약국·병의원 기본정보(공공데이터포털 오픈API)에서 이름·주소·전화번호·좌표를 받아 data/hira_phone.json 으로 저장해요.
동네 약국·병원 목록(상가정보에는 전화번호가 없어요)에 번호를 붙일 때 써요. 7일 안에 받은 게 있으면 건너뛰어요.
키(DATA_GO_KR_KEY)가 없거나 이 API 활용 승인이 안 돼 있으면 아무것도 안 하고 0 으로 끝나요."""
import json, os, sys, time, datetime, urllib.parse, urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'hira_phone.json')
KEY = (os.environ.get('DATA_GO_KR_KEY') or '').strip()
APIS = {'약국': 'https://apis.data.go.kr/B551182/pharmacyInfoService/getParmacyBasisList',
        '병원': 'https://apis.data.go.kr/B551182/hospInfoServicev2/getHospBasisList'}


def page(url, no):
    q = urllib.parse.urlencode({'serviceKey': KEY, 'pageNo': no, 'numOfRows': 1000, '_type': 'json'})
    r = urllib.request.Request(url + '?' + q, headers={'User-Agent': 'Mozilla/5.0 (naesigane.co.kr build)'})
    j = json.loads(urllib.request.urlopen(r, timeout=60).read().decode('utf-8', 'replace'))
    b = j['response']['body']
    it = (b.get('items') or {}).get('item') or []
    return (it if isinstance(it, list) else [it]), int(b.get('totalCount') or 0)


def main():
    if not KEY:
        print('HIRA: 키 없음'); return
    try:
        old = json.load(open(OUT, encoding='utf-8'))
        if (datetime.date.today() - datetime.date.fromisoformat(old['_fetched'])).days < 7:
            print('HIRA: 7일 안에 받은 자료 사용', {k: len(v) for k, v in old['rows'].items()}); return
    except Exception:
        old = None
    rows = {}
    for kind, url in APIS.items():
        out = []
        try:
            it, tot = page(url, 1)
            out += it
            for no in range(2, min(120, tot // 1000 + 2)):
                it, _ = page(url, no); out += it; time.sleep(0.2)
        except Exception as e:
            print('HIRA', kind, '받기 실패:', type(e).__name__, str(e)[:200])
        rows[kind] = [[x.get('yadmNm', ''), x.get('addr', ''), x.get('telno', ''), x.get('YPos'), x.get('XPos')] for x in out if x.get('telno')]
        print('HIRA', kind, len(rows[kind]))
    if sum(len(v) for v in rows.values()) < 1000:
        print('HIRA: 너무 적어서 저장 안 함'); return
    json.dump({'_fetched': datetime.date.today().isoformat(), '_src': '건강보험심사평가원 약국·병의원 기본정보', 'rows': rows}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('HIRA 실패:', e)
    sys.exit(0)
