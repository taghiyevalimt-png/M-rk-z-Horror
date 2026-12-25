-- Адреса (ip) нужны только для ограничений: старше двух суток не храним. Применять один раз после 005.
begin;
create function private.forget_ips() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  delete from private.code_fails f where f.at < now() - interval '2 days';
  delete from private.pin_fails f where f.at < now() - interval '2 days';
  delete from private.signups s where s.at < now() - interval '2 days';
  return null;
end $$;
-- срабатывает при каждом входе и регистрации
create trigger sessions_forget_ips after insert on private.sessions for each statement execute function private.forget_ips();
create index if not exists code_fails_at_idx on private.code_fails (at);
revoke all on all functions in schema private from public, anon, authenticated;
commit;
