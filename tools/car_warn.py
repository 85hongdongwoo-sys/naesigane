"""자동차 경고등 시안 /preview/car-warn/ — 경고등마다: 색(위험도), 뜻, 바로 할 일, 혼자 확인할 것, 정비소 가야 할 때, 대략 비용, 영상.
경고등 모양은 실제 계기판 기호를 단순하게 그린 그림(SVG)이고, 맨 위는 실물 계기판 사진."""
import os, html, json

E = lambda s: html.escape(str(s), quote=True)

def ico(kind, col):
    c = {'r': '#ff5c6c', 'y': '#ffc23d'}[col]
    p = {
     'engine': f'<path d="M14 22h6v-4h10v4h4l4 4v-6h4v16h-4v-6l-4 4H20l-6-6z" fill="none" stroke="{c}" stroke-width="2.6" stroke-linejoin="round"/>',
     'tpms': f'<path d="M14 16c-4 6-4 14 0 20M42 16c4 6 4 14 0 20M16 36h24" fill="none" stroke="{c}" stroke-width="2.6" stroke-linecap="round"/><path d="M16 16c2-3 5-4 12-4s10 1 12 4" fill="none" stroke="{c}" stroke-width="2.6"/><path d="M28 18v9" stroke="{c}" stroke-width="3" stroke-linecap="round"/><circle cx="28" cy="31.5" r="1.8" fill="{c}"/>',
     'coolant': f'<path d="M28 10v18M28 14h6M28 19h6M28 24h6" stroke="{c}" stroke-width="2.6" stroke-linecap="round"/><circle cx="28" cy="31" r="4" fill="{c}"/><path d="M12 40c3-2 5-2 8 0s5 2 8 0 5-2 8 0 5 2 8 0" fill="none" stroke="{c}" stroke-width="2.4"/>',
     'battery': f'<rect x="12" y="18" width="32" height="20" rx="2" fill="none" stroke="{c}" stroke-width="2.6"/><path d="M17 18v-4h6v4M33 18v-4h6v4M17 28h6M33 28h6M36 25v6" stroke="{c}" stroke-width="2.6"/>',
     'airbag': f'<circle cx="22" cy="13" r="3.2" fill="{c}"/><path d="M21 18l-2 12h9l5 9M19 30l-5 9" fill="none" stroke="{c}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="37" cy="24" r="7" fill="{c}"/>',
     'brake': f'<circle cx="28" cy="27" r="10" fill="none" stroke="{c}" stroke-width="2.6"/><path d="M14 17c-4 6-4 14 0 20M42 17c4 6 4 14 0 20" fill="none" stroke="{c}" stroke-width="2.6" stroke-linecap="round"/><path d="M28 21v7" stroke="{c}" stroke-width="3" stroke-linecap="round"/><circle cx="28" cy="32" r="1.8" fill="{c}"/>',
     'oil': f'<path d="M12 24h8l4-4h12l8 4 6-3-8 12H18l-6-5z" fill="none" stroke="{c}" stroke-width="2.6" stroke-linejoin="round"/><path d="M48 30c0 3-2 4-2 4s-2-1-2-4 2-5 2-5 2 2 2 5z" fill="{c}"/>',
    }[kind]
    return f'<svg viewBox="0 0 56 52" width="56" height="52" aria-hidden="true">{p}</svg>'

L = [
 ('engine', '엔진 경고등', 'y', '엔진·배기 쪽 센서가 이상을 감지했어요.',
  ['깜빡이면 엔진 실화(불꽃이 제대로 안 튐)일 수 있어요. 속도를 줄이고 가까운 정비소로 가세요.', '계속 켜져만 있으면 바로 위험하진 않지만, 며칠 안에 점검받으세요.'],
  ['주유구 캡이 덜 닫혔는지 확인하고 딸깍 소리가 날 때까지 닫아요. 며칠 타면 꺼지기도 해요.', '차량용 진단기(OBD2 스캐너)를 꽂으면 P0300 같은 고장 코드를 직접 볼 수 있어요.', '최근 주유한 곳·연료 품질도 떠올려 보세요.'],
  ['깜빡일 때', '출력이 떨어지거나 차가 떨릴 때', '타는 냄새·연기가 날 때'],
  [('진단기로 코드 읽기', '1~3만원 정도'), ('점화플러그 교체', '5~15만원 정도'), ('산소센서 교체', '10~30만원 정도')],
  [['-mVWDZpTnHc', '엔진 경고등 들어왔다 꺼졌다! 당황하지 말고 보세요', 1690128, '박병일의 명장본색', '5:27'], ['KmWI-2RYAYs', '엔진 경고등 불 들어오는 이유, 정비소 가기 전 확인할 것', 148814, '차에 진심인 남자 차관리', '12:01'], ['K0RxD9n-nhg', '엔진 경고등, 정비소에 돈 내기 전 6가지 확인', 46087, '성휘의 꿀팁', '21:16']]),
 ('tpms', '타이어 공기압 경고등 (TPMS)', 'y', '타이어 하나 이상이 바람이 빠졌어요.',
  ['날이 추워지면 공기압이 내려가서 겨울 아침에 자주 켜져요 (기온이 10도 내려가면 약 1psi 내려가요).', '깜빡이다가 계속 켜지면 공기압이 아니라 센서 고장일 수 있어요.'],
  ['운전석 문 안쪽 스티커에 적힌 적정 공기압(psi)을 확인해요.', '주유소 공기주입기나 휴대용 공기주입기로 맞춰요. 타이어가 식었을 때 재야 정확해요.', '맞춘 뒤 몇 km 달리면 꺼지거나, 차에 따라 TPMS 리셋 버튼·메뉴로 꺼요.'],
  ['한 타이어만 계속 빠질 때 (펑크)', '타이어 옆면이 찢어졌을 때', '깜빡이는 센서 고장일 때'],
  [('공기 보충', '주유소 무료 ~ 몇천 원'), ('펑크 수리', '1~2만원 정도'), ('TPMS 센서 교체 (1개)', '5~15만원 정도')],
  [['WaRAtNNSJsk', '공기압 경고등 떴을 때, 이거 모르면 20만원 날아갑니다', 2251436, '꿈꾸는 정비사', '11:16'], ['V5Zwg99ETDE', '타이어 압력 경고등 주행 안 하고 바로 끄는 방법', 240698, '난쟁이리얼tv', '7:51'], ['wMkKD2A5Cmk', '공기압 경고등이 떴다면, TPMS 센서의 모든 것', 56038, '타이어 박프로', '19:19']]),
 ('coolant', '냉각수 온도 경고등', 'r', '엔진이 너무 뜨거워졌거나 냉각수가 부족해요.',
  ['빨간색이면 바로 안전한 곳에 세우고 시동을 끄세요. 계속 달리면 엔진이 크게 망가질 수 있어요.', '엔진이 뜨거울 때 냉각수 통(라디에이터) 뚜껑을 열면 뜨거운 물이 튀어요. 30분 이상 식힌 뒤 여세요.'],
  ['식은 뒤 보조 탱크의 MIN~MAX 눈금 사이에 냉각수가 있는지 봐요.', '차 밑에 초록·분홍색 물이 떨어져 있으면 새는 거예요.', '급할 땐 물을 넣고 정비소로 가요. 겨울엔 꼭 부동액을 섞어야 해요.'],
  ['넣어도 금방 줄어들 때 (누수)', '하얀 연기가 날 때', '온도 게이지가 계속 올라갈 때'],
  [('냉각수(부동액) 보충', '1~3만원 정도'), ('호스·라디에이터 누수 수리', '10~50만원 정도'), ('서모스탯 교체', '10~25만원 정도')],
  [['-g5nKt2QLa8', '냉각수 경고등 응급조치 방법', 50252, '타용', '4:17'], ['8epCbJHjuno', '냉각수 게이지 무시하다가 엔진이 망가지는 경우', 127073, '대장간 Motorcycle', '4:40'], ['ETJ0hVG4uDQ', '냉각수가 자꾸 없어질 때, 엔진 과열', 49527, '정비박스', '12:22']]),
 ('battery', '배터리(충전) 경고등', 'r', '배터리를 충전하는 장치(발전기)에 문제가 생겼어요.',
  ['시동이 걸린 채 켜지면 배터리가 충전되지 않고 줄어들고 있다는 뜻이에요. 남은 전기로만 달리는 셈이에요.', '언제 시동이 꺼질지 모르니, 히터·열선·음악을 끄고 가까운 정비소로 가세요.'],
  ['보닛을 열고 배터리 단자(+, -)가 헐겁거나 하얗게 부식됐는지 봐요.', '엔진 앞쪽 벨트가 끊어지거나 미끄러지는 소리(끽끽)가 나는지 들어 봐요.', '배터리만 방전된 거라면 점프 스타터로 시동을 걸 수 있어요.'],
  ['주행 중에 켜질 때', '계기판 불빛이 흐려질 때', '벨트 끊어지는 소리가 날 때'],
  [('배터리 교체', '10~25만원 정도'), ('구동 벨트 교체', '3~10만원 정도'), ('발전기(알터네이터) 교체', '20~50만원 정도')],
  [['qvMGhfPDZH0', '배터리 경고등, 그냥 두면 이렇게 됩니다', 430536, '픽플러스', '7:02'], ['vvZQHACZIdg', '배터리 경고등 들어오는 이유 4가지, 발전기 점검 방법', 123469, '호주정비사 Mechanic Stan', '7:11'], ['oUNRT7893Oo', '시동 후 배터리 경고등, 지체하면 큰 사고로', 39054, '내 차가 알고 싶다', '7:12']]),
 ('airbag', '에어백 경고등', 'r', '에어백 장치에 이상이 있어 사고 때 안 터질 수 있어요.',
  ['차는 달릴 수 있지만, 이 상태로는 사고 때 에어백이 작동하지 않을 수 있어요.', '아이를 앞좌석에 태우지 말고, 빨리 점검받으세요.'],
  ['운전석·조수석 의자 밑 노란 커넥터가 빠지거나 헐거운지 봐요 (의자를 끝까지 밀면 보여요). 배터리 단자를 뺀 뒤 만지세요.', '최근에 의자·핸들을 손봤다면 그때 커넥터가 빠졌을 수 있어요.'],
  ['커넥터가 멀쩡한데 계속 켜질 때', '사고 뒤에 켜졌을 때'],
  [('커넥터 점검·고장 코드 지우기', '1~5만원 정도'), ('클럭 스프링(핸들 안) 교체', '10~30만원 정도'), ('에어백 모듈 교체', '차종마다 크게 달라요')],
  [['NilX6ThOuow', '에어백 경고등 원인, 꼭 수리해야 하는 이유', 116679, '박병일의 명장본색', '2:48'], ['y_vy1l6ZuMc', '에어백 경고등 점등됐을 때 점검 요령', 99344, '차형 감동정비', '17:23'], ['x934c9Z6kLE', '초보운전 에어백 경고등 해결 방법', 52860, '소소한 유반장', '2:58']]),
 ('brake', '브레이크 경고등', 'r', '주차 브레이크가 걸려 있거나 브레이크액이 부족해요.',
  ['주차 브레이크(사이드 브레이크)를 완전히 풀었는지 먼저 보세요. 가장 흔한 이유예요.', '풀었는데도 켜져 있으면 브레이크액이 부족한 거라 제동이 약해질 수 있어요. 운행을 멈추고 점검받으세요.'],
  ['보닛 안 브레이크액 통의 MIN~MAX 눈금을 봐요.', '브레이크 페달이 평소보다 깊게 들어가는지 확인해요.', '바퀴 안쪽에 기름이 묻어 있으면 새는 거예요.'],
  ['주차 브레이크를 풀어도 켜져 있을 때', '페달이 푹 들어갈 때', '끽 소리·쇠 긁는 소리가 날 때'],
  [('브레이크액 교환', '3~7만원 정도'), ('브레이크 패드 교체 (앞바퀴 한 쌍)', '5~15만원 정도'), ('브레이크 호스·캘리퍼 수리', '10~40만원 정도')],
  [['GfJ1ECzqkX4', '주행 중 브레이크 경고등, 무시하면 큰일 납니다', 83114, '하나TV 하나손해보험', '3:53'], ['bxS0YyGI9ko', '브레이크 경고등이 계기판에 떴을 때 대처 방법', 65327, 'Future bongcar 미래봉', '5:36'], ['yPXjY9bkMm4', '브레이크 자가 점검하는 방법 3가지', 135852, '꿀팁박스', '1:34']]),
 ('oil', '엔진오일(유압) 경고등', 'r', '엔진 안 오일 압력이 낮아요. 오일이 부족하거나 돌지 않고 있어요.',
  ['주전자 모양 빨간 불은 가장 급한 경고 중 하나예요. 바로 세우고 시동을 끄세요. 그대로 달리면 엔진이 망가질 수 있어요.'],
  ['평평한 곳에서 시동을 끄고 5분 뒤, 오일 게이지(노란 고리 막대)를 뽑아 닦고 다시 꽂아 눈금을 봐요.', '부족하면 차에 맞는 규격의 엔진오일을 조금씩 채워요.', '바닥에 검은 기름 자국이 있으면 새는 거예요.'],
  ['채워도 불이 안 꺼질 때', '엔진에서 쇠 부딪치는 소리가 날 때', '오일이 자주 줄어들 때'],
  [('엔진오일·필터 교환', '5~12만원 정도'), ('오일 누유 수리 (가스켓 등)', '10~50만원 정도'), ('오일 압력 센서 교체', '3~10만원 정도')],
  [['lyg_SETzEAo', '엔진오일 경고등은 오일이 얼마나 남았을 때 뜰까? 직접 실험', 122433, '픽플러스', '8:11'], ['GF9QQWwlSJY', '엔진오일 경고등이 떴을 때 어떻게 해야 하나요?', 51073, 'Future bongcar 미래봉', '6:03'], ['2f3i5uRSfB4', '계기판에 엔진오일 경고등이 가끔 켜질 때 점검', 45983, '차형 감동정비', '14:24']]),
]
ALL_V = [['rDvYGkyLhYE', '경고등별 종류·의미를 다 모은 영상 (운전자 필수)', 979613, '박병일의 명장본색', '8:01']]

CSS = ('.cw{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}.cw a{display:flex;flex-direction:column;align-items:center;gap:4px;padding:12px 8px;border:1px solid #33333f;border-radius:14px;background:#1c1c26;color:#f6f6fa;text-decoration:none;text-align:center;font-size:14px}'
       '.cw a small{color:#bdbdcf;font-size:12px}.lv{display:inline-block;font-size:12px;padding:2px 8px;border-radius:6px;margin-left:6px;vertical-align:middle}.lv.r{background:#4a1f28;color:#ffb3bc}.lv.y{background:#4a3a14;color:#ffd77a}'
       '.wl{display:flex;gap:12px;align-items:center;margin-bottom:6px}.wl svg{flex:none;background:#111116;border-radius:12px;padding:4px}'
       '.ck li{margin:0 0 8px;line-height:1.6}.cost{width:100%;border-collapse:collapse;font-size:14.5px}.cost td{padding:8px 10px;border-bottom:1px solid #33333f}.cost td:last-child{text-align:right;white-space:nowrap;color:#e6e6f0}'
       '.bfig{margin:0 0 14px;border-radius:16px;overflow:hidden;position:relative}.bfig img{width:100%;height:280px;object-fit:cover;display:block}.bfig figcaption{position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.55);color:#e6e6f0;padding:2px 8px;border-radius:6px}.bfig a{color:#e6e6f0}'
       '.clr{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px}.clr div{padding:12px;border-radius:12px;background:#1c1c26;border:1px solid #33333f;font-size:14px;line-height:1.6}.clr b{font-weight:500}')


SLUG = {'engine': '엔진-경고등', 'tpms': '타이어-공기압-경고등', 'coolant': '냉각수-경고등', 'battery': '배터리-경고등', 'airbag': '에어백-경고등', 'brake': '브레이크-경고등', 'oil': '엔진오일-경고등'}
HUB = '/고치기/자동차-경고등/'


def _sec(pdk, row, ph_extra):
    k, n, c, mean, now, self_, shop, cost, vids = row
    lvl = {'r': ('빨강 · 바로 세우기', 'r'), 'y': ('노랑 · 곧 점검', 'y')}
    extra = ph_extra.get(k)
    return (f'<section class="rs" id="w-{k}"><h2>{E(n)} 켜졌을 때</h2><div class="wl">{ico(k, c)}<p><b>{E(mean)}</b><span class="lv {lvl[c][1]}">{lvl[c][0]}</span></p></div>'
            + (f'<figure class="bfig"><img src="{E(extra["i"])}" alt="{E(n)} 실제 모습" loading="lazy" referrerpolicy="no-referrer" style="height:200px"><figcaption><a href="{E(extra["u"])}" target="_blank" rel="noopener">사진 {E(extra["cr"])}</a></figcaption></figure>' if extra else '')
            + '<h3>바로 할 일</h3><ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in now) + '</ul>'
            + '<h3>혼자 확인할 것</h3><ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in self_) + '</ul>'
            + '<h3>이럴 땐 정비소로</h3><ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in shop) + '</ul>'
            + '<h3>대략 드는 비용</h3><table class="cost"><tbody>' + ''.join(f'<tr><td>{E(a)}</td><td>{E(b)}</td></tr>' for a, b in cost) + '</tbody></table><p class="s" style="font-size:12.5px">차종·정비소마다 달라요. 견적을 두 곳 이상 받아 보세요.</p>'
            + f'<h3>▶ {E(n.split(" (")[0])} 영상</h3>' + pdk.video_cards(vids, n.split(' ')[0]) + '</section>')


def _page(ROOT, pdk, write, path, title, desc, h1, lead, inner, faq, side, rt, head, used, hero):
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}, ensure_ascii=False)
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read().replace('</style>', pdk.RECO_CSS + CSS + pdk.VIDEO_CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    fig = (f'<figure class="bfig"><img src="{E(hero["i"])}" alt="경고등이 켜진 자동차 계기판" referrerpolicy="no-referrer"><figcaption><a href="{E(hero["u"])}" target="_blank" rel="noopener">사진 {E(hero["cr"])}</a></figcaption></figure>' if hero else '')
    crumb = '<nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <a href="/고치기/">혼자 고치기</a> › ' + (f'<a href="{HUB}">자동차 경고등</a> › ' if path != HUB else '') + f'<span>{E(h1.split("<br>")[0])}</span></nav>'
    body = (f'<main class="in">{crumb}{fig}<section class="bh"><h1>{h1}</h1><p>{E(lead)}</p></section>{inner}'
            + f'<section class="rs faq" id="f"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
            + (pdk.credits_html(used) if used else '') + '<p class="disc">일반적인 안내예요. 차종마다 경고등 모양과 대처가 다를 수 있으니 차량 설명서를 함께 확인하세요. 영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요.</p></main>')
    out = tpl[:ms] + body + tpl[me:]
    for kk, v in {'{{TITLE}}': E(title + ' | 내시간에'), '{{DESC}}': E(desc), '{{HEAD}}': head, '{{HOME}}': '/', '<!--LD-->': f'<script type="application/ld+json">{ld}</script>'}.items():
        out = out.replace(kk, v)
    out = out.replace('</body>', pdk.VIDEO_JS + '</body>', 1)
    write(path, pdk.unify(out, '/고치기/', side, rt))


def build_live(ROOT, write, base='', ga=''):
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    ph = pdk.photo(ROOT, 'c:계기판')
    px = {'engine': pdk.photo(ROOT, 'c:엔진경고등'), 'brake': pdk.photo(ROOT, 'c:브레이크경고등')}
    def head(path):
        au = base + path
        return (f'<link rel="canonical" href="{E(au)}"><meta property="og:type" content="article"><meta property="og:site_name" content="내시간에"><meta property="og:url" content="{E(au)}">'
                '<meta name="naver-site-verification" content="97956313d2e74474464ffa2d5116351dfbe48f90"><meta name="hl-index" content="1">'
                + (f'<script async src="https://www.googletagmanager.com/gtag/js?id={ga}"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{ga}");</script>' if ga else ''))
    lp = lambda k: HUB + SLUG[k] + '/'
    side = [('경고등', [(lp(k), n.split(' (')[0], '') for k, n, *_ in L]), ('함께 보기', [('/고치기/차-배터리-방전/', '차 배터리 방전', ''), ('/고치기/와이퍼-교체/', '와이퍼 교체', '')])]
    rt = '<div class="bx"><h3>지금 세워야 할 불</h3><dl class="kv"><dt>빨간색</dt><dd>바로 세우기</dd><dt>노란색</dt><dd>곧 점검</dd><dt>깜빡임</dt><dd>더 급해요</dd></dl></div>'
    grid = lambda cur=None: ''.join(f'<a href="{lp(k)}">{ico(k, c)}<span>{E(n.split(" (")[0])}</span><small>{"바로 세우기" if c == "r" else "곧 점검"}</small></a>' for k, n, c, *_ in L if k != cur)
    color = ('<section class="rs" id="color"><h2>경고등 색깔부터 보세요</h2><div class="clr"><div><b style="color:#ff5c6c">빨간색</b><br>위험해요. 안전한 곳에 바로 세우고 확인하세요.</div><div><b style="color:#ffc23d">노란색·주황색</b><br>이상이 생겼어요. 며칠 안에 점검받으세요.</div><div><b style="color:#5fd4c4">초록·파란색</b><br>기능이 켜져 있다는 표시예요 (전조등, 크루즈 등).</div></div></section>')
    urls = []
    for row in L:
        k, n, c = row[0], row[1], row[2]
        nm = n.split(' (')[0]
        path = lp(k)
        cost = row[7]
        faq = [(f'{nm} 켜졌는데 계속 달려도 돼요?', ('빨간색 경고등이라 계속 달리면 안 돼요. ' if c == 'r' else '노란색 경고등이라 당장 위험하진 않지만 며칠 안에 점검받으세요. ') + row[4][0]),
               (f'{nm} 혼자 확인할 수 있는 건 뭐예요?', ' '.join(row[5][:2])),
               (f'{nm} 고치는 비용은 얼마예요?', ', '.join(f'{a}은(는) {b}' for a, b in cost) + '예요. 차종·정비소마다 달라요.'),
               (f'{nm} 언제 정비소에 가야 해요?', ', '.join(row[6]) + '에는 정비소로 가세요.')]
        import importlib.util as _iu
        _sp = _iu.spec_from_file_location('cwm', os.path.join(ROOT, 'tools', 'car_warn_more.py')); _cwm = _iu.module_from_spec(_sp); _sp.loader.exec_module(_cwm)
        more_html, more_faq = _cwm.html(k, E, nm)
        faq = faq + more_faq
        inner = _sec(pdk, row, px) + more_html + f'<section class="rs" id="other"><h2>다른 경고등</h2><div class="cw">{grid(k)}</div></section>' + color
        used = [(a, b) for a, b in (('계기판', ph), (nm, px.get(k))) if b]
        _page(ROOT, pdk, write, path, f'{nm} 켜졌을 때 · 원인·바로 할 일·비용',
              f'{nm}이(가) 켜졌을 때 뜻({row[3]}), 바로 할 일, 혼자 확인할 것, 정비소 가야 할 때, 대략 비용과 영상까지.',
              f'{E(nm)} 켜졌을 때<br>원인·바로 할 일·비용', row[3] + ' ' + row[4][0], inner, faq, side, rt, head(path), used, ph)
        urls.append(path)
    hub_inner = (color + f'<section class="rs" id="list"><h2>어떤 경고등이 켜졌나요?</h2><p class="s">모양을 누르면 그 경고등 설명으로 가요.</p><div class="cw">{grid()}</div></section>'
                 + '<section class="rs" id="v"><h2>▶ 경고등 전체 한눈에 보기 영상</h2>' + pdk.video_cards(ALL_V, '경고등') + '</section>')
    hfaq = [('계기판 경고등 색깔은 무슨 뜻이에요?', '빨간색은 바로 멈춰야 하는 위험, 노란색(주황색)은 곧 점검이 필요하다는 뜻, 초록·파란색은 기능이 켜져 있다는 표시예요.'),
            ('경고등이 켜졌다가 꺼졌어요. 괜찮은 거예요?', '일시적인 센서 반응일 수도 있지만, 같은 경고등이 자주 켜졌다 꺼진다면 고장의 시작일 수 있어요. 진단기로 고장 코드 기록을 확인해 보세요.'),
            ('경고등이 깜빡이는 건 더 위험해요?', '네, 엔진 경고등처럼 깜빡이는 경고는 계속 켜져 있는 것보다 급한 경우가 많아요. 속도를 줄이고 가까운 정비소로 가세요.'),
            ('빨간 주전자 모양 불은 뭐예요?', '엔진오일 압력 경고등이에요. 엔진오일이 부족하거나 돌지 않는다는 뜻이라 바로 세우고 시동을 꺼야 해요.')]
    _page(ROOT, pdk, write, HUB, '자동차 경고등 종류와 뜻 · 색깔별 위험도·켜졌을 때 할 일',
          '엔진·타이어 공기압(TPMS)·냉각수·배터리·에어백·브레이크·엔진오일 경고등 모양과 뜻, 색깔별 위험도, 켜졌을 때 바로 할 일과 비용.',
          '자동차 경고등 종류와 뜻<br>모양을 눌러 바로 확인하세요', '계기판에 낯선 불이 켜지면 당황스럽죠. 색깔로 위험도를 먼저 보고, 켜진 경고등 모양을 누르면 그 경고등의 원인·할 일·비용이 나와요.',
          hub_inner, hfaq, side, rt, head(HUB), [('계기판', ph)] if ph else [], ph)
    urls.insert(0, HUB)
    for k in SLUG:   # 예전 시안 주소는 새 주소로
        pass
    write('/preview/car-warn/', f'<!DOCTYPE html><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={HUB}">')
    return urls


def link_card():
    return (f'<section class="card" id="warn"><h2>자동차 경고등이 켜졌다면</h2><p class="sub">엔진·타이어 공기압·냉각수·배터리·에어백·브레이크·엔진오일 경고등의 뜻과 바로 할 일, 비용을 정리했어요.</p>'
            '<div style="display:flex;flex-wrap:wrap;gap:8px">' + ''.join(f'<a href="{HUB}{SLUG[k]}/" style="display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border:1px solid #33333f;border-radius:10px;background:#1c1c26;color:#f6f6fa;text-decoration:none;font-size:14px">'
            + ico(k, c).replace('width="56" height="52"', 'width="24" height="22"') + f'{E(n.split(" (")[0])}</a>' for k, n, c, *_ in L) + f'<a href="{HUB}" style="padding:6px 12px;font-size:14px;color:#8a93ff">전체 보기</a></div></section>')


def build(ROOT, write, path='/preview/car-warn/'):
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    ph = pdk.photo(ROOT, 'c:계기판')
    ph_e = pdk.photo(ROOT, 'c:엔진경고등'); ph_b = pdk.photo(ROOT, 'c:브레이크경고등')
    lvl = {'r': ('빨강 · 바로 세우기', 'r'), 'y': ('노랑 · 곧 점검', 'y')}
    grid = ''.join(f'<a href="#w-{k}">{ico(k, c)}<span>{E(n.split(" (")[0])}</span><small>{"바로 세우기" if c == "r" else "곧 점검"}</small></a>' for k, n, c, *_ in L)
    secs = ''
    for k, n, c, mean, now, self_, shop, cost, vids in L:
        extra = ph_e if k == 'engine' else (ph_b if k == 'brake' else None)
        secs += (f'<section class="rs" id="w-{k}"><h2>{E(n)} 켜졌을 때</h2><div class="wl">{ico(k, c)}<p><b>{E(mean)}</b><span class="lv {lvl[c][1]}">{lvl[c][0]}</span></p></div>'
                 + (f'<figure class="bfig"><img src="{E(extra["i"])}" alt="{E(n)} 실제 모습" loading="lazy" referrerpolicy="no-referrer" style="height:200px"><figcaption><a href="{E(extra["u"])}" target="_blank" rel="noopener">사진 {E(extra["cr"])}</a></figcaption></figure>' if extra else '')
                 + '<h3>바로 할 일</h3><ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in now) + '</ul>'
                 + '<h3>혼자 확인할 것</h3><ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in self_) + '</ul>'
                 + '<h3>이럴 땐 정비소로</h3><ul class="ck">' + ''.join(f'<li>{E(x)}</li>' for x in shop) + '</ul>'
                 + '<h3>대략 드는 비용</h3><table class="cost"><tbody>' + ''.join(f'<tr><td>{E(a)}</td><td>{E(b)}</td></tr>' for a, b in cost) + '</tbody></table><p class="s" style="font-size:12.5px">차종·정비소마다 달라요. 견적을 두 곳 이상 받아 보세요.</p>'
                 + f'<h3>▶ {E(n.split(" (")[0])} 영상</h3>' + pdk.video_cards(vids, n.split(' ')[0]) + '</section>')
    faq = [('계기판 경고등 색깔은 무슨 뜻이에요?', '빨간색은 바로 멈춰야 하는 위험, 노란색(주황색)은 곧 점검이 필요하다는 뜻, 초록·파란색은 기능이 켜져 있다는 표시예요.'),
           ('엔진 경고등이 켜졌는데 계속 타도 돼요?', '계속 켜져만 있고 차가 평소와 같다면 가까운 시일에 점검받으면 돼요. 깜빡이거나 차가 떨리면 속도를 줄이고 바로 정비소로 가세요.'),
           ('겨울에 타이어 공기압 경고등이 자주 켜져요.', '기온이 내려가면 타이어 안 공기가 줄어들어 공기압이 낮아져요. 운전석 문 안쪽 스티커의 적정 공기압으로 다시 맞추면 돼요.'),
           ('경고등이 켜졌다가 꺼졌어요. 괜찮은 거예요?', '일시적인 센서 반응일 수도 있지만, 같은 경고등이 자주 켜졌다 꺼진다면 고장의 시작일 수 있어요. 진단기로 고장 코드 기록을 확인해 보세요.'),
           ('빨간 주전자 모양 불은 뭐예요?', '엔진오일 압력 경고등이에요. 엔진오일이 부족하거나 돌지 않는다는 뜻이라 바로 세우고 시동을 꺼야 해요.')]
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}, ensure_ascii=False)
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read().replace('</style>', pdk.RECO_CSS + CSS + pdk.VIDEO_CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    fig = (f'<figure class="bfig"><img src="{E(ph["i"])}" alt="경고등이 켜진 자동차 계기판" referrerpolicy="no-referrer"><figcaption><a href="{E(ph["u"])}" target="_blank" rel="noopener">사진 {E(ph["cr"])}</a></figcaption></figure>' if ph else '')
    used = [(a, b) for a, b in (('계기판', ph), ('엔진 경고등', ph_e), ('브레이크 경고등', ph_b)) if b]
    body = ('<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <a href="/고치기/">혼자 고치기</a> › <span>자동차 경고등</span></nav>' + fig
            + '<section class="bh"><h1>자동차 경고등 종류와 뜻<br>켜졌을 때 바로 할 일·비용 정리</h1><p>계기판에 낯선 불이 켜지면 당황스럽죠. 경고등마다 무슨 뜻인지, 지금 세워야 하는지, 혼자 확인할 것과 정비소에 가야 할 때, 대략 드는 비용까지 정리했어요.</p></section>'
            + '<section class="rs" id="color"><h2>경고등 색깔부터 보세요</h2><div class="clr"><div><b style="color:#ff5c6c">빨간색</b><br>위험해요. 안전한 곳에 바로 세우고 확인하세요.</div><div><b style="color:#ffc23d">노란색·주황색</b><br>이상이 생겼어요. 며칠 안에 점검받으세요.</div><div><b style="color:#5fd4c4">초록·파란색</b><br>기능이 켜져 있다는 표시예요 (전조등, 크루즈 등).</div></div></section>'
            + f'<section class="rs" id="list"><h2>어떤 경고등이 켜졌나요?</h2><p class="s">모양을 누르면 그 경고등 설명으로 가요.</p><div class="cw">{grid}</div></section>'
            + secs
            + '<section class="rs" id="v"><h2>▶ 경고등 전체 한눈에 보기 영상</h2>' + pdk.video_cards(ALL_V, '경고등') + '<p class="s" style="font-size:12.5px">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요. 조회수와 광고 수익은 원래 채널로 가요.</p></section>'
            + '<section class="rs faq" id="f"><h2>자동차 경고등 자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
            + (pdk.credits_html(used) if used else '') + '<p class="disc">이 페이지는 일반적인 안내예요. 차종마다 경고등 모양과 대처가 다를 수 있으니 차량 설명서를 함께 확인하세요.</p></main>')
    out = tpl[:ms] + body + tpl[me:]
    for kk, v in {'{{TITLE}}': E('자동차 경고등 종류와 뜻 · 엔진·타이어 공기압·냉각수 경고등 켜졌을 때 | 내시간에'),
                  '{{DESC}}': E('엔진 경고등, 타이어 공기압(TPMS), 냉각수, 배터리, 에어백, 브레이크, 엔진오일 경고등이 켜졌을 때 바로 할 일, 혼자 확인할 것, 정비소 가야 할 때, 대략 비용과 영상.'),
                  '{{HEAD}}': '<meta name="robots" content="noindex,nofollow">', '{{HOME}}': '/', '<!--LD-->': f'<script type="application/ld+json">{ld}</script>'}.items():
        out = out.replace(kk, v)
    out = out.replace('</body>', pdk.VIDEO_JS + '</body>', 1)
    side = [('경고등', [(f'#w-{k}', n.split(' (')[0], '') for k, n, *_ in L])]
    rt = ('<div class="bx"><h3>지금 세워야 할 불</h3><dl class="kv"><dt>빨간색</dt><dd>바로 세우기</dd><dt>노란색</dt><dd>곧 점검</dd><dt>깜빡임</dt><dd>더 급해요</dd></dl><a class="btn" href="#color">색깔 뜻 보기</a></div>')
    write(path, pdk.unify(out, '/고치기/', side, rt))
    return len(L)
