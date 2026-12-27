-- 27.12.2026: серии 1–5 удалены, история начинается заново с первой. Прошлые голоса уходят в архив, чтобы в новой первой серии можно было голосовать снова.
create table if not exists private.choices_archive (player_id bigint not null, episode smallint not null, choice text not null, season smallint not null, archived_at timestamptz not null default now());
alter table private.choices_archive enable row level security;
revoke all on private.choices_archive from public, anon, authenticated;
insert into private.choices_archive (player_id, episode, choice, season) select player_id, episode, choice, 0 from private.choices;
delete from private.choices;
