# ChatGPT Computer Use

A cross-platform desktop application that runs a local Python computer-control
bridge and exposes it — securely and on demand — through a Cloudflare Tunnel, so
that an **authorized** external AI client (such as ChatGPT) can interact with
your computer through a permissioned HTTP API.

> **This application does NOT start at system boot or login.** It runs only when
> you manually launch it, and it stops all services when you close it. There is
> no LaunchAgent, no Windows Startup entry, no registry Run key, no scheduled
> task, and no background daemon.

> **About the word "Universe":** it refers only to the *universal-architecture*
> build (macOS Universal 2). It is **not** the product name and never appears in
> the UI, window title, or branding. The product is **ChatGPT Computer Use**.

---

## Overview

The app packages a GUI, a FastAPI server, a permission system, token
authentication, file/process/system services, a Cloudflare Tunnel manager, and
an audit logger into a single desktop application. The bundled build contains
its own Python runtime — end users do **not** need to install Python, pip,
FastAPI, Uvicorn, or PySide6.

## Architecture

```
                    External AI Client
                           │  HTTPS
                           ▼
                 Cloudflare Tunnel
                           │
                           ▼
                 Local HTTP API  (127.0.0.1:8765)
                           │
                           ▼
                 ChatGPT Computer Use
                           │
         ┌─────────────────┼─────────────────┐
         ▼                 ▼                 ▼
     File System       Processes          System
```

The local API binds to `127.0.0.1` by default — never `0.0.0.0`. The Cloudflare
Tunnel is the only path from the outside world, and every request through it
must present a valid bearer token.

## Features

- Modern PySide6 GUI: Dashboard, Files, Processes, Cloudflare Tunnel,
  Permissions, Security, Logs, Settings.
- System tray / menu-bar control (only while the app is running).
- FastAPI local API with OpenAPI docs at `/api/docs` and `/api/redoc`.
- Cryptographically secure API token, stored in the OS credential store.
- Allow-listed directories with hardened path validation.
- Per-operation permission flags (read/write/delete/process control).
- Quick Tunnel and Named Tunnel support, with live public-URL detection.
- One-click **Pause Remote Access** on the dashboard and in the tray.
- Audit log of every remote operation (never logs secrets).
- Light / Dark / System theme.
- Automatic update checks against GitHub Releases.

## Security

Security takes priority over convenience. The app:

- **Never** hard-codes tokens or Cloudflare credentials.
- **Never** commits secrets to git (`.token`, `.env` are git-ignored; the token
  lives in the OS credential store).
- **Never** exposes the whole filesystem — only your allow-listed directories.
- **Never** exposes arbitrary shell execution. There is no `/api/exec`, and
  `subprocess` is never called with `shell=True` on user input.
- **Never** listens on `0.0.0.0` by default.
- **Never** starts at boot or login.
- Enforces authentication, authorization, filesystem permissions, operation
  permissions, audit logging, and protection of critical system processes.

### Path security

Every filesystem request is normalized, resolved with symlinks followed
(including the nearest existing parent for not-yet-existing targets), and
compared against the resolved allowed roots using real `Path` containment — not
string prefix checks. Traversal (`../`), absolute-path bypass, symlink escape,
and similar-prefix sibling directories are all rejected.

## Installation

### macOS
Download and double-click **`ChatGPT Computer Use.app`** (Universal 2 — runs on
both Intel and Apple Silicon). No Terminal required.

### Windows
Download and double-click **`ChatGPT Computer Use x64.exe`** (64-bit) or
**`ChatGPT Computer Use x86.exe`** (32-bit). No Python installation required.

## Cloudflare Tunnel

The app manages `cloudflared` **after you launch it** — never before.

At startup it probes for `cloudflared` on `PATH` and common locations
(`/opt/homebrew/bin`, `/usr/local/bin` on macOS; PATH and the app directory on
Windows). If it is missing, the Tunnel page shows install instructions.

### Quick Tunnel
Runs `cloudflared tunnel --url http://127.0.0.1:8765`, captures its output,
detects the generated `https://<random>.trycloudflare.com` URL, and displays it
with a **Copy URL** button. Disconnects are detected and the tunnel can be
restarted. The URL is never hard-coded.

### Named Tunnel
Configure a Cloudflare Named Tunnel (name + credentials file path) on the Tunnel
page. Credentials are stored locally in your config and are never uploaded to any
third-party server by this application.

## Permissions

Add the directories the remote client may access on the **Permissions** page.
Nothing outside those roots is ever reachable. Operation flags on the
**Security** page control what is allowed:

| Setting                       | Default |
|-------------------------------|---------|
| Require API Token             | ON      |
| Allow Remote File Read        | ON      |
| Allow Remote File Write       | ON      |
| Allow Remote File Delete      | OFF     |
| Allow Remote Process Control  | OFF     |
| Allow Remote Shell            | OFF (not available in V1) |

## API

Base URL: `http://127.0.0.1:8765`. Every request requires
`Authorization: Bearer <TOKEN>`.

| Method | Path                   | Description                    |
|--------|------------------------|--------------------------------|
| GET    | `/api/status`          | Agent / server / tunnel status |
| GET    | `/api/system/info`     | System information             |
| GET    | `/api/files/list`      | List a directory               |
| GET    | `/api/files/read`      | Read a text file               |
| POST   | `/api/files/write`     | Write (create/overwrite/append)|
| POST   | `/api/files/copy`      | Copy                           |
| POST   | `/api/files/move`      | Move / rename                  |
| POST   | `/api/files/mkdir`     | Create directory               |
| DELETE | `/api/files/delete`    | Delete (off by default)        |
| GET    | `/api/processes`       | List processes                 |
| POST   | `/api/processes/start` | Start a process (off by default) |
| POST   | `/api/processes/stop`  | Stop a process (off by default)  |

Docs (also authenticated): `/api/docs`, `/api/redoc`.

Errors use a consistent shape and never leak tracebacks:
```json
{ "success": false, "error": { "code": "PATH_NOT_ALLOWED",
  "message": "The requested path is outside the allowed directories." } }
```

Future architecture reserves (not implemented in V1):
`/api/screenshot`, `/api/computer/mouse`, `/api/computer/keyboard`,
`/api/computer/clipboard`.

## Connecting ChatGPT

ChatGPT talks to the app through a **Custom GPT Action** (requires ChatGPT Plus).
The app already serves an OpenAPI schema that advertises your live tunnel URL and
bearer authentication, so setup is:

1. **Launch the app.** Copy the **Public URL** (Dashboard) and your **token**
   (Security → Copy Token). Add the directories ChatGPT may touch on the
   **Permissions** page.
2. In ChatGPT, go to **Explore GPTs → Create → Configure → Create new action**.
3. Under **Schema**, click **Import from URL** and paste
   `https://<your-id>.trycloudflare.com/api/openapi.json`
   (or open that URL, copy the JSON, and paste it in). The imported schema
   already contains your public URL as the server.
4. Under **Authentication**, choose **API Key**, Auth Type **Bearer**, and paste
   the token from step 1.
5. Save. The GPT can now call `getStatus`, `listFiles`, `readFile`,
   `writeFile`, etc. Ask it e.g. *"list the files in my allowed folder"*.

Security reminders: keep **Allow Remote File Delete / Process Control** off unless
you need them; use **Pause Remote Access** on the dashboard to cut ChatGPT off
instantly; the token is the only thing standing between the public URL and your
allow-listed folders, so treat it like a password and regenerate it (Security →
Regenerate Token) if it leaks.

> The public `trycloudflare.com` URL is reachable by anyone who has it — the
> bearer token is what authorizes access. Quick Tunnel URLs are also ephemeral;
> for a stable address configure a **Named Tunnel**.

## Development

```bash
pip install -r requirements.txt
python -m app.main
```

This launches the GUI and (per your config) the API and Cloudflare Tunnel.
Configuration and logs live in your per-user app-data directory; the shipped
defaults are in `config/default_config.json`.

## Testing

```bash
pip install pytest
python -m pytest
```

Covers authentication, invalid tokens, file operations, path traversal, symlink
escape, similar/nested paths, permission denial, process listing, remote-pause
enforcement, config loading, token storage, and public-URL detection.

## Building

- macOS Universal 2: `scripts/build_macos.sh` → `dist/ChatGPT Computer Use.app`
- Windows x64: `scripts/build_windows_x64.ps1` (run under 64-bit Python)
- Windows x86: `scripts/build_windows_x86.ps1` (run under 32-bit Python) — see note below

The shared PyInstaller spec (`packaging/chatgpt_computer_use.spec`) is the single
source of truth; build scripts pass the app name and target architecture via
environment variables (`CCU_APP_NAME`, `CCU_TARGET_ARCH`) rather than makespec
CLI flags, which PyInstaller rejects alongside a `.spec` file.

The macOS Universal 2 build is produced by building **each architecture slice
natively** (arm64 and x86_64) so pip installs that arch's native wheels — this
avoids the "not a fat binary" failure you get when forcing
`target_arch=universal2` against single-arch wheels such as `pydantic_core` —
then `lipo`-merging the two `.app` bundles with
`scripts/merge_macos_universal.sh`. In CI both slices build on one Apple Silicon runner (`macos-14`) using a
universal2 Python plus Rosetta 2, then merge — avoiding the scarce Intel runners. Locally, `scripts/build_macos.sh` does the same using a per-arch
virtualenv (requires a universal2 Python so both `arch -arm64` and
`arch -x86_64` work).

> **Windows 32-bit (x86) note:** PySide6 does **not** publish 32-bit wheels, so
> `pip install PySide6` fails under 32-bit Python and a stock x86 build is not
> possible. The release CI therefore builds macOS Universal 2 and Windows x64
> only. The x86 script is kept for completeness but would require building
> PySide6/Qt from source for win32.

## Code signing

**macOS is always signed; Windows is not signed.**

macOS: the merged Universal 2 app is **ad-hoc signed** by default
(`codesign --sign -`, no certificate needed). This is **required** — `lipo`
merging invalidates the per-binary signatures, and an unsigned arm64 app is
killed by the OS on Apple Silicon (it won't even open). Ad-hoc signing makes it
launch; it is not trusted by Gatekeeper, so on first run the user right-clicks →
**Open** (or runs `xattr -dr com.apple.quarantine "ChatGPT Computer Use.app"`).

To get a no-prompt, double-click experience, provide an Apple Developer
certificate as GitHub **repository secrets** — `scripts/sign_macos.sh` then does a
full Developer ID sign + notarize instead of the ad-hoc fallback:

**macOS** (optional; requires an Apple Developer account, $99/yr):

| Secret | Meaning |
|--------|---------|
| `MACOS_CERTIFICATE` | base64 of your Developer ID Application `.p12` |
| `MACOS_CERTIFICATE_PWD` | password for that `.p12` |
| `MACOS_SIGN_IDENTITY` | e.g. `Developer ID Application: Name (TEAMID)` |
| `MACOS_NOTARY_APPLE_ID` | Apple ID email (for notarization) |
| `MACOS_NOTARY_PASSWORD` | app-specific password |
| `MACOS_NOTARY_TEAM_ID` | 10-character team id |

(Provide just the first three to sign without notarizing; add the notary three to
fully clear Gatekeeper.)

**Windows:** executables are shipped **unsigned**. On first launch SmartScreen
shows an "unknown publisher" prompt — click **More info → Run anyway**.

## Automatic updates

On launch (opt-out via **Settings → Updates**, and on demand from Settings or the
tray menu) the app queries the release marked **Latest** in the configured
repository's GitHub Releases. If that release's tag differs from the running
version, an update is offered — the rule is simply "is the Latest release
something other than what I'm running", not a semantic-version comparison. It
then shows the release notes and offers to open the release page or download the
archive built for your platform to your Downloads folder.

For safety the app **never silently replaces its own signed binary** — you install
the update yourself. The release archives are produced automatically by the
`Build & Package Release` GitHub Actions workflow whenever a Release is published.

## Troubleshooting

- **cloudflared not found** — install it (`brew install cloudflared`, or download
  `cloudflared.exe` on Windows) and it will be detected on the Tunnel page.
- **No public URL** — the Quick Tunnel needs a few seconds; watch the Tunnel page
  or Logs. Restart the tunnel if it disconnected.
- **401 Unauthorized** — the client must send the current bearer token; copy it
  from the Security page.
- **PATH_NOT_ALLOWED** — add the directory on the Permissions page first.
- **Orphaned cloudflared** — the app terminates `cloudflared` on exit; if you
  force-kill the app, stop any stray process manually.

## License

MIT.
