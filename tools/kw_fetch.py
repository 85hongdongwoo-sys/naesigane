"""네이버 검색광고 키워드 도구로 생필품 키워드 월간 검색량을 받아 data/keywords/keywords.json 에 저장.

필요한 GitHub 비밀: NAVER_AD_API_KEY, NAVER_AD_SECRET (계정 번호 3903952는 코드에 적음)
하루 한 번 돌리면 충분합니다(키워드 도구는 최근 30일 합계를 줍니다).
"""
import base64, hashlib, hmac, json, os, sys, time, urllib.parse, urllib.request, datetime, re

CID = '3903952'   # 광고 계정 번호(비밀값 아님)
def _clean(v):   # 붙여 넣을 때 딸려 온 이름표·공백·줄바꿈을 떼고 키 글자만 남김
    toks = re.findall(r'[A-Za-z0-9+/=_-]{16,}', v or '')
    return max(toks, key=len) if toks else ''
KEY = _clean(os.environ.get('NAVER_AD_API_KEY', ''))
SEC = _clean(os.environ.get('NAVER_AD_SECRET', ''))
BASE = 'https://api.searchad.naver.com'
B2B = re.compile(r'도매|OEM|제조|납품|업체|공장|대량구매|사업자|ODM|주문제작|인쇄')


def call(hints):
    path = '/keywordstool'
    ts = str(int(time.time() * 1000))
    sig = base64.b64encode(hmac.new(SEC.encode(), f'{ts}.GET.{path}'.encode(), hashlib.sha256).digest()).decode()
    q = urllib.parse.urlencode({'hintKeywords': ','.join(h.replace(' ', '') for h in hints), 'showDetail': '1'})
    req = urllib.request.Request(f'{BASE}{path}?{q}', headers={
        'X-Timestamp': ts, 'X-API-KEY': KEY, 'X-Customer': CID, 'X-Signature': sig})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get('keywordList', [])


def num(v):
    if isinstance(v, (int, float)):
        return int(v)
    return '< 10' if '<' in str(v) else int(re.sub(r'\D', '', str(v)) or 0)


def main():
    print('키 길이 확인:', len(KEY), len(SEC))
    if not (CID and KEY and SEC):
        print('네이버 검색광고 키가 없어 건너뜀'); return 0
    cat = json.load(open('data/deals/catalog.json', encoding='utf-8'))['items']
    seeds = [(c['name'], c.get('group') or '생필품') for c in cat]
    out, seen = [], set()
    for i in range(0, len(seeds), 1):          # 씨앗 하나씩: 연관어를 그 키워드 아래에 묶기 위해
        name, group = seeds[i]
        try:
            rows = call([name])
        except Exception as e:
            print('실패', name, e); time.sleep(1); continue
        time.sleep(0.4)
        if not rows:
            continue
        key = name.replace(' ', '')
        main_row = next((r for r in rows if r.get('relKeyword') == key), rows[0])
        rel = []
        for r in rows:
            k = r.get('relKeyword')
            if not k or k == main_row.get('relKeyword'):
                continue
            d = {'keyword': k, 'pc': num(r.get('monthlyPcQcCnt')), 'mobile': num(r.get('monthlyMobileQcCnt')), 'comp': r.get('compIdx')}
            if B2B.search(k):
                d['b2b'] = True
            rel.append(d)
        tot = lambda d: (5 if d['pc'] == '< 10' else d['pc']) + (5 if d['mobile'] == '< 10' else d['mobile'])
        stems = {key[:2]} | {w.replace(' ', '')[:2] for w in (cat[i].get('q') or [])}
        rel = [d for d in rel if any(st in d['keyword'] for st in stems)]   # 씨앗과 상관없는 말(계산기·뽀로로 등) 빼기
        rel.sort(key=lambda d: -tot(d))
        out.append({'keyword': main_row['relKeyword'], 'category': group,
                    'pc': num(main_row.get('monthlyPcQcCnt')), 'mobile': num(main_row.get('monthlyMobileQcCnt')),
                    'comp': main_row.get('compIdx'), 'related': rel[:40]})
        seen.add(main_row['relKeyword'])
    if len(out) < 5:
        print('받아온 키워드가 너무 적어 저장 안 함:', len(out)); return 1
    t = lambda d: (5 if d['pc'] == '< 10' else d['pc']) + (5 if d['mobile'] == '< 10' else d['mobile'])
    os.makedirs('data/keywords', exist_ok=True)
    json.dump({'updatedAt': datetime.date.today().isoformat(), 'source': '네이버 검색광고 키워드 도구(최근 30일)',
               'keywords': out, 'popular': [d['keyword'] for d in sorted(out, key=lambda d: -t(d))][:20]},
              open('data/keywords/keywords.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('저장', len(out), '개 키워드, 연관어', sum(len(d['related']) for d in out), '개')
    print('예:', [(d['keyword'], d['pc'], d['mobile']) for d in out[:5]])
    return 0


if __name__ == '__main__':
    sys.exit(main())
