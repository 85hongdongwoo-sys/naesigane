-- 내시간에 상품 모음 (쿠팡 파트너스 API로 모은 상품, 수십만 개까지)
-- 수집기(GitHub Actions)가 service 키로 넣고, 사이트(Cloudflare)는 누구나 읽기만 해요.
create table if not exists public.products (
  id text primary key,            -- 쿠팡 상품번호
  name text not null,
  price int not null,
  url text not null,              -- 파트너스 제휴 링크 (link.coupang.com)
  img text,
  rocket boolean default false,
  kw text,                        -- 찾은 검색어 / 카테고리 이름
  first_seen date default current_date,
  last_seen date default current_date,
  lo int,                         -- 기록 중 가장 싼 값
  hi int,
  days int default 1,
  updated_at timestamptz default now()
);
create index if not exists products_kw_idx on public.products (kw);
create index if not exists products_seen_idx on public.products (last_seen desc);

create table if not exists public.product_prices (
  id text not null references public.products(id) on delete cascade,
  d date not null,
  price int not null,
  primary key (id, d)
);

alter table public.products enable row level security;
alter table public.product_prices enable row level security;
drop policy if exists "누구나 상품 읽기" on public.products;
create policy "누구나 상품 읽기" on public.products for select using (true);
drop policy if exists "누구나 가격 읽기" on public.product_prices;
create policy "누구나 가격 읽기" on public.product_prices for select using (true);
-- 쓰기 정책은 없어요: service 키(수집기)만 쓸 수 있어요.
