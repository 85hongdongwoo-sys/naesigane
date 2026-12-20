#!/usr/bin/env python3
"""인스타 릴스(세로 9:16) 자동 제작.

deals.json(쿠팡 골드박스) → 상품 4개 → 날짜·마감 타이머가 크게 보이는 13초 영상.
사용: reel_make.py --deals deals.json --slot am|pm --out out/  [--used used.json]
결과: out/reel.mp4, out/cover.jpg, out/reel.json(캡션·상품 링크)
"""
import argparse, base64, re, datetime, json, os, shutil, subprocess, sys, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument('--deals', required=True)
ap.add_argument('--slot', default='am')
ap.add_argument('--out', default='out')
ap.add_argument('--used', default='')          # 이미 쓴 상품 id 목록(json 배열)
ap.add_argument('--fps', type=int, default=24)
ap.add_argument('--toss', default='')        # data/deals/toss.json — 오늘 것이 있으면 토스 위주
ap.add_argument('--music', default='')       # 저작권 걱정 없는 기존 음원(mp3 경로)
ap.add_argument('--credit', default='')      # 음원 출처 표기(CC BY)
ap.add_argument('--intro', default='')       # AI 가상인물(할아버지) 춤 영상 — 앞에 붙임
ap.add_argument('--yt', action='store_true')  # 유튜브 쇼츠용: DM 대신 '링크는 프로필 링크로'
ap.add_argument('--noimg', action='store_true')  # 이미지 못 받는 환경에서 시험용
a = ap.parse_args()

KST = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(KST)
os.makedirs(a.out, exist_ok=True)
D = json.load(open(a.deals, encoding='utf-8'))
used = set(json.load(open(a.used)) if a.used and os.path.exists(a.used) else [])

TOSS = []
if a.toss and os.path.exists(a.toss):
    tj = json.load(open(a.toss, encoding='utf-8'))
    if tj.get('date') == now.strftime('%Y-%m-%d'):
        def _live(t):
            try:
                return not t.get('ends') or datetime.datetime.fromisoformat(t['ends']) > now
            except ValueError:
                return True
        TOSS = [t for t in tj.get('items', []) if t.get('url') and t.get('img') and not t.get('soldout') and _live(t)]
MODE = 'toss' if len(TOSS) >= 3 else 'coupang'
if MODE != 'toss':   # (2026-12-20) 릴스·스레드는 토스 선착순 상품만
    print('오늘 토스 선착순 상품이 3개 안 돼서 이번 편은 쉬어요'); sys.exit(2)
SKIP = ('체크인', '입장권', '스튜디오', '스위트', '객실', '호텔', '리조트', '항공')
cands = []
_gd = (D.get('gold') or {}).get('d', '')
if _gd != now.strftime('%Y-%m-%d'):                # 오늘 골드박스가 아니면 쓰지 않음(어제 특가 금지)
    print('골드박스 날짜가 오늘이 아니에요:', _gd)
for it in ((D.get('gold') or {}).get('items', []) if _gd == now.strftime('%Y-%m-%d') else []):
    l = it.get('l', '')
    if 'AFFTDP' in l or any(s in it.get('n', '') for s in SKIP) or not it.get('i'):
        continue
    cands.append(it)
fresh = [c for c in cands if c['id'] not in used]
if len(fresh) < 4:
    fresh = cands
pick = (fresh[3:6] if a.slot == 'pm' and len(fresh) >= 6 else fresh[6:9] if a.slot == 'nt' and len(fresh) >= 9 else fresh[:3])
if MODE == 'toss':
    tl = [{'id': t['url'].rsplit('/', 1)[-1], 'n': t['name'], 'p': int(t.get('price') or 0), 'was': int(t.get('was') or 0), 'l': t['url'], 'i': t['img'], 'r': False,
           'rating': t.get('rating'), 'low': t.get('low')} for t in TOSS]
    tl = [t for t in tl if t['was'] > t['p'] > 0 and t['p'] <= t['was'] * 0.5]   # (2026-12-20) 카톡방처럼 -50% 이상만
    if len(tl) < 2:
        print('오늘 -50% 이상 선착순 상품이 모자라서 이번 편은 쉬어요:', len(tl)); sys.exit(2)
    tl = [t for t in tl if t['id'] not in used] or tl   # 이미 올린 상품은 건너뜀
    tl.sort(key=lambda t: (0 if t['p'] else 1, -((1 - t['p'] / t['was']) if t['was'] > t['p'] > 0 else 0)))   # 가격 나온 것 먼저, 할인율 큰 순
    pick = tl[:3] if a.slot in ('am', 'nt') else (tl[3:6] or tl[:3])
    if a.slot.startswith('g'):                      # g0·g1·g2: 3개씩 나눠 여러 편
        g = int(a.slot[1:] or 0); pick = tl[g * 3:(g + 1) * 3] or tl[:3]
if len(pick) < (2 if a.slot.startswith('g') else 3):   # 여러 편 나눌 때 마지막 편은 2개도 OK
    print('오늘 파는 상품이 부족해요:', len(pick)); sys.exit(2)


def img64(url, i):
    if a.noimg:
        return ''
    p = os.path.join(a.out, f'p{i}.jpg')
    if os.path.exists(url):                                  # 시험용 로컬 그림
        return 'data:image/jpeg;base64,' + base64.b64encode(open(url, 'rb').read()).decode()
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20) as r, open(p, 'wb') as f:
            f.write(r.read())
        ext = 'png' if url.lower().endswith('.png') else 'jpeg'
        return f'data:image/{ext};base64,' + base64.b64encode(open(p, 'rb').read()).decode()
    except Exception as e:
        print('이미지 실패', url, e)
        return ''


WD = '월화수목금토일'[now.weekday()]
DATE = f'{now.month}월 {now.day}일 ({WD})'
end = now.replace(hour=23, minute=59, second=59, microsecond=0)
left0 = max(60, int((end - now).total_seconds()))


def short(n, k=22):
    n = n.strip()
    return n if len(n) <= k else n[:k - 1] + '…'


items = [{'n': it['n'], 'p': (f"{it['p']:,}원" if it['p'] else ''), 'was': (f"{it['was']:,}원" if it.get('was', 0) > it['p'] > 0 else ''),
          'off': (int((1 - it['p'] / it['was']) * 100) if it.get('was', 0) > it['p'] > 0 else 0), 'img': img64(it['i'], k), 'rocket': it.get('r'),
          'rating': it.get('rating'), 'low': it.get('low')} for k, it in enumerate(pick)]
_offs = [it.get('off', 0) for it in items]
_n = len(items)
import random as _rh
_rh.seed(now.strftime('%Y%m%d') + a.slot + 'h')
_hooks = [('오늘만 열리는', f'대박 특가 {_n}가지'), ('이 가격 실화?', f'대박 특가 {_n}가지'), ('밤 12시면 끝!', f'대박 특가 {_n}가지'),
          ('지금 안 사면 손해', f'대박 특가 {_n}가지'), ('선착순 마감 전에', f'대박 특가 {_n}가지')]
if _offs and min(_offs) >= 50:
    _hooks = [('반값 넘게 빠진', f'대박 특가 {_n}가지'), ('-50% 실화?', f'대박 특가 {_n}가지')]
h1, h2 = _rh.choice(_hooks)

masc = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'img', 'mascot.png')
_gp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'grandpa_profile_480.jpg')
if a.intro and os.path.exists(_gp):
    masc = _gp
masc64 = ''  # (2026-12-19) 캐릭터 그림 삭제

T_INTRO, T_ITEM, T_OUT = (0.0 if a.intro and os.path.exists(a.intro) else 1.8), 2.7, 3.0
KW = '득템'
DUR = T_INTRO + T_ITEM * len(items) + T_OUT

html = r'''<!doctype html><html><head><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:"Noto Sans CJK KR","Noto Sans KR",sans-serif;background:#eef0ff;color:#191f28;letter-spacing:-2px}
.st{-webkit-text-stroke:14px #000;paint-order:stroke fill;color:#fff}
.chip{position:absolute;left:50%;top:205px;transform:translateX(-50%);white-space:nowrap;background:#191f28;color:#fff;font-size:44px;font-weight:800;padding:14px 34px;border-radius:999px;letter-spacing:-1px}
.chip b{color:#2EE6C8;font-variant-numeric:tabular-nums;margin-left:10px}
.sc{position:absolute;left:0;right:0;top:0;bottom:0;display:none}
.hook{background:linear-gradient(160deg,#1d2a8f 0%,#3b49df 50%,#7a5cff 100%);text-align:center;padding-top:560px}
.hook .a{font-size:120px;font-weight:900;line-height:1.15}
.hook .b{font-size:150px;font-weight:900;line-height:1.15;color:#2EE6C8}
.it .ti{position:absolute;left:40px;right:40px;top:310px;text-align:center;font-size:86px;font-weight:900;line-height:1.15;word-break:keep-all}
.it .no{display:inline-block;background:#2EE6C8;color:#191f28;-webkit-text-stroke:0;border-radius:24px;padding:0 22px;margin-right:16px}
.it .im{position:absolute;left:70px;right:70px;top:500px;height:560px;background:#fff center/contain no-repeat;border-radius:48px;box-shadow:0 24px 50px rgba(20,20,80,.18)}
.it .of{position:absolute;right:40px;top:450px;width:250px;height:250px;border-radius:50%;background:#f04452;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;font-weight:900;transform:rotate(-10deg);box-shadow:0 16px 30px rgba(120,0,20,.35)}
.it .of b{font-size:92px;line-height:1}.it .of span{font-size:44px}
.it .pr{position:absolute;left:0;right:0;top:1085px;text-align:center;font-size:170px;font-weight:900;line-height:1;letter-spacing:-6px}
.it .was{position:absolute;left:0;right:0;top:1265px;text-align:center;font-size:58px;font-weight:800;color:#6b7684;letter-spacing:-1px}
.it .was s{color:#8b95a1}
.cm{position:absolute;left:60px;right:60px;top:1350px;height:120px;border-radius:30px;background:#191f28;color:#fff;font-size:54px;font-weight:900;text-align:center;line-height:120px;letter-spacing:-1px}
.cm em{font-style:normal;color:#2EE6C8}
.out{background:linear-gradient(160deg,#1d2a8f 0%,#3b49df 50%,#7a5cff 100%);text-align:center;padding-top:330px;color:#fff}
.out .m{display:none;width:280px;height:280px;border-radius:50%;margin:0 auto 14px;background:#fff center/cover;border:8px solid #fff}
.out .q{margin-top:40px;font-size:92px;font-weight:900;line-height:1.2}
.out .nums{margin-top:30px;font-size:80px;font-weight:900;color:#B8F25A}
.out .kw{display:inline-block;margin:44px 0 26px;background:#F04452;color:#fff;font-size:150px;font-weight:900;padding:6px 70px;border-radius:40px}
.out .s{font-size:62px;font-weight:800}
.out .k{margin-top:60px;font-size:46px;font-weight:700;opacity:.9}
.bot{position:absolute;left:0;right:0;bottom:24px;text-align:center;font-size:28px;font-weight:700;color:#8b95a1;letter-spacing:0}
</style></head><body>
<div class="sc hook" id="s0"><div class="a st">__H1__</div><div class="b st">__H2__</div></div>
__CARDS__
<div class="sc out" id="sx"><div class="m" style="background-image:url('__MASC__')"></div>__MLABEL__
<div class="q st">궁금한 번호를<br>댓글로 남겨 주세요</div><div class="nums st">__NUMS__</div>
<div class="kw">__KW__</div><div class="s">만 적어도 링크 DM 📩</div><div class="k">-50% 이상일 때만 · 내시간에 핫딜방은 프로필 링크</div></div>
<div class="chip" id="chip">⏰ __CDATE__ 밤 12시 마감<b id="tm" style="display:none">--:--:--</b></div>
<div class="bot">__BOT__</div>
<script>
const L0=__LEFT__, TI=__TI__, TT=__TT__, N=__N__;
function pad(x){return String(x).padStart(2,'0')}
window.render=function(t){
  const s=Math.max(0,Math.floor(L0-t));
  document.getElementById('tm').textContent=pad(Math.floor(s/3600))+':'+pad(Math.floor(s%3600/60))+':'+pad(s%60);
  let id='sx', lt=0;
  if(t<TI){id='s0';lt=t}else if(t<TI+TT*N){const k=Math.floor((t-TI)/TT);id='s'+(k+1);lt=t-TI-k*TT}else{lt=t-TI-TT*N}
  document.querySelectorAll('.sc').forEach(e=>{e.style.display=e.id===id?'block':'none'});
  document.getElementById('chip').style.display=(id==='sx')?'none':'block';
  const e=document.getElementById(id);
  const pop=Math.min(1,lt/0.18);
  const im=e.querySelector('.im'); if(im){im.style.transform='scale('+(1+0.05*lt/TT).toFixed(4)+')'}
  const of=e.querySelector('.of'); if(of){const q=Math.min(1,Math.max(0,(lt-0.35)/0.2));of.style.transform='rotate(-10deg) scale('+(q<1?0.3+0.9*q:1)+')';of.style.opacity=q}
  e.querySelectorAll('.ti,.pr,.q,.a,.b').forEach(x=>{x.style.transform='scale('+(0.9+0.1*(1-Math.pow(1-pop,3))).toFixed(4)+')'});
};
document.querySelectorAll('.ti').forEach(e=>{const sc=e.closest('.sc');sc.style.display='block';let f=92;e.style.fontSize=f+'px';while(e.getBoundingClientRect().height>f*1.15*2+6&&f>56){f-=4;e.style.fontSize=f+'px'}sc.style.display='none'});
render(0);
</script></body></html>'''
def _nick(n):
    seg = [x.strip() for x in re.sub(r'\(.*?\)', '', n).split(',')]
    w = seg[0].split()
    head = (w[0] + ' ' + (w[-2] if w[-1] in ('맥스', '플러스', '세트', '프리미엄') or re.fullmatch(r'[A-Za-z0-9]+', w[-1]) else w[-1])) if len(w) > 2 else seg[0]
    q = [x for x in seg[1:] if re.fullmatch(r'\d+(개|병|팩|봉|롤|입)', x) and not re.fullmatch(r'1(개|봉)', x)]
    q = q or [x for x in seg[1:] if re.fullmatch(r'[\d.]+(kg|g|L|ml)', x)]
    return (head + (' ' + q[0] if q else '')).strip()
cards = []
for k, it in enumerate(items):
    cards.append(f'''<div class="sc it" id="s{k+1}"><div class="ti st"><span class="no">{k+1}번</span>{_nick(it['n'])}</div>
<div class="im" style="background-image:url('{it['img']}')"></div>
{f'<div class="of"><b>{it["off"]}%</b><span>할인</span></div>' if it['off'] else ''}
{f'<div class="pr st">{it["p"]}</div>' if it['p'] else '<div class="pr st" style="font-size:110px">가격은 링크에서</div>'}
{('<div class="was">' + (f'평소 <s>{it["was"]}</s>' if it['was'] else '') + (' · ' if it['was'] and it.get('low') else '') + ('30일 최저가' if it.get('low') else '') + '</div>') if (it['was'] or it.get('low')) else ''}
<div class="cm">댓글에 <em>"{KW}"</em> 또는 <em>{k+1}번</em> → 링크 DM 📩</div></div>''')
if a.yt:   # 유튜브엔 DM이 없어서 마지막 화면·상품 화면 안내를 설명란으로
    html = html.replace('<div class="q st">궁금한 번호를<br>댓글로 남겨 주세요</div>', '<div class="q st">왼쪽 아래<br>프로필 사진 누르면</div>')
    html = html.replace('<div class="kw">__KW__</div><div class="s">만 적어도 링크 DM 📩</div><div class="k">-50% 이상일 때만 · 내시간에 핫딜방은 프로필 링크</div>',
                        '<div class="kw">내시간에 핫딜방</div><div class="s">들어오시면 -50% 특가<br>매일 올려 드려요</div>')
    
    # 쇼츠 화면 왼쪽 아래 프로필 사진(할배 얼굴)을 가리키는 움직이는 화살표 — 아래쪽 25%는 유튜브 글자에 가려서 그 바로 위에
    html = html.replace('</style>', '.cm{display:none}.it .im{top:500px;height:560px}.it .of{top:450px}.out .m{display:none}.out .nums{display:none}.it .no{display:none}.out .kw{font-size:110px;padding:10px 50px;background:#FEE500;color:#191600}.it .pr{top:1085px}.it .was{top:1265px}.out{padding-top:330px}.ya{position:absolute;left:40px;top:1345px;z-index:9;pointer-events:none}'
                        '.ya .bb{display:inline-block;background:#FEE500;color:#191600;font-size:46px;font-weight:900;padding:16px 26px;border-radius:30px;white-space:nowrap;letter-spacing:-2px;box-shadow:0 10px 28px rgba(0,0,0,.35)}'
                        '.ya svg{display:block;margin-top:6px}</style>', 1)
    html = html.replace('<div class="bot">', '<div class="ya" id="ya"><div class="bb">왼쪽 아래 프로필 사진 → 카톡방</div>'
                        '<svg width="200" height="96" viewBox="0 0 200 96"><path d="M120 6 C112 40 80 60 50 70" fill="none" stroke="#191f28" stroke-width="30" stroke-linecap="round"/><path d="M120 6 C112 40 80 60 50 70" fill="none" stroke="#FEE500" stroke-width="18" stroke-linecap="round"/>'
                        '<path d="M14 84 L78 78 L48 38 Z" fill="#FEE500" stroke="#191f28" stroke-width="6" stroke-linejoin="round"/></svg></div><div class="bot">', 1)
    html = html.replace("window.render=function(t){", "window.render=function(t){const ya=document.getElementById('ya');if(ya){const b=Math.abs(Math.sin(t*4.2))*26;ya.style.transform='translate('+(-b*0.55).toFixed(1)+'px,'+b.toFixed(1)+'px)'}", 1)
html = (html.replace('__DATE__', DATE).replace('__CDATE__', f'{now.month}월 {now.day}일({WD})').replace('__H1__', h1).replace('__H2__', h2).replace('__N__', str(len(items)))
        .replace('__KW__', KW).replace('__NUMS__', ' '.join(f'{k+1}번' for k in range(len(items))))
        .replace('__BOT__', '광고 · 제휴 링크로 수수료를 받을 수 있어요' if MODE == 'toss' else '쿠팡 파트너스 활동으로 수수료를 받을 수 있어요')
        .replace('__CARDS__', '\n'.join(cards)).replace('__MASC__', masc64).replace('__MLABEL__', ('' if a.yt else '') if a.intro and os.path.exists(a.intro) else '').replace('__LEFT__', str(left0))
        .replace('__TI__', str(T_INTRO)).replace('__TT__', str(T_ITEM)))
hp = os.path.abspath(os.path.join(a.out, 'reel.html'))
open(hp, 'w', encoding='utf-8').write(html)

# ---- 프레임 렌더
fr = os.path.join(a.out, 'fr'); shutil.rmtree(fr, ignore_errors=True); os.makedirs(fr)
from playwright.sync_api import sync_playwright
nf = int(DUR * a.fps)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1080, 'height': 1920})
    pg.goto('file://' + hp); pg.wait_for_timeout(500)
    for i in range(nf):
        pg.evaluate(f'render({i / a.fps})')
        pg.screenshot(path=os.path.join(fr, f'{i:04d}.jpg'), type='jpeg', quality=88)
    pg.evaluate(f'render({T_INTRO + 0.6})')
    pg.screenshot(path=os.path.join(a.out, 'cover.jpg'), type='jpeg', quality=90)
    b.close()

mp4 = os.path.join(a.out, 'reel.mp4')
INTRO = bool(a.intro and os.path.exists(a.intro))
if INTRO:
    # 할아버지 춤(1.6배속, 약 5초) + 위쪽 훅 문구 + 'AI 가상인물' 표시 → 상품 카드 영상 앞에 붙임
    FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc'
    if not os.path.exists(FONT):
        FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
    t1, t2 = h1, h2
    dt = lambda txt, y, sz, col: (f"drawtext=fontfile={FONT}:text='{txt}':fontsize={sz}:fontcolor={col}:"
                                   f"borderw=10:bordercolor=black:x=(w-text_w)/2:y={y}")
    vf = ('setpts=PTS/1.6,scale=1080:1920,fps=' + str(a.fps) + ',' + dt(t1, 395, 110, 'white') + ',' + dt(t2, 535, 130, '0x2EE6C8') + ',' + dt(f'{now.month}월 {now.day}일({WD}) 밤 12시 마감', 285, 64, 'white') +
          ('' if a.yt else ''))
    ib = os.path.join(a.out, 'intro.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a.intro, '-an', '-vf', vf, '-t', '3.2', '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '21', '-pix_fmt', 'yuv420p', ib], check=True)
    body = os.path.join(a.out, 'body.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(a.fps), '-i', os.path.join(fr, '%04d.jpg'),
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', body], check=True)
    cat = os.path.join(a.out, 'cat.txt'); open(cat, 'w').write(f"file '{os.path.abspath(ib)}'\nfile '{os.path.abspath(body)}'\n")
    vcat = os.path.join(a.out, 'v.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', cat, '-c', 'copy', vcat], check=True)
    DUR = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', vcat],
                               capture_output=True, text=True).stdout.strip())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', vcat,
                    *(['-stream_loop', '-1', '-i', a.music, '-af', f'volume=0.55,afade=t=in:d=0.4,afade=t=out:st={DUR-1.2:.2f}:d=1.2'] if a.music and os.path.exists(a.music)
                      else ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']), '-shortest', '-map', '0:v', '-map', '1:a',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', mp4], check=True)
    for f_ in (ib, body, vcat, cat): os.remove(f_)
else:
  subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(a.fps), '-i', os.path.join(fr, '%04d.jpg'),
                  *(['-stream_loop', '-1', '-i', a.music, '-af', f'volume=0.55,afade=t=in:d=0.4,afade=t=out:st={DUR-1.2:.2f}:d=1.2'] if a.music and os.path.exists(a.music)
                    else ['-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo']), '-shortest',
                  '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-r', str(a.fps),
                  '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', mp4], check=True)
shutil.rmtree(fr, ignore_errors=True)

lines = '\n'.join(f'{k+1}. {it["n"]}' + (f' — {it["p"]}' if it['p'] else '') for k, it in enumerate(items))
DIS = ('광고 · 이 게시물은 제휴 마케팅 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' if MODE == 'toss'
       else '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.')
SRC = '하루만 열리는 선착순 특가' if MODE == 'toss' else '쿠팡 골드박스'
_ln = []
for k, it in enumerate(items):
    _ln.append(f'✔️ {k+1}번 {_nick(it["n"])}' + (f' — {it["p"]}' if it['p'] else '') + (f' (평소 {it["was"]}, {it["off"]}% 할인)' if it['was'] else ''))
SRC = '선착순 특가' if MODE == 'toss' else '쿠팡 골드박스'
caption = ((f'(광고) 👀 {h1} {h2}\n' + '') + f'📅 {DATE} {SRC} · 오늘 밤 12시 마감\n\n'
           '👇 댓글로 남겨 주세요 👇\n'
           f'👉 궁금한 번호 ({" / ".join(f"{k+1}번" for k in range(len(items)))})\n'
           f'👉 또는 "{KW}"만 적어도 상품 링크를 DM으로 보내드려요 📩\n\n'
           + '\n'.join(_ln) + '\n\n'
           '🔔 -50% 이상일 때만 하루 3번(9·15·21시) 알려 드려요 → 프로필 링크에서 내시간에 핫딜방 무료 입장\n\n'
           f'{DIS}\n' + (f'🎵 {a.credit}\n' if a.credit and a.music and os.path.exists(a.music) else '') + '\n'
           + ('#대박특가 #살림템 #생활꿀템 #꿀템추천 #핫딜 #반값 #선착순특가 #오늘의특가 #득템' if MODE == 'toss'
              else '#쿠팡추천템 #살림템 #생활꿀템 #꿀템추천 #쿠팡 #핫딜 #쿠팡골드박스 #득템'))

_best = max(items, key=lambda x: x.get('off', 0))
_nm = _nick(_best['n']); _pr = _best['p']; _off = _best.get('off', 0)
import random as _r
_r.seed(now.strftime('%Y%m%d') + a.slot)
_pn = int(re.sub(r'\D', '', _pr) or 0)
_l1 = _r.choice(([f'{_nm} {_pr}, 커피 한 잔 값도 안 되잖아'] if 0 < _pn < 4500 else []) + [
    f'{_nm} {_pr}? 이건 사는 게 아니라 줍는 거지',
] + ([f'{_nm} {_off}% 할인… 통장이 먼저 박수 침'] if _off and _off > 0 else []) + [
    f'{_nm} {_pr}, 이 가격 보고 안 사면 내가 서운함',
    f'오늘 {_nm} {_pr}. 장바구니야 일하자',
]) if _pr else f'오늘 특가 {len(items)}개, 밤 12시면 끝나'
threads_text = f'{_l1}\n밤 12시면 끝나니까 링크는 댓글에 둘게 (광고)'
meta = {'date': now.strftime('%Y-%m-%d'), 'slot': a.slot, 'mode': MODE,
        'dis': ('이 포스팅은 토스쇼핑 쉐어링크 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' if MODE == 'toss' else DIS), 'made': now.isoformat(), 'caption': caption, 'threads': threads_text,
        'best': {'n': _nm, 'l': _best.get('l', '')},
        'items': [{'id': it['id'], 'n': it['n'], 'p': (f"{it['p']:,}원" if it['p'] else ''), 'l': it['l']} for it in pick]}
json.dump(meta, open(os.path.join(a.out, 'reel.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('완성', MODE, mp4, f'{DUR:.1f}초', len(items), '개')
