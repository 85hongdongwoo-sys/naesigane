"""동파 위험 체크 (/고치기/동파-위험/ + 시도 17쪽)

예보: 기상청 단기예보 (tools/weather_fetch.py 가 하루 1번 받아 data-weather 브랜치에 둠 → 배포 때 data/weather/live.json)
단계 기준: 서울시 수도계량기 동파예보제 (일 최저기온) — 관심 -5℃ 이상 · 주의 -5 미만~-10 · 경계 -10 미만~-15 · 심각 -15 미만
"""
import json, os, datetime

SRC_URL = 'https://news.seoul.go.kr/env/archives/65631'
LEVELS = [  # (이름, 색 클래스, 설명)
    ('관심', 'lv0', '계량기함과 바깥 배관을 미리 보온해 두면 돼요.'),
    ('주의', 'lv1', '보온해 둔 곳을 다시 확인해요. 틈이 있으면 막아요.'),
    ('경계', 'lv2', '오래 집을 비우면 안쪽 수도꼭지를 가늘게 틀어 두세요.'),
    ('심각', 'lv3', '잠깐 물을 안 쓸 때도 욕실 수도꼭지를 가늘게 틀어 두세요.'),
]
def level(t):
    if t is None: return None
    return 0 if t >= -5 else 1 if t >= -10 else 2 if t >= -15 else 3

SIDO_SHORT = {'서울특별시': '서울', '부산광역시': '부산', '대구광역시': '대구', '인천광역시': '인천', '광주광역시': '광주', '대전광역시': '대전', '울산광역시': '울산',
              '세종특별자치시': '세종', '경기도': '경기', '강원특별자치도': '강원', '충청북도': '충북', '충청남도': '충남', '전북특별자치도': '전북', '전라남도': '전남',
              '경상북도': '경북', '경상남도': '경남', '제주특별자치도': '제주', '전남광주통합특별시': '전남광주'}
PICKS = [('수도계량기 보온커버', '계량기함 안을 채워 찬 바람을 막아요. 헌 옷을 넣어도 되지만 젖으면 오히려 얼어요.'),
         ('배관 보온재 수도 동파', '밖으로 드러난 수도관·보일러 배관에 끼워 감아요.'),
         ('동파방지 열선', '해마다 어는 배관이라면 전기로 데워 줘요. 감은 뒤 보온재로 덮어요.')]
KWS = [k for k, _ in PICKS]
HOUSES = [('corr', '복도식 아파트'), ('stair', '계단식 아파트'), ('villa', '빌라·단독주택'), ('office', '오피스텔·상가')]
AWAY = [('home', '집에 있어요'), ('day', '하루 비워요'), ('long', '이틀 넘게 비워요')]
XCSS = ('<style>.mn .lv0{color:#475467!important;background:#F2F4F7!important}.mn .lv1{color:#93370D!important;background:#FEF6E7!important}'
        '.mn .lv2{color:#B93815!important;background:#FEF0E7!important}.mn .lv3{color:#B42318!important;background:#FEE4E2!important}'
        '.mn .lvt{display:inline-block;padding:2px 8px;border-radius:6px;font-size:13px;font-weight:700;white-space:nowrap}'
        '.mn select{height:48px;padding:0 12px;border:1px solid #DDD;border-radius:8px;font:inherit;font-size:16px;background:#fff;color:#111;flex:1;min-width:0}'
        '.mn .tl{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:12px}.mn .tl div{padding:12px;border-radius:8px;background:#FAFAFA;border:1px solid #F0F0F0;text-align:center}'
        '.mn .tl small{display:block;color:#4E5968;font-size:12.5px;font-weight:700}.mn .tl b{font-size:20px}'
        '.mn .cnt{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:10px}.mn .cnt div{padding:10px 4px;border-radius:8px;text-align:center;font-size:12.5px;font-weight:700}.mn .cnt b{display:block;font-size:20px}'
        '.mn .ing td a{color:#111;text-decoration:none}.mn .ing th{font-size:12.5px;color:#8B95A1;font-weight:600;text-align:left;padding:6px 2px;border-bottom:1px solid var(--line)}</style>')


def build_freeze(H):
    from menu_pages import CSS, AB, ABS
    E, url_path, page, write, cp_href = H['E'], H['url_path'], H['page'], H['write'], H['cp_href']
    def link(kw):
        u = cp_href(kw)
        return u if u.startswith('https://link.coupang.com/') else None
    geo = json.load(open('data/regions_geo.json', encoding='utf-8'))['regions']
    W = {}
    if os.path.exists('data/weather/live.json'):
        try:
            W = json.load(open('data/weather/live.json', encoding='utf-8'))
        except Exception:
            W = {}
    regs = W.get('regions') or {}
    base = W.get('base', '')
    dates = sorted({d for r in regs.values() for d in r})[:3]
    def md(d):
        return f'{int(d[4:6])}월 {int(d[6:])}일'
    base_txt = (f'기상청 단기예보 {int(base[4:6])}월 {int(base[6:8])}일 {int(base[9:11])}시 발표 기준' if len(base) >= 11 else '')
    # 지역별: [오늘 최저, 내일 최저, 모레 최저, 내일 영하10도 이하 시간, 위험 단계(오늘·내일 중 높은 쪽)]
    R = {}
    for name, row in regs.items():
        t = [row.get(d, [None])[0] if d in row else None for d in dates] + [None] * (3 - len(dates))
        hrs = row.get(dates[1], [0, 0, 0])[2] if len(dates) > 1 and dates[1] in row else 0
        lv = max([level(x) for x in t[:2] if x is not None] or [None]) if any(x is not None for x in t[:2]) else None
        R[name] = t[:3] + [hrs, lv]
    has = bool(R)

    hub = url_path('고치기', '동파-위험')
    sidos = [s for s in SIDO_SHORT if any(n.startswith(s + ' ') for n in geo)]
    def deg(x):
        return '–' if x is None else f'{x:g}℃'
    def lvtag(lv):
        return '' if lv is None else f'<span class="lvt {LEVELS[lv][1]}">{LEVELS[lv][0]}</span>'
    _o = os.path.join(H['OUT'], 'menu'); os.makedirs(_o, exist_ok=True)
    json.dump({'base': base_txt, 'days': [md(d) for d in dates], 'r': R}, open(_o + '/freeze.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    AD = '이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 수수료는 구매 가격에 더해지지 않아요.'
    def picks_html():
        rows = [(k, d, link(k)) for k, d in PICKS]
        rows = [r for r in rows if r[2]]
        if not rows:
            return ''
        return ('<section class="sec"><h2>미리 챙기면 좋은 것</h2>' + ''.join(
            f'<div class="dl"><div><b>{E(k)}</b><span class="sub" style="font-size:13px">{E(d)}</span></div>'
            f'<a class="{ABS}" href="{E(l)}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기<span class="adt">광고</span></a></div>' for k, d, l in rows) + '</section>')
    def chips(group, opts):
        return ''.join(f'<button type="button" class="seed-chip__root seed-chip__root--variant_outlineStrong seed-chip__root--size_medium seed-chip__root--size_medium-layout_withText" data-{group}="{k}"{" data-checked" if i == 0 else ""}>'
                       f'<span class="seed-chip__label">{E(n)}</span></button>' for i, (k, n) in enumerate(opts))
    def checker(sel_sido):
        opts = ''.join(f'<option value="{E(s)}"{" selected" if s == sel_sido else ""}>{E(s)}</option>' for s in sidos)
        return ('<section class="sec" id="ask"><h2>우리 집 동파 체크</h2><p class="sub">지역과 집 형태를 고르면 오늘 할 일을 알려 드려요.</p>'
                f'<h3>지역</h3><div class="row"><select id="sd" aria-label="시도">{opts}</select><select id="sg" aria-label="시군구"></select></div>'
                f'<h3>집 형태</h3><div class="row">{chips("h", HOUSES)}</div>'
                f'<h3>집을 비우나요?</h3><div class="row">{chips("a", AWAY)}</div></section>'
                '<section class="sec" id="res" hidden></section>')
    STEPS_TABLE = ('<table class="ing"><tr><th>단계</th><th>그날 최저기온</th><th>할 일</th></tr>'
                   + ''.join(f'<tr><td>{lvtag(i)}</td><td class="q">{t}</td><td>{E(L[2])}</td></tr>' for i, (L, t) in enumerate(zip(LEVELS, ['-5℃ 이상', '-5℃ 미만 ~ -10℃', '-10℃ 미만 ~ -15℃', '-15℃ 미만'])))
                   + f'</table><p class="sub" style="font-size:12.5px;margin-top:8px">단계 기준: <a href="{SRC_URL}" target="_blank" rel="nofollow noopener">서울시 수도계량기 동파예보제</a>. 지역마다 수도사업소 기준이 조금 다를 수 있어요.</p>')
    FROZEN = ('<section class="sec"><h2>벌써 얼었다면</h2><ol class="steps">'
              '<li>수도꼭지를 열어 둔 채로, 언 계량기나 배관을 미지근한 물수건으로 감싸 천천히 녹여요.</li>'
              '<li>뜨거운 물(50℃ 넘게)이나 불은 쓰지 마세요. 계량기가 깨져 교체해야 할 수 있어요.</li>'
              '<li>계량기 유리가 깨졌으면 수도사업소나 120(다산콜센터, 서울)에 신고해요. 다른 지역은 시·군청 상수도 부서로 연락해요.</li></ol>'
              f'<div class="row" style="margin-top:12px"><a class="{AB} ab-line" style="flex:1" href="{E(url_path("고치기", "수도-계량기-동파"))}">계량기 동파 해결</a>'
              f'<a class="{AB} ab-line" style="flex:1" href="{E(url_path("고치기", "수도-동파"))}">수도관 동파 해결</a></div>'
              f'<a class="{AB} ab-line w100" href="{E(url_path("고치기", "보일러-에러코드"))}">보일러가 얼어 에러가 떴다면</a></section>')
    bl = link('동파방지 열선') or link('배관 보온재 수도 동파')
    BAR = ('<div class="bar" id="barw"><div class="bs"><small>해마다 어는 배관이라면</small><b>동파방지 열선</b></div>'
           + (f'<a class="{AB} ab-main" href="{E(bl)}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기<span class="adt">광고</span></a>' if bl
              else f'<a class="{AB} ab-main" href="/">오늘 특가 보기</a>') + '</div>')
    JS = '''<script>(function(){var D=null,$=function(i){return document.getElementById(i)},H='corr',A='home';
var LV=[['관심','lv0'],['주의','lv1'],['경계','lv2'],['심각','lv3']];
function fill(){var s=$('sd').value,g=$('sg'),keep=g.value;g.innerHTML='';Object.keys(D.r).filter(function(n){return n.indexOf(s+' ')===0}).sort().forEach(function(n){var o=document.createElement('option');o.value=n;o.textContent=n.slice(s.length+1);g.appendChild(o)});if(keep&&D.r[keep])g.value=keep}
function d(x){return x===null||x===undefined?'–':x+'℃'}
function show(){var r=$('res'),n=$('sg').value,v=D&&D.r[n];if(!v){r.hidden=true;return}var lv=v[4],L=lv===null?null:LV[lv],t=[];
t.push('계량기함 안을 보온재나 마른 헌 옷으로 채우고, 뚜껑 틈을 비닐로 넓게 막아요.');
if(H==='corr')t.push('복도식 아파트는 계량기가 바깥 바람을 그대로 맞아요. 복도 쪽 계량기함 문 틈을 테이프로 한 번 더 막아요.');
if(H==='stair')t.push('계단식 아파트는 계량기함이 계단실에 있어요. 계단 창문이 열려 있으면 닫아 달라고 관리실에 말해요.');
if(H==='villa')t.push('마당·외벽 수도꼭지와 밖으로 드러난 배관은 보온재로 감고, 보일러 아래 배관과 바깥 응축수 배관도 감싸요.');
if(H==='office')t.push('계량기와 배관 관리는 건물 관리실이 맡는 경우가 많아요. 동파 대비를 했는지 한 번 물어봐요.');
if(lv>=1)t.push('보온해 둔 곳이 젖거나 빠지지 않았는지 다시 봐요. 젖은 보온재는 오히려 얼어요.');
if(lv>=3)t.push('잠깐 물을 안 쓸 때도 욕실 수도꼭지를 가늘게 틀어 두세요.');
else if(lv>=2&&A!=='home')t.push('집을 비우는 동안 안쪽 수도꼭지를 물이 가늘게 흐를 만큼 틀어 두세요.');
if(A!=='home')t.push('보일러는 끄지 말고 외출 모드로 두세요. 전원을 끄면 동파 방지 기능도 같이 꺼져요.');
if(A==='long')t.push('이틀 넘게 비우면 이웃이나 관리실에 연락처를 남겨 두세요. 물이 새면 빨리 알 수 있어요.');
r.innerHTML='<p class="sub" style="margin:0">'+n+' · '+D.base+'</p><h2 style="margin:4px 0 6px">'+(L?'동파 위험 <span class="lvt '+L[1]+'" style="font-size:17px">'+L[0]+'</span>':'예보를 받는 중이에요')+'</h2>'
+'<div class="tl">'+[0,1,2].map(function(i){return '<div><small>'+(i===0?'오늘':i===1?'내일':'모레')+(D.days[i]?' '+D.days[i]:'')+'</small><b>'+d(v[i])+'</b><span class="sub" style="font-size:12px">최저</span></div>'}).join('')+'</div>'
+(v[3]>0?'<p class="sub" style="margin-top:10px">내일은 영하 10℃ 아래가 <b style="color:#B42318">'+v[3]+'시간</b> 이어져요.</p>':'')
+'<h3>지금 할 것</h3><ol class="steps">'+t.map(function(x){return '<li>'+x+'</li>'}).join('')+'</ol>';r.hidden=false;
try{localStorage.setItem('fz',JSON.stringify({n:n,h:H,a:A}))}catch(e){}}
function chip(k,cb){document.querySelectorAll('[data-'+k+']').forEach(function(b){b.addEventListener('click',function(){document.querySelectorAll('[data-'+k+']').forEach(function(x){x.toggleAttribute('data-checked',x===b)});cb(b.dataset[k]);show()})})}
chip('h',function(v){H=v});chip('a',function(v){A=v});
$('sd').addEventListener('change',function(){fill();show()});$('sg').addEventListener('change',show);
fetch('/menu/freeze.json').then(function(r){return r.json()}).then(function(j){D=j;var s=null;try{s=JSON.parse(localStorage.getItem('fz')||'null')}catch(e){}
if(s&&D.r[s.n]&&s.n.indexOf($('sd').value+' ')===0){fill();$('sg').value=s.n;H=s.h||H;A=s.a||A;['h','a'].forEach(function(k){document.querySelectorAll('[data-'+k+']').forEach(function(x){x.toggleAttribute('data-checked',x.dataset[k]===(k==='h'?H:A))})})}else fill();show()})})()</script>'''

    def table(names, show_sido=False):
        rows = sorted(names, key=lambda n: (R[n][1] if R[n][1] is not None else 99))
        head = f'<tr><th>지역</th><th>오늘</th><th>내일</th><th>모레</th><th>위험</th></tr>'
        return ('<table class="ing">' + head + ''.join(
            f'<tr><td>{E((SIDO_SHORT.get(n.split(" ", 1)[0], "") + " " + n.split(" ", 1)[1]) if show_sido else n.split(" ", 1)[1])}</td><td class="q">{deg(R[n][0])}</td><td class="p">{deg(R[n][1])}</td><td class="q">{deg(R[n][2])}</td><td>{lvtag(R[n][4])}</td></tr>'
            for n in rows) + '</table>')
    def counts(names):
        c = [sum(1 for n in names if R[n][4] == i) for i in range(4)]
        return '<div class="cnt">' + ''.join(f'<div class="{LEVELS[i][1]}">{LEVELS[i][0]}<b>{c[i]}</b></div>' for i in range(4)) + '</div>'

    def body(h1, lead, sel_sido, main):
        return (f'<div class="mn"><section class="hero" style="padding-bottom:0"><h1>{E(h1)}</h1><p class="sub">{E(lead)}</p>'
                + (f'<p class="sub" style="font-size:13px;margin-top:4px">{E(base_txt)} · 매일 아침 새로 받아요</p>' if base_txt else '')
                + f'<p class="ad">{E(AD)}</p></section>' + (checker(sel_sido) if has else '') + main
                + f'<section class="sec"><h2>단계별로 할 일</h2>{STEPS_TABLE}</section>' + FROZEN + picks_html()
                + '<p class="lic">버튼·칩: <a href="/menu/SEED-LICENSE.txt">SEED Design (Apache License 2.0)</a> · 예보: 기상청 단기예보(공공데이터포털)</p>'
                + BAR + '</div>' + (JS if has else ''))

    faq = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': '몇 도부터 수도 동파를 조심해야 하나요?', 'acceptedAnswer': {'@type': 'Answer', 'text': '하루 최저기온이 영하 5도 아래로 내려가면 보온 상태를 다시 확인하고, 영하 10도 아래면 오래 집을 비울 때 안쪽 수도꼭지를 가늘게 틀어 두는 게 좋아요. 영하 15도 아래면 잠깐 물을 안 쓸 때도 틀어 두세요.'}},
        {'@type': 'Question', 'name': '수도 계량기가 얼었을 때 뜨거운 물을 부어도 되나요?', 'acceptedAnswer': {'@type': 'Answer', 'text': '안 돼요. 50도가 넘는 물은 계량기를 깨뜨릴 수 있어요. 미지근한 물수건으로 감싸 천천히 녹이고, 유리가 깨졌으면 수도사업소에 신고해요.'}},
        {'@type': 'Question', 'name': '집을 비울 때 보일러를 꺼도 되나요?', 'acceptedAnswer': {'@type': 'Answer', 'text': '한파 때는 끄지 말고 외출 모드로 두세요. 전원을 끄면 보일러의 동파 방지 기능도 함께 꺼져요.'}}]}]
    urls = []
    if has:
        allnames = list(R)
        cold = sorted(allnames, key=lambda n: min([x for x in R[n][:2] if x is not None] or [99]))[:10]
        cards = ''.join(
            f'<a class="dl" style="text-decoration:none;color:inherit" href="{E(url_path("고치기", "동파-위험", s))}"><div><b>{E(s)}</b>'
            f'<span class="sub" style="font-size:13px">가장 추운 곳 {E(min((n for n in allnames if n.startswith(s + " ")), key=lambda n: R[n][1] if R[n][1] is not None else 99).split(" ", 1)[1])} · 내일 {deg(min((R[n][1] for n in allnames if n.startswith(s + " ") and R[n][1] is not None), default=None))}</span></div>'
            f'{lvtag(max((R[n][4] for n in allnames if n.startswith(s + " ") and R[n][4] is not None), default=None))}</a>' for s in sidos if any(n.startswith(s + ' ') for n in allnames))
        main = (f'<section class="sec"><h2>전국 {len(allnames)}개 시·군·구 위험 단계</h2><p class="sub">오늘과 내일 최저기온 중 더 추운 날 기준이에요.</p>{counts(allnames)}'
                f'<h3>오늘·내일 가장 추운 곳</h3>{table(cold, True)}</section>'
                f'<section class="sec"><h2>시·도별로 보기</h2>{cards}</section>')
    else:
        main = '<section class="sec"><h2>예보를 받는 중이에요</h2><p class="sub">기상청 예보가 들어오면 지역별 위험 단계가 여기에 나와요. 아래 단계별 할 일은 지금도 볼 수 있어요.</p></section>'
    write(hub, page('동파 위험 체크 - 오늘 우리 동네 최저기온과 수도 동파 단계 | 내시간에',
                    '기상청 예보로 전국 시·군·구의 오늘·내일·모레 최저기온과 수도 동파 위험 단계(관심·주의·경계·심각)를 매일 보여 드려요. 복도식 아파트·빌라 등 집 형태별로 지금 할 일까지.',
                    hub, body('동파 위험 체크', '우리 동네 오늘 밤 수도가 얼지, 지금 무엇을 해 둬야 할지 알려 드려요.', '서울특별시', main),
                    [('홈', '/'), ('혼자 고치기', url_path('고치기')), ('동파 위험 체크', hub)], faq, extra_head=CSS + XCSS))
    urls.append(hub)
    if has:
        for s in sidos:
            names = [n for n in R if n.startswith(s + ' ')]
            if not names:
                continue
            p = url_path('고치기', '동파-위험', s)
            sh = SIDO_SHORT[s]
            worst = min(names, key=lambda n: R[n][1] if R[n][1] is not None else 99)
            main = (f'<section class="sec"><h2>{E(s)} {len(names)}개 시·군·구</h2><p class="sub">내일 아침이 추운 곳부터 보여 드려요. 오늘과 내일 중 더 추운 날 기준 단계예요.</p>{counts(names)}'
                    f'{table(names)}</section>'
                    f'<section class="sec"><h2>다른 지역</h2><div class="tags">' + ''.join(f'<a href="{E(url_path("고치기", "동파-위험", o))}">{E(SIDO_SHORT[o])}</a>' for o in sidos if o != s) + '</div></section>')
            write(p, page(f'{sh} 동파 위험 - {s} 시·군·구별 최저기온과 수도 동파 단계 | 내시간에',
                          f'{s} {len(names)}개 시·군·구의 오늘·내일·모레 최저기온과 수도 동파 위험 단계를 기상청 예보로 매일 보여 드려요. 가장 추운 곳은 {worst.split(" ", 1)[1]}.',
                          p, body(f'{sh} 동파 위험', f'{s} 시·군·구별로 수도가 얼 만큼 추운지, 지금 무엇을 해 둬야 할지 알려 드려요.', s, main),
                          [('홈', '/'), ('혼자 고치기', url_path('고치기')), ('동파 위험 체크', hub), (sh, p)], faq, extra_head=CSS + XCSS))
            urls.append(p)
    # 기존 동파 페이지에서 이 도구로 오는 길
    card = (f'<nav class="card" aria-label="동파 위험 체크"><h2>오늘 우리 동네도 얼까요?</h2><p class="muted">기상청 예보로 시·군·구별 동파 위험 단계와 지금 할 일을 알려 드려요.</p>'
            f'<a class="btn dark wide" href="{E(hub)}">동파 위험 체크</a></nav>')
    for rel in (url_path('고치기', '수도-동파'), url_path('고치기', '수도-계량기-동파'), url_path('정보', '수도-동파')):
        fp = os.path.join(H['OUT'], rel.strip('/'), 'index.html')
        if os.path.exists(fp):
            h = open(fp, encoding='utf-8').read()
            if '동파 위험 체크' not in h and '</section>' in h:
                i = h.index('</section>') + len('</section>')
                open(fp, 'w', encoding='utf-8').write(h[:i] + card + h[i:])
    print(f'동파 위험: 예보 {base or "없음"} · 지역 {len(R)}곳 · 쿠팡 링크 {sum(1 for k in KWS if link(k))}/{len(KWS)} · 페이지 {len(urls)}쪽')
    return urls
