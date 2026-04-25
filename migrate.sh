#!/usr/bin/env bash
# Orchestrate the migration: keychain dump → otpauth URIs → QR-code HTML.
# Writes secrets to $WORK_DIR (default: ~/authenticator-migration), NOT this
# folder, because this folder is OneDrive-synced.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK_DIR="${WORK_DIR:-$HOME/authenticator-migration}"

# Refuse to write secrets into a cloud-synced path.
case "$WORK_DIR" in
  *OneDrive*|*CloudStorage*|*iCloud*|*Dropbox*|*"Google Drive"*)
    echo "error: WORK_DIR ($WORK_DIR) looks cloud-synced — pick a local path." >&2
    exit 1
    ;;
esac

# irestore is installed via `go install` and lands in $GOPATH/bin, which is
# not on PATH by default. Add it so a fresh terminal works without rc edits.
if command -v go >/dev/null; then
  GO_BIN="$(go env GOPATH)/bin"
  case ":$PATH:" in
    *":$GO_BIN:"*) ;;
    *) PATH="$PATH:$GO_BIN" ;;
  esac
fi

missing=()
for cmd in irestore python3 qrencode; do
  command -v "$cmd" >/dev/null || missing+=("$cmd")
done
if (( ${#missing[@]} )); then
  echo "error: missing tool(s): ${missing[*]}" >&2
  echo "  irestore : go install github.com/dunhamsteve/ios/cmd/irestore@latest" >&2
  echo "  qrencode : brew install qrencode" >&2
  echo "  python3  : preinstalled on macOS" >&2
  exit 1
fi

mkdir -p "$WORK_DIR"
chmod 700 "$WORK_DIR"
cd "$WORK_DIR"

echo "==> Available iOS backups (need an *encrypted* one of the source iPhone):"
irestore || true
echo
read -rp "UDID of source iPhone backup: " udid
[[ -n "$udid" ]] || { echo "error: empty UDID" >&2; exit 1; }

echo "==> Dumping keychain (you'll be prompted for the backup password)..."
irestore "$udid" dumpkeys keys.json

echo "==> Extracting otpauth URIs..."
python3 "$SCRIPT_DIR/extract.py" keys.json > otpauth.txt

echo "==> Rendering QR-code page..."
python3 "$SCRIPT_DIR/render_qrs.py" otpauth.txt > qrcodes.html

cat <<EOF

Done. Output in: $WORK_DIR
  keys.json      raw keychain dump (DELETE after migration)
  otpauth.txt    one otpauth:// URI per line (DELETE after migration)
  qrcodes.html   self-contained QR-code page

Next:
  1. open '$WORK_DIR/qrcodes.html'
  2. on the new iPhone open Microsoft Authenticator → Add account → Other → scan each QR
  3. verify a few generated codes match the source phone
  4. cleanup:  rm -rf '$WORK_DIR'
EOF
