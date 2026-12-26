"""검색엔진(네이버·빙 등 IndexNow 참여 엔진)에 '이 주소 새로 보세요' 알리기.
사이트의 sitemap*.xml 을 읽어 주소를 모아 보내요. 구글은 IndexNow 를 받지 않아서 서치콘솔 사이트맵으로 해요.
사용: python3 tools/indexnow.py [주소 앞부분(예: /메뉴추천/)]"""
import glob, json, os, re, sys, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOST = 'naesigane.co.kr'
key = [os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, 'static', '*.txt')) if re.fullmatch(r'[0-9a-f]{32}\.txt', os.path.basename(p))][0]
pre = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] not in ('', 'all') else ''
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'naesigane-indexnow'}), timeout=60).read().decode('utf-8')
robots = get(f'https://{HOST}/robots.txt')
maps = re.findall(r'(?im)^sitemap:\s*(\S+)', robots) or [f'https://{HOST}/sitemap.xml']
urls = []
for sm in maps:
    try:
        urls += re.findall(r'<loc>([^<]+)</loc>', get(sm))
    except Exception as e:
        print('사이트맵 못 읽음', sm, e)
urls = list(dict.fromkeys(u.strip() for u in urls))
if pre:  # 쉼표로 여러 개
    ps = [x.strip() for x in pre.split(',') if x.strip()]
    urls = [u for u in urls if any(urllib.parse.unquote(urllib.parse.urlparse(u).path).startswith(x) for x in ps)]
print('보낼 주소', len(urls))
for ep in ('https://api.indexnow.org/indexnow', 'https://searchadvisor.naver.com/indexnow'):
    for i in range(0, len(urls), 9000):
        body = json.dumps({'host': HOST, 'key': key, 'keyLocation': f'https://{HOST}/{key}.txt', 'urlList': urls[i:i + 9000]}).encode()
        try:
            r = urllib.request.urlopen(urllib.request.Request(ep, data=body, method='POST', headers={'Content-Type': 'application/json; charset=utf-8'}), timeout=60)
            print(ep, i, r.status)
        except urllib.error.HTTPError as e:
            print(ep, i, e.code, e.read()[:200])
        except Exception as e:
            print(ep, i, '실패', e)
