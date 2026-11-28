-- Built-in gallery avatars become visible to others (additive: only widens the CASE in 5 views; values are strictly validated 'builtin:<tier>-<n>' text, no URL).
-- Revert: REVERT_20261128000300_builtin_avatars.sql (restores the original CASE).

create or replace view public.community_leaderboard as
 SELECT p.member_id,
    pr.display_name,
        CASE WHEN (pr.avatar_approved OR pr.avatar_url ~ '^builtin:(lotus|scarab|maat|palette|chief|guard)-[0-9]{1,2}$'::text) THEN pr.avatar_url ELSE NULL::text END AS avatar_url,
    p.points,
    COALESCE(( SELECT array_agg(b.badge ORDER BY b.awarded_at) AS array_agg
           FROM member_badges b
          WHERE (b.member_id = p.member_id)), '{}'::text[]) AS badges
   FROM (member_points p
     JOIN profiles pr ON ((pr.id = p.member_id)))
  WHERE ((pr.is_public = true) AND (pr.leaderboard_excluded = false))
  ORDER BY p.points DESC
 LIMIT 30;

create or replace view public.community_leaderboard_daily as
 SELECT d.member_id,
    pr.display_name,
        CASE WHEN (pr.avatar_approved OR pr.avatar_url ~ '^builtin:(lotus|scarab|maat|palette|chief|guard)-[0-9]{1,2}$'::text) THEN pr.avatar_url ELSE NULL::text END AS avatar_url,
    (sum(d.points))::integer AS points
   FROM (member_points_daily d
     JOIN profiles pr ON ((pr.id = d.member_id)))
  WHERE ((d.day = ((now() AT TIME ZONE 'Africa/Cairo'::text))::date) AND (pr.is_public = true) AND (pr.leaderboard_excluded = false))
  GROUP BY d.member_id, pr.display_name, pr.avatar_url, pr.avatar_approved
 HAVING (sum(d.points) > 0)
  ORDER BY ((sum(d.points))::integer) DESC
 LIMIT 3;

create or replace view public.community_leaderboard_weekly as
 SELECT d.member_id,
    pr.display_name,
        CASE WHEN (pr.avatar_approved OR pr.avatar_url ~ '^builtin:(lotus|scarab|maat|palette|chief|guard)-[0-9]{1,2}$'::text) THEN pr.avatar_url ELSE NULL::text END AS avatar_url,
    (sum(d.points))::integer AS points
   FROM (member_points_daily d
     JOIN profiles pr ON ((pr.id = d.member_id)))
  WHERE ((d.day > (((now() AT TIME ZONE 'Africa/Cairo'::text))::date - 7)) AND (pr.is_public = true) AND (pr.leaderboard_excluded = false))
  GROUP BY d.member_id, pr.display_name, pr.avatar_url, pr.avatar_approved
 HAVING (sum(d.points) > 0)
  ORDER BY ((sum(d.points))::integer) DESC
 LIMIT 10;

create or replace view public.community_members_public as
 SELECT id,
    display_name,
    bio,
        CASE WHEN (avatar_approved OR avatar_url ~ '^builtin:(lotus|scarab|maat|palette|chief|guard)-[0-9]{1,2}$'::text) THEN avatar_url ELSE NULL::text END AS avatar_url,
    created_at
   FROM profiles
  WHERE (is_public = true);

create or replace view public.community_quiz_leaderboard as
 SELECT d.member_id,
    pr.display_name,
        CASE WHEN (pr.avatar_approved OR pr.avatar_url ~ '^builtin:(lotus|scarab|maat|palette|chief|guard)-[0-9]{1,2}$'::text) THEN pr.avatar_url ELSE NULL::text END AS avatar_url,
    (sum(d.points))::integer AS quiz_points
   FROM (member_points_daily d
     JOIN profiles pr ON ((pr.id = d.member_id)))
  WHERE ((d.category = ANY (ARRAY['quiz_answer'::text, 'quiz_complete'::text])) AND (pr.is_public = true) AND (pr.leaderboard_excluded = false))
  GROUP BY d.member_id, pr.display_name, pr.avatar_url, pr.avatar_approved
  ORDER BY ((sum(d.points))::integer) DESC
 LIMIT 30;
