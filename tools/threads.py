"""스레드(Threads) 자동 게시.

사용:
  threads.py check                       # 연결 확인
  threads.py publish --video URL --meta reel.json
  threads.py refresh                     # 토큰 연장(60일) — 새 토큰을 출력

THREADS_TOKEN 환경변수가 없으면 아무것도 안 하고 조용히 끝나요.
"""
import argparse, datetime, json, os, re, sys, time, urllib.parse, urllib.request

API = 'https://graph.threads.net/v1.0'
TOKEN = os.environ.get('THREADS_TOKEN', '').strip()


def call(method, path, **params):
    params['access_token'] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f'{API}/{path}' if not path.startswith('http') else path
    if method == 'GET':
        req = urllib.request.Request(url + '?' + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        print('스레드 API 오류:', e.code, body[:500])
        raise


LINK_KEY = 'open.kakao.com'
LINK_EVERY_DAYS = 3


def strip_links(text):
    """본문에는 링크를 넣지 않아요 — 링크는 무조건 댓글로."""
    text = re.sub(r'https?://\S+', '', text)
    text = re.sub(r'\b[\w.-]+\.(?:co\.kr|com|kr|net|me|ly)(?:/\S*)?', '', text)
    text = re.sub(r'👉\s*(?=\n|$|\()', '', text)
    return re.sub(r'[ \t]+\n', '\n', re.sub(r'[ \t]{2,}', ' ', text)).strip()


def link_day():
    """최근 3일 안에 링크 댓글을 단 적이 없으면 True."""
    try:
        r = call('GET', 'me/replies', fields='text,timestamp', limit='50')
        cut = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=LINK_EVERY_DAYS) + datetime.timedelta(hours=2)
        for x in r.get('data', []):
            if LINK_KEY in (x.get('text') or ''):
                ts = datetime.datetime.strptime(x['timestamp'], '%Y-%m-%dT%H:%M:%S%z')
                if ts > cut:
                    print('최근 링크 댓글:', x['timestamp'], '— 이번엔 링크 없이')
                    return False
        return True
    except Exception as e:                   # 기록을 못 읽으면 날짜로 정해요 (3일에 한 번)
        print('답글 기록 확인 실패 — 날짜 기준으로 정해요:', e)
        return datetime.date.today().toordinal() % LINK_EVERY_DAYS == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['check', 'publish', 'refresh'])
    ap.add_argument('--video')
    ap.add_argument('--image')
    ap.add_argument('--meta')
    ap.add_argument('--text-only', action='store_true', help='사진·영상 없이 글만 올리기')
    a = ap.parse_args()
    if not TOKEN:
        print('THREADS_TOKEN이 아직 없어요 — 스레드는 건너뛰어요')
        return
    if a.cmd == 'check':
        print('스레드 연결 확인:', call('GET', 'me', fields='id,username'))
        return
    if a.cmd == 'refresh':
        r = call('GET', 'https://graph.threads.net/refresh_access_token', grant_type='th_refresh_token')
        print('새 토큰 유효기간(초):', r.get('expires_in'))
        return
    meta = json.load(open(a.meta, encoding='utf-8'))
    text = meta.get('threads') or '오늘 특가 모음 👉 naesigane.co.kr (광고·제휴링크)'
    photo = meta.get('kind') == 'photo'
    text = strip_links(text)
    best = meta.get('best') or (meta.get('items') or [{}])[0]
    link = (best.get('l') or '').strip()
    with_link = (not photo) and bool(link)     # 글마다 댓글에 링크 1개 (본문에 나온 상품)
    if not with_link:                        # 링크 댓글이 없는 날은 '링크는 댓글에' 문구도 빼요
        text = re.sub(r'[^\n]*링크는 댓글[^\n]*?(\(광고\))?\s*$', lambda m: m.group(1) or '', text, flags=re.M).strip()
    print('스레드 본문:\n' + text + '\n(링크 댓글: ' + ('달아요' if with_link else '안 달아요') + ')')
    if a.text_only:                          # 당분간 글만 (사진·영상 없이)
        c = call('POST', 'me/threads', media_type='TEXT', text=text)
    elif photo:                              # 광고 없는 일상 글: 사진 + 글, 링크 댓글 없음
        c = call('POST', 'me/threads', media_type='IMAGE', image_url=a.image, text=text) if a.image else call('POST', 'me/threads', media_type='TEXT', text=text)
    else:
        c = call('POST', 'me/threads', media_type='VIDEO', video_url=a.video, text=text)
    cid = c['id']
    for _ in range(40):                      # 영상 처리 기다리기 (최대 약 6~7분)
        time.sleep(10)
        st = call('GET', cid, fields='status,error_message')
        if st.get('status') == 'FINISHED':
            break
        if st.get('status') in ('ERROR', 'EXPIRED'):
            print('스레드 영상 처리 실패:', st); sys.exit(1)
    p = call('POST', 'me/threads_publish', creation_id=cid)
    pid = p.get('id')
    print('스레드 올림:', pid)
    if not with_link:
        return
    # 링크는 본문이 아니라 댓글(답글)에 — 글마다 1개, 본문에 나온 상품 링크
    reply = f'👉 {best.get("n", "오늘 특가")}\n{link}\n(광고) ' + (meta.get('dis') or '제휴링크')
    time.sleep(5)
    r = call('POST', 'me/threads', media_type='TEXT', text=reply, reply_to_id=pid)
    time.sleep(3)
    r2 = call('POST', 'me/threads_publish', creation_id=r['id'])
    print('링크 댓글:', r2.get('id'))


if __name__ == '__main__':
    main()
