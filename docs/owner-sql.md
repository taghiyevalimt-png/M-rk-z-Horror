# База игры: готовые запросы для владельца

Где выполнять: Supabase → проект **merkez-horror** (не Марказ) → SQL Editor. Копируйте один блок целиком, меняйте только слова в кавычках.
Каждый блок показывает, что изменилось. **Пустой результат = имя не найдено, ничего не произошло.**
Настоящие имена, PIN и код команды в этот файл не вписывать: репозиторий открытый. Сохранённый запрос с кодом или PIN в SQL Editor потом удалите.

## Посмотреть, кто есть и кто голосовал
```sql
select p.name, p.active, p.pin_hash is not null as pin_est, count(distinct s.token_hash) as telefony,
       (select string_agg(c.episode || c.choice, ' ' order by c.episode) from private.choices c where c.player_id = p.id) as golosa
from private.players p left join private.sessions s on s.player_id = p.id
group by p.id order by p.name;
```

## Добавить имена
PIN каждый создаст сам при первом входе. Уже существующее имя пропускается. Длина до 16 знаков.
```sql
insert into private.players (name) values ('Ad Bir'), ('Ad İki')
on conflict do nothing returning name;
```

## Забыли PIN
Вариант 1, надёжный: выдать временный PIN и сказать его лично. Голоса сохраняются, старые телефоны выходят, блокировка снимается.
```sql
update private.players set pin_hash = extensions.crypt('4821', extensions.gen_salt('bf', 8))
where name = 'Ad Bir' returning name;
```
Вариант 2: человек создаст новый PIN сам. Пока он этого не сделал, имя может занять любой, кто знает код команды.
```sql
update private.players set pin_hash = null where name = 'Ad Bir' returning name;
```

## Снять блокировку «10 минут», не меняя PIN
```sql
delete from private.pin_fails where player_id = (select id from private.players where name = 'Ad Bir') returning player_id;
```

## Телефон потерян (PIN прежний)
Выходят все телефоны этого человека, на своём он введёт PIN один раз. Если PIN мог узнать чужой, выдайте новый (см. выше).
```sql
delete from private.sessions where player_id = (select id from private.players where name = 'Ad Bir') returning player_id;
```

## Переименовать
Голоса и PIN остаются. На телефоне человек один раз выберет новое имя и введёт прежний PIN.
```sql
update private.players set name = 'Ad Yeni' where name = 'Ad Bir' returning name;
```
Если старое имя достанется другому человеку (пришла вторая Aysel), **сразу после** переименования выполните блок «Телефон потерян» с новым именем. Иначе старый телефон откроет чужое имя без PIN. Неотправленный голос с этого телефона при этом пропадёт.

## Сотрудник ушёл
Имя пропадает из списка и из итогов, телефон выходит, голоса хранятся.
```sql
update private.players set active = false where name = 'Ad Bir' returning name;
```
Код команды он знает и может добавить новое имя, поэтому смените код. Вернулся: тот же запрос с `active = true`, PIN и голоса прежние.
Нужно отдать имя новому сотруднику: сначала переименуйте ушедшего, например в `Ad Bir köhnə`.

Удалить человека вместе с голосами навсегда (отменить нельзя):
```sql
delete from private.players where name = 'Ad Bir' and not active returning name;
```

## Обнулить голоса
Одна серия. Телефоны узнают об этом сами, проголосовать можно снова. Отменить нельзя, сначала сделайте копию.
```sql
with d as (delete from private.choices where episode = 1 returning 1) select count(*) as udaleno from d;
```
Один человек в одной серии:
```sql
delete from private.choices where episode = 1 and player_id = (select id from private.players where name = 'Ad Bir') returning episode, choice;
```

## Сменить код команды
Только латинские буквы без ə, ı, ö, ü, ç, ş, ğ, цифры и дефис. Большие и маленькие не различаются. Запрос сам откажет, если буква не подходит.
```sql
update private.team set code_hash = extensions.crypt(lower(v.kod), extensions.gen_salt('bf', 8))
from (values ('yeni-kod-buraya')) as v(kod) where v.kod ~ '^[A-Za-z0-9-]{6,60}$' returning 'код сменён' as itog;
```
Каждый телефон один раз спросит новый код. PIN заново не нужен, неотправленные голоса не теряются.
После смены обновите `.private-words` на компьютере разработчика.

## Снять «слишком много попыток» для всего офиса
```sql
with d as (delete from private.code_fails returning 1) select count(*) as udaleno from d;
```

## Резервная копия
Раз в месяц и перед каждым удалением. Скопируйте ответ (одна ячейка) в личный файл, не в репозиторий: PIN из 4 цифр по нему можно подобрать.
```sql
select jsonb_build_object(
  'team', (select code_hash from private.team),
  'players', (select coalesce(jsonb_agg(to_jsonb(p) order by p.id), '[]') from private.players p),
  'choices', (select coalesce(jsonb_agg(to_jsonb(c)), '[]') from private.choices c)) as kopiya;
```

## Восстановить из копии
Возвращает недостающих людей и голоса, существующие записи не трогает. Для нового пустого проекта сначала выполнить `db/001…` по порядку. Адрес проекта будет другим: его и ключ нужно поменять в `index.html`.
```sql
with src as (select 'ВСТАВИТЬ_КОПИЮ'::jsonb as j),
t as (insert into private.team (code_hash) select j ->> 'team' from src on conflict (id) do nothing returning 1),
p as (insert into private.players (name, active, pin_hash)
  select x.name, x.active, x.pin_hash from src, jsonb_to_recordset(j -> 'players') as x(name text, active boolean, pin_hash text)
  on conflict do nothing returning id, name),
ids as (select id, name from p union select id, name from private.players),
c as (insert into private.choices (player_id, episode, choice, created_at)
  select ids.id, y.episode, y.choice, y.created_at from src, jsonb_to_recordset(j -> 'choices') as y(player_id bigint, episode smallint, choice text, created_at timestamptz)
  join lateral (select x.name from jsonb_to_recordset(j -> 'players') as x(id bigint, name text) where x.id = y.player_id) o on true
  join ids on ids.name = o.name on conflict do nothing returning 1)
select (select count(*) from p) as lyudi, (select count(*) from c) as golosa;
```
Если в копии есть апостроф в имени, замените в ней каждый `'` на `''`. Телефоны спросят PIN один раз.

## Проект Supabase уснул
Бесплатный проект засыпает, если за 7 дней к базе почти не обращались; перед этим приходит письмо владельцу. Вернуть: Dashboard → проект → **Resume project** (срок 1 год). Данные не пропадают. Пока база спит, вошедшие игроки могут играть, голоса ждут в телефонах и уйдут сами. Новые люди войти не смогут.

## Смена публичного ключа
Ключ `sb_publishable_…` в `index.html` открытый, это не утечка. Порядок замены: создать новый ключ в Settings → API Keys → поменять `KEY` в `index.html` → выложить через `publish.sh` → старый удалить не раньше чем через неделю. APK менять не нужно. Ключ `sb_secret_…` в игру и в репозиторий не вставлять никогда.
