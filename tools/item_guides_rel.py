"""품목 가이드(/생필품/<품목>/)에 쓸 네이버 연관 검색어 고르기 → data/deals/guide_related.json
data/keywords/keywords.json 의 'related'(연관어)를 검색이 많은 순서대로 보고 세 가지로 나눠요(검색량 숫자는 저장하지 않아요).
 buy  : 구매형('미니가습기'·'생수2L'·'대용량' …) → [연관어, 상품 이름에서 찾을 말]. 페이지에서 오늘 상품 이름에 그 말이 있을 때만
        '많이 찾는 조건별 최저가' 문단·필터 버튼·제목(상위 1~2개)에 써요. 맞는 상품이 없으면 안 써요.
 info : 정보형('~법'·'차이'·'세척'·'보관' …) → 소제목에 자연스럽게 넣어요(보관·관리법, 종류와 차이).
 ask  : 질문형('얼마'·'언제' …) → 자주 묻는 질문 제목으로.
/추천/<품목>/ 페이지가 따로 있는 품목은 '추천' 연관어를 쓰지 않아요(같은 검색어를 두 페이지가 노리지 않게).
사용: python3 tools/item_guides_rel.py"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from item_guides_data import G
from item_guides_x import X

REC_PAGES = {'커피', '핫팩', '청소기', '운동화', '수건', '양말', '두유', '라면', '기저귀', '화장지', '매트', '간식', '수세미', '세제', '케이블'}  # /추천/ 페이지 (deals_pages 추천 목록)
INFO = ('방법', '하는법', '법', '차이', '세척', '청소', '보관', '교체', '주기', '종류', '사용법', '고르는', '원리', '세탁', '관리', '효능', '먹는', '시간', '권장량')
ASK = ('얼마', '언제', '왜', '어디', '몇')
BAD = ('부작용', '효능', '효과', '치료', '암', '당뇨', '혈압', '다이어트', '증상', '음식')   # 건강·몸 효과를 말하는 연관어는 쓰지 않아요


def main():
    K = {k['keyword'].lower(): k for k in json.load(open(os.path.join(ROOT, 'data', 'keywords', 'keywords.json'), encoding='utf-8'))['keywords']}
    out = {}
    for item in list(G) + [q for q in X if q not in G]:
        kk = K.get(item.lower())
        if not kk or not kk.get('related'):
            continue
        def v(x):
            try:
                return float(str(x).replace('<', '').replace(',', '') or 0)
            except ValueError:
                return 0
        rel = sorted(kk['related'], key=lambda r: -(v(r.get('pc')) + v(r.get('mobile'))))
        buy, info, ask = [], [], []
        for r in rel[:40]:
            w = r['keyword']
            if item in REC_PAGES and '추천' in w:
                continue
            if any(b in w for b in BAD):
                continue
            mod = w.replace(item, '').replace(item.upper(), '').strip()
            if any(a in w for a in ASK):
                ask.append(w)
            elif mod in ('추천', '가격', '최저가', '순위', '비교', '종류') or any(i in mod for i in INFO):
                info.append(w)
            elif not mod or '추천' in mod or mod in ('할인', '쿠팡', '인기') or any(mod == x[1] for x in buy):
                continue
            else:
                buy.append([w, mod])
        out[item] = {'buy': buy[:20], 'info': info[:8], 'ask': ask[:5]}
    json.dump({'_note': '품목 가이드 연관 검색어 (tools/item_guides_rel.py 가 keywords.json 에서 만들어요. 검색량 숫자는 넣지 않아요)', 'items': out},
              open(os.path.join(ROOT, 'data', 'deals', 'guide_related.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(out), '품목', sum(len(v['buy']) for v in out.values()), '구매형', sum(len(v['info']) for v in out.values()), '정보형', sum(len(v['ask']) for v in out.values()), '질문형')


if __name__ == '__main__':
    main()
