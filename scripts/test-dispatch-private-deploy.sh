#!/usr/bin/env bash
# Tests for scripts/dispatch-private-deploy.sh against a local fake GitHub API
# on 127.0.0.1 (no real network). Verifies that HTTP 204 succeeds with the exact
# path, headers and JSON payload, that non-204 fails loudly, and that invalid
# inputs and hostile tokens fail before making any network request without
# echoing the token.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script="$root/scripts/dispatch-private-deploy.sh"
mkdir -p "$root/tmp"
work="$(mktemp -d "$root/tmp/dispatch-private.XXXXXX")"
server_pid=""
stop_server() {
    if [[ -n "$server_pid" ]]; then
        kill "$server_pid" 2>/dev/null || true
        wait "$server_pid" 2>/dev/null || true
        server_pid=""
    fi
}
trap 'stop_server; rm -rf "$work"' EXIT

sha="0123456789abcdef0123456789abcdef01234567"
token="synthetic-dispatch_0123456789.AB-cd"

# start_server <post-status>: sets $api and clears the request log.
start_server() {
    stop_server
    rm -f "$work/port" "$work/requests"
    POST_STATUS="$1" PORTFILE="$work/port" LOG="$work/requests" python3 -I -c '
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

post_status = int(os.environ["POST_STATUS"])
log = os.environ["LOG"]

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n).decode()
        auth = self.headers.get("Authorization")
        accept = self.headers.get("Accept")
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"{self.command} {self.path} auth={auth} accept={accept} body={body}\n")
        self.send_response(post_status)
        if post_status != 204:
            self.send_header("Content-Type", "application/json")
        self.end_headers()
        if post_status != 204:
            self.wfile.write(b"{}")
    def log_message(self, *a):
        pass

srv = HTTPServer(("127.0.0.1", 0), H)
with open(os.environ["PORTFILE"], "w", encoding="utf-8") as f:
    f.write(str(srv.server_address[1]))
srv.serve_forever()
' &
    server_pid=$!
    for ((i = 0; i < 50; i++)); do
        [[ -s "$work/port" ]] && break
        sleep 0.1
    done
    [[ -s "$work/port" ]] || {
        echo "fake API did not start" >&2
        exit 1
    }
    api="http://127.0.0.1:$(cat "$work/port")"
    : >"$work/requests"
}

# run <extra env...>: runs the script, stores output in $work/out, sets $rc.
run() {
    rc=0
    env NO_PROXY=127.0.0.1 \
        no_proxy=127.0.0.1 \
        PRIVATE_ASSETS_REPO="ChiefGyk3D/private-site" \
        PRIVATE_ASSETS_WORKFLOW="deploy-staging.yml" \
        SITE_SHA="$sha" \
        PRIVATE_DEPLOY_DISPATCH_TOKEN="$token" \
        GH_API_BASE="$api" "$@" \
        bash "$script" >"$work/out" 2>&1 || rc=$?
}

fail() {
    echo "FAIL: $1" >&2
    sed 's/^/  | /' "$work/out" >&2 || true
    sed 's/^/  req| /' "$work/requests" >&2 || true
    exit 1
}

# 1. Valid 204 succeeds with exact path, headers, payload, and no token leak.
start_server 204
run
[[ "$rc" -eq 0 ]] || fail "valid 204 dispatch should pass (rc=$rc)"
grep -q "Dispatched ChiefGyk3D/private-site/deploy-staging.yml on ref main for site_sha $sha." "$work/out" ||
    fail "missing dispatch confirmation line"
[[ "$(grep -c '^POST ' "$work/requests")" -eq 1 ]] || fail "expected exactly one POST"
grep -q '^POST /repos/ChiefGyk3D/private-site/actions/workflows/deploy-staging.yml/dispatches ' "$work/requests" ||
    fail "wrong dispatch API path"
grep -q "auth=Bearer $token " "$work/requests" || fail "bearer token header missing"
grep -q 'accept=application/vnd.github+json ' "$work/requests" || fail "Accept header missing"
grep -qF "body={\"ref\":\"main\",\"inputs\":{\"site_sha\":\"$sha\"}}" "$work/requests" ||
    fail "unexpected JSON payload"
! grep -qF "$token" "$work/out" || fail "token leaked into stdout/stderr"
echo "ok: valid 204 dispatch succeeds"

# 2. Custom PRIVATE_ASSETS_REF is forwarded.
start_server 204
run PRIVATE_ASSETS_REF="release/v1"
[[ "$rc" -eq 0 ]] || fail "custom ref should pass (rc=$rc)"
grep -qF "body={\"ref\":\"release/v1\",\"inputs\":{\"site_sha\":\"$sha\"}}" "$work/requests" ||
    fail "custom ref not in payload"
echo "ok: custom PRIVATE_ASSETS_REF forwarded"

# 3. Non-204 responses fail loudly.
for code in 200 401 403 404 422 500; do
    start_server "$code"
    run
    [[ "$rc" -ne 0 ]] || fail "HTTP $code must fail"
    ! grep -q '^Dispatched ' "$work/out" || fail "HTTP $code must not claim success"
    grep -q "returned HTTP $code" "$work/out" || fail "HTTP $code must be named in error"
    ! grep -qF "$token" "$work/out" || fail "token leaked on HTTP $code"
done
echo "ok: non-204 responses fail loudly"

# 4. Invalid inputs fail before any network request.
start_server 204
for pair in \
    "PRIVATE_ASSETS_REPO=no-slash" \
    "PRIVATE_ASSETS_REPO=a/b/c" \
    "PRIVATE_ASSETS_REPO=ChiefGyk3D/../other" \
    "PRIVATE_ASSETS_REPO=ChiefGyk3D/bad repo" \
    "PRIVATE_ASSETS_WORKFLOW=deploy.sh" \
    "PRIVATE_ASSETS_WORKFLOW=sub/deploy.yml" \
    "PRIVATE_ASSETS_WORKFLOW=../deploy.yml" \
    "PRIVATE_ASSETS_REF=../main" \
    "PRIVATE_ASSETS_REF=/main" \
    "PRIVATE_ASSETS_REF=main branch" \
    "SITE_SHA=deadbeef" \
    "SITE_SHA=0123456789ABCDEF0123456789ABCDEF01234567" \
    "SITE_SHA=zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz" \
    "GH_API_BASE=https://evil.example" \
    "GH_API_BASE=http://api.github.com" \
    "GH_API_BASE=https://api.github.com/extra" \
    "GH_API_BASE=http://127.0.0.1" \
    "GH_API_BASE=http://127.0.0.1:8080/path" \
    "GH_API_BASE=http://127.0.0.1:80@evil.example" \
    "GH_API_BASE=file:///etc/passwd"; do
    key="${pair%%=*}"
    val="${pair#*=}"
    run "$key=$val"
    [[ "$rc" -ne 0 ]] || fail "invalid $pair must fail"
    [[ ! -s "$work/requests" ]] || fail "invalid $pair made a network request"
    ! grep -qF "$token" "$work/out" || fail "token leaked on invalid $pair"
done
echo "ok: invalid inputs and GH_API_BASE values rejected before any request"

# 5. Hostile/malformed tokens fail before any network request and never echo.
start_server 204
good20="abcdefghij0123456789"
n=0
for bad in \
    "${good20}\"" \
    "${good20}'quote" \
    "${good20}:colon" \
    "${good20}"$'\r' \
    "${good20}"$'\n' \
    "${good20}"$'\x1b'"esc" \
    "${good20}"$'\t'"tab" \
    "${good20}\""$'\n''url = "http://127.0.0.1:1/x"' \
    "${good20} more" \
    "${good20:0:19}" \
    "$(python3 -I -c 'print("a" * 4097)')"; do
    n=$((n + 1))
    run PRIVATE_DEPLOY_DISPATCH_TOKEN="$bad"
    [[ "$rc" -ne 0 ]] || fail "hostile token case $n must fail"
    [[ ! -s "$work/requests" ]] || fail "hostile token case $n made a request"
    grep -q "token" "$work/out" || fail "hostile token case $n did not report invalid token"
    while IFS= read -r piece; do
        piece="${piece%$'\r'}"
        [[ ${#piece} -ge 8 ]] || continue
        ! grep -qF -- "$piece" "$work/out" || fail "hostile token case $n echoed token"
    done <<<"$bad"
done
echo "ok: $n hostile tokens rejected with no request and no echo"

# 6. Boundary token lengths (20 and 4096 chars) succeed.
start_server 204
run PRIVATE_DEPLOY_DISPATCH_TOKEN="$good20"
[[ "$rc" -eq 0 ]] || fail "20-char token should pass"
tok4096="$(python3 -I -c 'print("a" * 4096)')"
run PRIVATE_DEPLOY_DISPATCH_TOKEN="$tok4096"
[[ "$rc" -eq 0 ]] || fail "4096-char token should pass"
grep -qF "auth=Bearer $tok4096 " "$work/requests" || fail "4096-char token not forwarded intact"
! grep -qF "$tok4096" "$work/out" || fail "4096-char token leaked into stdout/stderr"
echo "ok: boundary token lengths (20 and 4096) accepted"

# 7. RFC 6750 b64token characters (+, /, =, ~) succeed and never echo.
start_server 204
b64token="synthetic-b64_0123+4567/89ab~cdef.=="
run PRIVATE_DEPLOY_DISPATCH_TOKEN="$b64token"
[[ "$rc" -eq 0 ]] || fail "b64token with +/=~ should pass (rc=$rc)"
grep -qF "auth=Bearer $b64token " "$work/requests" || fail "b64token not forwarded intact"
! grep -qF "$b64token" "$work/out" || fail "b64token leaked into stdout/stderr"
echo "ok: RFC 6750 b64token characters (+/=~) accepted"

echo "all dispatch-private-deploy tests passed"
