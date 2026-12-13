#!/usr/bin/env python3
"""인스타그램 자동화 (Instagram API with Instagram Login, graph.instagram.com)

  ig.py publish --video URL --meta reel.json      릴스 올리기
  ig.py dm --state state.json                       최근 릴스 댓글에 '내시간에' → 링크 DM

필요한 환경변수: IG_TOKEN (장기 토큰), IG_USER_ID(없으면 자동 조회)
"""
import argparse, json, os, sys, time, urllib.parse, urllib.request

API = os.environ.get('IG_API', '')            # 비우면 자동으로 맞는 주소를 찾음
HOSTS = ['https://graph.facebook.com/v25.0', 'https://graph.instagram.com/v25.0']
IG_ID_DEFAULT = '17841432355957721'           # @naesigane
TOKEN = os.environ.get('IG_TOKEN', '').strip()
KEY = '내시간에'
KEYS = ('내시간에', '득템', '링크')
import re as _re
NUMQ = _re.compile(r'^[1-9]\s*번?$')
SITE = 'https://naesigane.co.kr/'
ROOM = 'https://open.kakao.com/o/grwpTR0i'
DIS = '이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.'


def call(method, path, **params):
    params['access_token'] = TOKEN
    url = path if path.startswith('http') else f'{API}/{path}'
    data = None
    if method == 'GET':
        url += '?' + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        raise SystemExit(f'인스타 API 오류 {e.code}: {body[:400]}')


def me():
    global API
    uid = os.environ.get('IG_USER_ID', '').strip() or IG_ID_DEFAULT
    if not API:
        for h in HOSTS:                         # 토큰 종류에 맞는 주소 찾기
            try:
                q = urllib.parse.urlencode({'fields': 'username', 'access_token': TOKEN})
                with urllib.request.urlopen(f'{h}/{uid}?{q}', timeout=30) as r:
                    if json.loads(r.read()).get('username'):
                        API = h; break
            except Exception:
                continue
        API = API or HOSTS[0]
        print('API 주소:', API)
    return uid


def publish(a):
    meta = json.load(open(a.meta, encoding='utf-8'))
    uid = me()
    if meta.get('kind') == 'photo':           # 광고 없는 일상·꿀팁 사진 (DM 대상 아님)
        c = call('POST', f'{uid}/media', image_url=a.image, caption=meta['caption'])
        for _ in range(30):
            st = call('GET', c['id'], fields='status_code')
            if st.get('status_code') in ('FINISHED', None):
                break
            if st.get('status_code') == 'ERROR':
                raise SystemExit(f'사진 처리 실패: {st}')
            time.sleep(5)
        r = call('POST', f'{uid}/media_publish', creation_id=c['id'])
        print('사진 올림:', r.get('id'))
        return
    c = call('POST', f'{uid}/media', media_type='REELS', video_url=a.video, caption=meta['caption'],
             share_to_feed='true', **({'cover_url': a.cover} if a.cover else {}))
    cid = c['id']
    for _ in range(60):                     # 최대 10분 기다림
        st = call('GET', cid, fields='status_code,status')
        if st.get('status_code') == 'FINISHED':
            break
        if st.get('status_code') == 'ERROR':
            raise SystemExit(f'영상 처리 실패: {st}')
        time.sleep(10)
    r = call('POST', f'{uid}/media_publish', creation_id=cid)
    mid = r['id']
    print('릴스 올림:', mid)
    if a.state:                              # 어떤 영상에 어떤 링크를 보낼지 기록
        s = json.load(open(a.state)) if os.path.exists(a.state) else {}
        s.setdefault('media', {})[mid] = {'date': meta['date'], 'slot': meta['slot'], 'items': meta['items'], 'dis': meta.get('dis', DIS)}
        json.dump(s, open(a.state, 'w'), ensure_ascii=False, indent=1)


def dm_text(info):
    lines = [f"📅 {info['date']} 영상 속 상품 링크예요"]
    for k, it in enumerate(info['items']):
        lines.append(f"{k+1}. {it['n']} {it['p']}".rstrip() + f"\n{it['l']}")
    lines.append(f'💬 하루 3번 특가 받는 진만수 카톡핫딜방 👉 {ROOM}')
    lines.append(f'오늘 특가 한눈에 보기 👉 {SITE}')
    lines.append(info.get('dis', DIS))
    return '\n\n'.join(lines)


def dm(a):
    s = json.load(open(a.state)) if os.path.exists(a.state) else {}
    media = s.get('media', {})
    done = set(s.get('done', []))
    uid = me()
    sent = 0
    recent = sorted(media.items(), key=lambda kv: kv[1]['date'], reverse=True)[:8]   # 최근 8개 영상만 (DM은 댓글 7일 안에만 가능)
    for mid, info in recent:
        res = call('GET', f'{mid}/comments', fields='id,text,username,timestamp', limit='50')
        for c in res.get('data', []):
            _t = c.get('text', '').replace(' ', '').strip()
            if c['id'] in done or not (any(k in _t for k in KEYS) or NUMQ.match(_t)):
                continue
            try:
                call('POST', f'{uid}/messages', recipient=json.dumps({'comment_id': c['id']}),
                     message=json.dumps({'text': dm_text(info)}, ensure_ascii=False))
                call('POST', f"{c['id']}/replies", message='DM으로 상품 링크랑 진만수 카톡핫딜방 링크 보내드렸어요 📩 (안 보이면 메시지 요청함을 확인해 주세요)')
                sent += 1
            except SystemExit as e:
                print('DM 실패', c['id'], e)
            done.add(c['id'])
    s['done'] = sorted(done)[-3000:]
    json.dump(s, open(a.state, 'w'), ensure_ascii=False, indent=1)
    print('DM 보냄:', sent)


def refresh(a):
    r = call('GET', 'https://graph.instagram.com/refresh_access_token', grant_type='ig_refresh_token')
    print('토큰 연장됨, 남은 초:', r.get('expires_in'))
    if a.out:
        open(a.out, 'w').write(r['access_token'])


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest='cmd', required=True)
p1 = sub.add_parser('publish'); p1.add_argument('--video', default=''); p1.add_argument('--image', default=''); p1.add_argument('--meta', required=True)
p1.add_argument('--cover', default=''); p1.add_argument('--state', default='')
p2 = sub.add_parser('dm'); p2.add_argument('--state', required=True)
p4 = sub.add_parser('check')
p3 = sub.add_parser('refresh'); p3.add_argument('--out', default='')
a = ap.parse_args()
if not TOKEN:
    print('IG_TOKEN이 아직 없어요 — 인스타 연동 전이라 건너뜀'); sys.exit(0)
def check(a):
    uid = me()
    print('연결 확인:', call('GET', uid, fields='username,media_count'))

{'publish': publish, 'dm': dm, 'refresh': refresh, 'check': check}[a.cmd](a)
