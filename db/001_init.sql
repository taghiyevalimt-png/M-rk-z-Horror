-- Mərkəz Horror: игроки и их выборы.
-- Таблицы лежат в схеме private, браузер их не видит. Доступ только через
-- три функции ниже, и каждая сначала проверяет общий код команды.
create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create table private.team (
  id boolean primary key default true check (id),
  code_hash text not null
);
create table private.players (
  id bigint generated always as identity primary key,
  name text not null unique check (char_length(name) between 1 and 40),
  active boolean not null default true
);
create table private.choices (
  player_id bigint not null references private.players(id) on delete cascade,
  episode smallint not null check (episode between 1 and 500),
  choice text not null check (choice in ('a','b')),
  created_at timestamptz not null default now(),
  primary key (player_id, episode)
);
alter table private.team enable row level security;
alter table private.players enable row level security;
alter table private.choices enable row level security;

create function private.code_ok(p_code text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare ok boolean;
begin
  select t.code_hash = extensions.crypt(lower(btrim(left(p_code, 60))), t.code_hash) into ok from private.team t;
  if coalesce(ok, false) then return true; end if;
  perform pg_sleep(0.7);  -- замедляет подбор кода
  return false;
end $$;

-- вход: список имён или null, если код неверный
create function public.enter_game(p_code text) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if not private.code_ok(p_code) then return null; end if;
  return (select coalesce(jsonb_agg(p.name order by p.name), '[]'::jsonb) from private.players p where p.active);
end $$;

-- засчитывается первый выбор игрока в серии; повторный просмотр его не меняет
create function public.save_choice(p_code text, p_player text, p_episode int, p_choice text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare pid bigint;
begin
  if not private.code_ok(p_code) then return false; end if;
  if p_choice is null or p_choice not in ('a','b') or p_episode is null or p_episode not between 1 and 500 then return false; end if;
  select p.id into pid from private.players p where p.name = p_player and p.active;
  if pid is null then return false; end if;
  insert into private.choices (player_id, episode, choice) values (pid, p_episode, p_choice)
  on conflict (player_id, episode) do nothing;
  return true;
end $$;

-- кто что выбрал: {"a": [имена], "b": [имена]}
create function public.episode_results(p_code text, p_episode int) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if not private.code_ok(p_code) then return null; end if;
  return (select jsonb_build_object(
    'a', coalesce(jsonb_agg(p.name order by c.created_at) filter (where c.choice = 'a'), '[]'::jsonb),
    'b', coalesce(jsonb_agg(p.name order by c.created_at) filter (where c.choice = 'b'), '[]'::jsonb))
    from private.choices c join private.players p on p.id = c.player_id where c.episode = p_episode and p.active);
end $$;

revoke all on all functions in schema private from public, anon, authenticated;
revoke all on function public.enter_game(text), public.save_choice(text, text, int, text), public.episode_results(text, int) from public, authenticated;
grant execute on function public.enter_game(text), public.save_choice(text, text, int, text), public.episode_results(text, int) to anon;
