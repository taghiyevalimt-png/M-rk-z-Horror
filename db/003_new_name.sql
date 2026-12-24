-- Новое имя с личным PIN прямо из игры. Имена не повторяются (без учёта регистра), всего не больше 60.
create unique index players_name_lower_idx on private.players (lower(name));

create function public.register_player(p_code text, p_name text, p_pin text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare v_name text; pid bigint; v_token text;
begin
  if not private.code_ok(p_code) then return jsonb_build_object('error', 'code'); end if;
  v_name := btrim(regexp_replace(normalize(left(coalesce(p_name, ''), 100), nfc), '\s+', ' ', 'g'));
  if char_length(v_name) not between 2 and 16 or v_name !~ '^[A-Za-zÇçƏəĞğIıİiÖöŞşÜüА-Яа-яЁё][A-Za-zÇçƏəĞğIıİiÖöŞşÜüА-Яа-яЁё0-9 .''-]*$'
    or lower(v_name) = 'qonaq' then return jsonb_build_object('error', 'name'); end if;
  if p_pin is null or p_pin !~ '^[0-9]{4}$' then return jsonb_build_object('error', 'format'); end if;
  perform pg_advisory_xact_lock(4711);
  if exists (select 1 from private.players p where lower(p.name) = lower(v_name)) then return jsonb_build_object('error', 'exists'); end if;
  if (select count(*) from private.players) >= 60 then return jsonb_build_object('error', 'full'); end if;
  insert into private.players (name, pin_hash) values (v_name, extensions.crypt(p_pin, extensions.gen_salt('bf', 8))) returning id into pid;
  v_token := encode(extensions.gen_random_bytes(24), 'hex');
  insert into private.sessions (token_hash, player_id) values (encode(extensions.digest(v_token, 'sha256'), 'hex'), pid);
  return jsonb_build_object('token', v_token, 'name', v_name);
end $$;
revoke all on function public.register_player(text, text, text) from public, authenticated;
grant execute on function public.register_player(text, text, text) to anon;
