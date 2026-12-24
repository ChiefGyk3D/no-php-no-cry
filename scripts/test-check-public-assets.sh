#!/usr/bin/env bash
# Tests for scripts/check-public-assets.py: the real repository passes, and
# scratch copies with a replaced placeholder, a missing placeholder, drift
# against brand/approved-assets.txt, a missing manifest, an empty mapping,
# unlisted static/brand/ files, symlinks, missing required entries, or a
# diverged featured.png hash each fail loudly.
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
    mkdir -p "$1"
    cp -R "$root/brand" "$root/static" "$1/"
    python3 -I - "$root" "$1" <<'PY'
import json, pathlib, shutil, sys
src_root = pathlib.Path(sys.argv[1])
dst_root = pathlib.Path(sys.argv[2])
data = json.loads(
    (src_root / "brand/public-placeholders.json").read_text(encoding="utf-8")
)
for rel in sorted(data["placeholders"]):
    if not rel.startswith("content/"):
        continue
    src = src_root / rel
    dst = dst_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
PY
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

# 6. Unlisted file directly under static/brand/ (R1-06).
mk_copy "$work/unlisted-direct"
printf 'private-mascot-bytes' >"$work/unlisted-direct/static/brand/leaked-mascot.png"
expect_fail "unlisted file under static/brand/ is caught" "unlisted file" "$work/unlisted-direct"

# 7. Unlisted file in a subdirectory under static/brand/ (R1-06).
mk_copy "$work/unlisted-subdir"
mkdir -p "$work/unlisted-subdir/static/brand/extra"
printf 'private-mascot-bytes' >"$work/unlisted-subdir/static/brand/extra/secret.png"
expect_fail "unlisted file in static/brand/ subdir is caught" "unlisted file" "$work/unlisted-subdir"

# 8. Symlinked public-placeholders.json manifest.
mk_copy "$work/sym-manifest"
mv "$work/sym-manifest/brand/public-placeholders.json" "$work/real-placeholders.json"
ln -s "$work/real-placeholders.json" "$work/sym-manifest/brand/public-placeholders.json"
expect_fail "symlinked public-placeholders.json is caught" "symlink" "$work/sym-manifest"

# 9. Symlinked approved-assets.txt manifest.
mk_copy "$work/sym-approved"
mv "$work/sym-approved/brand/approved-assets.txt" "$work/real-approved.txt"
ln -s "$work/real-approved.txt" "$work/sym-approved/brand/approved-assets.txt"
expect_fail "symlinked approved-assets.txt is caught" "symlink" "$work/sym-approved"

# 10. Symlinked parent directory of a checked target.
mk_copy "$work/sym-parent"
mv "$work/sym-parent/content/posts/new-site-no-php" "$work/sym-parent-real-post"
ln -s "$work/sym-parent-real-post" "$work/sym-parent/content/posts/new-site-no-php"
expect_fail "symlinked parent directory of target is caught" "symlink" "$work/sym-parent"

# 11. Symlinked placeholder leaf file.
mk_copy "$work/sym-leaf"
mv "$work/sym-leaf/static/brand/penguin-color.png" "$work/real-penguin-color.png"
ln -s "$work/real-penguin-color.png" "$work/sym-leaf/static/brand/penguin-color.png"
expect_fail "symlinked placeholder target file is caught" "symlink" "$work/sym-leaf"

# 12. Duplicate entry in brand/approved-assets.txt.
mk_copy "$work/dup-approved"
dup_line="$(grep '^static/brand/og-card\.png | ' "$work/dup-approved/brand/approved-assets.txt")"
printf '%s\n' "$dup_line" >>"$work/dup-approved/brand/approved-assets.txt"
expect_fail "duplicate entry in approved-assets.txt is caught" "duplicate path" "$work/dup-approved"

# 13. Malformed line in brand/approved-assets.txt.
mk_copy "$work/malformed-approved"
printf 'static/brand/bad-line-without-delimiters\n' >>"$work/malformed-approved/brand/approved-assets.txt"
expect_fail "malformed line in approved-assets.txt is caught" "malformed" "$work/malformed-approved"

# 14. Deleting content/posts/new-site-no-php/featured.png from
# brand/public-placeholders.json even after updating approved-assets.txt (R1-07).
mk_copy "$work/drop-featured"
printf 'private-featured-art-bytes' >"$work/drop-featured/content/posts/new-site-no-php/featured.png"
python3 -I - "$work/drop-featured" <<'PY'
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
mpath = root / "brand/public-placeholders.json"
apath = root / "brand/approved-assets.txt"
rel = "content/posts/new-site-no-php/featured.png"
fpath = root / rel
data = json.loads(mpath.read_text(encoding="utf-8"))
data["placeholders"].pop(rel)
mpath.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
lines = []
for ln in apath.read_text(encoding="utf-8").splitlines():
    if ln.startswith(rel + " | "):
        parts = ln.split(" | ", 2)
        parts[1] = digest
        ln = " | ".join(parts)
    lines.append(ln)
apath.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
expect_fail "deleting featured.png from public-placeholders.json is caught" "required placeholder path is missing" "$work/drop-featured"

# 15. Deleting a required static/brand/ entry from brand/public-placeholders.json.
mk_copy "$work/drop-brand-entry"
rm "$work/drop-brand-entry/static/brand/portrait-320.webp"
python3 -I - "$work/drop-brand-entry/brand/public-placeholders.json" <<'PY'
import json, pathlib, sys
mpath = pathlib.Path(sys.argv[1])
data = json.loads(mpath.read_text(encoding="utf-8"))
data["placeholders"].pop("static/brand/portrait-320.webp")
mpath.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_fail "deleting a required static/brand/ entry is caught" "required placeholder path is missing" "$work/drop-brand-entry"

# 16. Diverging content/posts/new-site-no-php/featured.png hash from
# static/brand/og-card.png (even when both manifests are updated to match).
mk_copy "$work/diverge-featured"
printf 'diverged-featured-art-bytes' >"$work/diverge-featured/content/posts/new-site-no-php/featured.png"
python3 -I - "$work/diverge-featured" <<'PY'
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
mpath = root / "brand/public-placeholders.json"
apath = root / "brand/approved-assets.txt"
rel = "content/posts/new-site-no-php/featured.png"
fpath = root / rel
digest = hashlib.sha256(fpath.read_bytes()).hexdigest()
data = json.loads(mpath.read_text(encoding="utf-8"))
data["placeholders"][rel] = digest
mpath.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
lines = []
for ln in apath.read_text(encoding="utf-8").splitlines():
    if ln.startswith(rel + " | "):
        parts = ln.split(" | ", 2)
        parts[1] = digest
        ln = " | ".join(parts)
    lines.append(ln)
apath.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
expect_fail "diverging featured.png hash from og-card.png is caught" "does not match static/brand/og-card.png" "$work/diverge-featured"

# 17. Replaced post featured header placeholder.
mk_copy "$work/replaced-post-header"
printf 'private-post-header-bytes' >"$work/replaced-post-header/content/posts/my-ai-harness-is-the-shit/featured.webp"
expect_fail "replaced post featured header placeholder is caught" "sha256 mismatch" "$work/replaced-post-header"

# 18. Missing post featured header placeholder.
mk_copy "$work/missing-post-header"
rm "$work/missing-post-header/content/posts/invalid-format-was-the-wrong-yubikey/featured.jpg"
expect_fail "missing post featured header placeholder is caught" "missing" "$work/missing-post-header"

# 19. Replaced journal featured header placeholder.
mk_copy "$work/replaced-journal-header"
printf 'private-journal-header-bytes' >"$work/replaced-journal-header/content/journal/the-modem-finally-survived-sleep/featured.webp"
expect_fail "replaced journal featured header placeholder is caught" "sha256 mismatch" "$work/replaced-journal-header"

# 20. Missing journal featured header placeholder.
mk_copy "$work/missing-journal-header"
rm "$work/missing-journal-header/content/journal/running-key-rotation-through-doppler/featured.webp"
expect_fail "missing journal featured header placeholder is caught" "missing" "$work/missing-journal-header"

# 21. Deleting a required post or journal featured header from
# brand/public-placeholders.json.
mk_copy "$work/drop-post-header"
python3 -I - "$work/drop-post-header/brand/public-placeholders.json" <<'PY'
import json, pathlib, sys
mpath = pathlib.Path(sys.argv[1])
data = json.loads(mpath.read_text(encoding="utf-8"))
data["placeholders"].pop("content/journal/the-modem-finally-survived-sleep/featured.webp")
mpath.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY
expect_fail "deleting a required journal featured header entry is caught" "required placeholder path is missing" "$work/drop-post-header"

if ((failures > 0)); then
    printf '%d failure(s)\n' "$failures"
    exit 1
fi
echo "all public-assets tests passed"
