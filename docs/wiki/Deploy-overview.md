# Deploy overview

A high-level map of how a change becomes a deployed page. The full procedure,
with every variable and credential, is in
[docs/deploy.md](https://github.com/ChiefGyk3D/no-php-no-cry/blob/main/docs/deploy.md);
the CI job map is [docs/ci-parallel.md](https://github.com/ChiefGyk3D/no-php-no-cry/blob/main/docs/ci-parallel.md).
Nothing here needs a secret to read or to run a pull request.

## CI on every pull request

`.github/workflows/ci.yml` has four jobs:

| Job | What it is |
| --- | --- |
| `ci` | The shared `parallel-ci` workflow from [git-your-ship-together](https://github.com/ChiefGyk3D/git-your-ship-together), pinned by commit. It installs the pinned Hugo (checksum verified), builds production and staging once, then runs the checks side by side as separate jobs on that build: output checks, output checker tests, site tests, tool tests, content checks, size budget and browser gate. |
| `shell` | The shared `bash-ci` workflow: `shfmt`, `shellcheck`, and the tests that need no Hugo. |
| `security` | The shared `security` workflow: CodeQL for the workflow files, secret scanning, dependency review and more. |
| `CI green` | A local job that needs the three above and fails unless each one is exactly `success`. It is the single required check on `main`. |

The commands each job runs are this repository's own scripts; the shared
workflows supply the plumbing (checkout, caching, hardening, reporting). A change
confined to documentation skips only the size budget and browser gate. Any
other change, a failed diff and every push run everything.

A reusable workflow's own gate shows up as `ci / CI green`. The local job keeps
the bare name `CI green` because branch protection and the deploy workflow name
it exactly.

## Deploy on `main`

`.github/workflows/deploy.yml` runs on a push to `main` and by hand, never on a
pull request, and is not a required check.

1. **build** installs the pinned Hugo, builds with the public placeholder brand
   assets, runs `scripts/check-output.sh` and `scripts/check-site-artifact.sh`,
   and uploads `public/` as an artifact.
2. **gate** waits for the `CI green` check run on the same commit
   (`scripts/wait-for-ci-green.sh`) when either `PRIVATE_DEPLOY_ENABLED` or
   `DEPLOY_ENABLED` is `true`. Only a success continues; a newer failure always
   beats an older success; no result within 25 minutes fails.
3. **dispatch-private** (when `PRIVATE_DEPLOY_ENABLED` is `true`, used for
   ChiefGyk3D's dev host) fetches a fine-grained dispatch token from a dedicated
   Doppler config over OIDC and calls `scripts/dispatch-private-deploy.sh` to
   trigger a `workflow_dispatch` run in the private assets repository for the
   verified `github.sha`. The private workflow overlays ChiefGyk3D's real brand,
   portrait, and frame art and deploys `test-blog.chiefgyk3d.com` using the
   existing auto-rotating Doppler Cloudflare credentials so private artwork
   never appears in public Actions artifacts.
4. **deploy** (when `DEPLOY_ENABLED` is `true` and `PRIVATE_DEPLOY_ENABLED` is
   not `true`, for forks or direct deploys)
   downloads the artifact, installs Wrangler from the lockfile in `deploy/` with
   install scripts off, re-checks the artifact, and only then fetches the
   Cloudflare credentials and runs `wrangler pages deploy`. Cloudflare Pages is
   used as a direct upload of a prebuilt folder, and the project is created by
   CI if it does not exist (`scripts/ensure-pages-project.sh`).
5. **smoke** (after direct `deploy`) runs `scripts/smoke-site.sh` against the
   live address: the expected status, exactly one Content Security Policy equal
   to the committed one and `nosniff` on one page per template, the pinned
   scripts against their hashes, and one 301 from the built `_redirects`.

Both deploy paths are opt-in via repository variables (`PRIVATE_DEPLOY_ENABLED`
or `DEPLOY_ENABLED`). Until one is `true`, pushes build but do not deploy. After
that neither skips silently.

## Dev deploy versus production

The workflow above is this repository's dev deploy. Its build sets
`HUGO_PARAMS_ENVIRONMENT=staging`: every page is noindex and `robots.txt`
disallows everything. CI builds and checks both environments on every run.

The production site at the apex (live since 2026-11-10) is built and deployed from a
private repository. It pins one commit of this repository, validates the build output as
inert data in a separate step with no credentials, and only then runs a credentialed step
to its own Pages project. The production tier has its own identity and credentials. Rolling
back is a revert of the pin. `scripts/verify-live.sh` checks a deployed host read-only
(GET requests only). After a header change, purge the cached URLs of unchanged files. The
cutover record, lessons and rollback are in
[docs/cutover.md](https://github.com/ChiefGyk3D/no-php-no-cry/blob/main/docs/cutover.md).

## Credentials

In private-assets staging dispatch mode (`PRIVATE_DEPLOY_ENABLED=true`),
`dispatch-private` needs `PRIVATE_DEPLOY_DISPATCH_TOKEN` (a fine-grained GitHub
token with `Actions: write` scoped to the private assets repository), fetched
over OIDC via `export: outputs` from a dedicated Doppler config so it never
enters `GITHUB_ENV`. In direct deploy mode (`DEPLOY_ENABLED=true`), the `deploy`
job needs `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` (a user token with
Cloudflare Pages: Edit). Both jobs read their credentials from the secrets
manager over OIDC and from nowhere else: no GitHub repository secret is read or
recommended. Never put any credential value in the repository, in an issue or in
a log. If you fork, change the OIDC subject and `SITE_URL` to match your
repository.

## Roll back

On the dev deploy, roll back in the Cloudflare dashboard (the project's Deployments list), or revert
the change on `main` and let the workflow redeploy.

## Related

- [Build checks and budgets](Build-checks-and-budgets.md): what runs before this.
- [Architecture](Architecture.md): what is in the artifact.
- `docs/analytics-deploy.md` records the page-view counter, which is not part of
  this deploy.
