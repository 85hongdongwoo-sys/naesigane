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
