#!/usr/bin/env bash
# Tests for scripts/check-public-assets.py: the real repository passes, and
# scratch copies with a replaced placeholder, a missing placeholder, drift
# against brand/approved-assets.txt, a missing manifest, or an empty mapping
# each fail loudly.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tool="$root/scripts/check-public-assets.py"
mkdir -p "$root/tmp"
work="$(mktemp -d "$root/tmp/public-assets.XXXXXX")"
trap 'rm -rf "$work"' EXIT

failures=0
ok() { printf 'ok: %s\n' "$1"; }
bad() {
    printf 'FAIL: %s\n' "$1"
    failures=$((failures + 1))
}

mk_copy() {
    rm -rf "$1"
    mkdir -p "$1/content/posts"
    cp -R "$root/brand" "$root/static" "$1/"
    cp -R "$root/content/posts/new-site-no-php" "$1/content/posts/"
}

expect_pass() {
    local label="$1" dir="$2" out
    if out="$(python3 -I "$tool" "$dir" 2>&1)"; then
        ok "$label ($out)"
    else
        bad "$label: $out"
    fi
}

expect_fail() {
    local label="$1" pattern="$2" dir="$3" out rc=0
    out="$(python3 -I "$tool" "$dir" 2>&1)" || rc=$?
    if [[ $rc -eq 0 ]]; then
        bad "$label (expected failure, got exit 0)"
    elif grep -q -- "$pattern" <<<"$out"; then
        ok "$label"
    else
        bad "$label (failed without '$pattern'): $out"
    fi
}

expect_pass "repository matches public placeholder manifest" "$root"

# 1. Modified binary (simulating an accidentally committed private asset).
mk_copy "$work/replaced"
printf 'private-asset-bytes' >"$work/replaced/static/brand/penguin-color.png"
expect_fail "modified placeholder file is caught" "sha256 mismatch" "$work/replaced"

# 2. Missing placeholder file.
mk_copy "$work/missing"
rm "$work/missing/static/brand/portrait-320.webp"
expect_fail "missing placeholder file is caught" "missing" "$work/missing"

# 3. Drift between public-placeholders.json and approved-assets.txt.
mk_copy "$work/drift"
python3 -I - "$work/drift/brand/approved-assets.txt" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
lines = []
for ln in p.read_text(encoding="utf-8").splitlines():
    if ln.startswith("static/brand/og-card.png | "):
        parts = ln.split(" | ", 2)
        parts[1] = "0" * 64
        ln = " | ".join(parts)
    lines.append(ln)
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
expect_fail "drift against approved-assets.txt is caught" "approved-assets.txt" "$work/drift"

# 4. Missing public-placeholders.json.
mk_copy "$work/no-manifest"
rm "$work/no-manifest/brand/public-placeholders.json"
expect_fail "missing public-placeholders.json is caught" "missing" "$work/no-manifest"

# 5. Empty placeholders object (blind-check guard).
mk_copy "$work/empty"
printf '{"placeholders": {}}\n' >"$work/empty/brand/public-placeholders.json"
expect_fail "empty placeholders mapping is caught" "no placeholders" "$work/empty"

if ((failures > 0)); then
    printf '%d failure(s)\n' "$failures"
    exit 1
fi
echo "all public-assets tests passed"
