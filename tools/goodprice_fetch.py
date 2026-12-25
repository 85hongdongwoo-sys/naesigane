"""공공데이터포털 '행정안전부_착한가격업소 등록현황' CSV 를 받아 data/goodprice.csv 로 저장해요.
분기마다 새 파일이 올라와 파일 번호가 바뀌니, 상세 페이지에서 그때그때 번호를 찾아요. (GitHub Actions 에서 실행)
실패해도 사이트 만들기는 계속되도록 0 으로 끝나요."""
import json, os, re, sys, time, urllib.parse, urllib.request

PK = '15172358'
BASE = 'https://www.data.go.kr'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'goodprice.csv')
UA = {'User-Agent': 'Mozilla/5.0 (naesigane.co.kr build)', 'X-Requested-With': 'XMLHttpRequest'}

def req(url, data=None):
    r = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers=UA)
    return urllib.request.urlopen(r, timeout=60).read()

def main():
    html = req(f'{BASE}/data/{PK}/fileData.do').decode('utf-8', 'replace')
    m = re.search(r"fn_fileDataDown\('(\d+)',\s*'([^']+)'", html)
    if not m:
        raise RuntimeError('다운로드 번호를 못 찾았어요')
    j = json.loads(req(f'{BASE}/tcs/dss/selectFileDataDownload.do?recommendDataYn=Y', {'publicDataPk': m.group(1), 'publicDataDetailPk': m.group(2)}))
    if not j.get('status'):
        raise RuntimeError('파일 정보를 못 받았어요')
    q = urllib.parse.urlencode({'atchFileId': j['atchFileId'], 'fileDetailSn': j['fileDetailSn'], 'dataNm': j['dataSetFileDetailInfo']['dataNm']})
    b = req(f'{BASE}/cmm/cmm/fileDownload.do?{q}')
    t = b.decode('utf-8-sig') if b[:3] == b'\xef\xbb\xbf' else b.decode('cp949', 'replace')
    if '업소명' not in t[:400] or t.count('\n') < 1000:
        raise RuntimeError('받은 파일이 이상해요')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(t)
    print(f"착한가격업소 {t.count(chr(10))}줄 저장 ({j['dataSetFileDetailInfo']['dataNm']})")

if __name__ == '__main__':
    for i in range(3):
        try:
            main(); break
        except Exception as e:
            print('착한가격업소 받기 실패:', e); time.sleep(10 * (i + 1))
    sys.exit(0)
