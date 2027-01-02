"""씨앗 키워드마다 네이버 연관 키워드를 전부 받아 out/kw_expand.json 에 저장 (업로드용). HINTS 또는 HINTS_FILE."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import kw_fetch as K

def tot(r):
    return sum(5 if K.num(r.get(k)) == '< 10' else K.num(r.get(k)) for k in ('monthlyPcQcCnt', 'monthlyMobileQcCnt'))

def main():
    if not (K.KEY and K.SEC):
        print('키 없음'); return 1
    src = os.environ.get('HINTS', '')
    if os.environ.get('HINTS_FILE') and os.path.exists(os.environ['HINTS_FILE']):
        src += ',' + open(os.environ['HINTS_FILE'], encoding='utf-8').read().replace('\n', ',')
    hints = list(dict.fromkeys(h.strip().replace(' ', '') for h in src.split(',') if h.strip()))
    allk, seeds = {}, {}
    for h in hints:
        try:
            rows = K.call([h])
        except Exception as e:
            print('실패', h, e); time.sleep(2); continue
        time.sleep(0.35)
        seeds[h] = None
        for r in rows:
            k = r.get('relKeyword')
            if not k: continue
            v = tot(r)
            if k.lower() == h.lower(): seeds[h] = v
            if k not in allk or allk[k][0] < v:
                allk[k] = [v, K.num(r.get('monthlyMobileQcCnt')) if K.num(r.get('monthlyMobileQcCnt')) != '< 10' else 5, h]
    os.makedirs('out', exist_ok=True)
    json.dump({'seeds': seeds, 'all': allk}, open('out/kw_expand.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print('씨앗', len(seeds), '연관어', len(allk))
    return 0

if __name__ == '__main__':
    sys.exit(main())
