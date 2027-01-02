"""아침·점심·저녁 메뉴 카테고리 (다크) — 원래 저녁 시안 (다크·Agoda식) → /preview/dinner/ (noindex)"""
import json, os, re, html, datetime, sys
E = lambda s: html.escape(str(s), quote=True)

def _need(q):
    """'300g'→('g',300) '1모'→('개',1) '1/2개'→('개',.5) 못 읽으면 None"""
    q = (q or '').replace(' ', '')
    m = re.match(r'(\d+(?:\.\d+)?|\d+/\d+)(kg|g|ml|l|L|개|구|모|봉|캔|팩|대|장|줌|알|마리)', q)
    if not m:
        return None
    n = m.group(1); n = eval(n) if '/' in n else float(n)
    u = m.group(2)
    if u == 'kg': return ('g', n * 1000)
    if u in ('l', 'L'): return ('ml', n * 1000)
    if u in ('g', 'ml'): return (u, n)
    return ('개', n)

def _have(name):
    t = (name or '').replace(' ', '')
    tot_g = re.findall(r'(\d+(?:\.\d+)?)(kg|g)(?![a-z])', t)
    cnt = re.findall(r'(\d+)(?:개|구|입|봉|캔|팩|모)(?!월)', t)
    g = None
    if tot_g:
        n, u = tot_g[0]; g = float(n) * (1000 if u == 'kg' else 1)
    c = 1
    for x in cnt:
        c *= max(1, int(x))
    return g, c

def portion(i):
    it = i.get('it')
    nd = _need(i.get('q'))
    if not it or not nd:
        return None
    g, c = _have(it['n'])
    u, n = nd
    if u == 'g' and g:
        return it['p'] * n / (g * c)
    if u == '개' and c and not re.search(r'g', i.get('q', '')):
        return it['p'] * n / c
    return None

CSS = """
.dh2{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-top:16px}
.pk{position:relative;border-radius:18px;overflow:hidden;background:linear-gradient(150deg,#22202f,#1a1a23);border:1px solid #4a4678;padding:18px;display:flex;flex-direction:column;min-height:250px}
.pk .em{width:96px;height:96px;margin:0 auto 8px}.pk img.ph{width:calc(100% + 36px);margin:-18px -18px 12px;height:180px;object-fit:cover;max-width:none}.pk .no{position:absolute;left:12px;top:12px;font-size:13px;background:#111116;padding:3px 10px;border-radius:999px}
.pk h3{font-size:21px;font-weight:500;text-align:center}.pk p{text-align:center;color:var(--sub);font-size:15px}.pk .mt{display:flex;justify-content:center;gap:6px;flex-wrap:wrap;margin-top:10px}
.pk .mt em,.mc2 .mt em{font-style:normal;font-size:13px;padding:3px 9px;border-radius:7px;background:#2c2a45;color:#e2e2ee}.pk .mt em.c,.mc2 .mt em.c{background:var(--lows);color:var(--low)}
.pk a.go{margin-top:auto;text-align:center;padding:10px;border-radius:12px;background:#3b3866;margin-top:14px;font-size:15px}
.ml{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:10px}
.mc2{display:grid;grid-template-columns:60px 1fr;gap:12px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px}
.mc2 img{width:60px;height:60px}.mc2 img.ph{width:72px;height:72px;border-radius:10px;object-fit:cover}.mc2{grid-template-columns:72px 1fr}.mc2 b{font-size:16.5px;font-weight:500;display:block}.mc2 span.w{font-size:14px;color:var(--sub);display:block}.mc2 .mt{display:flex;gap:4px;flex-wrap:wrap;margin-top:4px}
.wk{display:grid;grid-template-columns:repeat(auto-fill,minmax(100px,1fr));gap:8px}.wk a{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 8px;text-align:center}.wk a.td{border-color:#6b75ff;background:#27253a}
.wk small{display:block;color:var(--mute);font-size:13px}.wk img{width:44px;height:44px;margin:6px auto}.wk img.ph{width:100%;height:70px;border-radius:8px;object-fit:cover}.wk b{font-size:15px;font-weight:500;display:block;word-break:keep-all}
.ss{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}.ss div{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px}.ss b{font-size:16px;font-weight:500;display:block}.ss span{font-size:14px;color:var(--sub)}
@media(max-width:860px){.dh2,.ml{grid-template-columns:repeat(2,minmax(0,1fr))}.wk{grid-template-columns:repeat(4,minmax(0,1fr))}.ss{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:600px){.dh2,.ml{grid-template-columns:1fr}.pk{min-height:0}}
.rs{scroll-margin-top:170px}
.pcr{margin-top:18px;font-size:13px;color:var(--mute)}.pcr ul{margin-top:6px;padding-left:16px}.pcr a{color:var(--mute);text-decoration:underline}
"""

def build(ROOT, write, path, kwA):
    sys.path.insert(0, ROOT)
    import menu_pages as M
    sp_ = __import__('importlib.util').util.spec_from_file_location('pdk', os.path.join(ROOT, 'tools', 'preview_dark.py')); pdk = __import__('importlib.util').util.module_from_spec(sp_); sp_.loader.exec_module(pdk)
    menus = M.resolve(json.load(open(os.path.join(ROOT, 'data', 'menus', 'menus.json'), encoding='utf-8'))['menus'], M.load_live())
    today = datetime.date.today() + datetime.timedelta(hours=9) / 24 if False else datetime.datetime.utcnow() + datetime.timedelta(hours=9)
    dow = '월화수목금토일'[today.weekday()]
    season = getattr(M, 'SEASON', 'cold')
    D = list(menus)   # 아침·점심·저녁 모두 (2027-01: 아침 메뉴 추가)
    ML = {'breakfast': '아침', 'lunch': '점심', 'dinner': '저녁'}
    meal0 = 'breakfast' if 5 <= today.hour < 10 else ('lunch' if today.hour < 15 else 'dinner')
    for m in D:
        _sv = re.search(r'(\d+)(?:~(\d+))?인분', m.get('sv') or '')   # '3~4인분'·'2인분(4장)' → 4·2
        sv = int((_sv.group(2) or _sv.group(1)) if _sv else 2)
        ps = [portion(i) for i in m['ing'] if i.get('k')]
        ok = bool(ps) and all(x and x <= 9000 for x in ps) and sum(ps) / sv >= 1000   # 모든 재료 양을 알고, 한 재료가 비정상적으로 크지 않을 때만
        m['_pc'] = round(sum(ps) / sv, -1) if ok else None
        m['_full'] = ok
        _p = M.mphoto(m)   # 공용 사진, 없으면 플리커 CC (data/menus/photos_extra.json)
        m['_ph'] = _p
        m['_img'] = _p['i'] if _p else M.img(m['e'])
    # 오늘의 3개: 계절(추운 날) + 집밥 + 30분 이하 위주, 날짜로 돌아가며
    seed = today.toordinal()
    pool = sorted([m for m in D if meal0 in m['meal'] and (meal0 == 'breakfast' or season in m['w']) and 'home' in m['how']], key=lambda m: (sum(map(ord, m['id'])) + seed) % 97) or D
    top = pool[:3]
    def mt(m):
        s = ''
        if m['t']: s += f'<em>{m["t"]}분</em>'
        if m.get('lv'): s += f'<em>{E(m["lv"])}</em>'
        if m.get('_pc'): s += f'<em class="c">1인분 재료비 {"약 " if not m["_full"] else ""}{int(m["_pc"]):,}원</em>'
        if 'deli' in m['how']: s += '<em>배달·포장</em>'
        return s
    def flags(m):
        f = []
        if m['t'] and m['t'] <= 15: f.append('q')
        if 1 in m['who']: f.append('s')
        if 4 in m['who']: f.append('f')
        if 'cold' in m['w']: f.append('w')
        if 'deli' in m['how'] or 'out' in m['how']: f.append('o')
        return ' '.join(f)
    tpl = open(os.path.join(ROOT, 'tools', 'brand.tpl.html'), encoding='utf-8').read().replace('</style>', pdk.RECO_CSS + CSS + '</style>', 1)
    ms, me = tpl.find('<main'), tpl.find('</main>') + 7
    picks = ''.join(f'<article class="pk"><span class="no">추천 {n + 1}</span><img class="{"ph" if m["_ph"] else "em"}" src="{E(m["_img"])}" alt="{E(m["n"])}" loading="lazy" referrerpolicy="no-referrer"><h3>{E(m["n"])}</h3><p>{E(m["why"])}</p><div class="mt">{mt(m)}</div><a class="go" href="{E(m.get("url") or "/메뉴추천/" + m["id"] + "/")}">재료·만드는 법 보기</a></article>' for n, m in enumerate(top))
    lst = ''.join(f'<a class="mc2" data-m=" {' '.join(m['meal'])} " data-f="{flags(m)}" data-t="{m["t"] or 999}" data-c="{int(m["_pc"] or 999999)}" href="/메뉴추천/{E(m["id"])}/"><img class="{"ph" if m["_ph"] else ""}" src="{E(m["_img"])}" alt="{E(m["n"])}" loading="lazy" referrerpolicy="no-referrer"><span><b>{E(m["n"])}</b><span class="w">{E(m["why"])}</span><span class="mt">{mt(m)}</span></span></a>' for m in D)
    cheap = sorted([m for m in D if m.get('_pc')], key=lambda m: m['_pc'])[:10]
    # 재료로 찾기 (가진 재료 → 메뉴)
    tags = {m['id']: M.ing_tags(m) for m in D}
    cnt = {}
    for t in tags.values():
        for x in t: cnt[x] = cnt.get(x, 0) + 1
    labs = [l for l, _ in M.ING_VOC if cnt.get(l, 0) >= 1]
    fdata = [[m['n'], f'/메뉴추천/{m["id"]}/', m['_img'], m['meal'], m['t'] or 0, tags[m['id']], int(m['_pc'] or 0)] for m in D if tags[m['id']]]
    finder = ('<section class="rs" id="i"><h2>냉장고 재료로 메뉴 찾기</h2><p class="s">집에 있는 재료를 누르세요. 고른 재료가 많이 들어가는 메뉴부터 보여 드려요. 아침 메뉴도 같이 찾아요.</p>'
              '<div class="ft" role="group" aria-label="끼니" id="fim"><button class="on" data-v="">전체</button><button data-v="breakfast">아침</button><button data-v="lunch">점심</button><button data-v="dinner">저녁</button></div>'
              '<div class="ft" role="group" aria-label="재료" id="fii"><span class="s" style="flex-basis:100%;margin:4px 0 2px">빨리 써야 하는 재료 (생선·고기·두부·나물·유제품)</span>' + ''.join(f'<button data-v="{E(l)}">{E(l)}</button>' for l in labs if l in M.ING_FAST) + '<span class="s" style="flex-basis:100%;margin:10px 0 2px">그 밖의 재료</span>' + ''.join(f'<button data-v="{E(l)}">{E(l)}</button>' for l in labs if l not in M.ING_FAST) + f'</div><p class="s" style="font-size:12.5px">재료 {len(labs)}가지 · 유통기한이 짧은 재료를 앞에 두었어요. <a href="/메뉴추천/재료/">재료별 손질·보관법 보기</a></p>'
              '<p class="s" id="fin">재료를 하나 이상 고르면 메뉴가 나와요.</p><div class="ml" id="fir"></div>'
              f'<script>window.MNI={json.dumps(fdata, ensure_ascii=False, separators=(",", ":"))}</script>'
              '<script>(function(){var D=window.MNI||[],S=[],MM="",r=document.getElementById("fir"),n=document.getElementById("fin");if(!r)return;'
              'function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;"}[c]})}'
              'function draw(){if(!S.length){r.innerHTML="";n.textContent="재료를 하나 이상 고르면 메뉴가 나와요.";return}'
              'var L=D.filter(function(m){return !MM||m[3].indexOf(MM)>=0}).map(function(m){var h=S.filter(function(x){return m[5].indexOf(x)>=0});return[h.length,m,h]}).filter(function(x){return x[0]>0});'
              'L.sort(function(a,b){return(b[0]-a[0])||((a[1][5].length-a[0])-(b[1][5].length-b[0]))||(a[1][4]-b[1][4])});'
              'n.textContent="고른 재료 "+S.join(", ")+" · 만들 수 있는 메뉴 "+L.length+"개";'
              'r.innerHTML=L.slice(0,30).map(function(x){var m=x[1],more=m[5].filter(function(t){return x[2].indexOf(t)<0});return \'<a class="mc2" href="\'+esc(m[1])+\'"><img class="ph" src="\'+esc(m[2])+\'" alt="\'+esc(m[0])+\'" loading="lazy" referrerpolicy="no-referrer"><span><b>\'+esc(m[0])+\'</b><span class="w">있는 재료 \'+x[2].join("·")+(more.length?" · 더 필요: "+more.join("·"):" · 다 있어요")+\'</span><span class="mt">\'+(m[4]?"<em>"+m[4]+"분</em>":"")+(m[6]?\'<em class="c">1인분 재료비 \'+Number(m[6]).toLocaleString("ko-KR")+"원</em>":"")+"</span></span></a>"}).join("")||\'<p class="s">고른 재료가 모두 들어가는 메뉴가 없어요. 재료를 바꿔 보세요.</p>\'}'
              'document.getElementById("fii").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;var v=b.dataset.v,k=S.indexOf(v);if(k<0)S.push(v);else S.splice(k,1);b.classList.toggle("on",k<0);draw()});'
              'document.getElementById("fim").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;[].forEach.call(this.querySelectorAll("button"),function(x){x.classList.toggle("on",x===b)});MM=b.dataset.v;draw()});})()</script></section>')
    cheap_rows = ''.join(f'<tr><td>{n + 1}</td><td><a href="/메뉴추천/{E(m["id"])}/">{E(m["n"])}</a></td><td class="n">{"약 " if not m["_full"] else ""}{int(m["_pc"]):,}원</td><td class="n">{m["t"]}분</td></tr>' for n, m in enumerate(cheap))
    # 일주일 식단: 겹치지 않게, 국물·볶음·구이 섞기
    week, used = [], set()
    rot = sorted([m for m in D if 'dinner' in m['meal']], key=lambda m: (sum(map(ord, m['id'])) * 7 + seed) % 89)
    for d in range(7):
        day = today + datetime.timedelta(days=d)
        m = next((x for x in rot if x['id'] not in used and ('home' in x['how'])), rot[d % len(rot)])
        used.add(m['id']); week.append((day, m))
    wk = ''.join(f'<a class="{"td" if i == 0 else ""}" href="/메뉴추천/{E(m["id"])}/"><small>{dd.month}/{dd.day} {"월화수목금토일"[dd.weekday()]}</small><img class="{"ph" if m["_ph"] else ""}" src="{E(m["_img"])}" alt="{E(m["n"])}" loading="lazy" referrerpolicy="no-referrer"><b>{E(m["n"])}</b></a>' for i, (dd, m) in enumerate(week))
    seas = [('무', '달고 시원해 뭇국·조림에'), ('배추', '겨울 배추는 달아요. 배춧국·겉절이'), ('굴', '11~2월 제철. 굴국밥·굴전'), ('꼬막', '겨울 제철. 꼬막무침·비빔밥'), ('시금치', '추울수록 달아져요. 나물·된장국'), ('대파', '겨울 대파는 단맛이 강해요'), ('귤', '디저트로'), ('방어', '겨울 회로 인기')]
    vol = lambda k: (kwA.get(k) or [0])[0]
    kws = sorted([(v[0], k) for k, v in kwA.items() if re.search('아침|저녁|점심|메뉴추천|오늘뭐먹지|야식|혼밥|집밥', k) and v[0] >= 500], reverse=True)[:28]
    faq = [('아침 메뉴는 뭐가 있어요?', '10~15분이면 되는 아침으로 ' + ', '.join(m['n'] for m in D if 'breakfast' in m['meal'])[:90] + ' 등이 있어요. 위쪽 끼니 버튼에서 아침을 누르면 아침 메뉴만 남아요.'),
           ('냉장고에 있는 재료로 메뉴를 찾을 수 있어요?', '네, 재료로 찾기에서 계란·두부·김치처럼 가진 재료를 누르면 그 재료가 많이 들어가는 메뉴부터 보여 드려요.'),
           ('오늘 저녁 뭐 먹지 고민될 때 어떻게 골라요?', '누가 먹는지(혼자·둘·가족), 시간이 얼마나 있는지, 집에서 할지 밖에서 먹을지 세 가지만 정하면 금방 좁혀져요. 위쪽 버튼으로 조건을 누르면 맞는 메뉴만 남아요.'),
           ('간단한 저녁 메뉴는 뭐가 있어요?', '15분 안에 되는 메뉴로는 ' + ', '.join(m['n'] for m in D if m['t'] and m['t'] <= 15)[:80] + ' 등이 있어요.'),
           ('재료비는 어떻게 계산했어요?', '재료마다 쿠팡에서 오늘 확인한 상품값을, 그 메뉴에 실제로 쓰는 양만큼 나눠 1인분으로 계산했어요. 양을 알 수 없는 재료가 있으면 \'약\'을 붙였어요.'),
           ('추운 날 저녁 메뉴 추천해 주세요.', '국물 요리가 좋아요. ' + ', '.join(m['n'] for m in D if 'cold' in m['w'])[:70] + ' 등을 추천해요.'),
           ('혼자 먹을 저녁은요?', '혼자라면 설거지가 적은 덮밥·볶음밥·면 요리가 편해요. \'혼밥\' 버튼을 누르면 혼자 먹기 좋은 메뉴만 볼 수 있어요.')]
    body = (f'<main class="in"><nav class="crumb2" aria-label="현재 위치"><a href="/">홈</a> › <span>아침·점심·저녁 메뉴</span></nav>'
            f'<section class="bh"><h1>오늘 {ML[meal0]} 메뉴 추천<br>{today.month}월 {today.day}일 {dow}요일</h1><p>아침·점심·저녁 {len(D)}가지 메뉴마다 만드는 시간, 쿠팡 오늘 가격으로 계산한 1인분 재료비, 만드는 법 영상까지 있어요. 냉장고 재료로도 찾을 수 있어요.</p>'
            f'<div class="kp4"><div><b>{len(D)}가지</b><span>전체 메뉴</span></div><div><b>{sum(1 for m in D if "breakfast" in m["meal"])}가지</b><span>아침 메뉴</span></div><div><b>{sum(1 for m in D if m["t"] and m["t"] <= 15)}가지</b><span>15분 안에 끝</span></div><div><b>{(f'{int(cheap[0]["_pc"]):,}원') if cheap else '-'}</b><span>가장 싼 1인분 재료비</span></div></div>'
            f'<div class="dh2">{picks}</div></section>'
            '<nav class="toc" aria-label="이 페이지 목차"><a href="#l">전체 메뉴</a><a href="#i">재료로 찾기</a><a href="#c">재료비 싼 메뉴</a><a href="#k">일주일 식단</a><a href="#s">겨울 제철</a><a href="#g">고르는 법</a><a href="#f">자주 묻는 질문</a></nav>'
            '<section class="rs" id="l"><h2>조건으로 고르기</h2><p class="s">누르면 맞는 메뉴만 남아요. 정렬도 바꿀 수 있어요.</p>'
            '<div class="ft" role="group" aria-label="끼니"><button class="on" data-mm="">아침·점심·저녁</button><button data-mm="breakfast">아침</button><button data-mm="lunch">점심</button><button data-mm="dinner">저녁</button></div>'
            '<div class="ft" role="group" aria-label="걸러 보기"><button class="on" data-k="">전체</button><button data-k="q">15분 간단</button><button data-k="s">혼밥</button><button data-k="f">가족</button><button data-k="w">추운 날 국물</button><button data-k="o">배달·외식</button></div>'
            '<div class="ft" role="group" aria-label="정렬"><button class="on" data-s="">추천 순</button><button data-s="t">빨리 되는 순</button><button data-s="c">재료비 싼 순</button></div>'
            f'<div class="ml" id="ml">{lst}</div></section>' + finder +
            f'<section class="rs" id="c"><h2>재료비가 가장 싼 메뉴 TOP 10</h2><p class="s">쿠팡 오늘 가격으로, 실제로 쓰는 양만큼만 계산한 1인분 재료비예요.</p><table class="qt cmp"><thead><tr><th>#</th><th>메뉴</th><th class="n">1인분 재료비</th><th class="n">시간</th></tr></thead><tbody>{cheap_rows}</tbody></table></section>'
            f'<section class="rs" id="k"><h2>이번 주 저녁 식단표</h2><p class="s">겹치지 않게 일주일을 짰어요. 누르면 재료와 만드는 법이 나와요.</p><div class="wk">{wk}</div></section>'
            '<section class="rs" id="s"><h2>겨울 제철 재료</h2><div class="ss">' + ''.join(f'<div><b>{E(a)}</b><span>{E(b)}</span></div>' for a, b in seas) + '</div></section>'
            + (f'<section class="rs"><h2>사람들이 많이 찾는 메뉴 검색어</h2><div class="kw2">' + ''.join(f'<a href="/키워드/#/?q={E(k)}">{E(k)}</a>' for v, k in kws) + '</div></section>' if kws else '')
            + '<section class="rs" id="g"><h2>저녁 메뉴 고르는 법</h2><div class="gd"><h3>시간이 없을 때</h3><p>15분 버튼을 누르세요. 볶음밥·덮밥·면 요리처럼 팬 하나로 끝나는 메뉴가 남아요.</p><h3>장보기를 줄이고 싶을 때</h3><p>재료비 싼 순으로 정렬하면 집에 있는 재료로 되는 메뉴가 위로 와요. 메뉴를 누르면 재료마다 오늘 쿠팡 가격이 나와요.</p><h3>가족 저녁</h3><p>찌개·탕·구이처럼 한 냄비로 여럿이 나눠 먹는 메뉴가 좋아요. 아이가 있으면 맵지 않은 메뉴를 고르세요.</p></div></section>'
            + '<section class="rs faq" id="f"><h2>자주 묻는 질문</h2>' + ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faq) + '</section>'
            + pdk.credits_html([(m['n'], m['_ph']) for m in D if m.get('_ph')])
            + '<p class="disc">재료 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 재료비는 오늘 확인한 가격이며 바뀔 수 있어요.</p></main>'
            '<script>(function(){var ml=document.getElementById("ml"),cs=[].slice.call(ml.children),k="",mm="",fb=document.querySelectorAll("[data-k]"),mb=document.querySelectorAll("[data-mm]"),sb=document.querySelectorAll("[data-s]");function ap(){cs.forEach(function(c){c.hidden=(k&&(" "+c.dataset.f+" ").indexOf(" "+k+" ")<0)||(mm&&c.dataset.m.indexOf(" "+mm+" ")<0)})}'
            'mb.forEach(function(b){b.onclick=function(){mb.forEach(function(x){x.classList.toggle("on",x===b)});mm=b.dataset.mm;ap()}});'
            'fb.forEach(function(b){b.onclick=function(){fb.forEach(function(x){x.classList.toggle("on",x===b)});k=b.dataset.k;ap()}});'
            'sb.forEach(function(b){b.onclick=function(){sb.forEach(function(x){x.classList.toggle("on",x===b)});var s=b.dataset.s;var a=cs.slice();if(s)a.sort(function(x,y){return x.dataset[s]-y.dataset[s]});a.forEach(function(c){ml.appendChild(c)})}})})();</script>')
    out = tpl[:ms] + body + tpl[me:]
    for kk, v in {'{{TITLE}}': E(f'오늘 아침·점심·저녁 메뉴 추천 {today.month}월 {today.day}일 · 1인분 재료비·냉장고 재료로 찾기 | 내시간에'), '{{DESC}}': E('오늘 뭐 먹지? 아침 메뉴부터 점심·저녁까지, 15분 간단 메뉴, 혼밥·가족, 1인분 재료비 싼 순, 냉장고 재료로 찾기, 만드는 법 영상까지.'),
                  '{{HEAD}}': '<meta name="robots" content="noindex,nofollow">', '{{HOME}}': '/', '<!--LD-->': '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faq]}, ensure_ascii=False) + '</script>'}.items():
        out = out.replace(kk, v)
    side = [('상황별 메뉴', [('/메뉴추천/아침메뉴-추천/', '아침 메뉴', ''), ('/메뉴추천/간단한-저녁메뉴/', '간단한 저녁', ''), ('/메뉴추천/국물요리-추천/', '국물 요리', '')] + [(m.get('url') or f'/메뉴추천/{m["id"]}/', m['n'], f'{m["t"]}분') for m in top]),
            ('많이 찾는 검색어', [(f'/키워드/#/?q={k}', k, '') for v, k in kws[:6]])]
    rt = ('<div class="bx"><h3>재료비 싼 메뉴<small>1인분</small></h3><dl class="kv">' + ''.join(f'<dt>{E(m["n"])}</dt><dd>{int(m["_pc"]):,}원</dd>' for m in cheap[:5]) + '</dl></div>'
          + f'<div class="bx"><h3>오늘의 {ML[meal0]} 추천</h3><dl class="kv">' + ''.join(f'<dt>{E(m["n"])}</dt><dd>{E(m["why"])}</dd>' for m in top) + '</dl><a class="btn" href="#l">조건으로 골라 보기</a></div>')
    write(path, pdk.unify(out, '/메뉴추천/', side, rt))
    return len(D), [(m['n'], m['_pc']) for m in cheap]
