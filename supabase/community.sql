-- 내시간에 참여 기능: 회원(레벨·포인트), 핫딜 제보 게시판, 장터, 0원·공짜
-- 쓰기는 모두 아래 함수(rpc)로만 — 함수 안에서 로그인·레벨·금지어를 검사해요.

-- ── 회원 정보 ───────────────────────────────────────────
create table if not exists public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  nickname text not null default '회원',
  avatar text,
  points int not null default 0,
  last_checkin date,
  created_at timestamptz default now()
);
create or replace function public.lv(p int) returns int language sql immutable as $$ select least(10, 1 + p / 100) $$;

create or replace function public.handle_new_user() returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, nickname, avatar)
  values (new.id,
          left(coalesce(new.raw_user_meta_data->>'nickname', new.raw_user_meta_data->>'name', new.raw_user_meta_data->>'preferred_username', '회원'), 20),
          coalesce(new.raw_user_meta_data->>'picture', new.raw_user_meta_data->>'avatar_url'))
  on conflict (id) do nothing;
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users for each row execute function public.handle_new_user();
insert into public.profiles (id, nickname, avatar)
select id, left(coalesce(raw_user_meta_data->>'nickname', raw_user_meta_data->>'name', '회원'), 20), raw_user_meta_data->>'picture' from auth.users
on conflict (id) do nothing;

create or replace function public.add_points(uid uuid, n int) returns void language sql security definer set search_path = public as $$
  update public.profiles set points = points + n where id = uid $$;

-- 금지: 전화번호·계좌번호·욕설 일부
create or replace function public.bad_text(t text) returns boolean language sql immutable as $$
  select coalesce(t, '') ~ '(01[016789][- .]?\d{3,4}[- .]?\d{4})|(\d{2,6}-\d{2,6}-\d{2,8})|(시발|씨발|병신|개새)' $$;

-- ── 핫딜 제보 ───────────────────────────────────────────
create table if not exists public.deals (
  id bigserial primary key,
  user_id uuid not null references public.profiles(id) on delete cascade,
  cat text not null, mall text not null, title text not null,
  url text not null, aff_url text, img text,
  price int not null, ship text not null default '무료',
  body text default '', is_ad boolean default false,
  ended boolean default false,
  up int default 0, down int default 0, bought int default 0, end_reports int default 0,
  views int default 0, comments int default 0,
  created_at timestamptz default now()
);
create index if not exists deals_new_idx on public.deals (id desc);
create table if not exists public.deal_votes (
  deal_id bigint references public.deals(id) on delete cascade,
  user_id uuid references public.profiles(id) on delete cascade,
  kind text check (kind in ('up','down','bought','end')),
  primary key (deal_id, user_id, kind)
);
-- 쿠팡 주소는 제휴 링크(aff_url)가 생기기 전까지 밖으로 내보내지 않아요 (수집기가 매시간 바꿔요)
create or replace view public.deals_public as
  select d.id, d.cat, d.mall, d.title, d.img, d.price, d.ship, d.body, d.is_ad, d.ended,
         d.up, d.down, d.bought, d.views, d.comments, d.created_at,
         case when d.url ~* 'coupang\.com' and d.url !~* 'link\.coupang\.com' then d.aff_url else coalesce(d.aff_url, d.url) end as link,
         p.nickname, public.lv(p.points) as level
  from public.deals d join public.profiles p on p.id = d.user_id;

create or replace function public.create_deal(p_cat text, p_mall text, p_title text, p_url text, p_price int, p_ship text, p_body text, p_img text, p_is_ad boolean)
returns bigint language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); nid bigint;
begin
  if uid is null then raise exception '로그인이 필요해요'; end if;
  if length(coalesce(p_title,'')) < 4 or p_url !~* '^https?://' or p_price < 0 then raise exception '상품 이름·주소·가격을 확인해 주세요'; end if;
  if public.bad_text(p_title) or public.bad_text(p_body) then raise exception '전화번호·계좌번호·욕설은 쓸 수 없어요'; end if;
  if exists (select 1 from public.deals where url = p_url and created_at > now() - interval '1 day') then raise exception '같은 상품이 오늘 이미 올라왔어요'; end if;
  if (select count(*) from public.deals where user_id = uid and created_at > now() - interval '1 day') >= 10 then raise exception '하루에 10개까지 올릴 수 있어요'; end if;
  insert into public.deals (user_id, cat, mall, title, url, price, ship, body, img, is_ad)
  values (uid, left(p_cat,20), left(p_mall,20), left(p_title,120), left(p_url,800), p_price, left(coalesce(p_ship,'무료'),20), left(coalesce(p_body,''),3000), nullif(left(coalesce(p_img,''),800),''), coalesce(p_is_ad,false))
  returning id into nid;
  perform public.add_points(uid, 30);
  return nid;
end $$;

create or replace function public.vote_deal(p_id bigint, p_kind text) returns json language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); owner uuid; d record;
begin
  if uid is null then raise exception '로그인이 필요해요'; end if;
  insert into public.deal_votes values (p_id, uid, p_kind) on conflict do nothing;
  if not found then raise exception '이미 눌렀어요'; end if;
  update public.deals set
    up = up + (p_kind='up')::int, down = down + (p_kind='down')::int, bought = bought + (p_kind='bought')::int,
    end_reports = end_reports + (p_kind='end')::int,
    ended = ended or (p_kind='end' and end_reports + 1 >= 3)
  where id = p_id returning * into d;
  if p_kind = 'up' and d.up = 10 then perform public.add_points(d.user_id, 50); end if;
  return json_build_object('up', d.up, 'down', d.down, 'bought', d.bought, 'ended', d.ended);
end $$;

create or replace function public.view_deal(p_id bigint) returns void language sql security definer set search_path = public as $$
  update public.deals set views = views + 1 where id = p_id $$;

-- ── 댓글 (핫딜·장터 같이) ───────────────────────────────
create table if not exists public.comments (
  id bigserial primary key,
  board text not null check (board in ('deal','market')),
  post_id bigint not null,
  user_id uuid not null references public.profiles(id) on delete cascade,
  parent_id bigint,
  body text not null,
  created_at timestamptz default now()
);
create index if not exists comments_post_idx on public.comments (board, post_id, id);
create or replace view public.comments_public as
  select c.id, c.board, c.post_id, c.parent_id, c.body, c.created_at, p.nickname, public.lv(p.points) as level
  from public.comments c join public.profiles p on p.id = c.user_id;
create or replace function public.add_comment(p_board text, p_post bigint, p_body text, p_parent bigint)
returns bigint language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); nid bigint;
begin
  if uid is null then raise exception '로그인이 필요해요'; end if;
  if length(trim(coalesce(p_body,''))) < 2 then raise exception '두 글자 이상 써 주세요'; end if;
  if public.bad_text(p_body) then raise exception '전화번호·계좌번호·욕설은 쓸 수 없어요'; end if;
  insert into public.comments (board, post_id, user_id, parent_id, body) values (p_board, p_post, uid, p_parent, left(p_body, 1000)) returning id into nid;
  if p_board = 'deal' then update public.deals set comments = comments + 1 where id = p_post;
  else update public.market set comments = comments + 1 where id = p_post; end if;
  perform public.add_points(uid, 2);
  return nid;
end $$;

-- ── 출석체크 ────────────────────────────────────────────
create or replace function public.checkin() returns json language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); pr record;
begin
  if uid is null then raise exception '로그인이 필요해요'; end if;
  update public.profiles set points = points + 10, last_checkin = current_date
  where id = uid and (last_checkin is null or last_checkin < current_date) returning * into pr;
  if pr is null then raise exception '오늘은 이미 출석했어요'; end if;
  return json_build_object('points', pr.points, 'level', public.lv(pr.points));
end $$;
create or replace function public.me() returns json language sql security definer set search_path = public as $$
  select json_build_object('nickname', nickname, 'points', points, 'level', public.lv(points), 'checked', last_checkin = current_date)
  from public.profiles where id = auth.uid() $$;

-- ── 장터 ────────────────────────────────────────────────
create table if not exists public.market (
  id bigserial primary key,
  user_id uuid not null references public.profiles(id) on delete cascade,
  cat text not null, title text not null, price int not null,
  region text default '', cond text default '중고',
  body text default '', imgs text[] default '{}',
  status text default '판매중' check (status in ('판매중','예약중','거래완료')),
  views int default 0, comments int default 0, reports int default 0, hidden boolean default false,
  bumped_at timestamptz default now(),
  created_at timestamptz default now()
);
create index if not exists market_bump_idx on public.market (bumped_at desc);
create or replace view public.market_public as
  select m.id, m.cat, m.title, m.price, m.region, m.cond, m.body, m.imgs, m.status, m.views, m.comments, m.bumped_at, m.created_at,
         p.nickname, public.lv(p.points) as level, (m.user_id = auth.uid()) as mine
  from public.market m join public.profiles p on p.id = m.user_id where not m.hidden;
create or replace function public.create_listing(p_cat text, p_title text, p_price int, p_region text, p_cond text, p_body text, p_imgs text[])
returns bigint language plpgsql security definer set search_path = public as $$
declare uid uuid := auth.uid(); pts int; nid bigint;
begin
  if uid is null then raise exception '로그인이 필요해요'; end if;
  select points into pts from public.profiles where id = uid;
  if public.lv(pts) < 3 then raise exception '장터 판매는 레벨 3(포인트 200)부터예요. 지금 레벨 %', public.lv(pts); end if;
  if length(coalesce(p_title,'')) < 2 or p_price < 0 then raise exception '제목·가격을 확인해 주세요'; end if;
  if public.bad_text(p_title) or public.bad_text(p_body) then raise exception '전화번호·계좌번호는 쓸 수 없어요. 연락은 댓글로 해 주세요'; end if;
  if (select count(*) from public.market where user_id = uid and created_at > now() - interval '1 day') >= 5 then raise exception '하루에 5개까지 올릴 수 있어요'; end if;
  insert into public.market (user_id, cat, title, price, region, cond, body, imgs)
  values (uid, left(p_cat,20), left(p_title,80), p_price, left(coalesce(p_region,''),30), left(coalesce(p_cond,'중고'),10), left(coalesce(p_body,''),3000), coalesce(p_imgs[1:5],'{}'))
  returning id into nid;
  return nid;
end $$;
create or replace function public.set_listing_status(p_id bigint, p_status text) returns void language plpgsql security definer set search_path = public as $$
begin
  update public.market set status = p_status where id = p_id and user_id = auth.uid();
  if not found then raise exception '내 글만 바꿀 수 있어요'; end if;
end $$;
create or replace function public.report_listing(p_id bigint) returns void language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception '로그인이 필요해요'; end if;
  update public.market set reports = reports + 1, hidden = (reports + 1 >= 3) where id = p_id;
end $$;
create or replace function public.view_listing(p_id bigint) returns void language sql security definer set search_path = public as $$
  update public.market set views = views + 1 where id = p_id $$;

-- ── 0원·공짜 (운영자가 넣음, 링크는 회원만) ─────────────
create table if not exists public.freebies (
  id bigserial primary key,
  cat text not null, title text not null, descr text default '', until text default '상시',
  src text default '', img text, url text not null, sort int default 100, active boolean default true,
  created_at timestamptz default now()
);
create or replace view public.freebies_public as
  select id, cat, title, descr, until, src, img, sort, created_at from public.freebies where active;
create or replace function public.freebie_link(p_id bigint) returns text language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception '회원만 받을 수 있어요'; end if;
  return (select url from public.freebies where id = p_id and active);
end $$;

-- ── 권한 ────────────────────────────────────────────────
alter table public.profiles enable row level security;
alter table public.deals enable row level security;
alter table public.deal_votes enable row level security;
alter table public.comments enable row level security;
alter table public.market enable row level security;
alter table public.freebies enable row level security;
drop policy if exists profiles_self on public.profiles;
create policy profiles_self on public.profiles for select using (id = auth.uid());
-- 표(테이블)는 직접 못 읽고, 공개 view와 함수로만
revoke all on public.deals, public.deal_votes, public.comments, public.market, public.freebies from anon, authenticated;
grant select on public.deals_public, public.comments_public, public.market_public, public.freebies_public to anon, authenticated;
grant execute on function public.create_deal, public.vote_deal, public.view_deal, public.add_comment, public.checkin, public.me,
  public.create_listing, public.set_listing_status, public.report_listing, public.view_listing, public.freebie_link to anon, authenticated;
revoke execute on function public.add_points from anon, authenticated;

-- ── 장터 사진 저장소 ────────────────────────────────────
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('market', 'market', true, 3145728, array['image/jpeg','image/png','image/webp'])
on conflict (id) do nothing;
drop policy if exists market_upload on storage.objects;
create policy market_upload on storage.objects for insert to authenticated
  with check (bucket_id = 'market' and (storage.foldername(name))[1] = auth.uid()::text);
