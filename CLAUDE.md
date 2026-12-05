# CLAUDE.md: notes for Claude working on RRK Browser

RRK Browser (formerly Anty Detect Browser) is a desktop antidetect browser.
It is a Python app with a pywebview window (HTML/JS UI), and each profile opens in its own Camoufox (Firefox) window or in the Chrome/Edge installed on the PC.
Windows is the main target; macOS (arm64) and Linux (x64, Qt window) are built too.
The owner speaks Russian: answer in Russian, keep UI strings in Russian (English comes from `i18n.js`).

## How the owner wants work done

- Do the work yourself, then commit and push to the working branch **and** to `main` without asking: `git push origin <branch> && git push origin HEAD:main`.
- A release is just a version bump: CI (`.github/workflows/build.yml`) builds Windows, macOS and Linux, and publishes a GitHub release if `v<version>` does not exist yet. After pushing, watch the run and then check `releases/latest` (see "Release" below).
- No code signing: the owner has no certificate. Do not suggest buying one.

## Layout

| Path | What |
|---|---|
| `main.py` | Entry point: single instance, pywebview window, `--selftest` (CI runs it on the built exe/app) |
| `app/__init__.py` | `__version__` |
| `app/api.py` | **Everything the UI calls.** Class `Api` (constructor, callbacks, `_guard` wrapping): each public method is callable from JS as `pywebview.api.<name>()` |
| `app/apimix/` | The `Api` methods by area, one mixin per file: `profiles`, `browser` (launch, rotation, overview, groups, fingerprint check), `automation`, `proxies` (incl. rent), `team` (sync, locks, Telegram), `system`. `common.py` holds the shared imports, constants and helpers |
| `app/stats.py` | Daily counters for the overview (`stats.json`), fed by `storage.EVENT_HOOK` on every journal entry |
| `app/launcher.py` | `Launcher` plus `BrowserSession` (one thread per open profile, Playwright command queue, tab saving, thumbnails, cookies) |
| `app/chromium.py`, `app/chromium_init.js` | Chrome/Edge engine: find the browser, fingerprint (`chromium.json`), launch args, JS patches (navigator, screen, WebGL, canvas/audio noise) |
| `app/fpconfig.py` | Camoufox fingerprint settings (real/noise/manual/off) → Camoufox options |
| `app/storage.py` | `Profile` dataclass and `Profiles` (on disk: `profiles/<id>/profile.json`, in-memory cache), settings, journal, trash, archive skip lists |
| `app/proxy.py`, `app/netinfo.py` | Parse and check proxies; local SOCKS5 auth bridge; IP quality and fingerprint self-check |
| `app/cloudsync.py` | Sync between PCs (shared folder / WebDAV, AES-encrypted), plus `Locks` (a profile is "busy" on another PC) |
| `app/secure.py` | Secrets at rest: DPAPI on Windows, an AES key file on macOS/Linux; the app password |
| `app/scenarios.py`, `human.py`, `scripts.py`, `sync.py`, `warmup.py`, `scheduler.py` | Automation: no-code scenarios, human-like input, Python scripts, synchronizer, warm-up, schedule |
| `app/localapi.py`, `app/telegram.py` | REST API on 127.0.0.1 (token), Telegram bot |
| `app/importer.py`, `cookies.py`, `backup.py`, `updater.py`, `setup.py`, `paths.py`, `windows.py` | Import from other antidetect browsers, cookies, backups, updates, first-run downloads, data dir, window layout (Windows) |
| `app/web/` | UI: `index.html`, `app.js` (all UI logic), `styles.css`, `i18n.js` (RU→EN) |
| `AntyDetectBrowser.spec` | PyInstaller, one spec for all 3 OSes (per-OS pywebview backend) |
| `installer/` | Inno Setup script (Windows), `linux/install.sh` |
| `tests/` | pytest. `conftest.py` points `ANTY_DATA_DIR` and `ANTY_KEY_FILE` at temp folders and fakes fingerprint generation |

## Rules that bite (read before changing code)

- **`Api` attributes:** anything that is not an API method must start with `_`. pywebview walks the public attributes, and walking the native window hangs the app.
- **API method wrapping:** every public `Api` method, including the ones inherited from `app/apimix/`, is wrapped by `_guard` at the bottom of `api.py`, which refuses calls while the app is locked and admin-only calls in operator mode.
  - A new method goes into the mixin of its area. Import what it needs from `.common`; add a new shared import to `common.py` and its `__all__`.
  - Local imports inside mixin methods are `from .. import x` (the mixins live one package down).
  - When you add a method an operator may call, add it to `OPERATOR_ALLOWED`; for profile fields, use `OPERATOR_EDIT`.
  - `_trusted` (thread-local) marks REST API threads.
- **Playwright is not thread-safe.** Everything that touches a browser runs in that profile's `BrowserSession` thread, sent through its command queue (`BrowserSession.command()`, drained by `_drain`; from the API: `_api_command`). Never call Playwright from the API thread.
- **UI version:** `UI_VERSION` in `app/web/app.js` must equal `app/__init__.__version__`, and a test checks it. Bump both.
- **i18n:** UI text is written in Russian. `i18n.js` has the `I18N_EN` dict and translates DOM text automatically (MutationObserver). For every new UI string, add an `"русский": "English"` entry. Use `translate="no"` for user data (names, IPs).
- **`Profile` fields:**
  - A new field needs a default value, or old `profile.json` files fail to load.
  - Fields the UI may change must be in `EDITABLE`; fields allowed while the profile runs go in `LIVE_EDIT`; add a readable name to `FIELD_NAMES` for the journal.
  - When cloning, reset per-instance fields such as `rotated_at`.
- **Caches and lock files** must not go into sync, backups or export: add them to `_SKIP_EXPORT` (folder names) or `_SKIP_FILES` (file names) in `storage.py`.
- **URL filters:** a prefix tuple for `str.startswith` must never contain `""`, which matches everything. That bug broke tab restoring from 0.2 to 1.4.0. Use `launcher._real_url()`.
- **Polling:** `get_state` runs every second for every profile. Keep it memory-only: no disk access, no `asdict`.
- **Secrets:**
  - Proxies, passwords, TOTP keys and the API token are encrypted on disk via `secure.py`. Do not write them in plain text.
  - In operator mode, `_profile_json` masks them.
- **Paths:** use `app.paths` (data dir from `ANTY_DATA_DIR` or the OS-specific folder). No hardcoded `%APPDATA%`.

## Tests and checks

```bash
python -m pytest -q tests
```

```bash
ruff check app tests
```

- All tests must pass; CI runs them on all three OSes before building.
- `tests/test_chromium_engine.py` launches a real headless Chrome when one is installed. On Linux as root, Chrome runs without its sandbox; `chromium_sandbox` handles that.
- For UI checks without the native window, open `app/web/index.html` in Playwright Chromium:
  - expose `window.pywebview.api` through `page.expose_function` and call the real `Api` object;
  - run with `ANTY_DATA_DIR=<temp dir>` so real data is never touched.
- Screenshots for the README go in `docs/screenshots/`.

## Release

1. Add a `## x.y.z` section at the top of `CHANGELOG.md`, in Russian and for users (what changed for them, not internals).
2. Bump `__version__` in `app/__init__.py` and `UI_VERSION` in `app/web/app.js`.
3. Commit, then push to the branch and to `main`.
4. Watch CI until it finishes:
   ```bash
   gh api "repos/LarvaExpiate1/Anty-Detect-Browser/actions/runs?branch=main&per_page=1" --jq '.workflow_runs[0] | "\(.head_sha[0:7]) \(.status) \(.conclusion)"'
   ```
5. Check the release:
   ```bash
   gh api repos/LarvaExpiate1/Anty-Detect-Browser/releases/latest --jq '.tag_name, (.assets[].name)'
   ```
   It should have 3 assets: `RRK-Browser-Setup-x.y.z.exe`, `RRK-Browser-macOS-arm64-x.y.z.zip`, `RRK-Browser-Linux-x64-x.y.z.tar.gz`.
6. Update the README when a feature is user-visible.

## What exists now (1.5.1)

- **Profiles:**
  - folders, tags, colors, statuses, notes, custom fields, templates, trash, journal (with author and PC);
  - bulk create and bulk edit;
  - import from Dolphin/AdsPower/GoLogin/Multilogin/Octo and any CSV/XLSX/JSON;
  - cookies at creation and editing.
- **Engines:** Camoufox (Firefox, deep spoofing) or the installed Chrome/Edge (JS/CDP-level spoofing).
  - Chrome/Edge: Playwright's test switches that cause warning bars are dropped (`IGNORED_DEFAULT_ARGS` in `chromium.py`); check with `--disable-infobars` removed, since that flag hides bars only in Chrome for Testing. Our own `args` must not add flags Chrome calls unsupported either (e.g. `--disable-blink-features=AutomationControlled`): `navigator.webdriver` is hidden in `chromium_init.js`.
  - Profiles without a start page open `default_start_url` from settings (google.com by default).
- **UI:** works down to 800×520; under 1100 px wide the sidebar collapses to icons (`styles.css`, section 1.4.2).
- **Proxies:**
  - HTTP/SOCKS5 with auth (local bridge), checking, IP quality, history, traffic;
  - change-IP URL; rotation from a pool by time or per launch.
- **Automation:** scenarios (no code, recorder, human mode), Python scripts, synchronizer, warm-up, scheduler, REST API, Telegram bot.
- **Overview page:** launches, errors, traffic and bans per day (from `stats.py` counters, recount with the refresh button); live window thumbnails.
- **Quick search** (`Ctrl+K`, `app.js` section 1.5): profiles and commands.
- **Window groups:** `window_groups` setting; each session knows its Playwright driver pid (`BrowserSession.driver_pid`), `windows.main_window(pid)` finds that profile's window (Camoufox and Chrome/Edge). Layout on Windows only.
- **Proxy rent:** `price`, `currency`, `expires` on saved proxies; `_rent_loop` reminds through Telegram (`proxy` notifications) a day before.
- **Fingerprint check:** rows carry `how` (advice) and `fix` (`timezone`, `webrtc`, `locale:xx-YY`, `regenerate`), applied by `fp_fix`.
- **Team work:**
  - sync between PCs (folder/WebDAV, encrypted);
  - a lock so one profile is not open on two PCs;
  - operator mode with an admin password.
- **Security and maintenance:** app password, encrypted secrets, automatic backups, auto-update, English UI, light theme.

## Ideas for next steps and known weak spots

- **Big files:** `app.js` (~2800 lines) still does all UI logic; it could be split into ES modules by page (loaded as plain scripts, no bundler).
- **Search engine for Chrome/Edge:** not done on purpose. Chrome keeps the default search engine in protected preferences (signed per machine on Windows/macOS); editing `Preferences` makes Chrome reset it and show a warning. Policies would change the user's own Chrome too.
- **Cookies of a stopped Chromium profile:** exporting them works only while it runs (Chrome encrypts the cookie database).
- **Window groups:** `driver_pid` reads a private Playwright attribute (`_impl_obj._connection._transport._proc`); if a Playwright update breaks it, groups still launch but cannot place windows.
- **Builds:** there is no macOS Intel (x86_64) build and no code signing (Windows SmartScreen and macOS Gatekeeper warn on first start; the README shows `xattr -cr` for macOS).
- **Leftover ruff warnings** (style only): `zip()` without `strict`, `subprocess.run` without `check`, a mutable class default in `storage.py`.
