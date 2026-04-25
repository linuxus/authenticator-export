#!/usr/bin/env python3
"""Render otpauth:// URIs as a single self-contained HTML page of QR codes.

Reads one URI per line (file arg or stdin), shells out to `qrencode -t SVG`
for each, and emits an HTML page with inline SVG QR codes plus a checkbox
per token so you can track progress while scanning with Microsoft
Authenticator on the new iPhone.
"""
from __future__ import annotations

import html
import subprocess
import sys
from urllib.parse import parse_qs, unquote, urlparse


def parse_label(uri: str) -> tuple[str, str]:
    """Return (issuer, account) for display purposes."""
    p = urlparse(uri)
    path = unquote(p.path.lstrip("/"))
    qs = parse_qs(p.query)
    issuer_q = qs.get("issuer", [""])[0]

    if ":" in path:
        issuer_l, account = path.split(":", 1)
    else:
        issuer_l, account = "", path
    issuer = issuer_q or issuer_l or "(unknown)"
    return issuer, account or "(no account)"


def qr_svg(uri: str) -> str:
    out = subprocess.run(
        ["qrencode", "-t", "SVG", "-o", "-", "--", uri],
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
    # strip XML declaration so SVG inlines cleanly inside HTML
    if out.startswith("<?xml"):
        out = out.split("?>", 1)[1].lstrip()
    return out


HEAD = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>TOTP migration — scan with Microsoft Authenticator</title>
<style>
  body { font-family: -apple-system, system-ui, sans-serif; margin: 2rem; background: #f7f7f8; }
  h1 { margin: 0 0 0.25rem; }
  .hint { color: #555; margin-bottom: 1.5rem; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 1rem; }
  .card { background: #fff; border: 1px solid #ddd; border-radius: 12px; padding: 1rem;
          box-shadow: 0 1px 2px rgba(0,0,0,0.04); display: flex; flex-direction: column; }
  .card.done { opacity: 0.35; }
  .meta { font-size: 0.95rem; margin-bottom: 0.5rem; }
  .issuer { font-weight: 600; }
  .account { color: #444; font-size: 0.85rem; word-break: break-all; }
  .qr { display: flex; justify-content: center; }
  .qr svg { width: 100%; height: auto; max-width: 240px; }
  label.scanned { margin-top: 0.5rem; font-size: 0.85rem; color: #666; user-select: none; }
  details { margin-top: 0.5rem; font-size: 0.75rem; color: #888; }
  details pre { white-space: pre-wrap; word-break: break-all; background: #f0f0f0;
                padding: 0.4rem; border-radius: 6px; }
</style>
<script>
  document.addEventListener("change", e => {
    if (e.target.matches('input[type="checkbox"]')) {
      e.target.closest(".card").classList.toggle("done", e.target.checked);
    }
  });
</script>
</head><body>
<h1>TOTP migration</h1>
<p class="hint">Open Microsoft Authenticator on the new iPhone → <em>Add account</em> → <em>Other (Google, Facebook, etc.)</em> → scan each QR. Tick the box as you go. <strong>Close this tab when done and delete the file.</strong></p>
<div class="grid">
"""

TAIL = """</div></body></html>
"""


def main(lines: list[str]) -> int:
    cards = []
    for i, raw in enumerate(lines):
        uri = raw.strip()
        if not uri or not uri.startswith("otpauth://"):
            continue
        issuer, account = parse_label(uri)
        try:
            svg = qr_svg(uri)
        except subprocess.CalledProcessError as e:
            print(f"qrencode failed on entry {i}: {e}", file=sys.stderr)
            continue
        cards.append(f"""<div class="card">
  <div class="meta"><div class="issuer">{html.escape(issuer)}</div>
    <div class="account">{html.escape(account)}</div></div>
  <div class="qr">{svg}</div>
  <label class="scanned"><input type="checkbox"> scanned</label>
  <details><summary>show URI</summary><pre>{html.escape(uri)}</pre></details>
</div>""")

    sys.stdout.write(HEAD + "\n".join(cards) + TAIL)
    print(f"rendered {len(cards)} QR code(s)", file=sys.stderr)
    return 0 if cards else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "-":
        with open(sys.argv[1]) as f:
            sys.exit(main(f.readlines()))
    else:
        sys.exit(main(sys.stdin.readlines()))
