# Deploying to Cloudflare Pages

There are two deploy modes in `.github/workflows/deploy.yml`, plus the separate
production pipeline:

1. **Private-assets dispatch mode (`PRIVATE_DEPLOY_ENABLED=true`, used for ChiefGyk3D's
   dev host `test-blog.chiefgyk3d.com`):** this public repository ships only neutral
   placeholder brand, portrait, and frame art (`brand/public-placeholders.json`).
   After `build` and `gate` (`CI green`) pass on `main`, the `dispatch-private` job
   sends a `workflow_dispatch` event with `site_sha` to the private assets repository.
   That private workflow checks out this verified commit, overlays the real brand
   assets, rebuilds and checks the site, and deploys `test-blog.chiefgyk3d.com` using
   the existing auto-rotating Doppler Cloudflare credentials. Real brand assets never
   appear in public repository history or public GitHub Actions artifacts.
2. **Direct Cloudflare Pages deploy mode (`DEPLOY_ENABLED=true` with
   `PRIVATE_DEPLOY_ENABLED` unset or not `true`, available for forks and
   standalone deployments):** deploys the public repository build directly from
   `deploy.yml` (`deploy` and `smoke` jobs) using your own Doppler Cloudflare
   credentials and your own assets. When enabling `PRIVATE_DEPLOY_ENABLED`,
   disable or unset `DEPLOY_ENABLED`; `deploy` is also guarded by
   `vars.PRIVATE_DEPLOY_ENABLED != 'true'` so direct placeholder deploys never
   race private-assets staging deploys.
3. **Production pipeline (private repository):** builds and deploys the live apex
   (`chiefgyk3d.com`, live since 2026-11-10) from a pinned commit of this repository.
   See "Dev deploy versus the production pipeline" at the end of this page.

`.github/workflows/deploy.yml` runs on a push to `main` and on a manual run, never on
a pull request. It is not a required check: `CI green` stays the only gate, and a pull
request never needs a secret.

## How a deploy works

1. `build` installs the pinned Hugo (sha256 verified), builds, runs
   `scripts/check-output.sh` and `scripts/check-site-artifact.sh`, and uploads
   `public/` (containing only public placeholder brand art) as the `site` artifact.
   The artifact check fails on anything
   Cloudflare Pages treats as code or routing (`_worker.js`, a root
   `functions/` directory, any name beginning `_worker`), on a missing `_routes.json`, or one
   that is not the strict shape or differs byte for byte from
   `static/_routes.json`, on a `_headers`
   that differs byte for byte from `static/_headers`, and on a `_redirects`
   line that is not an internal `/from /to 301|302` rule (or more than 2000
   lines). CI runs it too.
2. `gate` (default branch, when either `DEPLOY_ENABLED == 'true'` or
   `PRIVATE_DEPLOY_ENABLED == 'true'`) polls the GitHub check-runs API for
   the check run named `CI green` on this commit (`scripts/wait-for-ci-green.sh`).
   Only check runs of the GitHub Actions app count, and the newest one (by
   start time, then id) decides: success lets the deploy continue, any other
   conclusion fails at once, a newest run still queued or running keeps
   waiting, and an older success never outweighs a newer failure. A run counts only if its
   check suite is the default branch's own (branch name, no pull request, same
   commit). Runs from any other suite are ignored entirely, so a newer run from
   a pull request or another ref can neither fail nor rescue the gate; with no
   trusted run the gate times out and fails. No result
   within 25 minutes fails. Override with `WAIT_TIMEOUT_SECONDS` and
   `POLL_INTERVAL_SECONDS` (defaults 1500 and 20). It needs only
   `checks: read`.
3. `dispatch-private` (when `PRIVATE_DEPLOY_ENABLED == 'true'`, needs `build` and
   `gate`, default branch only) runs `harden-runner` in `block` mode allowing only
   `api.doppler.com:443`, `api.github.com:443`, `github.com:443`, and
   `results-receiver.actions.githubusercontent.com:443`, checks out only
   `scripts/dispatch-private-deploy.sh`, verifies the required repository variables
   are set, fetches `PRIVATE_DEPLOY_DISPATCH_TOKEN` from a dedicated Doppler config
   over OIDC using `export: outputs` and `required: "true"` (so the token never
   enters `GITHUB_ENV` and reaches only the dispatch step), and POSTs
   `{"ref":"<ref>","inputs":{"site_sha":"<sha>"}}` to the private repository's
   `workflow_dispatch` endpoint (requiring HTTP 204).
   `scripts/dispatch-private-deploy.sh` validates every variable (including
   `GH_API_BASE`) before any network call and sends only the Authorization header
   to `curl` via stdin (`-H @-`, with `--disable`), never on a command line.
4. `deploy` (when `DEPLOY_ENABLED == 'true'` and `PRIVATE_DEPLOY_ENABLED != 'true'`,
   needs `build` and `gate`, default branch only) downloads the artifact, installs
   Wrangler from the lockfile in `deploy/` (`npm ci --ignore-scripts`, on Node 22,
   which Wrangler requires) and runs `scripts/check-site-artifact.sh` on the
   download, all before any secret exists. Then it checks that `DOPPLER_PROJECT`,
   `DOPPLER_CONFIG`, and `DOPPLER_CLOUDFLARE_IDENTITY_ID` are set, fetches the
   credentials, and runs `wrangler pages deploy`.
   Checked out: `deploy/`, `static/_headers` and two scripts. Repository code
   before the credentials load: `check-site-artifact.sh`. Repository code after:
   `scripts/ensure-pages-project.sh` only (two curl calls, the token and other
   inputs validated first, no package loaded). Dependabot bumps the lockfile
   weekly.
5. `smoke` (when direct `deploy` runs, needs `deploy`) runs
   `scripts/smoke-site.sh` against `SITE_URL`: on one page per
   template (home, post, journal entry, lists, tag, category, feed, a missing
   page) the expected status, exactly one Content-Security-Policy equal to the
   one in `static/_headers`, and `nosniff`; the served bytes of each page read
   for script elements (a page's own pinned script, such as `<script src=/copy.js></script>`
   on `/support/` or `<script src=/search.js></script>` on `/search/`, once; the
   same tag on any other page is refused, and so is any script when none is
   pinned), event handlers and `javascript:` URLs; the deployed pinned scripts
   (`/copy.js`, `/search.js`, `/share.js`) against their pinned hashes, and the pages that load them;
   and one 301 from the built `_redirects`.
   It does not crawl the site or inspect any file it does not fetch; the file
   rules (listed types, hash pin) are the build checks, run before deploy.

Repository variables (Settings, Secrets and variables, Actions, Variables):

| Variable | Default | Purpose |
| --- | --- | --- |
| `PRIVATE_DEPLOY_ENABLED` | unset (dispatch skipped) | Set to `true` to trigger the private assets repository on verified `main` pushes. Disable or unset `DEPLOY_ENABLED` when enabling this mode |
| `PRIVATE_ASSETS_REPO` | none (required when private dispatch is enabled) | `owner/repo` of the private assets repository |
| `PRIVATE_ASSETS_WORKFLOW` | none (required when private dispatch is enabled) | Workflow filename (e.g. `deploy-staging.yml`) in the private repository |
| `PRIVATE_ASSETS_REF` | `main` | Branch or tag ref to dispatch in the private repository |
| `DOPPLER_DISPATCH_CONFIG` | none (required when private dispatch is enabled) | Dedicated Doppler branch config holding only `PRIVATE_DEPLOY_DISPATCH_TOKEN` |
| `DOPPLER_DISPATCH_IDENTITY_ID` | none (required when private dispatch is enabled) | Doppler OIDC identity UUID for the dispatch service account (not a secret) |
| `CLOUDFLARE_PAGES_PROJECT` | `no-php-no-cry` | Pages project name (direct `DEPLOY_ENABLED` mode) |
| `DEPLOY_ENABLED` | unset (direct deploy skipped) | Set to `true` (with `PRIVATE_DEPLOY_ENABLED` unset or not `true`) for direct deploys from this repository (e.g. forks with their own assets) |
| `SITE_URL` | `https://test-blog.chiefgyk3d.com` | URL the smoke test checks (direct `DEPLOY_ENABLED` mode) |
| `DOPPLER_PROJECT` | none (required) | Secrets project holding the deploy or dispatch credentials (not a secret). Empty fails the job |
| `DOPPLER_CONFIG` | none (required when direct deploy is enabled) | Config inside that project for Cloudflare Pages credentials (not a secret). Empty fails the deploy job |
| `DOPPLER_CLOUDFLARE_IDENTITY_ID` | none (required when direct deploy is enabled) | Doppler OIDC identity UUID for the direct deploy service account (not a secret). Separate from `DOPPLER_IDENTITY_ID`, which the CI callers use. Empty fails the deploy job |

The direct `deploy` job needs `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`,
and the `dispatch-private` job needs `PRIVATE_DEPLOY_DISPATCH_TOKEN` (a fine-grained
GitHub token with `Actions: write` scoped strictly to the private assets repository).
Both jobs take their credentials from Doppler only, over OIDC. No workflow reads a
GitHub repository secret, and no document asks you to create one: credentials live in
the secret manager and nowhere else. If Doppler does not supply the required value,
the job fails loudly naming what is missing. Once enabled, neither job skips silently.

## Cloudflare setup

The Pages project is created by CI, not by hand. The deploy job runs
`scripts/ensure-pages-project.sh` before publishing: it looks the project up by
name and creates it (a Direct Upload project, production branch `main`) when it
is missing, and does nothing when it exists. No dashboard step creates it. The
token below carries the permission for this (Pages: Edit). To use another name,
set `CLOUDFLARE_PAGES_PROJECT`. The script refuses a token that is not 20 to 300
characters of letters, digits, `_`, `.` and `-`, and sends it as an
Authorization header from stdin, never as curl configuration.

Custom domain (once, by the owner): on the Pages project, Workers & Pages, the
project, Custom domains, Set up a domain, and add `test-blog.chiefgyk3d.com`
(per Cloudflare's Pages documentation; the dashboard layout changes, so follow
what you see). The dashboard flow creates the DNS record. A domain attached
through the API does NOT: it stays `pending` with "CNAME record not set" and the
site answers Cloudflare error 1016. In that case create a proxied CNAME from the
hostname to `<project>.pages.dev` (needs DNS Write), then retry validation.
Done means the domain API (`GET .../pages/projects/<project>/domains/<host>`)
says `active` and the public URL serves the site; a 200 from the attach call is
not done.

Account id: dashboard, Workers & Pages overview, right-hand column, Account ID.
It is not a secret by itself, but the workflow reads it as a credential value
so it stays out of the repository. Docs and tests use placeholders for ids.

CI never touches DNS or custom domains.

### API token

Create a USER API token at My Profile, API Tokens, Create Token (Custom token).
Do not use an account-owned token (Manage Account, Account API Tokens): it
cannot carry zone permissions such as DNS, and Doppler's rotation uses two user
tokens. Exactly one permission, limited to the one account:

- Account, Cloudflare Pages: Edit (resource: the one account).

Nothing else: no Zone permission of any kind, no DNS, no other account
resource. Set a short expiry and rotate it.

What that permission means, plainly:

- Pages: Edit is account-wide. It covers every Pages project in the account,
  not just this site, and cannot be narrowed to one project.
- Rotation keeps two such tokens valid at once (that is how it avoids a gap),
  so a leak of either is a live credential.
- On suspected compromise, revoke BOTH tokens immediately, then rotate.
- The real isolation is a dedicated Cloudflare account for this site, so the
  token can reach nothing else. That is an owner decision; until then, treat
  the token as account-wide.

## Doppler setup

Doppler holds the Cloudflare values; the workflow reads them over OIDC, so no
long-lived Doppler credential sits in GitHub.

The owner, not an agent, does all of the following. An agent never creates the
Doppler service account, the identity, or any token.

1. The Cloudflare values live in this product's own secrets project, in a
   config of the `dev` environment (one project per product, with `dev` and
   `prd` environments; the project is not shared with other products). Put the
   two deploy secrets there, `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`,
   one at a time, reading each value from a prompt or standard input, never
   from a command line. The workflow passes those two names as an
   export allow-list: only they reach the job environment, and a missing one
   fails the job. The allow-list does not limit the fetch. The action reads
   the whole config to a temporary file on the runner and then selects the two
   names, so the config itself must hold only these two values. Use a dedicated
   branch config for CI, and keep the root config free of secrets.
   Then set the repository variables `DOPPLER_PROJECT` (the project name) and
   `DOPPLER_CONFIG` (the config name). The workflow has no default for either:
   an empty one fails the job with a clear error before anything is fetched.
2. Create one Doppler service account, `gha-cloudflare-pages`, with the Viewer
   role on the product's project, environment `dev` only (access is granted per
   environment and config, least privilege).
3. On that service account add one OIDC identity (Service Account Identities):
   issuer `https://token.actions.githubusercontent.com`, audience as Doppler
   shows it. GitHub emits only the one subject form that the repository's OIDC
   customization selects. Check which with
   `gh api repos/<owner>/<repo>/actions/oidc/customization/sub`
   (`use_immutable_subject`) and register only that form, limited to
   `refs/heads/main`, not both. This repository uses the immutable form
   (`use_immutable_subject` is true):
   - immutable: `repo:<owner>@<owner-id>/<repo>@<repo-id>:ref:refs/heads/main`
   - plain, only for a repository that selects it:
     `repo:<owner>/<repo>:ref:refs/heads/main`

   Find the ids with `gh api repos/<owner>/<repo> --jq .id` and
   `gh api users/<owner> --jq .id`. Doppler has no identity update call, so
   adding a repository means creating a new identity with the full subject list
   and repointing the variable in each repository. A mismatch fails every fetch
   with `claim "sub" does not match identity auth config`. No wildcard subject,
   and never one that matches `:pull_request`.
4. Copy the identity UUID (not a secret) into the repository variable
   `DOPPLER_CLOUDFLARE_IDENTITY_ID`.
   For private-assets staging dispatch mode (`PRIVATE_DEPLOY_ENABLED=true`),
   create a separate dedicated branch config (`DOPPLER_DISPATCH_CONFIG`) holding
   only `PRIVATE_DEPLOY_DISPATCH_TOKEN`, plus its own Doppler service account
   and OIDC identity (`DOPPLER_DISPATCH_IDENTITY_ID`) with the immutable subject
   above and the `job_workflow_ref` custom claim pinned to
   `ChiefGyk3D/no-php-no-cry/.github/workflows/deploy.yml@refs/heads/main` so
   only this workflow on `main` can mint the dispatch token. Disable or unset
   `DEPLOY_ENABLED` when enabling `PRIVATE_DEPLOY_ENABLED`.
5. There is no token fallback. The workflow does not read a Doppler service
   token or any other GitHub secret. If OIDC is broken, fix the identity (the
   subject and the variable above) rather than storing a long-lived credential
   in GitHub. A repository secret left over from an earlier setup (a Cloudflare
   value or `DOPPLER_CLOUDFLARE_TOKEN`) is unused and should be deleted.
6. Run the workflow by hand from `main` (Actions, Deploy, Run workflow).

The Doppler action fetches only on the default branch, a tag, or a schedule.

## Forks

A fork ships with clean placeholder brand, portrait, and frame art out of the
box (`brand/public-placeholders.json`). Replace those placeholders with your
own artwork, update `brand/approved-assets.txt` and `brand/public-placeholders.json`,
and use direct deploy mode (`DEPLOY_ENABLED=true`) with your own secret-manager
project and OIDC identity as described above. There is no GitHub secret
alternative. If you fork under another name, change the OIDC subject and
`SITE_URL` to match.

## Checking and rolling back

- The smoke test is the post-deploy check. To run it by hand against a build:
  `scripts/smoke-site.sh https://test-blog.chiefgyk3d.com public`.
- Roll back in the Cloudflare dashboard (project, Deployments, a previous
  deployment, Rollback to this deployment), or revert on `main` and let the
  workflow redeploy.
- Egress hardening: both credentialed jobs (`dispatch-private` and `deploy`)
  run harden-runner in `block` mode with explicit allow-lists in
  `.github/workflows/deploy.yml` (`allowed-endpoints`). The lists are unmeasured:
  they cover what each job's steps are known to reach (`api.doppler.com:443`,
  `api.github.com:443`, `github.com:443`, and
  `results-receiver.actions.githubusercontent.com:443` in `dispatch-private`,
  plus Cloudflare and npm endpoints in `deploy`). If the first run fails with a
  blocked connection, nothing was sent; the harden-runner log (and the job's
  Insights tab) names the host. To add one: put `host:443` in
  `allowed-endpoints` (space-separated, no wildcards, a newline-separated list
  matches nothing), commit, and re-run. The other jobs stay in audit because
  the artifact storage host varies per run. Tracked in issue #10.

### Drafts

The dev host builds with `--buildDrafts`, so a page with `draft: true` is shown on
`test-blog.chiefgyk3d.com` for review (noindex, robots disallow all). Production does not
build drafts: `scripts/check-output.sh` fails a production tree that holds a draft page
(`draft-in-production`, from `scripts/check-drafts.py`), and the feeds, sitemap and llms.txt leave drafts out on
every host, so nothing reads a draft from a feed.

## Dev deploy versus the production pipeline

| | Dev deploy (public trigger + private overlay, or direct fork deploy) | Production pipeline (private repository) |
|---|---|---|
| Host | `test-blog.chiefgyk3d.com`, noindex | the apex, indexable |
| Source | the commit pushed to `main` here | one commit of this repository, named by a pin file |
| Trigger | push to `main`, or by hand (`dispatch-private` triggers `deploy-staging.yml` in the private assets repo when `PRIVATE_DEPLOY_ENABLED=true`; forks can run direct `deploy` with `DEPLOY_ENABLED=true` and `PRIVATE_DEPLOY_ENABLED` unset) | a change to the pin, reviewed as a diff in that repository |
| Gate | `CI green` on the exact commit (`scripts/wait-for-ci-green.sh`) | the pin names a commit that passed CI here |
| Build and validate | public `build` checks the placeholder site with no credentials; private staging workflow overlays real brand assets, rebuilds, and validates before credentials load (or direct `deploy` re-checks the artifact before secrets) | build with no credentials, then validate the output as inert data in a separate step that holds no credentials |
| Deploy | `dispatch-private` triggers the private staging workflow to publish `test-blog.chiefgyk3d.com` (or direct `deploy` for forks) | a credentialed step after validation, to its own Pages project |
| Credentials | dedicated Doppler dispatch config/identity (`PRIVATE_DEPLOY_DISPATCH_TOKEN` via `export: outputs`) in public `dispatch-private`; dev Cloudflare config/identity in the private staging workflow (or direct `deploy` for forks) | the production tier has its own service account and identity; none is shared with dev |
| Rollback | dashboard rollback, or revert on `main` | revert the pin |

The same checks run on both: `scripts/check-output.sh` and `scripts/check-site-artifact.sh`
are this repository's scripts, so the production pipeline gets the same rules by pinning a
commit. What this repository cannot show is how the private side is configured (job layout,
who reviews a pin, the identity claim rules). Those are owner-configured controls and are
listed as Open in `docs/threat-model/RISKS.md` until read and dated.

Cloudflare Web Analytics stays enabled for both Pages projects. After each deploy,
`scripts/smoke-site.sh` requires exactly one edge-injected beacon with a versioned
Cloudflare Insights URL and a nonempty public site token on the served home page. It
continues to reject the beacon in built HTML and rejects every other remote script.
Cloudflare injects the beacon only when the request looks like a browser, as measured
on 2026-11-10, so this home-page check uses fixed Firefox desktop and HTML Accept
headers. Other smoke-test requests are unchanged.

After a header change (for example a new Content-Security-Policy), unchanged static files
keep their cached headers at the edge. Purge those URLs, then fetch `/copy.js`,
`/search.js` and `/share.js` and compare their headers with `static/_headers`
(`docs/cutover.md`, "Checking cached script headers", has a copy-paste block).
`scripts/verify-live.sh` does not cover this: it checks headers only on its own page list.

## Owner cleanup after agent-assisted Cloudflare work

If an agent worked on Cloudflare through the Cloudflare MCP, that connection is
an OAuth authorization on the owner's account and it can hold write scopes. The
consent screen offers Read Only and Full Access templates plus optional scopes,
so the grant is as wide as what was approved. When the work is done, return it
to read-only or remove it:

- Authorizations are viewed and revoked in the dashboard under Profile, Access
  Management, Connected Applications (Cloudflare docs, "Authorizing an
  application", fetched 2026-10-29; the consent-screen templates and optional
  scopes are in the changelog entries of 2026-04-14 and 2026-08-22).
- No API for listing or revoking OAuth authorizations was found in those docs.
  That is a negative result from the docs only, not a tested claim.
- Plan the whole job's scopes before the first consent so one grant covers it.
