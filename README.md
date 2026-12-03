<div align="center">

<img src="assets/icon.png" width="96" alt="RRK Browser">

# RRK Browser

**Rarity antidetect.** Антидетект-браузер для мультиаккаунтинга на движке Camoufox.

У каждого профиля свой отпечаток, свои cookies и свой прокси.
Внутри есть сценарии без кода, синхронизатор, Telegram-бот и синхронизация между ПК.

[![Release](https://img.shields.io/github/v/release/LarvaExpiate1/Anty-Detect-Browser?label=%D0%B2%D0%B5%D1%80%D1%81%D0%B8%D1%8F&color=8b5cf6)](https://github.com/LarvaExpiate1/Anty-Detect-Browser/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/LarvaExpiate1/Anty-Detect-Browser/total?label=%D1%81%D0%BA%D0%B0%D1%87%D0%B8%D0%B2%D0%B0%D0%BD%D0%B8%D0%B9&color=ec4899)](https://github.com/LarvaExpiate1/Anty-Detect-Browser/releases)
[![Build](https://img.shields.io/github/actions/workflow/status/LarvaExpiate1/Anty-Detect-Browser/build.yml?branch=main&label=%D1%81%D0%B1%D0%BE%D1%80%D0%BA%D0%B0)](https://github.com/LarvaExpiate1/Anty-Detect-Browser/actions)
![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078d4)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776ab)
[![License: MIT](https://img.shields.io/badge/license-MIT-22c55e)](LICENSE)

[**⬇ Скачать установщик**](https://github.com/LarvaExpiate1/Anty-Detect-Browser/releases/latest) ·
[Возможности](#-возможности) · [Установка](#-установка) · [Автоматизация](#-автоматизация) · [FAQ](#-faq) · [История изменений](CHANGELOG.md)

<br>

<img src="docs/screenshots/profiles.png" alt="Список профилей" width="100%">

</div>

## Почему RRK Browser

| | |
|---|---|
| 🧬 **Подмена на уровне движка** | [Camoufox](https://github.com/daijro/camoufox) — это сборка Firefox, где отпечаток подменяется в C++, а не JS-инъекциями. Сайту нечего «поймать» в коде страницы. |
| 🔒 **Всё локально** | Ни облака, ни аккаунта, ни подписки. Профили лежат у вас на диске, секреты зашифрованы (DPAPI или мастер-пароль AES-256-GCM). |
| ⚡ **Удобно, как в платных** | Папки, статусы, теги, массовые действия, импорт аккаунтов списком, сценарии, синхронизатор, бот в Telegram. |
| 🧪 **Проверено тестами** | Автотесты прогоняются в CI перед каждой сборкой установщика. |

## ✨ Возможности

### Профили и отпечатки

- Отпечаток создаётся один раз и не меняется между запусками. В него входят:
  - User-Agent и платформа;
  - экран и видеокарта (WebGL);
  - ядра CPU;
  - шрифты, голоса и медиаустройства.
- ОС отпечатка: Windows, macOS или Linux.
- Тонкая настройка как в Dolphin:
  - WebRTC, Canvas (шум или реальный);
  - WebGL и выбор видеокарты, WebGPU;
  - часовой пояс, язык и геолокация по IP;
  - разрешение экрана, защита портов, about:config.
- У каждого профиля есть постоянный **номер `#N`**. Он виден в списке, по нему работают поиск и команды бота.
- Организация профилей:
  - папки, цветные статусы («Новый», «Прогрет», «В работе», «Бан» и свои), теги, цветные метки, закрепление;
  - корзина на 7 дней и журнал событий профиля.
- Данные аккаунта: логин, пароль и ключ 2FA. Код 2FA считается прямо в приложении.
- **Свои поля:** «Баланс», «ID кабинета», «Дата регистрации» и любые другие.
  - Типы: текст, число, дата или ссылка.
  - Видны колонками в таблице, по ним работают сортировка и поиск.
  - Меняются массово, подставляются в сценарии как `{field:Баланс}`.
- **Шаблоны профилей:** сохраните настройки удачного профиля (ОС, параметры отпечатка, папку, теги, статус) и создавайте новые в один клик.
  Шаблоны работают и при массовом создании, и при импорте, и через API.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/fingerprint.png" alt="Отпечаток"><br><sub>Отпечаток профиля и выбор ОС</sub></td>
<td width="50%"><img src="docs/screenshots/fingerprint-settings.png" alt="Параметры"><br><sub>Параметры: WebRTC, Canvas, WebGL, часовой пояс, экран…</sub></td>
</tr>
</table>

### Переезд из Dolphin, AdsPower, GoLogin

Импорт → «Из таблицы / антидетекта». Подходит экспорт из Dolphin Anty, AdsPower, GoLogin, Octo, Multilogin или любая таблица в CSV, Excel (.xlsx) или JSON.
- Колонки сопоставляются сами: название, прокси (строкой или по частям), логин, пароль, 2FA, cookies, папка, статус, теги, заметка, ОС.
- Сопоставление видно заранее, его можно поправить. Незнакомые колонки можно сохранить в свои поля.
- Плохие строки пропускаются с понятной причиной.

<img src="docs/screenshots/import.png" alt="Импорт из другого антидетекта" width="100%">

### Проверка отпечатка

Одна кнопка — и профиль сам проверяет, что о нём видят сайты:

- IP и тип IP;
- утечки WebRTC;
- совпадение часового пояса и языка со страной прокси;
- соответствие User-Agent, платформы, шрифтов и видеокарты ОС профиля;
- `webdriver` и экран.

Результат — оценка из 100 и подсказки, что исправить.

<img src="docs/screenshots/fingerprint-check.png" alt="Проверка отпечатка" width="100%">

### Прокси

- Поддерживаются HTTP, SOCKS5 и SOCKS4 с авторизацией. SOCKS5 с паролем работает через встроенный мост, DNS резолвится на стороне прокси.
- Часовой пояс, язык, геолокация и WebRTC-IP подстраиваются под IP прокси.
- Проверка показывает пинг, внешний IP, страну, провайдера и тип IP (мобильный, резидентный или серверный), а также есть ли IP в базах прокси/VPN.
- **Окно редактирования**: вставьте строку `ip:port:login:pass` в любом формате — IP, порт, логин и пароль разложатся по полям сами, останется выбрать протокол.
- Мёртвый прокси автоматически заменяется рабочим, IP мобильных прокси можно сменить по ссылке.
- Источники прокси: список подтягивается по ссылке из кабинета провайдера и обновляется сам.
- У профиля видны история IP и трафик. Если IP недавно был у другого профиля, появится предупреждение.

<table>
<tr>
<td width="55%"><img src="docs/screenshots/proxies.png" alt="Прокси"><br><sub>Список прокси: статус, страна, тип IP и провайдер</sub></td>
<td width="45%"><img src="docs/screenshots/proxy-editor.png" alt="Редактор прокси"><br><sub>Вставили строку — поля заполнились сами</sub></td>
</tr>
</table>

### Автоматизация

- 🔁 **Синхронизатор.** Действия в ведущем профиле повторяются в ведомых:
  - клики, ввод текста (со спинтаксом `{Привет|Здравствуйте}`), прокрутка, вкладки и переходы;
  - случайная задержка у ведомых;
  - окна могут быть разного размера.
- 🧩 **Сценарии без кода.** Доступные шаги:
  - «перейти», «кликнуть», «ввести», «подождать»;
  - «если есть элемент… иначе», «повторить N раз»;
  - скриншот, JS.

  В тексте работают `{login}`, `{password}`, `{totp}`, `{field:Имя поля}`. Действия можно **записать макросом**, просто работая в окне профиля.
- 🧍 **Режим «Как человек»** в сценариях:
  - мышь идёт по кривой с разной скоростью и иногда промахивается;
  - текст печатается в живом ритме с редкими опечатками, которые тут же исправляются;
  - прокрутка идёт колесом, между действиями есть паузы.
- 🔥 **Прогрев cookies.** Профиль обходит популярные сайты, скроллит и двигает мышью.
- ⏰ **Расписание.** Например: «каждый будний день в 10:00 прогреть папку X».
- 🚦 **Очередь запуска.** Не больше N профилей одновременно, остальные ждут своей очереди.
- 🐍 **Python-скрипты** на Playwright и **локальный REST API** (см. [Автоматизация](#-автоматизация)).

<table>
<tr>
<td width="50%"><img src="docs/screenshots/sync.png" alt="Синхронизатор"><br><sub>Синхронизатор действий</sub></td>
<td width="50%"><img src="docs/screenshots/scenarios.png" alt="Сценарии"><br><sub>Конструктор сценариев: вход в аккаунт с 2FA без кода</sub></td>
</tr>
</table>

### Удобство и безопасность

- 🤖 **Telegram-бот.** Работает без белого IP и привязывается к одному вашему чату.
  - Уведомления о сбоях, мёртвых прокси и задачах.
  - Команды: `/list`, `/run 12`, `/stop 12`, `/stopall`, `/shot 12` (скриншот окна), `/ip 12`, `/scn`.
- 🔄 **Синхронизация между ПК.** Через общую папку (Dropbox, Яндекс Диск, сетевой диск) или WebDAV.
  - Профиль переносится целиком, вместе со входом на сайты.
  - Хранилище зашифровано отдельным ключом.
- 🔐 **Пароль на приложение и мастер-шифрование.**
  - Логины, пароли, 2FA, прокси и токены шифруются AES-256-GCM.
  - Пока пароль не введён, расшифровать их нельзя.
- 📥 **Импорт аккаунтов списком** (`login:password:totp:proxy`, формат настраивается) и **массовое создание** до 500 профилей.
- 🍪 Cookies:
  - импорт и экспорт (JSON EditThisCookie / Cookie-Editor / Dolphin, Netscape `cookies.txt`);
  - экспорт профиля одним файлом.
- 💾 Автобэкап раз в сутки, обновления в один клик, светлая и тёмная тема, интерфейс на русском и английском.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/account.png" alt="Аккаунт"><br><sub>Данные аккаунта и код 2FA</sub></td>
<td width="50%"><img src="docs/screenshots/settings.png" alt="Настройки"><br><sub>Настройки</sub></td>
</tr>
</table>

## 📦 Установка

### Установщик (рекомендуется)

1. Скачайте `RRK-Browser-Setup-x.y.z.exe` со страницы [Releases](https://github.com/LarvaExpiate1/Anty-Detect-Browser/releases/latest).
2. Запустите его.
   - Права администратора не нужны.
   - WebView2 доустановится сам, если его нет.
3. При первом запуске программа скачает браузер Camoufox (~200 МБ). Прогресс виден в баннере сверху.

Профили и настройки хранятся в `%LOCALAPPDATA%\AntyDetectBrowser` и переживают обновления. Новая версия ставится поверх старой прямо из приложения.

### Из исходников

Нужен [Python 3.10+](https://www.python.org/downloads/) с галочкой **Add python.exe to PATH**.

```bat
tools\install.bat      :: виртуальное окружение, зависимости и браузер Camoufox
tools\run.bat          :: запуск
tools\run-debug.bat    :: запуск с консолью и подробным логом
```

## 🤖 Автоматизация

### Python-скрипты

Положите `.py` в папку `scripts` (кнопка в «Настройках»). В файле должна быть функция `run`. Она может принимать любые из аргументов:
- `page`, `context` — объекты [Playwright](https://playwright.dev/python/docs/api/class-page);
- `profile`;
- `log`.

```python
def run(page, profile, log):
    page.goto("https://example.com/login")
    page.fill("#email", profile["login"])
    page.fill("#password", profile["password"])
    page.fill("#code", profile["totp"]())   # текущий код 2FA
    log("вошёл")                            # текст появится в колонке «Статус»
```

### REST API

Включается в «Настройках». API слушает только `127.0.0.1` и требует токен.

```python
import requests
api, h = "http://127.0.0.1:35555/api/v1", {"Authorization": "Bearer <токен>"}
pid = requests.get(f"{api}/profiles", headers=h).json()["profiles"][0]["id"]
requests.post(f"{api}/profiles/{pid}/start", json={"urls": ["https://example.com"]}, headers=h)
```

<details>
<summary><b>Все методы API</b></summary>

```
GET  /api/v1/status
GET  /api/v1/profiles[?folder=&tag=]
POST /api/v1/profiles                    {"name", "proxy", "os", "folder", "tags", "start_url", "template": "FB фарм", "fields": {}}
GET  /api/v1/profiles/<id>
POST /api/v1/profiles/<id>/start         {"headless": false, "script": "x.py", "urls": [], "wait": true}
POST /api/v1/profiles/<id>/stop
POST /api/v1/profiles/<id>/open          {"urls": ["https://..."]}
GET  /api/v1/profiles/<id>/tabs
GET  /api/v1/profiles/<id>/cookies
POST /api/v1/profiles/<id>/cookies       JSON-массив или Netscape cookies.txt
POST /api/v1/profiles/<id>/script        {"name": "x.py", "wait": true}
POST /api/v1/profiles/<id>/warmup        прогрев cookies
POST /api/v1/profiles/<id>/scenario      {"id": "<id сценария>", "wait": true}
POST /api/v1/profiles/<id>/fpcheck       запустить проверку отпечатка
GET  /api/v1/profiles/<id>/fpcheck       отчёт: {busy, score, rows: [{name, value, level, note}]}
GET  /api/v1/scenarios
GET  /api/v1/sync                        состояние синхронизатора
POST /api/v1/sync                        {"leader": id, "followers": [ids]}
POST /api/v1/sync/align                  выровнять вкладки ведомых
POST /api/v1/sync/stop
GET  /api/v1/scripts
```

Скрипты выполняются внутри приложения, а не через подключение снаружи. Причина: Playwright не умеет отдавать по websocket браузер с постоянным профилем.
</details>

### Форматы прокси

Распознаются автоматически, и при импорте, и в окне редактирования:

```
host:port                      socks5://user:pass@host:port
host:port:user:pass            http://user:pass@host:port
user:pass@host:port            user:pass:host:port
```

### Горячие клавиши

| Клавиши | Действие |
|---|---|
| `Ctrl+N` / `Ctrl+F` | новый профиль / поиск (`#12` найдёт профиль по номеру) |
| `Ctrl+A` | выделить все профили |
| `Ctrl+Enter` / `Ctrl+.` | запустить / остановить выделенные |
| `Ctrl+E` | изменить выделенные (один — редактор, несколько — массовое изменение) |
| `Del` | удалить в корзину |
| двойной клик по строке | запустить или остановить профиль |

## ❓ FAQ

<details>
<summary><b>Чем это лучше обычного Firefox с расширением?</b></summary>

Расширения меняют отпечаток JS-скриптами, и сайты это видят: подменённые функции, несостыковки между API. Camoufox меняет значения в самом движке. Плюс каждый профиль — отдельная папка браузера со своими cookies, кэшем и прокси.
</details>

<details>
<summary><b>Как перенести профили на другой компьютер?</b></summary>

Есть два способа:
- «Экспорт профиля в файл» в меню профиля;
- «Синхронизация между ПК» в Настройках.

Просто скопировать папку не получится: секреты в ней зашифрованы под текущего пользователя Windows.
</details>

<details>
<summary><b>Профиль не запускается: «прокси не отвечает»</b></summary>

Перед запуском прокси проверяется, и с мёртвым прокси браузер не откроется. Нажмите на карандаш у прокси, проверьте протокол (HTTP или SOCKS5) и нажмите «Проверить». Можно также включить автозамену мёртвого прокси в Настройках.
</details>

<details>
<summary><b>Где логи?</b></summary>

Ссылка «логи» внизу боковой панели. Файл лежит в `%LOCALAPPDATA%\AntyDetectBrowser\app.log`. Подробный вывод в консоль даёт `tools\run-debug.bat`.
</details>

<details>
<summary><b>Как проверить маскировку вручную?</b></summary>

Откройте в профиле [browserleaks.com](https://browserleaks.com), [CreepJS](https://abrahamjuliot.github.io/creepjs/) или [pixelscan.net](https://pixelscan.net). Есть и кнопка «Открыть сайты проверки» в отчёте об отпечатке.
</details>

## 🛠 Для разработчиков

```
main.py                 окно приложения (pywebview), --selftest для CI
app/
  api.py                API для интерфейса: профили, прокси, запуск, задачи
  launcher.py           запуск Camoufox, отдельный поток на профиль
  storage.py            профили, отпечатки, прокси, настройки
  fpconfig.py           параметры отпечатка (WebRTC, Canvas, WebGL…)
  proxy.py              разбор и проверка прокси, мост SOCKS5 с авторизацией
  netinfo.py            качество IP и проверка отпечатка
  sync.py               синхронизатор действий между профилями
  scenarios.py          сценарии без кода и запись макросов
  scheduler.py          расписание     warmup.py   прогрев cookies
  telegram.py           Telegram-бот   cloudsync.py синхронизация между ПК
  importer.py           импорт CSV / Excel / JSON из других антидетектов
  human.py              «как человек»: мышь по кривой, печать с опечатками, прокрутка
  secure.py             DPAPI, мастер-пароль AES-256-GCM
  localapi.py           локальный REST API
  web/                  интерфейс: index.html, styles.css, app.js, i18n.js
tests/                  pytest, запускаются в CI
installer/              установщик (Inno Setup)
tools/                  bat-файлы для запуска из исходников
docs/screenshots/       картинки для README
```

```bash
pip install -r requirements.txt pytest
python -m pytest -q tests
```

**Релиз.** Поднимите `__version__` в `app/__init__.py` (и `UI_VERSION` в `app/web/app.js`, тест это проверяет) и запушьте в `main`. Дальше GitHub Actions всё сделает сам:
1. прогонит тесты;
2. соберёт установщик на Windows;
3. опубликует релиз `vX.Y.Z`.

## 📄 Лицензия

[MIT](LICENSE): можно свободно использовать, изменять и распространять, сохраняя уведомление об авторских правах.
Движок [Camoufox](https://github.com/daijro/camoufox) распространяется под собственной лицензией (MPL 2.0).

## ⚠️ Ответственность

RRK Browser — инструмент для приватности и управления несколькими своими аккаунтами. Соблюдайте правила сайтов, на которых используете профили, и законы своей страны. Автор не отвечает за использование программы для нарушения чьих-либо правил.
