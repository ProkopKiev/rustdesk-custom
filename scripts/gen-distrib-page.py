#!/usr/bin/env python3
"""Generate the /distrib/ landing page for the custom RustDesk build."""
import html
import os
import sys

VERSION = "1.4.9"
BUILD_DATE = "2026-12-08"

# name -> (size in bytes, sha256)
FILES = {
    "rustdesk-1.4.9-x86_64.msi": (24776546, "9407b38cf7ff1a494785532d30e691cb96e671ea2f8a5dd7f222b7f45285c43c"),
    "rustdesk-1.4.9-x86_64.exe": (24344064, "3980b3492b839e322e9deadf96169c7ec80fe0613ae405eb2b4d537f1047a5a2"),
    "rustdesk-1.4.9-aarch64.msi": (22859725, "3574ad2f678b7a2fc7b1e57b4a0e24028b75cc934f5d081ee1fa737863df64e5"),
    "rustdesk-1.4.9-aarch64.exe": (22296576, "ac8db104c28bf5d3effc0508eb8982ea0f744298971ac0deadbf39b7748e1ae8"),
    "rustdesk-1.4.9-x86_64-x86_64.dmg": (32245580, "bf9c9cf601ec30893111e40904aa8c6503ff3469091f2698fc101706e35af6d2"),
    "rustdesk-1.4.9-aarch64-aarch64.dmg": (25833702, "9a65061078e5e5aa8be7fc20c74ef2d1e66da510cdcac684d224ebe86bc29045"),
    "rustdesk-1.4.9-x86_64.deb": (23380652, "9bf9c14a91d0b0649d8b37f127de9cd0c08799b962f5e11318d6766a10773484"),
    "rustdesk-1.4.9-0.x86_64.rpm": (31546400, "c52b911bc77a0a3637eb6b84f53ad67b2f5f3ee9e20b6406d4954745c504b3b4"),
    "rustdesk-1.4.9-0.x86_64-suse.rpm": (31546411, "09b9e9dbf949a5fcb65bc49ee09eeb6851d34b50f5f26e71734619b672db1308"),
    "rustdesk-1.4.9-0-x86_64.pkg.tar.zst": (25242764, "704aaeafa20e44b6772467299640bef05883db80c4e6457542ea16e7394e37c5"),
    "rustdesk-1.4.9-x86_64.AppImage": (85584376, "476378175263634bef90d4cd534776f57bfc3c65714a780f4dead626f01d7a8a"),
    "rustdesk-1.4.9-aarch64.deb": (21690092, "e76ac214fb0eff7e48435deaad72520748e50dcd61c70b2f8bae8552dd175f9f"),
    "rustdesk-1.4.9-0.aarch64.rpm": (30778827, "c78488ecdccbfac4c342dc05ba244b76a8b53483f23229a4f76e6ab7e8cdbe16"),
    "rustdesk-1.4.9-0.aarch64-suse.rpm": (30778833, "61f6bb0ac40a91894d81e7f0b742d4dda9a644769938bacf511cce526e12a717"),
    "rustdesk-1.4.9-aarch64.AppImage": (82655752, "ad96afcba0ac8a05990c4eacd00a1ce6ddb9235b24dce39d930b5156184b4d07"),
    "rustdesk-1.4.9-universal.apk": (71566472, "e991a550c47f29a95d16379f90ec9c096680ef69d094f05761be39b9b8657d0a"),
    "rustdesk-1.4.9-aarch64.apk": (26854607, "a239d7bb9c2ee0d7a977ad77c8fb34f76fa54d56e05a517fc8edb194afa036ac"),
    "rustdesk-1.4.9-armv7.apk": (25466611, "6d0914ff1d6e34515518d2259668cb47f6e110a80363f316f350209c10b0573f"),
    "rustdesk-1.4.9-x86_64.apk": (26274131, "e3a5477403692cab76bf9b09dbf56b612c09b794faafac4eba91c957dce6054d"),
}

SERVER = "rust.prokop.pp.ua"
RELAY = "132.145.56.233:21117"
PUBKEY = "4cAMV9ADZnJIwxJ2PdU4J7mvXxc+SP+fTfrfQERgzKA="


def size(name: str) -> str:
    n = FILES[name][0]
    return f"{n / 1024 / 1024:.1f} MB"


def href(name: str) -> str:
    return "/distrib/" + name


def row(name: str, desc: str, cmd: str = "", badge: str = "") -> str:
    b = f'<span class="badge">{badge}</span>' if badge else ""
    c = f'<code>{html.escape(cmd)}</code>' if cmd else ""
    return (
        "      <tr>"
        f'<td><a href="{href(name)}" download>{html.escape(name)}</a>{b}'
        f'<div class="desc">{desc}</div>{c}</td>'
        f'<td class="size">{size(name)}</td>'
        f'<td class="dl"><a class="btn-sm" href="{href(name)}" download>Завантажити</a></td>'
        "</tr>\n"
    )


CSS = """
:root{color-scheme:dark;--bg:#0a0f1e;--card:#121a2e;--fg:#e5e7eb;--muted:#94a3b8;--line:#243049;--accent:#60a5fa;--accent-2:#3b82f6;--ok:#34d399;--warn:#fbbf24;--warn-bg:#2a2113;--code:#070b14;--code-fg:#e2e8f0}
:root[data-theme="light"]{color-scheme:light;--bg:#f6f7f9;--card:#fff;--fg:#111827;--muted:#6b7280;--line:#e5e7eb;--accent:#2563eb;--accent-2:#1d4ed8;--ok:#059669;--warn:#b45309;--warn-bg:#fffbeb;--code:#0f172a;--code-fg:#e2e8f0}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);background-image:radial-gradient(900px 480px at 12% -12%,rgba(96,165,250,.10),transparent 62%);background-repeat:no-repeat;color:var(--fg);font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1060px;margin:0 auto;padding:32px 20px 64px}
header.hero{padding:8px 0 24px;position:relative}
.theme-toggle{position:absolute;top:2px;right:0;display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:999px;padding:6px 12px;font-size:13px;cursor:pointer}
.theme-toggle:hover{border-color:var(--accent)}
.theme-toggle svg{width:15px;height:15px;flex:none}
.i-moon{display:none}
:root[data-theme="light"] .i-sun{display:none}
:root[data-theme="light"] .i-moon{display:inline}
h1{font-size:clamp(26px,4vw,38px);line-height:1.2;margin:0 0 10px;letter-spacing:-.02em}
.sub{color:var(--muted);margin:0 0 18px;max-width:70ch}
.badges{display:flex;flex-wrap:wrap;gap:8px}
.badge{display:inline-block;font-size:12px;padding:3px 9px;border-radius:999px;background:rgba(37,99,235,.12);color:var(--accent);margin-left:8px;vertical-align:middle;white-space:nowrap}
.badges .badge{margin:0}
.badges a.badge{text-decoration:none}
.badges a.badge:hover{background:rgba(37,99,235,.26)}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px}
.server{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin:24px 0 8px}
.server .card{padding:16px}
.label{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-bottom:4px}
.val{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:14px;word-break:break-all}
.copy{border:0;background:none;color:var(--accent);cursor:pointer;font-size:12px;padding:0;margin-top:6px}
.copy:hover{text-decoration:underline}
h2{font-size:22px;margin:44px 0 6px;letter-spacing:-.01em}
h2 .tag{font-size:12px;font-weight:500;color:var(--muted);margin-left:8px}
h3{font-size:16px;margin:26px 0 8px;color:var(--muted);font-weight:600}
.pick{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:18px 0 6px}
.pick .card{display:flex;flex-direction:column;gap:6px}
.pick .os{font-weight:650;font-size:15px}
.pick .file{font-size:13px;color:var(--muted);word-break:break-all}
.pick .btn{margin-top:auto}
.btn{display:inline-block;background:var(--accent);color:#fff;border-radius:9px;padding:9px 14px;font-size:14px;font-weight:600;text-align:center}
.btn:hover{background:var(--accent-2);text-decoration:none}
.btn-sm{display:inline-block;border:1px solid var(--line);border-radius:8px;padding:5px 10px;font-size:13px;white-space:nowrap}
.btn-sm:hover{border-color:var(--accent);text-decoration:none}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;margin:10px 0 4px}
th,td{text-align:left;padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top;font-size:14px}
th{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);font-weight:600}
tr:last-child td{border-bottom:0}
td.size{white-space:nowrap;color:var(--muted);font-variant-numeric:tabular-nums}
td.dl{white-space:nowrap;text-align:right}
.desc{color:var(--muted);font-size:13px;margin-top:2px}
td code,pre{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
td code{display:inline-block;margin-top:6px;font-size:12.5px;background:rgba(127,127,127,.12);padding:2px 6px;border-radius:6px}
pre{background:var(--code);color:var(--code-fg);padding:14px 16px;border-radius:10px;overflow:auto;font-size:13px;line-height:1.55;margin:8px 0 0}
pre .c{color:#94a3b8}
.note{border-left:3px solid var(--warn);background:var(--warn-bg);padding:12px 16px;border-radius:0 10px 10px 0;margin:14px 0;font-size:14px}
.note b{color:var(--warn)}
ul.tips{padding-left:20px;margin:8px 0}
ul.tips li{margin:6px 0;font-size:14px}
details{margin:10px 0}
summary{cursor:pointer;color:var(--accent);font-size:14px}
.hash{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:11.5px;color:var(--muted);word-break:break-all}
footer{margin-top:48px;padding-top:18px;border-top:1px solid var(--line);color:var(--muted);font-size:13px}
@media (max-width:640px){td.size{display:none}th:nth-child(2){display:none}}
"""

JS = """
(function(){
  var root=document.documentElement, btn=document.getElementById('theme-toggle'), label=document.getElementById('theme-label');
  var saved=null; try{saved=localStorage.getItem('rd-theme');}catch(e){}
  root.setAttribute('data-theme', saved==='light'?'light':'dark');
  function render(){
    var light=root.getAttribute('data-theme')==='light';
    label.textContent=light?'Темна':'Світла';
    btn.setAttribute('aria-label', light?'Увімкнути темну тему':'Увімкнути світлу тему');
    var m=document.querySelector('meta[name="theme-color"]');
    if(m) m.setAttribute('content', light?'#f6f7f9':'#0a0f1e');
  }
  render();
  btn.addEventListener('click',function(){
    var light=root.getAttribute('data-theme')==='light';
    root.setAttribute('data-theme', light?'dark':'light');
    try{localStorage.setItem('rd-theme', light?'dark':'light');}catch(e){}
    render();
  });
})();
document.querySelectorAll('[data-copy]').forEach(function(b){
  b.addEventListener('click',function(){
    var t=b.getAttribute('data-copy');
    var done=function(){var o=b.textContent;b.textContent='Скопійовано';setTimeout(function(){b.textContent=o;},1200);};
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(t).then(done,function(){});}
  });
});
"""


def section(anchor, title, tag, note, blocks):
    out = [f'<h2 id="{anchor}">{title}<span class="tag">{tag}</span></h2>']
    if note:
        out.append(note)
    out.extend(blocks)
    return "\n".join(out)


def table(rows):
    return (
        '<table>\n<thead><tr><th>Файл</th><th class="size">Розмір</th><th></th></tr></thead>\n<tbody>\n'
        + "".join(rows)
        + "</tbody>\n</table>"
    )


def main(outdir):
    win_rows = [
        row("rustdesk-1.4.9-x86_64.msi", "Інсталятор для звичайного ПК (Intel/AMD). Ставить службу й автозапуск, є в «Програми та засоби».", badge="рекомендовано"),
        row("rustdesk-1.4.9-x86_64.exe", "Портативний варіант, один файл. Нічого не встановлює; службу можна поставити через <code>rustdesk.exe --install</code>."),
        row("rustdesk-1.4.9-aarch64.msi", "Інсталятор для Windows на ARM (Snapdragon X, Surface Pro X)."),
        row("rustdesk-1.4.9-aarch64.exe", "Портативний для Windows на ARM."),
    ]
    mac_rows = [
        row("rustdesk-1.4.9-aarch64-aarch64.dmg", "Образ диска для Apple Silicon (M1–M4).", badge="Apple Silicon"),
        row("rustdesk-1.4.9-x86_64-x86_64.dmg", "Образ диска для Intel Mac. На Apple Silicon працює через Rosetta 2.", badge="Intel"),
    ]
    linux_x64 = [
        row("rustdesk-1.4.9-x86_64.deb", "Debian-пакет: Ubuntu, Debian, Mint, Pop!_OS, Kali.", cmd="sudo apt install ./rustdesk-1.4.9-x86_64.deb", badge="рекомендовано"),
        row("rustdesk-1.4.9-0.x86_64.rpm", "RPM: Fedora, RHEL, CentOS Stream, Alma, Rocky.", cmd="sudo dnf install ./rustdesk-1.4.9-0.x86_64.rpm"),
        row("rustdesk-1.4.9-0.x86_64-suse.rpm", "RPM для openSUSE / SLES.", cmd="sudo zypper install ./rustdesk-1.4.9-0.x86_64-suse.rpm"),
        row("rustdesk-1.4.9-0-x86_64.pkg.tar.zst", "Пакет Arch Linux: Arch, Manjaro, EndeavourOS.", cmd="sudo pacman -U rustdesk-1.4.9-0-x86_64.pkg.tar.zst"),
        row("rustdesk-1.4.9-x86_64.AppImage", "Портативний образ для будь-якого glibc-дистрибутива. Нічого не встановлює.", cmd="chmod +x rustdesk-1.4.9-x86_64.AppImage && ./rustdesk-1.4.9-x86_64.AppImage"),
    ]
    linux_arm = [
        row("rustdesk-1.4.9-aarch64.deb", "Debian/Ubuntu на ARM64: Raspberry Pi 4/5, ARM-сервери.", cmd="sudo apt install ./rustdesk-1.4.9-aarch64.deb", badge="рекомендовано"),
        row("rustdesk-1.4.9-0.aarch64.rpm", "RPM на ARM64: Fedora, RHEL, Alma, Rocky.", cmd="sudo dnf install ./rustdesk-1.4.9-0.aarch64.rpm"),
        row("rustdesk-1.4.9-0.aarch64-suse.rpm", "RPM на ARM64 для openSUSE / SLES.", cmd="sudo zypper install ./rustdesk-1.4.9-0.aarch64-suse.rpm"),
        row("rustdesk-1.4.9-aarch64.AppImage", "Портативний образ на ARM64.", cmd="chmod +x rustdesk-1.4.9-aarch64.AppImage && ./rustdesk-1.4.9-aarch64.AppImage"),
    ]
    android_rows = [
        row("rustdesk-1.4.9-universal.apk", "Один файл під усі пристрої — найпростіший вибір.", badge="рекомендовано"),
        row("rustdesk-1.4.9-aarch64.apk", "Сучасні телефони й планшети (майже всі)."),
        row("rustdesk-1.4.9-armv7.apk", "Старі 32-бітні Android-пристрої."),
        row("rustdesk-1.4.9-x86_64.apk", "Android-емулятори, x86-планшети, Chromebook з ARC."),
    ]

    parts = []
    parts.append(f"""<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RustDesk {VERSION} — завантаження (rust.prokop.pp.ua)</title>
<meta name="description" content="Кастомні збірки RustDesk {VERSION} для власного сервера rust.prokop.pp.ua: Windows, macOS, Linux, Android.">
<meta name="theme-color" content="#0a0f1e">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%232563eb'/%3E%3Ctext x='16' y='23' font-family='Arial' font-size='19' font-weight='bold' fill='white' text-anchor='middle'%3ER%3C/text%3E%3C/svg%3E">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">

<header class="hero">
  <button id="theme-toggle" class="theme-toggle" type="button" aria-label="Перемкнути тему">
    <svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
    <svg class="i-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
    <span id="theme-label">Світла</span>
  </button>
  <h1>RustDesk {VERSION} — збірка для rust.prokop.pp.ua</h1>
  <p class="sub">Клієнти вже налаштовані на власний ID-сервер, і сервер жорстко зашитий — змінити адресу чи ключ у клієнті неможливо. Перевірку оновлень і звернення до серверів RustDesk вимкнено.</p>
  <div class="badges">
    <span class="badge">версія {VERSION}</span>
    <span class="badge">збірка {BUILD_DATE}</span>
    <span class="badge">сервер заблоковано</span>
    <span class="badge">AGPLv3</span>
    <span class="badge">без підпису видавця</span>
    <a class="badge" href="/web/">Web-клієнт</a>
    <a class="badge" href="/status/">Статус сервера</a>
  </div>
</header>

<div class="server">
  <div class="card">
    <div class="label">ID Server</div>
    <div class="val">{SERVER}:21116</div>
  </div>
  <div class="card">
    <div class="label">Relay</div>
    <div class="val">{RELAY}</div>
  </div>
  <div class="card">
    <div class="label">Публічний ключ</div>
    <div class="val">{PUBKEY}</div>
    <button class="copy" data-copy="{PUBKEY}">копіювати</button>
  </div>
</div>

<h2 id="pick">Що качати</h2>
<div class="pick">
  <div class="card"><div class="os">Windows</div><div class="file">rustdesk-1.4.9-x86_64.msi</div><a class="btn" href="/distrib/rustdesk-1.4.9-x86_64.msi" download>Завантажити</a></div>
  <div class="card"><div class="os">macOS · Apple Silicon</div><div class="file">rustdesk-1.4.9-aarch64-aarch64.dmg</div><a class="btn" href="/distrib/rustdesk-1.4.9-aarch64-aarch64.dmg" download>Завантажити</a></div>
  <div class="card"><div class="os">macOS · Intel</div><div class="file">rustdesk-1.4.9-x86_64-x86_64.dmg</div><a class="btn" href="/distrib/rustdesk-1.4.9-x86_64-x86_64.dmg" download>Завантажити</a></div>
  <div class="card"><div class="os">Linux</div><div class="file">.deb / .rpm / .AppImage</div><a class="btn" href="#linux">Обрати формат</a></div>
  <div class="card"><div class="os">Android</div><div class="file">rustdesk-1.4.9-universal.apk</div><a class="btn" href="/distrib/rustdesk-1.4.9-universal.apk" download>Завантажити</a></div>
  <div class="card"><div class="os">Web-клієнт</div><div class="file">у браузері, без встановлення</div><a class="btn" href="/web/">Відкрити</a></div>
</div>
<div class="note"><b>Стан сервера:</b> живі перевірки ID-сервера, relay, вебклієнта й цієї сторінки — <a href="/status/">/status/</a>. <b>Web-клієнт:</b> працює у браузері, налаштований на той самий сервер; для підключення потрібен ID і пароль пристрою.</div>
""")

    parts.append(section("windows", "Windows", "x64 · ARM64", "", [table(win_rows)]))
    parts.append(section(
        "macos", "macOS", "Intel · Apple Silicon",
        '<div class="note"><b>Який DMG брати:</b> Apple Silicon (M1–M4) — <code>aarch64-aarch64.dmg</code>, Intel — <code>x86_64-x86_64.dmg</code>. Intel-версія на Apple Silicon теж запускається через Rosetta 2, але нативна швидша й не потребує Rosetta.</div>',
        [table(mac_rows),
         "<h3>Встановлення</h3>",
         "<pre># Intel:         rustdesk-1.4.9-x86_64-x86_64.dmg\n"
         "# Apple Silicon: rustdesk-1.4.9-aarch64-aarch64.dmg\n"
         "hdiutil attach <ваш.dmg>\n"
         "cp -R /Volumes/RustDesk/RustDesk.app /Applications/\n"
         "hdiutil detach /Volumes/RustDesk\n"
         "open /Applications/RustDesk.app</pre>",
         '<div class="note"><b>Перший запуск:</b> дозвольте Screen Recording, Accessibility та Input Monitoring у System Settings → Privacy &amp; Security. Потім натисніть <b>Install</b> на головному екрані додатка, щоб поставити службу (потрібен пароль адміністратора) — без неї мак доступний, лише поки відкритий додаток.</div>',
         ]))
    parts.append(section("linux", "Linux", "x86_64 · ARM64", "", [
        "<h3>x86_64 — звичайні ПК і сервери (Intel/AMD)</h3>",
        table(linux_x64),
        "<h3>ARM64 — Raspberry Pi 4/5, ARM-сервери</h3>",
        table(linux_arm),
        '<div class="note">Перевірити архітектуру: <code>uname -m</code> → <code>x86_64</code> або <code>aarch64</code>. На Wayland для AppImage може знадобитися <code>--pipewire</code>.<br>'
        'Flatpak-пакети тимчасово не публікуються: їхня збірка залежить від вимкненої Sciter-джоби. Використовуйте <code>.deb</code>, <code>.rpm</code>, <code>.pkg.tar.zst</code> або AppImage.</div>',
    ]))
    parts.append(section("android", "Android", "усі ABIs", "", [table(android_rows)]))

    checks = "\n".join(
        f'      <tr><td class="hash">{html.escape(n)}</td><td class="hash">{FILES[n][1]}</td></tr>'
        for n in sorted(FILES)
    )
    parts.append(f"""
<h2 id="notes">Важливо знати</h2>
<ul class="tips">
  <li><b>Збірки без підпису видавця.</b> Windows покаже SmartScreen («More info» → «Run anyway»), macOS — попередження Gatekeeper. Підпис у DMG валідний, тож «пошкоджено» більше не зʼявляється.</li>
  <li><b>Сервер уже вбудований і заблокований.</b> Адресу й ключ налаштовувати не потрібно. Картку <b>ID/Relay Server</b> приховано, а значення не приймаються ні з налаштувань, ні з <code>RustDesk2.toml</code>, ні з deep link — змінити сервер у клієнті неможливо.</li>
  <li><b>Оновлення вимкнено.</b> Додаток не пропонує і не перевіряє нові версії — оновлюйтесь, завантажуючи новий файл звідси.</li>
  <li><b>Легасі-версії (Sciter) не публікуються.</b> Використовуйте збірки з цієї сторінки.</li>
</ul>

<h2 id="checksums">Контрольні суми</h2>
<p class="sub">SHA-256 для перевірки цілісності. macOS/Linux: <code>shasum -a 256 файл</code>, Windows: <code>Get-FileHash файл</code>.</p>
<details>
  <summary>Показати всі {len(FILES)} хешів</summary>
  <table>
    <thead><tr><th>Файл</th><th>SHA-256</th></tr></thead>
    <tbody>
{checks}
    </tbody>
  </table>
</details>

<footer>
  <p>Кастомна збірка RustDesk {VERSION} для власного сервера. Джерело: <a href="https://github.com/ProkopKiev/rustdesk-custom" rel="noopener">github.com/ProkopKiev/rustdesk-custom</a>.<br>
  RustDesk розповсюджується за ліцензією AGPLv3 — код збірки доступний у репозиторії.<br>
  <a href="/web/">Web-клієнт</a> · <a href="/status/">Стан сервера</a> · <a href="/distrib/SHA256SUMS">SHA256SUMS</a></p>
</footer>

</div>
<script>{JS}</script>
</body>
</html>
""")

    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "index.html"), "w", encoding="utf-8") as f:
        f.write("".join(parts))
    with open(os.path.join(outdir, "SHA256SUMS"), "w", encoding="utf-8") as f:
        for n in sorted(FILES):
            f.write(f"{FILES[n][1]}  {n}\n")
    print("wrote", os.path.join(outdir, "index.html"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
