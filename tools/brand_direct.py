"""해외직구 브랜드 페이지 시안 — 첫 번째: 어그(UGG). 검색 제외(noindex)로 먼저 보여 드리고, 확인 뒤 /해외직구/브랜드/<이름>/ 으로 공개.
들어올 이유: 사이즈 바꾸기(미국→mm), 종류별 비교, 미국 어그·호주 어그 차이, 관세 계산(원산지), 정품 확인, 관리법, 영상, 사진.
아마존: 사진·가격 저장/표시 안 함(검색 링크만). 쿠팡: 파트너스 상품만(link.coupang.com)."""
import os, re, json, html, sys

E = lambda s: html.escape(str(s), quote=True)
AMZ = lambda q: 'https://www.amazon.com/s?k=' + re.sub(r'\s+', '+', q) + '&tag=naesigane-20'

UGG = {
 'name': '어그', 'en': 'UGG', 'slug': '어그',
 'types': [
  ('클래식 미니', 'Classic Mini', '발목 위까지 오는 가장 기본 부츠. 처음 사는 사람에게 무난해요.', '발목이 덮여 가장 따뜻해요', '눈·비에 약해요 (방수 스프레이 필요)', 'UGG Classic Mini II'),
  ('클래식 울트라 미니', 'Classic Ultra Mini', '복숭아뼈 아래까지 오는 짧은 부츠. 바지 위로 보여 요즘 가장 많이 찾아요.', '신고 벗기 편해요', '바지 밑단에 따라 발목이 시려요', 'UGG Classic Ultra Mini'),
  ('타스만', 'Tasman', '자수 테두리가 있는 슬리퍼형. 뒤꿈치가 막혀 있어 밖에서도 신어요.', '바닥이 고무라 외출용으로 써요', '양말 없이 신으면 땀이 차요', 'UGG Tasman'),
  ('타즈', 'Tazz', '타스만에 두꺼운 플랫폼 밑창을 붙인 모델. 키가 3~5cm 커 보여요.', '키 높이 효과', '무게가 있어요', 'UGG Tazz'),
  ('코케트·디스케트 슬리퍼', 'Coquette / Disquette', '뒤가 뚫린 털 슬리퍼. 실내·가까운 외출용이에요.', '집에서 신기 가장 편해요', '오래 걷기엔 불편해요', 'UGG Coquette'),
  ('귀마개', 'Earmuff', '양털 귀마개. 겨울 선물로 많이 사요.', '가볍고 선물용으로 좋아요', '사이즈 조절 폭이 작아요', 'UGG earmuff'),
 ],
 'w': [(5, 220), (6, 230), (7, 240), (8, 250), (9, 260), (10, 270), (11, 280)],
 'm': [(7, 250), (8, 260), (9, 270), (10, 280), (11, 290), (12, 300), (13, 310)],
 'vids': [['ThaHachbPfE', '어그 종류별 완전 분석 · 타즈 vs 타스만 vs 클래식', 123575, 'haeyoo 해유', '12:17'],
          ['uot9dTZhejE', '어그 타스만 장단점 리뷰 · 코디 및 사이즈 추천', 46450, '키모프 KIMOFF', '4:22'],
          ['vWHg1_CXvdo', '남자 어그부츠 리뷰 (사이즈·착용감)', 116192, '핏더사이즈', '11:23'],
          ['gj242LHk1WY', '미국 어그, 호주 어그 뭐가 다른 걸까', 39728, '자유로운 자유네', '3:38'],
          ['d1N7JdMsJfE', '어그 종류별 추천, 장단점·사이즈·싸게 사는 법', 30776, '매일사는여자 가비', '20:08']],
}

CSS = ('.bdt{width:100%;border-collapse:collapse;font-size:14.5px;margin:6px 0}.bdt th,.bdt td{padding:9px 10px;border-bottom:1px solid #33333f;text-align:left;vertical-align:top}'
       '.bdt th{color:#bdbdcf;font-weight:400;font-size:13px;white-space:nowrap}.bdt td b{font-weight:500;color:#f6f6fa}.bdt .n{text-align:right;white-space:nowrap}'
       '.tw{overflow-x:auto}.bfig{margin:0 0 14px;border-radius:16px;overflow:hidden;position:relative}.bfig img{width:100%;height:300px;object-fit:cover;display:block}'
       '.bfig figcaption{position:absolute;right:10px;bottom:8px;font-size:11.5px;background:rgba(0,0,0,.55);color:#e6e6f0;padding:2px 8px;border-radius:6px}.bfig a{color:#e6e6f0}'
       '.calc{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px;margin:8px 0}.calc label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:#bdbdcf}'
       '.calc input,.calc select{height:40px;border:1px solid #33333f;border-radius:10px;background:#17171f;color:#f6f6fa;padding:0 10px;font:inherit;font-size:15px}'
       '.cres{margin-top:10px;padding:12px 14px;border-radius:12px;background:#24242f;font-size:15px;line-height:1.7}.cres b{color:#ff5c6c;font-weight:500}'
       '.tps{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}.tp{background:#1c1c26;border:1px solid #33333f;border-radius:14px;padding:14px}'
       '.tp h3{margin:0 0 4px;font-size:16.5px;font-weight:500}.tp h3 small{color:#bdbdcf;font-weight:400;font-size:12.5px;margin-left:6px}.tp p{margin:4px 0;font-size:14px;line-height:1.6}'
       '.tp .pl{color:#5fd4c4}.tp .mi{color:#ffb0c8}.tp .vol{font-size:12.5px;color:#bdbdcf}.tp a.go{display:inline-block;margin-top:8px;font-size:13.5px;padding:6px 12px;border-radius:9px;background:#2c2a45;color:#f6f6fa;text-decoration:none}'
       '.ck li{margin:0 0 8px;line-height:1.6}.kw2 a small{margin-left:4px;color:#bdbdcf}')


def build(ROOT, write, path, kwA, pool=None):
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py'))
    pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    B = UGG
    vol = lambda k: (kwA.get(k) or [0])[0] if isinstance((kwA.get(k) or [0])[0], int) else 0
    ph = pdk.photo(ROOT, 'b:' + B['name'])
    kws = sorted([(v[0], k) for k, v in kwA.items() if k.startswith(B['name']) and isinstance(v[0], int) and v[0] >= 200 and not re.search('어그로|어그리|어그레', k)], reverse=True)[:30]
    tvol = {'클래식 미니': vol('어그클래식미니'), '클래식 울트라 미니': vol('어그울트라미니'), '타스만': vol('어그타스만'), '타즈': vol('어그타즈'), '코케트·디스케트 슬리퍼': vol('어그슬리퍼'), '귀마개': vol('어그귀마개')}
    # 쿠팡 파트너스 상품 (이름에 어그가 들어간 것, 털부츠 '어그부츠' 같은 일반 이름은 빼기 어려워 브랜드 표기 'UGG' 우선)
    cp = []
    for x in (pool or []):
        n = x.get('n', '')
        if re.search(r'\bUGG\b|어그\s*오스트레일리아|어그\(UGG\)', n, re.I) and str(x.get('l', '')).startswith('https://link.coupang.com/'):
            cp.append(x)
    cp = cp[:8]
    tps = ''.join(f'<article class="tp" id="t{i}"><h3>{E(k)}<small>{E(en)}</small></h3><p>{E(d)}</p><p class="pl">좋은 점 · {E(g)}</p><p class="mi">아쉬운 점 · {E(b)}</p>'
                  + (f'<p class="vol">네이버 한 달 검색 {tvol[k]:,}회</p>' if tvol.get(k) else '')
                  + f'<a class="go" href="{E(AMZ(q))}" target="_blank" rel="nofollow sponsored noopener">아마존에서 {E(k)} 보기 ↗</a></article>' for i, (k, en, d, g, b, q) in enumerate(B['types']))
    size_rows = ''.join(f'<tr><td>US 여성 {u}</td><td class="n">{mm}mm</td><td>' + (f'US 남성 {u - 2}' if u - 2 >= 4 else '-') + '</td></tr>' for u, mm in B['w'])
    msize_rows = ''.join(f'<tr><td>US 남성 {u}</td><td class="n">{mm}mm</td></tr>' for u, mm in B['m'])
    vids = B['vids']
    faq = [('어그 사이즈는 어떻게 골라요?', '어그 클래식 라인은 반 사이즈가 없어요. 평소 신는 사이즈가 반 사이즈(예: 245mm)라면 한 치수 작게(240mm, US 여성 7) 고르는 게 일반적이에요. 양털이 신을수록 눌려 조금 커지기 때문이에요. 타스만·슬리퍼는 정사이즈로 많이 신어요.'),
           ('어그 남자 사이즈와 여자 사이즈는 어떻게 달라요?', '같은 발 길이라도 US 남성 사이즈 숫자가 여성보다 2 작아요. 예를 들어 260mm는 US 여성 9, US 남성 8이에요. 아마존에서는 Women/Men 표시를 꼭 확인하세요.'),
           ('미국 어그랑 호주 어그는 뭐가 달라요?', '우리가 아는 UGG 브랜드는 미국 회사(데커스 브랜즈)가 상표를 가진 브랜드예요. 호주에서는 어그(ugg)가 양털 부츠를 부르는 보통 이름이라, 여러 호주 회사가 각자 만든 양털 부츠를 어그라고 팔아요. 이름은 같아도 다른 회사 제품이에요.'),
           ('어그 직구하면 관세가 붙어요?', '미국에서 보내는 물건은 물건값(배송비 포함 기준은 아래 계산 참고) 200달러까지 관세·부가세가 없어요. 200달러를 넘으면 신발은 관세와 부가세가 붙어요. 어그는 대부분 중국·베트남 등에서 만들어서, 미국산에만 주는 한미 FTA 관세 0%를 받기 어려워요.'),
           ('정품인지 어떻게 확인해요?', '아마존에서는 판매자가 Amazon.com 또는 UGG 공식 스토어인지 먼저 보세요. 정품 안쪽에는 보안 라벨(QR 코드·홀로그램)이 붙어 있어요. 너무 싼 값, 처음 보는 판매자, 리뷰가 거의 없는 상품은 피하세요.'),
           ('어그는 물빨래해도 돼요?', '물에 담가 빨면 가죽(스웨이드)이 뻣뻣해지고 얼룩이 생기기 쉬워요. 겉은 스웨이드 전용 솔과 클리너로 닦고, 처음 신기 전에 방수 스프레이를 뿌려 두면 눈·비 얼룩을 줄일 수 있어요.'),
           ('타스만과 타즈 중 뭐가 나아요?', '타스만은 밑창이 얇아 가볍고 편하고, 타즈는 두꺼운 플랫폼이라 키가 커 보이지만 무게가 있어요. 오래 걷는다면 타스만, 코디가 중요하면 타즈를 많이 골라요.')]
    calc_js = ('<script>(function(){var u=document.getElementById("cu"),r=document.getElementById("cr"),o=document.getElementById("co"),x=document.getElementById("cx"),t=document.getElementById("ct");'
               'function f(){var usd=+u.value||0,rate=+r.value||0,us=o.value==="us";var won=usd*rate;var free=usd<=200;var duty=free||us?0:won*0.13;var vat=free?0:(won+duty)*0.1;'
               't.innerHTML=free?"<b>"+Math.round(won).toLocaleString()+"원</b> · 200달러 이하라 관세·부가세 없음":"상품값 "+Math.round(won).toLocaleString()+"원 + 관세 "+Math.round(duty).toLocaleString()+"원 + 부가세 "+Math.round(vat).toLocaleString()+"원 = <b>"+Math.round(won+duty+vat).toLocaleString()+"원</b>"+(us?" (미국산 FTA 관세 0%)":"")}'
               '[u,r,o].forEach(function(e){e.oninput=f;e.onchange=f});f()})()</script>')
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read().replace('</style>', pdk.RECO_CSS + CSS + pdk.VIDEO_CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    fig = (f'<figure class="bfig"><img src="{E(ph["i"])}" alt="어그 양털 부츠" referrerpolicy="no-referrer"><figcaption><a href="{E(ph["u"])}" target="_blank" rel="noopener">사진 {E(ph["cr"])}</a></figcaption></figure>' if ph else '')
    kp = (f'<div class="kp4"><div><b>{vol("어그"):,}</b><span>\'어그\' 한 달 검색</span></div><div><b>{vol("어그사이즈") + vol("어그타스만사이즈") + vol("어그부츠사이즈"):,}</b><span>사이즈 검색 (한 달)</span></div>'
          f'<div><b>200달러</b><span>미국발 면세 한도</span></div><div><b>{len(B["types"])}가지</b><span>종류 비교</span></div></div>')
    body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <a href="/아마존/">해외직구</a> › <span>어그</span></nav>'
            + fig +
            f'<section class="bh"><h1>어그(UGG) 사이즈표·종류 비교·직구 관세<br>타스만·울트라 미니·슬리퍼 고르는 법</h1>'
            '<p>어그를 사기 전에 헷갈리는 것만 모았어요. 미국 사이즈를 mm로 바꾼 표, 종류별 장단점, 미국 어그와 호주 어그 차이, 직구할 때 관세가 얼마 붙는지 계산까지 이 페이지에서 끝내고 가세요.</p>'
            + kp + '</section>'
            '<section class="rs" id="size"><h2>어그 사이즈표 (미국 사이즈 → mm)</h2><p class="s">아마존·미국 사이트는 US 사이즈로 팔아요. 같은 발이라도 여성과 남성 숫자가 달라요.</p>'
            f'<div class="tw"><table class="bdt"><thead><tr><th>여성 사이즈</th><th class="n">발 길이</th><th>같은 길이 남성</th></tr></thead><tbody>{size_rows}</tbody></table></div>'
            f'<div class="tw"><table class="bdt"><thead><tr><th>남성 사이즈</th><th class="n">발 길이</th></tr></thead><tbody>{msize_rows}</tbody></table></div>'
            '<h3>사이즈 고르는 요령</h3><ul class="ck"><li><b>반 사이즈는 한 치수 작게:</b> 클래식 라인은 반 사이즈가 없어요. 245mm라면 240mm(US 여성 7)를 많이 골라요. 양털이 눌리면서 조금 커져요.</li>'
            '<li><b>양말을 신을 거라면 정사이즈:</b> 두꺼운 양말을 신는다면 평소 사이즈 그대로가 편해요.</li><li><b>발볼이 넓다면:</b> 타스만·슬리퍼는 발볼 여유가 적은 편이라 정사이즈를 추천해요.</li>'
            '<li><b>아이 사이즈:</b> Toddler·Kids(Big Kids) 표기가 따로 있어요. 아이는 발이 금방 자라니 5~10mm 여유 있게 고르세요.</li></ul></section>'
            f'<section class="rs" id="types"><h2>어그 종류별 비교 · 어떤 게 맞을까</h2><p class="s">많이 찾는 6가지예요. 검색 수는 네이버 한 달 기준이에요.</p><div class="tps">{tps}</div></section>'
            '<section class="rs" id="vs"><h2>미국 어그 vs 호주 어그, 뭐가 달라요?</h2>'
            '<div class="gd"><p><b>UGG(어그)</b>는 미국 회사 데커스 브랜즈(Deckers Brands)가 상표를 가진 브랜드예요. 한국·미국·유럽 매장과 아마존의 UGG 공식 스토어에서 파는 게 이 제품이에요.</p>'
            '<p>호주에서는 <b>ugg</b>가 양털 부츠를 부르는 보통 이름이라, 여러 호주 회사가 자기 양털 부츠를 어그라고 불러요. 그래서 \'호주 어그\'는 한 회사가 아니라 여러 회사 제품이에요. 호주산 양털·호주 생산을 내세우는 곳이 많아요.</p>'
            '<table class="bdt"><thead><tr><th></th><th>미국 UGG</th><th>호주 어그(여러 회사)</th></tr></thead><tbody>'
            '<tr><td>만든 곳</td><td>주로 중국·베트남 등</td><td>회사마다 다름 (호주 생산 내세우는 곳 많음)</td></tr>'
            '<tr><td>사는 곳</td><td>국내 매장, 아마존 공식 스토어</td><td>각 회사 홈페이지, 호주 직구</td></tr>'
            '<tr><td>디자인</td><td>타스만·울트라 미니 등 유행 모델</td><td>클래식 부츠 위주</td></tr>'
            '<tr><td>A/S·반품</td><td>국내 매장 기준 확인 쉬움</td><td>해외 반품이라 배송비가 커요</td></tr></tbody></table></div></section>'
            '<section class="rs" id="tax"><h2>어그 직구 관세 계산</h2><p class="s">미국에서 사면 200달러까지 관세·부가세가 없어요. 넘으면 신발 관세 13%와 부가세 10%가 붙어요 (원산지가 미국이면 FTA로 관세 0%).</p>'
            '<div class="calc"><label>상품값 (달러)<input id="cu" type="number" inputmode="decimal" value="140" min="0"></label><label>환율 (원/달러)<input id="cr" type="number" inputmode="decimal" value="1450"></label>'
            '<label>원산지<select id="co"><option value="etc">중국·베트남 등 (대부분)</option><option value="us">미국</option></select></label></div><div class="cres" id="ct"></div>'
            '<ul class="ck"><li><b>200달러는 물건값 기준이에요.</b> 미국 안에서 드는 세금·배송비가 붙으면 넘을 수 있으니 결제 화면의 합계를 보세요.</li><li><b>같은 날 따로 시켜도 합쳐질 수 있어요.</b> 같은 날 한국에 들어오는 물건은 합쳐서 세금을 매길 수 있어요.</li>'
            '<li><b>원산지는 상품 상세의 \'Country of Origin\'</b> 또는 신발 안쪽 라벨에서 확인해요. 정확한 세율은 관세청 \'관세 계산\'에서 다시 확인하세요.</li></ul></section>'
            '<section class="rs" id="real"><h2>어그 정품 확인하는 법</h2><ul class="ck"><li><b>판매자 확인:</b> 아마존에서는 \'Ships from Amazon, Sold by Amazon\' 또는 UGG 공식 스토어인지 보세요.</li>'
            '<li><b>보안 라벨:</b> 정품 안쪽에는 QR 코드·홀로그램이 있는 라벨이 붙어 있어요.</li><li><b>값이 너무 싸면 의심:</b> 정가의 절반 아래, 처음 보는 판매자, 리뷰가 거의 없는 상품은 피하세요.</li>'
            '<li><b>바닥·박음질:</b> 정품 밑창에는 UGG 로고가 깔끔하게 찍혀 있고, 털이 고르게 촘촘해요.</li></ul></section>'
            '<section class="rs" id="care"><h2>어그 관리법 · 오래 신는 법</h2><ul class="ck"><li><b>처음 신기 전 방수 스프레이:</b> 스웨이드는 물에 약해요. 2~3번 얇게 뿌리고 말리세요.</li>'
            '<li><b>얼룩은 스웨이드 솔로:</b> 마른 상태에서 결 방향으로 솔질하고, 진한 얼룩은 스웨이드 전용 클리너를 써요.</li><li><b>물빨래는 피하기:</b> 젖으면 그늘에서 신문지를 넣어 말리세요. 드라이어·난로 앞은 가죽이 줄어요.</li>'
            '<li><b>보관:</b> 여름엔 신문지를 넣어 모양을 잡고, 습기 없는 곳에 두세요.</li></ul></section>'
            '<section class="rs" id="v"><h2>▶ 어그 영상 5개 · 종류 비교·사이즈 후기</h2><p class="s">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>'
            + pdk.video_cards(vids, '어그') + '<p class="s">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요. 조회수와 광고 수익은 원래 채널로 가요.</p></section>'
            + ('<section class="rs" id="buy"><h2>쿠팡에서 바로 사기</h2><div class="tps">' + ''.join(f'<a class="tp" href="{E(x["l"])}" target="_blank" rel="sponsored nofollow noopener"><p>{E(x["n"])}</p><p><b style="color:#ff5c6c;font-weight:500">{int(x["p"]):,}원</b></p></a>' for x in cp) + '</div></section>' if cp else '')
            + '<section class="rs" id="where"><h2>어디서 사면 좋을까</h2><table class="bdt"><thead><tr><th></th><th>좋은 점</th><th>확인할 것</th></tr></thead><tbody>'
            '<tr><td>국내 매장·쿠팡</td><td>사이즈 교환이 쉬워요, 빨리 와요</td><td>가격이 직구보다 비쌀 때가 많아요</td></tr>'
            '<tr><td>아마존 (미국)</td><td>세일 때 싸요, 종류가 많아요</td><td>200달러 넘으면 세금, 반품 배송비</td></tr>'
            '<tr><td>호주 직구</td><td>호주 양털·호주 생산 제품</td><td>미국 UGG와 다른 회사 제품, 배송이 길어요</td></tr></tbody></table>'
            f'<p><a class="go" style="display:inline-block;padding:8px 14px;border-radius:10px;background:#2c2a45;color:#f6f6fa;text-decoration:none" href="{E(AMZ("UGG"))}" target="_blank" rel="nofollow sponsored noopener">아마존 UGG 전체 보기 ↗ (새 창)</a></p></section>'
            + (f'<section class="rs" id="kw"><h2>어그 관련 많이 찾는 검색어</h2><p class="s">네이버 한 달 검색 수예요.</p><div class="kw2">' + ''.join(f'<a href="/키워드/#/?q={E(k)}">{E(k)}<small>{v:,}</small></a>' for v, k in kws) + '</div></section>' if kws else '')
            + '<section class="rs faq" id="f"><h2>어그 자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
            + (pdk.credits_html([('어그 부츠', ph)]) if ph else '')
            + '<p class="disc">아마존 링크는 아마존 어소시에이트, 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로 일정액의 수수료를 받을 수 있어요. 가격·세율·환율은 바뀔 수 있으니 결제 전에 꼭 확인하세요.</p></main>'
            + calc_js)
    out = tpl[:ms] + body + tpl[me:]
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}, ensure_ascii=False)
    for kk, v in {'{{TITLE}}': E('어그 사이즈표·종류 비교(타스만·울트라 미니)·직구 관세 계산 | 내시간에'),
                  '{{DESC}}': E('어그(UGG) 미국 사이즈를 mm로 바꾼 표, 타스만·타즈·울트라 미니·슬리퍼 비교, 미국 어그와 호주 어그 차이, 직구 관세 계산, 정품 확인법까지.'),
                  '{{HEAD}}': '<meta name="robots" content="noindex,nofollow">', '{{HOME}}': '/', '<!--LD-->': f'<script type="application/ld+json">{ld}</script>'}.items():
        out = out.replace(kk, v)
    out = out.replace('</body>', pdk.VIDEO_JS + '</body>', 1)
    side = [('어그 종류', [(f'#t{i}', t[0], f'{tvol[t[0]]:,}' if tvol.get(t[0]) else '') for i, t in enumerate(B['types'])]),
            ('다른 브랜드 (준비 중)', [('/아마존/', '노스페이스', ''), ('/아마존/', '뉴발란스', ''), ('/아마존/', '폴로 랄프로렌', '')])]
    rt = ('<div class="bx"><h3>사이즈 바로 보기</h3><dl class="kv"><dt>230mm</dt><dd>US 여성 6</dd><dt>240mm</dt><dd>US 여성 7</dd><dt>250mm</dt><dd>US 여성 8 · 남성 7</dd><dt>260mm</dt><dd>US 여성 9 · 남성 8</dd><dt>270mm</dt><dd>US 남성 9</dd></dl><a class="btn" href="#size">사이즈표 전체</a></div>'
          '<div class="bx"><h3>직구 세금</h3><dl class="kv"><dt>200달러 이하</dt><dd>관세·부가세 없음</dd><dt>200달러 넘으면</dt><dd>관세 13% + 부가세 10%</dd></dl><a class="btn" href="#tax">관세 계산하기</a></div>')
    write(path, pdk.unify(out, '/아마존/', side, rt))
    return len(cp)
