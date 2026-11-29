-- The community migration revoked all access to member_badges, so the browser could not read badges (account cover, member pages).
-- Read-only for everyone. Matches the existing RLS policy member_badges_read. No writes. Revert: REVERT_20261129000200_member_badges_read.sql
grant select on public.member_badges to anon, authenticated;
