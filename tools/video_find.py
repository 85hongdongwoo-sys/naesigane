"""품목 가이드 영상 찾기 (GitHub Actions videos.yml 에서 돌려요 — 작업 PC에서는 유튜브 접속이 막혀 있어요).
품목마다 한국어 영상 3개까지: '고르는 법'·'비교'·'사용법·관리' 검색어로 찾아서 아래 조건을 모두 통과한 것만 data/item_videos.json 에 넣어요.
 - 조회수 1만 이상, 1분 넘고 60분 미만 (쇼츠 제외)
 - 퍼가기 허용: oEmbed 200 + playableInEmbed
 - 광고·협찬 제외: '유료 광고 포함' 표시(paidContentOverlay), 제목·설명의 협찬/광고/수수료/파트너스/제품 제공 같은 말
 - 방송사·연예인 채널 제외(목록), 제조사 공식 채널은 허용
이미 있는 영상은 그대로 두고 3개가 안 되는 품목만 채워요. 각 영상에 제목에서 만든 한 줄 요약을 6번째 칸으로 붙여요.
사용: python3 tools/video_find.py [품목 ...]"""
import json, os, re, sys, time, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from item_guides_data import G
from item_guides_x import X

VP = os.path.join(ROOT, 'data', 'item_videos.json')
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept-Language': 'ko-KR,ko;q=0.9', 'Cookie': 'CONSENT=YES+cb; SOCS=CAI'}
BAD_CH = ('KBS', 'MBC', 'SBS', 'JTBC', 'tvN', 'TVN', 'YTN', '연합뉴스', 'MBN', '채널A', 'TV조선', 'TVCHOSUN', 'EBS', '스브스', '엠뚜루', '14F', '비디오머그', '달라스튜디오', '뉴스', 'News', 'NEWS',
          '디글', '티비플', '문명특급', '놀면뭐하니', '런닝맨', '나혼자산다', '전참시', '편스토랑', 'Mnet', 'KBS Entertain', 'SBS Entertainment', 'ENA', 'tvN D', '채널S', 'MBCNEWS')
BAD_W = ('협찬', '유료광고', '유료 광고', '광고 포함', '광고포함', '수수료', '파트너스', '제품을 제공', '제품 제공', '지원받', '지원을 받', 'PPL', '#광고', '[광고]', '(광고)', '#AD', '#ad ', '브랜디드', '제작지원', '제작 지원', '쿠팡 링크', '구매링크', '구매 링크')


def get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read().decode('utf-8', 'ignore')


def js_obj(html, name):
    i = html.find(name + ' = ')
    if i < 0:
        i = html.find(name + '=')
        if i < 0:
            return None
    j = html.find('{', i)
    try:
        return json.JSONDecoder().raw_decode(html[j:])[0]
    except Exception:
        return None


def walk(o, key):
    if isinstance(o, dict):
        if key in o:
            yield o[key]
        for v in o.values():
            yield from walk(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, key)


def secs(t):
    p = [int(x) for x in re.findall(r'\d+', t or '')]
    s = 0
    for x in p:
        s = s * 60 + x
    return s


def views(t):
    m = re.search(r'([\d,]+)', (t or '').replace('.', ''))
    if not m:
        return 0
    v = int(m.group(1).replace(',', ''))
    if '만' in (t or ''):
        v = int(float(re.search(r'([\d.]+)', t).group(1)) * 10000)
    return v


def search(q):
    html = get('https://www.youtube.com/results?' + urllib.parse.urlencode({'search_query': q, 'hl': 'ko', 'gl': 'KR'}))
    d = js_obj(html, 'ytInitialData')
    out = []
    for v in walk(d or {}, 'videoRenderer'):
        try:
            vid = v['videoId']; title = ''.join(r['text'] for r in v['title']['runs'])
            ch = ''.join(r['text'] for r in v.get('ownerText', {}).get('runs', []))
            ln = (v.get('lengthText') or {}).get('simpleText', '')
            vw = views((v.get('viewCountText') or {}).get('simpleText', ''))
        except Exception:
            continue
        out.append([vid, title, vw, ch, ln])
    return out


WHY = {}


def ok_video(v):
    vid, title, vw, ch, ln = v
    s = secs(ln)
    if vw < 10000 or not (60 < s < 3600) or '#shorts' in title.lower() or 'shorts' in title.lower():
        WHY['basic'] = WHY.get('basic', 0) + 1
        return False
    if any(b in ch for b in BAD_CH) or any(b in title for b in BAD_W) or not re.search(r'[가-힣]', title):
        WHY['channel_title'] = WHY.get('channel_title', 0) + 1
        return False
    try:
        get('https://www.youtube.com/oembed?' + urllib.parse.urlencode({'url': f'https://www.youtube.com/watch?v={vid}', 'format': 'json'}))
    except Exception:
        WHY['oembed'] = WHY.get('oembed', 0) + 1
        return False
    try:
        w = get(f'https://www.youtube.com/watch?v={vid}&hl=ko')
    except Exception as e:
        WHY['watch_err'] = WHY.get('watch_err', 0) + 1; print('  watch', vid, e)
        return False
    pr = js_obj(w, 'ytInitialPlayerResponse') or {}
    if not pr:
        WHY['parse'] = WHY.get('parse', 0) + 1
        return False
    if pr.get('paidContentOverlay') or '"isPaidPromotion":true' in w:   # '유료 광고 포함' 표시
        WHY['paid'] = WHY.get('paid', 0) + 1
        return False
    st = (pr.get('playabilityStatus') or {})
    WHY['st_' + str(st.get('status'))] = WHY.get('st_' + str(st.get('status')), 0) + 1
    if st.get('playableInEmbed') is False:
        WHY['embed'] = WHY.get('embed', 0) + 1
        return False
    if st.get('status') != 'OK':   # 봇 확인 화면 등으로 광고 표시·설명을 못 읽으면 넣지 않아요 (확인 못 한 영상은 빼요)
        return False
    desc = (pr.get('videoDetails') or {}).get('shortDescription', '')
    if any(b in desc for b in BAD_W):
        WHY['desc_ad'] = WHY.get('desc_ad', 0) + 1
        return False
    return True


def summary(k, title, ch):
    t = title
    kind = ('고르는 기준을 정리해 주는' if re.search('고르|선택|구매|사기 전|살 때|가이드', t) else
            '여러 제품을 나란히 비교하는' if re.search('비교|vs|VS|순위|추천|TOP|top|베스트', t) else
            '쓰는 방법을 보여 주는' if re.search('사용법|쓰는 법|쓰는법|사용 방법|하는 법|하는법|방법', t) else
            '세척·관리 요령을 알려 주는' if re.search('세척|청소|관리|보관|교체', t) else
            '실제로 써 본 느낌을 전하는' if re.search('리뷰|후기|사용기|개봉', t) else f'{k} 정보를 다룬')
    return f'{ch} 채널의 {k} {kind} 영상이에요.'


def main():
    want = sys.argv[1:] or (list(G) + [q for q in X if q not in G])
    V = json.load(open(VP, encoding='utf-8')) if os.path.exists(VP) else {}
    used = {v[0] for vs in V.values() for v in vs}
    for k in want:
        have = V.get(k, [])
        for v in have:
            if len(v) < 6:
                v.append(summary(k, v[1], v[3]))
        if len(have) >= 3:
            continue
        for q in (f'{k} 고르는 법', f'{k} 비교 추천', f'{k} 사용법 관리'):
            if len(have) >= 3:
                break
            try:
                res = search(q)
            except Exception as e:
                print('검색 실패', q, e); continue
            got = 0
            for v in res[:12]:
                if v[0] in used or k.replace(' ', '')[:2] not in v[1].replace(' ', ''):
                    continue
                if ok_video(v):
                    have.append(v + [summary(k, v[1], v[3])]); used.add(v[0]); got += 1
                    if got >= 1 or len(have) >= 3:
                        break
                time.sleep(0.2)
            time.sleep(0.5)
        if have:
            V[k] = have[:3]
        print(k, len(have), WHY)
        json.dump(V, open(VP, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(V, open(VP, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('영상 있는 품목', sum(1 for v in V.values() if v), '영상', sum(len(v) for v in V.values()))


if __name__ == '__main__':
    main()
