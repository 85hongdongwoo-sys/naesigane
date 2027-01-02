"""다나와식 필터·정렬·비교 칸 (품목 가이드). 상품 이름에서 용량·방식·사이즈 같은 사양을 읽어 버튼으로 골라 보게 해요.
목록은 처음부터 HTML로 찍어 두고(검색 로봇도 읽게), 스크립트는 거르기·정렬·비교만 해요.
필터 정의: (그룹 이름, [(버튼 이름, 정규식), ...]) 또는 (그룹 이름, ('num', 단위 정규식, [경계1, 경계2], 단위 글자))."""
import json, re
from html import escape as E

# 분야별 기본 필터 (품목마다 FILT 로 덮어써요)
FIELD = {
    '식품': [('포장', [('대용량', r'대용량|kg|10개|20개|30개|박스'), ('소포장', r'소포장|소용량|1인|미니')])],
    '생활': [('형태', [('리필', r'리필'), ('대용량', r'대용량|[3-9]\d개|1\d\d개')])],
    '주방': [('재질', [('스테인리스', r'스텐|스테인리스|SUS'), ('유리', r'유리|글라스'), ('실리콘', r'실리콘'), ('플라스틱', r'플라스틱|PP|트라이탄')])],
    '유아': [('단계', [('신생아', r'신생아|0개월|1단계'), ('영아', r'[2-3]단계|6개월|12개월'), ('유아', r'유아|[4-5]단계|\d+세')])],
    '건강': [('기간', ('num', r'\s*개월', [2, 4], '개월분')), ('형태', [('캡슐', r'캡슐'), ('정(알약)', r'\d+\s*정|타블렛'), ('분말·스틱', r'분말|스틱|포'), ('액상', r'액상|드롭')])],
    '뷰티': [('용량', ('num', r'\s*(?:ml|mL|ML)', [60, 200], 'ml')), ('구성', [('1+1·묶음', r'1\+1|2개|3개|세트|기획'), ('단품', r'단품')])],
    '가전': [('전원', [('무선', r'무선|충전식'), ('유선', r'유선')]), ('크기', [('소형·미니', r'미니|소형|1인|원룸'), ('대형·대용량', r'대형|대용량|업소용')])],
    '디지털': [('연결', [('무선·블루투스', r'무선|블루투스|bluetooth|Bluetooth'), ('유선', r'유선|USB|C타입')]), ('용도', [('게이밍', r'게이밍|게임'), ('사무용', r'사무|저소음|업무')])],
    '인테리어': [('크기', [('싱글(S)', r'싱글|\bSS?\b|1인'), ('퀸(Q)', r'퀸|\bQ\b'), ('킹(K)', r'킹|\bK\b'), ('슈퍼싱글', r'슈퍼싱글|SS')])],
    '반려동물': [('대상', [('강아지', r'강아지|애견|반려견|독'), ('고양이', r'고양이|캣|반려묘')]), ('연령', [('어린', r'키튼|퍼피|어린|주니어'), ('성견·성묘', r'어덜트|성견|성묘|전연령'), ('노령', r'노령|시니어')])],
    '스포츠': [('대상', [('남성', r'남성|남자|맨즈'), ('여성', r'여성|여자|우먼'), ('공용', r'공용|남녀')])],
    '자동차': [('용도', [('국산차', r'국산|현대|기아|쉐보레|르노'), ('수입차', r'수입|벤츠|BMW|아우디|폭스바겐')])],
    '완구': [('나이', ('num', r'\s*(?:세|살)', [4, 8], '세')), ('형태', [('세트', r'세트|시리즈'), ('선물', r'선물|포장')])],
    '문구': [('구성', [('낱개', r'낱개|1개|1권|1자루'), ('묶음', r'묶음|세트|\d{2,}개|\d{2,}권|\d{2,}자루|박스')])],
    '패션': [('대상', [('남성', r'남성|남자|맨즈'), ('여성', r'여성|여자|우먼'), ('공용', r'공용|남녀'), ('아동', r'아동|키즈|주니어')]),
             ('사이즈', [('S·90', r'\bS\b|\b90\b'), ('M·95', r'\bM\b|\b95\b'), ('L·100', r'\bL\b|\b100\b'), ('XL·105↑', r'\bXL\b|\b2XL\b|\b105\b|\b110\b'), ('프리', r'프리|FREE|free|F사이즈')])],
}

# 품목별 필터 (분야 기본 대신 씀)
FILT = {
    '물티슈': [('형태', [('캡형', r'캡'), ('리필', r'리필'), ('휴대용', r'휴대|미니|포켓')]), ('용도', [('아기용', r'아기|유아|신생아|베이비|순둥|베베'), ('청소·업소용', r'청소|업소|주방')]),
              ('두께', ('num', r'\s*(?:g|gsm)(?![a-z])', [60, 60], 'g'))],
    '생수': [('병 크기', [('2L', r'2\s*L|2리터|2000\s*ml'), ('500ml', r'500\s*ml|500mL'), ('1L 안팎', r'1\s*L|1\.5\s*L|1리터')]), ('라벨', [('무라벨', r'무라벨|에코')])],
    '탄산수': [('맛', [('플레인', r'플레인|오리지널|무향'), ('레몬·라임', r'레몬|라임'), ('자몽', r'자몽')]), ('라벨', [('무라벨', r'무라벨|에코')])],
    '화장지': [('겹수', [('2겹', r'2겹'), ('3겹', r'3겹'), ('4겹', r'4겹')]), ('한 롤 길이', ('num', r'\s*m(?![a-zA-Z])', [27, 35], 'm'))],
    '키친타월': [('매수', ('num', r'\s*매', [120, 160], '매')), ('특징', [('천연펄프', r'천연펄프'), ('빨아쓰는', r'빨아|재사용')])],
    '우유': [('종류', [('멸균', r'멸균'), ('저지방·무지방', r'저지방|무지방|락토프리')])],
    '계란': [('크기', [('특란', r'특란'), ('대란', r'대란'), ('왕란', r'왕란')]), ('종류', [('동물복지', r'동물복지'), ('구운란', r'구운|맥반석')])],
    '쌀': [('무게', ('num', r'\s*kg', [5, 10], 'kg')), ('종류', [('백미', r'백미'), ('현미·잡곡', r'현미|잡곡'), ('햅쌀', r'햅쌀|\d{2}년산')])],
    '세탁세제': [('형태', [('리필', r'리필'), ('드럼용', r'드럼'), ('일반용', r'일반|통돌이')])],
    '라면': [('맛', [('매운맛', r'신라면|열라면|불닭|짬뽕|매운'), ('순한맛', r'진라면 순한|안성탕면|사리곰탕|순한'), ('짜장', r'짜파게티|짜장')])],
    '건전지': [('규격', [('AA', r'AA(?!A)'), ('AAA', r'AAA'), ('9V·C·D', r'9V|\bC\b|\bD\b')])],
    '가습기': [('방식', [('가열식', r'가열'), ('초음파', r'초음파'), ('복합식', r'복합'), ('자연기화', r'기화')]), ('물통', ('num', r'\s*L', [3, 5], 'L'))],
    '에어프라이어': [('용량', ('num', r'\s*L', [5, 8], 'L')), ('형태', [('오븐형', r'오븐'), ('바스켓형', r'바스켓'), ('유리·스텐', r'유리|스텐|스테인리스')])],
    '전자레인지': [('용량', ('num', r'\s*L', [20, 25], 'L')), ('조작', [('다이얼', r'다이얼|기계식'), ('버튼·디지털', r'디지털|버튼|터치')])],
    '공기청정기': [('평형', ('num', r'\s*평', [10, 20], '평')), ('특징', [('필터 포함', r'필터'), ('펫 전용', r'펫|반려')])],
    '제습기': [('하루 제습량', ('num', r'\s*L', [10, 16], 'L')), ('특징', [('저소음', r'저소음|무소음'), ('소형', r'미니|소형')])],
    '전기장판': [('크기', [('싱글', r'싱글|1인'), ('더블·퀸', r'더블|퀸|2인'), ('킹', r'킹')]), ('종류', [('전기요', r'전기요|패드'), ('카본·탄소', r'카본|탄소')])],
    '노트북': [('화면', ('num', r'\s*(?:인치|")', [14, 15.6], '인치')), ('메모리', ('num', r'\s*GB', [8, 16], 'GB'))],
    '모니터': [('화면', ('num', r'\s*(?:인치|형)', [24, 27], '인치')), ('주사율', ('num', r'\s*Hz', [75, 144], 'Hz'))],
    '보조배터리': [('용량', ('num', r'\s*mAh', [10000, 20000], 'mAh')), ('충전', [('고속(PD)', r'PD|고속|급속'), ('무선·맥세이프', r'무선|맥세이프|MagSafe')])],
    'sd카드': [('용량', ('num', r'\s*GB', [64, 128], 'GB'))],
    '고속충전기': [('출력', ('num', r'\s*W(?![a-zA-Z])', [25, 45], 'W')), ('포트', [('C타입', r'C타입|USB-C|Type-C'), ('멀티포트', r'멀티|2포트|3포트|듀얼')])],
    '베개': [('높이', [('낮은', r'낮은|저베개'), ('높은', r'높은|고베개')]), ('소재', [('메모리폼', r'메모리|폼'), ('라텍스', r'라텍스'), ('구스·솜', r'구스|솜|마이크로')])],
    '매트리스': [('크기', [('싱글', r'싱글(?!\s*슈퍼)'), ('슈퍼싱글', r'슈퍼싱글|SS'), ('퀸', r'퀸|Q'), ('킹', r'킹|K')]), ('두께', ('num', r'\s*cm', [10, 20], 'cm'))],
    '러그': [('크기', [('소형', r'소형|미니|\d{2}\s*[xX×]\s*\d{2}(?!\d)'), ('대형', r'대형|200|240|300')]), ('특징', [('극세사', r'극세사'), ('워셔블', r'워셔블|물세탁|세탁')])],
    '양말': [('길이', [('발목·덧신', r'덧신|발목|페이크'), ('중목', r'중목'), ('장목', r'장목|니삭스')]), ('묶음', ('num', r'\s*(?:켤레|족|개)', [5, 10], '켤레'))],
    '운동화': [('대상', [('남성', r'남성|남자|맨즈'), ('여성', r'여성|여자|우먼'), ('공용', r'공용|남녀')]), ('사이즈', ('num', r'(?:mm)', [240, 270], 'mm'))],
    '타이어': [('휠 인치', [('16인치 이하', r'R1[3-6](?!\d)'), ('17~18인치', r'R1[78](?!\d)'), ('19인치 이상', r'R(?:19|2\d)(?!\d)')]), ('계절', [('사계절', r'사계절|올시즌'), ('겨울용', r'겨울|스노우|윈터'), ('여름용', r'여름|썸머')])],
    '엔진오일': [('점도', [('0W-20', r'0W-?20'), ('5W-30', r'5W-?30'), ('5W-40', r'5W-?40')]), ('용량', ('num', r'\s*L', [1, 4], 'L'))],
    '블랙박스': [('채널', [('1채널', r'1채널'), ('2채널', r'2채널'), ('3채널↑', r'[3-4]채널')]), ('화질', [('QHD·4K', r'QHD|4K|UHD'), ('FHD', r'FHD|풀HD')])],
    'a4용지': [('평량', [('75g', r'75\s*g'), ('80g', r'80\s*g'), ('85g↑', r'8[5-9]\s*g|9\d\s*g')]), ('매수', ('num', r'\s*매', [500, 2500], '매'))],
    '레고': [('나이', ('num', r'\s*\+|\s*세', [6, 12], '세')), ('시리즈', [('시티', r'시티'), ('테크닉', r'테크닉'), ('프렌즈', r'프렌즈'), ('듀플로', r'듀플로'), ('스타워즈', r'스타워즈')])],
    '퍼즐': [('조각 수', ('num', r'\s*(?:피스|pcs|조각)', [300, 1000], '피스'))],
}


def _num(n, rx):
    for m in re.finditer(r'(\d+(?:[.,]\d+)?)' + rx, n):
        try:
            v = float(m.group(1).replace(',', ''))
        except ValueError:
            continue
        if v > 0:
            return v
    return None


def _bucket(v, cuts, u):
    a, b = cuts
    f = lambda x: f'{x:g}'
    if a == b:
        return f'{f(a)}{u} 이상' if v >= a else f'{f(a)}{u} 미만'
    if v < a:
        return f'{f(a)}{u} 미만'
    if v <= b:
        return f'{f(a)}~{f(b)}{u}'
    return f'{f(b)}{u} 넘게'


def specs(n, k, f=None):
    """상품 이름 → {그룹: 값}. 숫자 그룹은 (값 글자, 구간) 둘 다 돌려줘요."""
    out, raw = {}, {}
    for gname, rule in FILT.get(k) or FIELD.get(f or '', []):
        if isinstance(rule, tuple) and rule and rule[0] == 'num':
            v = _num(n, rule[1])
            if v is not None:
                out[gname] = _bucket(v, rule[2], rule[3]); raw[gname] = f'{v:g}{rule[3]}'
        else:
            for lab, rx in rule:
                if re.search(rx, n):
                    out[gname] = lab; raw[gname] = lab
                    break
    return out, raw


def groups(k, f=None):
    return [g for g, _ in (FILT.get(k) or FIELD.get(f or '', []))]


CSS = ('<style>.gf{display:flex;flex-wrap:wrap;gap:6px 14px;margin:6px 0 10px}.gf div{display:flex;gap:6px;align-items:center;flex-wrap:wrap;min-width:0}.gf b{font-size:12.5px;color:#9aa0c8;font-weight:400;margin-right:2px}'
       '.gf button{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.12);color:#dfe1f5;border-radius:999px;padding:4px 11px;font-size:13px;cursor:pointer}.gf button.on{background:rgba(138,147,255,.22);border-color:#8a93ff;color:#fff}.gf button i{font-style:normal;color:#9aa0c8;font-size:11.5px;margin-left:3px}'
       '.gfp{display:flex;gap:6px;align-items:center;flex-wrap:wrap;width:100%}.gfp input{width:108px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.14);color:#e9ebff;border-radius:8px;padding:5px 8px;font-size:13.5px}.gfp span{color:#9aa0c8}'
       '.gf button[data-pr],.gfp button{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.12);color:#dfe1f5;border-radius:999px;padding:4px 11px;font-size:13px;cursor:pointer}.gfp button.on{background:rgba(138,147,255,.22);border-color:#8a93ff;color:#fff}'
       '.gfcn{font-size:13.5px;color:#9aa0c8;margin:2px 0 6px}.gfcn b{color:#FFD43B;font-weight:500}.gfcn a{color:#c9ccff}'
       '.gsort{display:flex;gap:12px;font-size:13px;margin:4px 0 8px;flex-wrap:wrap}.gsort a{color:#9aa0c8;cursor:pointer;text-decoration:none}.gsort a.on{color:#FFD43B}'
       '.gp{display:grid;grid-template-columns:22px 104px minmax(0,1fr) auto;gap:10px;align-items:center;padding:10px 4px;border-top:1px solid rgba(255,255,255,.07)}.gp .rk{color:#FFD43B;font-weight:600;font-size:14px}.gp img{width:104px;height:104px;border-radius:12px;object-fit:cover;background:#fff}'
       '.gp .nm{color:#e9ebff;font-size:14px;line-height:1.35;text-decoration:none;overflow-wrap:anywhere}.gp .sp{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}.gp .sp span{font-size:11.5px;color:#b9bdd9;background:rgba(255,255,255,.06);border-radius:5px;padding:1px 6px}'
       '.gp .pr{text-align:right;white-space:nowrap}.gp .pr b{display:block;color:var(--price,#ff5c6c);font-size:16px}.gp .pr small{color:#9aa0c8;font-size:12px}.gp label{display:block;margin-top:4px;font-size:12px;color:#c9ccff;cursor:pointer}'
       '.gvs{position:sticky;bottom:10px;display:none;background:#23233a;border:1px solid #8a93ff;border-radius:12px;padding:10px 14px;margin-top:10px;justify-content:space-between;align-items:center;color:#e9ebff;gap:8px}.gvs button{background:#8a93ff;color:#111;border:0;border-radius:8px;padding:6px 12px;cursor:pointer}'
       '#gvt{overflow-x:auto}.gvt{width:100%;border-collapse:collapse;margin-top:10px}.gvt th,.gvt td{border-top:1px solid rgba(255,255,255,.08);padding:7px;font-size:13px;color:#dfe1f5;text-align:left;vertical-align:top;min-width:90px}.gvt th{color:#9aa0c8;font-weight:400;white-space:nowrap;min-width:0}'
       '@media (max-width:720px){.gp{grid-template-columns:18px 84px minmax(0,1fr)}.gp img{width:84px;height:84px}.gp .pr{grid-column:3;text-align:left}.gp .pr b{display:inline;margin-right:6px}}</style>')


def IMG(x, cls='', size=None):
    """상품 사진 한 장: 깨지면 같은 상품의 다른 사진(data-alt) → 품목 대표 실물 사진(data-fb) 순서로 바꿔요 (IMGFIX 스크립트)"""
    st = f' style="width:{size}px;height:{size}px;object-fit:cover;border-radius:10px;background:#fff;flex:none"' if size else ''
    src = x.get('i') or x.get('_fb') or ''
    return (f'<img{(" class=" + chr(34) + cls + chr(34)) if cls else ""} src="{E(src)}" alt="{E(x["n"][:40])}" loading="lazy" referrerpolicy="no-referrer"'
            + (f' data-alt="{E("|".join(x["_alt"]))}"' if x.get('_alt') else '') + (f' data-fb="{E(x["_fb"])}"' if x.get('_fb') else '') + f'{st}>')


IMGFIX = ('<script>(function(){function fx(t){var a=(t.dataset.alt||"").split("|").filter(Boolean);'
          'if(a.length){t.dataset.alt=a.slice(1).join("|");t.src=a[0];return}var f=t.dataset.fb||window.HLFB;if(f&&t.src!==f&&!t.dataset.fbd){t.dataset.fbd=1;t.src=f;return}t.dataset.fbd=1}'
          'document.addEventListener("error",function(e){var t=e.target;if(t&&t.tagName==="IMG")fx(t)},true);'
          'function sc(){[].forEach.call(document.images,function(t){if(t.complete&&!t.naturalWidth&&!t.dataset.fbd&&t.getAttribute("src"))fx(t)})}'
          'if(document.readyState!=="loading")setTimeout(sc,50);else document.addEventListener("DOMContentLoaded",sc);window.addEventListener("load",sc)})();</script>')


def _row(i, x, U, rank):
    sp = ''.join(f'<span>{E(v)}</span>' for v in x['raw'].values())
    if x['r']:
        sp += '<span>로켓배송</span>'
    if x['d']:
        sp += f'<span style="color:#7fe08a">평소보다 {x["d"]:,}원↓</span>'
    if x.get('lo') and x['lo'] < x['p']:
        sp += f'<span>기록 최저 {x["lo"]:,}원</span>'
    pr = (f'<b>{x["up"]:,}원</b><small>{E(U)}당 · {x["p"]:,}원</small>' if x.get('up') else f'<b>{x["p"]:,}원</b><small>판매가</small>')
    fav = (f' data-fid="{E(str(x["id"]))}" data-fn="{E(x["n"][:60])}" data-fp="{int(x["p"])}" data-fi="{E(x.get("i") or "")}" data-fu="{E(x.get("_fu") or x["l"])}"' if x.get('id') else '')
    return (f'<div class="gp" data-k="{i}"{fav}><span class="rk">{rank}</span>{IMG(x)}<div><a class="nm" href="{E(x["l"])}" target="_blank" rel="nofollow sponsored noopener">{E(x["n"])}</a>'
            f'<div class="sp">{sp}</div></div><div class="pr">{pr}<label><input type="checkbox" data-i="{i}"> 비교 담기</label></div></div>')


def block(items, unit, k='물티슈', f=None, title=None, extra=None, tagfn=None, tagg=(), drop=()):
    """items: 정렬된 상품 목록. unit: '1L' 같은 단위 또는 None(가격으로 비교). extra: [(그룹, [(버튼, 정규식)])] 연관 검색어 버튼"""
    gs = list(tagg) + [g for g in groups(k, f) if g not in drop] + [g for g, _ in (extra or [])]
    rows = []
    for x in items:
        t, raw = specs(x['n'], k, f)
        for g_ in drop:
            t.pop(g_, None); raw.pop(g_, None)
        if tagfn:
            for g_, v_ in tagfn(x).items():
                t[g_] = v_
                if v_ != '기타':
                    raw = {g_: v_, **raw}
        for g_, opts in (extra or []):
            for lab, rx in opts:
                if re.search(rx, x['n'], re.I):
                    t[g_] = lab
                    break
        rows.append({'_alt': x.get('_alt'), '_fb': x.get('_fb'), '_fu': x.get('_fu'), 'id': x.get('id'), 'n': x['n'], 'l': x['l'], 'i': x.get('i', ''), 'p': x['p'], 'up': round(x['up']) if unit and x.get('up') else None, 'r': bool(x.get('r')),
                     'd': (x['usual'] - x['p']) if x.get('usual') and x['usual'] > x['p'] else 0, 'lo': x.get('lo'), 't': t, 'raw': raw})
    # 버튼: 상품이 실제로 있는 값만
    fb = ''
    for g in gs:
        vals = {}
        for r in rows:
            if g in r['t']:
                vals[r['t'][g]] = vals.get(r['t'][g], 0) + 1
        if vals:
            fb += f'<div><b>{E(g)}</b>' + ''.join(f'<button data-f="{E(g)}" data-v="{E(v)}">{E(v)}<i>{c}</i></button>' for v, c in vals.items()) + '</div>'
    nr = sum(1 for r in rows if r['r']); nd = sum(1 for r in rows if r['d'])
    if nr:
        fb += f'<div><b>배송</b><button data-f="_r" data-v="1">로켓배송만<i>{nr}</i></button></div>'
    if nd:
        fb += f'<div><b>가격</b><button data-f="_d" data-v="1">평소보다 내린 것<i>{nd}</i></button></div>'
    ps = sorted(r['p'] for r in rows)
    def nice(v):
        st = 10000 if v >= 30000 else (1000 if v >= 3000 else 100)
        return int(round(v / st) * st) or st
    prb = ''
    if len(ps) >= 4:
        a_, b_ = nice(ps[len(ps) // 3]), nice(ps[(len(ps) * 2) // 3])
        if a_ < b_:
            wf = lambda v: (f'{v // 10000:g}만원' if v >= 10000 and v % 10000 == 0 else f'{v:,}원')
            prb = (f'<button data-pr="0-{a_}">{wf(a_)} 이하</button><button data-pr="{a_}-{b_}">{wf(a_)}~{wf(b_)}</button><button data-pr="{b_}-">{wf(b_)} 넘게</button>')
    fb = (f'<div class="gfp"><b>가격대</b><input id="gpmin" type="number" inputmode="numeric" placeholder="최소 가격" aria-label="최소 가격"><span>~</span><input id="gpmax" type="number" inputmode="numeric" placeholder="최대 가격" aria-label="최대 가격">{prb}</div>') + fb
    U = unit or ''
    srt = (f'<a data-s="up" class="on">{E(U)}당 싼 순</a><a data-s="p">낮은 가격순</a>' if unit else '<a data-s="p" class="on">낮은 가격순</a><a data-s="hp">높은 가격순</a>') + '<a data-s="d">많이 내린 순</a>'
    html_rows = ''.join(_row(i, x, U, i + 1) for i, x in enumerate(rows))
    js_rows = [{'p': r['p'], 'up': r['up'], 'r': r['r'], 'd': r['d'], 't': r['t'], 'n': r['n'][:34], 'raw': r['raw']} for r in rows]
    js = ('<script>(function(){var D=' + json.dumps(js_rows, ensure_ascii=False) + ',G=' + json.dumps(gs, ensure_ascii=False) + ',U=' + json.dumps(U, ensure_ascii=False) + ',F={},S="' + ('up' if unit else 'p') + '",C=[];'
          'var L=document.getElementById("gfl"),N=[].slice.call(L.querySelectorAll(".gp"));'
          'function e(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]})}'
          'var PR=[0,0];function ok(x){if(PR[0]&&x.p<PR[0])return false;if(PR[1]&&x.p>PR[1])return false;for(var g in F){var a=F[g];if(!a||!a.length)continue;if(g=="_r"){if(!x.r)return false}else if(g=="_d"){if(!x.d)return false}else if(a.indexOf(x.t[g])<0)return false}return true}'
          'function nf(){var n=0;for(var g in F)n+=(F[g]||[]).length;return n+(PR[0]||PR[1]?1:0)}'
          'function draw(){var I=D.map(function(x,i){return i}).filter(function(i){return ok(D[i])}).sort(function(a,b){var A=D[a],B=D[b];if(S=="up")return(A.up||1e12)-(B.up||1e12)||A.p-B.p;if(S=="p")return A.p-B.p;if(S=="hp")return B.p-A.p;return B.d-A.d||A.p-B.p});'
          'N.forEach(function(n){n.style.display="none"});I.forEach(function(i,j){var n=N[i];n.style.display="";n.querySelector(".rk").textContent=j+1;L.appendChild(n)});'
          'document.getElementById("gfn").textContent=I.length+"개";document.getElementById("gf0").style.display=I.length?"none":"";var c=document.getElementById("gfc");if(c)c.innerHTML=nf()?"조건에 맞는 상품 <b>"+I.length+"개</b> · <a href=\\"#\\" id=\\"gfx\\">조건 지우기</a>":"여러 조건을 같이 고를 수 있어요"}'
          'function setPR(a,b){PR=[+a||0,+b||0];var mi=document.getElementById("gpmin"),ma=document.getElementById("gpmax");if(mi)mi.value=PR[0]||"";if(ma)ma.value=PR[1]||"";[].forEach.call(document.querySelectorAll("[data-pr]"),function(b2){b2.classList.toggle("on",b2.dataset.pr==(a||0)+"-"+(b||""))});draw()}'
          '["gpmin","gpmax"].forEach(function(id){var el=document.getElementById(id);if(el)el.addEventListener("input",function(){PR=[+document.getElementById("gpmin").value||0,+document.getElementById("gpmax").value||0];[].forEach.call(document.querySelectorAll("[data-pr]"),function(b2){b2.classList.remove("on")});draw()})});'
          'document.addEventListener("click",function(ev){var t=ev.target.closest?ev.target.closest("[data-f],[data-s],[data-pr],#gvb,#gfx"):null;if(!t)return;'
          'if(t.id=="gfx"){ev.preventDefault();F={};[].forEach.call(document.querySelectorAll("[data-f]"),function(b){b.classList.remove("on")});setPR(0,0);return}'
          'if(t.dataset.pr!=null){var q=t.dataset.pr.split("-");if(t.classList.contains("on"))setPR(0,0);else setPR(q[0],q[1]);return}'
          'if(t.dataset.f){var g=t.dataset.f,a=F[g]||[],k=a.indexOf(t.dataset.v);if(k>-1)a.splice(k,1);else a.push(t.dataset.v);F[g]=a;t.classList.toggle("on",k<0);draw()}'
          'else if(t.dataset.s){S=t.dataset.s;[].forEach.call(document.querySelectorAll("[data-s]"),function(b){b.classList.toggle("on",b==t)});draw()}'
          'else if(t.id=="gvb"){var R=C.map(function(i){return D[i]});var rows=[["판매가",function(x){return x.p.toLocaleString()+"원"}]];if(U)rows.push([U+"당",function(x){return x.up?x.up.toLocaleString()+"원":"-"}]);G.forEach(function(g){rows.push([g,function(x){return x.raw[g]?e(x.raw[g]):"-"}])});rows.push(["평소보다",function(x){return x.d?x.d.toLocaleString()+"원 내림":"-"}],["배송",function(x){return x.r?"로켓배송":"일반"}]);'
          'document.getElementById("gvt").innerHTML="<table class=gvt><tr><th></th>"+R.map(function(x){return"<td><b>"+e(x.n)+"</b></td>"}).join("")+"</tr>"+rows.map(function(r){return"<tr><th>"+e(r[0])+"</th>"+R.map(function(x){return"<td>"+r[1](x)+"</td>"}).join("")+"</tr>"}).join("")+"</table>"}});'
          'document.addEventListener("change",function(ev){var t=ev.target;if(t.dataset&&t.dataset.i!=null){var i=+t.dataset.i,k=C.indexOf(i);if(t.checked&&k<0&&C.length<4)C.push(i);else if(!t.checked&&k>=0)C.splice(k,1);else t.checked=false;var v=document.getElementById("gvs");v.style.display=C.length?"flex":"none";document.getElementById("gvc").textContent=C.length}})})();</script>')
    h = (CSS + f'<section class="card" id="g2"><h2>{E(title or ((U + "당 싼 순서") if unit else "싼 순서"))} <small id="gfn" style="color:#9aa0c8;font-size:13px;font-weight:400">{len(rows)}개</small></h2>'
         + (f'<div class="gf">{fb}</div>' if fb else '')
         + '<p class="gfcn" id="gfc">여러 조건을 같이 고를 수 있어요</p>'
         + f'<div class="gsort">{srt}</div><div id="gfl">{html_rows}</div><p class="sub" id="gf0" style="display:none">조건에 맞는 상품이 없어요. 버튼을 한 번 더 누르면 풀려요.</p>'
         '<div class="gvs" id="gvs"><span>비교함 <b id="gvc">0</b>개 (최대 4개)</span><button id="gvb" type="button">나란히 비교</button></div><div id="gvt"></div>'
         '<p class="sub" style="margin-top:8px">사양 버튼은 상품 이름에서 읽은 거예요. 정확한 사양·옵션은 쿠팡 상세 화면에서 확인하세요. 가격은 쿠팡 기준이고 바뀔 수 있어요. 이 링크로 사면 내시간에가 쿠팡 파트너스 수수료를 받을 수 있어요.</p></section>')
    return h + js
