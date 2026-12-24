-- Личный PIN: первое использование имени закрепляет его, дальше нужен тот же PIN.
-- Телефон получает токен и больше PIN не спрашивает. Подбор кода и PIN ограничен.
alter table private.players add column pin_hash text, add column pin_fails int not null default 0, add column locked_until timestamptz;
create table private.sessions (
  token_hash text primary key,
  player_id bigint not null references private.players(id) on delete cascade,
  created_at timestamptz not null default now()
);
create index sessions_player_idx on private.sessions (player_id);
create table private.code_fails (ip text not null, at timestamptz not null default now());
create index code_fails_ip_idx on private.code_fails (ip, at);
alter table private.sessions enable row level security;
alter table private.code_fails enable row level security;

-- не больше 20 неверных кодов с одного адреса за 15 минут
create or replace function private.code_ok(p_code text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare ok boolean; v_ip text;
begin
  v_ip := coalesce(nullif(current_setting('request.headers', true), '')::json ->> 'cf-connecting-ip', 'unknown');
  if (select count(*) from private.code_fails f where f.ip = v_ip and f.at > now() - interval '15 minutes') >= 20 then return false; end if;
  select t.code_hash = extensions.crypt(lower(btrim(left(p_code, 60))), t.code_hash) into ok from private.team t;
  if coalesce(ok, false) then return true; end if;
  delete from private.code_fails f where f.at < now() - interval '1 day';
  insert into private.code_fails (ip) values (v_ip);
  perform pg_sleep(0.7);
  return false;
end $$;

-- список имён; taken = имя уже закреплено за кем-то
create function public.team_list(p_code text) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if not private.code_ok(p_code) then return null; end if;
  return (select coalesce(jsonb_agg(jsonb_build_object('name', p.name, 'taken', p.pin_hash is not null) order by p.name), '[]'::jsonb) from private.players p where p.active);
end $$;

create function public.claim_player(p_code text, p_player text, p_pin text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r private.players; v_token text;
begin
  if not private.code_ok(p_code) then return jsonb_build_object('error', 'code'); end if;
  if p_pin is null or p_pin !~ '^[0-9]{4}$' then return jsonb_build_object('error', 'format'); end if;
  select * into r from private.players p where p.name = p_player and p.active for update;
  if not found then return jsonb_build_object('error', 'player'); end if;
  if r.locked_until > now() then return jsonb_build_object('error', 'locked'); end if;
  if r.pin_hash is null then
    update private.players p set pin_hash = extensions.crypt(p_pin, extensions.gen_salt('bf', 8)), pin_fails = 0 where p.id = r.id;
  elsif r.pin_hash <> extensions.crypt(p_pin, r.pin_hash) then
    update private.players p set pin_fails = case when r.pin_fails >= 4 then 0 else r.pin_fails + 1 end,
      locked_until = case when r.pin_fails >= 4 then now() + interval '10 minutes' end where p.id = r.id;
    return jsonb_build_object('error', 'pin');
  else
    update private.players p set pin_fails = 0, locked_until = null where p.id = r.id;
  end if;
  v_token := encode(extensions.gen_random_bytes(24), 'hex');
  insert into private.sessions (token_hash, player_id) values (encode(extensions.digest(v_token, 'sha256'), 'hex'), r.id);
  return jsonb_build_object('token', v_token);
end $$;

-- голос принимается только от телефона, вошедшего под этим именем
create function public.save_vote(p_code text, p_token text, p_episode int, p_choice text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare pid bigint;
begin
  if not private.code_ok(p_code) then return false; end if;
  if p_choice is null or p_choice not in ('a','b') or p_episode is null or p_episode not between 1 and 500 then return false; end if;
  select s.player_id into pid from private.sessions s join private.players p on p.id = s.player_id and p.active
    where s.token_hash = encode(extensions.digest(coalesce(p_token, ''), 'sha256'), 'hex');
  if pid is null then return false; end if;
  insert into private.choices (player_id, episode, choice) values (pid, p_episode, p_choice)
  on conflict (player_id, episode) do nothing;
  return true;
end $$;

drop function public.save_choice(text, text, int, text);
drop function public.enter_game(text);
revoke all on all functions in schema private from public, anon, authenticated;
revoke all on function public.team_list(text), public.claim_player(text, text, text), public.save_vote(text, text, int, text) from public, authenticated;
grant execute on function public.team_list(text), public.claim_player(text, text, text), public.save_vote(text, text, int, text) to anon;
