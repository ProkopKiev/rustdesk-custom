#!/usr/bin/env python3
"""Apply the BUREVII brand to the RustDesk source tree.

This script complements custom/apply.py (which bakes in the server and locks
the settings).  It is run once after the source tree is prepared; the resulting
files are committed, so CI only has to compile them.

Run from the repository root:
    python3 custom/brand.py
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

APP_NAME = "BUREVII"
SITE = "https://www.burevii.com"
DISTRIB = "https://rust.prokop.pp.ua/"
SOURCE = "https://github.com/ProkopKiev/rustdesk-custom"


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def write(rel: str, text: str) -> None:
    (ROOT / rel).write_text(text, encoding="utf-8")


def replace(rel: str, old: str, new: str, count: int = 1) -> bool:
    text = read(rel)
    if new in text and old not in text:
        return False
    if old not in text:
        print(f"ERROR: pattern not found in {rel}:\n{old[:200]}", file=sys.stderr)
        raise SystemExit(1)
    if text.count(old) < count:
        print(
            f"ERROR: expected {count} occurrence(s) in {rel}, found {text.count(old)}",
            file=sys.stderr,
        )
        raise SystemExit(1)
    write(rel, text.replace(old, new, count))
    print(f"  {rel}")
    return True


def replace_all(rel: str, old: str, new: str) -> None:
    text = read(rel)
    if old not in text:
        return
    write(rel, text.replace(old, new))
    print(f"  {rel}")


def patch_app_name() -> None:
    print("App name")
    replace(
        "libs/hbb_common/src/config.rs",
        'pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());',
        f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{APP_NAME}".to_owned());',
    )


TUPLE = re.compile(
    r'^(\s*\("(?:[^"\\]|\\.)*",\s*")((?:[^"\\]|\\.)*)("\),?\s*)$'
)


def patch_translations() -> None:
    print("Translation values (keys untouched)")
    total = 0
    for path in sorted((ROOT / "src" / "lang").glob("*.rs")):
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        changed = 0
        for i, line in enumerate(lines):
            m = TUPLE.match(line.rstrip("\n"))
            if not m:
                continue
            value = m.group(2)
            new_value = value.replace("RustDesk", APP_NAME).replace(
                "Rustdesk", APP_NAME
            )
            if new_value == value:
                continue
            ending = "\n" if line.endswith("\n") else ""
            lines[i] = m.group(1) + new_value + m.group(3) + ending
            changed += 1
        if changed:
            path.write_text("".join(lines), encoding="utf-8")
            total += changed
    print(f"  {total} strings in {len(list((ROOT / 'src/lang').glob('*.rs')))} files")


def patch_theme() -> None:
    rel = "flutter/lib/common.dart"
    print("Flutter theme and assets")
    replace(rel, "static const Color accent = Color(0xFF0071FF);",
            "static const Color accent = Color(0xFFFF9020);")
    replace(rel, "static const Color accent50 = Color(0x770071FF);",
            "static const Color accent50 = Color(0x77FF9020);")
    replace(rel, "static const Color accent80 = Color(0xAA0071FF);",
            "static const Color accent80 = Color(0xAAFF9020);")
    replace(rel, "static const Color button = Color(0xFF2C8CFF);",
            "static const Color button = Color(0xFFE68206);")
    replace(rel, "static const Color idColor = Color(0xFF00B6F0);",
            "static const Color idColor = Color(0xFFFF9020);")

    replace(rel, "    brightness: Brightness.light,\n    hoverColor:",
            "    brightness: Brightness.light,\n    fontFamily: 'Onest',\n    hoverColor:")
    replace(rel, "    brightness: Brightness.dark,\n    hoverColor:",
            "    brightness: Brightness.dark,\n    fontFamily: 'Onest',\n    hoverColor:")

    # Light theme: orange accent with black text on primary buttons.
    replace(
        rel,
        "      style: ElevatedButton.styleFrom(\n        backgroundColor: MyTheme.accent,\n        shape:",
        "      style: ElevatedButton.styleFrom(\n        backgroundColor: MyTheme.accent,\n        foregroundColor: Colors.black87,\n        shape:",
    )
    replace(
        rel,
        "    colorScheme: ColorScheme.light(\n        primary: Colors.blue, secondary: accent, background: grayBg),",
        "    colorScheme: ColorScheme.light(primary: accent, onPrimary: Colors.black87,\n        secondary: accent, background: grayBg),",
    )

    # Dark theme: brand black surfaces instead of the stock blue-grey.
    replace(rel, "scaffoldBackgroundColor: Color(0xFF18191E),",
            "scaffoldBackgroundColor: Color(0xFF0B0B0C),")
    replace(rel, "dialogBackgroundColor: Color(0xFF18191E),",
            "dialogBackgroundColor: Color(0xFF0F0F11),")
    replace(rel, "            fillColor: Color(0xFF24252B),",
            "            fillColor: Color(0xFF151517),")
    replace(rel, "          color: Color(0xFF24252B),",
            "          color: Color(0xFF2A2A2E),")
    replace(rel, "    cardColor: Color(0xFF24252B),",
            "    cardColor: Color(0xFF151517),")
    replace(rel, "        backgroundColor: Color(0xFF24252B),",
            "        backgroundColor: Color(0xFF1A1A1D),")
    replace(rel, "            backgroundColor: MaterialStatePropertyAll(Color(0xFF121212)))),",
            "            backgroundColor: MaterialStatePropertyAll(Color(0xFF0F0F11)))),")
    replace(
        rel,
        "      style: ElevatedButton.styleFrom(\n        backgroundColor: MyTheme.accent,\n        foregroundColor: Colors.white,\n        disabledForegroundColor: Colors.white70,",
        "      style: ElevatedButton.styleFrom(\n        backgroundColor: MyTheme.accent,\n        foregroundColor: Colors.black87,\n        disabledForegroundColor: Colors.white70,",
    )
    replace(
        rel,
        "    colorScheme: ColorScheme.dark(\n      primary: Colors.blue,\n      secondary: accent,\n      background: Color(0xFF24252B),\n    ),",
        "    colorScheme: ColorScheme.dark(\n      primary: accent,\n      onPrimary: Colors.black87,\n      secondary: accent,\n      background: Color(0xFF0B0B0C),\n    ),",
    )

    # In-app title in the tab bar and the "powered by" link.
    replace("flutter/lib/desktop/widgets/tabbar_widget.dart",
            '                            child: const Text(\n                              "RustDesk",',
            f'                            child: const Text(\n                              "{APP_NAME}",')
    replace(rel, "        launchUrl(Uri.parse('https://rustdesk.com'));",
            f"        launchUrl(Uri.parse('{SITE}'));")


def patch_pubspec() -> None:
    rel = "flutter/pubspec.yaml"
    if "family: Onest" in read(rel):
        return
    print("Font declaration")
    anchor = "    - family: More\n      fonts:\n        - asset: assets/more.ttf\n"
    add = (
        anchor
        + "\n    - family: Onest\n"
        + "      fonts:\n"
        + "        - asset: assets/fonts/Onest-Regular.ttf\n"
        + "          weight: 400\n"
        + "        - asset: assets/fonts/Onest-Medium.ttf\n"
        + "          weight: 500\n"
        + "        - asset: assets/fonts/Onest-SemiBold.ttf\n"
        + "          weight: 600\n"
        + "        - asset: assets/fonts/Onest-Bold.ttf\n"
        + "          weight: 700\n"
    )
    replace(rel, anchor, add)


def patch_about_links() -> None:
    print("About / links")
    desk = "flutter/lib/desktop/pages/desktop_setting_page.dart"
    replace(desk, "launchUrlString('https://rustdesk.com/privacy.html');",
            f"launchUrlString('{SITE}');")
    replace(desk, "launchUrlString('https://rustdesk.com');",
            f"launchUrlString('{SITE}');")
    # Brand the copyright banner and add an AGPL source link after "Website".
    replace(desk, "                decoration: const BoxDecoration(color: Color(0xFF2c8cff)),",
            "                decoration: const BoxDecoration(color: Color(0xFFFF9020)),")
    replace(desk, "                            style: const TextStyle(color: Colors.white),",
            "                            style: const TextStyle(color: Colors.black87),")
    replace(desk, "                                color: Colors.white),",
            "                                color: Colors.black87),")
    if "Source code (AGPLv3)" not in read(desk):
        anchor = """              InkWell(
                  onTap: () {
                    launchUrlString('https://www.burevii.com');
                  },
                  child: Text(
                    translate('Website'),
                    style: linkStyle,
                  ).marginSymmetric(vertical: 4.0)),
"""
        add = anchor + """              InkWell(
                  onTap: () {
                    launchUrlString('https://github.com/ProkopKiev/rustdesk-custom');
                  },
                  child: Text(
                    'Source code (AGPLv3)',
                    style: linkStyle,
                  ).marginSymmetric(vertical: 4.0)),
"""
        replace(desk, anchor, add)

    mob = "flutter/lib/mobile/pages/settings_page.dart"
    replace_all(mob, "const url = 'https://rustdesk.com/';",
                f"const url = '{SITE}/';")
    replace_all(mob, "https://rustdesk.com/privacy.html", SITE)
    replace_all(mob, "Text('rustdesk.com'", "Text('burevii.com'")
    if "Source code (AGPLv3)" not in read(mob):
        anchor = """        InkWell(
            onTap: () async {
              const url = 'https://www.burevii.com/';
              await launchUrl(Uri.parse(url));
            },
            child: Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text('burevii.com',
                  style: TextStyle(
                    decoration: TextDecoration.underline,
                  )),
            )),
"""
        add = anchor + """        InkWell(
            onTap: () async {
              const url =
                  'https://github.com/ProkopKiev/rustdesk-custom';
              await launchUrl(Uri.parse(url));
            },
            child: Padding(
              padding: EdgeInsets.symmetric(vertical: 8),
              child: Text('Source code (AGPLv3)',
                  style: TextStyle(
                    decoration: TextDecoration.underline,
                  )),
            )),
"""
        replace(mob, anchor, add)

    # Downloads / pricing point at the company distribution page.
    replace("flutter/lib/desktop/pages/desktop_home_page.dart",
            "https://rustdesk.com/download", DISTRIB)
    replace("flutter/lib/mobile/pages/connection_page.dart",
            "https://rustdesk.com/download", DISTRIB)
    replace("flutter/lib/desktop/pages/connection_page.dart",
            "https://rustdesk.com/pricing", DISTRIB)
    replace("flutter/lib/desktop/pages/install_page.dart",
            "https://rustdesk.com/privacy.html", SITE)


def patch_platform_metadata() -> None:
    print("Platform metadata")
    # macOS: the product name drives the bundle folder and the executable name.
    replace("flutter/macos/Runner/Configs/AppInfo.xcconfig",
            "PRODUCT_NAME = RustDesk", f"PRODUCT_NAME = {APP_NAME}")
    replace("build.py",
            "./build/macos/Build/Products/Release/RustDesk.app/Contents/MacOS/",
            f"./build/macos/Build/Products/Release/{APP_NAME}.app/Contents/MacOS/")
    plist = "flutter/macos/Runner/Info.plist"
    replace(
        plist,
        "\t<key>CFBundleName</key>\n\t<string>$(PRODUCT_NAME)</string>",
        "\t<key>CFBundleName</key>\n\t<string>BUREVII</string>\n"
        "\t<key>CFBundleDisplayName</key>\n\t<string>BUREVII</string>",
    )
    replace(plist, "\t\t\t<string>rustdesk</string>", "\t\t\t<string>burevii</string>")
    replace(plist, "\t\t\t<string>com.carriez.rustdesk</string>",
            "\t\t\t<string>com.burevii.remote</string>")

    # Android: launcher label, accessibility label and deep-link scheme.
    manifest = "flutter/android/app/src/main/AndroidManifest.xml"
    replace(manifest, 'android:label="RustDesk"', 'android:label="BUREVII"')
    replace(manifest, 'android:label="RustDesk Input"', 'android:label="BUREVII Input"')
    replace(manifest, 'android:scheme="rustdesk"', 'android:scheme="burevii"')
    strings = "flutter/android/app/src/main/res/values/strings.xml"
    replace(strings, '<string name="app_name">RustDesk</string>',
            '<string name="app_name">BUREVII</string>')
    replace_all(strings, "RustDesk screen sharing", "BUREVII screen sharing")

    # Android notification channel / foreground service labels.
    kt = "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/MainService.kt"
    replace(kt, 'const val DEFAULT_NOTIFY_TITLE = "RustDesk"',
            f'const val DEFAULT_NOTIFY_TITLE = "{APP_NAME}"')
    replace(kt, 'val channelName = "RustDesk Service"',
            f'val channelName = "{APP_NAME} Service"')
    replace(kt, 'description = "RustDesk Service Channel"',
            f'description = "{APP_NAME} Service Channel"')
    boot = "flutter/android/app/src/main/kotlin/com/carriez/flutter_hbb/BootReceiver.kt"
    replace(boot, 'Toast.makeText(context, "RustDesk is Open", Toast.LENGTH_LONG).show()',
            f'Toast.makeText(context, "{APP_NAME} is Open", Toast.LENGTH_LONG).show()')

    # TOTP issuer shown in authenticator apps.
    replace("src/auth_2fa.rs", 'const ISSUER: &str = "RustDesk";',
            f'const ISSUER: &str = "{APP_NAME}";')

    # Windows executable metadata.
    rc = "flutter/windows/runner/Runner.rc"
    replace(rc, 'VALUE "CompanyName", "Purslane Tech Pte. Ltd." "\\0"',
            'VALUE "CompanyName", "BUREVII" "\\0"')
    replace(rc, 'VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"',
            'VALUE "FileDescription", "BUREVII Secure Remote Access" "\\0"')
    replace(rc, 'VALUE "InternalName", "rustdesk" "\\0"',
            'VALUE "InternalName", "burevii" "\\0"')
    replace(rc, 'VALUE "OriginalFilename", "rustdesk.exe" "\\0"',
            'VALUE "OriginalFilename", "BUREVII.exe" "\\0"')
    replace(rc, 'VALUE "ProductName", "RustDesk" "\\0"',
            'VALUE "ProductName", "BUREVII" "\\0"')

    # Linux desktop entries. The binary/package name stays "rustdesk" so the
    # existing service files and upgrade paths keep working; only the visible
    # name and URI handler change.
    replace("res/rustdesk.desktop", "Name=RustDesk", "Name=BUREVII")
    replace("res/rustdesk.desktop", "Comment=Remote Desktop",
            "Comment=BUREVII secure remote access")
    replace("res/rustdesk.desktop", "Keywords=internet;",
            "Keywords=burevii;internet;")
    replace("res/rustdesk-link.desktop", "Name=RustDesk", "Name=BUREVII Link")
    replace("res/rustdesk-link.desktop", "x-scheme-handler/rustdesk",
            "x-scheme-handler/burevii")

    # Keep the upstream AGPL notice in the MSI license for the branded build.
    replace(
        "res/msi/preprocess.py",
        '    if app_name == "RustDesk":\n        return',
        '    if app_name in ("RustDesk", "BUREVII"):\n        return',
    )


def patch_runtime_strings() -> None:
    """Strings rendered by the native layer at runtime."""
    print("Runtime strings")

    # Windows message box shown by helper output (e.g. printer errors).
    replace(
        "src/platform/windows.rs",
        '    let caption = "RustDesk Output"\n        .encode_utf16()',
        '    let caption = (crate::get_app_name() + " Output")\n        .encode_utf16()',
    )

    # Plugin elevation prompts on macOS.
    replace(
        "src/plugin/manager.rs",
        'crate::platform::elevate(args, "RustDesk wants to install then plugin")',
        'crate::platform::elevate(\n'
        "        args,\n"
        '        &format!("{} wants to install the plugin", crate::get_app_name()),\n'
        "    )",
    )
    replace(
        "src/plugin/manager.rs",
        '        "RustDesk wants to uninstall the plugin",',
        '        &format!("{} wants to uninstall the plugin", crate::get_app_name()),',
    )

    # Whiteboard window titles (visible in Mission Control / task switchers).
    for rel in (
        "src/whiteboard/macos.rs",
        "src/whiteboard/windows.rs",
        "src/whiteboard/linux.rs",
    ):
        replace(
            rel,
            '.with_title("RustDesk whiteboard")',
            '.with_title(format!("{} whiteboard", crate::get_app_name()))',
        )

    # Fallback window class name when the Rust symbol is unavailable.
    replace(
        "flutter/windows/runner/main.cpp",
        'std::wstring app_name = L"RustDesk";',
        'std::wstring app_name = L"BUREVII";',
    )


def main() -> None:
    patch_app_name()
    patch_translations()
    patch_theme()
    patch_pubspec()
    patch_about_links()
    patch_platform_metadata()
    patch_runtime_strings()
    print("Done.")


if __name__ == "__main__":
    main()
