# authenticator-export

Migrate TOTP secrets out of the [mattrubin/Authenticator](https://github.com/mattrubin/Authenticator) iOS app — which has no export feature and no QR-code display — into any standard authenticator app on a new phone, by way of an encrypted iOS backup.

This is a small wrapper around the technique [@pashky](https://github.com/pashky) documented in [mattrubin/Authenticator#445](https://github.com/mattrubin/Authenticator/issues/445). All the underlying decoding logic is theirs. This repo bundles it into one shell script and emits a single self-contained HTML page with one QR code per token, so the new phone can scan them in directly — instead of opening every `otpauth://` URI in Safari one at a time.

Tested on macOS only.

## Destination apps that work

Any authenticator app that scans standard `otpauth://` QR codes:

- **Microsoft Authenticator** — has iCloud-backed Cloud Backup on iOS (Settings → Backup). The main reason to switch off mattrubin/Authenticator: never get stuck without an export again.
- **Ente Auth** — open source, end-to-end encrypted sync, has CSV/JSON export.
- **2FAS** — encrypted cloud sync with proper export.
- **Aegis** (Android), **Bitwarden Authenticator**, etc.

The script doesn't care which one you pick; it just gives you a wall of QR codes.

## Security warning — read this

`migrate.sh` produces files containing every TOTP secret in plaintext (`keys.json`, `otpauth.txt`, `qrcodes.html`). It writes them to `~/authenticator-migration/` (or `$WORK_DIR`) and **refuses** to use any path containing `OneDrive`, `CloudStorage`, `iCloud`, `Dropbox`, or `Google Drive`. If you clone this repo into a cloud-synced folder, do **not** override `WORK_DIR` to a path inside that folder — secrets would upload and remain in cloud history. `.gitignore` also blocks the secret filenames inside the repo as a second line of defence.

## Prerequisites (one-time, on macOS)

```sh
brew install go qrencode
go install github.com/dunhamsteve/ios/cmd/irestore@latest
```

`migrate.sh` prepends `$(go env GOPATH)/bin` to `PATH` at startup, so a fresh terminal finds `irestore` without rc edits. Python 3 ships with macOS.

## Steps

### 1. Make an encrypted backup of the source iPhone

1. Plug the source iPhone into the Mac.
2. Finder → click the iPhone in the sidebar → **General** tab.
3. Tick **Encrypt local backup**. If you've never set a password, pick one — you'll need it once below. (If you've forgotten an existing one, iOS won't let you change it without entering the old one; you'd have to wipe the phone, which is not the answer here.)
4. Click **Back Up Now** and wait. This can take a while on phones with a lot of data.

> Keychain items (where TOTP secrets live) are only included in **encrypted** backups. An unencrypted backup yields zero tokens.

### 2. Run the migration script

```sh
git clone https://github.com/linuxus/authenticator-export.git
cd authenticator-export
./migrate.sh
```

It will:

1. List your iOS backups; paste the UDID of the source iPhone at the prompt.
2. Run `irestore <udid> dumpkeys` (prompts for the backup password from step 1).
3. Filter `me.mattrubin.onetimepassword.token` Keychain entries into `otpauth.txt`.
4. Render `qrcodes.html` — one scannable QR per token, with a "scanned" checkbox to track progress.

All output lands in `~/authenticator-migration/`.

### 3. Scan into your destination app

1. On the Mac, open `~/authenticator-migration/qrcodes.html` in any browser.
2. On the new phone, open the destination authenticator → **Add account** → **Other (Google, Facebook, etc.)** → **Scan QR code**.
3. Tick the "scanned" checkbox in the browser as you go — the card dims so you don't lose your place.
4. After scanning a few, generate a TOTP for the same account on both phones and verify the codes match. If they don't, re-scan or inspect that line in `otpauth.txt`.

### 4. Turn on cloud backup in the destination app

The whole point of leaving mattrubin/Authenticator is to not be stuck again on the next phone change.

- Microsoft Authenticator → Settings → Backup → iCloud Backup → **on**.
- Ente Auth / 2FAS — sign in to enable their encrypted sync.

### 5. Clean up (mandatory)

```sh
rm -rf ~/authenticator-migration
```

Recommended: also delete the encrypted iOS backup from Finder (**Manage Backups** → right-click → Delete) once the new phone is verified working — it contains the same secrets you just extracted.

## Files

| File | Purpose |
|------|---------|
| `migrate.sh` | One-shot orchestrator: dump → extract → render. |
| `extract.py` | Parses `keys.json` from irestore into `otpauth://` URIs. |
| `render_qrs.py` | Turns the URI list into a self-contained QR-code HTML page. |
| `.gitignore` | Blocks secret-bearing filenames as a safety net. |
| `LICENSE` | MIT. |

## Troubleshooting

- **`operation not permitted` on `~/Library/Application Support/MobileSync/Backup`** — macOS Full Disk Access (FDA) is required to read iOS backups. Open **System Settings → Privacy & Security → Full Disk Access**, toggle on (or add) your terminal app (Terminal, iTerm, Warp, Ghostty, etc.), then **Cmd-Q** and fully relaunch the terminal (closing the window isn't enough — only newly-launched processes inherit the permission). Re-run `./migrate.sh`.
- **"missing tool: irestore"** — `migrate.sh` adds `$(go env GOPATH)/bin` to PATH automatically, so this should not happen if `go` itself is on PATH. If it does, verify `go env GOPATH` returns a sane path and that `<gopath>/bin/irestore` exists.
- **`extract.py` reports 0 tokens** — the backup wasn't encrypted, or you used the wrong UDID. Encrypted-backup checkbox in Finder is the usual culprit.
- **Destination app rejects a QR** — likely a non-standard parameter (`digits=8`, `algorithm=SHA256`, `period=60`). Check the offending line in `otpauth.txt`; rekeying that one account at the issuer's site is usually faster than fighting it.
- **TOTP mismatch after import** — both phones' system clocks should be set to "Set Automatically" (Settings → General → Date & Time).

## Credits

- Original technique and decoding logic: [@pashky](https://github.com/pashky) in [mattrubin/Authenticator#445](https://github.com/mattrubin/Authenticator/issues/445), with prior clues from @Esgariot in [#412](https://github.com/mattrubin/Authenticator/issues/412).
- `irestore`: [github.com/dunhamsteve/ios](https://github.com/dunhamsteve/ios).
- This repo just packages the above into a one-command pipeline with a QR-code HTML output.

## License

MIT — see [`LICENSE`](LICENSE).
