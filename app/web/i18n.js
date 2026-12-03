/* Interface language. The UI is written in Russian; for English every text node and the
   placeholder/title attributes are translated on the fly (MutationObserver), so dynamic
   content and messages from the backend are covered too. Text inside [translate="no"]
   (profile names, notes, tags: user data) is only translated on an exact match of a whole
   phrase, never word by word. */
"use strict";

const I18N_EN = {
  // ---- navigation, top bar, common
  "Профили": "Profiles", "Прокси": "Proxies", "Сценарии": "Scenarios", "Расширения": "Extensions", "Настройки": "Settings",
  "Запущено:": "Running:", "Остановить все": "Stop all", "стоп все": "stop all", "логи": "logs", "папка данных": "data folder",
  "Заблокировать": "Lock", "Повторить": "Retry", "Открыть у ведомых те же вкладки, что у ведущего": "Open the leader's tabs in the followers",
  "Выровнять вкладки": "Align tabs", "Остановить": "Stop", "Отменить": "Cancel", "Остановить и открыть": "Stop and open",
  "Что нового": "What's new", "Обновить": "Refresh", "Скрыть": "Hide",
  "Изолированные браузеры: свой отпечаток, cookies и прокси у каждого": "Isolated browsers, each with its own fingerprint, cookies and proxy",
  "Поиск по названию, прокси, тегам…": "Search by name, proxy, tags…", "Повторять действия одного профиля в других": "Repeat one profile's actions in others",
  "Синхронизатор": "Synchronizer", "Разложить окна запущенных профилей": "Arrange windows of running profiles", "Окна": "Windows",
  "Импорт профиля из файла": "Import a profile from a file", "Импорт": "Import", "Создать много профилей по шаблону": "Create many profiles from a template",
  "Массово": "Bulk", "Создать профиль": "Create profile", "Название": "Name", "Статус": "Status", "Запуск": "Launch", "Заметка": "Note",
  "Профилей пока нет": "No profiles yet",
  "Создайте первый профиль или импортируйте список прокси, и для каждого создастся отдельный профиль": "Create your first profile or import a proxy list: a separate profile is created for each proxy",
  "Импорт прокси": "Import proxies", "Сохранённые прокси. Их можно выбрать при создании профиля": "Saved proxies. Pick one when creating a profile",
  "Списки прокси по ссылке от провайдера": "Proxy lists from a provider link", "Источники": "Sources", "Проверить все": "Check all",
  "Добавить прокси": "Add proxies", "Внешний IP": "Exit IP", "Тип IP / провайдер": "IP type / ISP", "Профилей": "Profiles",
  "Список прокси пуст": "The proxy list is empty", "Добавьте прокси списком: по одному на строку, в любом популярном формате": "Paste proxies one per line, in any common format",
  "Автоматизация без кода: шаги, циклы, условия. Запуск на профилях, по расписанию или через API": "No-code automation: steps, loops, conditions. Run on profiles, by schedule or via the API",
  "Записать действия в окне запущенного профиля": "Record actions in a running profile's window", "Записать": "Record", "Новый сценарий": "New scenario",
  "Сценариев пока нет": "No scenarios yet",
  "Соберите шаги вручную или нажмите «Записать»: всё, что вы сделаете в окне профиля, превратится в сценарий.": "Add steps by hand or press \"Record\": everything you do in the profile window becomes a scenario.",
  "Расширения Firefox (.xpi). Включённые подключаются ко всем профилям, где разрешены расширения": "Firefox extensions (.xpi). Enabled ones are loaded into every profile that allows extensions",
  "Папка": "Folder", "Добавить .xpi": "Add .xpi", "Расширений нет": "No extensions",
  "Скачайте расширение с addons.mozilla.org: правой кнопкой по «Добавить в Firefox», затем «Сохранить ссылку как…». Получится файл .xpi, добавьте его сюда": "Download an extension from addons.mozilla.org: right-click \"Add to Firefox\", then \"Save link as…\". You get an .xpi file: add it here",
  // ---- settings
  "Запуск, API для автоматизации, безопасность, бэкапы и обновления": "Launching, automation API, security, backups and updates",
  "Запуск профилей": "Launching profiles", "Проверять прокси перед запуском": "Check the proxy before launch",
  "Если прокси не отвечает, профиль не откроется, а в статусе будет ошибка. IP заодно передаётся в браузер, это ускоряет старт": "If the proxy does not answer, the profile does not open and the status shows an error. The IP is passed to the browser, which speeds up the start",
  "Автозамена мёртвого прокси": "Replace a dead proxy automatically",
  "Если прокси не ответил при запуске, профилю назначится рабочий прокси из списка (сначала свободные)": "If the proxy fails at launch, the profile gets a working proxy from the list (free ones first)",
  "Одновременно запущено не больше": "Running at the same time, at most", "(0: без ограничения, остальные ждут в очереди)": "(0: no limit; the rest wait in a queue)",
  "Поисковик в адресной строке": "Address bar search engine", "Сайты для «Проверить отпечаток» (по одному на строку)": "Sites for \"Check fingerprint\" (one per line)",
  "API для автоматизации": "Automation API", "Локальный API": "Local API",
  "REST на 127.0.0.1: запуск и остановка профилей, вкладки, cookies, скрипты. Доступен только с этого ПК и только с токеном": "REST on 127.0.0.1: start and stop profiles, tabs, cookies, scripts. Only from this PC and only with the token",
  "Порт": "Port", "Токен": "Token", "Копировать": "Copy", "Новый токен": "New token", "Методы и пример": "Methods and example",
  "Скрипты": "Scripts", "Python-файлы в папке scripts. Внутри функция": "Python files in the scripts folder. Inside, a function",
  ", page и context: объекты Playwright. Запуск из меню профиля, массово или через API.": ", page and context are Playwright objects. Run from the profile menu, in bulk or via the API.",
  "Открыть папку скриптов": "Open the scripts folder", "Прогрев cookies": "Cookie warm-up",
  "Профиль обходит случайные сайты из списка, скроллит и двигает мышью, чтобы набрать историю и cookies. Запуск: меню профиля, массово или по расписанию.": "The profile visits random sites from the list, scrolls and moves the mouse to collect history and cookies. Run from the profile menu, in bulk or by schedule.",
  "Сайтов за раз": "Sites per run", "Секунд на сайт": "Seconds per site", "Сайты (по одному на строку, пусто: встроенный список)": "Sites (one per line; empty: built-in list)",
  "Расписание": "Schedule", "Задачи выполняются, пока приложение открыто (в том числе заблокированное паролем).": "Tasks run while the app is open (also when it is locked with a password).",
  "Добавить задачу": "Add task", "Статусы профилей": "Profile statuses",
  "Метки состояния аккаунта: показываются рядом с названием, по ним можно фильтровать.": "Account state labels: shown next to the name, usable as a filter.",
  "Добавить статус": "Add status", "Сохранить": "Save", "Корзина": "Trash", "Хранить удалённые профили, дней": "Keep deleted profiles, days",
  "Очистить корзину": "Empty trash", "Внешний вид": "Appearance", "Тема": "Theme", "Тёмная": "Dark", "Светлая": "Light", "Как в системе": "System",
  "Язык интерфейса": "Interface language",
  "Горячие клавиши": "Hotkeys", "поиск": "search", "новый профиль": "new profile", "выделить все видимые": "select all visible",
  "запустить выделенные": "launch selected", "остановить выделенные": "stop selected", "изменить (один) / массово": "edit (one) / bulk",
  "удалить выделенные в корзину": "move selected to trash", "закрыть окно, снять выделение": "close a dialog, clear the selection",
  "Telegram-бот": "Telegram bot",
  "Уведомления о сбоях, мёртвых прокси, задачах и сценариях, а ещё управление с телефона: список, запуск, остановка, скриншот окна. Создайте бота у": "Alerts about crashes, dead proxies, tasks and scenarios, plus control from your phone: list, start, stop, window screenshot. Create a bot with",
  "(команда /newbot) и вставьте его токен.": "(command /newbot) and paste its token.",
  "Токен бота": "Bot token", "Включить бота": "Enable the bot", "Присылать уведомления": "Send notifications", "сбой профиля": "profile crashed",
  "прокси не отвечает": "proxy is down", "задача по расписанию": "scheduled task", "сценарий завершён": "scenario finished",
  "Тестовое сообщение": "Test message", "Отвязать чат": "Unlink chat", "Безопасность": "Security", "Текущий пароль": "Current password",
  "Новый пароль": "New password", "минимум 4 символа": "at least 4 characters", "Сохранить пароль": "Save password", "Убрать пароль": "Remove password",
  "Шифровать данные мастер-паролем": "Encrypt data with the master password",
  "Логины, пароли, ключи 2FA, прокси и токены шифруются AES-256 ключом из пароля приложения, на любой ОС. Без пароля их не прочитать даже с копией папки данных. Забудете пароль: эти данные не восстановить.": "Logins, passwords, 2FA keys, proxies and tokens are encrypted with AES-256 using a key from the app password, on any OS. Without the password they can't be read even from a copy of the data folder. Forget the password and this data is gone.",
  "Синхронизация между ПК": "Sync between PCs",
  "Профили целиком (настройки, отпечаток, cookies, вход на сайты) через общую папку (сетевой диск, папка Dropbox или Яндекс Диска) или WebDAV (Nextcloud, Яндекс Диск, Synology). В хранилище всё зашифровано ключом синхронизации. Не запускайте один профиль на двух ПК одновременно: при изменениях с двух сторон побеждает более новое.": "Whole profiles (settings, fingerprint, cookies, site logins) through a shared folder (network drive, Dropbox or Yandex Disk folder) or WebDAV (Nextcloud, Yandex Disk, Synology). Everything in the storage is encrypted with the sync key. Don't run one profile on two PCs at once: when both sides change, the newer change wins.",
  "Хранилище": "Storage", "выключена": "off", "общая папка": "shared folder", "Логин WebDAV": "WebDAV login", "Пароль WebDAV": "WebDAV password",
  "Ключ синхронизации": "Sync key", "(не короче 8 символов, одинаковый на всех ПК)": "(8+ characters, the same on every PC)",
  "Синхронизировать": "Sync", "вручную": "by hand", "каждые 15 минут": "every 15 minutes", "каждый час": "every hour", "каждые 6 часов": "every 6 hours",
  "Имя этого ПК": "This PC's name", "Отправлять профиль сразу после закрытия окна": "Upload a profile right after its window is closed",
  "Синхронизировать сейчас": "Sync now", "Бэкапы": "Backups", "Автоматический бэкап раз в сутки": "Automatic daily backup",
  "Профили, отпечатки, cookies, прокси и настройки. Пока приложение открыто": "Profiles, fingerprints, cookies, proxies and settings. While the app is open",
  "Включать данные браузера": "Include browser data", "Cookies, история и вход на сайты. Бэкап будет больше": "Cookies, history and site logins. Backups get bigger",
  "Хранить последних": "Keep the last", "Создать бэкап сейчас": "Back up now", "Обновления": "Updates", "Проверять обновления при запуске": "Check for updates on start",
  "Через GitHub Releases": "Via GitHub Releases", "Проверить сейчас": "Check now", "Установить": "Install", "Логи": "Logs",
  "Ошибки запуска браузеров и скриптов пишутся в app.log.": "Browser launch and script errors go to app.log.", "Открыть логи": "Open logs",
  "Снять выделение": "Clear selection",
  // ---- profile drawer
  "Новый профиль": "New profile", "Основное": "General", "Отпечаток": "Fingerprint", "Параметры": "Parameters", "Аккаунт": "Account",
  "Дополнительно": "Advanced", "Журнал": "Journal", "Например: GitHub — тест 1": "For example: GitHub test 1", "Без папки": "No folder", "Теги": "Tags",
  "через запятую: github, работа": "comma separated: github, work", "Цвет метки": "Label color", "Стартовая страница": "Start page",
  "Любая информация о профиле": "Anything about the profile", "Без прокси": "No proxy", "Из списка": "From the list", "Новый": "New",
  "Сохранённый прокси": "Saved proxy", "Тип": "Type", "Форматы:": "Formats:", "Ссылка смены IP": "IP change link",
  "(для мобильных прокси, необязательно)": "(for mobile proxies, optional)", "Проверить соединение": "Test connection",
  "Часовой пояс, язык, геолокация и WebRTC-IP автоматически подстраиваются под IP прокси. Отключить это можно на вкладке «Дополнительно».": "Timezone, language, geolocation and the WebRTC IP follow the proxy IP automatically. Turn this off on the \"Advanced\" tab.",
  "Трафик": "Traffic", "(примерно, по заголовкам ответов)": "(approximate, from response headers)", "История IP": "IP history",
  "Операционная система": "Operating system", "Сгенерировать новый отпечаток": "Generate a new fingerprint", "Основные параметры железа": "Main hardware parameters",
  "Какой IP видят сайты через WebRTC": "Which IP sites see through WebRTC", "IP прокси": "Proxy IP", "Вручную": "Manual", "Отключить": "Disable",
  "IP, например 1.2.3.4": "IP, e.g. 1.2.3.4",
  "Шум меняет хэш canvas. Авто: шум включается, если GPU или ОС отпечатка не совпадают с вашими": "Noise changes the canvas hash. Auto: noise is on when the fingerprint's GPU or OS differ from yours",
  "Авто": "Auto", "Шум": "Noise", "Реальный": "Real", "Включён": "On", "Vendor и Renderer видеокарты": "GPU vendor and renderer",
  "Общие параметры": "General parameters", "Часовой пояс": "Timezone", "По IP: берётся из страны прокси": "By IP: from the proxy's country",
  "По IP": "By IP", "Язык": "Language", "Пусто: по IP прокси": "Empty: by the proxy IP", "Геолокация": "Geolocation",
  "Координаты, которые получит сайт по запросу геопозиции": "Coordinates a site gets when it asks for the location", "Спрашивать": "Ask",
  "Запретить": "Block", "Широта": "Latitude", "Долгота": "Longitude", "Точность, м": "Accuracy, m",
  "Дополнительные параметры железа": "More hardware parameters",
  "Сайт может измерить реальное число ядер. «Из отпечатка» и «Вручную» привязывают браузер к этому числу ядер": "A site can measure the real core count. \"From fingerprint\" and \"Manual\" limit the browser to that many cores",
  "Реальное": "Real", "Из отпечатка": "From fingerprint", "ядер": "cores", "Экран": "Screen", "При смене будет сгенерирован новый отпечаток": "Changing it generates a new fingerprint",
  "Медиаустройства": "Media devices", "Сколько микрофонов, камер и динамиков видит сайт": "How many microphones, cameras and speakers a site sees",
  "Микрофоны": "Microphones", "Камеры": "Cameras", "Динамики": "Speakers", "Защита портов": "Port protection",
  "Сайты не смогут просканировать эти порты на вашем ПК (RDP, VNC, TeamViewer, AnyDesk)": "Sites can't scan these ports on your PC (RDP, VNC, TeamViewer, AnyDesk)",
  "Порты для защиты": "Ports to protect", "Человеческие движения курсора": "Human-like cursor movement",
  "Для скриптов: клики Playwright идут плавной траекторией": "For scripts: Playwright clicks follow a smooth path",
  "Параметры командной строки браузера": "Browser command line options", "например: --width 1280": "e.g. --width 1280",
  "(одна настройка на строку: key = value)": "(one setting per line: key = value)",
  "Память устройства, MAC-адрес и имя устройства Firefox сайтам не сообщает, а шрифты, аудио и Client Rects Camoufox подменяет сам в рамках отпечатка, поэтому отдельных настроек для них нет.": "Firefox does not tell sites the device memory, MAC address or device name, and Camoufox spoofs fonts, audio and Client Rects as part of the fingerprint, so they have no separate settings.",
  "Данные аккаунта сайта, для которого этот профиль. Пароль и ключ 2FA хранятся зашифрованными (Windows), в скриптах доступны как profile[\"login\"], profile[\"password\"] и profile[\"totp\"]().": "Account data for the site this profile is for. The password and 2FA key are stored encrypted; in scripts use profile[\"login\"], profile[\"password\"] and profile[\"totp\"]().",
  "Логин / почта / телефон": "Login / email / phone", "Пароль": "Password", "Показать": "Show", "Ключ 2FA": "2FA key",
  "(base32 из настройки двухфакторной защиты или ссылка otpauth://)": "(base32 from the two-factor setup, or an otpauth:// link)", "Копировать код": "Copy code",
  "Подстройка под IP": "Match the IP", "Часовой пояс, геолокация и язык по IP прокси": "Timezone, geolocation and language from the proxy IP",
  "Отключить WebRTC": "Disable WebRTC", "Полностью. Обычно не нужно: WebRTC и так показывает IP прокси": "Completely. Usually not needed: WebRTC already shows the proxy IP",
  "Восстанавливать вкладки": "Restore tabs", "Открывать сайты, которые были открыты при закрытии": "Reopen the sites that were open when it was closed",
  "Подключать включённые расширения со страницы «Расширения»": "Load the enabled extensions from the \"Extensions\" page",
  "Экономия памяти": "Memory saver", "Меньше процессов и кэша: удобно, когда открыто много профилей": "Fewer processes and less cache: handy with many profiles open",
  "Не загружать картинки": "Don't load images", "Экономия трафика прокси": "Saves proxy traffic", "Отмена": "Cancel",
  // ---- import, bulk
  "Список прокси": "Proxy list", "Аккаунты": "Accounts", "Профиль из файла": "Profile from a file",
  "Одна строка: один аккаунт и один профиль. Последнее поле забирает остаток строки, поэтому прокси": "One line: one account and one profile. The last field takes the rest of the line, so put the proxy",
  "или cookies (JSON или base64) ставьте в конец.": "or cookies (JSON or base64) at the end.", "Формат строки": "Line format", "Разделитель": "Separator",
  "Поля: login, password, totp (ключ 2FA), proxy, cookies, name, notes, skip (пропустить).": "Fields: login, password, totp (2FA key), proxy, cookies, name, notes, skip.",
  "Шаблон настроек": "Settings template", "ОС": "OS", "как в шаблоне / Windows": "as in the template / Windows", "случайно": "random",
  "Выберите файл экспорта профиля": "Choose a profile export file", ".antyprofile.zip: настройки, отпечаток, cookies и вкладки": ".antyprofile.zip: settings, fingerprint, cookies and tabs",
  "Тип по умолчанию (если не указан в строке)": "Default type (if the line has none)", "Список прокси, по одному на строку": "Proxy list, one per line",
  "Создать профиль на каждый прокси": "Create a profile for each proxy", "У каждого будет свой уникальный отпечаток": "Each gets its own unique fingerprint",
  "Префикс названия": "Name prefix", "Добавить": "Add", "Создать профили": "Create profiles", "Экспорт": "Export", "Из файла": "From a file",
  "Сохранить в файл": "Save to a file", "Импортировать": "Import", "Удалить": "Delete", "Массовое создание профилей": "Create profiles in bulk",
  "Сколько": "How many", "Нумерация с": "Numbering from", "Шаблон: скопировать параметры, отпечаток-настройки, теги и папку из профиля": "Template: copy parameters, fingerprint settings, tags and folder from a profile",
  "Как в шаблоне": "As in the template", "Случайно": "Random", "через запятую": "comma separated", "Без прокси / как в шаблоне": "No proxy / as in the template",
  "Из списка по кругу": "From the list, round robin", "Вставить список": "Paste a list",
  "host:port:user:pass — по одному на профиль, по кругу если прокси меньше": "host:port:user:pass, one per profile, round robin if there are fewer proxies",
  "Создать": "Create", "Массовое редактирование": "Bulk edit",
  "Меняются только отмеченные поля. У запущенных профилей меняются лишь папка, статус, цвет, теги и заметка.": "Only checked fields change. Running profiles only get folder, status, color, tags and note.",
  "пусто: убрать из папки": "empty: remove from the folder", "добавить": "add", "убрать": "remove", "заменить все на": "replace all with",
  "по кругу из списка ниже": "round robin from the list below", "по кругу из сохранённых": "round robin from saved", "убрать прокси": "remove proxy",
  "host:port:user:pass, по одному на строку": "host:port:user:pass, one per line", "(сгенерирует новый отпечаток)": "(generates a new fingerprint)",
  "отключить": "disable", "авто": "auto", "шум": "noise", "реальный": "real", "по IP": "by IP", "спрашивать": "ask", "запретить": "block", "Применить": "Apply",
  // ---- fingerprint report, sources, sync, scenarios
  "Проверка отпечатка": "Fingerprint check", "Запускаю проверку…": "Starting the check…", "Открыть в профиле browserleaks, creepjs, pixelscan": "Open browserleaks, creepjs, pixelscan in the profile",
  "Открыть сайты проверки": "Open check sites", "Проверить ещё раз": "Check again", "Готово": "Done", "Источники прокси": "Proxy sources",
  "Ссылка из кабинета провайдера, которая отдаёт список прокси текстом (по одному на строку) или JSON. Список загружается в «Прокси» и обновляется по расписанию: пропавшие из списка прокси удаляются, если ими не пользуется ни один профиль.": "A link from your provider's dashboard that returns a proxy list as text (one per line) or JSON. The list is loaded into \"Proxies\" and refreshed on schedule; proxies gone from the list are removed unless a profile uses them.",
  "Добавить источник": "Add source", "Например: резидентные US": "For example: US residential", "Тип прокси в списке": "Proxy type in the list", "Ссылка": "Link",
  "Обновлять": "Refresh", "только вручную": "by hand only", "каждые 30 минут": "every 30 minutes", "раз в сутки": "once a day", "Отменить правку": "Cancel editing",
  "Сохранить и загрузить": "Save and load",
  "Клики, ввод текста, выбор в списках, клавиши Enter, Tab, Esc и стрелки, прокрутка, переходы из адресной строки и вкладки ведущего профиля повторяются в ведомых. Элемент ищется по месту в странице, поэтому окна могут быть разного размера. Профили должны быть запущены.": "Clicks, typing, list choices, Enter, Tab, Esc and arrow keys, scrolling, address bar navigation and tabs of the leader are repeated in the followers. Elements are found by their place in the page, so windows may differ in size. Profiles must be running.",
  "Ведущий профиль": "Leader profile", "Ведомые профили": "Follower profiles", "Случайная задержка у ведомых перед каждым действием, мс": "Random follower delay before each action, ms",
  "(0: сразу)": "(0: at once)", "Спинтакс: напишите в ведущем": "Spintax: type in the leader", ", и каждый ведомый напечатает свой вариант.": ", and every follower types its own variant.",
  "Разложить окна сеткой (Windows)": "Tile the windows (Windows)", "Начать": "Start", "Сценарий": "Scenario", "Например: вход в аккаунт": "For example: account login",
  "При ошибке шага": "On a step error", "остановить сценарий": "stop the scenario", "пропустить шаг": "skip the step", "Селектор: CSS (": "Selector: CSS (",
  ") или по тексту (": ") or by text (", "). В тексте работают": "). Text supports", "(номер повтора)": "(repeat number)", "и спинтакс": "and spintax",
  "Добавить шаг": "Add step", "Записать сценарий": "Record a scenario",
  "Работайте в окне выбранного профиля: клики, ввод, выбор в списках, клавиши, прокрутка и переходы запишутся шагами. Паузы длиннее 2 секунд станут шагом «подождать». После остановки сценарий откроется в редакторе.": "Work in the chosen profile's window: clicks, typing, list choices, keys, scrolling and navigation are recorded as steps. Pauses over 2 seconds become \"wait\" steps. When you stop, the scenario opens in the editor.",
  "Запущенный профиль": "Running profile", "Начать запись": "Start recording", "Задача": "Task", "Необязательно": "Optional", "Время": "Time",
  "Дни недели": "Days of week", "Действие": "Action", "Запустить": "Launch", "Прогреть cookies": "Warm up cookies", "Выполнить сценарий": "Run a scenario",
  "Выполнить скрипт": "Run a script", "Скрипт": "Script", "Все": "All", "Выбранные": "Selected", "Профили (Ctrl+клик для нескольких)": "Profiles (Ctrl+click for several)",
  "Запустить скрипт": "Run script",
  "Остановленные профили запустятся, сценарий или скрипт выполнится после старта. В запущенных выполнится сразу. Ход работы виден в колонке «Статус».": "Stopped profiles are launched and the scenario or script runs after start. In running ones it runs at once. Progress is shown in the \"Status\" column.",
  "Скрипты Python": "Python scripts", "Папка скриптов": "Scripts folder", "Закрыть": "Close", "Очистить": "Clear", "Открыть на GitHub": "Open on GitHub",
  "Введите пароль, чтобы открыть профили": "Enter the password to open your profiles", "Открыть": "Open",
  // ---- dynamic texts (app.js)
  "только что": "just now", "назад": "ago", "Запущенные": "Running", "С ошибкой": "With errors", "В очереди": "Queued", "Запущен": "Running",
  "Запуск…": "Starting…", "Проверка…": "Checking…", "Остановлен": "Stopped", "Ошибка": "Error", "прокси OK": "proxy OK", "Прокси OK": "Proxy OK",
  "не проверен": "not checked", "С авторизацией": "With auth", "Переименовать": "Rename", "Скопировать код 2FA": "Copy 2FA code", "запуск": "launch",
  "запуска": "launches", "запусков": "launches", "ещё не запускался": "never launched", "Стоп": "Stop", "Ничего не найдено": "Nothing found",
  "Изменить": "Edit", "Клонировать": "Clone", "Проверить прокси": "Check proxy", "Проверить отпечаток": "Check fingerprint",
  "Сценарий или скрипт…": "Scenario or script…", "В папку…": "Move to folder…", "Статус…": "Status…", "Cookies: импорт / экспорт": "Cookies: import / export",
  "Новый отпечаток": "New fingerprint", "Экспорт профиля в файл": "Export the profile to a file", "Копировать прокси": "Copy proxy",
  "Открыть папку профиля": "Open the profile folder", "Запись началась: действуйте в окне профиля": "Recording: act in the profile window",
  "Логин скопирован": "Login copied", "Пароль скопирован": "Password copied", "Запускаю": "Launching", "Профили клонированы": "Profiles cloned",
  "Профиль клонирован": "Profile cloned", "Прогрев:": "Warm-up:", "В папку": "Move to folder", "Профилей:": "Profiles:",
  "Пустое поле: убрать из папки": "Empty: remove from the folder", "Убрано из папки": "Removed from the folder", "Меняю IP…": "Changing IP…",
  "Сохранённые вкладки очищены": "Saved tabs cleared", "Прокси скопирован": "Proxy copied", "Профиль сохранён:": "Profile saved:",
  "Новый отпечаток сгенерирован, cookies сохранены": "New fingerprint generated, cookies kept", "Запущенные профили пропущены": "Running profiles skipped",
  "В корзине:": "In trash:", "Выбрано:": "Selected:", "Прогрев": "Warm-up", "Проверить": "Check",
  "Список появится, когда браузер будет готов": "The list appears when the browser is ready", "Платформа": "Platform", "Процессор": "CPU", "Память": "Memory",
  "ГБ": "GB", "МБ": "MB", "КБ": "KB", "Видеокарта": "GPU", "Шрифты": "Fonts", "шт.": "pcs",
  "Профиль запущен: можно менять название, теги и заметку": "The profile is running: only name, tags and note can change",
  "Редактирование профиля": "Edit profile", "Введите название профиля": "Enter a profile name", "Укажите прокси": "Enter a proxy",
  "Сохраняю…": "Saving…", "Профиль сохранён": "Profile saved", "Профиль создан": "Profile created", "Проверяю…": "Checking…",
  "мобильный": "mobile", "резидентный": "residential", "серверный": "datacenter", "серверный (хостинг)": "datacenter (hosting)",
  "Не отвечает": "Not responding", "Не проверен": "Not checked", "Работает": "Working", "в базах": "listed", "Из источника": "From a source", "источник": "source",
  "Без шаблона: по умолчанию": "No template: defaults", "Вставьте хотя бы один прокси": "Paste at least one proxy",
  "Добавлено прокси и создано профилей:": "Proxies added and profiles created:", "Добавлено прокси:": "Proxies added:",
  "Cookies пока нет: профиль ещё не запускался или сайты ничего не сохранили.": "No cookies yet: the profile has not run or sites saved nothing.",
  "Вставьте cookies": "Paste cookies", "Добавлено cookies:": "Cookies added:", "Сценариев нет: создайте на странице «Сценарии»": "No scenarios: create one on the \"Scenarios\" page",
  "Скриптов нет. Положите .py файлы в папку скриптов.": "No scripts. Put .py files into the scripts folder.", "Лог пуст": "The log is empty",
  "Выключен": "Off", "Не запущен:": "Not running:",
  "Логины, пароли, ключи 2FA, прокси и токены зашифрованы мастер-паролем (AES-256). Без пароля приложения их не прочитать.": "Logins, passwords, 2FA keys, proxies and tokens are encrypted with the master password (AES-256). They can't be read without the app password.",
  "Прокси (с логинами и паролями) хранятся на диске зашифрованными средствами Windows (DPAPI): расшифровать их может только ваша учётная запись Windows на этом ПК. Пароль на приложение закрывает доступ к интерфейсу.": "Proxies (with logins and passwords) are stored encrypted by Windows (DPAPI): only your Windows account on this PC can decrypt them. The app password locks the interface.",
  "Шифрование прокси доступно только в Windows. Пароль на приложение закрывает доступ к интерфейсу.": "Proxy encryption is only available on Windows. The app password locks the interface.",
  "Пароль на вход в приложение": "App password", "Сначала задайте пароль на приложение": "Set an app password first", "Настройки сохранены": "Settings saved",
  "повреждён": "damaged", "профиль": "profile", "профиля": "profiles", "профилей": "profiles", "Восстановить": "Restore", "Бэкапов пока нет": "No backups yet",
  "Установлена версия": "Installed version", "Открыть страницу релиза": "Open the release page", "Установить обновление?": "Install the update?",
  "Запущенные профили будут закрыты, приложение перезапустится.": "Running profiles will be closed and the app restarts.", "Скачиваю обновление…": "Downloading the update…",
  "Версия": "Version", "Описание изменений не указано.": "No release notes.", "Скачать": "Download", "Импортировано профилей:": "Profiles imported:",
  "Добавлено расширений:": "Extensions added:", "Сеткой": "Grid", "Каскадом": "Cascade", "Окон разложено:": "Windows arranged:",
  "Без шаблона: параметры по умолчанию": "No template: default parameters", "Создаю": "Creating", "Синхронизация:": "Sync:",
  "Синхронизация уже идёт: остановите её на полоске сверху": "Sync is already running: stop it on the bar at the top",
  "Запустите хотя бы два профиля: ведущий и ведомый": "Launch at least two profiles: a leader and a follower", "Синхронизация запущена:": "Sync started:",
  ". Действуйте в окне ведущего": ". Act in the leader's window", "Без статуса": "No status", "Статус снят": "Status cleared", "Всего:": "Total:",
  "· последний запуск:": "· last launch:", "Появится после первого запуска или проверки прокси": "Appears after the first launch or proxy check",
  "Проверка отпечатка ·": "Fingerprint check ·", "Не получилось:": "Failed:", "Есть проблемы:": "Problems:", "В целом хорошо, есть замечания": "Mostly fine, with remarks",
  "Всё чисто": "All clean", "Проверено": "Checked", ". Значения взяты изнутри профиля, так же их видят сайты.": ". Values are taken inside the profile, as sites see them.",
  "Источников пока нет": "No sources yet", "Изменить:": "Edit:", "Загружено прокси:": "Proxies loaded:", "сохранён": "saved", "придумайте фразу": "make up a phrase",
  "Адрес WebDAV": "WebDAV address", "Последняя синхронизация:": "Last sync:", "сохранён:": "saved:", "боту": "the bot", "Бот выключен": "The bot is off",
  "Работает, чат привязан": "Working, chat linked", "Отправьте": "Send", "в Telegram сообщение": "a Telegram message", ", чтобы привязать свой чат": " to link your chat",
  "Записей пока нет: здесь появятся запуски, IP, изменения и ошибки": "No entries yet: launches, IPs, changes and errors will appear here",
  "Код 2FA": "2FA code", "Массовое редактирование:": "Bulk edit:", "В списке прокси нет рабочих прокси": "The proxy list has no working proxies",
  "Вставьте прокси, по одному на строку": "Paste proxies, one per line", "Отметьте, что поменять": "Check what to change", "Корзина пуста": "Trash is empty",
  "Открыть адрес": "Open URL", "Кликнуть": "Click", "Ввести текст": "Type text", "Нажать клавишу": "Press key", "Выбрать в списке": "Select in a list",
  "Подождать": "Wait", "Дождаться элемента": "Wait for element", "Прокрутить страницу": "Scroll the page", "Новая вкладка": "New tab",
  "Перейти на вкладку": "Switch to tab", "Закрыть вкладку": "Close tab", "Если есть элемент": "If element exists", "Иначе": "Else", "Конец блока": "End of block",
  "Поставить статус": "Set status", "Скриншот": "Screenshot", "Написать в статус": "Log to status", "Выполнить JavaScript": "Run JavaScript",
  "Закрыть браузер": "Close the browser", "#id, .class или text=Войти": "#id, .class or text=Sign in", "очистить": "clear", "до, %": "to, %", "номер": "number",
  "раз": "times", "без статуса": "no status", "текст, можно {name}": "text, {name} works", "Шагов нет. Добавьте первый шаг или запишите действия.": "No steps. Add the first step or record your actions.",
  "На выделенных": "On selected", "Изменить сценарий": "Edit scenario", "Сценарий сохранён": "Scenario saved", "Выделите профили в списке профилей": "Select profiles in the profile list",
  "Сначала запустите профиль, в котором будете записывать": "First launch the profile to record in", "Аккаунтов:": "Accounts:",
  "Пн": "Mo", "Вт": "Tu", "Ср": "We", "Чт": "Th", "Пт": "Fr", "Сб": "Sa", "Вс": "Su", "Остановка": "Stop", "каждый день": "every day", "по будням": "on weekdays",
  "все профили": "all profiles", "удалён": "deleted", "Задач нет": "No tasks", "Изменить задачу": "Edit task", "Новая задача": "New task", "Скриптов нет": "No scripts",
  "Сценариев нет": "No scenarios", "Папок нет": "No folders", "Задача сохранена": "Task saved", "Открываю сайты проверки в профиле": "Opening check sites in the profile",
  "Синхронизация настроена": "Sync is set up", "Синхронизация выключена": "Sync is off", "Подключаюсь к хранилищу…": "Connecting to the storage…",
  "Включить шифрование мастер-паролем": "Turn on master password encryption", "Выключить шифрование": "Turn off encryption",
  "Введите пароль приложения. Если забудете его, логины, пароли, 2FA и прокси будет не восстановить.": "Enter the app password. If you forget it, logins, passwords, 2FA and proxies can't be recovered.",
  "Введите пароль приложения": "Enter the app password", "Зашифровать": "Encrypt", "Выключить": "Turn off", "Данные зашифрованы мастер-паролем": "Data encrypted with the master password",
  "Шифрование мастер-паролем выключено": "Master password encryption is off", "Telegram: сохранено": "Telegram: saved", "Сообщение отправлено": "Message sent",
  "Останавливаю все профили": "Stopping all profiles", "Cookies скопированы": "Cookies copied", "Сохранено:": "Saved:", "Удалить расширение?": "Delete the extension?",
  "Оно перестанет подключаться к профилям.": "It will no longer load into profiles.", "Профили, которые их используют, сохранят свои настройки.": "Profiles using them keep their settings.",
  "Новый отпечаток сгенерирован": "New fingerprint generated", "Удалить прокси из списка?": "Delete the proxy from the list?",
  "Профили, которые его используют, сохранят свои настройки.": "Profiles using it keep their settings.", "Ничего не записано": "Nothing recorded",
  "Запись ·": "Recording ·", "Запись отменена": "Recording cancelled", "Удалить сценарий?": "Delete the scenario?", "Код": "Code", "скопирован": "copied",
  "Скопировано": "Copied", "Статусы сохранены": "Statuses saved", "Профиль восстановлен": "Profile restored", "Удалить навсегда?": "Delete forever?",
  "Профиль, его cookies и отпечаток будут стёрты без возможности восстановления.": "The profile, its cookies and fingerprint will be erased for good.",
  "Очистить корзину?": "Empty the trash?", "Все профили в корзине будут стёрты без возможности восстановления.": "All profiles in the trash will be erased for good.",
  "Удалено навсегда:": "Deleted forever:", "Синхронизация остановлена": "Sync stopped", "Вкладки выравниваются": "Aligning tabs", "Удалить задачу?": "Delete the task?",
  "Переименовать папку": "Rename folder", "Пустое поле: удалить папку (профили останутся)": "Empty: delete the folder (profiles stay)", "Лог скопирован": "Log copied",
  "Токен скопирован": "Token copied", "Сгенерировать новый токен?": "Generate a new token?", "Скрипты со старым токеном перестанут работать.": "Scripts with the old token will stop working.",
  "Сгенерировать": "Generate", "Новый токен создан": "New token created", "Введите новый пароль": "Enter a new password",
  "Пароль сохранён. Он понадобится при следующем запуске": "Password saved. You'll need it at the next start", "Пароль убран": "Password removed",
  "Создаю бэкап…": "Creating a backup…", "Восстановить из бэкапа?": "Restore from the backup?",
  "Профили из бэкапа заменят текущие с тем же ID, удалённые вернутся. Запущенные профили пропускаются. Новые профили, созданные после бэкапа, не тронутся.": "Profiles from the backup replace current ones with the same ID, deleted ones come back. Running profiles are skipped. Profiles created after the backup are not touched.",
  "Восстановлено профилей:": "Profiles restored:", "Удалить бэкап?": "Delete the backup?", "Синхронизация между ПК:": "Sync between PCs:",
  // ---- statuses and messages from the backend
  "работает": "running", "остановлен": "stopped", "запуск…": "starting…", "определяю IP…": "detecting IP…", "проверка прокси…": "checking proxy…",
  "ошибка": "error", "ошибка прокси": "proxy error", "ошибка сценария": "scenario error", "ошибка скрипта": "script error", "прокси мёртв": "proxy dead",
  "сценарий": "scenario", "выполнен": "done", "шагов": "steps", "скрипт": "script", "прогрев": "warm-up", "смена IP…": "changing IP…", "IP сменён": "IP changed",
  "в очереди": "queued", "Готово: отправлено": "Done: sent", "получено": "received", "удалено": "deleted", "запущенных пропущено": "running skipped",
  "Отправляю": "Uploading", "Получаю": "Downloading", "Синхронизация по расписанию…": "Scheduled sync…",
  "Профиль не найден": "Profile not found", "Профиль не запущен": "The profile is not running", "Неверный пароль": "Wrong password", "Пароль неверный": "Wrong password",
  "Текущий пароль неверный": "The current password is wrong", "Пароль слишком короткий: минимум 4 символа": "The password is too short: at least 4 characters",
  "Приложение заблокировано: введите пароль": "The app is locked: enter the password", "Сценарий не найден": "Scenario not found",
  "Сначала настройте синхронизацию": "Set up sync first", "Такой папки нет": "No such folder", "Укажите папку или адрес WebDAV": "Enter a folder or WebDAV address",
  "Ключ синхронизации: не короче 8 символов": "Sync key: at least 8 characters",
  "Ключ синхронизации не совпадает с тем, что задан на другом ПК": "The sync key differs from the one set on the other PC",
  "Задайте ключ синхронизации: он шифрует профили в хранилище, на всех ПК одинаковый": "Set a sync key: it encrypts profiles in the storage and is the same on every PC",
  "Сначала вставьте токен бота": "Paste the bot token first", "Это не похоже на токен бота: его выдаёт @BotFather, вид 123456:ABC…": "This doesn't look like a bot token: @BotFather gives one like 123456:ABC…",
  "Чат ещё не привязан: отправьте боту /start с кодом": "No chat linked yet: send /start with the code to the bot", "нет связи с api.telegram.org": "no connection to api.telegram.org",
  "Не удалось подготовить браузер:": "Could not prepare the browser:", "Скачиваю браузер…": "Downloading the browser…",
  "Список сайтов проверки пуст (Настройки)": "The list of check sites is empty (Settings)", "Нет ни одной подходящей строки": "No matching lines",
  "Профили уже создаются": "Profiles are already being created", "Не больше 1000 аккаунтов за раз": "At most 1000 accounts at a time",
  "Источник не найден": "Source not found", "Ссылка должна начинаться с http:// или https://": "The link must start with http:// or https://",
  "IP в браузере": "IP in the browser", "Тип IP": "IP type", "Процессор / память": "CPU / memory", "не совпадает с IP прокси": "differs from the proxy IP",
  "утечка: сайт видит другой IP": "leak: sites see another IP", "отключён": "off", "без внешних адресов": "no public addresses",
  "у IP прокси пояс": "the proxy IP's timezone is", "для страны": "for country", "обычно": "usually", "сайт видит автоматизацию": "sites detect automation",
  "окно больше экрана": "window larger than the screen", "программный рендер": "software rendering", "видеокарта не похожа на ОС профиля": "GPU does not match the profile OS",
  "набор шрифтов от другой ОС": "fonts of another OS", "IP в базах прокси/VPN": "IP is in proxy/VPN databases", "сайты часто строже к серверным IP": "sites are often stricter with datacenter IPs",
  "некоторые сайты считают отключённый WebRTC подозрительным": "some sites find disabled WebRTC suspicious", "не удалось узнать": "could not get it",
  "сайт проверки IP не ответил": "the IP check site did not answer", "запускаю профиль…": "launching the profile…", "проверяю…": "checking…",
  "проверяю: IP, WebRTC, часовой пояс, отпечаток…": "checking: IP, WebRTC, timezone, fingerprint…", "профиль не запустился": "the profile did not start",
  "недоступен": "unavailable", "ядер": "cores", "окно": "window",
  "» запущен": "» is running", "Запускаю «": "Launching «", ". Ход виден в статусе": ". Progress is shown in the status", ". Пустое поле: убрать из папки": ". Empty: remove from the folder",
  "Перемещено в «": "Moved to «", "Профили попадут в корзину и удалятся насовсем через": "Profiles go to the trash and are deleted for good after",
  ". Восстановить: Настройки → Корзина. Запущенные профили пропускаются.": ". Restore: Settings → Trash. Running profiles are skipped.",
  "Уникальный отпечаток для": "A unique fingerprint for",
  "будет сгенерирован при сохранении: User-Agent, экран, видеокарта (WebGL), ядра процессора, память, шрифты, голоса и медиаустройства. Он не будет меняться между запусками.": "is generated on save: User-Agent, screen, GPU (WebGL), CPU cores, memory, fonts, voices and media devices. It does not change between launches.",
  "ОС изменена на": "OS changed to", ": при сохранении будет сгенерирован новый отпечаток.": ": a new fingerprint is generated on save.", "(сейчас сохранено:": "(saved now:",
  "Успешных проверок:": "Successful checks:", ", неудачных:": ", failed:", "· сменился": "· changed", "Профиль «": "Profile «", "» импортирован": "» imported",
  "Вставьте cookies в формате": "Paste cookies as", "(EditThisCookie, Dolphin, Cookie-Editor) или": "(EditThisCookie, Dolphin, Cookie-Editor) or",
  ". Если профиль запущен, cookies добавятся сразу, иначе при следующем запуске.": ". If the profile is running, cookies are added at once, otherwise at the next launch.",
  ". Формат JSON совместим с EditThisCookie и Cookie-Editor.": ". The JSON format works with EditThisCookie and Cookie-Editor.", ") добавятся при следующем запуске": ") will be added at the next launch",
  "Расширение «": "Extension «", "» добавлено": "» added", "Автоматизация ·": "Automation ·", "Работает:": "Running:", "Статус «": "Status «",
  "скопирован (ещё": "copied (", "Сценарий «": "Scenario «", "Запись в «": "Recording in «", "Первый:": "First:", "папка «": "folder «", "»: прокси": "»: proxies",
  "Удалить источник «": "Delete source «", "Его прокси без профилей (": "Its proxies without profiles (", ") тоже удалятся.": ") are deleted too.", "из списка?": "from the list?",
  "Команды:": "Commands:", "или": "or", "с ошибкой": "with errors", "строка": "line", "ключ 2FA не base32": "2FA key is not base32",
  "Аккаунтов": "Accounts", "Не разобраны строки:": "Could not parse lines:", "Не удалось разобрать прокси:": "Could not parse the proxy:",
  "Прокси не отвечает:": "The proxy does not answer:", "Неверный порт:": "Wrong port:", "Нужно указать хост и порт": "Host and port are required",
  "работает · ": "running · ", "Закрыт, вкладок:": "Closed, tabs:", "трафик": "traffic", "Запущен, IP": "Launched, IP",
  "Этот IP недавно был у профилей:": "This IP was recently used by profiles:", "Проверка отпечатка:": "Fingerprint check:", "проблемы:": "problems:",
  "Отправлен в хранилище (версия": "Uploaded to the storage (version", "Получен из хранилища (версия": "Downloaded from the storage (version",
  "Перемещён в корзину": "Moved to trash", "Восстановлен из корзины": "Restored from trash", "Изменён": "Changed", "Сценарий": "Scenario",
  "шаг": "step", "шага": "steps", "ещё": "more", "минуту": "minute", "минуты": "minutes", "минут": "minutes", "часа": "hours", "часов": "hours",
  "день": "day", "дня": "days", "дней": "days", "вкладка": "tab", "вкладки": "tabs", "вкладок": "tabs", "действие": "action", "действия": "actions",
  "действий": "actions", "ведомый": "follower", "ведомых": "followers", "ядро": "core", "ядра": "cores", "мин": "min",
  "Запущено": "Running", "Запустить выделенные": "Launch selected", "Остановить выделенные": "Stop selected", "Удалить выделенные": "Delete selected",
  "из": "of", "Русский": "Русский", "первый создастся автоматически": "the first one is created automatically",
  "Установлена последняя версия": "This is the latest version", "Доступна версия": "Version available",
  // ---- 1.0: templates, custom fields, table import, human mode
  "Шаблон": "Template",
  "Без шаблона": "No template",
  "Сохранить как шаблон": "Save as template",
  "Сохранить как шаблон…": "Save as template…",
  "Шаблоны": "Templates",
  "Шаблоны профилей": "Profile templates",
  "Скопировать настройки профиля": "Copy a profile's settings",
  "Шаблонов пока нет.": "No templates yet.",
  "Удалить шаблон": "Delete template",
  "Удалить шаблон?": "Delete the template?",
  "настройки по умолчанию": "default settings",
  "Запомнить настройки этого профиля (без аккаунта и прокси), чтобы создавать новые в один клик": "Remember this profile's settings (without the account and proxy) to create new ones in one click",
  "Сохранятся настройки, параметры отпечатка, папка, теги и статус. Аккаунт, прокси и свои поля не сохраняются. Шаблон с таким же названием заменится.": "Settings, fingerprint parameters, folder, tags and status are saved. The account, proxy and custom fields are not. A template with the same name is replaced.",
  "Сохраните настройки профиля как шаблон (кнопка в редакторе профиля или в меню «⋯»), и новые профили, массовое создание и импорт будут начинаться с них.": "Save a profile's settings as a template (a button in the profile editor or in the \"⋯\" menu), and new profiles, bulk creation and imports can start from it.",
  "Шаблон: сохранённый шаблон или настройки, теги и папка существующего профиля": "Template: a saved template or the settings, tags and folder of an existing profile",
  "Профиль": "Profile",
  "папка": "folder",
  "Свои поля": "Custom fields",
  "Своё поле": "Custom field",
  "Добавить поле": "Add a field",
  "Удалить поле": "Delete the field",
  "Название поля": "Field name",
  "в таблице": "in the table",
  "Показывать колонкой в списке профилей": "Show as a column in the profile list",
  "Полей пока нет.": "No fields yet.",
  "Поля сохранены": "Fields saved",
  "текст": "text",
  "число": "number",
  "дата": "date",
  "ссылка": "link",
  "значение (пусто: очистить)": "value (empty: clear)",
  "Колонки вроде «Баланс», «ID кабинета», «Дата регистрации». Заполняются в профиле, видны в таблице, по ним работают поиск и сортировка. В сценариях:": "Columns like \"Balance\", \"Account ID\", \"Sign-up date\". Filled in the profile, shown in the table, searchable and sortable. In scenarios:",
  "Нужны колонки вроде «Баланс» или «ID кабинета»? Добавьте свои поля в Настройках.": "Need columns like \"Balance\" or \"Account ID\"? Add custom fields in Settings.",
  "Из таблицы / антидетекта": "From a table / antidetect",
  "Выберите файл": "Choose a file",
  "Другой файл": "Another file",
  "Колонка в файле": "Column in the file",
  "Пример": "Example",
  "Куда": "Maps to",
  "— пропустить —": "— skip —",
  "Новое поле": "New field",
  "Поле:": "Field:",
  "Будет создано профилей:": "Profiles to create:",
  "пропущено строк:": "rows skipped:",
  "без названия:": "unnamed:",
  "Логин": "Login",
  "полей:": "fields:",
  "Создаю профили:": "Creating profiles:",
  "Папка (если в файле нет)": "Folder (if not in the file)",
  "Статус (если в файле нет)": "Status (if not in the file)",
  "Тип прокси без схемы": "Proxy type without a scheme",
  "из файла / шаблона": "from the file / template",
  "Экспорт из": "An export from",
  "или любая таблица: CSV, Excel (.xlsx), JSON. Колонки сопоставятся сами: проверьте и при необходимости поправьте.": "or any table: CSV, Excel (.xlsx), JSON. Columns are matched automatically: check and adjust if needed.",
  "Прокси (строкой)": "Proxy (as a line)",
  "Прокси: тип": "Proxy: type",
  "Прокси: хост": "Proxy: host",
  "Прокси: порт": "Proxy: port",
  "Прокси: логин": "Proxy: login",
  "Прокси: пароль": "Proxy: password",
  "User-Agent (для ОС)": "User-Agent (for the OS)",
  "Как человек": "Like a human",
  "Мышь движется по кривой, текст печатается в живом ритме с редкими исправленными опечатками, прокрутка колесом, паузы между действиями. Медленнее, зато естественно.": "The mouse moves along a curve, text is typed with a natural rhythm and rare corrected typos, scrolling uses the wheel, with pauses between actions. Slower, but natural.",
  "свои поля": "custom fields"
};

const I18N = (() => {
  const CY = /[А-Яа-яЁё]/;
  const B = "[А-Яа-яЁёA-Za-z0-9]";
  let lang = "ru";
  try { lang = localStorage.getItem("anty-lang") || "ru"; } catch (e) { /* no storage */ }
  const dict = I18N_EN;
  // longest first, so whole phrases win over the words inside them
  const keys = Object.keys(dict).filter((k) => k.length >= 3 && CY.test(k)).sort((a, b) => b.length - a.length);
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = new RegExp(`(?<!${B})(?:${keys.map(esc).join("|")})(?!${B})`, "g");
  const UNIT_EN = { "Б": "B", "КБ": "KB", "МБ": "MB", "ГБ": "GB", "мс": "ms", "с": "s", "ч": "h" };
  const UNITS = /(\d)\s(Б|КБ|МБ|ГБ|мс|с|ч)(?![А-Яа-яЁё])/g;
  const norm = (s) => s.replace(/\s+/g, " ").trim();

  function tr(text, words = true) {
    if (lang === "ru" || !text || !CY.test(text)) return text;
    const n = norm(text);
    if (dict[n] !== undefined) return text.match(/^\s*/)[0] + dict[n] + text.match(/\s*$/)[0];
    if (!words) return text;
    return text.replace(re, (m) => dict[m] ?? m).replace(UNITS, (m, n, u) => `${n} ${UNIT_EN[u]}`);
  }
  const noWords = (el) => el && el.closest && el.closest('[translate="no"], input, textarea, code, .code-area');
  function node(n) {
    if (n.nodeType === 3) {
      const p = n.parentElement;
      if (!p || p.closest("script, style")) return;
      const t = tr(n.nodeValue, !noWords(p));
      if (t !== n.nodeValue) n.nodeValue = t;
    } else if (n.nodeType === 1) {
      for (const a of ["placeholder", "title"]) {
        const v = n.getAttribute(a);
        if (v && CY.test(v)) { const t = tr(v); if (t !== v) n.setAttribute(a, t); }
      }
      if (n.tagName === "INPUT" && (n.type === "button" || n.type === "submit") && CY.test(n.value)) n.value = tr(n.value);
      for (const c of n.childNodes) node(c);
    }
  }
  let obs = null;
  function start() {
    if (lang === "ru") return;
    document.documentElement.lang = lang;
    node(document.body);
    if (obs) return;
    obs = new MutationObserver((muts) => {
      for (const m of muts) {
        if (m.type === "characterData") node(m.target);
        else if (m.type === "attributes") node(m.target.nodeType === 1 ? m.target : m.target.parentElement);
        else m.addedNodes.forEach(node);
      }
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ["placeholder", "title"] });
  }
  // dates: the UI asks for ru-RU, English shows en-GB (day first, 24 h)
  for (const fn of ["toLocaleString", "toLocaleDateString", "toLocaleTimeString"]) {
    const orig = Date.prototype[fn];
    Date.prototype[fn] = function (loc, opts) { return orig.call(this, lang !== "ru" && loc === "ru-RU" ? "en-GB" : loc, opts); };
  }
  return {
    get lang() { return lang; },
    tr,
    start,
    /** Returns true when the page has to be reloaded to apply the language. */
    set(l) {
      l = l === "en" ? "en" : "ru";
      try { localStorage.setItem("anty-lang", l); } catch (e) { /* no storage */ }
      if (l === lang) return false;
      if (l === "ru") return true;  // the original texts are gone: reload
      lang = l; start(); return false;
    },
  };
})();
window.I18N = I18N;
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => I18N.start());
else I18N.start();
