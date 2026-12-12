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
        TOSS = [t for t in tj.get('items', []) if t.get('url') and t.get('img') and not t.get('soldout')]
MODE = 'toss' if len(TOSS) >= 3 else 'coupang'
SKIP = ('체크인', '입장권', '스튜디오', '스위트', '객실', '호텔', '리조트', '항공')
cands = []
for it in (D.get('gold') or {}).get('items', []):
    l = it.get('l', '')
    if 'AFFTDP' in l or any(s in it.get('n', '') for s in SKIP) or not it.get('i'):
        continue
    cands.append(it)
fresh = [c for c in cands if c['id'] not in used]
if len(fresh) < 4:
    fresh = cands
pick = (fresh[4:8] if a.slot == 'pm' and len(fresh) >= 8 else fresh[:4])
if MODE == 'toss':
    tl = [{'id': t['url'].rsplit('/', 1)[-1], 'n': t['name'], 'p': int(t.get('price') or 0), 'was': int(t.get('was') or 0), 'l': t['url'], 'i': t['img'], 'r': False,
           'rating': t.get('rating'), 'low': t.get('low')} for t in TOSS]
    tl = [t for t in tl if t['id'] not in used] or tl   # 이미 올린 상품은 건너뜀
    pick = tl[:4]
    if a.slot.startswith('g'):                      # g0·g1·g2: 3개씩 나눠 여러 편
        g = int(a.slot[1:] or 0); pick = tl[g * 3:(g + 1) * 3] or tl[:3]
if len(pick) < 3:
    print('상품이 부족해요:', len(pick)); sys.exit(2)


def img64(url, i):
    if a.noimg:
        return ''
    p = os.path.join(a.out, f'p{i}.jpg')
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
HOOKS = {'am': ('오늘 하루만', '이 가격이에요'), 'pm': ('밤 12시에', '가격 돌아가요'), 'nt': ('마감 임박', '마지막 찬스')}
if MODE == 'toss':
    HOOKS = {'am': ('하루만 열리는', '선착순 특가'), 'pm': ('오늘 밤 12시', '특가 끝나요'),
             'nt': ('마감 2시간 전', '마지막 기회'), 'g1': ('밤 12시면', '가격 원위치'), 'g2': ('지갑이', '웃는 시간')}
    _off = max([it.get('off', 0) for it in items] + [0])
    if _off: HOOKS['g0'] = (f'{_off}% 할인', '실화예요?')
h1, h2 = HOOKS.get(a.slot, HOOKS['am'])
masc = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static', 'img', 'mascot.png')
_gp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'grandpa_profile_480.jpg')
if a.intro and os.path.exists(_gp):
    masc = _gp
masc64 = ('data:image/jpeg;base64,' if masc.endswith('.jpg') else 'data:image/png;base64,') + base64.b64encode(open(masc, 'rb').read()).decode() if os.path.exists(masc) else ''

T_INTRO, T_ITEM, T_OUT = 2.4, 2.3, 3.0
DUR = T_INTRO + T_ITEM * len(items) + T_OUT

html = r'''<!doctype html><html><head><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;font-family:"Noto Sans CJK KR","Noto Sans KR",sans-serif;
 background:linear-gradient(160deg,#1d2a8f 0%,#3b49df 45%,#7a5cff 100%);color:#fff;letter-spacing:-2px}
.top{position:absolute;left:0;right:0;top:170px;text-align:center}
.date{display:inline-block;background:#fff;color:#1d2a8f;font-weight:900;font-size:84px;padding:14px 44px;border-radius:999px}
.dl{margin-top:30px;font-size:58px;font-weight:800;color:#ffe76a}
.timer{margin-top:6px;font-size:150px;font-weight:900;font-variant-numeric:tabular-nums;letter-spacing:0;text-shadow:0 8px 0 rgba(0,0,0,.25)}
.sc{position:absolute;left:0;right:0;top:710px;bottom:260px;display:none}
.hook{text-align:center;padding-top:120px}
.hook .a{font-size:128px;font-weight:900;line-height:1.1}
.hook .b{font-size:128px;font-weight:900;line-height:1.1;color:#ffe76a}
.hook .c{margin-top:60px;display:inline-block;background:#f04452;font-size:60px;font-weight:900;padding:16px 40px;border-radius:24px;transform:rotate(-3deg)}
.card{position:absolute;left:80px;right:80px;top:0;height:1070px;background:#fff;border-radius:56px;color:#191f28;overflow:hidden;box-shadow:0 30px 60px rgba(10,10,60,.35)}
.card .im{height:560px;background:#f2f4f6 center/contain no-repeat;margin:30px;border-radius:36px}
.card .no{position:absolute;left:40px;top:40px;background:#191f28;color:#fff;font-size:52px;font-weight:900;padding:8px 30px;border-radius:999px}
.card .rk{position:absolute;right:40px;top:40px;background:#3b49df;color:#fff;font-size:44px;font-weight:800;padding:10px 26px;border-radius:999px}
.card .nm{padding:0 50px;font-size:56px;font-weight:800;line-height:1.18;height:136px;overflow:hidden;word-break:keep-all}
.card .pr .of{color:#f04452;margin-right:18px}.card .pr s{font-size:50px;color:#8b95a1;margin-left:18px;font-weight:700;letter-spacing:-1px}
.card .tp{padding:6px 50px 0;font-size:62px;font-weight:900;color:#3182f6}
.card .rt{padding:0 50px;font-size:40px;font-weight:700;color:#4e5968;letter-spacing:-1px}
.card .lw{position:absolute;left:40px;top:120px;background:#f04452;color:#fff;font-size:44px;font-weight:900;padding:8px 26px;border-radius:999px}
.card .pr{padding:0 50px;font-size:110px;line-height:1.1;font-weight:900;color:#f04452;letter-spacing:-4px}
.out{text-align:center;padding-top:0}
.out .m{width:300px;height:300px;border-radius:50%;margin:0 auto 40px;background:#fff center/cover}
.out .q{font-size:86px;font-weight:900;line-height:1.25}
.out .kw{display:inline-block;margin:36px 0 20px;background:#ffe76a;color:#191f28;font-size:150px;font-weight:900;padding:10px 60px;border-radius:40px}
.out .s{font-size:64px;font-weight:800}
.card .cm{position:absolute;left:0;right:0;bottom:0;height:96px;background:#ffe76a;color:#191f28;font-size:46px;font-weight:900;text-align:center;line-height:96px;letter-spacing:-1px}
.bot{position:absolute;left:0;right:0;top:648px;text-align:center;font-size:30px;font-weight:700;opacity:.85;letter-spacing:0}
</style></head><body>
<div class="top"><div class="date">__DATE__</div><div class="dl">오늘 밤 12시 마감까지</div><div class="timer" id="tm">--:--:--</div></div>
<div class="sc hook" id="s0"><div class="a">__H1__</div><div class="b">__H2__</div><div class="c">__CHIP__</div></div>
__CARDS__
<div class="sc out" id="sx"><div class="m" style="background-image:url('__MASC__')"></div>__MLABEL__
<div class="q">이런 특가 하루 3번<br>카톡으로 받기</div><div class="kw">프로필 링크</div><div class="s">카톡 핫딜방 무료 입장</div></div>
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
  const e=document.getElementById(id);
  const pop=Math.min(1,lt/0.22);                 // 들어올 때 톡 튀는 효과
  const sc=0.86+0.14*(1-Math.pow(1-pop,3));
  const zoom=1+0.03*lt;                           // 천천히 줌인
  e.style.transform='scale('+(sc*zoom).toFixed(4)+')';
  e.style.transformOrigin='50% 0%';
  e.style.opacity=0.4+0.6*pop;
};
document.querySelectorAll('.nm').forEach(e=>{const sc=e.closest('.sc');sc.style.display='block';let f=58;while(e.scrollHeight>e.clientHeight+1&&f>30){f-=2;e.style.fontSize=f+'px'}sc.style.display='none'});
render(0);
</script></body></html>'''
cards = []
for k, it in enumerate(items):
    cards.append(f'''<div class="sc" id="s{k+1}"><div class="card"><div class="no">{k+1}/{len(items)}</div>
{'<div class="rk">로켓배송</div>' if it['rocket'] else ('<div class="rk">선착순 특가</div>' if MODE == 'toss' else '')}
{'<div class="lw">30일 내 최저가</div>' if it.get('low') else ''}
<div class="im" style="background-image:url('{it['img']}')"></div><div class="nm">{it['n']}</div>
{f'<div class="pr">' + (f'<span class="of">{it["off"]}%</span>' if it['off'] else '') + f'{it["p"]}</div>' if it['p'] else '<div class="tp">가격은 링크에서 공개</div>'}
<div class="cm">프로필 링크 → <span style="color:#3b49df">카톡 핫딜방</span> 무료</div>
{('<div class="rt">' + (f'<s>{it["was"]}</s> · ' if it['was'] else '') + (f'★ {it["rating"][0]} · 후기 {it["rating"][1]}개' if it.get('rating') else '') + '</div>') if (it['was'] or it.get('rating')) else ''}</div></div>''')
html = (html.replace('__DATE__', DATE).replace('__H1__', h1).replace('__H2__', h2).replace('__N__', str(len(items)))
        .replace('__CHIP__', '오늘 00시 오픈 · 한정 수량' if MODE == 'toss' else f'쿠팡 골드박스 특가 {len(items)}개')
        .replace('__BOT__', '광고 · 제휴 링크로 수수료를 받을 수 있어요' if MODE == 'toss' else '쿠팡 파트너스 활동으로 수수료를 받을 수 있어요')
        .replace('__CARDS__', '\n'.join(cards)).replace('__MASC__', masc64).replace('__MLABEL__', '<div style="font-size:30px;opacity:.75;margin-top:-6px">진만수 할배 · 가상인물</div>' if a.intro and os.path.exists(a.intro) else '').replace('__LEFT__', str(left0))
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
    t1, t2 = '득템할배가 골라왔다', ('밤 12시 마감 특가' if MODE == 'toss' else '오늘의 특가')
    dt = lambda txt, y, sz, col: (f"drawtext=fontfile={FONT}:text='{txt}':fontsize={sz}:fontcolor={col}:"
                                   f"borderw=10:bordercolor=black:x=(w-text_w)/2:y={y}")
    vf = ('setpts=PTS/1.6,scale=1080:1920,fps=' + str(a.fps) + ',' + dt(t1, 150, 84, 'white') + ',' + dt(t2, 260, 110, '0x22D3EE') +
          f",drawtext=fontfile={FONT}:text='진만수 할배 · 가상인물':fontsize=40:fontcolor=white@0.75:borderw=3:bordercolor=black@0.45:x=56:y=h-120")
    ib = os.path.join(a.out, 'intro.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a.intro, '-an', '-vf', vf, '-c:v', 'libx264', '-preset', 'veryfast',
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
caption = (('※ 가상인물 득템할배 진만수가 등장하는 게시물입니다\n' if INTRO else '') + f'📅 {DATE} {SRC} · 오늘 밤 12시 마감\n\n{lines}\n\n'
           '🔔 이런 특가, 매일 하루 3번(12·20·22시) 카톡으로 받으세요 → 프로필 링크 눌러 카톡 핫딜방 무료 입장\n'
           '👉 댓글에 "내시간에" 남기면 상품 링크도 DM으로 보내드려요\n\n'
           f'{DIS}\n' + (f'🎵 {a.credit}\n' if a.credit and a.music and os.path.exists(a.music) else '') + '\n'
           + ('#선착순특가 #핫딜 #오늘의특가 #생필품 #살림템 #핫딜톡방 #내시간에' if MODE == 'toss'
              else '#쿠팡 #쿠팡골드박스 #핫딜 #오늘의특가 #생필품 #살림템 #쿠팡추천템 #내시간에'))

# 스레드 글: 반말·위트·2줄
def _nick(n):
    seg = [x.strip() for x in re.sub(r'\(.*?\)', '', n).split(',')]
    w = seg[0].split()
    head = (w[0] + ' ' + (w[-2] if w[-1] in ('맥스', '플러스', '세트', '프리미엄') or re.fullmatch(r'[A-Za-z0-9]+', w[-1]) else w[-1])) if len(w) > 2 else seg[0]
    q = [x for x in seg[1:] if re.fullmatch(r'\d+(개|병|팩|봉|롤|입)', x) and not re.fullmatch(r'1(개|봉)', x)]
    q = q or [x for x in seg[1:] if re.fullmatch(r'[\d.]+(kg|g|L|ml)', x)]
    return (head + (' ' + q[0] if q else '')).strip()
_best = max(items, key=lambda x: x.get('off', 0))
_nm = _nick(_best['n']); _pr = _best['p']; _off = _best.get('off', 0)
import random as _r
_r.seed(now.strftime('%Y%m%d') + a.slot)
_pn = int(re.sub(r'\D', '', _pr) or 0)
_l1 = _r.choice(([f'{_nm} {_pr}, 커피 한 잔 값도 안 되잖아'] if 0 < _pn < 4500 else []) + [
    f'{_nm} {_pr}? 이건 사는 게 아니라 줍는 거지',
    f'{_nm} {_off}% 할인… 통장이 먼저 박수 침',
    f'{_nm} {_pr}, 이 가격 보고 안 사면 내가 서운함',
    f'오늘 {_nm} {_pr}. 장바구니야 일하자',
]) if _pr else f'오늘 특가 {len(items)}개, 밤 12시면 끝나'
threads_text = f'{_l1}\n밤 12시면 끝나니까 링크는 댓글에 둘게 (광고)'
meta = {'date': now.strftime('%Y-%m-%d'), 'slot': a.slot, 'mode': MODE,
        'dis': ('이 포스팅은 토스쇼핑 쉐어링크 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' if MODE == 'toss' else DIS), 'made': now.isoformat(), 'caption': caption, 'threads': threads_text,
        'items': [{'id': it['id'], 'n': it['n'], 'p': (f"{it['p']:,}원" if it['p'] else ''), 'l': it['l']} for it in pick]}
json.dump(meta, open(os.path.join(a.out, 'reel.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('완성', MODE, mp4, f'{DUR:.1f}초', len(items), '개')
