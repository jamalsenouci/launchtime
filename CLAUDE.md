# LaunchTime

## Project Overview

LaunchTime is a macOS launchd agent dashboard — a two-file Python + HTML app with zero dependencies.

## Architecture

- `server.py` — Python 3 HTTP server using only stdlib (`http.server`, `plistlib`, `subprocess`, `json`). Wraps `launchctl` commands and reads plist files from `~/Library/LaunchAgents`.
- `index.html` — Single-page frontend with inline CSS and vanilla JS. Dark theme, no frameworks.

## Running

```bash
python3 server.py          # http://127.0.0.1:7700
PORT=8080 python3 server.py  # custom port
```

## Key Patterns

- **No dependencies** — stdlib only on the backend, no npm/bundler on the frontend.
- **Single-file UI** — all CSS and JS is inline in `index.html`.
- **RESTful API** — GET for reads, POST with JSON body for mutations. All responses are JSON.
- **Path safety** — log file reads are restricted to `/tmp/` and the user's home directory.
- **HTML escaping** — the `esc()` function is used for all user-facing strings to prevent XSS.

## Code Conventions

- Python: PEP 8 style, functions over classes where possible.
- Frontend: camelCase for JS, CSS custom properties for theming.
- Keep it minimal — avoid adding dependencies or build steps.
