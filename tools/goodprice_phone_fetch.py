"""시·도·시·군·구가 공공데이터포털에 따로 올린 '착한가격업소' 파일에서 전화번호만 모아 data/goodprice_phone.json 으로 저장해요.
행정안전부 전국 자료(goodprice.csv)에는 전화번호 칸이 없어서, 지자체 자료의 '전화번호/연락처' 칸을 업소명·주소로 맞춰 붙여요.
지어내거나 지도 사이트에서 긁어 오지 않아요. 7일 안에 받은 자료가 있으면 다시 받지 않아요. 실패해도 0 으로 끝나요. (GitHub Actions 에서 실행)"""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request, datetime

BASE = 'https://www.data.go.kr'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'goodprice_phone.json')
UA = {'User-Agent': 'Mozilla/5.0 (naesigane.co.kr build)', 'X-Requested-With': 'XMLHttpRequest'}
PKS = ('3045247 15126761 3041840 15017305 15030563 15083301 15083262 3045160 3069400 3074344 15055669 3080440 15007675 15051967 15064629 3037867 15051859 15012016 3082153 15083099 '
       '15035992 15065393 3078232 15036320 15073547 3038621 15043684 15054513 3079357 3071300 15033316 15040746 15011936 3074734 3078705 3080446 15060232 3073794 15005906 15074776 '
       '3043695 3080063 15084397 3069042 15036759 3040620 3066160 15059765 3079872 15005640 15034141 3079098 3046270 15072855 3079443 3081244 15038882 3078991 15055668 3063953 '
       '3071988 15052321 15116838 15113617 15082982 15074936 15000484 15126789 15033470 3071541 15028129 15093906 15125004 15055283 15117176 15089937 15053834 15075709 15085416 3057420 '
       '15103723 15067671 15104579 15104778 15035775 3073200 15037488 3077962 15067442 15067314 15016129 15008502 15105965 15034877 15099752 15083291 3079571 3075457 3038623 3071693 '
       '3079314 15055848 15127564 15042864 15079351 3072002 15139469 3069023 15017304 15033242 15131474 3073418 15118640 15144050 15101963 15151859 15143585 15159948 15134335 15174720 '
       '15177056 15141666 15175484 3040122 3077796 15147821').split()
PH = re.compile(r'^(0\d{1,2}|1\d{3})[-) .]?\d{3,4}[-. ]?\d{4}$|^1\d{3}-?\d{4}$')
NAME_RX = re.compile(r'업소명|상호|업체명|업소 명|업 소 명|가게명|상 호|시설명|명칭')
TEL_RX = re.compile(r'전화|연락처|TEL', re.I)
ADDR_RX = re.compile(r'도로명|주소|소재지')


def req(url, data=None):
    r = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers=UA)
    return urllib.request.urlopen(r, timeout=25).read()


def get(pk):
    html = req(f'{BASE}/data/{pk}/fileData.do').decode('utf-8', 'replace')
    m = re.search(r"fn_fileDataDown\('(\d+)',\s*'([^']+)'", html)
    if not m:
        return None, None
    j = json.loads(req(f'{BASE}/tcs/dss/selectFileDataDownload.do?recommendDataYn=Y', {'publicDataPk': m.group(1), 'publicDataDetailPk': m.group(2)}))
    if not j.get('status'):
        return None, None
    nm = j['dataSetFileDetailInfo']['dataNm']
    q = urllib.parse.urlencode({'atchFileId': j['atchFileId'], 'fileDetailSn': j['fileDetailSn'], 'dataNm': nm})
    b = req(f'{BASE}/cmm/cmm/fileDownload.do?{q}')
    if b[:2] == b'PK':
        return nm, None
    try:
        t = b.decode('utf-8-sig')
    except UnicodeDecodeError:
        t = b.decode('cp949', 'replace')
    return nm, t


def main():
    rows, src, fetched = [], {}, datetime.date.today().isoformat()
    try:
        old = json.load(open(OUT, encoding='utf-8'))
        rows, src = old.get('rows', []), old.get('_src', {})
        if (datetime.date.today() - datetime.date.fromisoformat(old['_fetched'])).days < 7:
            fetched = old['_fetched']
        else:
            rows, src = [], {}
    except Exception:
        pass
    todo = [pk for pk in PKS if pk not in src]
    if not todo:
        print('착한가격업소 전화번호: 받을 자료 없음', len(rows)); return
    print('착한가격업소 전화번호: 받을 자료', len(todo))
    for pk in todo:
        nm = t = None
        for k in range(3):   # 포털이 연결을 끊으면 잠깐 쉬었다 다시
            try:
                nm, t = get(pk); break
            except Exception as e:
                if k == 2:
                    print('받기 실패', pk, e)
                time.sleep(3 * (k + 1))
        time.sleep(1.5)
        if not t:
            continue
        try:
            R = [r for r in csv.reader(io.StringIO(t.replace('\r\n', '\n').replace('\r', '\n'), newline='')) if len(r) > 2]
        except Exception as e:
            print('읽기 실패', pk, e); continue
        if len(R) < 2:
            continue
        h = [s.strip() for s in R[0]]
        ni = next((i for i, s in enumerate(h) if NAME_RX.search(s)), -1)
        pi = next((i for i, s in enumerate(h) if TEL_RX.search(s)), -1)
        ai = next((i for i, s in enumerate(h) if ADDR_RX.search(s)), -1)
        src[pk] = nm
        if ni < 0 or pi < 0:
            continue
        n0 = len(rows)
        for r in R[1:]:
            if max(ni, pi) >= len(r):
                continue
            p = re.sub(r'\s+', '', r[pi])
            if not PH.match(p):
                continue
            rows.append([r[ni].strip(), (r[ai].strip() if 0 <= ai < len(r) else ''), p, pk])
        print(pk, nm, len(rows) - n0)
        if len(rows) >= 500:   # 중간에 끊겨도 받은 데까지는 남게
            json.dump({'_fetched': fetched, '_src': src, 'rows': rows}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    if len(rows) < 500:
        print('착한가격업소 전화번호: 너무 적어서 저장 안 함', len(rows)); return
    json.dump({'_fetched': fetched, '_src': src, 'rows': rows}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
    print('착한가격업소 전화번호 저장:', len(rows), '자료', len(src))


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print('착한가격업소 전화번호 받기 실패:', e)
    sys.exit(0)
