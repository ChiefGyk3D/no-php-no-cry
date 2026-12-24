#!/usr/bin/env bash
# Test for the deploy workflow's Doppler steps: in both the direct Cloudflare
# deploy job and the private-assets dispatch job, the Doppler project, config,
# and identity-id come from repository variables (never hardcoded), each names
# list is strictly scoped to its required credentials, and empty variables fail
# before anything is fetched. The real workflow must pass; mutated copies must
# fail.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
wf="$root/.github/workflows/deploy.yml"
failures=0

# check <file>: exit 0 when both doppler-secrets steps are configured correctly.
check() {
    python3 -I - "$1" <<'PY'
import re, sys

text = open(sys.argv[1], encoding="utf-8").read()
jobs_start = text.find("\njobs:\n")
if jobs_start < 0:
    sys.exit("no jobs section")

job_bodies = {}
cur = None
for line in text[jobs_start + 7 :].splitlines():
    m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
    if m:
        cur = m.group(1)
        job_bodies[cur] = []
    elif cur is not None:
        job_bodies[cur].append(line)

def check_job(
    job_name,
    want_config,
    want_identity,
    want_names,
    required_guards,
    *,
    want_export=None,
    want_required=None,
    forbid_env_token=None,
    require_output_expr=None,
    require_if_substr=None,
):
    errs = []
    if job_name not in job_bodies:
        return [f"missing job {job_name}"]
    body = "\n".join(job_bodies[job_name]) + "\n"
    matches = list(re.finditer(r"uses: [^\n]*doppler-secrets@[^\n]*\n\s+with:\n((?:\s+[^\n]+\n)+)", body))
    if len(matches) != 1:
        return [f"{job_name}: expected 1 doppler-secrets step, found {len(matches)}"]
    block = matches[0].group(1)
    def val(key):
        k = re.search(rf"^\s+{key}:\s*(.+?)\s*$", block, re.M)
        return k.group(1) if k else None
    if val("project") != "${{ vars.DOPPLER_PROJECT }}":
        errs.append(f"{job_name}: project is not vars.DOPPLER_PROJECT")
    if val("config") != want_config:
        errs.append(f"{job_name}: config is not {want_config}")
    if val("identity-id") != want_identity:
        errs.append(f"{job_name}: identity-id is not {want_identity}")
    names = val("names")
    if names is None or sorted(re.split(r"[,\s]+", names.strip("'\""))) != sorted(want_names):
        errs.append(f"{job_name}: names is not exactly {want_names}")
    if want_export is not None:
        exp = val("export")
        if exp is None or exp.strip("'\"") != want_export:
            errs.append(f"{job_name}: export is not {want_export}")
    if want_required is not None:
        req = val("required")
        if req is None or req.strip("'\"") != want_required:
            errs.append(f"{job_name}: required is not {want_required}")
    if forbid_env_token is not None and f"env.{forbid_env_token}" in body:
        errs.append(f"{job_name}: must not read env.{forbid_env_token}")
    if require_output_expr is not None and require_output_expr not in body:
        errs.append(f"{job_name}: missing {require_output_expr}")
    if require_if_substr is not None:
        m_if = re.search(r"^\s+if:\s*(.+)$", body, re.M)
        if not m_if or require_if_substr not in m_if.group(1):
            errs.append(f"{job_name}: job if condition missing {require_if_substr}")
    for var in required_guards:
        if f'-z "${{{var}:-}}"' not in body:
            errs.append(f"{job_name}: no empty-variable guard for {var}")
    return errs

errs = []
errs += check_job(
    "deploy",
    "${{ vars.DOPPLER_CONFIG }}",
    "${{ vars.DOPPLER_CLOUDFLARE_IDENTITY_ID }}",
    ["CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN"],
    ["DOPPLER_PROJECT", "DOPPLER_CONFIG", "DOPPLER_CLOUDFLARE_IDENTITY_ID"],
    require_if_substr="vars.PRIVATE_DEPLOY_ENABLED != 'true'",
)
errs += check_job(
    "dispatch-private",
    "${{ vars.DOPPLER_DISPATCH_CONFIG }}",
    "${{ vars.DOPPLER_DISPATCH_IDENTITY_ID }}",
    ["PRIVATE_DEPLOY_DISPATCH_TOKEN"],
    [
        "DOPPLER_PROJECT",
        "DOPPLER_DISPATCH_CONFIG",
        "DOPPLER_DISPATCH_IDENTITY_ID",
        "PRIVATE_ASSETS_REPO",
        "PRIVATE_ASSETS_WORKFLOW",
    ],
    want_export="outputs",
    want_required="true",
    forbid_env_token="PRIVATE_DEPLOY_DISPATCH_TOKEN",
    require_output_expr="fromJSON(steps.doppler.outputs.secrets).PRIVATE_DEPLOY_DISPATCH_TOKEN",
)
if errs:
    sys.exit("; ".join(errs))
PY
}

expect() { # expect <pass|fail> <label> <file>
    local rc=0
    check "$3" >/dev/null 2>&1 || rc=$?
    if [[ "$1" == pass && $rc -eq 0 ]] || [[ "$1" == fail && $rc -ne 0 ]]; then
        echo "ok: $2"
    else
        echo "FAIL: $2 (wanted $1, rc=$rc)"
        failures=$((failures + 1))
    fi
}

work="$(mktemp -d "${TMPDIR:-/tmp}/deploy-doppler-vars.XXXXXX")"
trap 'rm -rf "$work"' EXIT
mutate() { # mutate <name> <sed expression>
    sed -E "$2" "$wf" >"$work/$1.yml"
}

expect pass "the real workflow reads Doppler settings from variables in deploy and dispatch-private" "$wf"
mutate hard-project 's/^(\s+project:).*/\1 hardcoded/'
expect fail "a hardcoded project fails" "$work/hard-project.yml"
mutate hard-config 's/^\s+config:\s*\$\{\{ vars\.DOPPLER_CONFIG \}\}/          config: hardcoded/'
expect fail "a hardcoded deploy config fails" "$work/hard-config.yml"
mutate hard-dispatch-config 's/^\s+config:\s*\$\{\{ vars\.DOPPLER_DISPATCH_CONFIG \}\}/          config: hardcoded/'
expect fail "a hardcoded dispatch config fails" "$work/hard-dispatch-config.yml"
mutate hard-dispatch-id 's/^\s+identity-id:\s*\$\{\{ vars\.DOPPLER_DISPATCH_IDENTITY_ID \}\}/          identity-id: hardcoded/'
expect fail "a hardcoded dispatch identity-id fails" "$work/hard-dispatch-id.yml"
mutate no-names '/^\s+names:/d'
expect fail "a missing names list fails" "$work/no-names.yml"
mutate wide-names 's/^(\s+names:)\s*CLOUDFLARE_API_TOKEN,CLOUDFLARE_ACCOUNT_ID/\1 CLOUDFLARE_API_TOKEN,CLOUDFLARE_ACCOUNT_ID,EXTRA/'
expect fail "a wider deploy names list fails" "$work/wide-names.yml"
mutate wide-dispatch-names 's/^(\s+names:)\s*PRIVATE_DEPLOY_DISPATCH_TOKEN/\1 PRIVATE_DEPLOY_DISPATCH_TOKEN,EXTRA/'
expect fail "a wider dispatch names list fails" "$work/wide-dispatch-names.yml"
mutate no-guard 's/-z "\$\{DOPPLER_PROJECT:-\}"/-n "${DOPPLER_PROJECT:-}"/'
expect fail "a missing empty-variable guard fails" "$work/no-guard.yml"
mutate no-cf-id-guard 's/-z "\$\{DOPPLER_CLOUDFLARE_IDENTITY_ID:-\}"/-n "${DOPPLER_CLOUDFLARE_IDENTITY_ID:-}"/'
expect fail "a missing deploy identity-id empty-variable guard fails" "$work/no-cf-id-guard.yml"
mutate no-dispatch-guard 's/-z "\$\{DOPPLER_DISPATCH_CONFIG:-\}"/-n "${DOPPLER_DISPATCH_CONFIG:-}"/'
expect fail "a missing dispatch empty-variable guard fails" "$work/no-dispatch-guard.yml"
mutate dispatch-env-export 's/^(\s+export:)\s*outputs/\1 env/'
expect fail "dispatch-private with export: env fails" "$work/dispatch-env-export.yml"
mutate dispatch-no-required '/^\s+required:\s*"true"/d'
expect fail "dispatch-private without required: true fails" "$work/dispatch-no-required.yml"
mutate no-mutual-exclusion "s/ && vars\.PRIVATE_DEPLOY_ENABLED != 'true'//"
expect fail "deploy without PRIVATE_DEPLOY_ENABLED mutual exclusion fails" "$work/no-mutual-exclusion.yml"

# claims_ok <file>...: the names input is an export allow-list, not a fetch
# filter (the action reads the whole config). No workflow comment, doc or
# threat-model text may say the fetch is limited to the listed names.
claims_ok() {
    ! grep -n -i -E 'limits the fetch|fetch(es)? only (those|the) two|fetch is limited|workflow fetches only|exports every secret' "$@"
}
if claims_ok "$wf" "$root/docs/deploy.md" "$root/docs/threat-model/no-php-no-cry.threat-model.json" >"$work/claims.out"; then
    echo "ok: no text claims the fetch is limited to the listed names"
else
    echo "FAIL: text claims the fetch is limited:"
    cat "$work/claims.out"
    failures=$((failures + 1))
fi
printf 'names limits the fetch to two\n' >"$work/bad-claim.txt"
if claims_ok "$work/bad-claim.txt" >/dev/null; then
    echo "FAIL: a fetch-limited claim is not detected"
    failures=$((failures + 1))
else
    echo "ok: a fetch-limited claim is detected"
fi

if [[ $failures -gt 0 ]]; then
    echo "$failures failure(s)"
    exit 1
fi
