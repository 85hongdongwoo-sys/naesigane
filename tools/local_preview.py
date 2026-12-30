"""우리동네 업체 허브 시안 (다크·Agoda식) → /preview/local/ (noindex). _site 안의 실제 페이지 목록으로 만들어요."""
import json, os, re, html
E = lambda s: html.escape(str(s), quote=True)

GROUPS = [
    ('지금 급한 일', [('보일러-고장', '♨', '보일러 고장', '온수·난방이 안 될 때'), ('수도-동파', '❄', '수도 동파', '물이 안 나올 때'), ('하수구-막힘', '⤓', '하수구 막힘', '싱크대·변기·배수구'),
                    ('누수-탐지', '💧', '누수 탐지', '아랫집에서 물이 샌대요'), ('열쇠-도어락', '🔑', '열쇠·도어락', '문이 안 열릴 때'), ('전기-고장', '⚡', '정전·전기 고장', '차단기가 계속 내려가요'), ('유리-파손', '🪟', '유리·창문 파손', '깨진 유리 교체')]),
    ('집 고치기', [('에어컨-고장', '❄︎', '에어컨 고장·청소', ''), ('가전-수리', '🔌', '가전 수리', ''), ('수전-교체', '🚰', '수전·싱크대 교체', ''), ('창호-샷시', '🪟', '창호·샷시', ''), ('집수리', '🔨', '집수리', ''), ('방수', '☂︎', '옥상·외벽 방수', '')]),
    ('청소·정리', [('입주청소', '🧽', '입주·이사청소', ''), ('줄눈-탄성코트', '🧱', '줄눈·탄성코트', ''), ('유품정리', '📦', '유품정리·특수청소', ''), ('폐기물-철거', '🚛', '폐기물·철거', ''), ('방역-해충', '🐜', '방역·해충', '')]),
    ('차·반려동물·약국', [('타이어-출동', '🛞', '타이어·출동', ''), ('동물병원', '🐾', '동물병원', ''), ('약국', '💊', '약국', '')]),
    ('가게 운영', [('사다리차', '🪜', '사다리차', ''), ('셔터-자동문', '🚪', '셔터·자동문 수리', ''), ('업소용-냉장고', '🧊', '업소용 냉장고', ''), ('간판-수리', '💡', '간판 수리', ''), ('팝업-인테리어', '🛋', '팝업 인테리어', '')]),
]
SIDO = {'서울특별시': '서울', '부산광역시': '부산', '대구광역시': '대구', '인천광역시': '인천', '광주광역시': '광주', '대전광역시': '대전', '울산광역시': '울산', '세종특별자치시': '세종', '경기도': '경기',
        '강원특별자치도': '강원', '충청북도': '충북', '충청남도': '충남', '전북특별자치도': '전북', '전라남도': '전남', '전남광주통합특별시': '전남광주', '경상북도': '경북', '경상남도': '경남', '제주특별자치도': '제주'}
CSS = """
.lh{position:relative;border-radius:20px;overflow:hidden;min-height:330px;display:flex;align-items:flex-end;margin-top:6px}
.lh>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.lh:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(17,17,22,.1),rgba(17,17,22,.93) 70%)}
.lh .tx{position:relative;z-index:1;padding:24px;width:100%}.lh h1{font-size:clamp(28px,4.5vw,42px);font-weight:500;line-height:1.2}.lh p{color:#eeeef6;margin-top:6px;font-size:16px}
.fd{display:grid;grid-template-columns:1.2fr 1fr 1fr auto;gap:8px;margin-top:14px;background:rgba(23,23,31,.92);border:1px solid #4a4678;border-radius:16px;padding:10px}
.fd label{display:flex;flex-direction:column;font-size:12.5px;color:var(--mute);gap:2px}.fd select{height:44px;border-radius:10px;border:1px solid var(--line);background:var(--bg2);color:var(--ink);font:inherit;font-size:16px;padding:0 10px}
.fd button{height:44px;align-self:end;padding:0 22px;border-radius:10px;background:#3b3866;border:1px solid #56528f;font-size:16px}
.ur{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}.uc{background:linear-gradient(160deg,#2a1f3a,#1b1633);border:1px solid #4a3866;border-radius:16px;padding:14px 12px;text-align:center}
.uc i{font-style:normal;font-size:30px;display:block}.uc{padding:0 0 12px;overflow:hidden}.uc img.uph{width:100%;height:96px;object-fit:cover;margin-bottom:8px}.uc i{padding-top:14px}.uc b,.uc span,.uc small{padding:0 10px}.gc img.gph{width:44px;height:44px;border-radius:10px;object-fit:cover;flex:none}
.pcr{margin-top:18px;font-size:13px;color:var(--mute)}.pcr ul{margin-top:6px;padding-left:16px}.pcr a{color:var(--mute);text-decoration:underline}.uc b{display:block;font-size:16.5px;font-weight:500;margin-top:6px;word-break:keep-all}.uc span{font-size:13.5px;color:var(--sub);display:block;word-break:keep-all}.uc small{display:block;margin-top:6px;font-size:12.5px;color:#ffc9a8}
.gc{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px}.gc a{display:flex;gap:10px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.gc i{font-style:normal;font-size:24px;width:30px;text-align:center}.gc b{font-size:16px;font-weight:500;display:block}.gc small{font-size:13px;color:var(--mute)}
.sd{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px}.sd a{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;text-align:center}.sd b{display:block;font-size:17px;font-weight:500}.sd small{color:var(--mute);font-size:13px}
.tl{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px}.tl a{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}.tl b{display:block;font-size:16.5px;font-weight:500}.tl span{font-size:14.5px;color:var(--sub)}
.stp{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.stp div{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px}.stp b{display:block;font-size:16px;font-weight:500;margin-bottom:4px}.stp p{font-size:14.5px;color:var(--sub)}
.rs{scroll-margin-top:170px}
@media(max-width:860px){.tl,.stp{grid-template-columns:repeat(2,minmax(0,1fr))}.fd{grid-template-columns:1fr 1fr}.fd label:first-child{grid-column:span 2}.fd button{grid-column:span 2}}
@media(max-width:600px){.ur{grid-template-columns:repeat(2,minmax(0,1fr))}.tl,.stp{grid-template-columns:1fr}}
"""

def build(ROOT, OUT, write, path, kwA):
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py')); pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read().replace('</style>', pdk.RECO_CSS + CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    G = os.path.join(OUT, '안내')
    regs = {}
    for _, items in GROUPS:
        for k, *_ in items:
            d = os.path.join(G, k)
            regs[k] = sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x))) if os.path.isdir(d) else []
    allr = sorted({r for v in regs.values() for r in v})
    sido = {}
    for r in allr:
        s = r.split('-')[0]
        sido.setdefault(s, []).append(r)
    vol = lambda k: (kwA.get(k) or [0])[0]
    PH = lambda k: pdk.photo(ROOT, 't:' + k)
    used = []
    def pic(k, ic):
        p = PH(k)
        if p:
            used.append((k.replace('-', ' '), p)); return f'<img class="uph" src="{E(p["i"])}" alt="" loading="lazy" referrerpolicy="no-referrer">'
        return f'<i>{ic}</i>'
    urgent = ''.join(f'<a class="uc" href="/안내/{E(k)}/">{pic(k, ic)}<b>{E(n)}</b><span>{E(d)}</span><small>{len(regs[k])}개 지역' + (f' · 월 {vv:,}번 검색' if (vv := max(vol(n.split("·")[0].replace(" ", "")), vol(k.replace("-", "")))) else '') + '</small></a>' for k, ic, n, d in GROUPS[0][1])
    groups = ''.join(f'<section class="rs"><h2>{E(g)}</h2><div class="gc">' + ''.join(f'<a href="/안내/{E(k)}/">' + (f'<img class="gph" src="{E(PH(k)["i"])}" alt="" loading="lazy" referrerpolicy="no-referrer">' if PH(k) else f'<i>{ic}</i>') + f'<span><b>{E(n)}</b><small>{len(regs[k])}개 지역</small></span></a>' for k, ic, n, _ in items) + '</div></section>' for g, items in GROUPS[1:])
    other = ('<section class="rs"><h2>병원·전문가·맛집</h2><div class="gc">'
             + ''.join(f'<a href="{E(h)}"><i>{ic}</i><span><b>{E(n)}</b><small>{E(s)}</small></span></a>' for h, ic, n, s in [('/병원/', '🏥', '동네 병원', '진료과별·야간'), ('/전문가/', '⚖', '세무·법률 전문가', '세무사·변호사·법무사'), ('/자동차정비/', '🚗', '자동차 정비', '시군구별 정비소'), ('/음식점/', '🍽', '동네 맛집', '단체 예약·포장'), ('/착한가격업소/', '🏷', '착한가격 가게', '공공 지정 저렴한 가게'), ('/아파트/', '🏢', '우리 아파트', '난방 방식·지은 해')]) + '</div></section>')
    sd = ''.join(f'<a href="#r-{E(s)}"><b>{E(SIDO.get(s, s))}</b><small>{len(v)}개 지역</small></a>' for s, v in sorted(sido.items(), key=lambda kv: -len(kv[1])))
    opts_k = ''.join(f'<option value="{E(k)}">{E(n)}</option>' for _, items in GROUPS for k, _, n, _ in items)
    opts_s = ''.join(f'<option value="{E(s)}">{E(SIDO.get(s, s))}</option>' for s in sorted(sido, key=lambda s: -len(sido[s])))
    kws = sorted([(vol(k), k) for k in ['하수구막힘', '보일러고장', '누수탐지', '변기막힘', '싱크대막힘', '열쇠', '도어락', '입주청소', '이사청소', '줄눈시공', '탄성코트', '에어컨청소', '방역', '유품정리', '폐기물처리', '샷시교체', '방수공사', '수도동파', '정전', '타이어펑크']], reverse=True)
    faq = [('업체 정보는 어디서 가져와요?', '소상공인시장진흥공단 상가정보 같은 공공데이터를 바탕으로 모았어요. 실제와 다를 수 있으니 전화로 먼저 확인하세요. 틀린 정보는 정보 수정·삭제 요청으로 알려 주세요.'),
           ('밤이나 주말에도 부를 수 있어요?', '업체마다 달라요. 급할 땐 \'밤·주말 문 연 곳\' 안내를 먼저 보고, 전화로 출장 가능 시간을 물어보세요.'),
           ('부르기 전에 혼자 해 볼 수 있는 게 있어요?', '업종 페이지마다 \'업체 부르기 전에 5분\' 순서가 있어요. 보일러는 전원을 껐다 켜기, 하수구는 뚫어뻥·배수구 청소처럼 혼자 먼저 해 볼 수 있는 방법과 필요한 물건을 정리했어요.'),
           ('아파트에 살면 어디에 먼저 연락해요?', '지역·중앙난방 아파트는 보일러·배관 고장 때 관리사무소가 먼저예요. 우리 아파트 페이지에서 난방 방식과 지은 해를 확인할 수 있어요.')]
    js_regs = json.dumps({k: v for k, v in regs.items()}, ensure_ascii=False, separators=(',', ':'))
    body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <span>우리동네 업체</span></nav>'
            '<section class="lh"><img src="' + E((pdk.photo(ROOT, 's:local') or {}).get('i', '/img/scene/local.webp')) + '" alt="" referrerpolicy="no-referrer"><div class="tx"><h1>우리동네 업체<br>급할 때 바로 전화</h1><p>보일러·하수구·누수·열쇠부터 청소·집수리까지, 전국 ' + str(len(allr)) + '개 시군구 업체를 업종과 동네로 찾아요.</p>'
            f'<form class="fd" id="fd"><label>무슨 일이에요?<select id="fk">{opts_k}</select></label><label>시·도<select id="fs">{opts_s}</select></label><label>시·군·구<select id="fg"></select></label><button type="submit">업체 찾기</button></form></div></section>'
            '<nav class="toc" aria-label="이 페이지 목차"><a href="#u">지금 급한 일</a><a href="#g">업종 전체</a><a href="#r">지역별</a><a href="#b">부르기 전에</a><a href="#t">도구</a><a href="#f">자주 묻는 질문</a></nav>'
            f'<section class="rs" id="u"><h2>지금 급한 일</h2><p class="s">누르면 지역을 고르고, 업체 전화번호와 혼자 먼저 해 볼 일이 나와요.</p><div class="ur">{urgent}</div></section>'
            f'<div id="g">{groups}{other}</div>'
            f'<section class="rs" id="r"><h2>지역별로 찾기</h2><p class="s">시·도를 누르면 업체 찾기 칸이 그 지역으로 바뀌어요.</p><div class="sd">{sd}</div></section>'
            '<section class="rs" id="b"><h2>업체 부르기 전에 꼭 할 일</h2><div class="stp"><div><b>1. 안전부터</b><p>가스 냄새가 나면 스위치를 만지지 말고 밸브를 잠근 뒤 밖으로 나가 119나 도시가스 회사에 알려요.</p></div><div><b>2. 증상 적기</b><p>에러 번호, 언제부터, 어디서 물이 새는지 사진을 찍어 두면 전화 상담이 빨라요.</p></div><div><b>3. 두세 곳 비교</b><p>출장비와 기본 작업비가 업체마다 달라요. 같은 증상으로 두세 곳에 물어보세요.</p></div><div><b>4. 아파트라면</b><p>관리사무소에 먼저 연락하면 공용 배관 문제인지 알려 줘요.</p></div></div></section>'
            '<section class="rs" id="t"><h2>급할 때 쓰는 도구</h2><div class="tl"><a href="/정보/지금-문-연-가까운-곳-찾기/"><b>밤·주말 문 연 곳</b><span>병원·약국·업체 순서</span></a><a href="/진단/"><b>자가진단</b><span>증상을 고르면 할 일을 알려 줘요</span></a><a href="/연락처카드/"><b>비상 연락처 카드</b><span>가스·수도·전기 번호 한 장</span></a><a href="/정보/겨울-집-점검/"><b>겨울 집 점검</b><span>동파·결로 체크리스트</span></a><a href="/고치기/보일러-에러코드/"><b>보일러 에러코드</b><span>부르기 전에 원인부터</span></a><a href="/말로-찾기/"><b>말로 찾기</b><span>"보일러 고장, 송도동" 말하면 연결</span></a></div></section>'
            + '<section class="rs"><h2>사람들이 많이 찾는 동네 업체 검색어</h2><p class="s">네이버 한 달 검색 수예요.</p><div class="kw2">' + ''.join(f'<a href="/키워드/#/?q={E(k)}">{E(k)}<small>{v:,}</small></a>' for v, k in kws if v) + '</div></section>'
            + '<section class="rs faq" id="f"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
            + pdk.credits_html(used + ([('맨 위 사진', pdk.photo(ROOT, 's:local'))] if pdk.photo(ROOT, 's:local') else []))
            + '<p class="disc">업체 정보는 공공데이터를 바탕으로 하며 실제와 다를 수 있어요. 일부 링크는 쿠팡 파트너스 등 제휴 링크예요.</p></main>'
            f'<script>(function(){{var R={js_regs},SN={json.dumps(SIDO, ensure_ascii=False)},fk=document.getElementById("fk"),fs=document.getElementById("fs"),fg=document.getElementById("fg");'
            'function fill(){var rs=(R[fk.value]||[]).filter(function(r){return r.indexOf(fs.value+"-")===0});fg.innerHTML=rs.map(function(r){return "<option value=\\""+r+"\\">"+r.slice(fs.value.length+1).replace(/-/g," ")+"</option>"}).join("")||"<option value=\\"\\">이 지역은 준비 중</option>"}'
            'fk.onchange=fill;fs.onchange=fill;fill();document.querySelectorAll(".sd a").forEach(function(a){a.onclick=function(e){e.preventDefault();fs.value=a.getAttribute("href").slice(3);fill();document.getElementById("fd").scrollIntoView({block:"center"})}});'
            'document.getElementById("fd").onsubmit=function(e){e.preventDefault();location.href="/안내/"+fk.value+"/"+(fg.value?fg.value+"/":"")}})();</script>')
    out = tpl[:ms] + body + tpl[me:]
    for kk, v in {'{{TITLE}}': '우리동네 업체 - 보일러·하수구·누수·열쇠 급할 때 바로 전화 | 내시간에', '{{DESC}}': '전국 시군구 동네 업체를 업종과 동네로 찾아 바로 전화하세요.',
                  '{{HEAD}}': '<meta name="robots" content="noindex,nofollow">', '{{HOME}}': '/', '<!--LD-->': ''}.items():
        out = out.replace(kk, v)
    side = [('지금 급한 일', [(f'/안내/{k}/', n, str(len(regs[k]))) for k, _, n, _ in GROUPS[0][1]]), ('지역', [(f'#r', SIDO.get(x, x), str(len(v))) for x, v in sorted(sido.items(), key=lambda kv: -len(kv[1]))[:10]])]
    rt = ('<div class="bx"><h3>비상 연락처</h3><div class="tel"><a href="tel:119">화재·구조·응급<b>119</b></a><a href="tel:1544-4500">가스 사고 (한국가스안전공사)<b>1544-4500</b></a><a href="tel:123">정전 (한국전력)<b>123</b></a><a href="tel:121">수도 고장·단수<b>121</b></a></div></div>'
          '<div class="bx"><h3>밤·주말에 급하면</h3><dl class="kv"><dt>응급실</dt><dd><a href="https://www.e-gen.or.kr/" target="_blank" rel="noopener">응급의료포털 e-gen</a></dd><dt>약국</dt><dd><a href="https://www.pharm114.or.kr/" target="_blank" rel="noopener">휴일지킴이 약국</a></dd><dt>업체</dt><dd><a href="/정보/지금-문-연-가까운-곳-찾기/">문 연 곳 찾는 순서</a></dd></dl></div>')
    write(path, pdk.unify(out, '/우리동네/', side, rt))
    return len(allr)
