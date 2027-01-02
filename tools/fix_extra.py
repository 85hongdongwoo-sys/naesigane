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
    hub(OUT)
    return n


# ---------------- /고치기/ 첫 페이지 보강 (증상별 찾기·공통 순서·비용 보는 법·계절 점검·FAQ)
SYM = [('보일러 화면에 숫자·글자가 떠요', '보일러-에러코드', '회사별 에러 번호 뜻과 먼저 볼 곳'),
       ('보일러가 안 켜지거나 온수만 안 나와요', '보일러-에러', '가스 밸브·전원·물 보충 순서'),
       ('세탁기에 4C·5C·OE·UE가 떠요', '삼성-세탁기-에러코드', '삼성은 4C·5C, LG는 OE·UE부터 (LG는 LG 세탁기 페이지)'),
       ('세탁기에서 냄새가 나요', '세탁기-청소', '고무 패킹·세제통·배수 필터 청소'),
       ('건조기가 덜 말라요·코드가 떠요', '건조기-에러코드', '먼지 필터·물통·열교환기'),
       ('에어컨에 CH 번호가 떠요', '에어컨-에러코드', '리셋과 실외기·배수 확인'),
       ('냉장고가 안 시원하거나 숫자가 깜빡여요', '냉장고-에러코드', '성에·문 고무·뒤 간격'),
       ('인덕션에 U·E 같은 표시가 떠요', '인덕션-에러코드', '냄비 바닥과 전원 리셋'),
       ('변기가 막혔어요', '변기-막힘', '압축기 쓰는 법과 넘침 막기'),
       ('변기 물이 안 차거나 계속 흘러요', '변기-물이-안-차요', '필밸브·고무마개·체인'),
       ('싱크대 물이 안 내려가요', '싱크대-막힘', '트랩 분리 청소 순서'),
       ('싱크대에서 하수구 냄새가 나요', '싱크대-냄새', '트랩 물·배관 틈 막기'),
       ('수도꼭지 아래로 물이 새요', '수도꼭지-물샘', '카트리지·패킹 교체'),
       ('수도가 얼었어요', '수도-동파', '계량기·배관 녹이는 순서'),
       ('차단기가 자꾸 내려가요', '누전-차단기', '가전 하나씩 뽑아 원인 찾기'),
       ('도어락이 안 열려요', '도어락-배터리', '배터리·비상 전원 단자'),
       ('벽지에 곰팡이가 폈어요', '곰팡이-제거', '곳별 제거법과 안전하게 쓰기'),
       ('창가에 물방울이 맺혀요', '결로-곰팡이', '환기·단열·가구 띄우기'),
       ('창틈으로 찬바람이 들어와요', '외풍-문풍지', '문풍지·모헤어 고르기'),
       ('차 시동이 안 걸려요', '차-배터리-방전', '점프 순서와 긴급출동'),
       ('브레이크에서 끼익 소리가 나요', '브레이크패드-교체', '패드 두께 보는 법'),
       ('타이어 교체할 때가 됐는지 모르겠어요', '타이어-교체주기', '마모 한계선·제조일 읽기')]
HUB_FAQ = [('업체를 부르기 전에 꼭 해 볼 것이 있나요?', '전원·밸브·필터·배터리처럼 누구나 안전하게 볼 수 있는 곳부터 확인하세요. 각 페이지의 "혼자 해결하는 순서"를 따라 해 보고, 가스·전기·높은 곳 작업이 필요하면 바로 전문가를 부르세요.'),
           ('수리비는 어디서 확인해요?', '삼성전자서비스와 LG전자는 출장비를 공식 누리집에 공개해요. 각 가전 페이지의 "맡기면 얼마" 칸에 출처와 확인일을 함께 적었어요. 공식 요금표가 없는 작업은 금액 대신 비용이 달라지는 요인을 적었으니, 같은 조건으로 2~3곳 견적을 비교하세요.'),
           ('물건값은 얼마예요?', '각 페이지의 "혼자 하면 얼마" 칸에 오늘 쿠팡에 올라온 실제 상품 가격을 보여 드려요. 가격은 바뀔 수 있어요.'),
           ('우리 동네 업체는 어떻게 찾아요?', '각 페이지 아래 "우리 동네 업체 찾기"에서 시·도와 시·군·구를 고르면 동네 업체 목록으로 바로 가요.'),
           ('에러 코드 뜻이 설명서와 다르면요?', '모델마다 코드 뜻이 다를 수 있어요. 설명서와 제조사 고객센터 안내가 가장 정확해요. 저희 페이지에도 공식 자료로 확인된 코드만 적었어요.')]


def hub(OUT):
    fp = os.path.join(OUT, '고치기', 'index.html')
    if not os.path.exists(fp):
        return 0
    s = open(fp, encoding='utf-8').read()
    if 'id="fx-hub"' in s:
        return 0
    live = [x for x in SYM if os.path.exists(os.path.join(OUT, '고치기', x[1], 'index.html'))]
    rows = ''.join(f'<tr><td>{E(a)}</td><td><a href="/{quote("고치기/" + b)}/">{E(b.replace("-", " "))}</a></td><td>{E(c)}</td></tr>' for a, b, c in live)
    secs = (f'<section class="card" id="fx-hub"><h2>증상으로 바로 찾기</h2><p>지금 겪는 증상을 고르면 먼저 볼 페이지로 가요. 페이지마다 혼자 해결하는 순서, 꼭 필요한 물건, 비용이 달라지는 요인, 업체 부르기 전 체크리스트를 정리했어요.</p>'
            f'<div class="tw"><table class="fx-t"><thead><tr><th scope="col">이런 증상</th><th scope="col">먼저 볼 곳</th><th scope="col">핵심</th></tr></thead><tbody>{rows}</tbody></table></div></section>'
            '<section class="card"><h2>고장 났을 때 공통으로 하는 순서</h2><ol class="ck" style="padding-left:20px;line-height:1.75">'
            '<li><b>안전부터:</b> 가스 냄새가 나면 밸브를 잠그고 창문을 연 뒤 도시가스 회사에 연락해요. 타는 냄새나 연기가 나면 전원을 끄고 플러그를 뽑아요.</li>'
            '<li><b>화면의 코드·증상 적기:</b> 에러 번호, 언제부터, 어떤 소리·냄새가 나는지 사진과 함께 남겨 두면 혼자 고칠 때도, 업체를 부를 때도 빨라져요.</li>'
            '<li><b>쉬운 곳 먼저:</b> 전원 리셋, 밸브, 필터, 배터리, 배수구처럼 분해 없이 볼 수 있는 곳부터 확인해요.</li>'
            '<li><b>모델명 확인:</b> 제품 옆면·뒷면·문 안쪽 라벨의 모델명을 찍어 두세요. 부품을 사거나 서비스센터에 접수할 때 필요해요.</li>'
            '<li><b>그래도 안 되면:</b> 보증기간이면 제조사 서비스센터, 아니면 동네 업체 2~3곳에 같은 조건으로 견적을 받아 비교해요.</li></ol></section>'
            '<section class="card"><h2>수리비, 이렇게 보면 헷갈리지 않아요</h2>'
            '<p>가전 수리비는 보통 <b>출장비 + 부품비 + 수리비(기술료)</b>로 나뉘어요. 삼성전자서비스와 LG전자는 출장비를 공식 누리집에 공개하는데, 평일 저녁·주말과 여름(6~8월)에는 더 비싸요. 그래서 급하지 않다면 평일 낮에 접수하는 게 유리해요.</p>'
            '<p>설비·배관·전기처럼 공식 요금표가 없는 작업은 저희가 어림값을 적지 않아요. 대신 페이지마다 <b>비용이 달라지는 요인</b>(막힌 곳, 장비, 면적, 출장 시간 등)을 적어 두었으니, 같은 조건을 말하고 견적을 비교하세요. 견적서에 항목이 나뉘어 있는지, 재발하면 보증이 되는지도 꼭 물어보세요.</p></section>'
            '<section class="card"><h2>계절마다 미리 보면 좋은 것</h2><div class="tw"><table class="fx-t"><thead><tr><th scope="col">때</th><th scope="col">미리 볼 것</th></tr></thead><tbody>'
            '<tr><td>늦가을 (10~11월)</td><td>보일러 시운전, 수도 계량기 보온, 창문 문풍지, 차 배터리·부동액</td></tr>'
            '<tr><td>한겨울 (12~2월)</td><td>한파 예보 때 수도 조금 틀어 두기, 외출 모드, 결로 환기, 타이어 공기압</td></tr>'
            '<tr><td>봄 (3~5월)</td><td>에어컨 시운전·필터 청소(성수기 전에), 방충망 점검, 와이퍼</td></tr>'
            '<tr><td>여름 (6~8월)</td><td>곰팡이·습도 관리, 에어컨 배수·실외기 주변, 세탁기 청소</td></tr>'
            '<tr><td>장마 뒤</td><td>천장·벽 누수 자국, 욕실 실리콘·줄눈, 배수구</td></tr></tbody></table></div>'
            '<p class="muted" style="font-size:13px">에어컨은 여름이 되기 전에 켜 보는 게 좋아요. 고장이면 성수기 전에 접수할 수 있고, 출장비도 성수기보다 낮아요(삼성·LG 공식 안내 기준).</p></section>'
            '<section class="card"><h2>이럴 땐 혼자 하지 마세요</h2><ul class="ck"><li>가스 배관·보일러 내부, 가스레인지 연결부</li><li>분전반 안쪽, 벽 속 전선, 젖은 곳의 전기 작업</li>'
            '<li>사다리 위 높은 곳, 베란다 난간 밖 실외기</li><li>차 브레이크·조향 장치 분해</li></ul><p>이런 작업은 다치거나 더 큰 고장으로 이어질 수 있어요. 각 페이지의 "이럴 땐 혼자 하지 말고 전문가에게" 칸을 먼저 보세요.</p></section>'
            '<section class="card"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in HUB_FAQ) + '</section>')
    ms, me = s.find('<main'), s.rfind('</main>')
    body = s[ms:me]
    k = body.find('<div class="infocard">')
    body = (body[:k] + secs + body[k:]) if k > 0 else body + secs
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in HUB_FAQ]}, ensure_ascii=False)
    s = s[:ms] + body + s[me:]
    s = s.replace('</head>', CSS + f'<script type="application/ld+json">{ld}</script></head>', 1)
    open(fp, 'w', encoding='utf-8').write(s)
    print('혼자 고치기 첫 페이지 보강: 증상', len(live))
    return 1
