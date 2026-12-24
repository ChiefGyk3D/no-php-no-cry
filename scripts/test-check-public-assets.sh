#!/usr/bin/env bash
# Tests for scripts/check-public-assets.py and scripts/gen-placeholder-assets.py:
# the real repository passes, and scratch copies with a replaced placeholder, a
# missing placeholder, drift against brand/approved-assets.txt, a missing
# manifest, an empty mapping, unlisted static/brand/ files, symlinks, missing
# required entries, a diverged featured.png hash, coordinated asset+manifest
# edits, unpinned manifest additions, or symlinked generator paths each fail
# closed.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tool="$root/scripts/check-public-assets.py"
gen_tool="$root/scripts/gen-placeholder-assets.py"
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

# 22. Coordinated edit replacing a post featured header AND updating BOTH
# brand/public-placeholders.json and brand/approved-assets.txt (R1-01).
mk_copy "$work/coord-post-header"
printf 'private-post-header-coordinated' >"$work/coord-post-header/content/posts/my-ai-harness-is-the-shit/featured.webp"
python3 -I - "$work/coord-post-header" "content/posts/my-ai-harness-is-the-shit/featured.webp" <<'PY'
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
rel = sys.argv[2]
mpath = root / "brand/public-placeholders.json"
apath = root / "brand/approved-assets.txt"
digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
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
expect_fail "coordinated post header and manifest edit is caught" "pinned placeholder" "$work/coord-post-header"

# 23. Coordinated edit replacing a journal featured header AND updating BOTH
# brand/public-placeholders.json and brand/approved-assets.txt (R1-01).
mk_copy "$work/coord-journal-header"
printf 'private-journal-header-coordinated' >"$work/coord-journal-header/content/journal/running-key-rotation-through-doppler/featured.webp"
python3 -I - "$work/coord-journal-header" "content/journal/running-key-rotation-through-doppler/featured.webp" <<'PY'
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
rel = sys.argv[2]
mpath = root / "brand/public-placeholders.json"
apath = root / "brand/approved-assets.txt"
digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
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
expect_fail "coordinated journal header and manifest edit is caught" "pinned placeholder" "$work/coord-journal-header"

# 24. Coordinated edit adding an unpinned file under static/brand/ to BOTH
# brand/public-placeholders.json and brand/approved-assets.txt (R1-01).
mk_copy "$work/coord-unpinned"
printf 'unpinned-private-art' >"$work/coord-unpinned/static/brand/extra-private.png"
python3 -I - "$work/coord-unpinned" "static/brand/extra-private.png" <<'PY'
import hashlib, json, pathlib, sys
root = pathlib.Path(sys.argv[1])
rel = sys.argv[2]
mpath = root / "brand/public-placeholders.json"
apath = root / "brand/approved-assets.txt"
digest = hashlib.sha256((root / rel).read_bytes()).hexdigest()
data = json.loads(mpath.read_text(encoding="utf-8"))
data["placeholders"][rel] = digest
mpath.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
with apath.open("a", encoding="utf-8") as fh:
    fh.write(f"{rel} | {digest} | injected | test\n")
PY
expect_fail "coordinated unpinned static/brand/ addition is caught" "unpinned placeholder path" "$work/coord-unpinned"

# 25. Generator refuses a pre-placed symlink at a featured.webp output path
# without touching the external target (R1-02).
mkdir -p "$work/gen-sym-target/brand" "$work/gen-sym-target/content/posts/my-ai-harness-is-the-shit"
cp "$root/brand/tokens.json" "$work/gen-sym-target/brand/tokens.json"
printf 'outside-sentinel-bytes' >"$work/outside-sentinel.txt"
ln -s "$work/outside-sentinel.txt" "$work/gen-sym-target/content/posts/my-ai-harness-is-the-shit/featured.webp"
gen_rc=0
gen_out="$(python3 -I "$gen_tool" --out-root "$work/gen-sym-target" 2>&1)" || gen_rc=$?
if [[ $gen_rc -eq 0 ]]; then
    bad "generator symlink target check (expected failure, got exit 0)"
elif ! grep -q -- "symlink" <<<"$gen_out"; then
    bad "generator symlink target check (failed without 'symlink'): $gen_out"
elif [[ "$(cat "$work/outside-sentinel.txt")" != "outside-sentinel-bytes" ]]; then
    bad "generator modified external file through symlink target"
else
    ok "generator refuses symlinked featured.webp output without touching outside target"
fi

# 26. Generator refuses a symlinked parent directory along the output path
# without writing into the outside directory (R1-02).
mkdir -p "$work/gen-sym-dir/brand" "$work/gen-sym-dir/content/posts" "$work/outside-dir"
cp "$root/brand/tokens.json" "$work/gen-sym-dir/brand/tokens.json"
ln -s "$work/outside-dir" "$work/gen-sym-dir/content/posts/my-ai-harness-is-the-shit"
gen_rc=0
gen_out="$(python3 -I "$gen_tool" --out-root "$work/gen-sym-dir" 2>&1)" || gen_rc=$?
if [[ $gen_rc -eq 0 ]]; then
    bad "generator symlink parent dir check (expected failure, got exit 0)"
elif ! grep -q -- "symlink" <<<"$gen_out"; then
    bad "generator symlink parent dir check (failed without 'symlink'): $gen_out"
elif [[ -n "$(find "$work/outside-dir" -mindepth 1 -print -quit)" ]]; then
    bad "generator wrote files into outside directory through symlinked parent"
else
    ok "generator refuses symlinked parent directory without touching outside dir"
fi

# 27. Generator refuses a symlinked --out-root (including trailing slash and
# nested subdirectory under a symlinked parent) (R1-02).
mkdir -p "$work/outside-root/brand" "$work/outside-root/nested/brand"
cp "$root/brand/tokens.json" "$work/outside-root/brand/tokens.json"
cp "$root/brand/tokens.json" "$work/outside-root/nested/brand/tokens.json"
ln -s "$work/outside-root" "$work/sym-out-root"
gen_rc=0
gen_out="$(python3 -I "$gen_tool" --out-root "$work/sym-out-root/" 2>&1)" || gen_rc=$?
if [[ $gen_rc -eq 0 ]]; then
    bad "generator symlink --out-root check (expected failure, got exit 0)"
elif ! grep -q -- "symlink" <<<"$gen_out"; then
    bad "generator symlink --out-root check (failed without 'symlink'): $gen_out"
elif [[ -d "$work/outside-root/static" || -d "$work/outside-root/content" ]]; then
    bad "generator created outputs through symlinked --out-root"
else
    ok "generator refuses symlinked --out-root without touching outside dir"
fi
gen_rc=0
gen_out="$(python3 -I "$gen_tool" --out-root "$work/sym-out-root/nested" 2>&1)" || gen_rc=$?
if [[ $gen_rc -eq 0 ]]; then
    bad "generator nested symlink --out-root check (expected failure, got exit 0)"
elif ! grep -q -- "symlink" <<<"$gen_out"; then
    bad "generator nested symlink --out-root check (failed without 'symlink'): $gen_out"
elif [[ -d "$work/outside-root/nested/static" || -d "$work/outside-root/nested/content" ]]; then
    bad "generator created outputs through symlinked --out-root parent"
else
    ok "generator refuses symlinked parent component in --out-root"
fi

# 28. Direct confined writer checks (catches symlink/non-regular targets even
# without preflight, and verifies atomic regular-file writes with no .tmp debris).
if python3 -I - "$gen_tool" "$work" <<'PY'
import importlib.util, os, pathlib, stat, sys

tool_path = pathlib.Path(sys.argv[1])
work = pathlib.Path(sys.argv[2])
spec = importlib.util.spec_from_file_location("gen_placeholder_assets", tool_path)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

base = work / "direct-writer"
base.mkdir()
outside_file = work / "direct-outside.txt"
outside_file.write_text("unchanged", encoding="utf-8")
outside_dir = work / "direct-outside-dir"
outside_dir.mkdir()

root_fd = mod.open_out_root(base)
try:
    # (a) Clean atomic write creates parent dirs and leaves no .tmp debris.
    digest, size = mod.write_confined_bytes(
        root_fd, "content/posts/sample/featured.webp", b"clean-bytes"
    )
    assert size == len(b"clean-bytes"), f"unexpected size {size}"
    target = base / "content/posts/sample/featured.webp"
    assert stat.S_ISREG(target.lstat().st_mode)
    assert target.read_bytes() == b"clean-bytes"
    leftovers = [p.name for p in target.parent.iterdir() if p.name != "featured.webp"]
    assert not leftovers, f"leftover temp files: {leftovers}"

    # (b) Direct write to pre-placed symlink target fails closed without modifying outside file.
    sym_target = base / "content/posts/sample/sym.webp"
    sym_target.symlink_to(outside_file)
    try:
        mod.write_confined_bytes(root_fd, "content/posts/sample/sym.webp", b"evil")
    except SystemExit as exc:
        assert "symlink" in str(exc), f"unexpected message: {exc}"
    else:
        raise AssertionError("write_confined_bytes allowed symlink target")
    assert outside_file.read_text(encoding="utf-8") == "unchanged"

    # (c) Direct write through symlinked parent dir fails closed without touching outside dir.
    (base / "content/posts/symdir").symlink_to(outside_dir)
    try:
        mod.write_confined_bytes(root_fd, "content/posts/symdir/featured.webp", b"evil")
    except SystemExit as exc:
        assert "symlink" in str(exc), f"unexpected message: {exc}"
    else:
        raise AssertionError("write_confined_bytes allowed symlink parent dir")
    assert not list(outside_dir.iterdir())
finally:
    os.close(root_fd)
PY
then
    ok "confined atomic writer rejects symlinks directly and leaves no temp files"
else
    bad "confined atomic writer direct test failed"
fi

# 29. End-to-end clean generator run when Pillow is available.
if python3 -I -c "import PIL" >/dev/null 2>&1; then
    mkdir -p "$work/gen-clean/brand"
    cp "$root/brand/tokens.json" "$work/gen-clean/brand/tokens.json"
    if gen_clean_out="$(python3 -I "$gen_tool" --out-root "$work/gen-clean" 2>&1)"; then
        gen_count="$(printf '%s\n' "$gen_clean_out" | wc -l)"
        tmp_leftovers="$(find "$work/gen-clean" -name '.*.tmp' | wc -l)"
        if [[ "$gen_count" -ne 25 ]]; then
            bad "clean generator expected 25 output lines, got $gen_count"
        elif [[ "$tmp_leftovers" -ne 0 ]]; then
            bad "clean generator left $tmp_leftovers temporary file(s)"
        elif ! cmp -s "$work/gen-clean/static/brand/og-card.png" "$work/gen-clean/content/posts/new-site-no-php/featured.png"; then
            bad "clean generator featured.png does not match og-card.png"
        elif ! python3 -I - "$work/gen-clean" "$gen_clean_out" <<'PY'
import pathlib, stat, sys
root = pathlib.Path(sys.argv[1])
lines = [ln.strip() for ln in sys.argv[2].splitlines() if ln.strip()]
assert len(lines) == 25, len(lines)
for ln in lines:
    rel = ln.split(" | ", 1)[0]
    p = root / rel
    st = p.lstat()
    assert stat.S_ISREG(st.st_mode) and not stat.S_ISLNK(st.st_mode), rel
    assert st.st_size > 0, rel
PY
        then
            bad "clean generator outputs were not all non-empty regular files"
        else
            ok "clean generator produces 25 regular files with zero temp leftovers"
        fi
    else
        bad "clean generator failed: $gen_clean_out"
    fi
fi

if ((failures > 0)); then
    printf '%d failure(s)\n' "$failures"
    exit 1
fi
echo "all public-assets tests passed"
