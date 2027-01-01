"""페이지마다 똑같이 들어간 <style>·<script> 묶음을 파일 하나로 빼서 사이트 용량을 줄여요.

같은 내용이 50쪽 넘게 반복되고 400바이트 넘는 것만 /x/<해시>.css|js 로 옮기고,
원래 자리에는 <link rel="stylesheet"> / <script src> 를 그 자리에 그대로 둬서
적용 순서(CSS 우선순위·스크립트 실행 순서)는 바뀌지 않아요.
사용: python3 tools/dedupe_assets.py _site
"""
import collections
import hashlib
import os
import re
import sys

MIN_REPEAT, MIN_BYTES = 50, 400
STYLE = re.compile(r'<style>(.*?)</style>', re.S)
SCRIPT = re.compile(r'<script>(.*?)</script>', re.S)   # 속성 없는 일반 스크립트만 (ld+json·src·type 있는 건 제외)


def run(out):
    files = []
    for d, _, fs in os.walk(out):
        for f in fs:
            if f.endswith('.html'):
                files.append(os.path.join(d, f))
    cnt = collections.Counter()
    for p in files:
        s = open(p, encoding='utf-8').read()
        for m in STYLE.finditer(s):
            cnt[('css', m.group(1))] += 1
        for m in SCRIPT.finditer(s):
            body = m.group(1)
            if '</' not in body:   # 안에 html 조각 문자열이 있는 스크립트는 그대로 둬요
                cnt[('js', body)] += 1
    pick = {k: hashlib.sha1(k[1].encode()).hexdigest()[:12] for k, n in cnt.items() if n >= MIN_REPEAT and len(k[1].encode()) >= MIN_BYTES}
    if not pick:
        print('dedupe: 옮길 것 없음')
        return
    os.makedirs(os.path.join(out, 'x'), exist_ok=True)
    for (kind, body), h in pick.items():
        open(os.path.join(out, 'x', f'{h}.{kind}'), 'w', encoding='utf-8').write(body)
    before = after = 0
    for p in files:
        s = open(p, encoding='utf-8').read()
        before += len(s.encode())
        t = STYLE.sub(lambda m: f'<link rel="stylesheet" href="/x/{pick[("css", m.group(1))]}.css">' if ('css', m.group(1)) in pick else m.group(0), s)
        t = SCRIPT.sub(lambda m: f'<script src="/x/{pick[("js", m.group(1))]}.js"></script>' if ('js', m.group(1)) in pick else m.group(0), t)
        after += len(t.encode())
        if t != s:
            open(p, 'w', encoding='utf-8').write(t)
    print(f'dedupe: 공통 파일 {len(pick)}개, html {before // 2**20}MB → {after // 2**20}MB')


if __name__ == '__main__':
    run(sys.argv[1] if len(sys.argv) > 1 else '_site')
