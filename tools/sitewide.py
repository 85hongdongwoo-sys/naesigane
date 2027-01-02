"""사이트 전체를 메인('오늘 특가') 기준 하나의 틀로: 같은 머리(로고·검색·메뉴), 같은 다크 색, 왼쪽 목차·오른쪽 사이드.
build.py 맨 끝에서 _site 전체 HTML에 적용해요."""
import os, re, colorsys, importlib.util

def _pdk(ROOT):
    sp = importlib.util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

ACTIVE = [('/생필품/', '/생필품/'), ('/핫딜/', '/생필품/'), ('/브랜드/', '/생필품/'), ('/추천/', '/생필품/'), ('/메뉴추천/', '/메뉴추천/'), ('/고치기/', '/고치기/'), ('/여행/', '/여행/'),
          ('/착한가격업소/', '/착한가격업소/'), ('/음식점/', '/음식점/'), ('/우리동네/', '/우리동네/'), ('/안내/', '/우리동네/'), ('/병원/', '/우리동네/'), ('/전문가/', '/우리동네/'),
          ('/자동차정비/', '/우리동네/'), ('/아파트/', '/우리동네/'), ('/키워드/', '/키워드/'), ('/아마존/', '/아마존/'), ('/알리/', '/아마존/'), ('/공짜/', '/공짜/'), ('/상품/', '/')]

# ---------- 색 바꾸기 (밝은 옛 디자인 → 메인과 같은 다크)
P = dict(bg='#111116', bg2='#17171f', card='#1c1c26', card2='#24242f', line='#33333f', ink='#f6f6fa', sub='#e6e6f0', mute='#bdbdcf', acc='#8a93ff', accs='#2c2a45')
ROOTV = {'--bg': P['bg'], '--card': P['card'], '--text': P['ink'], '--sub': P['mute'], '--line': 'rgba(255,255,255,.1)', '--fill': P['card2'], '--accent': P['acc'], '--accent-soft': P['accs'], '--warm': '#e0b07a'}

def _hex(c):
    c = c.lstrip('#')
    if len(c) == 3: c = ''.join(x * 2 for x in c)
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))

def _tohex(r, g, b):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(v * 255))) for v in (r, g, b))

def _txt(c):
    r, g, b = _hex(c); h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < .18:
        if l >= .9: return c
        return P['ink'] if l < .2 else P['sub'] if l < .38 else P['mute']
    if l < .5: return _tohex(*colorsys.hls_to_rgb(h, .74, min(s, .7)))
    return c

def _bgc(c):
    r, g, b = _hex(c); h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < .18:
        if l >= .97: return P['card']
        if l >= .9: return P['card2']
        if l >= .72: return P['line']
        if l < .3: return P['bg2']
        return '#4a4a5a'
    if l >= .85: return _tohex(*colorsys.hls_to_rgb(h, .2, .25))
    if l >= .6: return _tohex(*colorsys.hls_to_rgb(h, .3, .3))
    return _tohex(*colorsys.hls_to_rgb(h, .34, min(s, .38)))

HEXRE = re.compile(r'#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')
def _val(prop, v):
    prop = prop.strip().lower()
    if 'var(' in v and not HEXRE.search(v) and 'rgba' not in v: return v
    istext = prop in ('color', 'fill', 'stroke', 'caret-color', '-webkit-text-fill-color', 'text-decoration-color') or prop.startswith('--t')
    if prop in ('box-shadow', 'text-shadow', 'filter'):
        return v
    f = _txt if istext else _bgc
    v = HEXRE.sub(lambda m: f(m.group(0)), v)
    v = re.sub(r'\bwhite\b', P['card'] if not istext else 'white', v) if not istext else v
    if not istext:
        v = re.sub(r'rgba\(\s*0\s*,\s*0\s*,\s*0\s*,\s*([.\d]+)\s*\)', lambda m: f'rgba(255,255,255,{min(.18, float(m.group(1)) * 1.3):.2f})', v)
    return v

DECL = re.compile(r'(?<![\w-])(--[\w-]+|[a-z-]+)\s*:\s*([^;{}]+)')
def darken_css(css):
    def rep(m):
        prop, v = m.group(1), m.group(2)
        if prop in ROOTV and HEXRE.search(v) or prop in ROOTV and 'rgba' in v:
            return f'{prop}:{ROOTV[prop]}'
        if prop.startswith('--'):
            return f'{prop}:{_val("color" if re.search(r"text|ink|sub|mute|fg", prop) else "background", v)}'
        return f'{prop}:{_val(prop, v)}'
    css = DECL.sub(rep, css)
    return 'html{color-scheme:dark}' + css if False else css

def darken_html(h):
    h = re.sub(r'(<style[^>]*>)(.*?)(</style>)', lambda m: m.group(1) + darken_css(m.group(2)) + m.group(3), h, flags=re.S)
    h = re.sub(r'style="([^"]*)"', lambda m: 'style="' + darken_css(m.group(1)) + '"', h)
    return h

OLD_EXTRA = """
/* 쿠팡 버튼 작게·차분하게 */
a.btn.cp,.wrap2 a.btn.cp{display:inline-flex!important;width:auto!important;max-width:max-content!important;align-self:flex-start!important;margin-left:0!important;min-height:0!important;height:auto!important;padding:6px 14px!important;font-size:13.5px!important;font-weight:400!important;background:#2c2a45!important;border:1px solid #3d3a60!important;color:#e6e6f0!important;border-radius:9px!important;box-shadow:none!important}
html,body{background:#111116!important;color:#f6f6fa}
.wrap2 .ppg{display:block}.wrap2 .pps2,.wrap2 .pp-notice,.wrap2 .pp-menu2{display:none!important}
.wrap2 .ppgx{max-width:none}
.wrap2 img{max-width:100%}
.wrap2 input,.wrap2 select,.wrap2 textarea{background:#17171f;color:#f6f6fa;border-color:#33333f}
.wrap2 main p,.wrap2 main li,.wrap2 main td,.wrap2 main dd{color:#e6e6f0}.wrap2 main .sub,.wrap2 main .dl-note,.wrap2 main small,.wrap2 main .note,.wrap2 main figcaption{color:#bdbdcf}.wrap2 main h1,.wrap2 main h2,.wrap2 main h3,.wrap2 main h4{color:#f6f6fa}
"""

def _boost(css):
    """머리 CSS가 옛 스타일보다 이기게: 선택자 앞에 body 를 붙여요 (:root·*·html·body 빼고)"""
    def fix(m):
        sel, body = m.group(1), m.group(2)
        if sel.strip().startswith('@'):
            return m.group(0)
        out = []
        for x in sel.split(','):
            x = x.strip()
            if not x or x.startswith((':root', '*', 'html', 'body')) or x.startswith('@'):
                out.append(x)
            else:
                out.append('body ' + x)
        return ','.join(out) + '{' + body + '}'
    return re.sub(r'([^{}]+)\{([^{}]*)\}', fix, css)


def run(ROOT, OUT):
    pdk = _pdk(ROOT)
    home = open(os.path.join(ROOT, 'tools', 'preview_dark.tpl.html'), encoding='utf-8').read()
    hs, he = home.find('<header>'), home.find('</header>') + 9
    HEADER = home[hs:he]
    st = home[home.find('<style>') + 7:home.find('</style>')]
    HCSS = st[:st.find('/* 3단 */')] + '@media(max-width:760px){.hd{height:56px;gap:10px}.logo span{display:none}.hr{display:none}.qp{position:fixed;left:8px;right:8px;top:60px}}'
    HCSS = _boost(HCSS)
    HJS = ('<script>(function(){var f=document.getElementById("qf");if(!f)return;f.addEventListener("submit",function(e){e.preventDefault();var v=document.getElementById("qi").value.trim();location.href="/"+(v?"?q="+encodeURIComponent(v):"")})})();</script>')
    # s.css 다크로
    for fn in os.listdir(OUT):
        if fn.endswith('.css'):
            fp = os.path.join(OUT, fn)
            _c = open(fp, encoding='utf-8').read()
            while True:   # 머리는 메인 CSS만 쓰게
                _n = re.sub(r'(^|[{}])([^{}@]*\.(?:logo|gnb)\b[^{}]*)\{[^{}]*\}', r'\1', _c)
                if _n == _c: break
                _c = _n
            open(fp, 'w', encoding='utf-8').write(darken_css(_c))
    n = {'all': 0, 'old': 0, 'dark': 0}
    for dp, dn, fns in os.walk(OUT):
        if '/preview/hotdeal-dark' in dp:
            continue
        for fn in fns:
            if not fn.endswith('.html'):
                continue
            fp = os.path.join(dp, fn)
            rel = '/' + os.path.relpath(fp, OUT).replace(os.sep, '/')
            if rel == '/index.html':
                continue
            h = open(fp, encoding='utf-8').read()
            if '<header' not in h:
                continue
            path = rel[:-10] if rel.endswith('index.html') else rel
            act = next((a for p, a in ACTIVE if path.startswith(p)), '')
            hdr = HEADER.replace(' class="on"', '')
            if act:
                hdr = hdr.replace(f'<a href="{act}">', f'<a class="on" href="{act}">', 1)
            old = 'pp-top' in h or '/s.css' in h
            # 머리 바꾸기
            h = re.sub(r'<div class="pp-util">.*?</div></div>', '', h, count=1, flags=re.S)
            h = re.sub(r'<header[^>]*>.*?</header>', lambda m: hdr, h, count=1, flags=re.S)
            if old:
                h = darken_html(h)
                n['old'] += 1
            else:
                n['dark'] += 1
            # 머리 CSS (메인과 똑같이) — 맨 뒤에 넣어 이기게
            h = h.replace('</head>', '<style>' + HCSS + (OLD_EXTRA if old else '') + ('body .kwh,body .kwh .wrap{background:#111116!important;border-bottom:1px solid #2a2a36!important}body .bar{background:#17171f!important;border-bottom:1px solid #33333f}body .bar .kwlogo,body .bar .kwh>a:first-child{display:none}' if path.startswith('/키워드/') else '') + '</style><meta name="color-scheme" content="dark only"></head>', 1)
            if old and 'class="wrap2"' not in h and not path.startswith('/키워드/'):
                m = re.search(r'<main(\s[^>]*)?>', h)
                if m:
                    tag = m.group(0)
                    h = h.replace(tag, '<main class="in">', 1)
                    h = pdk.unify(h, act or '/')
                    if 'id="app"' in tag:
                        h = h.replace('<main class="in">', '<main class="in" id="app">', 1)
            h = h.replace('</body>', HJS + '</body>', 1)
            open(fp, 'w', encoding='utf-8').write(h)
            n['all'] += 1
    print('사이트 전체 통일:', n)


def unify_price(OUT, P='#ff5c6c'):
    """가격 빨강을 사이트 전체 한 색으로 (옛 #D9302C 등)."""
    import re as _re
    rx = _re.compile(r'#(?:D9302C|d9302c|ff8fa3|FF8FA3)\b')
    for dp, _, fs in os.walk(OUT):
        for f in fs:
            if f.endswith(('.html', '.css')):
                fp = os.path.join(dp, f)
                t = open(fp, encoding='utf-8').read()
                u = rx.sub(P, t)
                if u != t:
                    open(fp, 'w', encoding='utf-8').write(u)
