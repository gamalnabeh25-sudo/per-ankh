-- بر عنخ: حفظ تقدم الأكاديمية على الحساب + خصوصية افتراضية للحسابات الجديدة + حالة الإعجاب
-- إضافي فقط: لا يحذف ولا يعدّل أي صف موجود في الملفات الشخصية.

-- 1) تقدم الأكاديمية ومكان التوقف (صف واحد لكل عضو)
create table if not exists public.member_academy_progress (
  member_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  last_position jsonb,
  updated_at timestamptz not null default now()
);
alter table public.member_academy_progress enable row level security;
revoke all on public.member_academy_progress from anon, authenticated;
drop policy if exists member_academy_progress_admin on public.member_academy_progress;
create policy member_academy_progress_admin on public.member_academy_progress for all to authenticated
  using (exists (select 1 from public.user_roles where user_id = auth.uid() and role = 'admin'))
  with check (exists (select 1 from public.user_roles where user_id = auth.uid() and role = 'admin'));

create or replace function public.get_academy_progress()
returns table(data jsonb, last_position jsonb, updated_at timestamptz)
language plpgsql security definer set search_path = public as $$
begin
  if auth.uid() is null then raise exception 'يلزم تسجيل الدخول'; end if;
  return query select p.data, p.last_position, p.updated_at
               from public.member_academy_progress p where p.member_id = auth.uid();
end; $$;

create or replace function public.save_academy_progress(p_data jsonb, p_last jsonb)
returns void language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid();
begin
  if v_uid is null then raise exception 'يلزم تسجيل الدخول'; end if;
  if p_data is null or jsonb_typeof(p_data) <> 'object' or length(p_data::text) > 100000 then
    raise exception 'بيانات غير صالحة'; end if;
  if p_last is not null and (jsonb_typeof(p_last) <> 'object' or length(p_last::text) > 2000) then
    raise exception 'بيانات غير صالحة'; end if;
  insert into public.member_academy_progress (member_id, data, last_position, updated_at)
  values (v_uid, p_data, p_last, now())
  on conflict (member_id) do update
    set data = excluded.data, last_position = excluded.last_position, updated_at = now();
end; $$;
revoke all on function public.get_academy_progress() from public, anon;
revoke all on function public.save_academy_progress(jsonb, jsonb) from public, anon;
grant execute on function public.get_academy_progress() to authenticated;
grant execute on function public.save_academy_progress(jsonb, jsonb) to authenticated;

-- 2) حالة إعجاب العضو بالصفحة (تُقرأ بعد كل تحديث للصفحة)
create or replace function public.get_page_like_state(p_page_id text)
returns table(liked boolean, likes int)
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid();
begin
  if p_page_id is null or length(p_page_id) > 200 then raise exception 'معرّف الصفحة غير صالح'; end if;
  return query select
    (v_uid is not null and exists (select 1 from public.page_likes l where l.page_id = p_page_id and l.member_id = v_uid)),
    (select count(*)::int from public.page_likes l where l.page_id = p_page_id);
end; $$;
revoke all on function public.get_page_like_state(text) from public;
grant execute on function public.get_page_like_state(text) to anon, authenticated;

-- 3) لوحات الصدارة اليومية والأسبوعية (أفضل 3 اليوم وأفضل 10 في الأسبوع). لا تغيير في الخصوصية: يظهر العضو فقط بعد أول نقاط،
--    وبشرط أن يكون ملفه عامًا وغير مستبعد (اختيار العضو محترم). الحسابات الحالية لا تتغير.
create or replace view public.community_leaderboard_daily as
  select d.member_id, pr.display_name,
         case when pr.avatar_approved then pr.avatar_url else null end as avatar_url,
         sum(d.points)::int as points
  from public.member_points_daily d
  join public.profiles pr on pr.id = d.member_id
  where d.day = (now() at time zone 'Africa/Cairo')::date and pr.is_public = true and pr.leaderboard_excluded = false
  group by d.member_id, pr.display_name, pr.avatar_url, pr.avatar_approved
  having sum(d.points) > 0
  order by points desc
  limit 3;
create or replace view public.community_leaderboard_weekly as
  select d.member_id, pr.display_name,
         case when pr.avatar_approved then pr.avatar_url else null end as avatar_url,
         sum(d.points)::int as points
  from public.member_points_daily d
  join public.profiles pr on pr.id = d.member_id
  where d.day > (now() at time zone 'Africa/Cairo')::date - 7 and pr.is_public = true and pr.leaderboard_excluded = false
  group by d.member_id, pr.display_name, pr.avatar_url, pr.avatar_approved
  having sum(d.points) > 0
  order by points desc
  limit 10;
grant select on public.community_leaderboard_daily to anon, authenticated;
grant select on public.community_leaderboard_weekly to anon, authenticated;

-- 4) حدّ اليوم عند منتصف الليل بتوقيت القاهرة (Africa/Cairo، يراعي التوقيت الصيفي) بدل UTC.
--    نفس منطق الدالة تمامًا، والتغيير الوحيد تاريخ اليوم. الصفوف القديمة لا تُعدَّل.
create or replace function public._award_points(p_member uuid, p_category text, p_points int, p_daily_cap int)
returns void language plpgsql security definer set search_path = public as $$
declare
  v_today int;
begin
  if p_member is null or p_points <= 0 then return; end if;
  select coalesce(points, 0) into v_today from public.member_points_daily
  where member_id = p_member and day = (now() at time zone 'Africa/Cairo')::date and category = p_category;
  v_today := coalesce(v_today, 0);
  if v_today >= p_daily_cap then return; end if;
  p_points := least(p_points, p_daily_cap - v_today);
  insert into public.member_points_daily (member_id, day, category, points)
  values (p_member, (now() at time zone 'Africa/Cairo')::date, p_category, p_points)
  on conflict (member_id, day, category) do update set points = member_points_daily.points + p_points;
  insert into public.member_points (member_id, points, updated_at)
  values (p_member, p_points, now())
  on conflict (member_id) do update set points = member_points.points + p_points, updated_at = now();
end; $$;
revoke all on function public._award_points(uuid,text,int,int) from public, anon, authenticated;
