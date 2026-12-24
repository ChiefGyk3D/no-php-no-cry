#!/usr/bin/env bash
# Trigger a workflow_dispatch run in the private assets repository for a verified
# main commit of this site.
#
# Reads PRIVATE_DEPLOY_DISPATCH_TOKEN from the environment, validates every input
# before making any network call, and passes only the Authorization header line
# to curl via stdin (-H @-), never on the command line, never as curl config,
# and never echoed to logs.
#
# Environment:
#   PRIVATE_ASSETS_REPO            owner/repo of the private assets repository
#   PRIVATE_ASSETS_WORKFLOW        workflow file name (e.g. deploy-staging.yml)
#   PRIVATE_ASSETS_REF             branch or tag ref to dispatch (default: main)
#   SITE_SHA                       40-char lowercase hex commit SHA of this repo
#   PRIVATE_DEPLOY_DISPATCH_TOKEN  GitHub fine-grained token with Actions: write
#   GH_API_BASE                    override for tests (default: https://api.github.com;
#                                  only https://api.github.com or http://127.0.0.1:<port>)
set -euo pipefail
export LC_ALL=C

: "${PRIVATE_ASSETS_REPO:?PRIVATE_ASSETS_REPO is not set}"
: "${PRIVATE_ASSETS_WORKFLOW:?PRIVATE_ASSETS_WORKFLOW is not set}"
: "${SITE_SHA:?SITE_SHA is not set}"
: "${PRIVATE_DEPLOY_DISPATCH_TOKEN:?PRIVATE_DEPLOY_DISPATCH_TOKEN is not set}"
ref="${PRIVATE_ASSETS_REF:-main}"
base="${GH_API_BASE:-https://api.github.com}"

# Validate all inputs strictly before any network call. Never echo the token.
if [[ "$base" != "https://api.github.com" && ! "$base" =~ ^http://127\.0\.0\.1:[0-9]+$ ]]; then
    echo "::error title=Private deploy dispatch::GH_API_BASE must be https://api.github.com or http://127.0.0.1:<port>"
    exit 1
fi
if [[ ! "$PRIVATE_ASSETS_REPO" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || [[ "$PRIVATE_ASSETS_REPO" == *".."* ]]; then
    echo "::error title=Private deploy dispatch::PRIVATE_ASSETS_REPO is not a valid owner/repo"
    exit 1
fi
if [[ ! "$PRIVATE_ASSETS_WORKFLOW" =~ ^[A-Za-z0-9_.-]+\.ya?ml$ ]] || [[ "$PRIVATE_ASSETS_WORKFLOW" == *".."* ]]; then
    echo "::error title=Private deploy dispatch::PRIVATE_ASSETS_WORKFLOW is not a valid workflow file name"
    exit 1
fi
if [[ ! "$ref" =~ ^[A-Za-z0-9._/-]{1,100}$ ]] || [[ "$ref" == *".."* ]] || [[ "$ref" == /* ]] || [[ "$ref" == */ ]]; then
    echo "::error title=Private deploy dispatch::PRIVATE_ASSETS_REF has unexpected characters"
    exit 1
fi
if [[ ! "$SITE_SHA" =~ ^[0-9a-f]{40}$ ]]; then
    echo "::error title=Private deploy dispatch::SITE_SHA is not a 40-character lowercase hex SHA"
    exit 1
fi
if ! ((${#PRIVATE_DEPLOY_DISPATCH_TOKEN} >= 20 && ${#PRIVATE_DEPLOY_DISPATCH_TOKEN} <= 4096)) ||
    [[ ! "$PRIVATE_DEPLOY_DISPATCH_TOKEN" =~ ^[A-Za-z0-9._~+/=-]+$ ]]; then
    echo "::error title=Private deploy dispatch::the dispatch token must be 20 to 4096 RFC 6750 b64token characters ([A-Za-z0-9._~+/=-])"
    exit 1
fi

url="$base/repos/$PRIVATE_ASSETS_REPO/actions/workflows/$PRIVATE_ASSETS_WORKFLOW/dispatches"
payload="{\"ref\":\"$ref\",\"inputs\":{\"site_sha\":\"$SITE_SHA\"}}"

dispatch_req() {
    printf 'Authorization: Bearer %s\n' "$PRIVATE_DEPLOY_DISPATCH_TOKEN" |
        timeout -k 5 30 curl --disable -sS -H @- \
            --connect-timeout 10 \
            --max-time 25 \
            -H 'Accept: application/vnd.github+json' \
            -H 'X-GitHub-Api-Version: 2022-11-28' \
            -H 'Content-Type: application/json' \
            -o /dev/null \
            -w '%{http_code}' \
            -X POST \
            --data "$payload" \
            "$url"
}

status=""
if ! status="$(dispatch_req)"; then
    echo "::error title=Private deploy dispatch::curl failed dispatching $PRIVATE_ASSETS_REPO/$PRIVATE_ASSETS_WORKFLOW"
    exit 1
fi

if [[ "$status" != "204" ]]; then
    echo "::error title=Private deploy dispatch::dispatching $PRIVATE_ASSETS_REPO/$PRIVATE_ASSETS_WORKFLOW (ref $ref) returned HTTP $status (expected 204)"
    exit 1
fi

echo "Dispatched $PRIVATE_ASSETS_REPO/$PRIVATE_ASSETS_WORKFLOW on ref $ref for site_sha $SITE_SHA."
