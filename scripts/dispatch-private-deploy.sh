#!/usr/bin/env bash
# Trigger a workflow_dispatch run in the private assets repository for a verified
# main commit of this site.
#
# Reads PRIVATE_DEPLOY_DISPATCH_TOKEN from the environment, validates every input
# before making any network call, and passes the Authorization header to curl via
# stdin (-K -), never on the command line and never echoed to logs.
#
# Environment:
#   PRIVATE_ASSETS_REPO            owner/repo of the private assets repository
#   PRIVATE_ASSETS_WORKFLOW        workflow file name (e.g. deploy.yml)
#   PRIVATE_ASSETS_REF             branch or tag ref to dispatch (default: main)
#   SITE_SHA                       40-char lowercase hex commit SHA of this repo
#   PRIVATE_DEPLOY_DISPATCH_TOKEN  GitHub fine-grained token with Actions: write
#   GH_API_BASE                    override for tests (default: https://api.github.com)
set -euo pipefail

: "${PRIVATE_ASSETS_REPO:?PRIVATE_ASSETS_REPO is not set}"
: "${PRIVATE_ASSETS_WORKFLOW:?PRIVATE_ASSETS_WORKFLOW is not set}"
: "${SITE_SHA:?SITE_SHA is not set}"
: "${PRIVATE_DEPLOY_DISPATCH_TOKEN:?PRIVATE_DEPLOY_DISPATCH_TOKEN is not set}"
ref="${PRIVATE_ASSETS_REF:-main}"
base="${GH_API_BASE:-https://api.github.com}"

# Validate all inputs strictly before any network call. Never echo the token.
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
if [[ ! "$PRIVATE_DEPLOY_DISPATCH_TOKEN" =~ ^[A-Za-z0-9_.-]{20,300}$ ]]; then
    echo "::error title=Private deploy dispatch::the dispatch token is not 20 to 300 characters of letters, digits, underscore, dot and hyphen"
    exit 1
fi

url="$base/repos/$PRIVATE_ASSETS_REPO/actions/workflows/$PRIVATE_ASSETS_WORKFLOW/dispatches"
payload="{\"ref\":\"$ref\",\"inputs\":{\"site_sha\":\"$SITE_SHA\"}}"
body="$(mktemp)"
trap 'rm -f "$body"' EXIT

dispatch_req() {
    printf 'header = "Authorization: Bearer %s"\n' "$PRIVATE_DEPLOY_DISPATCH_TOKEN" |
        timeout -k 5 30 curl -sS -K - \
            --connect-timeout 10 \
            --max-time 25 \
            -H 'Accept: application/vnd.github+json' \
            -H 'X-GitHub-Api-Version: 2022-11-28' \
            -H 'Content-Type: application/json' \
            -o "$body" \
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
