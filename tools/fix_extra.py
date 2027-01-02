"""혼자 고치기 페이지마다 '맡기면 얼마 · 비용이 달라지는 요인 · 업체 부르기 전 체크리스트(복사) · 종류 구분표 · 우리 동네 업체 찾기'를 넣어요.
자료: tools/fix_extra_data.py. 빌드 마지막에 실행 (이미 있으면 건너뜀)."""
import os, re, json, html as _h, importlib.util as _iu
from urllib.parse import quote

E = lambda s: _h.escape(str(s), quote=True)
CHECKED = '2027-01-02'
CSS = ('<style>.fx-t{width:100%;border-collapse:collapse;font-size:14.5px}.fx-t th,.fx-t td{padding:8px 10px;border-bottom:1px solid #2b2b38;text-align:left;vertical-align:top;word-break:keep-all;overflow-wrap:anywhere}'
       '.fx-t th{color:#bdbdcf;font-weight:400;font-size:13px}.fx-t td.p{color:#ff5c6c;white-space:nowrap}.fx-src{font-size:12.5px;color:#bdbdcf;margin:6px 0}.fx-src a{color:#bdbdcf}'
       '.fx-ck{display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}.fx-ck>div{background:#1c1c26;border:1px solid #2b2b38;border-radius:12px;padding:10px 12px}'
       '.fx-ck h3{margin:0 0 6px;font-size:15px;font-weight:500;color:#FFD43B}.fx-ck ul{margin:0;padding-left:18px}.fx-ck li{margin:3px 0;line-height:1.55;font-size:14px}'
       '.fx-btn{display:inline-block;margin-top:10px;padding:6px 12px;border-radius:9px;border:1px solid #3d3a60;background:#2c2a45;color:#e6e6f0;font:inherit;font-size:13px;cursor:pointer}'
       '.fx-reg{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.fx-reg select{min-height:40px;max-width:100%;border:1px solid #33333f;border-radius:10px;background:#17171f;color:#f6f6fa;padding:0 10px;font:inherit;font-size:15px}</style>')
JS = ('<script>(function(){document.querySelectorAll(".fx-btn[data-copy]").forEach(function(b){b.onclick=function(){var t=document.getElementById(b.getAttribute("data-copy")).innerText;'
      '(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){b.textContent="복사했어요"},function(){var a=document.createElement("textarea");a.value=t;document.body.appendChild(a);a.select();try{document.execCommand("copy");b.textContent="복사했어요"}catch(e){}a.remove()})}});'
      'document.querySelectorAll(".fx-reg").forEach(function(f){var s=f.querySelector("select.sd"),g=f.querySelector("select.sg"),go=f.querySelector("button");var D=JSON.parse(f.getAttribute("data-r"));'
      'function fill(){g.innerHTML="";(D[s.value]||[]).forEach(function(x){var o=document.createElement("option");o.value=x[1];o.textContent=x[0];g.appendChild(o)})}s.onchange=fill;fill();go.onclick=function(){if(g.value)location.href=g.value}})})()</script>')


def _regions(OUT, trade):
    """{시도: [(시군구, 주소)]} — 실제로 있는 동네 업체 페이지만"""
    R = {}
    if trade == '자동차정비':
        base = os.path.join(OUT, '자동차정비')
        for sd in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            d = os.path.join(base, sd)
            if os.path.isdir(d):
                for g in sorted(os.listdir(d)):
                    if os.path.exists(os.path.join(d, g, 'index.html')):
                        R.setdefault(sd, []).append((g.replace('-', ' '), '/' + quote(f'자동차정비/{sd}/{g}') + '/'))
        return R
    base = os.path.join(OUT, '안내', trade)
    for r in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if os.path.exists(os.path.join(base, r, 'index.html')) and '-' in r:
            sd, g = r.split('-', 1)
            R.setdefault(sd, []).append((g.replace('-', ' '), '/' + quote(f'안내/{trade}/{r}') + '/'))
    return R


def _sec(cls, sid, h2, inner):
    return f'<section class="{cls}" id="{sid}"><h2>{E(h2)}</h2>{inner}</section>'


def run(ROOT, OUT):
    sp = _iu.spec_from_file_location('fix_extra_data', os.path.join(ROOT, 'tools', 'fix_extra_data.py')); X = _iu.module_from_spec(sp); sp.loader.exec_module(X)
    regcache, n = {}, 0
    for slug, d in X.D.items():
        fp = os.path.join(OUT, '고치기', slug, 'index.html')
        if not os.path.exists(fp):
            continue
        s = open(fp, encoding='utf-8').read()
        if 'id="fx-cost"' in s:
            continue
        ms, me = s.find('<main'), s.rfind('</main>')
        if ms < 0:
            continue
        body = s[ms:me]
        cls = 'rs' if 'class="rs' in body else 'card'
        title = _h.unescape(re.sub(r'<[^>]+>', ' ', (re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S) or [None, slug])[1])).split('  ')[0].strip()
        what = slug.replace('-', ' ')
        # 1) 맡기면 얼마
        if d.get('cost'):
            inner = '<p>아래는 제조사가 공식 누리집에 밝힌 <b>출장비</b>예요. 실제 청구액은 여기에 부품비와 수리비(기술료)가 더해지고, 점검한 뒤에 정해져요.</p>'
            for key in d['cost']:
                C = X.COSTS[key]
                inner += (f'<h3 style="font-size:15.5px;font-weight:500;margin:12px 0 4px">{E(C["name"])}</h3><div class="tw"><table class="fx-t"><thead><tr><th scope="col">구분</th><th scope="col">금액</th></tr></thead><tbody>'
                          + ''.join(f'<tr><td>{E(a)}</td><td class="p">{E(b)}</td></tr>' for a, b in C['rows']) + '</tbody></table></div>'
                          f'<p class="fx-src">{E(C["note"])} 출처: <a href="{E(C["url"])}" target="_blank" rel="noopener">{E(C["name"])} 공식 안내</a> · {CHECKED} 확인</p>')
            inner += '<p class="fx-src">요금은 바뀔 수 있어요. 접수할 때 다시 확인하세요. 다른 회사 제품은 그 회사 서비스센터 요금표를 확인하세요.</p>'
        else:
            inner = ('<p>이 작업은 공공기관이나 제조사가 공개한 공식 요금표를 찾지 못해서 <b>금액을 적지 않았어요</b>. 어림값 대신, 아래 <b>비용이 달라지는 요인</b>을 보고 '
                     '업체 2~3곳에 같은 조건으로 견적을 받아 비교하는 게 가장 정확해요.</p>')
        html = _sec(cls, 'fx-cost', f'{what}, 맡기면 얼마?', inner)
        # 2) 요인
        html += _sec(cls, 'fx-factor', '비용이 달라지는 요인', '<ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in d['F']) + '</ul>'
                     '<p class="fx-src">견적을 비교할 때는 위 조건을 똑같이 말해야 값이 제대로 비교돼요.</p>')
        # 3) 체크리스트
        ck = (f'<div class="fx-ck" id="fxck-{E(slug)}"><div><h3>견적 받을 때 알릴 것</h3><ul>' + ''.join(f'<li>{E(x)}</li>' for x in d['T']) + '</ul></div>'
              '<div><h3>견적서에서 확인할 것</h3><ul>' + ''.join(f'<li>{E(x)}</li>' for x in d['Q']) + '</ul></div>'
              '<div><h3>작업 전·후에 할 것</h3><ul>' + ''.join(f'<li>{E(x)}</li>' for x in d['W']) + '</ul></div></div>'
              f'<button type="button" class="fx-btn" data-copy="fxck-{E(slug)}">체크리스트 복사하기</button>')
        html += _sec(cls, 'fx-check', '업체 부르기 전 체크리스트', ck)
        # 4) 종류 구분표
        if d.get('K'):
            t, head, rows = d['K']
            html += _sec(cls, 'fx-kind', t, '<div class="tw"><table class="fx-t"><thead><tr>' + ''.join(f'<th scope="col">{E(h)}</th>' for h in head) + '</tr></thead><tbody>'
                         + ''.join('<tr>' + ''.join(f'<td>{E(c)}</td>' for c in r) + '</tr>' for r in rows) + '</tbody></table></div>')
        # 5) 우리 동네 업체
        tr = d['trade']
        if tr not in regcache:
            regcache[tr] = _regions(OUT, tr)
        R = regcache[tr]
        if R:
            lab = {'자동차정비': '자동차 정비소'}.get(tr, tr.replace('-', ' ') + ' 업체')
            sds = ''.join(f'<option value="{E(k)}">{E(k)}</option>' for k in R)
            html += _sec(cls, 'fx-near', f'우리 동네 {lab} 찾기',
                         f'<p>혼자 하기 어렵다면 동네 {E(lab)} 목록에서 가까운 곳을 찾아 위 체크리스트대로 견적을 받아 보세요.</p>'
                         f'<div class="fx-reg" data-r="{E(json.dumps(R, ensure_ascii=False))}"><select class="sd" aria-label="시·도">{sds}</select>'
                         '<select class="sg" aria-label="시·군·구"></select><button type="button" class="fx-btn" style="margin-top:0">업체 보기</button></div>')
        # 넣을 자리: '이럴 땐' 섹션 앞 → 없으면 자주 묻는 질문 앞 → 없으면 main 끝
        pos = -1
        for pat in (r'<section[^>]*>\s*<h2[^>]*>[^<]*이럴 땐', r'<section[^>]*>\s*<h2[^>]*>[^<]*자주 묻는 질문', r'<section[^>]*class="[^"]*faq'):
            m = re.search(pat, body)
            if m:
                pos = m.start(); break
        body = (body[:pos] + html + body[pos:]) if pos >= 0 else body + html
        s = s[:ms] + body + s[me:]
        s = s.replace('</head>', CSS + '</head>', 1).replace('</body>', JS + '</body>', 1)
        open(fp, 'w', encoding='utf-8').write(s)
        n += 1
    print('혼자 고치기 비용·체크리스트·동네 업체 칸:', n)
    return n
