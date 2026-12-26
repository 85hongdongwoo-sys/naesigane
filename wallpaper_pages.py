"""셀프 도배 계산기 (/고치기/셀프-도배/)

벽지 규격: 실크 폭 106cm·길이 15.6m, 합지(광폭) 폭 93cm·길이 17.75m — 둘 다 1롤 약 16.5㎡(5평).
  출처: 아정당 벽지 가이드(폭·1롤 5평·로스 10~15%) https://www.ajd.co.kr/contents/basic-tip/interior/guide/벽지
업체 비용: 숨고 '도배비용 평형별 기준표'(벽지만 교체, 천장·철거·보수 제외, 2026-11-20 수정) https://soomgo.com/blog/interior/도배비용/
계산은 브라우저에서 해요 (줄 수 방식: 벽 둘레 ÷ 벽지 폭 → 필요한 폭 수, 1롤에서 나오는 폭 수로 나눔).
"""
SRC_SIZE = ('아정당 벽지 가이드', 'https://www.ajd.co.kr/contents/basic-tip/interior/guide/%EB%B2%BD%EC%A7%80')
SRC_COST = ('숨고 도배비용 평형별 기준표 (2026년 11월 수정)', 'https://soomgo.com/blog/interior/%eb%8f%84%eb%b0%b0%eb%b9%84%ec%9a%a9/')
COST = [(5, 30, 60, 50, 80), (10, 60, 100, 90, 130), (15, 90, 150, 130, 200), (20, 150, 250, 200, 350), (30, 250, 350, 350, 450), (40, 300, 450, 400, 500)]  # 평, 합지 최소·최대, 실크 최소·최대 (만 원)
PICKS = [('풀바른 실크벽지 셀프도배', '풀이 발라져 있어 물만 적셔 붙여요. 처음 하는 분께 가장 쉬워요.'),
         ('합지벽지 도배풀', '합지는 풀을 직접 발라요. 값이 저렴하지만 손이 더 가요.'),
         ('도배 도구 세트', '솔·헤라·커터칼·롤러가 같이 들어 있어요.')]
KWS = [k for k, _ in PICKS]


def build_wallpaper(H):
    from menu_pages import CSS, AB, ABS
    E, url_path, page, write, cp_href = H['E'], H['url_path'], H['page'], H['write'], H['cp_href']
    def link(kw):
        u = cp_href(kw)
        return u if u.startswith('https://link.coupang.com/') else None
    p = url_path('고치기', '셀프-도배')
    AD = '이 페이지의 쿠팡 링크는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. 수수료는 구매 가격에 더해지지 않아요.'
    rows = [(k, d, link(k)) for k, d in PICKS]
    rows = [r for r in rows if r[2]]
    picks = ('<section class="sec"><h2>셀프 도배에 필요한 것</h2>' + ''.join(
        f'<div class="dl"><div><b>{E(k)}</b><span class="sub" style="font-size:13px">{E(d)}</span></div>'
        f'<a class="{ABS}" href="{E(l)}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기<span class="adt">광고</span></a></div>' for k, d, l in rows) + '</section>') if rows else ''
    def chips(g, opts, sel=0):
        return ''.join(f'<button type="button" class="seed-chip__root seed-chip__root--variant_outlineStrong seed-chip__root--size_medium seed-chip__root--size_medium-layout_withText" data-{g}="{v}"{" data-checked" if i == sel else ""}>'
                       f'<span class="seed-chip__label">{E(n)}</span></button>' for i, (v, n) in enumerate(opts))
    def num(id_, label, val, step, unit):
        return (f'<label style="flex:1;min-width:0"><span class="sub" style="font-size:13px;display:block;margin-bottom:4px">{E(label)}</span>'
                f'<span style="display:flex;align-items:center;gap:6px"><input id="{id_}" type="number" inputmode="decimal" min="0" step="{step}" value="{val}" '
                f'style="width:100%;min-width:0;height:48px;padding:0 12px;border:1px solid #DDD;border-radius:8px;font:inherit;font-size:17px"><span class="sub">{E(unit)}</span></span></label>')
    cost_tab = ('<table class="ing"><tr><th style="text-align:left">집 크기</th><th style="text-align:right">합지</th><th style="text-align:right">실크</th></tr>'
                + ''.join(f'<tr><td>{py}평</td><td class="p" style="font-weight:600">{a}~{b}만 원</td><td class="p">{c}~{d}만 원</td></tr>' for py, a, b, c, d in COST)
                + f'</table><p class="sub" style="font-size:12.5px;margin-top:8px">업체 비용: <a href="{SRC_COST[1]}" target="_blank" rel="nofollow noopener">{E(SRC_COST[0])}</a>. 벽지만 바꾸는 기준이라 천장·기존 벽지 철거·곰팡이 보수는 따로 붙어요.</p>')
    bl = link('풀바른 실크벽지 셀프도배')
    BAR = ('<div class="bar"><div class="bs"><small id="barS">처음이라면 풀바른 벽지가 쉬워요</small><b id="barB">셀프 도배 벽지</b></div>'
           + (f'<a class="{AB} ab-main" href="{E(bl)}" target="_blank" rel="sponsored nofollow noopener">쿠팡에서 보기<span class="adt">광고</span></a>' if bl else f'<a class="{AB} ab-main" href="/">오늘 특가 보기</a>') + '</div>')
    COSTJS = '[' + ','.join(f'[{py},{a},{b},{c},{d}]' for py, a, b, c, d in COST) + ']'
    JS = '''<script>(function(){var $=function(i){return document.getElementById(i)},T='silk',M='size',C=0,P=0;
var W={silk:[1.06,15.6,'실크'],hap:[0.93,17.75,'합지']},CO=''' + COSTJS + ''';
function v(i){var x=parseFloat($(i).value);return isFinite(x)&&x>0?x:0}
function calc(){var w=W[T],h=v('ht')||2.3,per,area,py;
if(M==='size'){var a=v('w1'),b=v('w2');per=2*(a+b);py=a*b/3.3058}else{py=v('py');var s=Math.sqrt(py*3.3058*0.8);per=4*s}
var doors=v('dr'),wins=v('wn'),gross=per*h,open=doors*0.9*2.1+wins*1.5*1.2,net=Math.max(0,gross-open);
var strip=h+0.1,per_roll=Math.floor(w[1]/strip),loss=P?1.15:1.1;
var strips=Math.ceil(per/w[0]*(gross?net/gross:0)*loss),rolls=per_roll?Math.ceil(strips/per_roll):0;
var cA=0,cR=0;if(C){cA=(M==='size'?v('w1')*v('w2'):py*3.3058*0.8);cR=Math.ceil(cA*loss/(w[0]*w[1]))}
var tot=rolls+cR;var r=$('res');if(!per||!tot){r.hidden=true;return}
var row=CO.reduce(function(b,x){return Math.abs(x[0]-py)<Math.abs(b[0]-py)?x:b},CO[0]),lo=T==='silk'?row[3]:row[1],hi=T==='silk'?row[4]:row[2];
r.innerHTML='<p class="sub" style="margin:0">'+w[2]+' 벽지 · 폭 '+Math.round(w[0]*100)+'cm · 1롤 '+w[1]+'m</p><h2 style="margin:4px 0 2px">'+w[2]+' 벽지 <b style="font-size:30px;color:#2E3192">'+tot+'롤</b> 필요해요</h2>'
+'<div class="tl"><div><small>벽</small><b>'+rolls+'롤</b><span class="sub" style="font-size:12px">'+net.toFixed(1)+'㎡</span></div><div><small>천장</small><b>'+(C?cR+'롤':'안 함')+'</b><span class="sub" style="font-size:12px">'+(C?cA.toFixed(1)+'㎡':'-')+'</span></div><div><small>여유분</small><b>'+(P?'15%':'10%')+'</b><span class="sub" style="font-size:12px">'+(P?'무늬 맞춤':'민무늬')+'</span></div></div>'
+'<h3>어떻게 셌나요</h3><ol class="steps"><li>벽 둘레 '+per.toFixed(1)+'m ÷ 벽지 폭 '+Math.round(w[0]*100)+'cm = 세로로 붙일 줄 수예요. 문·창문 만큼 빼고, 여유분을 더해 <span style="font-weight:800">'+strips+'줄</span>이에요.</li>'
+'<li>한 줄은 천장 높이 + 위아래 여유 10cm = '+strip.toFixed(2)+'m라서, 1롤('+w[1]+'m)에서 '+per_roll+'줄이 나와요.</li>'
+'<li>'+strips+'줄 ÷ '+per_roll+'줄 = 벽 '+rolls+'롤'+(C?', 천장은 면적으로 '+cR+'롤':'')+'이에요.</li></ol>'
+'<div class="vs"><div class="best"><small>셀프로 하면</small><b>벽지 '+tot+'롤</b><span class="sub" style="font-size:12.5px;display:block">+ '+(T==='hap'?'도배풀·':'')+'도구</span></div><div><small>업체에 맡기면 ('+row[0]+'평 기준)</small><b>'+lo+'~'+hi+'만 원</b><span class="sub" style="font-size:12.5px;display:block">벽지만 교체 기준</span></div></div>';
r.hidden=false;$('barS').textContent=w[2]+' 벽지 '+tot+'롤 필요';$('barB').textContent=T==='silk'?'풀바른 실크벽지':'합지벽지·도배풀'}
function chip(k,cb){document.querySelectorAll('[data-'+k+']').forEach(function(b){b.addEventListener('click',function(){document.querySelectorAll('[data-'+k+']').forEach(function(x){x.toggleAttribute('data-checked',x===b)});cb(b.dataset[k]);calc()})})}
chip('t',function(x){T=x});chip('m',function(x){M=x;$('bySize').hidden=x!=='size';$('byPy').hidden=x==='size'});chip('c',function(x){C=+x});chip('p',function(x){P=+x});
['w1','w2','py','ht','dr','wn'].forEach(function(i){$(i).addEventListener('input',calc)});calc()})()</script>'''
    body = (f'<div class="mn"><section class="hero" style="padding-bottom:0"><h1>셀프 도배 계산기</h1>'
            '<p class="sub">방 크기를 넣으면 벽지가 몇 롤 필요한지, 업체에 맡기면 얼마쯤인지 바로 보여 드려요.</p>'
            f'<p class="ad">{E(AD)}</p></section>'
            '<section class="sec" id="ask"><h2>우리 방 크기</h2>'
            f'<h3>재는 방법</h3><div class="row">{chips("m", [("size", "가로·세로로"), ("py", "평수로")])}</div>'
            f'<div id="bySize" class="row" style="margin-top:10px">{num("w1", "가로", "3.6", "0.1", "m")}{num("w2", "세로", "3.0", "0.1", "m")}</div>'
            f'<div id="byPy" class="row" style="margin-top:10px" hidden>{num("py", "방 평수 (바닥)", "4", "0.5", "평")}</div>'
            f'<div class="row" style="margin-top:10px">{num("ht", "천장 높이", "2.3", "0.05", "m")}{num("dr", "문", "1", "1", "개")}{num("wn", "창문", "1", "1", "개")}</div>'
            f'<h3>벽지 종류</h3><div class="row">{chips("t", [("silk", "실크 (106cm)"), ("hap", "합지 (93cm)")])}</div>'
            f'<h3>천장도 바르나요?</h3><div class="row">{chips("c", [("0", "벽만"), ("1", "천장도")])}</div>'
            f'<h3>무늬를 맞춰 붙이나요?</h3><div class="row">{chips("p", [("0", "민무늬"), ("1", "무늬 있음")])}</div></section>'
            '<section class="sec" id="res" hidden></section>'
            f'<section class="sec"><h2>업체에 맡기면 얼마?</h2>{cost_tab}</section>'
            '<section class="sec"><h2>처음 하는 분이 자주 하는 실수</h2><ol class="steps">'
            '<li>벽지를 딱 맞게 사면 모자라요. 자르다 버리는 양이 있어서 10%(무늬 벽지는 15%)는 더 사요.</li>'
            '<li>곰팡이 핀 벽 위에 그대로 붙이면 다시 피어요. 곰팡이 제거제로 닦고 말린 뒤 붙여요.</li>'
            '<li>실크 벽지는 기존 벽지를 떼고 붙여야 들뜨지 않아요. 합지는 기존 벽지 위에 덧붙여도 돼요.</li>'
            '<li>천장은 혼자 하기 어려워요. 두 사람이 하거나 천장만 업체에 맡기는 것도 방법이에요.</li></ol>'
            f'<p class="sub" style="font-size:12.5px;margin-top:8px">벽지 규격·여유분: <a href="{SRC_SIZE[1]}" target="_blank" rel="nofollow noopener">{E(SRC_SIZE[0])}</a> (실크 폭 106cm, 합지 폭 93cm, 1롤 약 5평)</p></section>'
            + picks
            + '<p class="lic">버튼·칩: <a href="/menu/SEED-LICENSE.txt">SEED Design (Apache License 2.0)</a></p>' + BAR + '</div>' + JS)
    faq = [{'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': '벽지 1롤로 몇 평을 바를 수 있나요?', 'acceptedAnswer': {'@type': 'Answer', 'text': '실크(폭 106cm, 길이 15.6m)와 합지(폭 93cm, 길이 17.75m) 모두 1롤이 약 16.5㎡, 5평 정도예요. 바닥 평수가 아니라 벽 면적 기준이에요.'}},
        {'@type': 'Question', 'name': '방 하나 도배하려면 벽지가 몇 롤 필요한가요?', 'acceptedAnswer': {'@type': 'Answer', 'text': '가로 3.6m·세로 3m·천장 높이 2.3m 방에 문 1개·창문 1개면, 실크 벽지로 벽만 3롤쯤 필요해요. 여유분 10%를 넣은 값이에요.'}},
        {'@type': 'Question', 'name': '업체에 도배를 맡기면 얼마인가요?', 'acceptedAnswer': {'@type': 'Answer', 'text': '숨고 기준표로 20평은 합지 150만~250만 원, 실크 200만~350만 원, 30평은 합지 250만~350만 원, 실크 350만~450만 원이에요. 천장·철거·보수는 따로예요.'}}]}]
    write(p, page('셀프 도배 계산기 - 벽지 몇 롤 필요할까? 업체 도배 비용 비교 | 내시간에',
                  '방 가로·세로나 평수를 넣으면 실크·합지 벽지가 몇 롤 필요한지 바로 계산해요. 평수별 업체 도배 비용(합지·실크)과 셀프 도배 실수까지 정리했어요.',
                  p, body, [('홈', '/'), ('혼자 고치기', url_path('고치기')), ('셀프 도배 계산기', p)], faq, extra_head=CSS + '<style>.mn .tl{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:12px}.mn .tl div{padding:12px;border-radius:8px;background:#FAFAFA;border:1px solid #F0F0F0;text-align:center}.mn .tl small{display:block;color:#4E5968;font-size:12.5px;font-weight:700}.mn .tl b{font-size:20px;display:block}.mn .tl span{display:block}.mn .ing th{font-size:12.5px;color:#8B95A1;font-weight:600;padding:6px 2px;border-bottom:1px solid var(--line)}</style>'))
    # 혼자 고치기 첫 화면에 새 도구 입구
    import os
    fp = os.path.join(H['OUT'], url_path('고치기').strip('/'), 'index.html')
    if os.path.exists(fp):
        h = open(fp, encoding='utf-8').read()
        tools = [(url_path('고치기', '동파-위험'), '동파 위험 체크', '오늘 우리 동네 수도가 얼까?'), (url_path('고치기', '보일러-에러코드'), '보일러 에러코드', '화면 숫자 뜻과 지금 할 것'),
                 (p, '셀프 도배 계산기', '벽지 몇 롤? 업체 비용 비교')]
        card = ('<nav class="card" aria-label="바로 쓰는 도구"><h2>바로 쓰는 도구</h2>' + ''.join(
            f'<a class="dl" style="text-decoration:none;color:inherit;display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #EEEFF4" href="{E(u)}"><span><b>{E(n)}</b><span class="muted" style="display:block;font-size:13px">{E(d)}</span></span><span aria-hidden="true">›</span></a>' for u, n, d in tools) + '</nav>')
        if '바로 쓰는 도구' not in h and '</section>' in h:
            i = h.index('</section>') + len('</section>')
            open(fp, 'w', encoding='utf-8').write(h[:i] + card + h[i:])
    print(f'셀프 도배 계산기: 쿠팡 링크 {len(rows)}/{len(PICKS)}')
    return [p]
