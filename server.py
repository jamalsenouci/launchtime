#!/usr/bin/env python3
"""LaunchTime — lightweight launchd agent dashboard."""

import http.server
import json
import os
import plistlib
import re
import subprocess
import urllib.parse
from datetime import datetime
from pathlib import Path

AGENTS_DIR = Path.home() / "Library" / "LaunchAgents"
PORT = int(os.environ.get("PORT", 7700))
HOST = os.environ.get("HOST", "127.0.0.1")


def get_loaded_agents():
    """Return set of currently loaded agent labels."""
    try:
        out = subprocess.check_output(["launchctl", "list"], text=True)
        labels = set()
        for line in out.strip().split("\n")[1:]:  # skip header
            parts = line.split("\t")
            if len(parts) >= 3:
                labels.add(parts[2])
        return labels
    except Exception:
        return set()


def get_last_exit_status(label):
    """Get last exit status for a loaded agent."""
    try:
        out = subprocess.check_output(["launchctl", "list"], text=True)
        for line in out.strip().split("\n")[1:]:
            parts = line.split("\t")
            if len(parts) >= 3 and parts[2] == label:
                status = parts[1]
                return int(status) if status != "-" else None
        return None
    except Exception:
        return None


def parse_schedule(plist_data):
    """Convert StartCalendarInterval to human-readable schedule."""
    interval = plist_data.get("StartCalendarInterval")
    if not interval:
        if plist_data.get("StartInterval"):
            secs = plist_data["StartInterval"]
            if secs < 60:
                return f"Every {secs}s"
            if secs < 3600:
                return f"Every {secs // 60}m"
            return f"Every {secs // 3600}h"
        return "Manual"

    def fmt_one(d):
        days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
        parts = []
        if "Weekday" in d:
            wd = d["Weekday"]
            parts.append(days[wd] if 0 <= wd < 7 else f"Day {wd}")
        if "Hour" in d and "Minute" in d:
            h, m = d["Hour"], d["Minute"]
            ampm = "AM" if h < 12 else "PM"
            h12 = h % 12 or 12
            parts.append(f"{h12}:{m:02d} {ampm}")
        elif "Hour" in d:
            h = d["Hour"]
            ampm = "AM" if h < 12 else "PM"
            h12 = h % 12 or 12
            parts.append(f"{h12}:00 {ampm}")
        return " ".join(parts) if parts else "Unknown"

    if isinstance(interval, list):
        return ", ".join(fmt_one(d) for d in interval)
    return fmt_one(interval)


def get_log_tail(path, lines=30):
    """Return last N lines of a log file."""
    if not path or not os.path.exists(path):
        return None
    try:
        out = subprocess.check_output(["tail", f"-{lines}", path], text=True)
        return out
    except Exception:
        return None


def list_agents():
    """List all user launch agents with status."""
    loaded = get_loaded_agents()
    agents = []
    for plist_path in sorted(AGENTS_DIR.glob("*.plist")):
        try:
            with open(plist_path, "rb") as f:
                data = plistlib.load(f)
        except Exception:
            continue

        label = data.get("Label", plist_path.stem)
        is_loaded = label in loaded
        exit_status = get_last_exit_status(label) if is_loaded else None
        program = data.get("Program", "")
        args = data.get("ProgramArguments", [])
        command = program or (" ".join(args) if args else "—")
        stdout_log = data.get("StandardOutPath", "")
        stderr_log = data.get("StandardErrorPath", "")

        agents.append({
            "label": label,
            "file": plist_path.name,
            "path": str(plist_path),
            "loaded": is_loaded,
            "exit_status": exit_status,
            "schedule": parse_schedule(data),
            "command": command,
            "stdout_log": stdout_log,
            "stderr_log": stderr_log,
            "disabled": data.get("Disabled", False),
        })
    return agents


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # quiet

    def _json(self, data, status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def _html(self):
        html_path = Path(__file__).parent / "index.html"
        body = html_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            return self._html()
        if parsed.path == "/api/agents":
            return self._json(list_agents())
        if parsed.path == "/api/logs":
            qs = urllib.parse.parse_qs(parsed.query)
            path = qs.get("path", [None])[0]
            lines = int(qs.get("lines", [50])[0])
            if not path:
                return self._json({"error": "path required"}, 400)
            # Safety: only allow reading from /tmp or user home
            if not (path.startswith("/tmp/") or path.startswith(str(Path.home()))):
                return self._json({"error": "forbidden path"}, 403)
            tail = get_log_tail(path, lines)
            return self._json({"path": path, "content": tail})
        self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length)) if length else {}
        label = body.get("label", "")
        plist = AGENTS_DIR / f"{label}.plist"

        if parsed.path == "/api/load":
            if not plist.exists():
                return self._json({"error": "plist not found"}, 404)
            try:
                subprocess.check_output(["launchctl", "load", str(plist)], stderr=subprocess.STDOUT, text=True)
                return self._json({"ok": True})
            except subprocess.CalledProcessError as e:
                return self._json({"error": e.output.strip()}, 500)

        if parsed.path == "/api/unload":
            if not plist.exists():
                return self._json({"error": "plist not found"}, 404)
            try:
                subprocess.check_output(["launchctl", "unload", str(plist)], stderr=subprocess.STDOUT, text=True)
                return self._json({"ok": True})
            except subprocess.CalledProcessError as e:
                return self._json({"error": e.output.strip()}, 500)

        if parsed.path == "/api/run":
            if not label:
                return self._json({"error": "label required"}, 400)
            try:
                subprocess.check_output(["launchctl", "start", label], stderr=subprocess.STDOUT, text=True)
                return self._json({"ok": True})
            except subprocess.CalledProcessError as e:
                return self._json({"error": e.output.strip()}, 500)

        if parsed.path == "/api/delete":
            if not plist.exists():
                return self._json({"error": "plist not found"}, 404)
            # Unload first if loaded
            try:
                subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
            except Exception:
                pass
            plist.unlink()
            return self._json({"ok": True})

        self.send_error(404)


if __name__ == "__main__":
    server = http.server.HTTPServer((HOST, PORT), Handler)
    print(f"LaunchTime running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
