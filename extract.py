#!/usr/bin/env python3
"""Parse irestore keychain dump → otpauth:// URIs.

Reads keys.json from `irestore <udid> dumpkeys keys.json`, filters Keychain
entries owned by the mattrubin Authenticator app, reconstructs the full
otpauth URI (URL prefix + base32-encoded secret) for each token, and writes
one URI per line to stdout. Diagnostics go to stderr.

Source: https://github.com/mattrubin/Authenticator/issues/445
"""
from __future__ import annotations

import json
import sys
from base64 import b32encode, b64decode

SVCE = "me.mattrubin.onetimepassword.token"


def main(path: str) -> int:
    with open(path) as f:
        data = json.load(f)

    entries = data.get("General", [])
    found = 0
    skipped = 0

    for entry in entries:
        if entry.get("svce") != SVCE:
            continue
        try:
            url_prefix = b64decode(entry["gena"]).decode("utf-8")
            secret_b32 = b32encode(b64decode(entry["v_Data"])).decode("utf-8").rstrip("=")
        except (KeyError, ValueError, UnicodeDecodeError) as e:
            print(f"warning: skipping malformed entry ({e})", file=sys.stderr)
            skipped += 1
            continue

        sep = "&" if "?" in url_prefix else "?"
        print(f"{url_prefix}{sep}secret={secret_b32}")
        found += 1

    print(f"extracted {found} token(s); skipped {skipped}", file=sys.stderr)
    return 0 if found > 0 else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: extract.py <keys.json>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
