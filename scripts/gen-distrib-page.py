#!/usr/bin/env python3
"""Generate the BUREVII download page for the branded RustDesk build."""
import html
import os
import shutil
import sys
from pathlib import Path

VERSION = "1.4.9"
BUILD_DATE = "2026-12-10"

# name -> (size in bytes, sha256)
FILES = {
    f"BUREVII-{VERSION}-x86_64.msi": (24863290, "bf2eef1c052d4de88cc9aeac9e26908c1a5f52dee87ec3ae5747e855a78c4c76"),
    f"BUREVII-{VERSION}-x86_64.exe": (24495104, "5a654bd3fc269ff1bea489aafde1f7f6256031f82d2341009cdf851f849d0798"),
    f"BUREVII-{VERSION}-aarch64.msi": (22942373, "ec6813eabfade2d230cc5dd1bb49bbbc96db4753fe0938e7c1ca1e91545f6d87"),
    f"BUREVII-{VERSION}-aarch64.exe": (22450176, "7733e5a98c75c843a90ca44b0cea02ff8b0861055297b9ca0734d39e8715444e"),
    f"BUREVII-{VERSION}-x86_64.dmg": (32568553, "951b0e333ddc9eac137ad4ffaea927d5f100526e40ec9ae3113829f56aaab855"),
    f"BUREVII-{VERSION}-aarch64.dmg": (26167791, "1f4f35b98cd24ccbf9aad771239d153d53bdf79ceb6c0e18c76bde1a67f2e9bb"),
    f"BUREVII-{VERSION}-x86_64.deb": (23554184, "327f1359ec41db8fee876a1a887e49c1013aca1ecf135850f35c70dca00a7fd0"),
    f"BUREVII-{VERSION}-0.x86_64.rpm": (31792381, "bc664721db9d55caa12eb780609859eba05d1e7cbd12aabe2ebc3bdf75af4440"),
    f"BUREVII-{VERSION}-0.x86_64-suse.rpm": (31792416, "81afecde41eaf508cc078a8e0a4f47a37ed5d07dcdee28463f2187bc4633603e"),
    f"BUREVII-{VERSION}-0-x86_64.pkg.tar.zst": (25410427, "78d779f29d91d31674475363bda15399a018492ed338844df373e9f8cb96b2f9"),
    f"BUREVII-{VERSION}-x86_64.AppImage": (85993976, "35acd374ce6e283afccd36d63c73ef25d54f67d70924c8e8ea9043153bf8eb83"),
    f"BUREVII-{VERSION}-aarch64.deb": (21844936, "d44713e7f238b8ff6800d438a6bd934c171039871ee7220a62dee7a83f393790"),
    f"BUREVII-{VERSION}-0.aarch64.rpm": (31023831, "1a7462091e3292cee740ce472ce39b4eb24feb5814f9939a22f8ead8c864bedd"),
    f"BUREVII-{VERSION}-0.aarch64-suse.rpm": (31023908, "18fcf3b20347a1d15910e6529b9b853de74bde8e889e9ce0fdfd57c53d36f1e8"),
    f"BUREVII-{VERSION}-aarch64.AppImage": (82901512, "e6320872fbe50257dc22f394514acb8343ce2e8e6cf6dc3f20015513bb3d6a81"),
    f"BUREVII-{VERSION}-universal.apk": (71760255, "2d3509f2082919ebbc7e9f0dea8a34d8abeb7c9b9e1470e7cfd22fadaace0148"),
    f"BUREVII-{VERSION}-aarch64.apk": (27048416, "9574c495a6f7f58fa087b83564bf5e3b855cdf03188e797a4859d12d2a9b9ed9"),
    f"BUREVII-{VERSION}-armv7.apk": (25660635, "8c4155ec64dd04f4bf86e63ba09f3a86c4066756b2b429186275917957451ba0"),
    f"BUREVII-{VERSION}-x86_64.apk": (26468555, "96158d58d8d592b39359795b523e15acc20ac2d578805d9f2ef68ba440cf3e40"),
}

SERVER = "rust.prokop.pp.ua"
RELAY = "132.145.56.233:21117"
PUBKEY = "4cAMV9ADZnJIwxJ2PdU4J7mvXxc+SP+fTfrfQERgzKA="

SITE_ASSETS = Path(__file__).resolve().parent / "site-assets"


def size(name: str) -> str:
    n = FILES[name][0]
    if not n:
        return "—"
    return f"{n / 1024 / 1024:.1f} MB"


def href(name: str) -> str:
    return "/distrib/" + name


def row(name: str, desc: str, cmd: str = "", badge: str = "") -> str:
    b = f'<span class="chip">{badge}</span>' if badge else ""
    c = f'<code class="cmd">{html.escape(cmd)}</code>' if cmd else ""
    return (
        "      <tr>"
        f'<td><a class="file" href="{href(name)}" download>{html.escape(name)}</a>{b}'
        f'<div class="desc">{desc}</div>{c}</td>'
        f'<td class="size">{size(name)}</td>'
        f'<td class="dl"><a class="btn-sm" href="{href(name)}" download>Завантажити</a></td>'
        "</tr>\n"
    )


def pick(name: str, label: str, note: str, target: str, icon: str, badge: str = "") -> str:
    b = f'<span class="chip">{badge}</span>' if badge else ""
    return f"""  <a class="pick-card" href="{target}" download>
    <span class="pick-icon">{icon}</span>
    <span class="pick-body"><span class="pick-os">{label}{b}</span><span class="pick-file">{note}</span></span>
    <span class="pick-arrow">↓</span>
  </a>"""


CSS = """
@font-face{font-family:Onest;src:url("/distrib/assets/fonts/Onest-Regular.woff2") format("woff2");font-weight:400;font-style:normal;font-display:swap}
@font-face{font-family:Onest;src:url("/distrib/assets/fonts/Onest-Medium.woff2") format("woff2");font-weight:500;font-style:normal;font-display:swap}
@font-face{font-family:Onest;src:url("/distrib/assets/fonts/Onest-SemiBold.woff2") format("woff2");font-weight:600;font-style:normal;font-display:swap}
@font-face{font-family:Onest;src:url("/distrib/assets/fonts/Onest-Bold.woff2") format("woff2");font-weight:700;font-style:normal;font-display:swap}
:root{color-scheme:dark;--bg:#0b0b0c;--panel:#0f0f11;--card:#151517;--card2:#19191c;--line:#2a2a2e;--line2:#3a3a41;--text:#fff;--muted:#a0a0a8;--muted2:#6e6e76;--orange:#ff9020;--orange-deep:#e68206;--orange-soft:rgba(255,144,32,.12);--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.6 Onest,'Helvetica Neue',Helvetica,Arial,sans-serif;background-image:radial-gradient(900px 480px at 8% -12%,rgba(255,144,32,.10),transparent 60%),linear-gradient(rgba(255,255,255,.018) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.018) 1px,transparent 1px);background-size:auto,44px 44px,44px 44px;background-attachment:fixed}
a{color:inherit;text-decoration:none}
a:hover{color:var(--orange)}
.wrap{max-width:1120px;margin:0 auto;padding:34px 24px 64px}
.top{display:flex;align-items:center;justify-content:space-between;gap:20px;flex-wrap:wrap;padding-bottom:26px;border-bottom:1px solid var(--line)}
.logo{display:block;height:22px;width:auto}
.nav{display:flex;align-items:center;gap:22px;flex-wrap:wrap;font-size:11px;font-weight:600;letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
.nav a{color:var(--muted);border-bottom:1px solid transparent;padding-bottom:2px}
.nav a:hover{color:var(--text);border-bottom-color:var(--orange)}
.ver{font-family:var(--mono);font-size:10px;letter-spacing:.06em;color:var(--orange);border:1px solid rgba(255,144,32,.35);padding:3px 8px;white-space:nowrap}
.hero{padding:58px 0 30px;display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,.75fr);gap:42px;align-items:end}
.overline{font-size:10px;letter-spacing:.3em;text-transform:uppercase;color:var(--orange);font-weight:600;margin-bottom:12px}
h1{font-size:clamp(34px,5.2vw,58px);line-height:1.04;letter-spacing:-.03em;margin:0 0 18px;font-weight:700}
h1 em{font-style:normal;color:var(--orange)}
.sub{color:var(--muted);margin:0;max-width:62ch;font-weight:300;font-size:16px}
.badges{display:flex;flex-wrap:wrap;gap:8px;margin-top:22px}
.badge{display:inline-block;font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--muted);border:1px solid var(--line);background:var(--panel);padding:5px 9px;white-space:nowrap}
.badge b{color:var(--orange);font-weight:600}
.hero-side{border:1px solid var(--line);border-left:2px solid var(--orange);background:linear-gradient(180deg,var(--card),var(--card2));padding:18px 20px}
.hero-side .lbl{font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:var(--muted2)}
.hero-side .big{font-family:var(--mono);font-size:15px;letter-spacing:.02em;margin:6px 0 14px;word-break:break-all}
.hero-side .state{display:flex;align-items:center;gap:8px;font-size:10px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);padding-top:14px;border-top:1px solid var(--line)}
.dot{width:6px;height:6px;background:var(--orange);display:inline-block;box-shadow:0 0 0 3px rgba(255,144,32,.16);flex:0 0 auto}
.server{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px;margin:10px 0 8px}
.card{position:relative;background:linear-gradient(180deg,var(--card),var(--card2));border:1px solid var(--line);padding:18px}
.card::before{content:"";position:absolute;top:-1px;left:-1px;width:34px;height:2px;background:var(--orange)}
.card .label{font-size:9px;text-transform:uppercase;letter-spacing:.2em;color:var(--muted2);margin-bottom:6px}
.card .val{font-family:var(--mono);font-size:13px;word-break:break-all;letter-spacing:.02em}
.copy{border:0;background:none;color:var(--orange);cursor:pointer;font:inherit;font-size:10px;letter-spacing:.14em;text-transform:uppercase;padding:0;margin-top:8px}
.copy:hover{color:#ffa542}
h2{font-size:13px;letter-spacing:.22em;text-transform:uppercase;margin:52px 0 6px;font-weight:600}
h2 .tag{font-size:10px;font-weight:400;letter-spacing:.14em;color:var(--muted2);margin-left:10px;text-transform:none}
.lead{color:var(--muted);margin:0 0 18px;max-width:76ch;font-size:14px}
h3{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--muted);margin:26px 0 8px;font-weight:600}
.pick-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px;margin:20px 0 4px}
.pick-card{position:relative;display:flex;align-items:center;gap:14px;background:var(--card);border:1px solid var(--line);padding:16px 16px 15px;transition:border-color .15s,background .15s}
.pick-card::before{content:"";position:absolute;top:-1px;left:-1px;width:28px;height:2px;background:var(--orange)}
.pick-card:hover{border-color:var(--orange);background:var(--card2);color:inherit}
.pick-icon{width:36px;height:36px;flex:0 0 auto;display:grid;place-items:center;border:1px solid var(--line2);color:var(--orange)}
.pick-icon svg{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:1.6}
.pick-body{display:flex;flex-direction:column;min-width:0;flex:1}
.pick-os{font-size:11px;font-weight:600;letter-spacing:.16em;text-transform:uppercase;display:flex;align-items:center;gap:8px}
.pick-file{font-family:var(--mono);font-size:11px;color:var(--muted2);margin-top:3px;word-break:break-all}
.pick-arrow{color:var(--muted2);font-size:16px}
.pick-card:hover .pick-arrow{color:var(--orange)}
.chip{display:inline-block;font-size:8.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--orange);border:1px solid rgba(255,144,32,.35);padding:2px 6px;margin-left:8px;vertical-align:middle;white-space:nowrap}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);margin:10px 0 6px}
th,td{text-align:left;padding:13px 15px;border-bottom:1px solid var(--line);vertical-align:top;font-size:13.5px}
tr:last-child td{border-bottom:0}
th{font-size:9px;text-transform:uppercase;letter-spacing:.18em;color:var(--muted2);font-weight:600;background:var(--panel)}
td.size{white-space:nowrap;color:var(--muted);font-family:var(--mono);font-size:12px;font-variant-numeric:tabular-nums}
td.dl{white-space:nowrap;text-align:right}
a.file{font-family:var(--mono);font-size:12.5px;color:var(--text);word-break:break-all}
a.file:hover{color:var(--orange)}
.desc{color:var(--muted);font-size:12.5px;margin-top:3px}
code{font-family:var(--mono)}
code.cmd{display:inline-block;margin-top:7px;font-size:11.5px;background:#070708;border:1px solid var(--line);color:#c9c9cf;padding:3px 7px;word-break:break-all}
.btn-sm{display:inline-block;border:1px solid var(--line2);padding:6px 11px;font-size:10px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;white-space:nowrap;color:var(--text)}
.btn-sm:hover{border-color:var(--orange);color:var(--orange)}
pre{background:#070708;border:1px solid var(--line);border-left:2px solid var(--orange);color:#d6d6db;padding:15px 17px;overflow:auto;font-family:var(--mono);font-size:12.5px;line-height:1.6;margin:8px 0 0}
pre .c{color:var(--muted2)}
.note{border-left:2px solid var(--orange);background:var(--orange-soft);padding:13px 16px;margin:14px 0;font-size:13px;color:#e8d8c6}
.note b{color:var(--orange);font-weight:600}
ul.tips{padding-left:18px;margin:8px 0}
ul.tips li{margin:7px 0;font-size:13.5px;color:var(--muted)}
ul.tips b{color:var(--text);font-weight:600}
details{margin:12px 0}
summary{cursor:pointer;color:var(--orange);font-size:11px;letter-spacing:.14em;text-transform:uppercase;font-weight:600}
.hash{font-family:var(--mono);font-size:10.5px;color:var(--muted2);word-break:break-all}
footer{margin-top:54px;padding-top:20px;border-top:1px solid var(--line);color:var(--muted2);font-size:12px;display:flex;justify-content:space-between;gap:18px;flex-wrap:wrap}
footer a{border-bottom:1px solid var(--line2)}
footer a:hover{border-bottom-color:var(--orange)}
.foot-links{display:flex;gap:18px;flex-wrap:wrap}
@media (max-width:820px){.hero{grid-template-columns:1fr;gap:24px;padding-top:40px}.hero-side{max-width:520px}}
@media (max-width:640px){.wrap{padding:24px 16px 48px}td.size,th:nth-child(2){display:none}.nav{gap:14px;font-size:10px}.logo{height:18px}}
"""

JS = """
document.querySelectorAll('[data-copy]').forEach(function(b){
  b.addEventListener('click',function(){
    var t=b.getAttribute('data-copy');
    var done=function(){var o=b.textContent;b.textContent='Скопійовано';setTimeout(function(){b.textContent=o;},1300);};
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


ICON_WIN = '<svg viewBox="0 0 24 24"><path d="M4 5.5 10.5 4v7H4zM12 3.8 20 2v9h-8zM4 12.5h6.5V20L4 18.5zM12 12.5h8V22l-8-1.8z"/></svg>'
ICON_MAC = '<svg viewBox="0 0 24 24"><path d="M16.2 12.6c0-2.1 1.7-3.1 1.8-3.2-1-1.5-2.6-1.7-3.1-1.7-1.3-.1-2.5.8-3.2.8-.7 0-1.7-.8-2.8-.8-1.4 0-2.8.8-3.5 2.1-1.5 2.6-.4 6.5 1.1 8.6.7 1 1.5 2.1 2.6 2.1 1 0 1.4-.7 2.7-.7 1.2 0 1.6.7 2.7.6 1.1 0 1.8-1 2.5-2 .8-1.1 1.1-2.2 1.1-2.3-.1 0-2.3-.9-2.3-3.5zM14 5.6c.6-.7 1-1.7.9-2.6-.9 0-2 .6-2.6 1.3-.6.6-1 1.6-.9 2.5 1 .1 2-.5 2.6-1.2z"/></svg>'
ICON_LINUX = '<svg viewBox="0 0 24 24"><path d="M12 2c-2 0-3 1.7-3 3.7 0 2-.7 2.8-1.6 4.2C6.3 11.7 5 13.3 5 16c0 1.3.5 2.6 1.4 3.5.9.9 2.1 1.4 3.4 1.4h4.4c1.3 0 2.5-.5 3.4-1.4.9-.9 1.4-2.2 1.4-3.5 0-2.7-1.3-4.3-2.4-6.1C15.7 8.5 15 7.7 15 5.7 15 3.7 14 2 12 2z"/><circle cx="10.2" cy="6.2" r=".9"/><circle cx="13.8" cy="6.2" r=".9"/><path d="M10.5 9.5c.8.7 2.2.7 3 0"/><path d="M9 14c.9.8 2.1 1.2 3 1.2s2.1-.4 3-1.2"/></svg>'
ICON_ANDROID = '<svg viewBox="0 0 24 24"><path d="M7 9h10a1 1 0 0 1 1 1v8a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2v-8a1 1 0 0 1 1-1zM5 10v7M19 10v7M9 3.5 8 5M15 3.5 16 5M8 5h8a4 4 0 0 0-8 0z"/><circle cx="10" cy="12" r=".8"/><circle cx="14" cy="12" r=".8"/></svg>'


def main(outdir):
    win_rows = [
        row(f"BUREVII-{VERSION}-x86_64.msi", "Інсталятор для ПК з Intel/AMD. Ставить службу й автозапуск, додає застосунок у «Програми та засоби».", badge="рекомендовано"),
        row(f"BUREVII-{VERSION}-x86_64.exe", "Портативний варіант, один файл. Нічого не встановлює; службу можна поставити через <code>BUREVII.exe --install</code>."),
        row(f"BUREVII-{VERSION}-aarch64.msi", "Інсталятор для Windows на ARM (Snapdragon X, Surface Pro X)."),
        row(f"BUREVII-{VERSION}-aarch64.exe", "Портативний для Windows на ARM."),
    ]
    mac_rows = [
        row(f"BUREVII-{VERSION}-aarch64.dmg", "Образ диска для Apple Silicon (M1–M4).", badge="Apple Silicon"),
        row(f"BUREVII-{VERSION}-x86_64.dmg", "Образ диска для Intel Mac. На Apple Silicon працює через Rosetta 2.", badge="Intel"),
    ]
    linux_x64 = [
        row(f"BUREVII-{VERSION}-x86_64.deb", "Debian-пакет: Ubuntu, Debian, Mint, Pop!_OS, Kali.", cmd=f"sudo apt install ./BUREVII-{VERSION}-x86_64.deb", badge="рекомендовано"),
        row(f"BUREVII-{VERSION}-0.x86_64.rpm", "RPM: Fedora, RHEL, CentOS Stream, Alma, Rocky.", cmd=f"sudo dnf install ./BUREVII-{VERSION}-0.x86_64.rpm"),
        row(f"BUREVII-{VERSION}-0.x86_64-suse.rpm", "RPM для openSUSE / SLES.", cmd=f"sudo zypper install ./BUREVII-{VERSION}-0.x86_64-suse.rpm"),
        row(f"BUREVII-{VERSION}-0-x86_64.pkg.tar.zst", "Пакет Arch Linux: Arch, Manjaro, EndeavourOS.", cmd=f"sudo pacman -U BUREVII-{VERSION}-0-x86_64.pkg.tar.zst"),
        row(f"BUREVII-{VERSION}-x86_64.AppImage", "Портативний образ для будь-якого glibc-дистрибутива. Нічого не встановлює.", cmd=f"chmod +x BUREVII-{VERSION}-x86_64.AppImage && ./BUREVII-{VERSION}-x86_64.AppImage"),
    ]
    linux_arm = [
        row(f"BUREVII-{VERSION}-aarch64.deb", "Debian/Ubuntu на ARM64: Raspberry Pi 4/5, ARM-сервери.", cmd=f"sudo apt install ./BUREVII-{VERSION}-aarch64.deb", badge="рекомендовано"),
        row(f"BUREVII-{VERSION}-0.aarch64.rpm", "RPM на ARM64: Fedora, RHEL, Alma, Rocky.", cmd=f"sudo dnf install ./BUREVII-{VERSION}-0.aarch64.rpm"),
        row(f"BUREVII-{VERSION}-0.aarch64-suse.rpm", "RPM на ARM64 для openSUSE / SLES.", cmd=f"sudo zypper install ./BUREVII-{VERSION}-0.aarch64-suse.rpm"),
        row(f"BUREVII-{VERSION}-aarch64.AppImage", "Портативний образ на ARM64.", cmd=f"chmod +x BUREVII-{VERSION}-aarch64.AppImage && ./BUREVII-{VERSION}-aarch64.AppImage"),
    ]
    android_rows = [
        row(f"BUREVII-{VERSION}-universal.apk", "Один файл під усі пристрої — найпростіший вибір.", badge="рекомендовано"),
        row(f"BUREVII-{VERSION}-aarch64.apk", "Сучасні телефони й планшети (майже всі)."),
        row(f"BUREVII-{VERSION}-armv7.apk", "Старі 32-бітні Android-пристрої."),
        row(f"BUREVII-{VERSION}-x86_64.apk", "Android-емулятори, x86-планшети, Chromebook з ARC."),
    ]

    picks = "\n".join([
        pick("", "Windows", f"BUREVII-{VERSION}-x86_64.msi", f"/distrib/BUREVII-{VERSION}-x86_64.msi", ICON_WIN, "x64"),
        pick("", "macOS", f"BUREVII-{VERSION}-aarch64.dmg", f"/distrib/BUREVII-{VERSION}-aarch64.dmg", ICON_MAC, "Apple Silicon"),
        pick("", "macOS", f"BUREVII-{VERSION}-x86_64.dmg", f"/distrib/BUREVII-{VERSION}-x86_64.dmg", ICON_MAC, "Intel"),
        pick("", "Linux", ".deb · .rpm · .AppImage", "#linux", ICON_LINUX, "x64 · ARM64"),
        pick("", "Android", f"BUREVII-{VERSION}-universal.apk", f"/distrib/BUREVII-{VERSION}-universal.apk", ICON_ANDROID, "APK"),
    ])

    mac_pre = (
        f'<pre><span class="c"># Intel:         BUREVII-{VERSION}-x86_64.dmg</span>\n'
        f'<span class="c"># Apple Silicon: BUREVII-{VERSION}-aarch64.dmg</span>\n'
        'mkdir -p /tmp/burevii\n'
        'hdiutil attach -nobrowse -mountpoint /tmp/burevii &lt;ваш.dmg&gt;\n'
        'cp -R /tmp/burevii/BUREVII.app /Applications/\n'
        'hdiutil detach /tmp/burevii\n'
        'open /Applications/BUREVII.app</pre>'
    )
    win_section = section("windows", "Windows", "x64 · ARM64", "", [table(win_rows)])
    mac_section = section(
        "macos", "macOS", "Intel · Apple Silicon",
        '<div class="note"><b>Який DMG брати:</b> Apple Silicon (M1–M4) — <code>aarch64.dmg</code>, Intel — <code>x86_64.dmg</code>. Intel-версія на Apple Silicon теж запускається через Rosetta 2, але нативна швидша.</div>',
        [table(mac_rows),
         "<h3>Встановлення</h3>",
         mac_pre,
         '<div class="note"><b>Перший запуск:</b> дозвольте Screen Recording, Accessibility та Input Monitoring у System Settings → Privacy &amp; Security. Потім натисніть <b>Install</b> на головному екрані, щоб поставити службу (потрібен пароль адміністратора).</div>',
         ])
    linux_section = section("linux", "Linux", "x86_64 · ARM64", "", [
        "<h3>x86_64 — звичайні ПК і сервери (Intel/AMD)</h3>",
        table(linux_x64),
        "<h3>ARM64 — Raspberry Pi 4/5, ARM-сервери</h3>",
        table(linux_arm),
        '<div class="note">Перевірити архітектуру: <code>uname -m</code> → <code>x86_64</code> або <code>aarch64</code>. На Wayland для AppImage може знадобитися <code>--pipewire</code>.<br>'
        'Flatpak-пакети тимчасово не публікуються; використовуйте <code>.deb</code>, <code>.rpm</code>, <code>.pkg.tar.zst</code> або AppImage.</div>',
    ])
    android_section = section("android", "Android", "усі ABIs", "", [table(android_rows)])
    checks = "\n".join(
        f'      <tr><td class="hash">{html.escape(n)}</td><td class="hash">{FILES[n][1]}</td></tr>'
        for n in sorted(FILES)
    )

    parts = []
    parts.append(f"""<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BUREVII Remote {VERSION} — завантаження</title>
<meta name="description" content="BUREVII Remote {VERSION}: захищений віддалений доступ для Windows, macOS, Linux і Android. Власний сервер уже вбудований.">
<meta name="theme-color" content="#0b0b0c">
<link rel="icon" href="/distrib/assets/favicon.png">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">

<header class="top">
  <a href="/" aria-label="BUREVII"><img class="logo" src="/distrib/assets/burevii-logo.png" alt="BUREVII"></a>
  <nav class="nav">
    <a href="#download">Завантажити</a>
    <a href="#server">Сервер</a>
    <a href="#notes">Важливо</a>
    <a href="/status/">Статус</a>
    <a href="/web/">Web-клієнт</a>
    <span class="ver">v{VERSION}</span>
  </nav>
</header>

<section class="hero">
  <div>
    <div class="overline">BUREVII · Secure remote access</div>
    <h1>Віддалений доступ<br><em>у закритому контурі</em></h1>
    <p class="sub">Клієнти BUREVII для Windows, macOS, Linux та Android. Власний сервер уже вбудований і заблокований: жодних сторонніх адрес, перевірок оновлень чи телеметрії.</p>
    <div class="badges">
      <span class="badge">версія <b>{VERSION}</b></span>
      <span class="badge">збірка <b>{BUILD_DATE}</b></span>
      <span class="badge">сервер заблоковано</span>
      <span class="badge">AGPLv3</span>
      <span class="badge">без підпису видавця</span>
    </div>
  </div>
  <aside class="hero-side">
    <div class="lbl">ID / Relay сервер</div>
    <div class="big">{SERVER}</div>
    <div class="lbl">Статус каналу</div>
    <div class="big" style="color:var(--orange)">Online · 24/7</div>
    <div class="state"><span class="dot"></span> зашитий у клієнт · змінити неможливо</div>
  </aside>
</section>

<div class="server" id="server">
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

<h2 id="download">Оберіть платформу<span class="tag">файли готові до встановлення</span></h2>
<p class="lead">Усі збірки вже налаштовані на сервер BUREVII. Після встановлення нічого вводити не потрібно — відкрийте застосунок і підключайтеся.</p>
<div class="pick-grid">
{picks}
</div>
""")

    parts.append(win_section)
    parts.append(mac_section)
    parts.append(linux_section)
    parts.append(android_section)

    parts.append(f"""
<h2 id="notes">Важливо знати</h2>
<ul class="tips">
  <li><b>Збірки без підпису видавця.</b> Windows покаже SmartScreen («More info» → «Run anyway»), macOS — попередження Gatekeeper. Підпис у DMG валідний, тож «пошкоджено» не зʼявляється.</li>
  <li><b>Сервер уже вбудований і заблокований.</b> Адресу й ключ налаштовувати не потрібно. Картку ID/Relay Server приховано, а значення не приймаються ні з налаштувань, ні з <code>RustDesk2.toml</code>, ні з deep link.</li>
  <li><b>Оновлення вимкнено.</b> Застосунок не пропонує і не перевіряє нові версії — оновлюйтесь, завантажуючи новий файл звідси.</li>
  <li><b>Ліцензія AGPLv3.</b> Код збірки відкритий. Назва й лого RustDesk належать їхнім власникам; це незалежна брендована збірка BUREVII.</li>
</ul>

<h2 id="checksums">Контрольні суми</h2>
<p class="lead">SHA-256 для перевірки цілісності. macOS/Linux: <code>shasum -a 256 файл</code>, Windows: <code>Get-FileHash файл</code>.</p>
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
  <div>BUREVII Remote · збірка {VERSION} для власного сервера.<br>RustDesk розповсюджується за AGPLv3 — код збірки доступний у репозиторії.</div>
  <div class="foot-links">
    <a href="https://github.com/ProkopKiev/rustdesk-custom" rel="noopener">Source</a>
    <a href="/distrib/SHA256SUMS">SHA256SUMS</a>
    <a href="/status/">Статус</a>
    <a href="/web/">Web-клієнт</a>
    <a href="https://www.burevii.com" rel="noopener">burevii.com</a>
  </div>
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

    assets = Path(outdir) / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for name in ("burevii-logo.png", "burevii-mark.png", "favicon.png"):
        src = SITE_ASSETS / name
        if src.exists():
            shutil.copy2(src, assets / name)
    fonts_src = SITE_ASSETS / "fonts"
    if fonts_src.exists():
        shutil.copytree(fonts_src, assets / "fonts", dirs_exist_ok=True)

    print("wrote", os.path.join(outdir, "index.html"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
