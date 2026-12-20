// 토스 쉐어링크 PC 화면(https://sharelink.toss.im/home, 로그인 상태)에서 실행.
// 오늘 선착순특가 목록을 가져와 상품마다 쉐어링크를 발급하고, 결과를 base64(JSON) 문자열로 돌려줘요.
// 결과: {deal:[...선착순], best:[...BEST 100]}
// 각 줄: [상품명, 쉐어링크, 사진주소, 조회수, 30일최저가여부, 마감시각, 품절여부]
// 로그인이 풀렸으면 'LOGIN' 으로 시작하는 문자열을 돌려줘요.
(async () => {
  const api = '/api-public/v3/shopping/sharelink';
  let all = [], cur = null;
  for (let i = 0; i < 12; i++) {
    const res = await fetch(api + '/curation-sections/TODAY_DEAL/items?size=50' + (cur ? '&nextCursor=' + encodeURIComponent(cur) : ''));
    if (res.status === 401 || res.status === 403) return 'LOGIN ' + res.status;
    const r = await res.json();
    if (r.resultType !== 'SUCCESS') return 'LOGIN ' + JSON.stringify(r).slice(0, 200);
    const s = r.success;
    const before = all.length;
    all.push(...s.items);
    cur = s.paging && s.paging.nextCursor;
    if (!cur || all.length === before) break;
  }
  const m = new Map();
  for (const x of all) m.set(x.taca.productView.tacaItemId, x);
  const out = [];
  for (const x of m.values()) {
    if (!x.linkIssueAvailability || !x.linkIssueAvailability.available) continue;
    const v = x.taca.productView;
    let l = null;
    try {
      const r = await (await fetch(api + '/link/issue', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ tacaItemId: v.tacaItemId }) })).json();
      l = (JSON.stringify(r).match(/https:\/\/toss\.shopping\/_m\/[A-Za-z0-9]+/) || [])[0];
    } catch (e) {}
    if (!l) continue;
    out.push([v.displayName, l, v.thumbnailUrl, x.taca.displayContext.pageViewCount, !!x.taca.displayContext.isLowestPriceIn30Days, x.todayDeal && x.todayDeal.endAt, !!v.isSoldOut]);
    await new Promise(r => setTimeout(r, 400));
  }
  // 많이 팔리는 BEST 100 (가격 없음, 판매량 순)
  const best = [];
  try {
    let bl = [], bc = null;
    for (let i = 0; i < 4; i++) {
      const j = await (await fetch(api + '/curation-sections/BEST_SELLING/items?size=100' + (bc ? '&nextCursor=' + encodeURIComponent(bc) : ''))).json();
      const s = j.success || {}; const n0 = bl.length;
      bl.push(...(s.items || [])); bc = s.paging && s.paging.nextCursor;
      if (!bc || bl.length === n0) break;
    }
    const seen = new Set();
    for (const x of bl) {
      const v = x.taca.productView;
      if (seen.has(v.tacaItemId) || !x.linkIssueAvailability || !x.linkIssueAvailability.available) continue;
      seen.add(v.tacaItemId);
      let l = null;
      try {
        const r = await (await fetch(api + '/link/issue', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ tacaItemId: v.tacaItemId }) })).json();
        l = (JSON.stringify(r).match(/https:\/\/toss\.shopping\/_m\/[A-Za-z0-9]+/) || [])[0];
      } catch (e) {}
      if (l) best.push([v.displayName, l, v.thumbnailUrl, x.taca.displayContext.pageViewCount, !!x.taca.displayContext.isLowestPriceIn30Days]);
      await new Promise(r => setTimeout(r, 350));
    }
  } catch (e) {}
  return btoa(unescape(encodeURIComponent(JSON.stringify({ deal: out, best }))));
})()
