"""착한가격업소·동네 업체 페이지 실물 사진 (data/biz_photos.json, 위키미디어 공용, 출처 표시)
가게 실사진(지도 사이트 사진)은 저작권 때문에 쓰지 않고, 메뉴·업종을 보여 주는 일반 사진만 써요."""
import os, json, html as _h

E = lambda s: _h.escape(str(s), quote=True)
_P = None


def get(key):
    global _P
    if _P is None:
        try:
            _P = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'biz_photos.json'), encoding='utf-8'))['p']
        except Exception:
            _P = {}
    return _P.get(key)


CSS = ('<style>.bzh{margin:0 0 12px;border-radius:14px;overflow:hidden;background:#1c1c26;border:1px solid #2b2b38}'
       '.bzh img{display:block;width:100%;aspect-ratio:16/8;object-fit:cover;background:#24242f}.bzh.pt img{object-fit:contain;background:#15151d}'
       '.bzh figcaption{font-size:12.5px;line-height:1.5;color:#bdbdcf;padding:7px 12px;overflow-wrap:anywhere}.bzh figcaption b{color:#e6e6f0;font-weight:500}.bzh figcaption a{color:#bdbdcf}'
       '.bzt{float:left;width:92px;height:92px;margin:2px 12px 4px 0;border-radius:10px;object-fit:cover;background:#24242f}'
       '@media(max-width:480px){.bzt{width:76px;height:76px;margin-right:10px}}</style>')


def hero(key, note='같은 종류를 보여 주는 사진이에요. 실제 가게·업체 사진이 아니에요.'):
    p = get(key)
    if not p:
        return ''
    return (f'<figure class="bzh{"" if p.get("l") else " pt"}"><img src="{E(p["i"])}" alt="{E(p["alt"])}" loading="lazy" decoding="async" referrerpolicy="no-referrer">'
            f'<figcaption><b>{E(p["alt"])}</b> · {E(note)} 사진 <a href="{E(p["u"])}" target="_blank" rel="noopener">{E(p["cr"])}</a></figcaption></figure>')


def thumb(key):
    p = get(key)
    if not p:
        return ''
    return f'<img class="bzt" src="{E(p["i"])}" alt="{E(p["alt"])}" loading="lazy" decoding="async" referrerpolicy="no-referrer">'


def credits(keys):
    seen, li = set(), []
    for k in keys:
        p = get(k)
        if p and p['i'] not in seen:
            seen.add(p['i'])
            li.append(f'<li>{E(p["alt"])}: <a href="{E(p["u"])}" target="_blank" rel="noopener">{E(p["cr"])}</a></li>')
    return (f'<details class="pcr" style="margin:10px 2px;font-size:12px;color:#bdbdcf"><summary>사진 출처 (같은 종류 사진, 실제 가게 사진 아님)</summary><ul>{"".join(li)}</ul></details>') if li else ''
