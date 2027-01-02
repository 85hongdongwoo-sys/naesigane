"""지정한 키워드만 네이버 검색광고 키워드 도구로 조회해 로그에 출력 (저장·배포 없음).
입력: 환경변수 HINTS (쉼표로 구분). 각 키워드의 월간 검색량과 관련 연관어 상위 15개를 보여 줌."""
import json, os, re, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import kw_fetch as K

def tot(r):
    return sum(5 if K.num(r.get(k)) == '< 10' else K.num(r.get(k)) for k in ('monthlyPcQcCnt', 'monthlyMobileQcCnt'))

def main():
    if not (K.KEY and K.SEC):
        print('키 없음'); return 1
    hints = [h.strip().replace(' ', '') for h in os.environ.get('HINTS', '').split(',') if h.strip()]
    res = {}
    for h in hints:
        try:
            rows = K.call([h])
        except Exception as e:
            print('실패', h, e); time.sleep(1); continue
        time.sleep(0.4)
        me = next((r for r in rows if r.get('relKeyword', '').lower() == h.lower()), None)
        rel = sorted((r for r in rows if r is not me), key=lambda r: -tot(r))
        stem = h[:2]
        rel = [r for r in rel if stem in r.get('relKeyword', '')][:15]
        res[h] = {'total': tot(me) if me else None, 'mobile': K.num(me.get('monthlyMobileQcCnt')) if me else None,
                  'related': [[r['relKeyword'], tot(r)] for r in rel]}
        print('KW', json.dumps({h: res[h]}, ensure_ascii=False))
    return 0

if __name__ == '__main__':
    sys.exit(main())
