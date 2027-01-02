"""다나와식 필터·정렬·비교 칸 (품목 가이드 시안용). 상품 이름에서 형태·평량·매수·팩 수·용도를 읽어요."""
import json, re
from html import escape as E

def attrs(n):
    a = {}
    m = re.search(r'(\d{2,3})\s*(?:g|gsm|평량)', n); a['gsm'] = int(m.group(1)) if m and 30 <= int(m.group(1)) <= 120 else None
    a['form'] = '캡형' if '캡' in n else ('리필' if '리필' in n else ('휴대용' if re.search('휴대|미니|포켓', n) else '기타'))
    a['use'] = '아기용' if re.search('아기|유아|신생아|베이비|순둥|베베', n) else ('청소용' if re.search('청소|업소|주방', n) else '일반')
    m = re.search(r'(\d+)\s*매', n); a['per'] = int(m.group(1)) if m else None
    m = re.search(r'(\d+)\s*(?:팩|개)(?!\s*[매입])', n); a['packs'] = int(m.group(1)) if m else None
    a['brand'] = n.split()[0]
    return a

CSS = ('<style>.gf{display:flex;flex-wrap:wrap;gap:6px 14px;margin:6px 0 10px}.gf div{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.gf b{font-size:12.5px;color:#9aa0c8;font-weight:400;margin-right:2px}'
       '.gf button{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.12);color:#dfe1f5;border-radius:999px;padding:4px 11px;font-size:13px;cursor:pointer}.gf button.on{background:rgba(138,147,255,.22);border-color:#8a93ff;color:#fff}'
       '.gsort{display:flex;gap:12px;font-size:13px;margin:4px 0 8px;flex-wrap:wrap}.gsort a{color:#9aa0c8;cursor:pointer;text-decoration:none}.gsort a.on{color:#FFD43B}'
       '.gp{display:grid;grid-template-columns:64px 1fr auto;gap:10px;align-items:center;padding:10px 4px;border-top:1px solid rgba(255,255,255,.07)}.gp img{width:64px;height:64px;border-radius:10px;object-fit:cover;background:#fff}'
       '.gp .nm{color:#e9ebff;font-size:14px;line-height:1.35;text-decoration:none}.gp .sp{display:flex;flex-wrap:wrap;gap:4px;margin-top:4px}.gp .sp span{font-size:11.5px;color:#b9bdd9;background:rgba(255,255,255,.06);border-radius:5px;padding:1px 6px}'
       '.gp .pr{text-align:right;white-space:nowrap}.gp .pr b{display:block;color:var(--price,#ff5c6c);font-size:16px}.gp .pr small{color:#9aa0c8;font-size:12px}.gp label{display:block;margin-top:4px;font-size:12px;color:#c9ccff;cursor:pointer}'
       '.gvs{position:sticky;bottom:10px;display:none;background:#23233a;border:1px solid #8a93ff;border-radius:12px;padding:10px 14px;margin-top:10px;justify-content:space-between;align-items:center;color:#e9ebff}.gvs button{background:#8a93ff;color:#111;border:0;border-radius:8px;padding:6px 12px;cursor:pointer}'
       '.gvt{width:100%;border-collapse:collapse;margin-top:10px}.gvt th,.gvt td{border-top:1px solid rgba(255,255,255,.08);padding:7px;font-size:13px;color:#dfe1f5;text-align:left;vertical-align:top}.gvt th{color:#9aa0c8;font-weight:400;white-space:nowrap}'
       '@media (max-width:720px){.gp{grid-template-columns:52px 1fr}.gp img{width:52px;height:52px}.gp .pr{grid-column:2;text-align:left}}</style>')

def block(items, unit):
    rows = []
    for x in items:
        a = attrs(x['n'])
        rows.append({'n': x['n'], 'l': x['l'], 'i': x['i'], 'p': x['p'], 'up': round(x['up']) if x.get('up') else None, 'r': bool(x.get('r')), 'd': (x['usual'] - x['p']) if x.get('usual') and x['usual'] > x['p'] else 0, **a})
    js = ('<script>(function(){var D=' + json.dumps(rows, ensure_ascii=False) + ',U=' + json.dumps(unit, ensure_ascii=False) + ',F={form:"",use:"",rk:0,gsm:""},S="up",C=[];'
          'function e(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;"}[c]})}'
          'function ok(x){return(!F.form||x.form==F.form)&&(!F.use||x.use==F.use)&&(!F.rk||x.r)&&(!F.gsm||(F.gsm=="t"?x.gsm>=60:x.gsm&&x.gsm<60))}'
          'function draw(){var L=D.filter(ok).sort(function(a,b){if(S=="up")return(a.up||1e9)-(b.up||1e9);if(S=="p")return a.p-b.p;return b.d-a.d});'
          'document.getElementById("gfn").textContent=L.length+"개";document.getElementById("gfl").innerHTML=L.map(function(x){var i=D.indexOf(x);return\'<div class="gp"><img src="\'+e(x.i)+\'" alt="" loading="lazy" referrerpolicy="no-referrer"><div><a class="nm" href="\'+e(x.l)+\'" target="_blank" rel="nofollow sponsored noopener">\'+e(x.n)+\'</a><div class="sp"><span>\'+e(x.form)+\'</span><span>\'+e(x.use)+\'</span>\'+(x.gsm?\'<span>평량 \'+x.gsm+\'g</span>\':"")+(x.per?\'<span>\'+x.per+\'매\'+(x.packs?"×"+x.packs:"")+\'</span>\':"")+(x.r?\'<span>로켓배송</span>\':"")+(x.d?\'<span style="color:#7fe08a">평소보다 \'+x.d.toLocaleString()+\'원↓</span>\':"")+\'</div></div><div class="pr">\'+(x.up?\'<b>\'+x.up.toLocaleString()+\'원</b><small>\'+U+\'당 · \':\'<b>\'+x.p.toLocaleString()+\'원</b><small>\')+x.p.toLocaleString()+\'원</small><label><input type="checkbox" data-i="\'+i+\'"\'+(C.indexOf(i)>=0?" checked":"")+\'> 비교 담기</label></div></div>\'}).join("")||"<p class=sub>조건에 맞는 상품이 없어요.</p>"}'
          'document.addEventListener("click",function(ev){var t=ev.target;if(t.dataset&&t.dataset.f){F[t.dataset.f]=F[t.dataset.f]==t.dataset.v?"":t.dataset.v;if(t.dataset.f=="rk")F.rk=F.rk?1:0;[].forEach.call(document.querySelectorAll("[data-f="+t.dataset.f+"]"),function(b){b.classList.toggle("on",String(F[b.dataset.f])==b.dataset.v)});draw()}'
          'if(t.dataset&&t.dataset.s){S=t.dataset.s;[].forEach.call(document.querySelectorAll("[data-s]"),function(b){b.classList.toggle("on",b==t)});draw()}'
          'if(t.id=="gvb"){var R=C.map(function(i){return D[i]});document.getElementById("gvt").innerHTML="<table class=gvt><tr><th></th>"+R.map(function(x){return"<td><b>"+e(x.n.slice(0,30))+"</b></td>"}).join("")+"</tr>"+[["판매가",function(x){return x.p.toLocaleString()+"원"}],[U+"당",function(x){return x.up?x.up.toLocaleString()+"원":"-"}],["형태",function(x){return x.form}],["용도",function(x){return x.use}],["평량",function(x){return x.gsm?x.gsm+"g":"-"}],["매수",function(x){return x.per?x.per+"매"+(x.packs?"×"+x.packs:""):"-"}],["배송",function(x){return x.r?"로켓배송":"일반"}]].map(function(r){return"<tr><th>"+r[0]+"</th>"+R.map(function(x){return"<td>"+r[1](x)+"</td>"}).join("")+"</tr>"}).join("")+"</table>"}});'
          'document.addEventListener("change",function(ev){var t=ev.target;if(t.dataset&&t.dataset.i){var i=+t.dataset.i,k=C.indexOf(i);if(t.checked&&k<0&&C.length<4)C.push(i);else if(!t.checked&&k>=0)C.splice(k,1);else t.checked=false;var v=document.getElementById("gvs");v.style.display=C.length?"flex":"none";document.getElementById("gvc").textContent=C.length}});draw()})();</script>')
    h = (CSS + '<section class="card" id="g2"><h2>조건으로 골라 보기 <small id="gfn" style="color:#9aa0c8;font-size:13px;font-weight:400"></small></h2>'
         '<div class="gf"><div><b>형태</b><button data-f="form" data-v="캡형">캡형</button><button data-f="form" data-v="리필">리필</button><button data-f="form" data-v="휴대용">휴대용</button></div>'
         '<div><b>용도</b><button data-f="use" data-v="아기용">아기용</button><button data-f="use" data-v="일반">일반</button><button data-f="use" data-v="청소용">청소·업소용</button></div>'
         '<div><b>두께</b><button data-f="gsm" data-v="t">도톰 60g↑</button><button data-f="gsm" data-v="n">얇은 60g↓</button></div>'
         '<div><b>배송</b><button data-f="rk" data-v="1">로켓배송만</button></div></div>'
         f'<div class="gsort"><a data-s="up" class="on">{E(unit)}당 싼 순</a><a data-s="p">낮은 가격순</a><a data-s="d">많이 내린 순</a></div>'
         '<div id="gfl"></div><div class="gvs" id="gvs"><span>비교함 <b id="gvc">0</b>개 (최대 4개)</span><button id="gvb">나란히 비교</button></div><div id="gvt"></div>'
         '<p class="sub" style="margin-top:8px">형태·용도·두께는 상품 이름에서 읽은 거예요. 정확한 정보는 쿠팡 상세 화면에서 확인하세요.</p></section>')
    return h + js
