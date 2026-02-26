# LaunchTime

A lightweight web dashboard for managing macOS launchd agents. View, load, unload, run, and delete your `~/Library/LaunchAgents` from a clean dark UI — no dependencies required.

![Python 3](https://img.shields.io/badge/python-3-blue) ![macOS](https://img.shields.io/badge/platform-macOS-lightgrey) ![Zero Dependencies](https://img.shields.io/badge/dependencies-0-green)

## Features

- List all user launch agents with live status (loaded / unloaded / error)
- Load, unload, and run agents on demand
- View stdout/stderr logs in a modal viewer
- Delete agents with confirmation
- Human-readable schedules (e.g. "Mon 9:00 AM", "Every 5m")
- Auto-refreshes every 15 seconds
- Dark theme with status indicators

## Quick Start

```bash
python3 server.py
```

Open [http://127.0.0.1:7700](http://127.0.0.1:7700) in your browser.

### Configuration

| Variable | Default       | Description        |
|----------|---------------|--------------------|
| `PORT`   | `7700`        | Server port        |
| `HOST`   | `127.0.0.1`   | Bind address       |

```bash
PORT=8080 python3 server.py
```

## How It Works

LaunchTime is two files:

- **`server.py`** — A Python HTTP server that wraps `launchctl` and reads plist files from `~/Library/LaunchAgents`. Exposes a JSON API for listing agents, loading/unloading, running, deleting, and tailing logs.
- **`index.html`** — A single-page frontend (vanilla HTML/CSS/JS) that consumes the API and renders the dashboard.

### API Endpoints

| Method | Path           | Description              |
|--------|----------------|--------------------------|
| GET    | `/`            | Serve the dashboard UI   |
| GET    | `/api/agents`  | List all agents + status |
| GET    | `/api/logs`    | Tail a log file          |
| POST   | `/api/load`    | Load an agent            |
| POST   | `/api/unload`  | Unload an agent          |
| POST   | `/api/run`     | Start an agent           |
| POST   | `/api/delete`  | Delete an agent          |

## Requirements

- macOS (uses `launchctl` and `~/Library/LaunchAgents`)
- Python 3.6+
- No third-party packages

## License

MIT
