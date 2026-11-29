update storage.buckets set file_size_limit = 512000 where id = 'avatars';
delete from public.member_badges where badge = 'المؤسس'
  and member_id in (select id from auth.users where lower(email) = 'gamalnabeh25@gmail.com');
update public.profiles set avatar_approved = false
where id in (select id from auth.users where lower(email) = 'gamalnabeh25@gmail.com');
