-- Исправления после проверки 25.12.2026. Файлы 001–004 применять по порядку и один раз.
begin;

-- одно имя = одна запись: İ/I/ı/i, регистр, пробелы, точки, дефисы не различаются
create function private.fold(p_name text) returns text language sql immutable set search_path = '' as $$
  select regexp_replace(lower(translate(p_name, 'İIı', 'iii')), '[ .''-]', '', 'g')
$$;
drop index private.players_name_lower_idx;
create unique index players_name_fold_idx on private.players (private.fold(name));

-- ошибки PIN считаются отдельно для каждого имени и адреса: чужой не может запереть имя навсегда
create table private.pin_fails (player_id bigint not null references private.players(id) on delete cascade, ip text not null, at timestamptz not null default now());
create index pin_fails_idx on private.pin_fails (player_id, at);
create table private.signups (ip text not null, at timestamptz not null default now());
create index signups_idx on private.signups (ip, at);
alter table private.pin_fails enable row level security;
alter table private.signups enable row level security;
alter table private.players drop column pin_fails, drop column locked_until;

create function private.client_ip() returns text language sql stable set search_path = '' as $$
  select coalesce(nullif(current_setting('request.headers', true), '')::json ->> 'cf-connecting-ip', 'unknown')
$$;

-- неверный код -> false; слишком много попыток -> ошибка 429, а не «код неверный»
create or replace function private.code_ok(p_code text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare ok boolean; v_ip text := private.client_ip();
begin
  if current_setting('transaction_read_only') = 'on' then raise sqlstate 'PT405' using message = 'POST only'; end if;
  if (select count(*) from private.code_fails f where f.ip = v_ip and f.at > now() - interval '15 minutes') >= 40 then
    raise sqlstate 'PT429' using message = 'too many wrong codes'; end if;
  select t.code_hash = extensions.crypt(lower(btrim(left(p_code, 60))), t.code_hash) into ok from private.team t;
  if coalesce(ok, false) then return true; end if;
  delete from private.code_fails f where f.at < now() - interval '1 day';
  insert into private.code_fails (ip) values (v_ip);
  return false;
end $$;

create function private.new_session(p_player bigint) returns text
language plpgsql security definer set search_path = '' as $$
declare v_token text := encode(extensions.gen_random_bytes(24), 'hex');
begin
  insert into private.sessions (token_hash, player_id) values (encode(extensions.digest(v_token, 'sha256'), 'hex'), p_player);
  delete from private.sessions s where s.player_id = p_player and s.token_hash not in
    (select x.token_hash from private.sessions x where x.player_id = p_player order by x.created_at desc limit 10);
  return v_token;
end $$;

create or replace function public.claim_player(p_code text, p_player text, p_pin text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare r private.players; v_ip text := private.client_ip();
begin
  if not private.code_ok(p_code) then return jsonb_build_object('error', 'code'); end if;
  if p_pin is null or p_pin !~ '^[0-9]{4}$' then return jsonb_build_object('error', 'format'); end if;
  select * into r from private.players p where p.name = p_player and p.active for update;
  if not found then return jsonb_build_object('error', 'player'); end if;
  if r.pin_hash is null then
    update private.players p set pin_hash = extensions.crypt(p_pin, extensions.gen_salt('bf', 8)) where p.id = r.id;
  else
    if (select count(*) filter (where f.ip = v_ip) >= 5 or count(*) >= 40 from private.pin_fails f
        where f.player_id = r.id and f.at > now() - interval '10 minutes') then return jsonb_build_object('error', 'locked'); end if;
    if r.pin_hash <> extensions.crypt(p_pin, r.pin_hash) then
      delete from private.pin_fails f where f.at < now() - interval '1 day';
      insert into private.pin_fails (player_id, ip) values (r.id, v_ip);
      return jsonb_build_object('error', 'pin');
    end if;
    delete from private.pin_fails f where f.player_id = r.id and f.ip = v_ip;
  end if;
  return jsonb_build_object('token', private.new_session(r.id));
end $$;

create or replace function public.register_player(p_code text, p_name text, p_pin text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_name text; pid bigint; v_ip text := private.client_ip();
begin
  if not private.code_ok(p_code) then return jsonb_build_object('error', 'code'); end if;
  v_name := btrim(regexp_replace(normalize(left(coalesce(p_name, ''), 100), nfc), '\s+', ' ', 'g'));
  if char_length(v_name) not between 2 and 16 or v_name !~ '^[A-Za-zÇçƏəĞğIıİiÖöŞşÜüА-Яа-яЁё][A-Za-zÇçƏəĞğIıİiÖöŞşÜüА-Яа-яЁё0-9 .''-]*$'
    or (v_name ~ '[А-Яа-яЁё]' and v_name ~ '[A-Za-zÇçƏəĞğIıİiÖöŞşÜü]')
    or private.fold(v_name) = 'qonaq' then return jsonb_build_object('error', 'name'); end if;
  if p_pin is null or p_pin !~ '^[0-9]{4}$' then return jsonb_build_object('error', 'format'); end if;
  perform pg_advisory_xact_lock(4711);
  if exists (select 1 from private.players p where private.fold(p.name) = private.fold(v_name)) then return jsonb_build_object('error', 'exists'); end if;
  if (select count(*) from private.players p where p.active) >= 150
    or (select count(*) from private.signups s where s.ip = v_ip and s.at > now() - interval '1 day') >= 40 then return jsonb_build_object('error', 'full'); end if;
  insert into private.signups (ip) values (v_ip);
  insert into private.players (name, pin_hash) values (v_name, extensions.crypt(p_pin, extensions.gen_salt('bf', 8))) returning id into pid;
  return jsonb_build_object('token', private.new_session(pid), 'name', v_name);
end $$;

-- голос подтверждает токен телефона; false только если токен больше не действует
create or replace function public.save_vote(p_code text, p_token text, p_episode int, p_choice text) returns boolean
language plpgsql security definer set search_path = '' as $$
declare pid bigint;
begin
  if p_choice is null or p_choice not in ('a','b') or p_episode is null or p_episode not between 1 and 500 then
    raise exception 'bad vote' using errcode = '22023'; end if;
  select s.player_id into pid from private.sessions s join private.players p on p.id = s.player_id and p.active
    where s.token_hash = encode(extensions.digest(coalesce(p_token, ''), 'sha256'), 'hex');
  if pid is null then return false; end if;
  insert into private.choices (player_id, episode, choice) values (pid, p_episode, p_choice)
  on conflict (player_id, episode) do nothing;
  return true;
end $$;

-- свои выборы во всех сериях: нужны на новом телефоне и для продолжения сюжета. null = токен не действует
create function public.my_votes(p_token text) returns jsonb
language sql stable security definer set search_path = '' as $$
  select (select coalesce(jsonb_object_agg(c.episode, c.choice), '{}'::jsonb) from private.choices c where c.player_id = p.id)
  from private.sessions s join private.players p on p.id = s.player_id and p.active
  where s.token_hash = encode(extensions.digest(coalesce(p_token, ''), 'sha256'), 'hex')
$$;

-- сброс PIN или отключение игрока выводит старые телефоны
create function private.drop_sessions() returns trigger language plpgsql security definer set search_path = '' as $$
begin delete from private.sessions s where s.player_id = new.id; return new; end $$;
create trigger players_revoke after update of pin_hash, active on private.players for each row
  when ((old.pin_hash is not null and new.pin_hash is distinct from old.pin_hash) or (old.active and not new.active))
  execute function private.drop_sessions();

revoke all on all functions in schema private from public, anon, authenticated;
revoke all on function public.my_votes(text) from public, authenticated;
grant execute on function public.my_votes(text) to anon;
commit;
