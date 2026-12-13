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
# 사진에는 글자 없이 사진만 — 글은 본문(멘트)으로, 가상인물 안내는 본문 첫 줄
from PIL import Image, ImageDraw, ImageFont
im = Image.open(os.path.join(ROOT, 'assets', 'grandpa_stills', ph)).convert('RGB')
W, H = im.size                                    # 720x1280
ch = int(W * 5 / 4)                               # 4:5 세로 사진
y0 = int(H * 0.17) if dog else int(H * 0.03)     # 콩떡이가 나오면 아래쪽, 아니면 할배 얼굴 쪽
y0 = max(0, min(y0, H - ch - int(H * 0.06)))      # 오른쪽 아래 생성 표시는 잘라냄
im = im.crop((0, y0, W, y0 + ch)).resize((1080, 1350), Image.LANCZOS)
im.save(os.path.join(a.out, 'card.jpg'), quality=90)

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
