#!/usr/bin/env python3
"""
Apply the custom-server patch to a RustDesk source tree.

Usage:
    python3 custom/apply.py            # apply (idempotent)
    python3 custom/apply.py --check    # only verify that the patch is applied

The configuration lives in custom/custom.json.  Only the *public* server key
belongs here.  Never commit the hbbs private key.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "custom" / "custom.json"


def fail(message: str) -> "NoReturn":
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        fail(f"missing {CONFIG_PATH}")
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    for key in ("id_server", "public_key"):
        if not isinstance(cfg.get(key), str) or not cfg[key].strip():
            fail(f"custom.json: '{key}' must be a non-empty string")
    return cfg


def read(rel: str) -> str:
    path = ROOT / rel
    if not path.exists():
        fail(f"missing source file: {rel}")
    return path.read_text(encoding="utf-8")


def write(rel: str, text: str) -> None:
    (ROOT / rel).write_text(text, encoding="utf-8")


def replace_once(text: str, old: str, new: str, where: str) -> str:
    count = text.count(old)
    if count == 0:
        fail(f"patch anchor not found in {where}; this source tree is not RustDesk "
             f"{load_config().get('rustdesk_version', '?')} or the patch is already applied")
    if count > 1:
        fail(f"patch anchor is ambiguous in {where} ({count} matches)")
    return text.replace(old, new, 1)


def patch_config(cfg: dict) -> None:
    rel = "libs/hbb_common/src/config.rs"
    text = read(rel)

    id_server = cfg["id_server"].strip()
    public_key = cfg["public_key"].strip()

    if id_server.startswith(("http://", "https://")):
        fail("id_server must be a host name (optionally host:port), without a scheme")
    if "://" in public_key:
        fail("public_key looks like a URL, not a base64 key")

    old_constants = (
        'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];\n'
        'pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";'
    )
    new_constants = (
        f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{id_server}"];\n'
        f'pub const RS_PUB_KEY: &str = "{public_key}";'
    )
    if new_constants not in text:
        text = replace_once(text, old_constants, new_constants, rel)

    def rendezvous_functions(lock: bool) -> str:
        if lock:
            server = '''    pub fn get_rendezvous_server() -> String {
        let mut rendezvous_server = EXE_RENDEZVOUS_SERVER.read().unwrap().clone();
        if rendezvous_server.is_empty() {
            rendezvous_server = RENDEZVOUS_SERVERS
                .first()
                .copied()
                .unwrap_or_default()
                .to_owned();
        }
        if !rendezvous_server.contains(':') {
            rendezvous_server = format!("{rendezvous_server}:{RENDEZVOUS_PORT}");
        }
        rendezvous_server
    }

    pub fn get_rendezvous_servers() -> Vec<String> {
        let s = EXE_RENDEZVOUS_SERVER.read().unwrap().clone();
        if !s.is_empty() {
            return vec![s];
        }
        RENDEZVOUS_SERVERS.iter().map(|x| x.to_string()).collect()
    }
'''
        else:
            server = '''    pub fn get_rendezvous_server() -> String {
        let mut rendezvous_server = EXE_RENDEZVOUS_SERVER.read().unwrap().clone();
        if rendezvous_server.is_empty() {
            rendezvous_server = Self::get_option("custom-rendezvous-server");
        }
        if rendezvous_server.is_empty() {
            rendezvous_server = Self::get_rendezvous_servers()
                .drain(..)
                .next()
                .unwrap_or_default();
        }
        if rendezvous_server.is_empty() {
            rendezvous_server = CONFIG2.read().unwrap().rendezvous_server.clone();
        }
        if !rendezvous_server.contains(':') {
            rendezvous_server = format!("{rendezvous_server}:{RENDEZVOUS_PORT}");
        }
        rendezvous_server
    }

    pub fn get_rendezvous_servers() -> Vec<String> {
        let s = EXE_RENDEZVOUS_SERVER.read().unwrap().clone();
        if !s.is_empty() {
            return vec![s];
        }
        let s = Self::get_option("custom-rendezvous-server");
        if !s.is_empty() {
            return vec![s];
        }
        RENDEZVOUS_SERVERS.iter().map(|x| x.to_string()).collect()
    }
'''
        return server

    # Replace both rendezvous helpers as one block.  In the custom build the
    # baked-in server must win over a stale RustDesk2.toml, otherwise an
    # upgraded stock client keeps the old rs-ny.rustdesk.com value.
    pattern = re.compile(
        r"    pub fn get_rendezvous_server\(\) -> String \{.*?\n    \}\n\n"
        r"    pub fn get_rendezvous_servers\(\) -> Vec<String> \{.*?\n    \}\n",
        re.S,
    )
    lock = bool(cfg.get("lock_to_server", False))
    text, n = pattern.subn(rendezvous_functions(lock), text, count=1)
    if n != 1:
        fail(f"could not replace rendezvous helpers in {rel}; unsupported source version")

    write(rel, text)


def patch_version_url() -> None:
    """Remove the last hardcoded upstream update endpoint."""
    rel = "libs/hbb_common/src/lib.rs"
    text = read(rel)
    marker = "// Custom build: update checks are disabled in src/common.rs."
    if marker in text:
        return
    old = '    const URL: &str = "https://api.rustdesk.com/version/latest";'
    new = f'    {marker}\n    const URL: &str = "";'
    text = replace_once(text, old, new, rel)
    write(rel, text)


def patch_options_ui(cfg: dict) -> None:
    """Show the baked-in values in Settings -> Network without writing them to disk."""
    rel = "libs/hbb_common/src/config.rs"
    text = read(rel)
    marker = "// Custom build: expose baked defaults in Settings -> Network."
    if marker in text:
        return

    old = '''        res.extend(CONFIG2.read().unwrap().options.clone());
        res.extend(OVERWRITE_SETTINGS.read().unwrap().clone());
        res
'''
    extra = '''        // Custom build: expose baked defaults in Settings -> Network.
        res.entry("custom-rendezvous-server".to_owned())
            .or_insert_with(|| RENDEZVOUS_SERVERS.first().copied().unwrap_or("").to_string());
        res.entry("key".to_owned())
            .or_insert_with(|| RS_PUB_KEY.to_owned());
'''
    if cfg.get("relay_server"):
        extra += f'''        res.entry("relay-server".to_owned())
            .or_insert_with(|| "{cfg["relay_server"]}".to_owned());
'''
    if cfg.get("api_server"):
        extra += f'''        res.entry("api-server".to_owned())
            .or_insert_with(|| "{cfg["api_server"]}".to_owned());
'''
    new = old.replace("        res\n", extra + "        res\n")
    text = replace_once(text, old, new, rel)
    write(rel, text)


def patch_common(cfg: dict) -> None:
    rel = "src/common.rs"
    text = read(rel)

    if cfg.get("disable_update_check", True):
        old_check = '''pub fn check_software_update() {
    if is_custom_client() {
        return;
    }
    let opt = LocalConfig::get_option(keys::OPTION_ENABLE_CHECK_UPDATE);
    if config::option2bool(keys::OPTION_ENABLE_CHECK_UPDATE, &opt) {
        std::thread::spawn(move || allow_err!(do_check_software_update()));
    }
}'''
        new_check = '''pub fn check_software_update() {
    // Custom build: upstream update checks are disabled.
}'''
        if new_check not in text:
            text = replace_once(text, old_check, new_check, rel)

        # Replace the whole network update function with a local no-op.  It is
        # called synchronously (the tokio macro made it blocking), so keep the
        # same signature.
        pattern = re.compile(
            r"#\[tokio::main\(flavor = \"current_thread\"\)\]\n"
            r"pub async fn do_check_software_update\(\) -> hbb_common::ResultType<\(\)> \{.*?\n\}\n",
            re.S,
        )
        stub = '''pub fn do_check_software_update() -> hbb_common::ResultType<()> {
    // Custom build: upstream update checks are disabled.
    Ok(())
}
'''
        if "pub fn do_check_software_update() -> hbb_common::ResultType<()> {\n    // Custom build" not in text:
            text, n = pattern.subn(stub, text, count=1)
            if n != 1:
                fail(f"could not replace do_check_software_update in {rel}")

    old_comment = (
        "// No need to check `danger_accept_invalid_cert` for now.\n"
        "// Because the url is always `https://api.rustdesk.com/version/latest`.\n"
    )
    new_comment = "// Custom build: upstream update checks are disabled.\n"
    if old_comment in text:
        text = text.replace(old_comment, new_comment, 1)

    # OSS server: there is no API server.  Returning an empty URL disables the
    # stock admin.rustdesk.com fallback, the derived :21114 URL and the
    # heartbeat.  For RustDesk Server Pro put the API URL in custom.json.
    api_server = cfg.get("api_server", "").strip()
    marker = "// Custom build: fixed/disabled API server."
    if marker not in text:
        pattern = re.compile(
            r"fn get_api_server_\(api: String, custom: String\) -> String \{.*?\n\}\n",
            re.S,
        )
        replacement = f'''fn get_api_server_(api: String, _custom: String) -> String {{
    #[cfg(windows)]
    if let Ok(lic) = crate::platform::windows::get_license_from_exe_name() {{
        if !lic.api.is_empty() {{
            return lic.api.clone();
        }}
    }}
    if !api.is_empty() {{
        return api.to_owned();
    }}
    {marker}
    "{api_server}".to_owned()
}}
'''
        text, n = pattern.subn(replacement, text, count=1)
        if n != 1:
            fail(f"could not replace get_api_server_ in {rel}")

    # Dropping the network update body leaves two imports unused in common.rs.
    if "allow_err!" not in text:
        text = text.replace("    allow_err,\n", "", 1)
    if text.count("get_version_number(") == text.count("hbb_common::get_version_number("):
        text = text.replace("    get_version_number, log,\n", "    log,\n", 1)

    write(rel, text)


def verify(cfg: dict) -> None:
    cfg_text = read("libs/hbb_common/src/config.rs")
    common_text = read("src/common.rs")

    expected = (
        f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{cfg["id_server"]}"];',
        f'pub const RS_PUB_KEY: &str = "{cfg["public_key"]}";',
    )
    for item in expected:
        if item not in cfg_text:
            fail(f"verification failed: {item!r} not found")

    if "// Custom build: upstream update checks are disabled." not in common_text:
        fail("verification failed: update-check stub not found in src/common.rs")
    # The string still exists in unit tests; only reject it inside the
    # get_api_server_ implementation.
    match = re.search(r"fn get_api_server_\(.*?\n\}", common_text, re.S)
    if match and "https://admin.rustdesk.com" in match.group(0):
        fail("verification failed: get_api_server_ still falls back to admin.rustdesk.com")
    if "// Custom build: fixed/disabled API server." not in common_text:
        fail("verification failed: API server marker not found")
    if "// Custom build: update checks are disabled in src/common.rs." not in read(
        "libs/hbb_common/src/lib.rs"
    ):
        fail("verification failed: version URL marker not found")

    print("custom patch verified:")
    print(f"  ID server : {cfg['id_server']}")
    print(f"  API server: {cfg.get('api_server') or '<disabled>'}")
    print(f"  update    : {'disabled' if cfg.get('disable_update_check', True) else 'enabled'}")
    print(f"  locked    : {'yes' if cfg.get('lock_to_server', False) else 'no'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Patch RustDesk for a self-hosted server")
    parser.add_argument("--check", action="store_true", help="verify only, do not modify files")
    args = parser.parse_args()
    cfg = load_config()

    if args.check:
        verify(cfg)
        return

    patch_config(cfg)
    patch_options_ui(cfg)
    patch_version_url()
    patch_common(cfg)
    verify(cfg)


if __name__ == "__main__":
    main()
