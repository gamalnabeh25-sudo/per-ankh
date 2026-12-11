-- ============================================================================
-- Per Ankh: member follow-up layer
-- APPLIED to the live project 2026-12-11 13:30 EET, after Gamal approved the
-- additive change. Additive only: no existing row or column was changed, every
-- new column has a default that keeps the old behaviour. File this under
-- supabase/migrations/ in the repo so the schema has a record.
-- Rollback: supabase/migrations/REVERT_support_layer.sql (to be written with it).
-- ============================================================================

-- 1) Answers on page comments.
--    Today page_comments is a flat list: a member's question on a king or site
--    page has nowhere to be answered. A reply is a child row.
alter table public.page_comments
  add column if not exists parent_id bigint references public.page_comments(id) on delete cascade;
alter table public.page_comments
  add column if not exists is_official boolean not null default false;
create index if not exists page_comments_parent_idx
  on public.page_comments (parent_id, created_at);

-- 2) The site answers as the site, not as Gamal's personal account.
--    community_replies rows carry author_name text; the flag makes an answer
--    render as "إدارة بر عنخ" and never as a member's own contribution.
alter table public.community_replies
  add column if not exists is_official boolean not null default false;

-- 3) Closing state, so "answered" and "closed" are facts, not guesses.
alter table public.page_comments
  add column if not exists support_status text not null default 'open'
  check (support_status in ('open','answered','closed'));
alter table public.community_discussions
  add column if not exists support_status text not null default 'open'
  check (support_status in ('open','answered','closed'));

-- 4) The member finds out an answer arrived. Without this a reply is silent.
create table if not exists public.member_notifications (
  id bigint generated always as identity primary key,
  member_id uuid not null references auth.users(id) on delete cascade,
  kind text not null check (kind in ('answer','moderation','badge')),
  target_type text not null check (target_type in ('comment','discussion','reply','article')),
  target_id text not null,
  body text not null default '',
  read_at timestamptz,
  created_at timestamptz not null default now()
);
create index if not exists member_notifications_member_idx
  on public.member_notifications (member_id, read_at, created_at desc);
alter table public.member_notifications enable row level security;
create policy member_notifications_own on public.member_notifications
  for select to authenticated using (auth.uid() = member_id);
create policy member_notifications_update_own on public.member_notifications
  for update to authenticated using (auth.uid() = member_id)
  with check (auth.uid() = member_id);
create policy member_notifications_admin on public.member_notifications
  for all to authenticated
  using (exists (select 1 from public.user_roles where user_id = auth.uid() and role = 'admin'))
  with check (exists (select 1 from public.user_roles where user_id = auth.uid() and role = 'admin'));
revoke insert, update, delete on public.member_notifications from anon;
-- the member may only clear the "read" mark on their own rows; inserts happen in the functions below
revoke update on public.member_notifications from authenticated;
grant update (read_at) on public.member_notifications to authenticated;

-- 5) One guarded way to answer. Admin check inside, no service key anywhere,
--    no write grants handed to a browser.
create or replace function public.admin_answer_comment(p_comment_id bigint, p_body text)
returns bigint language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid();
  v_body text := nullif(btrim(coalesce(p_body,'')), '');
  v_parent public.page_comments;
  v_id bigint;
begin
  if v_uid is null or not exists (select 1 from public.user_roles
                                  where user_id = v_uid and role = 'admin') then
    raise exception 'غير مصرح';
  end if;
  if v_body is null or length(v_body) < 3 or length(v_body) > 3000 then
    raise exception 'طول الرد غير صالح';
  end if;
  select * into v_parent from public.page_comments
    where id = p_comment_id and parent_id is null and is_official = false;
  if v_parent.id is null then raise exception 'التعليق غير موجود'; end if;
  insert into public.page_comments (page_id, parent_id, display_name, body, status,
                                    is_official, support_status, member_id, visitor_hash)
  values (v_parent.page_id, v_parent.id, 'إدارة بر عنخ', v_body, 'approved',
          true, 'closed', null, 'official:' || v_parent.id::text)
  returning id into v_id;
  -- answering implies approving: the admin has read it, so it must not stay pending
  update public.page_comments set status = 'approved', support_status = 'closed', updated_at = now()
    where id = v_parent.id;
  if v_parent.member_id is not null then
    insert into public.member_notifications (member_id, kind, target_type, target_id, body)
    values (v_parent.member_id, 'answer', 'comment', v_parent.id::text, v_body);
  end if;
  return v_id;
end; $$;

create or replace function public.admin_answer_discussion(p_discussion_id uuid, p_body text)
returns bigint language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid();
  v_body text := nullif(btrim(coalesce(p_body,'')), '');
  v_id bigint;
  v_member uuid;
begin
  if v_uid is null or not exists (select 1 from public.user_roles
                                  where user_id = v_uid and role = 'admin') then
    raise exception 'غير مصرح';
  end if;
  if v_body is null or length(v_body) < 3 or length(v_body) > 3000 then
    raise exception 'طول الرد غير صالح';
  end if;
  select member_id into v_member from public.community_discussions
    where id = p_discussion_id;
  if not found then raise exception 'المناقشة غير موجودة'; end if;
  insert into public.community_replies (discussion_id, member_id, author_name, body, status, is_official)
  values (p_discussion_id, v_uid, 'إدارة بر عنخ', v_body, 'approved', true)
  returning id into v_id;
  update public.community_discussions set status = 'approved', support_status = 'closed', updated_at = now()
    where id = p_discussion_id;
  if v_member is not null then
    insert into public.member_notifications (member_id, kind, target_type, target_id, body)
    values (v_member, 'answer', 'discussion', p_discussion_id::text, v_body);
  end if;
  return v_id;
end; $$;

revoke all on function public.admin_answer_comment(bigint,text) from public, anon;
revoke all on function public.admin_answer_discussion(uuid,text) from public, anon;
grant execute on function public.admin_answer_comment(bigint,text) to authenticated;
grant execute on function public.admin_answer_discussion(uuid,text) to authenticated;

-- 6) The queue, as one view: everything waiting for a first answer.
create or replace view public.support_queue with (security_invoker = true) as
  select 'comment'::text as kind, c.id::text as id, c.page_id as target,
         c.member_id, c.display_name as author, c.body, c.created_at,
         c.status as moderation, c.support_status
  from public.page_comments c
  where c.parent_id is null and c.is_official = false and c.support_status <> 'closed'
  union all
  select 'discussion', d.id::text, d.title, d.member_id, d.author_name, d.body,
         d.created_at, d.status, d.support_status
  from public.community_discussions d
  where d.support_status <> 'closed'
    and not exists (select 1 from public.community_replies r
                    where r.discussion_id = d.id and r.is_official);
-- the queue is for the agent and the owner, not for the site's members:
revoke all on public.support_queue from anon, authenticated;

-- 7) Moderation still decides publication, but an official answer is published
--    by the function above; the admin panel keeps its approve/reject buttons.

-- ============================================================================
-- Not included on purpose: a bell UI, per-answer approval rules, and any
-- change to the six badge titles or points rules.
-- ============================================================================
