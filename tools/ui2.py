"""2단계 화면 기능 (시안 Stage2Guide, 2027-01-02 승인)
① 큰 가격 그래프 + 기간 버튼(1·3·6·12개월, 기록 있는 기간만 켜짐) — price_graph()
② 찜(♡/♥, 이 기기 localStorage) + 오른쪽 '찜한 상품'(찜한 뒤 가격 내림) + '최근 본' — /ui2.js (모든 페이지)
④ 검색창 자동완성 (품목·메뉴·여행·고치기·브랜드 색인 /ac-index/ + 많이 찾는 검색어) — /ui2.js
finish(OUT) 가 빌드 끝에서 /ui2.js·/ac-index/ 를 쓰고 모든 페이지에 한 줄을 붙여요."""
import json, os, re
from html import escape as E

GRAPH_CSS = ('<style>.pg2{margin-top:4px}.pg2 .pb{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 10px}.pg2 .pb button{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.14);color:#dfe1f5;border-radius:999px;padding:5px 14px;font-size:13.5px;cursor:pointer}'
             '.pg2 .pb button.on{background:rgba(138,147,255,.25);border-color:#8a93ff;color:#fff}.pg2 .pb button:disabled{opacity:.35;cursor:default}.pg2 svg{width:100%;height:auto;display:block}'
             '.pg2 .ps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-top:10px}.pg2 .ps div{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:10px;padding:8px 10px;min-width:0}'
             '.pg2 .ps span{display:block;font-size:12.5px;color:#9aa0c8}.pg2 .ps b{font-size:16px;font-weight:500;color:#e9ebff}.pg2 .pv{margin-top:10px;font-size:15px;color:#e9ebff}.pg2 .pv b{color:var(--price,#ff5c6c);font-weight:500}</style>')

GRAPH_JS = ('<script>(function(){[].forEach.call(document.querySelectorAll(".pg2[data-s]"),function(el){var S=JSON.parse(el.dataset.s),U=el.dataset.u||"",now=+el.dataset.now||0;if(!S.length)return;'
            'var last=new Date(S[S.length-1][0]),first=new Date(S[0][0]),span=(last-first)/864e5;'
            'function w(v){return Math.round(v).toLocaleString()+"원"}'
            'function draw(m){var cut=new Date(last);cut.setMonth(cut.getMonth()-m);var P=S.filter(function(x){return new Date(x[0])>=cut});if(P.length<2)P=S.slice(-2);'
            'var v=P.map(function(x){return x[1]}),lo=Math.min.apply(0,v),hi=Math.max.apply(0,v),av=v.reduce(function(a,b){return a+b},0)/v.length,rg=(hi-lo)||1,W=600,H=180;'
            'var pts=P.map(function(x,i){return[(i*(W-20)/(P.length-1||1)+10).toFixed(1),(H-18-(x[1]-lo)/rg*(H-40)).toFixed(1)]});'
            'var ay=(H-18-(av-lo)/rg*(H-40)).toFixed(1),lp=pts[pts.length-1];'
            'el.querySelector(".pc").innerHTML=\'<svg viewBox="0 0 \'+W+\' \'+H+\'" role="img" aria-label="가격 그래프"><line x1="10" x2="\'+(W-10)+\'" y1="\'+ay+\'" y2="\'+ay+\'" stroke="#9aa0c8" stroke-dasharray="4 4" stroke-width="1"/>\'+'
            '\'<polyline points="\'+pts.map(function(p){return p.join(",")}).join(" ")+\'" fill="none" stroke="#8a93ff" stroke-width="2.5" stroke-linejoin="round"/><circle cx="\'+lp[0]+\'" cy="\'+lp[1]+\'" r="5" fill="#ff5c6c"/>\'+'
            '\'<text x="12" y="14" fill="#9aa0c8" font-size="12">\'+P[0][0].slice(5).replace("-","/")+\'</text><text x="\'+(W-12)+\'" y="14" fill="#9aa0c8" font-size="12" text-anchor="end">\'+P[P.length-1][0].slice(5).replace("-","/")+\'</text></svg>\';'
            'var lab=m+"개월";el.querySelector(".ps").innerHTML="<div><span>"+lab+" 최저</span><b>"+w(lo)+U+"</b></div><div><span>평균</span><b>"+w(av)+U+"</b></div><div><span>최고</span><b>"+w(hi)+U+"</b></div>";'
            'var c=now||v[v.length-1],d=Math.round((c/av-1)*100);if(S.length<7){el.querySelector(".pv").innerHTML="가격 기록을 모으는 중이에요 <small style=\\"color:#9aa0c8\\">("+S.length+"일)</small>"}else el.querySelector(".pv").innerHTML="지금은 평균보다 <b>"+(d===0?"비슷해요":Math.abs(d)+"% "+(d<0?"싸요":"비싸요"))+"</b>"+" <small style=\\"color:#9aa0c8\\">("+P.length+"번 기록)</small>";'
            '[].forEach.call(el.querySelectorAll(".pb button"),function(b){b.classList.toggle("on",+b.dataset.m===m)})}'
            'var on=0;[].forEach.call(el.querySelectorAll(".pb button"),function(b){var m=+b.dataset.m;var need={1:0,3:31,6:92,12:183}[m];if(span<need){b.disabled=true}else{on=on||m;b.onclick=function(){draw(m)}}});draw(1)})})();</script>')


def price_graph(series, title, unit_lab='', now=None, sid='g3p', show_empty=False):
    """series: [[YYYY-MM-DD, 값], ...] (hist.json 실제 기록만). 2개 미만이면 ''."""
    S = [[d, round(v, 1)] for d, v in sorted(series) if v]
    if len(S) >= 3:   # 튀는 날(최근 15번 가운데 값의 2배 넘거나 절반 아래)은 그래프·평균·최고·최저에서 빼요
        vs = sorted(v for _, v in S[-15:]); ref = vs[len(vs) // 2] if len(vs) % 2 else (vs[len(vs) // 2 - 1] + vs[len(vs) // 2]) / 2
        K = [x for x in S if ref / 2 <= x[1] <= ref * 2]
        if len(K) < len(S) * 0.6:
            ref = S[-1][1]; K = [x for x in S if ref / 2 <= x[1] <= ref * 2]
        S = K
        if now and not (ref / 2 <= now <= ref * 2):   # 오늘 값도 튀면(묶음 수를 잘못 읽은 상품) 마지막 기록을 지금 값으로
            now = None
    if len(S) < 2:
        if show_empty:   # 기록이 거의 없을 때도 칸은 두고 모으는 중이라고 알려요
            return (f'<section class="card" id="{sid}"><h2>{E(title)}</h2><p class="sub">가격 기록을 모으는 중이에요 ({len(S)}일). '
                    '내시간에가 매일 쿠팡 가격을 기록해서, 기록이 쌓이면 여기에 가격 그래프와 평균·최저·최고가 나와요.</p></section>')
        return ''
    return (GRAPH_CSS + f'<section class="card" id="{sid}"><h2>{E(title)}</h2><div class="pg2" data-s="{E(json.dumps(S))}" data-u="{E(unit_lab)}" data-now="{now or ""}">'
            '<div class="pb"><button type="button" data-m="1">1개월</button><button type="button" data-m="3">3개월</button><button type="button" data-m="6">6개월</button><button type="button" data-m="12">12개월</button></div>'
            '<div class="pc"></div><div class="ps"></div><p class="pv"></p>'
            f'<p class="sub" style="margin-top:6px">내시간에가 매일 기록한 쿠팡 가격이에요({S[0][0][5:].replace("-", "/")}부터 {len(S)}번). 가격 기록이 쌓인 기간만 버튼이 켜져요. 점선은 평균, 빨간 점은 지금이에요.</p></div></section>' + GRAPH_JS)


def fav_attrs(pid, name, price, img, url):
    """찜 버튼을 붙일 상품 요소에 넣는 속성"""
    return f' data-fid="{E(str(pid))}" data-fn="{E(name[:60])}" data-fp="{int(price or 0)}" data-fi="{E(img or "")}" data-fu="{E(url or "")}"'


UI2_JS = r"""(function(){
var LS={g:function(k,d){try{return JSON.parse(localStorage.getItem(k))||d}catch(e){return d}},s:function(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
function esc(t){return String(t==null?"":t).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c]})}
function won(v){return(+v||0).toLocaleString("ko-KR")+"원"}
// 최근 본 (이 기기)
var R=LS.g("hl_recent",[]),T=(document.title||"").split("|")[0].trim(),P=location.pathname;
if(T&&!/\/(핫딜|장터)\/.*\?/.test(location.href)){R=R.filter(function(x){return x.u!==P});R.unshift({u:P,t:T.slice(0,40)});LS.s("hl_recent",R.slice(0,20))}
// 찜
var F=LS.g("hl_fav",{});
function seen(){[].forEach.call(document.querySelectorAll("[data-fid]"),function(el){var id=el.dataset.fid,f=F[id];if(f){f.now=+el.dataset.fp||f.now}});LS.s("hl_fav",F)}
function btns(){[].forEach.call(document.querySelectorAll("[data-fid]"),function(el){if(el.querySelector(".hlfv"))return;var b=document.createElement("button");b.type="button";b.className="hlfv";b.setAttribute("aria-label","찜하기");
 function paint(){var on=!!F[el.dataset.fid];b.textContent=on?"♥":"♡";b.classList.toggle("on",on)}paint();
 b.onclick=function(e){e.preventDefault();e.stopPropagation();var id=el.dataset.fid;if(F[id])delete F[id];else F[id]={n:el.dataset.fn,p:+el.dataset.fp,now:+el.dataset.fp,i:el.dataset.fi,u:el.dataset.fu||P,t:Date.now()};LS.s("hl_fav",F);paint();panel()};
 el.appendChild(b)})}
function panel(){var ids=Object.keys(F).sort(function(a,b){return F[b].t-F[a].t}),box=document.getElementById("hlside");if(!box)return;
 var h="<div class=\"hls\"><b class=\"t\">찜한 상품 "+ids.length+"</b>"+(ids.length?ids.slice(0,8).map(function(id){var f=F[id],d=(f.p||0)-(f.now||0);return"<a href=\""+esc(f.u)+"\">"+(f.i?"<img src=\""+esc(f.i)+"\" alt=\"\" loading=\"lazy\" referrerpolicy=\"no-referrer\">":"")+"<span>"+esc(f.n)+"<em>"+won(f.now||f.p)+(d>0?" <i>▼ 찜한 뒤 "+won(d)+" 내림</i>":"")+"</em></span></a>"}).join(""):"<p>상품의 ♡를 누르면 여기 모여요.</p>")+
 "<small>로그인 없이 이 기기에만 저장돼요.</small></div><div class=\"hls\"><b class=\"t\">최근 본 "+Math.max(0,R.length-1)+"</b>"+(R.length>1?R.slice(1,9).map(function(x){return"<a href=\""+esc(x.u)+"\"><span>"+esc(x.t)+"</span></a>"}).join(""):"<p>다른 페이지를 보면 여기 모여요.</p>")+"</div>";
 box.innerHTML=h;var mb=document.getElementById("hlmb");if(mb)mb.textContent="♡ 찜 "+ids.length+" · 최근 본 "+Math.max(0,R.length-1)}
function mount(){var r=document.querySelector("aside.r2")||document.querySelector("aside.r");var box=document.createElement("div");box.id="hlside";
 if(r&&innerWidth>=900&&getComputedStyle(r).display!=="none"){r.insertBefore(box,r.firstChild)}else{var m=document.querySelector("main")||document.body;var bt=document.createElement("button");bt.type="button";bt.id="hlmb";bt.className="hlmb";
  bt.onclick=function(){box.classList.toggle("open")};m.insertBefore(box,m.firstChild);m.insertBefore(bt,box);box.className="hlpop"}
 panel()}
// 검색 자동완성 (첫 화면은 자체 통합 검색이 있어 건너뛰어요)
function ac(){var qi=document.getElementById("qi"),qp=document.getElementById("qp");if(!qi||!qp||P==="/")return;var IDX=null,KW=[],tm;
 function load(){if(IDX)return Promise.resolve();IDX=[];return Promise.all([fetch("/ac-index/").then(function(r){return r.json()}).then(function(j){IDX=j.items||[]}).catch(function(){}),fetch("/hot-kw/").then(function(r){return r.json()}).then(function(j){KW=j.kw||[]}).catch(function(){})])}
 function nz(s){return String(s||"").toLowerCase().replace(/\s+/g,"")}
 function show(){var q=qi.value.trim(),h="";if(q){var k=nz(q),hit=IDX.filter(function(x){return nz(x[0]+" "+(x[3]||"")).indexOf(k)>-1}).sort(function(a,b){return(nz(a[0]).indexOf(k)===0?0:1)-(nz(b[0]).indexOf(k)===0?0:1)||a[0].length-b[0].length}).slice(0,400);
  var G={},O=[],cnt=0;hit.forEach(function(x){if(cnt>=8)return;var g=G[x[2]];if(!g){g=G[x[2]]=[];O.push(x[2])}if(g.length<3){g.push(x);cnt++}});
  O.forEach(function(lab){h+="<h5>"+esc(lab)+"</h5>"+G[lab].map(function(x){return"<a href=\""+esc(x[1])+"\"><em class=\"tg\">"+esc(x[2])+"</em><b>"+esc(x[0])+"</b></a>"}).join("")});
  h+="<a href=\"/찾기/?q="+encodeURIComponent(q)+"\"><em class=\"tg\">전체</em><b>‘"+esc(q)+"’ 사이트 전체에서 찾기</b></a>"}
  if(KW.length)h+="<h5>많이 찾는 검색어</h5><p style=\"display:flex;flex-wrap:wrap;gap:6px;padding:4px 8px\">"+KW.slice(0,10).map(function(w){return"<a href=\"/찾기/?q="+encodeURIComponent(w)+"\" style=\"display:inline-block;padding:4px 10px;border:1px solid var(--line);border-radius:999px;font-size:13px\">"+esc(w)+"</a>"}).join("")+"</p>";
  qp.innerHTML=h;qp.hidden=!h}
 qi.addEventListener("focus",function(){load().then(show)});qi.addEventListener("input",function(){clearTimeout(tm);tm=setTimeout(function(){load().then(show)},120)});
 document.addEventListener("click",function(e){if(!e.target.closest(".qw"))qp.hidden=true})}
function go(){seen();btns();mount();ac()}
if(document.readyState!=="loading")go();else document.addEventListener("DOMContentLoaded",go)})();"""

UI2_CSS = ('.hlfv{position:absolute;top:6px;right:6px;z-index:2;width:30px;height:30px;border-radius:50%;border:1px solid rgba(255,255,255,.2);background:rgba(20,20,30,.75);color:#fff;font-size:16px;line-height:1;cursor:pointer;padding:0}.hlfv.on{color:#ff5c6c}'
           '[data-fid]{position:relative}#hlside .hls{background:var(--card,#1c1c26);border:1px solid var(--line,#33333f);border-radius:14px;padding:12px;margin-bottom:12px}#hlside .t{display:block;color:#FFD43B;font-weight:500;font-size:15px;margin-bottom:6px}'
           '#hlside a{display:flex;gap:8px;align-items:center;padding:6px 0;color:var(--ink,#eee);text-decoration:none;font-size:13.5px;line-height:1.35;border-top:1px solid rgba(255,255,255,.06)}#hlside a img{width:40px;height:40px;border-radius:8px;object-fit:cover;background:#fff;flex:none}'
           '#hlside a span{min-width:0;overflow-wrap:anywhere}#hlside em{display:block;font-style:normal;color:var(--price,#ff5c6c);font-size:13px}#hlside em i{font-style:normal;color:#7fe08a;font-size:12px}#hlside p,#hlside small{color:#9aa0c8;font-size:12.5px;margin:4px 0 0;display:block}'
           '.hlmb{display:inline-block;margin:6px 0 8px;padding:6px 12px;border-radius:999px;border:1px solid var(--line,#33333f);background:var(--card,#1c1c26);color:var(--ink,#eee);font-size:13.5px;cursor:pointer}'
           '#hlside.hlpop{display:none}#hlside.hlpop.open{display:block}')


def _title(fp):
    try:
        m = re.search(r'<title>([^<|]*)', open(fp, encoding='utf-8').read(40000))
        return m.group(1).strip() if m else ''
    except Exception:
        return ''


# 자동완성 색인: 검색에 공개한 페이지 제목 (개별 상품·지역 업체 단위 페이지는 빼요)
AC_LAB = {'생필품': '최저가 비교', '메뉴추천': '메뉴', '여행': '여행', '고치기': '혼자 고치기', '브랜드': '브랜드',
          '착한가격업소': '착한가격 가게', '음식점': '동네 업체', '병원': '동네 업체', '전문가': '동네 업체', '안내': '동네 업체',
          '자동차정비': '동네 업체', '아파트': '동네 업체', '우리동네': '동네 업체', '아마존': '해외직구', '알리': '해외직구',
          '아마존-관세0': '해외직구', '미국차-순정부품': '해외직구', '추천': '쇼핑 가이드', '카테고리': '카테고리', '쿠폰': '쿠폰·할인',
          '핫딜': '핫딜', '장터': '장터', '진단': '진단', '경제': '생활 정보', '정보': '생활 정보', '비교': '비교'}
AC_SKIP = {'assets', 'widget', 'embed', '.well-known', 'ac-index', 'hot-kw', 'auto-deals', 'side-deals', 'nh-index', 'preview',
           '상품', '찾기', '요청', '내-요청', '답변', '정보-수정-삭제-요청', '연락처카드', '사장님-시연', '개인정보처리방침', '키워드'}
AC_LEAF = {'핫딜', '장터'}   # 글 하나하나는 빼고 첫 화면만
AC_DEEP = {'생필품', '메뉴추천', '고치기', '여행', '착한가격업소', '카테고리', '추천', '아마존', '알리', '브랜드'}   # 3단계까지 넣는 곳
AC_REGS = {'음식점', '병원', '전문가', '안내', '자동차정비', '아파트', '착한가격업소', '우리동네'}   # 지역 단위 페이지가 있는 곳
_REG = re.compile(r'(특별시|광역시|특별자치|^.+도$|도-|시-|군-|구-|[시군구]$)')


def build_index(OUT):
    items, seen = [], set()
    for root, dirs, files in os.walk(OUT):
        rel = os.path.relpath(root, OUT)
        parts = [] if rel == '.' else rel.split(os.sep)
        if parts and (parts[0] in AC_SKIP or parts[0].startswith(('_', '.'))):
            dirs[:] = []; continue
        n = len(parts)
        maxd = 1 if (parts and parts[0] in AC_LEAF) else 3 if (parts and parts[0] in AC_DEEP) else 2
        if n >= maxd:
            dirs[:] = []   # 더 깊은 곳(개별 글·지역 업체 단위)은 안 봐요
        if not parts or n > maxd or 'index.html' not in files or (parts[0] in AC_REGS and any(_REG.search(x) for x in parts[1:])):
            continue
        try:
            head = open(os.path.join(root, 'index.html'), encoding='utf-8', errors='ignore').read(40000)
        except Exception:
            continue
        if re.search(r'<meta[^>]+noindex', head):
            continue
        m = re.search(r'<title>([^<|]*)', head)
        t = m.group(1).strip() if m else ''
        if not t or t in seen:
            continue
        seen.add(t)
        lab = AC_LAB.get(parts[0], '안내')
        if parts[0] == '메뉴추천' and n >= 2 and parts[1] == '재료':
            lab = '재료 사전'
        url = '/' + '/'.join(parts) + '/'
        items.append([t[:48], url, lab, parts[-1].replace('-', ' ')])
    return items


def finish(OUT):
    """ui2.js 쓰기, 검색 색인 만들기, 모든 페이지에 한 줄 붙이기"""
    open(os.path.join(OUT, 'ui2.js'), 'w', encoding='utf-8').write(UI2_JS)
    items = build_index(OUT)
    os.makedirs(os.path.join(OUT, 'ac-index'), exist_ok=True)
    json.dump({'items': items}, open(os.path.join(OUT, 'ac-index', 'index.html'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    tag = f'<style>{UI2_CSS}</style><script src="/ui2.js" defer></script>'
    n = 0
    for root, dirs, files in os.walk(OUT):
        rel0 = os.path.relpath(root, OUT).split(os.sep)[0]
        if rel0 in ('assets', 'widget', 'embed', '.well-known', 'ac-index', 'hot-kw', 'auto-deals', 'side-deals', 'nh-index'):
            continue
        for fn in files:
            if not fn.endswith('.html'):
                continue
            fp = os.path.join(root, fn)
            s = open(fp, encoding='utf-8', errors='ignore').read()
            if '/ui2.js' in s or '</body>' not in s or '<head' not in s:
                continue
            open(fp, 'w', encoding='utf-8').write(s.replace('</body>', tag + '</body>', 1)); n += 1
    print('2단계 화면(찜·최근 본·자동완성) 붙인 페이지:', n, '· 검색 색인', len(items))
