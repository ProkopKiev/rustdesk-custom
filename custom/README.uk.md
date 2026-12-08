# Кастомний клієнт RustDesk для `rust.prokop.pp.ua`

Це форк RustDesk **1.4.9**, у якому сервер, публічний ключ і поведінка
оновлень зашиті в код. Клієнт не використовує стокові `rs-ny.rustdesk.com`,
`api.rustdesk.com` чи `admin.rustdesk.com` для автоматичних звернень.

## Що зашито

| Параметр | Значення |
|---|---|
| ID / rendezvous server | `rust.prokop.pp.ua` (порт `21116` додається автоматично) |
| Relay server | не заданий — `hbbs` видає `hbbr` автоматично |
| Публічний ключ | `4cAMV9ADZnJIwxJ2PdU4J7mvXxc+SP+fTfrfQERgzKA=` |
| API server | вимкнено (у вас OSS-сервер без `21114`) |
| Перевірка оновлень | вимкнена |
| Зміна сервера в клієнті | заблокована (пункт «ID/Relay Server» приховано, значення не записуються в конфіг) |

Значення лежать у `custom/custom.json`. Приватний ключ сервера сюди **не**
кладеться — тільки публічний (`id_ed25519.pub`).

## Що змінено в коді

- `libs/hbb_common/src/config.rs`
  - `RENDEZVOUS_SERVERS` → ваш сервер;
  - `RS_PUB_KEY` → ваш публічний ключ;
  - `get_rendezvous_server()` / `get_rendezvous_servers()` повертають тільки
    зашитий сервер — ні `RustDesk2.toml`, ні імʼя exe, ні опції не впливають;
  - `LOCKED_OPTIONS` + `locked_option()`: `custom-rendezvous-server`, `key`,
    `relay-server`, `api-server` не можна перезаписати;
  - `get_options()` накладає ці значення після всіх інших джерел;
  - `get_option()` повертає locked-значення навіть якщо у файлі лишилось
    старе;
  - `purify_options()` / `is_option_can_save()` відхиляють запис locked-ключів
    (налаштування, deep link `rustdesk://config`, командний рядок).
- `src/common.rs`
  - `check_software_update()` і `do_check_software_update()` більше не ходять
    на `api.rustdesk.com`;
  - `get_api_server_()` більше не падає на `admin.rustdesk.com`; для OSS
    повертає порожній URL;
  - `get_builtin_option("hide-server-settings")` завжди `Y` — сторінка
    «ID/Relay Server» не показується на десктопі й на мобільних.

`libs/hbb_common` у цьому репозиторії вендорено (це вже не git-submodule),
тому патч лежить у репозиторії, а не в окремому коміті сабмодуля.

### Блокування сервера

`lock_to_server: true` у `custom/custom.json` вмикає жорстке блокування:

- пункт **Settings → Network → ID/Relay Server** не показується (десктоп і
  мобільні);
- `get_option()` для `custom-rendezvous-server`, `key`, `relay-server`,
  `api-server` завжди повертає зашите значення, навіть якщо в
  `RustDesk2.toml` лишилось старе;
- `set_option()` / deep link `rustdesk://config` / командний рядок не можуть
  записати ці ключі — значення відкидаються ще до збереження;
- `get_rendezvous_server()` більше не читає `EXE_RENDEZVOUS_SERVER`, тож
  перейменування exe на чужий ліцензійний рядок не перемикає сервер.

Патч **незворотний**: `apply.py` не вміє відкочувати зміни. Щоб знову
дозволити зміну сервера, треба прибрати відповідні правки в коді (revert
коміту) і поставити `lock_to_server: false`.

## Чому стоковий клієнт усе одно ходив на сервери RustDesk

Навіть якщо в Settings → Network вказано власний ID-сервер, у 1.4.9 є три
місця, які звертаються до інфраструктури RustDesk:

1. **Перевірка оновлень.** `check_software_update()` →
   `do_check_software_update()` робить `POST https://api.rustdesk.com/version/latest`
   (`libs/hbb_common/src/lib.rs`, `version_check_request`). Виконується у фоні,
   якщо ввімкнено `enable-check-update` (типово — раз на добу).
2. **API-сервер.** `get_api_server_()` у `src/common.rs` повертає
   `https://admin.rustdesk.com`, коли `api-server` не заданий. Звідси —
   фонові heartbeat-и та запити на `:21114`, якого на OSS-сервері немає.
3. **Rendezvous.** `RENDEZVOUS_SERVERS` містить `rs-ny.rustdesk.com`. Він
   використовується, коли `custom-rendezvous-server` порожній: одразу після
   встановлення, після скидання налаштувань, або для явного `ID@public`.

Окремо WebRTC може звертатися до публічних STUN (`stun.cloudflare.com`,
`stun.nextcloud.com`) — це не сервери RustDesk, і відбувається лише під час
WebRTC-сесії.

## Перевірка патча

```bash
python3 custom/apply.py --check
```

Очікуваний вивід:

```
custom patch verified:
  ID server : rust.prokop.pp.ua
  API server: <disabled>
  update    : disabled
  locked    : no
```

## Збірка

### Варіант 1 — GitHub Actions (рекомендовано)

1. Створіть порожній репозиторій на GitHub і запуште цей код.
2. Відкрийте **Actions → Build custom RustDesk client → Run workflow**.
3. Після завершення заберіть файли або з **Artifacts** запуску, або з
   розділу **Releases** (workflow оновлює prerelease з тегом `custom`).

Workflow викликає штатний upstream-пайплайн `flutter-build.yml`, тому
збираються Windows, macOS, Linux (а також Android). Артефакти будуть
**непідписані**, поки ви не додасте свої signing secrets. Для підпису
додайте в репозиторій ті самі secrets, які використовує upstream
(`MACOS_P12_BASE64`, `MACOS_P12_PASSWORD`, `APPLE_ID`, ...).

### Варіант 2 — локально

macOS:

```bash
./custom/build-macos.sh
```

Linux:

```bash
./custom/build-linux.sh
```

Windows (Developer PowerShell):

```powershell
.\custom\build-windows.ps1
```

Скрипти перевіряють наявність Flutter, Rust, `vcpkg`, `flutter_rust_bridge_codegen`
і підказують, чого не вистачає. Повні інструкції:
<https://rustdesk.com/docs/en/dev/build/>.

Сам патч перевірено на 1.4.9: `cargo check -p hbb_common` і
`cargo check --lib` проходять без помилок (macOS, Rust 1.81).

## Підпис і брендинг

- **Підпис.** Windows: `signtool` + EV/OV сертифікат. macOS: Developer ID +
  notarization. Без підпису Windows SmartScreen і macOS Gatekeeper будуть
  попереджати.
- **Брендинг.** Зараз назва залишається `RustDesk`, щоб не змінювати шляхи
  конфігів, назви служб і piping. Якщо потрібен власний бренд, змініть
  `APP_NAME` / `ORG` у `libs/hbb_common/src/config.rs`, іконки та
  bundle/installer metadata. Це вже окремий етап: після зміни `APP_NAME`
  клієнт використовує інший каталог конфігурації і не конфліктує зі
  стоковим RustDesk.

## Оновлення клієнта

Автооновлення з upstream вимкнено. Щоб випустити нову версію:

1. Візьміть новий тег RustDesk (наприклад, `1.4.10`).
2. У свіжому клоні застосуйте `custom/apply.py` (скрипт прив'язаний до
   конкретних рядків коду; якщо upstream їх змінив, він зупиниться з
   помилкою — це нормально, треба оновити anchor).
3. Зберіть і підпишіть нові артефакти.

Не вмикайте upstream-оновлення: воно може замінити ваш кастомний білд
стоковим RustDesk.

## Що ще може ходити назовні

- **STUN** для WebRTC: `stun.cloudflare.com`, `stun.nextcloud.com` тощо
  (`libs/hbb_common/src/webrtc.rs`). Це не сервери RustDesk, але якщо потрібен
  повністю закритий периметр — задайте власний `ice-servers` або вимкніть
  WebRTC.
- **GitHub** — тільки якщо ви вручну захочете завантажити оновлення; у цьому
  білді перевірка оновлень вимкнена.

## Перевірка на клієнті

Після встановлення:

```bash
sudo lsof -i -n -P | grep -i rustdesk
sudo tcpdump -n -i any 'host rs-ny.rustdesk.com or host api.rustdesk.com or host admin.rustdesk.com'
```

Очікувано: жодних звернень до цих хостів; має бути
`rust.prokop.pp.ua:21116` (і relay `:21117`, який видасть `hbbs`).

На сервері перевірте, що клієнт зареєструвався:

```bash
docker logs -f hbbs
# або journalctl -u hbbs -f, залежно від способу встановлення
```

## Ліцензія

RustDesk розповсюджується під AGPLv3. Якщо ви передаєте цей клієнт іншим
особам, потрібно надати їм доступ до відповідного вихідного коду (цей
репозиторій) і зберегти повідомлення про ліцензію.
