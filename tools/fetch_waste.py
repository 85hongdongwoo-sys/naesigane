"""공공데이터포털 '전국대형폐기물수거수수료정보표준데이터'(15114146)를 받아 data/waste.json 으로 정리해요.
포털 화면의 다운로드 버튼과 같은 주소를 써요(로그인·키 필요 없음)."""
import json, os, time, urllib.parse, urllib.request
PK = '15114146'
BASE = 'https://www.data.go.kr'
UA = {'User-Agent': 'Mozilla/5.0', 'Referer': f'{BASE}/data/{PK}/standard.do'}

def get(url):
    for i in range(4):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))
        except Exception as e:
            print('retry', i, e); time.sleep(5 * (i + 1))
    raise SystemExit('다운로드 실패')

h = get(f'{BASE}/download/columList.json?pk={PK}&ext=CSV')
cols, total, svc = h['tableVO']['colNmList'], int(h['totalCount']), h['tableVO']['svcTableNm']
rows, per = [], 5000
for page in range(1, total // per + 2):
    q = [('colNmList', c) for c in cols] + [('totalCount', total), ('svcTableNm', svc), ('perPage', per), ('page', page)]
    part = get(f'{BASE}/download/standard.json?publicDataPk={PK}&' + urllib.parse.urlencode(q))
    print('page', page, len(part)); rows += part
    if len(part) < per:
        break
out = []
for r in rows:
    try:
        fee = int(float(str(r.get('FEE') or 0).replace(',', '')))
    except ValueError:
        fee = None
    out.append([r.get('CTPV_NM') or '', r.get('SGG_NM') or '', (r.get('LAR_WAS_NM') or '').strip(), r.get('LAR_WAS_SE_NM') or '',
                (r.get('LAR_WAS_SPCFCT') or '').strip(), r.get('PAID_FREE_YN') or '', fee, r.get('MNG_INST_NM') or '', r.get('CRTR_YMD') or ''])
os.makedirs('data', exist_ok=True)
json.dump({'_src': f'공공데이터포털 전국대형폐기물수거수수료정보표준데이터({PK})', '_cols': ['시도', '시군구', '품목', '구분', '규격', '유무료', '수수료', '관리기관', '기준일'],
           '_fetched': time.strftime('%Y-%m-%d'), 'rows': out}, open('data/waste.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('rows', len(out), 'of', total)
