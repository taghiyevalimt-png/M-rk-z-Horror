-- Ограничения: один IPv6-абонент = одна сеть /64; сброс PIN снимает и блокировку. Применять один раз после 004.
begin;
create or replace function private.client_ip() returns text language plpgsql stable set search_path = '' as $$
declare v text := coalesce(nullif(current_setting('request.headers', true), '')::json ->> 'cf-connecting-ip', 'unknown');
begin
  if v like '%:%' and v not like '%.%' then return network(set_masklen(v::inet, 64))::text; end if;
  return v;
exception when others then return left(v, 60);
end $$;
create or replace function private.drop_sessions() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  delete from private.sessions s where s.player_id = new.id;
  delete from private.pin_fails f where f.player_id = new.id;
  return new;
end $$;
revoke all on all functions in schema private from public, anon, authenticated;
commit;
