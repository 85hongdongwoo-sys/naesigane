"""영상이 없던 혼자 고치기 도구 페이지에 영상 칸을 붙여요 (sitewide 뒤에 실행)."""
import json, os
from urllib.parse import quote


def run(ROOT, OUT):
    import preview_dark as pdk
    d = json.load(open(os.path.join(ROOT, 'data', 'fix_more_videos.json'), encoding='utf-8'))['page']
    n = 0
    for path, (name, vs) in d.items():
        f = os.path.join(OUT, path.strip('/'), 'index.html')
        if not os.path.exists(f):
            continue
        s = open(f, encoding='utf-8').read()
        if 'id="vmore"' in s:
            continue
        box = (f'<section class="card" id="vmore"><h2>▶ {name} 영상 {len(vs)}개</h2><p class="sub">누르면 이 페이지에서 재생돼요. 휴대폰은 옆으로 넘겨 보세요.</p>{pdk.video_cards(vs, name.split(" ")[0])}'
               '<p class="sub" style="font-size:12.5px">영상은 각 유튜버 채널의 영상을 유튜브 공식 퍼가기로 보여 드려요.</p></section>')
        j = s.rfind('</main>')
        if j < 0:
            continue
        s = s[:j] + box + s[j:]
        if 'ytc' not in s[:j] or pdk.VIDEO_JS[:40] not in s:
            s = s.replace('</body>', '<style>' + pdk.VIDEO_CSS + '</style>' + pdk.VIDEO_JS + '</body>', 1)
        open(f, 'w', encoding='utf-8').write(s); n += 1
    print('고치기 영상 칸 추가:', n)
