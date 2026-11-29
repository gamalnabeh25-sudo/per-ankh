-- Gamal's own account only. Additive. Revert: REVERT_20261129000100_founder_account.sql
-- 1) profile photo limit 500 KB -> 2 MB
update storage.buckets set file_size_limit = 5242880 where id = 'avatars';
-- 2) Founder badge + all six member badges, for this one account (matched by email)
insert into public.member_badges (member_id, badge)
select u.id, b.badge
from auth.users u
cross join (values ('المؤسس'),('وردة اللوتس'),('الجعران الذهبي'),('ريشة ماعت'),('لوحة الكاتب'),('كبير الكتبة'),('حارس بيت الحياة')) as b(badge)
where lower(u.email) = 'gamalnabeh25@gmail.com'
on conflict do nothing;
-- 3) His own photo is auto-approved (this account only; the page code does the same on future uploads)
update public.profiles set avatar_approved = true
where id in (select id from auth.users where lower(email) = 'gamalnabeh25@gmail.com');
