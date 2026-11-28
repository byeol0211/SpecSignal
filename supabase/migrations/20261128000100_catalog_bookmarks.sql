create table public.catalog_bookmarks (
  user_id uuid not null default auth.uid() references public.profiles(id) on delete cascade,
  item_id text not null check (
    item_id ~ '^cert-[0-9]{1,16}$' or item_id ~ '^contest-[0-9a-f-]{1,64}$'
  ),
  title text not null check (char_length(title) between 1 and 300),
  created_at timestamptz not null default now(),
  primary key (user_id, item_id)
);

alter table public.catalog_bookmarks enable row level security;
grant select, insert, update, delete on public.catalog_bookmarks to authenticated;

create policy catalog_bookmarks_own on public.catalog_bookmarks
  for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));
