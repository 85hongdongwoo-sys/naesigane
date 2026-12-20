"""toss_pull.js 결과(base64)를 data/deals/toss.json 으로 바꿔요.

사용: python3 tools/toss_write.py /tmp/toss.b64
- 오늘 목록으로 통째로 바꿔요. 같은 쉐어링크에 이미 가격(price/was)이 있으면 그대로 둬요.
- 가격은 토스 앱에서만 보여서 비워 둬요 → 사이트에는 '토스에서 가격 확인'으로 나와요.
"""
import base64
import datetime
import json
import sys
import urllib.parse

PATH = 'data/deals/toss.json'
BEST = 'data/deals/toss_best.json'


def views(v):
    v = int(v or 0)
    return f'{v // 10000}만' if v >= 10000 else f'{v:,}'


def main(src):
    raw = open(src, encoding='utf-8').read().strip().strip('"')
    if raw.startswith('LOGIN'):
        sys.exit('쉐어링크 로그인이 풀렸어요: ' + raw)
    data = json.loads(base64.b64decode(raw).decode('utf-8'))
    rows, best = (data.get('deal', []), data.get('best', [])) if isinstance(data, dict) else (data, [])
    if len(best) >= 20:
        bi = []
        for n, l, i, v, low in best:
            src = i if (i or '').startswith('http') else (i or '')
            bi.append({'name': n, 'url': l, 'img': 'https://resources-fe.toss.im/image-optimize/width=720,quality=80/' + urllib.parse.quote(src, safe=''),
                       'low': bool(low), 'views': views(v)})
        bd = json.load(open(BEST, encoding='utf-8')) if __import__('os').path.exists(BEST) else {}
        bd.update({'updated': datetime.date.today().isoformat(), 'items': bi})
        json.dump(bd, open(BEST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'토스 BEST {len(bi)}개 저장')
    if len(rows) < 5:
        sys.exit(f'상품이 너무 적어요({len(rows)}개). 바꾸지 않아요.')
    d = json.load(open(PATH, encoding='utf-8'))
    old = {t.get('url'): t for t in d.get('items', [])}
    items = []
    for n, l, i, v, low, end, sold in rows:
        ends = ''
        if end:
            e = datetime.datetime.fromisoformat(end)
            ends = (e - datetime.timedelta(seconds=1)).isoformat()
        it = {'name': n, 'url': l,
              'img': 'https://resources-fe.toss.im/image-optimize/width=720,quality=80/' + urllib.parse.quote(i or '', safe=''),
              'ends': ends, 'low': bool(low), 'views': views(v)}
        if sold:
            it['soldout'] = True
        o = old.get(l)
        if o and o.get('price') and o.get('ends') == ends:
            it['price'], it['was'] = o['price'], o.get('was')
        items.append(it)
    items.sort(key=lambda x: (-('price' in x), -int(str(x['views']).replace(',', '').replace('만', '0000'))))
    d['items'] = items
    d['date'] = (items[0]['ends'][:10] if items and items[0].get('ends') else datetime.date.today().isoformat())   # 릴스가 오늘 것인지 볼 때 씀
    json.dump(d, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'토스 선착순특가 {len(items)}개 저장 (마감 {items[0]["ends"]})')


if __name__ == '__main__':
    main(sys.argv[1])
