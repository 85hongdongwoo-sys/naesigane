"""섹션별 실물 사진 넣기 — data/more_photos.json
페이지마다 [h2 제목 일부, 사진{i,cr,u,l}, 설명] 목록. 그 h2 바로 뒤에 큰 사진과 출처(저작자·라이선스)를 넣어요.
l=1 가로 사진(잘라 채우기), l=0 세로 사진(잘리지 않게 전체 보이기)."""
import os, re, json, html as _h

E = lambda s: _h.escape(str(s), quote=True)
CSS = ('<style>.pmx{margin:12px 0 16px;border-radius:14px;overflow:hidden;background:#1c1c26;border:1px solid #2b2b38}'
       '.pmx img{display:block;width:100%;aspect-ratio:16/10;object-fit:cover;background:#24242f}'
       '.pmx.pt img{aspect-ratio:4/3;object-fit:contain;background:#15151d}'
       '.pmx figcaption{font-size:12.5px;line-height:1.5;color:#bdbdcf;padding:7px 12px;word-break:keep-all;overflow-wrap:anywhere}'
       '.pmx figcaption b{color:#e6e6f0;font-weight:500}.pmx figcaption a{color:#bdbdcf}</style>')


def fig(ph, alt):
    return (f'<figure class="pmx{"" if ph.get("l") else " pt"}"><img src="{E(ph["i"])}" alt="{E(alt)}" loading="lazy" decoding="async" referrerpolicy="no-referrer">'
            f'<figcaption><b>{E(alt)}</b> · 사진 <a href="{E(ph["u"])}" target="_blank" rel="noopener">{E(ph["cr"])}</a></figcaption></figure>')


def run(ROOT, OUT):
    try:
        P = json.load(open(os.path.join(ROOT, 'data', 'more_photos.json'), encoding='utf-8'))['p']
    except Exception as e:
        print('섹션 사진 자료 없음', e); return 0
    n = 0
    for path, items in P.items():
        fp = os.path.join(OUT, path.strip('/'), 'index.html')
        if not os.path.exists(fp):
            continue
        s = open(fp, encoding='utf-8').read()
        if 'class="pmx' in s:
            continue
        ms = s.find('<main'); me = s.rfind('</main>')
        if ms < 0 or me < 0:
            continue
        body = s[ms:me]
        done = 0
        for h2, ph, alt in items:
            for m in re.finditer(r'<h2[^>]*>(.*?)</h2>', body, re.S):
                t = _h.unescape(re.sub(r'<[^>]+>', '', m.group(1)))
                if h2 in t:
                    # h2 바로 뒤 설명 한 줄(p.s / p.muted)이 있으면 그 뒤에
                    k = m.end()
                    m2 = re.match(r'\s*<p class="(?:s|muted)"[^>]*>.*?</p>', body[k:], re.S)
                    if m2:
                        k += m2.end()
                    body = body[:k] + fig(ph, alt) + body[k:]
                    done += 1
                    break
        if done:
            s = s[:ms] + body + s[me:]
            s = s.replace('</head>', CSS + '</head>', 1)
            open(fp, 'w', encoding='utf-8').write(s)
            n += done
    print('섹션 실물 사진 넣음:', n)
    return n
