"""Agoda 도시 페이지 수준의 여행 가이드 (시안: 오사카). build.py가 /preview/travel-osaka/ 로 만들어요 (noindex)."""
import json, os, re, html
E = lambda s: html.escape(str(s), quote=True)

OSAKA = {
    'name': '오사카', 'en': 'Osaka',
    'facts': [('비행시간', '인천 → 간사이공항 직항 약 1시간 45분~2시간'), ('시차', '없음 (한국과 같은 시간)'), ('돈', '엔(JPY) · 카드와 교통카드(이코카)를 많이 써요'),
              ('전기', '100V · 콘센트 모양이 달라 돼지코(변환 플러그)가 필요해요'), ('입국', '관광 목적이면 무비자 90일 (출발 전 외교부 해외안전여행에서 확인)'),
              ('공항 → 시내', '난카이 라피트로 난바까지 약 40분, JR 하루카로 신오사카까지 약 50분'),
              ('면세', '2026년 11월부터 세금을 내고 사고 출국할 때 공항에서 돌려받는 방식으로 바뀌었어요'), ('여행하기 좋은 때', '3~5월(벚꽃), 10~11월(단풍) · 6월 장마, 8~9월 더위와 태풍 주의')],
    # 기상청(JMA) 오사카 평년값 1991~2020 (반올림)
    'wx': [(1, 9, 3, 47), (2, 11, 3, 61), (3, 14, 6, 103), (4, 20, 11, 102), (5, 25, 16, 137), (6, 28, 21, 185), (7, 32, 24, 175), (8, 34, 26, 112), (9, 29, 22, 153), (10, 24, 16, 137), (11, 18, 10, 73), (12, 12, 6, 56)],
    'wx_tip': {1: '가장 추운 달. 두꺼운 외투·장갑', 2: '건조하고 추워요. 외투·핫팩', 3: '하순부터 벚꽃. 얇은 외투', 4: '벚꽃 절정(초순). 가디건', 5: '맑고 따뜻. 긴팔 한 장', 6: '장마. 우산·여벌 신발', 7: '무덥고 습해요. 반팔·양산 · 24~25일 덴진마쓰리',
               8: '가장 더운 달. 손선풍기·물', 9: '태풍이 가장 잦은 달. 일정 여유', 10: '선선하고 맑아요. 얇은 겉옷', 11: '중순부터 단풍. 니트·코트', 12: '일루미네이션 시즌. 외투'},
    'spots': {
        '오사카성': ('오사카 중심', '도요토미 히데요시가 쌓은 성을 다시 지은 천수각이에요. 안은 역사 박물관이고 꼭대기 전망대에서 시내가 보여요. 둘레 공원은 봄 매화·벚꽃 명소예요.', '1~2시간', '오사카조코엔역·모리노미야역'),
        '도톤보리': ('난바', '운하를 따라 큰 간판이 늘어선 오사카의 얼굴이에요. 글리코 간판 앞 사진, 타코야키·오코노미야키 길거리 음식이 유명하고 밤에 더 화려해요.', '2~3시간', '난바역 걸어서 5분'),
        '유니버설 스튜디오 재팬': ('베이 지역', '닌텐도 월드와 해리 포터 구역이 있는 테마파크예요. 하루를 통째로 잡고, 붐비는 날엔 익스프레스 패스를 고려하세요.', '하루', '유니버설시티역'),
        '우메다 스카이 빌딩': ('우메다', '두 빌딩을 꼭대기에서 잇는 공중정원 전망대가 있어요. 해 질 녘에 올라가면 낮과 밤 풍경을 함께 볼 수 있어요.', '1시간', '오사카역·우메다역 걸어서 10분 남짓'),
        '츠텐카쿠·신세카이': ('신세카이', '옛 오사카 분위기가 남은 거리와 전망탑이에요. 꼬치 튀김(쿠시카츠) 가게가 몰려 있어요.', '1~2시간', '에비스초역·도부쓰엔마에역'),
        '가이유칸 수족관': ('베이 지역', '건물 한가운데 큰 수조에서 고래상어를 볼 수 있는 대형 수족관이에요. 비 오는 날 일정으로 좋아요.', '2~3시간', '오사카코역'),
        '아베노 하루카스': ('텐노지', '300m 높이 빌딩 꼭대기 전망대(하루카스 300)예요. 맑은 날엔 멀리 바다와 산까지 보여요.', '1시간', '텐노지역·오사카아베노바시역'),
        '시텐노지': ('텐노지', '6세기 말 쇼토쿠 태자가 세웠다고 전해지는 오래된 절이에요. 오층탑과 넓은 경내가 조용해요.', '1시간', '시텐노지마에유히가오카역'),
        '스미요시 타이샤': ('스미요시', '오사카를 대표하는 신사로, 둥글게 솟은 붉은 다리가 유명해요. 새해 첫 참배 때 아주 붐벼요.', '1시간', '스미요시타이샤역'),
        '덴포잔 대관람차': ('베이 지역', '가이유칸 바로 옆 큰 관람차예요. 저녁에 타면 항구 야경이 좋아요.', '30분', '오사카코역'),
        '덴덴타운': ('닛폰바시', '전자제품·게임·애니메이션 상점이 모인 거리예요. 난바에서 걸어갈 수 있어요.', '1~2시간', '닛폰바시역·에비스초역'),
        '교토 후시미 이나리': ('교토 (근교)', '산길을 따라 붉은 도리이 수천 개가 이어지는 신사예요. 아침 일찍 가면 사람이 적어요.', '2~3시간', '오사카에서 전철로 1시간 안팎'),
        '나라 공원': ('나라 (근교)', '사슴이 자유롭게 다니는 공원과 큰 불상이 있는 도다이지가 함께 있어요.', '반나절', '오사카에서 전철로 1시간 안팎'),
        '고베 하버랜드': ('고베 (근교)', '항구를 따라 쇼핑몰과 관람차가 있는 곳이에요. 저녁 항구 야경과 고베 소고기를 함께 즐기기 좋아요.', '반나절', '오사카에서 전철로 30분 안팎'),
    },
    'areas': [
        ('난바·도톤보리', '도톤보리', '처음 가는 사람', ['먹을 곳·쇼핑이 가장 많아요', '간사이공항에서 라피트로 한 번에 와요'], ['밤늦게까지 시끄럽고 붐벼요']),
        ('신사이바시', '도톤보리', '쇼핑이 목적인 사람', ['쇼핑 거리 바로 옆', '난바까지 걸어서 10분 남짓'], ['방이 작은 호텔이 많아요']),
        ('우메다', '우메다 스카이 빌딩', '교토·고베도 갈 사람', ['JR·한큐·한신 기차가 모여 근교 이동이 편해요', '백화점이 많아요'], ['역이 커서 처음엔 길을 잃기 쉬워요']),
        ('텐노지', '아베노 하루카스', '가성비·가족', ['난바·우메다보다 숙소값이 낮은 편', '공항 열차(하루카)가 서요'], ['저녁 먹을 곳은 난바보다 적어요']),
        ('베이 지역', '유니버설 스튜디오 재팬', 'USJ가 핵심인 일정', ['USJ·가이유칸이 가까워요', '파크 공식 호텔들이 모여 있어요'], ['시내 중심까지 전철로 20~30분']),
        ('신세카이', '츠텐카쿠·신세카이', '레트로·저예산', ['숙소값이 가장 낮은 편', '쿠시카츠 맛집 거리'], ['밤에는 분위기가 거칠다고 느끼는 사람도 있어요']),
    ],
    'plans': {
        '2박 3일': [('첫째 날', ['간사이공항 → 난바(라피트)', '구로몬 시장 점심', '도톤보리·신사이바시 산책', '저녁: 도톤보리 야경']),
                    ('둘째 날', ['유니버설 스튜디오 재팬 하루', '저녁: 우메다 스카이 빌딩 야경(체력이 남으면)']),
                    ('셋째 날', ['오사카성 오전', '덴덴타운·쇼핑', '공항으로 (면세품은 공항 세관 확인 뒤 짐 맡기기)'])],
        '3박 4일': [('첫째 날', ['간사이공항 → 숙소', '도톤보리·신사이바시']),
                    ('둘째 날', ['유니버설 스튜디오 재팬 하루']),
                    ('셋째 날', ['교토 당일치기: 후시미 이나리 → 기요미즈데라 일대', '저녁: 우메다']),
                    ('넷째 날', ['오사카성 또는 가이유칸', '공항으로'])],
        '4박 5일': [('첫째 날', ['간사이공항 → 난바', '도톤보리']), ('둘째 날', ['유니버설 스튜디오 재팬']), ('셋째 날', ['교토 당일치기']),
                    ('넷째 날', ['나라 공원 오전 → 오후 고베 하버랜드 야경']), ('다섯째 날', ['오사카성·쇼핑', '공항으로'])],
    },
    'kit': [('돼지코', '돼지코(변환 플러그)', '일본은 100V 납작 콘센트라 꼭 필요해요'), ('보조배터리', '보조배터리', '지도·번역 앱을 종일 켜요. 기내에만 들고 탈 수 있어요'),
            ('캐리어', '캐리어', '면세 쇼핑을 하면 짐이 늘어요'), ('목베개', '목베개', '이른 비행기·버스에서 편해요'), ('동전지갑', '동전지갑', '동전을 많이 써요'), ('핫팩', '핫팩', '12~2월 필수'), ('우산', '접이 우산', '6월 장마·9월 태풍철')],
    'near': [('교토', '교토 후시미 이나리', '절과 신사, 옛 거리'), ('나라', '나라 공원', '사슴과 도다이지'), ('고베', '고베 하버랜드', '항구 야경과 소고기')],
}

CSS = """
.th{position:relative;border-radius:20px;overflow:hidden;margin-top:6px;min-height:340px;display:flex;align-items:flex-end}
.th img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.th:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(17,17,22,.05) 30%,rgba(17,17,22,.92))}
.th .tx{position:relative;z-index:1;padding:26px}.th h1{font-size:clamp(28px,4.6vw,44px);font-weight:500;line-height:1.2}.th p{color:#eeeef6;font-size:16.5px;margin-top:8px;max-width:640px}
.th .cta{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}.th .cta a{padding:10px 16px;border-radius:12px;font-size:15px;border:1px solid rgba(255,255,255,.35);background:rgba(17,17,22,.5)}.th .cta a.p{background:#3b3866;border-color:#56528f}
.cr{font-size:12px;color:var(--mute);margin-top:6px}
.wx{display:grid;grid-template-columns:repeat(auto-fill,minmax(64px,1fr));gap:6px}.wx div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 6px;text-align:center}
.wx b{display:block;font-size:15px;font-weight:500}.wx .hi{color:#ffb0a0;font-size:15px}.wx .lo{color:#9cc3ff;font-size:15px}.wx .rn{font-size:12.5px;color:var(--mute)}.wx .bar{height:46px;display:flex;align-items:flex-end;justify-content:center;margin:6px 0}.wx .bar i{width:14px;border-radius:4px 4px 0 0;background:#3f6fd1}
.wx div.now{border-color:#6b75ff;background:#27253a}
.wxt{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px}.wxt div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 12px;font-size:15px;color:var(--sub)}.wxt b{color:#fff;font-weight:500;margin-right:6px}
.sp{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.sc{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column}
.sc button.ph{display:block;width:100%;aspect-ratio:16/10;overflow:hidden;position:relative;padding:0}.sc button.ph img{width:100%;height:100%;object-fit:cover}
.sc .ar{position:absolute;left:10px;top:10px;background:rgba(17,17,22,.85);font-size:13px;padding:3px 9px;border-radius:999px}
.sc .bd2{padding:12px 14px 14px}.sc h3{font-size:18px;font-weight:500}.sc p{color:var(--sub);font-size:15px;margin-top:4px}.sc dl{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;margin-top:8px;font-size:14px}.sc dt{color:var(--mute)}.sc dd{color:var(--ink)}
.sc .cr2{font-size:11.5px;color:var(--mute);margin-top:6px}
.ar2{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}.ac{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden}
.ac .ph2{aspect-ratio:16/8;overflow:hidden}.ac .ph2 img{width:100%;height:100%;object-fit:cover}.ac .bd2{padding:12px 14px 14px}.ac h3{font-size:18px;font-weight:500}.ac .fit{font-size:13.5px;color:#9fe7dc;margin-top:2px}
.ac ul{list-style:none;margin-top:8px;font-size:15px}.ac li{padding-left:18px;position:relative;color:var(--sub)}.ac li:before{position:absolute;left:0}.ac li.g:before{content:"＋";color:#7ff2e2}.ac li.b:before{content:"－";color:#ffb4a8}
.ac a.go{display:inline-block;margin-top:10px;font-size:14px;padding:7px 12px;border-radius:10px;background:#2c2a45;border:1px solid #4a4678}
.pt{display:flex;gap:6px;margin-bottom:12px}.pt button{padding:8px 16px;border-radius:999px;border:1px solid var(--line);color:var(--sub);font-size:15px}.pt button.on{background:var(--accs);border-color:#56528f;color:#fff}
.pl{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px}.pl .dy{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}.pl h3{font-size:16.5px;font-weight:500;margin-bottom:6px}.pl ol{padding-left:18px;color:var(--sub);font-size:15px}
.kit{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:10px}.kt{display:grid;grid-template-columns:64px 1fr;gap:12px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:10px}
.kt .im{width:64px;height:64px;border-radius:10px;background:#fff;overflow:hidden}.kt img{width:100%;height:100%;object-fit:contain;padding:4px}.kt b{font-size:16px;font-weight:500;display:block}.kt span{font-size:14px;color:var(--sub);display:block}.kt em{font-style:normal;font-size:14px;color:#fff}
.tax{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.tax div{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}.tax b{display:block;font-size:16px;font-weight:500;margin-bottom:4px}.tax p{font-size:15px;color:var(--sub)}
.rs{scroll-margin-top:170px}
.lb{position:fixed;inset:0;z-index:99;background:rgba(8,8,12,.94);display:none;align-items:center;justify-content:center;flex-direction:column;padding:20px}.lb.on{display:flex}.lb img{max-width:min(1000px,100%);max-height:78vh;border-radius:12px}.lb p{margin-top:10px;color:#eeeef6;text-align:center}.lb button{position:absolute;top:14px;right:16px;font-size:30px;color:#fff}
@media(max-width:860px){.sp,.ar2{grid-template-columns:repeat(2,minmax(0,1fr))}.tax{grid-template-columns:1fr}.wx{grid-template-columns:repeat(6,minmax(0,1fr))}.wxt{grid-template-columns:1fr}.th{min-height:300px}}
@media(max-width:600px){.sp,.ar2{grid-template-columns:1fr}.wx{grid-template-columns:repeat(4,minmax(0,1fr))}}
"""


def build(ROOT, write, path, products, kwA, date, noindex=True, ga='', cname='오사카', head=None):
    if cname == '오사카':
        C = OSAKA
    else:
        import importlib.util as _u2
        _s = _u2.spec_from_file_location('tjp', os.path.join(ROOT, 'tools', 'travel_cities_jp.py')); _m = _u2.module_from_spec(_s); _s.loader.exec_module(_m)
        if cname in _m.CITIES:
            C = dict(_m.CITIES[cname], name=cname)
        else:
            _s3 = _u2.spec_from_file_location('tww', os.path.join(ROOT, 'tools', 'travel_cities_world.py')); _w3 = _u2.module_from_spec(_s3); _s3.loader.exec_module(_w3)
            C = dict(_w3.CITIES[cname], name=cname)
    T = json.load(open(os.path.join(ROOT, 'data', 'tour.json'), encoding='utf-8'))
    city = next(c for c in T['world'] if c['name'] == C['name'])
    ph = {i['t']: i for i in city['items']}
    agoda = city.get('agoda')
    nz = lambda s: re.sub(r'\s+', '', str(s)).lower()
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read()
    import importlib.util as _u
    sp_ = _u.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py')); pdk = _u.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    _sx = _u.spec_from_file_location('txe', os.path.join(ROOT, 'tools', 'travel_extra.py')); tx = _u.module_from_spec(_sx); _sx.loader.exec_module(tx)
    tpl = tpl.replace('</style>', pdk.RECO_CSS + CSS + pdk.VIDEO_CSS + tx.CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    hero = ph.get('도톤보리') if cname == '오사카' else next((ph[t] for t in C['spots'] if t in ph), None)
    mon = int(date[5:7])

    def pimg(t, cls=''):
        i = ph.get(t)
        return f'<img loading="lazy" src="{E(i["i"])}" alt="{E(t)}" referrerpolicy="no-referrer">' if i else ''
    # 검색어
    kws = sorted([(v[0], k) for k, v in kwA.items() if k.startswith(C['name']) or k.endswith(C['name'])], reverse=True)   # '해파리'·'아로마' 같은 엉뚱한 말 빼기
    vol = lambda k: (kwA.get(k) or [0])[0]
    # 1 빠르게 보기
    facts = ''.join(f'<tr><th>{E(a)}</th><td>{E(b)}</td></tr>' for a, b in C['facts'])
    # 2 날씨
    mxr = max(r for *_, r in C['wx'])
    wx = ''.join(f'<div class="{"now" if m == mon else ""}"><b>{m}월</b><span class="hi">{hi}°</span> <span class="lo">{lo}°</span><div class="bar"><i style="height:{max(4, round(r / mxr * 46))}px"></i></div><span class="rn">{r}mm</span></div>' for m, hi, lo, r in C['wx'])
    wxt = ''.join(f'<div><b>{m}월</b>{E(t)}</div>' for m, t in C['wx_tip'].items())
    # 3 명소
    spots = ''
    for t, (ar, d, tm, st) in C['spots'].items():
        i = ph.get(t)
        if not i:
            continue
        spots += (f'<article class="sc"><button class="ph" data-src="{E(i["i"])}" data-cap="{E(t + " · " + i.get("cr", ""))}" aria-label="{E(t)} 사진 크게 보기">{pimg(t)}<span class="ar">{E(ar)}</span></button>'
                  f'<div class="bd2"><h3>{E(t)}</h3><p>{E(d)}</p><dl><dt>머무는 시간</dt><dd>{E(tm)}</dd><dt>가는 법</dt><dd>{E(st)}</dd></dl><a class="go agd" href="{E(tx.agoda_search(C['name']))}" target="_blank" rel="{tx.AG_REL}">{E(t)} 근처 숙소 보기 ({E(C['name'])} 전체 검색)</a><p class="cr2">사진 {E(i.get("cr", ""))}</p></div></article>')
    # 4 숙소 지역
    areas = ''.join(f'<article class="ac"><div class="ph2">{pimg(pt)}</div><div class="bd2"><h3>{E(n)}</h3><p class="fit">추천 대상: {E(fit)}</p><ul>' + ''.join(f'<li class="g">{E(x)}</li>' for x in tx.area_pros(C['name'], n, g)) + ''.join(f'<li class="b2">아쉬운 점: {E(x)}</li>' for x in b[:1])
                    + f'</ul>' + (f'<a class="go agd" href="{E(tx.agoda_search(C["name"]))}" target="_blank" rel="nofollow sponsored noopener">{E(n)} 근처 숙소 보기 ({E(C["name"])} 전체 검색)</a>' if C['name'] in tx.AG_CITY else (f'<a class="go" href="{E(agoda)}" target="_blank" rel="nofollow sponsored noopener">아고다에서 {E(C["name"])} 숙소 보기</a>' if agoda else '')) + '</div></article>' for n, pt, fit, g, b in C['areas'])
    # 5 일정
    tabs = ''.join(f'<button class="{"on" if i == 0 else ""}" data-p="{i}">{E(k)}</button>' for i, k in enumerate(C['plans']))
    plans = ''.join(f'<div class="pl" data-p="{i}"' + ('' if i == 0 else ' hidden') + '>' + ''.join(f'<div class="dy"><h3>{E(d)}</h3><ol>' + ''.join(f'<li>{E(x)}</li>' for x in xs) + '</ol></div>' for d, xs in v) + '</div>' for i, (k, v) in enumerate(C['plans'].items()))
    # 6 준비물 (쿠팡)
    kit = ''
    for q, nm, why in C['kit']:
        qz = nz(q)
        m = [x for x in products if qz in nz(x['n']) and (pdk._headnoun(x['n'], qz) or q == '돼지코')]
        x = min(m, key=lambda y: y['p']) if m else None
        if x:
            kit += f'<a class="kt" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener"><span class="im"><img loading="lazy" src="{E(x["i"])}" alt="" referrerpolicy="no-referrer"></span><span><b>{E(nm)}</b><span>{E(why)}</span><em>쿠팡 {x["p"]:,}원부터</em></span></a>'
        else:
            kit += f'<div class="kt"><span class="im"></span><span><b>{E(nm)}</b><span>{E(why)}</span><em>상품 모으는 중</em></span></div>'
    # 7 근교
    near = ''.join(f'<article class="ac"><div class="ph2">{pimg(p)}</div><div class="bd2"><h3>{E(n)} 당일치기</h3><p class="fit">{E(d)}</p><ul><li class="g">{E(C["spots"][p][3])}</li></ul></div></article>' for n, p, d in C['near'] if p in ph)
    chips = ''.join(f'<a href="/키워드/#/?q={E(k)}">{E(k)}</a>' for v, k in kws[:30])
    N = C['name']
    import hashlib as _hl
    _h = int(_hl.md5(N.encode()).hexdigest(), 16)
    _pc = [0]
    def pick(*xs):
        _pc[0] += 1
        return xs[(_h // (7 ** _pc[0])) % len(xs)]
    josa_ro = lambda w: w + ('로' if (ord(w[-1]) - 0xAC00) % 28 in (0, 8) else '으로') if '가' <= w[-1] <= '힣' else w + '로'
    fact = dict(C['facts'])
    pk = list(C['plans'])
    faq = [(pick(f'{N} 여행은 며칠이 적당해요?', f'{N}은 며칠 일정으로 가면 좋아요?', f'{N} 여행 일정은 몇 박이 알맞아요?'), pick('이 페이지 일정은 ', '여기서는 ', '추천 일정은 ') + josa_ro(', '.join(pk)) + pick(' 짰어요. 시내만 보면 짧게, 근교 당일치기를 넣으면 하루씩 더 잡으세요.', ' 나눴어요. 근교까지 다녀오려면 하루를 더 넣는 게 여유로워요.', ' 정리했어요. 쉬는 날을 하루 넣으면 덜 지쳐요.')),
           (pick(f'{N} 여행 가기 좋은 달은 언제예요?', f'{N}은 몇 월에 가야 좋아요?', f'{N} 여행 시기는 언제가 나아요?'), fact.get('여행하기 좋은 때', '')),
           (pick(f'{N} 숙소는 어디에 잡아야 해요?', f'{N}에서 묵기 좋은 지역은 어디예요?', f'{N} 호텔은 어느 동네가 편해요?'), ' '.join(f'{n}: {fit}에게 좋아요.' for n, _, fit, _, _ in C['areas'][:3])),
           *(C.get('faq') or [('일본 면세는 이제 어떻게 받아요?', '2026년 11월부터는 가게에서 세금을 포함한 값을 내고, 출국할 때 공항 면세 단말에 여권을 대 세관 확인을 받은 뒤 소비세를 돌려받아요. 짐을 맡기기 전에 먼저 확인을 받아야 해요.'),
           ('콘센트는 그대로 써도 돼요?', '일본은 100V에 납작한 2구 콘센트라 한국 플러그가 안 맞아요. 돼지코(변환 플러그)를 챙기세요. 휴대폰·노트북 충전기는 대부분 100~240V를 지원해요.')]),
           (f'공항에서 {N} 시내까지 어떻게 가요?', fact.get('공항 → 시내', ''))]
    _seen = {q for q, _ in faq}
    faq += [(q, a) for q, a in tx.hotel_faq(C, kwA, [t for t in C['spots'] if t in ph]) if q not in _seen and a]
    faq = [(q, a) for q, a in faq if a]
    body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <a href="/여행/">여행</a> › <a href="/여행/">{E(C.get('country', '일본'))}</a> › <span>{E(C["name"])}</span></nav>'
            f'<section class="th">' + (f'<img src="{E(hero["i"])}" alt="{E(C["name"])} {E(hero["t"])}" referrerpolicy="no-referrer">' if hero else '')
            + f'<div class="tx"><h1>{E(C["name"])} 여행 가이드</h1><p>{E(pick(f"가볼만한 곳 {len([t for t in C['spots'] if t in ph])}곳, 숙소 지역 고르기, {' · '.join(C['plans'])} 일정, 월별 날씨와 옷차림{C.get('lead_tail', ', 바뀐 면세 제도')}까지 한 페이지에 모았어요.", f"{N}에 가기 전 궁금한 것들, 그러니까 어디를 보고 어디서 자고 며칠을 잡을지, 몇 월에 무엇을 입을지{C.get('lead_tail', ', 면세 받는 법')}까지 차례로 정리했어요.", f"처음 {N}에 가는 사람 눈높이로 명소·숙소 동네·일정·날씨{C.get('lead_tail', '·면세')}를 한 번에 볼 수 있게 묶었어요."))}</p>'
            + '<div class="cta">' + (f'<a class="p agd" href="{E(tx.agoda_search(C["name"]) if C["name"] in tx.AG_CITY else agoda)}" target="_blank" rel="nofollow sponsored noopener">아고다에서 {E(C["name"])} 숙소 보기</a>' if agoda else '') + '<a href="#s">가볼만한 곳</a><a href="#p">추천 일정</a></div></div></section>'
            + (f'<p class="cr">대표 사진: {E(hero.get("cr", ""))}</p>' if hero else '')
            + tx.search_box(C)
            + '<nav class="toc" aria-label="이 페이지 목차"><a href="#q">빠르게 보기</a><a href="#w">월별 날씨</a><a href="#s">가볼만한 곳</a><a href="#a">숙소 지역</a><a href="#p">추천 일정</a><a href="#n">근교 당일치기</a><a href="#k">준비물</a>' + ('<a href="#t">' + E(C.get('t_label', '면세')) + '</a>') + '<a href="#f">자주 묻는 질문</a></nav>'
            + f'<section class="rs" id="q"><h2>{E(C["name"])} 빠르게 살펴보기</h2><table class="qt"><tbody>{facts}</tbody></table>' + tx.info_card(C, mon) + '</section>'
            + f'<section class="rs" id="w"><h2>{E(C["name"])} 월별 날씨와 옷차림</h2><p class="s">{E(C.get('wx_src', '일본 기상청 ' + C['name'] + ' 평년값(1991~2020)'))}{E(pick('의 낮 최고·밤 최저 기온과 한 달 강수량이에요. 이번 달은 테두리로 표시했어요.', '으로 본 달마다의 기온과 비 양이에요. 지금 달에는 테두리를 쳤어요.', ' 기준 월별 기온·강수량이에요. 이번 달 칸을 따로 표시했어요.'))}</p><div class="wx">{wx}</div><div class="wxt">{wxt}</div></section>'
            + f'<section class="rs" id="s"><h2>{E(C["name"])} 가볼만한 곳</h2><p class="s">{E(C.get('s_note', '사진을 누르면 크게 볼 수 있어요. 머무는 시간과 가장 가까운 역을 같이 적었어요.'))}</p><div class="sp">{spots}</div></section>'
            + f'<section class="rs" id="a"><h2>{E(C["name"])} 숙소, 어느 지역에 잡을까?</h2><p class="s">{E(C.get('a_note', '아고다처럼 지역마다 좋은 점과 아쉬운 점을 나눴어요. 버튼을 누르면 아고다 숙소 목록이 새 탭으로 열려요.'))}</p><div class="ar2">{areas}</div>' + tx.style_cards(C) + '</section>' + tx.transit(C)
            + ((f'<section class="rs" id="v"><h2>{E(C["name"])} 여행 영상</h2><p class="s">{E(pick(f'조회수 20만 회가 넘는 한국어 {N} 여행 영상이에요. 누르면 이 페이지에서 바로 재생돼요.', f'한국 여행 유튜버들이 다녀온 {N} 영상이에요. 이 페이지 안에서 재생돼요.', f'{N}에 다녀온 한국 유튜버 영상을 모았어요. 눌러서 바로 보세요.'))}</p>' + pdk.video_cards(pdk.travel_videos(ROOT, C['name']), C['name']) + '</section>') if pdk.travel_videos(ROOT, C['name']) else '')
            + f'<section class="rs" id="p"><h2>{E(C["name"])} 추천 일정</h2><p class="s">{E(' · '.join(C['plans']))} 일정을 탭으로 바꿔 보세요.</p><div class="pt" role="tablist">{tabs}</div>{plans}</section>'
            + (f'<section class="rs" id="n"><h2>{E(C["name"])}에서 당일치기</h2><div class="ar2">{near}</div></section>' if near else '')
            + f'<section class="rs" id="k"><h2>{E(C["name"])} 여행 준비물</h2><p class="s">{E(C.get('k_note', '쿠팡에서 매일 가격을 확인해요. 누르면 쿠팡 상품 화면이 새 탭으로 열려요.'))}</p><div class="kit">{kit}</div></section>'
            + C.get('x_html', '')
            + (C.get('t_html') if C.get('t_html') is not None else '<section class="rs" id="t"><h2>바뀐 일본 면세, 이렇게 받아요 (2026년 11월부터)</h2><div class="tax"><div><b>1. 가게에서</b><p>세금을 포함한 값을 내요. 같은 가게에서 하루 세금 빼고 5,000엔 이상이면 대상이에요. 여권을 보여 주세요.</p></div><div><b>2. 공항에서 짐 맡기기 전</b><p>출발 로비의 면세 단말에 여권을 대요. 물건을 보여 달라고 하면 세관 검사대로 가요.</p></div><div><b>3. 돌려받기</b><p>세관 확인이 끝나면 가게나 환급 회사가 카드·앱 등으로 소비세를 돌려줘요.</p></div></div></section>')
            + f'<section class="rs"><h2>사람들이 많이 찾는 {E(C["name"])} 검색어</h2><div class="kw2">{chips}</div></section>'
            + '<section class="rs faq" id="f"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
            + '<p class="disc">' + E(pick('숙소 링크는 아고다로 연결돼요.', '숙소 버튼을 누르면 아고다로 넘어가요.', '숙소 예약은 아고다 화면에서 이어져요.')) + ' 준비물 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 날씨는 ' + E(C.get('wx_src_short', '일본 기상청 평년값')) + '이고, 교통·입국·면세 정보는 바뀔 수 있으니 출발 전에 확인하세요.</p></main>'
            + pdk.VIDEO_JS + tx.DATE_JS + '<div class="lb" id="lb" role="dialog" aria-label="사진 크게 보기"><button aria-label="닫기">×</button><img alt=""><p></p></div>'
            '<script>(function(){var lb=document.getElementById("lb"),im=lb.querySelector("img"),cp=lb.querySelector("p");document.querySelectorAll(".sc button.ph").forEach(function(b){b.addEventListener("click",function(){im.src=b.dataset.src;cp.textContent=b.dataset.cap;lb.classList.add("on")})});lb.addEventListener("click",function(e){if(e.target!==im)lb.classList.remove("on")});document.addEventListener("keydown",function(e){if(e.key==="Escape")lb.classList.remove("on")});'
            'var tb=document.querySelectorAll(".pt button"),pl=document.querySelectorAll(".pl");tb.forEach(function(b){b.addEventListener("click",function(){tb.forEach(function(x){x.classList.toggle("on",x===b)});pl.forEach(function(p){p.hidden=p.dataset.p!==b.dataset.p})})})})();</script>')
    head = head or ('<meta name="robots" content="noindex,nofollow">' if noindex else '<meta name="hl-index" content="1">')
    out = tpl[:ms] + body + tpl[me:]
    for kk, v in {'{{TITLE}}': E(f'{C["name"]} 여행 가이드 · 가볼만한 곳·숙소 지역·일정·월별 날씨 | 내시간에'),
                  '{{DESC}}': E(f'{C["name"]} 가볼만한 곳 {len(C["spots"])}곳과 숙소 지역 고르기, {" · ".join(C["plans"])} 일정, 월별 날씨·옷차림, ' + C.get('desc_tail', '2026년 11월 바뀐 면세 받는 법.')),
                  '{{HEAD}}': head, '{{HOME}}': '/', '<!--LD-->': tx.faq_ld(faq)}.items():
        out = out.replace(kk, v)
    others = [c['name'] for c in T['world'] if c.get('group') == city.get('group') and c['name'] != C['name']]
    m0 = next(w for w in C['wx'] if w[0] == mon)
    import importlib.util as _u4
    _G = {'오사카'}   # 가이드가 있는 도시 (일본 + 해외)
    for _fn in ('travel_cities_jp', 'travel_cities_world'):
        _s4 = _u4.spec_from_file_location(_fn, os.path.join(ROOT, 'tools', _fn + '.py')); _m4 = _u4.module_from_spec(_s4); _s4.loader.exec_module(_m4); _G |= set(_m4.CITIES)
    side = [(f'{city.get("group", "")} 다른 도시', [((f'/여행/{n}/' if n in _G else '/여행/'), n, '가이드' if n in _G else '') for n in others[:8]]), ('많이 찾는 검색어', [(f'/키워드/#/?q={k}', k, '') for v, k in kws[:6]])]
    rt = (f'<div class="bx"><h3>이번 달 {E(C["name"])} 날씨<small>{mon}월 평년</small></h3><dl class="kv"><dt>낮 최고</dt><dd>{m0[1]}°</dd><dt>밤 최저</dt><dd>{m0[2]}°</dd><dt>강수량</dt><dd>{m0[3]}mm</dd><dt>옷차림</dt><dd>{E(C["wx_tip"][mon])}</dd></dl></div>'
          + (f'<div class="bx"><h3>{E(C["name"])} 숙소</h3><dl class="kv">' + ''.join(f'<dt>{E(n)}</dt><dd>{E(fit)}</dd>' for n, _, fit, _, _ in C['areas'][:4]) + f'</dl><a class="btn agd" href="{E(tx.agoda_search(C["name"]) if C["name"] in tx.AG_CITY else agoda)}" target="_blank" rel="nofollow sponsored noopener">아고다에서 숙소 보기</a></div>' if agoda else ''))
    write(path, pdk.unify(out, '/여행/', side, rt))
