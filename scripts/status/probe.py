#!/usr/bin/env python3
"""Probe RustDesk services and write a static status.json for /status/.

Runs as `www` from a systemd timer every minute. Keeps 7 days of samples in
SQLite so the page can render a heartbeat history and 24h uptime.
"""
import json
import os
import socket
import sqlite3
import ssl
import subprocess
import time
from pathlib import Path
from urllib.request import Request, urlopen

BASE = Path("/opt/rd-status")
OUT = Path("/www/wwwroot/rust.prokop.pp.ua/status/status.json")
DB = BASE / "history.db"
DOMAIN = "rust.prokop.pp.ua"
EXPECT_IP = "132.145.56.233"
SAMPLE_KEEP = 7 * 24 * 3600
SHOW_POINTS = 60


def now() -> int:
    return int(time.time())


def check_tcp(host: str, port: int):
    started = time.monotonic()
    with socket.create_connection((host, port), timeout=4):
        pass
    return int((time.monotonic() - started) * 1000), True, f"{host}:{port}"


def check_http(url: str):
    started = time.monotonic()
    ctx = ssl.create_default_context()
    req = Request(url, headers={"User-Agent": "rd-status/1.0"})
    with urlopen(req, timeout=10, context=ctx) as resp:
        resp.read(2048)
        ok = 200 <= resp.status < 400
        return int((time.monotonic() - started) * 1000), ok, f"HTTP {resp.status}"


def check_dns():
    started = time.monotonic()
    infos = socket.getaddrinfo(DOMAIN, None, proto=socket.IPPROTO_TCP)
    addrs = sorted({info[4][0] for info in infos})
    return int((time.monotonic() - started) * 1000), EXPECT_IP in addrs, ", ".join(addrs)


def check_unit(unit: str):
    try:
        out = subprocess.run(
            ["systemctl", "is-active", unit],
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
        return 0, out == "active", out or "unknown"
    except Exception as exc:  # noqa: BLE001
        return 0, False, str(exc)[:120]


def check_disk():
    st = os.statvfs("/")
    free_pct = st.f_bavail * 100.0 / st.f_blocks
    return 0, free_pct >= 10, f"{free_pct:.1f}% вільно"


CHECKS = [
    ("id", "ID-сервер · 21116", lambda: check_tcp("127.0.0.1", 21116)),
    ("relay", "Relay · 21117", lambda: check_tcp("127.0.0.1", 21117)),
    ("web", "Web-клієнт", lambda: check_http(f"https://{DOMAIN}/web/")),
    ("downloads", "Сторінка завантажень", lambda: check_http(f"https://{DOMAIN}/distrib/")),
    ("hbbs", "Служба hbbs", lambda: check_unit("rustdesk-hbbs")),
    ("hbbr", "Служба hbbr", lambda: check_unit("rustdesk-hbbr")),
    ("dns", "DNS-запис", check_dns),
    ("disk", "Місце на диску", check_disk),
]


def host_info() -> dict:
    info = {"uptime": None, "load": None, "mem_used": None, "mem_total": None,
            "disk_used": None, "disk_total": None}
    try:
        with open("/proc/uptime", encoding="utf-8") as fh:
            info["uptime"] = int(float(fh.read().split()[0]))
    except OSError:
        pass
    try:
        info["load"] = [round(x, 2) for x in os.getloadavg()]
    except OSError:
        pass
    try:
        mem = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                key, _, rest = line.partition(":")
                mem[key] = int(rest.split()[0]) * 1024
        info["mem_total"] = mem.get("MemTotal")
        if mem.get("MemTotal") and mem.get("MemAvailable") is not None:
            info["mem_used"] = mem["MemTotal"] - mem["MemAvailable"]
    except (OSError, ValueError):
        pass
    try:
        st = os.statvfs("/")
        info["disk_total"] = st.f_blocks * st.f_frsize
        info["disk_used"] = (st.f_blocks - st.f_bavail) * st.f_frsize
    except OSError:
        pass
    return info


def main() -> int:
    DB.parent.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute(
        "CREATE TABLE IF NOT EXISTS samples ("
        "id TEXT NOT NULL, ts INTEGER NOT NULL, ok INTEGER NOT NULL, "
        "ms INTEGER NOT NULL, detail TEXT)"
    )
    ts = now()
    checks = []
    for ident, name, fn in CHECKS:
        try:
            ms, ok, detail = fn()
        except Exception as exc:  # noqa: BLE001
            ms, ok, detail = 0, False, str(exc)[:120]
        con.execute(
            "INSERT INTO samples (id, ts, ok, ms, detail) VALUES (?, ?, ?, ?, ?)",
            (ident, ts, 1 if ok else 0, int(ms), detail),
        )
        hist = con.execute(
            "SELECT ok, ms FROM samples WHERE id = ? AND ts > ? "
            "ORDER BY ts DESC LIMIT ?",
            (ident, ts - 86400, SHOW_POINTS),
        ).fetchall()
        hist.reverse()
        day = con.execute(
            "SELECT COUNT(*), SUM(ok) FROM samples WHERE id = ? AND ts > ?",
            (ident, ts - 86400),
        ).fetchone()
        uptime24 = round(day[1] * 100.0 / day[0], 2) if day[0] and day[1] is not None else None
        checks.append({
            "id": ident,
            "name": name,
            "ok": ok,
            "ms": int(ms),
            "detail": detail,
            "uptime24": uptime24,
            "history": [[int(o), int(m)] for o, m in hist],
        })
    con.execute("DELETE FROM samples WHERE ts < ?", (ts - SAMPLE_KEEP,))
    con.commit()
    con.close()

    payload = {"updated": ts, "host": host_info(), "checks": checks}
    tmp = OUT.with_name("status.json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
