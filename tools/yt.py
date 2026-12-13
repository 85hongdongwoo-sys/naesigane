"""유튜브 쇼츠 자동 업로드.

사용:
  yt.py check
  yt.py publish --video 파일.mp4 --meta reel.json

필요한 GitHub 비밀: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
(없으면 조용히 건너뜀)
"""
import argparse, json, os, sys, urllib.parse, urllib.request

CID = os.environ.get('YT_CLIENT_ID', '').strip()
CSEC = os.environ.get('YT_CLIENT_SECRET', '').strip()
RTOK = os.environ.get('YT_REFRESH_TOKEN', '').strip()


def token():
    data = urllib.parse.urlencode({'client_id': CID, 'client_secret': CSEC, 'refresh_token': RTOK,
                                   'grant_type': 'refresh_token'}).encode()
    with urllib.request.urlopen('https://oauth2.googleapis.com/token', data=data, timeout=60) as r:
        return json.load(r)['access_token']


def api(method, url, at, body=None, headers=None):
    h = {'Authorization': 'Bearer ' + at}
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return r
    except urllib.error.HTTPError as e:
        print('유튜브 API 오류:', e.code, e.read().decode('utf-8', 'replace')[:600])
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['check', 'publish'])
    ap.add_argument('--video')
    ap.add_argument('--meta')
    a = ap.parse_args()
    if not (CID and CSEC and RTOK):
        print('유튜브 비밀(YT_CLIENT_ID·YT_CLIENT_SECRET·YT_REFRESH_TOKEN)이 아직 없어요 — 유튜브는 건너뛰어요')
        return
    at = token()
    if a.cmd == 'check':
        r = api('GET', 'https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true', at)
        d = json.load(r)
        print('유튜브 연결 확인:', [(i['id'], i['snippet']['title']) for i in d.get('items', [])])
        return
    meta = json.load(open(a.meta, encoding='utf-8'))
    items = meta.get('items', [])
    first = items[0] if items else {}
    title = (meta.get('threads') or '').split('\n')[0] or '오늘 밤 12시 마감 선착순 특가'
    _d = meta.get('date', '')[5:].replace('-', '/').lstrip('0')
    title = ((f'[{_d}] ' if _d else '') + title[:80] + ' #Shorts')[:100]
    import re as _re
    desc = _re.sub(r'👇 댓글로 남겨 주세요 👇\n(👉[^\n]*\n)+\n?', '', (meta.get('caption') or '').replace('👉 댓글에 "내시간에" 남겨주시면 상품 링크랑 진만수 카톡핫딜방 링크를 DM으로 보내드려요\n', ''))
    desc = desc.replace('※ 가상인물 득템할배 진만수가 등장하는 게시물입니다\n', '')   # 유튜브는 'AI 사용' 체크로 대신
    links = ''.join(f"{k}번 {(_re.sub(r'[,(].*', '', i.get('n', '')).strip())[:24]} 👉 {i.get('l') or i.get('url')}\n" for k, i in enumerate(items, 1) if (i.get('l') or i.get('url')))
    desc = ('🛒 왼쪽 아래 프로필 사진을 누르면 진만수 카톡핫딜방과 오늘 특가 링크가 있어요 (광고)\n' + links + '\n💬 -50% 이상일 때만 알려 주는 진만수 카톡핫딜방: https://open.kakao.com/o/grwpTR0i\n👉 오늘 특가 전체 보기: https://naesigane.co.kr/\n\n' + desc)[:4900]
    body = {'snippet': {'title': title, 'description': desc, 'categoryId': '26',
                        'tags': ['핫딜', '특가', '생필품', '오늘의특가', '선착순특가', '내시간에', 'Shorts'],
                        'defaultLanguage': 'ko'},
            'status': {'privacyStatus': os.environ.get('YT_PRIVACY', 'public'), 'selfDeclaredMadeForKids': False,
                       'containsSyntheticMedia': True}}
    data = open(a.video, 'rb').read()
    r = api('POST', 'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status', at,
            body=json.dumps(body).encode(), headers={'Content-Type': 'application/json; charset=UTF-8',
                                                    'X-Upload-Content-Type': 'video/mp4',
                                                    'X-Upload-Content-Length': str(len(data))})
    loc = r.headers['Location']
    r2 = api('PUT', loc, at, body=data, headers={'Content-Type': 'video/mp4'})
    v = json.load(r2)
    print('유튜브 올림:', v.get('id'), v.get('status', {}).get('privacyStatus'), v.get('status', {}).get('uploadStatus'))


if __name__ == '__main__':
    main()
