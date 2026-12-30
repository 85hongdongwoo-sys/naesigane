"""사진·영상 넣은 시안 페이지 (검색 제외). 실제 페이지를 복사해 영상 줄과 사진만 더해요.
/preview/media-menu/ : 김치찌개 + 만드는 법 영상
/preview/media-fix/  : 하수구·변기 막힘 + 큰 사진 + 뚫는 법 영상
영상은 유튜브 공식 퍼가기(youtube-nocookie)로만 재생, 퍼가기 허용(oEmbed 200)·조회수 20만 이상·원 채널 영상만."""
import os, re, html
import preview_dark as pdk

E = lambda s: html.escape(str(s), quote=True)

V_MENU = [
    ['PH_-nGRatgo', '돼지고기 김치찌개 이대로만 끓여보세요 김치찌개 황금레시피', 4466905, '심방골주부', '7:06'],
    ['0tiuhim4OCs', '식당처럼 맛있게 돼지고기 김치찌개 끓이는법', 2535901, '딸을 위한 레시피', '6:26'],
    ['qRa49obXGQE', '[어남선생 레시피] 평생 김치찌개 (편스토랑)', 3433202, 'KBS Entertain', '12:29'],
    ['q_KRs717Fq4', '김치찌개 집 사장님 죄송합니다.. 제가 한 김치찌개가 너무 맛있어요', 1198395, '정호영의 오늘도 요리', '8:42'],
]
V_FIX = [
    ['eRDh2XtUJG0', '변기 뚫는 가장 확실한 방법, 1500개 뚫어본 하수구업체 대표가 알려드립니다', 779564, '하수구브라더스', '4:07'],
    ['b0KJNBPOn_4', '평생 써먹는 변기 뚫는 법! 돈 안 쓰고 우아하게 뚫기', 975619, '여보엄마 맡겨만둬', '2:50'],
    ['KNknUJywL5Q', '한방에 쉽게 뚫는 방법 · 뚫어뻥 사용법', 1601562, '이광식', '5:12'],
    ['gs3LRN59-3o', '하수구 뚫는 약, 이렇게 쓰면 뚫려요 (배수구 클리너 사용법)', 750532, '하수구의제왕', '4:56'],
]

NOTE = ('<p class="ytnote">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요. '
        '조회수와 광고 수익은 원래 채널로 가요.</p>')
CSS = '<style>' + pdk.VIDEO_CSS + '.ytbox{margin:18px 0}.ytbox h3{margin:0 0 4px}.ytbox h3 small{font-weight:400;color:#bdbdcf;font-size:13px;margin-left:6px}.ytnote{font-size:12.5px;color:#bdbdcf;margin:8px 2px 0}</style>'
TAG = '<span style="display:inline-block;margin-left:8px;padding:2px 9px;border-radius:6px;background:#2c2a45;color:#f6f6fa;font-size:12px;vertical-align:middle">시안</span>'


def box(title, tag, vs, hid):
    return (f'<div class="ytbox" id="{hid}"><h3>▶ {E(title)} 영상 {len(vs)}개<small>누르면 이 페이지에서 재생 · 휴대폰은 옆으로 넘겨 보세요</small></h3>'
            + pdk.video_cards(vs, tag) + NOTE + '</div>')


def noindex(s):
    s = re.sub(r'<meta name="robots"[^>]*>', '', s)
    s = re.sub(r'<meta name="hl-index"[^>]*>', '', s)
    s = re.sub(r'<link rel="canonical"[^>]*>', '', s)
    return s.replace('</head>', '<meta name="robots" content="noindex,nofollow">' + CSS + '</head>', 1)


def run(ROOT, OUT):
    done = []
    # 1) 김치찌개
    p = os.path.join(OUT, '메뉴추천', '김치찌개', 'index.html')
    if os.path.exists(p):
        s = open(p, encoding='utf-8').read()
        i = s.find('<h3>맛있게 만드는 요령')
        if i < 0:
            i = s.find('맛있게 만드는 요령'); i = s.rfind('<h3', 0, i)
        if i > 0:
            s = s[:i] + box('김치찌개 만드는 법', '김치찌개', V_MENU, 'v') + s[i:]
            s = s.replace('</h1>', TAG + '</h1>', 1)
            s = noindex(s).replace('</body>', pdk.VIDEO_JS + '</body>', 1)
            d = os.path.join(OUT, 'preview', 'media-menu'); os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s); done.append('menu')
    # 2) 하수구·변기 막힘
    p = os.path.join(OUT, '고치기', '하수구-막힘', 'index.html')
    if os.path.exists(p):
        s = open(p, encoding='utf-8').read()
        ph = pdk.photo(ROOT, 't:하수구-막힘')
        if ph:
            fig = (f'<figure style="margin:0 0 14px;border-radius:18px;overflow:hidden;position:relative"><img src="{E(ph["i"])}" alt="하수구 막힘 뚫는 작업" referrerpolicy="no-referrer" '
                   f'style="width:100%;height:280px;object-fit:cover;display:block"><figcaption style="position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.55);color:#e6e6f0;padding:2px 8px;border-radius:6px">'
                   f'<a href="{E(ph["u"])}" target="_blank" rel="noopener" style="color:#e6e6f0">사진 {E(ph["cr"])}</a></figcaption></figure>')
            s = s.replace('<section class="hero">', fig + '<section class="hero">', 1)
        j = s.find('id="cost"')
        k = s.rfind('<section', 0, j) if j > 0 else -1
        if k > 0:
            s = s[:k] + '<section class="card">' + box('변기·하수구 뚫는 법', '막힘', V_FIX, 'v') + '</section>' + s[k:]
            s = s.replace('<li><a href="#cost">', '<li><a href="#v">뚫는 법 영상</a></li><li><a href="#cost">', 1)
            s = s.replace('</h1>', TAG + '</h1>', 1)
            s = noindex(s).replace('</body>', pdk.VIDEO_JS + '</body>', 1)
            d = os.path.join(OUT, 'preview', 'media-fix'); os.makedirs(d, exist_ok=True)
            open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s); done.append('fix')
    print('media_preview:', done)
    run_car(ROOT, OUT)


V_CAR = {
 '포드': [['HXUg_zJzQu0', '포드 익스플로러 엔진오일 교체하는 법', 32375, 'Hungry DiY', '11:33'],
         ['sUYxkWkBODI', '정비사가 말하는 포드 익스플로러 (하체 점검)', 107899, '아우디 장', '4:48'],
         ['km1DwnWyw0c', '포드 익스플로러 오토미션 오일 교환', 12444, '제이피오토', '9:47']],
 '링컨': [['PXYM3Lm6q9Y', '정비사가 말하는 링컨 에비에이터 에어서스펜션', 11908, '아우디 장', '7:32'],
         ['-vTnZtcC5po', '링컨 에비에이터 에어서스펜션 작동이 안 될 때', 10111, '포드링컨 백과사전', '2:24'],
         ['LxX1HREE3ls', '링컨 에비에이터 페이스리프트 리뷰', 310581, '노보스인더스트리', '21:07']],
 '지프': [['ipA0fbccKXY', '10분 만에 지프 랭글러 엔진오일 셀프 교환', 11460, '시골청년마이노', '8:07'],
         ['Ujljvu9Pmoc', '지프 랭글러 부동액 넣는 곳 두 군데 (차량 관리)', 14509, 'JEEP GUIDEBOOK', '11:16'],
         ['LgS3r9VekTI', '지프 랭글러 ZF 8단 미션 오일 자가 교환', 10763, 'hip_car', '11:19']],
 '쉐보레': [['V-VogodTbHo', '쉐보레 타호 하체 완벽 분석 1부', 96676, '노보스인더스트리', '24:33'],
          ['ijKNdgMJchk', '경고등 많이 뜨는 쉐보레 타호 수리', 84143, '자동차의모든것', '10:35'],
          ['mNJqwNGKfdY', '쉐보레 타호 6개월 실사용 오너 리뷰', 575963, '요즘남자', '29:14']],
 '캐딜락': [['gxRqUvMeeZ8', '에스컬레이드 ESV 오일류 교환', 49598, '데븐퍼포먼스', '22:40'],
          ['nfQnWenWP8w', '에스컬레이드 ESV 점화 플러그·코일·케이블 교환', 32641, '데븐퍼포먼스', '21:51'],
          ['j76AaKXjfgA', '캐딜락 에스컬레이드 정비·수리, 하체 점검', 39092, '카메리카노', '29:17']],
 'GMC': [['QB7_PthYBvk', 'GMC 시에라 인탱크 연료 펌프 교체 (한국어 더빙)', 342709, 'South Main Auto LLC', '39:54'],
         ['RcOmrMwaq7U', '결국 엔진까지 내린 GMC 시에라', 32469, '원모터스', '15:13'],
         ['ottsZGqxUqQ', '2023 GMC 시에라 드날리 로드테스트', 222274, '오토뷰', '24:39']],
 '테슬라': [['jpque23pcqs', '테슬라 모델Y 에어컨 필터 직접 교체', 91811, '티파츠', '7:51'],
          ['5zp8Mtm9ZSY', '모델Y 주니퍼 에어컨 필터 교체, 공구 없이 5분', 15698, 'soir_ee', '2:04'],
          ['55R3-Zb-5X8', '테슬라 모델Y를 뜯어본 한국 정비사들', 1079155, '모터포커스', '24:33']],
}
CAR_CSS = ('<style>.dl-grid .dt .sq img.car{width:100%;height:100%;object-fit:cover;position:absolute;inset:0;border-radius:inherit}.dl-grid .dt .sq{position:relative;overflow:hidden}'
           '.dl-grid .dt .sq .bd,.dl-grid .dt .sq .stp{position:relative;z-index:1}.dl-grid .dt .fitc{display:block;font-size:11.5px;color:#bdbdcf}'
           '.brc{width:100%;height:84px;object-fit:cover;border-radius:8px;display:block;margin:6px 0}'
           '.cvt{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 12px}.cvt button{padding:6px 12px;border:1px solid #33333f;border-radius:8px;background:#1c1c26;color:#e6e6f0;font:inherit;font-size:13.5px;cursor:pointer}'
           '.cvt button.on{background:#2c2a45;border-color:#8a93ff;color:#fff}.cvg[hidden]{display:none}</style>')
CAR_JS = ('<script>(function(){var b=[].slice.call(document.querySelectorAll(".cvt button"));b.forEach(function(x){x.onclick=function(){b.forEach(function(y){y.classList.toggle("on",y===x)});'
          'document.querySelectorAll(".cvg").forEach(function(g){g.hidden=g.getAttribute("data-b")!==x.getAttribute("data-b")})}})})()</script>')


def run_car(ROOT, OUT):
    p = os.path.join(OUT, '미국차-순정부품', 'index.html')
    if not os.path.exists(p):
        return
    s = open(p, encoding='utf-8').read()
    ph = {b: pdk.photo(ROOT, 'c:' + b) for b in V_CAR}
    used = []
    # 상품 칸: 이모지 대신 그 차 실물 사진
    def tile(m):
        t = m.group(0)
        nm = re.search(r'<div class="nm">([^<]*)', t)
        b = next((k for k in V_CAR if nm and k in nm.group(1)), None)
        if b and ph.get(b):
            used.append(b)
            t = t.replace('<span style="font-size:52px">📦</span>', f'<img class="car" src="{E(ph[b]["i"])}" alt="{E(nm.group(1))}에 맞는 차" loading="lazy" referrerpolicy="no-referrer">', 1)
            t = t.replace('<div class="pr">', '<span class="fitc">사진은 맞는 차종 (상품 사진은 아마존에서)</span><div class="pr">', 1)
        return t
    s = re.sub(r'<a class="dt"[^>]*>.*?</a>', tile, s, flags=re.S)
    # 브랜드 칸에도 차 사진
    for b in V_CAR:
        if ph.get(b):
            s = s.replace(f'<b>{b}</b><i></i>', f'<b>{b}</b><img class="brc" src="{E(ph[b]["i"])}" alt="{b}" loading="lazy" referrerpolicy="no-referrer">', 1)
    # 브랜드별 정비·교체 영상 (탭)
    tabs = ''.join(f'<button type="button" data-b="{b}"{" class=\"on\"" if i == 0 else ""}>{b}</button>' for i, b in enumerate(V_CAR))
    groups = ''.join(f'<div class="cvg" data-b="{b}"{"" if i == 0 else " hidden"}>' + pdk.video_cards(vs, b) + '</div>' for i, (b, vs) in enumerate(V_CAR.items()))
    sec = (f'<section class="card" id="v"><h2>▶ 브랜드별 정비·부품 교체 영상</h2><p class="sub">브랜드를 고르면 그 차의 소모품 교체·정비 영상이 나와요. 해외 영상은 한국어 더빙된 것만 골랐어요. 누르면 이 페이지에서 재생돼요.</p>'
           f'<div class="cvt">{tabs}</div>{groups}{NOTE}</section>')
    k = s.find('<h2 id="h2">')
    k = s.find('</section>', k) + len('</section>') if k > 0 else -1
    if k > 0:
        s = s[:k] + sec + s[k:]
    cr = ''.join(f'<li>{E(b)}: <a href="{E(ph[b]["u"])}" target="_blank" rel="noopener">{E(ph[b]["cr"])}</a></li>' for b in V_CAR if ph.get(b))
    s = s.replace('</main>', f'<details class="pcr" style="margin:12px 0;font-size:12px;color:#bdbdcf"><summary>사진 출처</summary><ul>{cr}</ul></details></main>', 1)
    s = s.replace('</h1>', TAG + '</h1>', 1)
    s = noindex(s).replace('</head>', CAR_CSS + '</head>', 1).replace('</body>', pdk.VIDEO_JS + CAR_JS + '</body>', 1)
    d = os.path.join(OUT, 'preview', 'media-uscar'); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(s)
    print('media_preview: uscar tiles', len(used))
