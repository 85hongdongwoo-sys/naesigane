#!/usr/bin/env python3
"""광고 없는 일상·꿀팁 사진 게시물(인스타 사진 + 스레드 글) 만들기.

사용: daily_post.py --out out --state rd/state.json
결과: out/card.jpg (1080x1350), out/reel.json (kind=photo, caption, threads)
data/social/daily.json 의 글을 순서대로 하나씩 씀(state.json 의 daily_i).
"""
import argparse, base64, datetime, html, json, os, random

ap = argparse.ArgumentParser()
ap.add_argument('--out', default='out')
ap.add_argument('--state', default='')
ap.add_argument('--slot', default='')
a = ap.parse_args()
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
KST = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(KST)
os.makedirs(a.out, exist_ok=True)

POSTS = json.load(open(os.path.join(ROOT, 'data', 'social', 'daily.json'), encoding='utf-8'))
st = json.load(open(a.state)) if a.state and os.path.exists(a.state) else {}
i = int(st.get('daily_i', 0)) % len(POSTS)
P = POSTS[i]
if a.state:
    st['daily_i'] = i + 1
    json.dump(st, open(a.state, 'w'), ensure_ascii=False, indent=1)

dog = P['tag'] == '콩떡이 일기'
stills = sorted(os.listdir(os.path.join(ROOT, 'assets', 'grandpa_stills')), key=lambda x: int(x.split('.')[0]))
pool = [s for s in stills if int(s.split('.')[0]) >= 6] if dog else stills      # 6~10번은 콩떡이와 함께
random.seed(now.strftime('%Y%m%d') + str(i))
ph = random.choice(pool)
img64 = 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(ROOT, 'assets', 'grandpa_stills', ph), 'rb').read()).decode()
COL = {'할배의 살림 꿀팁': '#3B49DF', '가짜 할인 구별법': '#F04452', '콩떡이 일기': '#E8890C', '할배 한마디': '#7A5CFF'}.get(P['tag'], '#3B49DF')
E = html.escape
lines = ''.join(f'<li>{E(l)}</li>' for l in P['lines'])
title = E(P['title']).replace('\n', '<br>')
page = f'''<!doctype html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1350px;overflow:hidden;font-family:"Noto Sans CJK KR","Noto Sans KR",sans-serif;background:#F4F3FF;color:#191F28;letter-spacing:-1.5px}}
.ph{{position:absolute;left:0;right:0;top:0;height:640px;background:url('{img64}') center {'82%' if dog else '22%'}/cover}}
.ph:after{{content:"";position:absolute;left:0;right:0;bottom:0;height:160px;background:linear-gradient(rgba(244,243,255,0),#F4F3FF)}}
.lb{{position:absolute;left:36px;top:590px;font-size:26px;color:#fff;background:rgba(0,0,0,.35);padding:6px 16px;border-radius:999px;letter-spacing:0;z-index:2}}
.tg{{position:absolute;left:70px;top:660px;background:{COL};color:#fff;font-size:40px;font-weight:900;padding:10px 28px;border-radius:999px}}
.ti{{position:absolute;left:70px;right:60px;top:750px;font-size:76px;font-weight:900;line-height:1.18;word-break:keep-all}}
ul{{position:absolute;left:70px;right:60px;top:1000px;list-style:none}}
li{{font-size:42px;font-weight:700;line-height:1.35;color:#333D4B;padding-left:46px;position:relative;margin-bottom:12px;word-break:keep-all}}
li:before{{content:"";position:absolute;left:6px;top:20px;width:18px;height:18px;border-radius:50%;background:{COL}}}
.ft{{position:absolute;left:0;right:0;bottom:34px;text-align:center;font-size:30px;font-weight:800;color:#8B95A1;letter-spacing:0}}
</style></head><body><div class="ph"></div><div class="lb">진만수 할배 · 가상인물</div>
<div class="tg">{E(P['tag'])}</div><div class="ti" id="ti">{title}</div><ul id="ul">{lines}</ul>
<div class="ft">득템할배 진만수 · @naesigane</div>
<script>
const t=document.getElementById('ti'),u=document.getElementById('ul');let f=76;
while(t.getBoundingClientRect().bottom>990&&f>52){{f-=4;t.style.fontSize=f+'px'}}
u.style.top=(t.getBoundingClientRect().bottom+30)+'px';let g=42;
while(u.getBoundingClientRect().bottom>1290&&g>30){{g-=2;u.querySelectorAll('li').forEach(e=>e.style.fontSize=g+'px')}}
</script></body></html>'''
hp = os.path.abspath(os.path.join(a.out, 'card.html'))
open(hp, 'w', encoding='utf-8').write(page)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1080, 'height': 1350})
    pg.goto('file://' + hp); pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(a.out, 'card.jpg'), type='jpeg', quality=90)
    b.close()

one = P['title'].replace('\n', ' ')
TAGS = {'할배의 살림 꿀팁': '#살림꿀팁 #생활꿀팁 #자취꿀팁 #살림템 #청소꿀팁 #득템할배',
        '가짜 할인 구별법': '#쇼핑꿀팁 #알뜰살림 #짠테크 #할인 #절약 #득템할배',
        '콩떡이 일기': '#웰시코기 #코기 #강아지일상 #댕댕이 #반려견 #득템할배',
        '할배 한마디': '#짠테크 #절약 #알뜰살림 #생활꿀팁 #재테크 #득템할배'}.get(P['tag'], '#생활꿀팁 #득템할배')
ASK = {'콩떡이 일기': '🐶 여러분 댕댕이도 이런 적 있나요? 댓글로 자랑해 주세요!',
       '가짜 할인 구별법': '🤔 이런 할인에 속아 본 적 있으면 댓글로 알려 주세요. 할배가 다음에 같이 파헤쳐 볼게요!'}.get(
    P['tag'], '💬 여러분만 아는 살림 꿀팁도 댓글로 알려 주세요. 좋은 건 할배가 소개할게요!')
caption = ('※ 가상인물 득템할배 진만수가 등장하는 게시물입니다\n\n'
           f'[{P["tag"]}] {one}\n\n' + '\n'.join(f'✔️ {l}' for l in P['lines']) + f'\n\n{ASK}\n\n{TAGS}')
meta = {'kind': 'photo', 'date': now.strftime('%Y-%m-%d'), 'slot': a.slot, 'made': now.isoformat(), 'idx': i,
        'caption': caption, 'threads': P['th'], 'items': []}
json.dump(meta, open(os.path.join(a.out, 'reel.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('완성 photo', i, P['tag'], one)
