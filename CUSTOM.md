# Custom self-hosted build

This fork is preconfigured for `rust.prokop.pp.ua`.

- Read: [`custom/README.uk.md`](custom/README.uk.md)
- Config: [`custom/custom.json`](custom/custom.json)
- Verify: `python3 custom/apply.py --check`
- Build: `custom/build-macos.sh`, `custom/build-linux.sh`, or `custom/build-windows.ps1`
- CI: **Actions → Build custom RustDesk client → Run workflow**

The upstream update check, the stock rendezvous fallback and the
`admin.rustdesk.com` API fallback are disabled in this build.
