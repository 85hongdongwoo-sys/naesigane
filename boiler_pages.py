"""보일러 에러코드 찾기 (/고치기/보일러-에러코드/)

코드 뜻은 제조사 공식 자료만 써요 (우리 말로 줄여 씀, 원문 복사 아님). 자료마다 기준 기종이 달라서 화면에 꼭 적어요.
- 경동나비엔: NCB311 콘덴싱 가스보일러 사용설명서 '자가진단 조치방법'
- 귀뚜라미: 거꾸로 콘덴싱 보일러 공식 자가진단매뉴얼 (krb.co.kr/self/351)
- 대성쎌틱: 공식 고객지원 '보일러 고장 진단' FAQ (가스보일러)
- 린나이: 공식 설명서를 이 환경에서 읽지 못해 코드 뜻은 싣지 않고 확인 방법만 안내
"""
import json, re

SRC = {
    'navien': ('NCB311 콘덴싱 가스보일러 사용설명서', 'https://static.navienhouse.com/data/navienhouse/bbsupload/20260930/eq54xQGvV.pdf'),
    'kiturami': ('거꾸로 콘덴싱 보일러 자가진단매뉴얼', 'https://krb.co.kr/self/351'),
    'celtic': ('대성쎌틱 보일러 고장 진단 FAQ', 'https://www.celtic.co.kr/mobile/?act=board&bbs_code=faq&cate_code=GD0000&good_cate1=GD00&good_cate2=GD0000'),
}
BRANDS = [  # (키, 이름, 주소 조각, 고객센터, 다른 이름들)
    ('navien', '경동나비엔', '경동나비엔', '1588-1144', '경동보일러 나비엔'),
    ('kiturami', '귀뚜라미', '귀뚜라미', '1588-9000', '귀뚜라미보일러'),
    ('celtic', '대성쎌틱', '대성쎌틱', '1588-8577', '대성셀틱 셀틱'),
    ('rinnai', '린나이', '린나이', '1544-3651', '린나이보일러'),
    ('lotte', '롯데', '롯데', '', '롯데보일러 롯데기공'),
]
# 위험도: stop = 바로 끄고 접수, check = 집에서 먼저 확인, call = 기사 점검 필요
# 분류(cat): gas, freeze, water, cond(응축수), None
RESTART = '전원을 한 번 껐다 켜 보고, 같은 코드가 다시 뜨면 고객센터에 접수해요.'
CALL = '집에서 고칠 수 있는 부분이 아니에요. 고객센터에 접수해요.'
GAS_STOP = ['가스 중간밸브를 잠그고 창문을 열어요.', '전기 스위치·콘센트를 만지지 말고 불을 켜지 마세요.', '밖으로 나가서 도시가스 회사나 고객센터에 연락해요.']
CODES = {
    'navien': [
        ('E03', '점화가 안 돼요', 'check', 'gas', ['보일러 아래 가스 중간밸브가 열려 있는지 봐요 (손잡이가 배관과 같은 방향이면 열림).', '가스레인지도 불이 안 붙으면 보일러가 아니라 가스 공급 문제예요. 도시가스 회사에 물어봐요.', 'LPG를 쓰면 가스통이 비지 않았는지 봐요.', '배기통이 빠지거나 막히지 않았는지, 응축수 호스가 꺾이지 않았는지 봐요.', RESTART]),
        ('E04', '불꽃이 없는데 불꽃 신호가 잡혀요', 'call', None, ['대부분 저절로 풀려요.', '계속 뜨면 고객센터에 접수해요.']),
        ('E05', '난방 온도센서 이상', 'call', None, [RESTART]),
        ('E07', '온수 온도센서 이상', 'call', None, [CALL]),
        ('E09', '팬(송풍기) 이상', 'call', None, [RESTART]),
        ('E11', '수위 이상', 'call', 'water', [RESTART]),
        ('E12', '타던 불꽃이 꺼졌어요', 'call', 'gas', [CALL]),
        ('E14', '가스 누설 경보', 'stop', 'gas', GAS_STOP),
        ('E15', '제어기(기판) 이상', 'call', None, [RESTART]),
        ('E16', '열교환기 과열', 'stop', None, ['보일러를 끄고 고객센터에 접수해요.']),
        ('E17', '설정 스위치가 기종과 안 맞아요', 'call', None, [CALL]),
        ('E18', '난방 환수 온도센서 이상', 'call', None, [RESTART]),
        ('E21', '냉수 온도센서 이상', 'call', None, [CALL]),
        ('E24', '난방 공급 배관 이상', 'stop', None, ['보일러를 끄고 고객센터에 접수해요.']),
        ('E25', '난방 순환 배관 이상', 'call', None, [CALL]),
        ('E26', '버너 이상', 'stop', None, ['보일러를 끄고 고객센터에 접수해요.']),
        ('E28', '배관에서 물이 새요', 'check', 'water', ['난방 배관과 분배기(방마다 나뉘는 밸브 묶음) 주변에 물이 새는지 봐요.', RESTART, '계속되면 시공 업체나 고객센터에 접수해요.']),
        ('E30', '배기 온도 이상', 'stop', 'gas', ['보일러를 끄고 고객센터에 접수해요.']),
        ('E46', '과열 감지 센서 이상', 'stop', None, ['보일러를 끄고 고객센터에 접수해요.']),
        ('E47', '배기 온도센서 이상', 'call', None, [RESTART]),
        ('E50', '얼었어요 (동결)', 'check', 'freeze', ['보일러 아래 배관과 바깥으로 나가는 응축수 배관을 미지근한 물수건으로 감싸 천천히 녹여요. 끓는 물은 쓰지 마세요.', '녹으면 전원을 다시 켜요.', '언 곳에서 물이 새면 고객센터에 접수해요.']),
        ('E51', '물이 안 들어와요 (급수 이상)', 'check', 'water', ['보일러 아래 냉수(직수) 밸브가 열려 있는지 봐요.', '수도꼭지에서 물이 잘 나오는지 봐요.', RESTART]),
        ('E94', '기억장치 이상', 'call', None, [RESTART]),
    ],
    'kiturami': [
        ('01', '불꽃 감지 이상 · 점화 직후 안전 차단', 'check', 'gas', ['실내 온도조절기로 보일러를 다시 켜 봐요. 바깥 조건 때문에 잠깐 뜨는 경우가 많아요.', '가스 중간밸브가 열려 있는지 봐요.', '계속 뜨면 대리점이나 고객센터에 접수해요.']),
        ('02', '불꽃 감지 이상 · 점화 직후 안전 차단', 'check', 'gas', ['01과 같아요. 다시 켜 보고 가스 밸브를 확인한 뒤, 계속되면 접수해요.']),
        ('03', '불꽃 감지 이상 · 점화 직후 안전 차단', 'check', 'gas', ['01과 같아요. 다시 켜 보고 가스 밸브를 확인한 뒤, 계속되면 접수해요.']),
        ('04', '물 온도센서 이상', 'call', None, ['보일러를 끄고 대리점이나 고객센터에 접수해요.']),
        ('05', '과열 센서 이상', 'call', None, ['다시 켜도 안 풀리면 대리점이나 고객센터에 접수해요.']),
        ('06', '송풍기 회전이 감지되지 않아요', 'call', None, [CALL]),
        ('07', '송풍기 회전이 너무 느리거나 빨라요', 'check', None, ['배기통이 센 바람을 그대로 맞는 자리인지, 배기통 꺾인 곳에 물이 고이지 않았는지 봐요.', '자주 뜨면 시공 업체에 배기통 위치 점검을 맡겨요.']),
        ('08', '온도조절기 선 이상', 'call', None, ['온도조절기 선이 10m보다 길거나 전기선·전화선과 붙어 있으면 생겨요.', '시공 업체에 배선 점검을 맡겨요.']),
        ('14', '온수 출구 센서 이상', 'call', None, ['보일러를 끄고 대리점이나 고객센터에 접수해요.']),
        ('34', '응축수가 잘 안 빠져요', 'call', 'cond', ['보일러를 끄고 대리점이나 고객센터에 접수해요.']),
        ('91', '물이 5분 넘게 부족해요', 'check', 'water', ['수도(급수)가 잘 나오는지 봐요.', '물이 나오는데도 계속 뜨면 접수해요.']),
        ('95', '보일러 물이 부족해요', 'check', 'water', ['보통 자동으로 물이 채워져요.', '안 채워지거나 계속 뜨면 대리점이나 고객센터에 접수해요.']),
        ('96', '과열 안전장치가 작동했어요', 'stop', None, ['순환펌프가 물을 식히는 중이에요. 저절로 안 풀리면 접수해요.']),
        ('97', '가스 누설 감지 (가스 기종)', 'stop', 'gas', GAS_STOP + ['비눗물을 발라 가스 연결부에 거품이 생기는지 봐요.']),
        ('98', '버너·배기 과열 또는 지진 감지 안전장치', 'stop', 'gas', ['보일러를 끄고 고객센터에 접수해요.']),
    ],
    'celtic': [
        ('A', '물보충 에러', 'check', 'water', ['보일러 아래에 물보충 밸브가 있으면: 밸브를 왼쪽으로 돌려 물넘침 호스로 물이 나오면 오른쪽으로 잠그고 다시 켜요.', '앞면에 압력계가 있으면: 밸브를 왼쪽으로 돌려 바늘이 1~2가 되면 잠그고 다시 켜요.', '밸브가 없으면 자동 물보충 모델이에요. 전원 플러그를 뽑았다 다시 꽂아요.']),
        ('AF', '물보충 에러', 'check', 'water', ['A와 같은 방법으로 물을 채워요.']),
        ('A2', '급기팬 작동 불량', 'call', None, [CALL]),
        ('A3', '펌프 정지 때 헛불방지기 이상', 'call', None, [CALL]),
        ('A4', '과열 (난방수가 너무 뜨거워 멈췄어요)', 'check', None, ['보일러 밑이나 싱크대 안 배관 분배기 밸브가 잠겨 있으면 열어요.', '보일러가 식은 뒤 난방 필터가 막히지 않았는지 봐요.', '이상이 없으면 고객센터에 접수해요.']),
        ('A5', '헛불방지기 단선 (물이 없거나 펌프가 안 돌아요)', 'check', 'water', ['압력계가 0이면 물을 보충하고 다시 켜요.', '반복되거나 압력계가 없는 모델이면 접수해요.']),
        ('A6', '점화 불량 (세 번 점화해도 불이 안 붙어요)', 'check', 'gas', ['보일러실 가스 중간밸브가 잠겨 있으면 열어요.', '다른 가스기기도 안 되면 도시가스 회사에 물어봐요.', '보일러만 안 되면 고객센터에 접수해요.']),
        ('A7', '거버너 릴레이 작동 불량', 'call', None, ['기판 교체가 필요해요. 고객센터에 접수해요.']),
        ('A8', '불꽃이 없는데 불꽃 신호가 잡혀요', 'call', None, [CALL]),
        ('A9', '동파 예방 동작 중', 'check', 'freeze', ['난방수가 차가워져서 데우는 중이에요. 물이 데워지면 저절로 풀려요.', '다시 켜도 남아 있으면 접수해요.']),
        ('AA', '센서 과열 (난방수가 잘 안 돌아요)', 'check', None, ['물이 식으면 저절로 풀려요.', '반복되면 배관 분배기 밸브를 열고, 식은 뒤 난방 필터를 청소해요.', '그래도 안 되면 접수해요.']),
        ('Ab', '난방 온도센서 이상', 'call', None, [CALL]),
        ('Ac', '온수 온도센서 이상', 'call', None, [CALL]),
        ('Ad', '응축수가 안 빠져요 (응축수 센서)', 'check', 'cond', ['응축수 호스가 꺾이거나 막히지 않았는지 봐요.', '이상이 없으면 고객센터에 접수해요.']),
        ('AE', '배기 역압 또는 가스경보기 작동', 'check', 'gas', ['바깥 배기구에 고드름이나 이물질이 있으면 치워요.', '배기통이 찌그러졌으면 교체가 필요해요.', '이상이 없으면 고객센터에 접수해요.']),
        ('E1', '배기 온도센서 이상', 'call', None, [CALL]),
        ('16', '펌프가 멈췄어요', 'call', None, [CALL]),
    ],
}
ALIAS = {'celtic': {'13': 'Ad', '10': 'AA', '7': 'A7', '3': 'A3'}}
SEV = {'stop': ('바로 끄고 접수', 'sv-stop'), 'check': ('집에서 먼저 확인', 'sv-check'), 'call': ('기사 점검 필요', 'sv-call')}
PICKS = {  # 분류별로 같이 보여줄 물건 (사이트의 쿠팡 파트너스 링크가 있는 검색어만 버튼이 나와요)
    'gas': [('일산화탄소 경보기', '배기가 새면 냄새 없이 쌓여요. 보일러실 가까이에 달아 두면 소리로 알려 줘요.')],
    'freeze': [('보일러 응축수 배관 보온재', '바깥으로 나가는 응축수 배관이 얼지 않게 감싸요.'), ('배관 보온재 수도 동파', '보일러 아래 드러난 배관에 끼워 감아요.'), ('동파방지 열선', '매년 어는 배관이라면 전기로 데워 줘요.')],
    'cond': [('보일러 응축수 배관 보온재', '겨울엔 응축수 배관이 얼어 물이 안 빠지는 경우가 많아요.')],
    'water': [('보일러 물보충 호스', '수동으로 물을 채우는 기종이면 하나 있으면 편해요.')],
    None: [('일산화탄소 경보기', '보일러를 쓰는 집이라면 하나는 꼭 두세요.'), ('보일러 온도조절기 건전지', '무선 조절기를 쓰면 겨울 전에 갈아 두세요.')],
}
XCSS = '<style>.mn .sv-stop{color:#B42318!important;background:#FEF3F2!important}.mn .sv-check{color:#067647!important;background:#ECFDF3!important}.mn .sv-call{color:#555!important;background:#F5F5F5!important}.mn .ing td a{color:#111;text-decoration:none}</style>'
KWS = sorted({k for v in PICKS.values() for k, _ in v})


def norm(c):
    return re.sub(r'[^0-9a-z]', '', c.lower())


def build_boiler(H):
    from menu_pages import CSS, AB, ABS, BADGE, SEG
    E, url_path, page, write, cp_href, cp_search = H['E'], H['url_path'], H['page'], H['write'], H['cp_href'], H['cp_search']
    def link(kw):
        u = cp_href(kw)
        return u if u.startswith('https://link.coupang.com/') else None
    def badge(t, tone='sv-call'):
        return f'<span class="seed-badge__root seed-badge__root--size_medium seed-badge__root--tone_neutral-variant_weak {tone}"><span class="seed-badge__label">{t}</span></span>'
    def picks_html(cat):
        rows = [(k, d, link(k)) for k, d in PICKS.get(cat) or PICKS[None]]
        rows = [r for r in rows if r[2]]
        if not rows:
            return ''
        return ('<h3>같이 챙기면 좋은 물건</h3>' + ''.join(
            f'<div class="dl"><div><b>{E(k)}</b><span class="sub" style="font-size:13px">{E(d)}</span></div>'
            f'<a class="{ABS}" href="{E(l)}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기<span class="adt">광고</span></a></div>' for k, d, l in rows))

    def result_html(bk, c):
        code, title, sev, cat, steps = c
        bn = next(b for b in BRANDS if b[0] == bk)
        s_lab, s_tone = SEV[sev]
        src_t, src_u = SRC[bk]
        return (f'<div class="dh"><div><p class="sub" style="margin:0">{E(bn[1])} 에러 {E(code)}</p><h2 style="margin:2px 0 6px">{E(title)}</h2>{badge(s_lab, s_tone)}</div></div>'
                + ('<p class="ad" style="background:#FFF1F1;color:#A61B1B"><b>가스 냄새가 나면</b> 아무것도 켜거나 끄지 말고 가스 밸브를 잠근 뒤 밖으로 나가 신고하세요.</p>' if cat == 'gas' else '')
                + '<h3>지금 할 것</h3><ol class="steps">' + ''.join(f'<li>{E(s)}</li>' for s in steps) + '</ol>'
                + f'<h3>고객센터</h3><p class="sub">{E(bn[1])} <a href="tel:{bn[3]}"><b>{bn[3]}</b></a> · 무상 수리 기간이면 제조사로 먼저 연락하세요.</p>'
                + picks_html(cat)
                + f'<p class="sub" style="font-size:12.5px;margin-top:12px">기준: <a href="{E(src_u)}" target="_blank" rel="nofollow noopener">{E(src_t)}</a>. 같은 숫자라도 기종마다 뜻이 다를 수 있어요. 보일러 옆면 스티커의 모델명으로 설명서를 꼭 한 번 확인하세요.</p>')

    AD = '이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 수수료는 구매 가격에 더해지지 않아요.'
    hub = url_path('고치기', '보일러-에러코드')
    data = {bk: {norm(c[0]): result_html(bk, c) for c in CODES[bk]} for bk in CODES}
    for bk, al in ALIAS.items():
        for a, t in al.items():
            data[bk][norm(a)] = data[bk][norm(t)]
    def nocode_html(nm, tel, ex):
        return (f'<h2 style="margin:0 0 6px">{E(nm)}는 설명서로 확인해 주세요</h2><p class="sub">{E(nm)} 보일러는 기종마다 코드 뜻이 달라요. 이 페이지는 제조사 공식 자료로 확인한 코드만 보여 드려서, {E(nm)} 코드 뜻은 싣지 않았어요. {E(ex)}</p>'
                '<ol class="steps"><li>보일러 옆면이나 앞면 아래 스티커에서 모델명을 확인해요.</li><li>제조사 공식 홈페이지 고객지원이나 제품 설명서에서 그 모델의 \'고장 표시(자가진단)\' 표를 봐요.</li>'
                '<li>가스 밸브·전원·응축수 호스·물 보충처럼 집에서 볼 수 있는 것부터 확인해요.</li></ol>'
                + (f'<h3>고객센터</h3><p class="sub">{E(nm)} <a href="tel:{tel}"><b>{tel}</b></a></p>' if tel else '<h3>고객센터</h3><p class="sub">보일러 스티커나 설명서에 적힌 고객센터·시공 대리점으로 연락하세요.</p>') + picks_html(None))
    NOCODE = {'rinnai': nocode_html('린나이', '1544-3651', '린나이는 가스보일러 외에 온수기·가스레인지도 만들어서, 보일러 모델명을 꼭 확인하고 찾아야 해요.'),
              'lotte': nocode_html('롯데', '', '롯데 보일러는 가스보일러와 기름보일러가 모두 있어서, 연료 종류에 따라 점검할 곳도 달라요.')}
    rinnai_html = NOCODE['rinnai']
    _o = __import__('os').path.join(H['OUT'], 'menu'); __import__('os').makedirs(_o, exist_ok=True)
    json.dump({'d': data, 'rinnai': rinnai_html, 'nc': NOCODE}, open(_o + '/boiler.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))

    def tab_list(bk):
        if bk in NOCODE:
            return NOCODE[bk]
        rows = ''.join(f'<tr><td class="q" style="font-weight:700;color:#111">{E(c[0])}</td><td><a href="#{E(norm(c[0]))}" data-code="{E(c[0])}">{E(c[1])}</a></td><td class="p">{badge(SEV[c[2]][0], SEV[c[2]][1])}</td></tr>' for c in CODES[bk])
        return f'<table class="ing">{rows}</table>'

    chips = ''.join(f'<button class="seed-chip__root seed-chip__root--variant_outlineStrong seed-chip__root--size_medium seed-chip__root--size_medium-layout_withText" data-b="{b[0]}"{" data-checked" if i == 0 else ""}><span class="seed-chip__label seed-chip__label--variant_outlineStrong seed-chip__label--size_medium">{b[1]}</span></button>' for i, b in enumerate(BRANDS))
    JS = '''<script>(function(){var B=((document.querySelector('[data-b][data-checked]')||{}).dataset||{}).b||'navien',D=null,$=function(i){return document.getElementById(i)};
function n(c){return String(c).toLowerCase().replace(/[^0-9a-z]/g,'')}
function find(){var c=n($('code').value),r=$('res');if(!D)return;if(D.nc&&D.nc[B]){r.innerHTML=D.nc[B];r.hidden=false;return}
if(!c){r.hidden=true;return}var t=D.d[B],h=t[c]||t['e'+c]||t[c.replace(/^0+/,'')]||t['0'+c];
r.innerHTML=h||'<p class="sub">이 코드는 아직 확인한 자료에 없어요. 보일러 옆면 스티커의 모델명으로 설명서를 확인하거나 고객센터에 문의해 주세요.</p>';r.hidden=false}
document.querySelectorAll('[data-b]').forEach(function(b){b.addEventListener('click',function(){document.querySelectorAll('[data-b]').forEach(function(x){x.toggleAttribute('data-checked',x===b)});B=b.dataset.b;
document.querySelectorAll('[data-list]').forEach(function(l){l.hidden=l.dataset.list!==B});find()})});
$('code').addEventListener('input',find);$('go').addEventListener('click',function(e){e.preventDefault();find();$('res').scrollIntoView({behavior:'smooth',block:'nearest'})});
document.addEventListener('click',function(e){var a=e.target.closest('a[data-code]');if(!a)return;e.preventDefault();$('code').value=a.dataset.code;find();window.scrollTo({top:$('ask').offsetTop-120,behavior:'smooth'})});
fetch('/menu/boiler.json').then(function(r){return r.json()}).then(function(j){D=j;find()})})()</script>'''

    def body_for(sel, h1, lead):
        lists = ''.join(f'<div data-list="{b[0]}"{"" if b[0] == sel else " hidden"}><h2>{E(b[1])} 에러코드 전체</h2>'
                        + (f'<p class="sub" style="font-size:13px">기준: {E(SRC[b[0]][0])}</p>' if b[0] in SRC else '') + tab_list(b[0]) + '</div>' for b in BRANDS)
        ch = chips.replace(' data-checked', '').replace(f'data-b="{sel}"', f'data-b="{sel}" data-checked')
        return (f'<div class="mn"><section class="hero" style="padding-bottom:0"><h1>{E(h1)}</h1><p class="sub">{E(lead)}</p><p class="ad">{E(AD)}</p></section>'
                '<div class="ad" style="background:#FFF1F1;color:#A61B1B;margin-top:12px"><b>가스 냄새가 나면</b> 보일러·전등 스위치를 만지지 말고, 가스 밸브를 잠근 뒤 창문을 열고 밖에서 도시가스 회사나 119에 연락하세요.</div>'
                f'<section class="sec" id="ask"><h3 style="margin-top:0">보일러 회사</h3><div class="row">{ch}</div>'
                '<h3>화면에 뜬 숫자·글자</h3><form id="f" style="display:flex;gap:8px"><input id="code" inputmode="text" autocomplete="off" placeholder="예: 03, E03, A6" '
                'style="flex:1;min-width:0;height:48px;padding:0 14px;border:1px solid #DDD;border-radius:8px;font:inherit;font-size:17px">'
                f'<button class="{AB} ab-main" id="go" style="min-width:96px">찾기</button></form></section>'
                '<section class="sec" id="res" hidden></section>'
                f'<section class="sec">{lists}</section>'
                '<section class="sec" id="fuel"><h2>가스·기름·전기 보일러, 에러 볼 때 다른 점</h2>'
                '<ul class="steps" style="list-style:none;padding-left:0"><li><b>가스보일러</b> · 점화 에러가 가장 흔해요. 가스 중간밸브, 가스레인지도 불이 붙는지(공급 문제), 바깥 배기구 막힘·고드름을 봐요. 가스 냄새가 나면 아무것도 켜지 말고 밸브를 잠근 뒤 밖에서 신고해요.</li>'
                '<li><b>기름보일러</b> · 기름통 잔량과 기름 배관 밸브가 열렸는지 먼저 봐요. 기름이 떨어졌다 다시 채운 뒤에는 배관에 공기가 차서 점화가 안 되기도 해요. 버너·노즐·기름 필터 손질은 기름 냄새와 화재 위험이 있어 기사에게 맡겨요.</li>'
                '<li><b>전기보일러</b> · 불꽃 대신 히터로 데워서 점화 에러는 없지만, 분전반 전용 차단기가 내려가거나 누전 차단기가 작동하는 경우가 많아요. 차단기가 바로 다시 내려가면 올리기를 반복하지 말고 전기 기사나 제조사에 점검을 맡겨요.</li></ul>'
                '<p class="sub" style="font-size:13px">같은 회사라도 연료와 기종(콘덴싱·일반, 연식)에 따라 코드 뜻이 달라요. 보일러 스티커의 모델명으로 설명서를 꼭 함께 확인하세요.</p></section>'
                f'<section class="sec"><h2>코드가 없을 때 먼저 볼 것</h2><ol class="steps"><li>전원 플러그를 뽑고 1분 뒤 다시 꽂아요.</li><li>가스 중간밸브가 열려 있는지 봐요.</li><li>한파 뒤라면 바깥 응축수 배관이 얼지 않았는지 봐요.</li><li>특정 방만 차가우면 분배기 그 방 밸브가 잠기지 않았는지 봐요.</li></ol>'
                f'<a class="{AB} ab-line w100" href="{E(url_path("고치기", "보일러-에러"))}">보일러 고장 혼자 해결하는 순서 보기</a></section>'
                '<p class="lic">버튼·칩: <a href="/menu/SEED-LICENSE.txt">SEED Design (Apache License 2.0)</a></p>'
                f'<div class="bar" id="barw"><div class="bs"><small>보일러 쓰는 집 필수</small><b>일산화탄소 경보기</b></div>'
                + (f'<a class="{AB} ab-main" href="{E(link("일산화탄소 경보기"))}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기<span class="adt">광고</span></a>' if link('일산화탄소 경보기') else f'<a class="{AB} ab-main" href="/">오늘 특가 보기</a>')
                + '</div></div>' + JS)

    urls = []
    faq = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': f'{b[1]} 보일러 에러 {c[0]}는 무슨 뜻인가요?', 'acceptedAnswer': {'@type': 'Answer', 'text': f'{c[1]}. ' + ' '.join(c[4])}}
        for b in BRANDS if b[0] in CODES for c in CODES[b[0]][:3]]}]
    write(hub, page('보일러 에러코드 찾기 - 경동나비엔·귀뚜라미·대성쎌틱 숫자 뜻과 지금 할 것 | 내시간에',
                    '보일러 화면에 뜬 숫자를 넣으면 제조사 설명서 기준 뜻과 집에서 먼저 확인할 것, 고객센터 번호를 바로 보여 드려요. 경동나비엔 E03·E50, 귀뚜라미 01·95, 대성쎌틱 A6·AF 등.',
                    hub, body_for('navien', '보일러 에러코드 찾기', '회사를 고르고 화면에 뜬 숫자를 넣으면, 제조사 설명서 기준 뜻과 지금 집에서 할 것을 바로 알려 드려요.'),
                    [('홈', '/'), ('혼자 고치기', url_path('고치기')), ('보일러 에러코드', hub)], faq, extra_head=CSS + XCSS))
    urls.append(hub)
    for b in BRANDS:
        if not b[3]:   # 코드 자료가 없는 회사는 따로 얇은 페이지를 만들지 않고 찾기 칸 안에서만 안내
            continue
        p = url_path('고치기', '보일러-에러코드', b[2])
        top = ', '.join(c[0] for c in CODES.get(b[0], [])[:6])
        desc = (f'{b[1]} 보일러 에러코드 {top} 뜻과 집에서 먼저 확인할 것, 고객센터 {b[3]}. 제조사 설명서 기준으로 정리했어요.' if b[0] in CODES
                else f'{b[1]} 보일러 에러코드는 기종마다 달라요. 설명서로 확인하는 방법과 고객센터 {b[3]}, 집에서 먼저 볼 것을 정리했어요.')
        write(p, page(f'{b[1]} 보일러 에러코드 - 숫자 뜻과 지금 할 것, 고객센터 {b[3]} | 내시간에', desc, p,
                      body_for(b[0], f'{b[1]} 보일러 에러코드', f'{b[1]} 보일러 화면에 뜬 숫자를 넣으면 뜻과 지금 할 것을 알려 드려요.'),
                      [('홈', '/'), ('혼자 고치기', url_path('고치기')), ('보일러 에러코드', hub), (b[1], p)], extra_head=CSS + XCSS))
        urls.append(p)
    # 기존 보일러 페이지에서 이 도구로 오는 길 (본문 첫 칸 바로 아래)
    import os
    card = (f'<nav class="card" aria-label="보일러 에러코드 찾기"><h2>화면에 숫자가 떴나요?</h2><p class="muted">회사와 숫자를 넣으면 뜻과 지금 할 것을 바로 알려 드려요.</p>'
            f'<a class="btn dark wide" href="{E(hub)}">보일러 에러코드 찾기</a></nav>')
    for rel in (url_path('고치기', '보일러-에러'), url_path('정보', '보일러-에러-숫자')):
        fp = os.path.join(H['OUT'], rel.strip('/'), 'index.html')
        if os.path.exists(fp):
            h = open(fp, encoding='utf-8').read()
            if '보일러 에러코드 찾기' not in h and '</section>' in h:
                i = h.index('</section>') + len('</section>')
                open(fp, 'w', encoding='utf-8').write(h[:i] + card + h[i:])
    print(f'보일러 에러코드: 코드 {sum(len(v) for v in CODES.values())}개 · 쿠팡 링크 {sum(1 for k in KWS if link(k))}/{len(KWS)} · 페이지 {len(urls)}쪽')
    return urls
