---
title: "124 Pull Requests in One Day, Under Gates"
date: 2026-11-29T22:30:00-05:00
draft: false
description: "Agents merged 124 pull requests across 49 repositories while CI, review, and head-pinned merge gates exposed both the value and the risk of running implementation at this scale."
slug: "124-pull-requests-in-one-day-under-gates"
categories: ["Journal"]
tags: ["agents", "observability", "security", "ci", "homelab", "streaming", "devops"]
syndicate: false
---

On November 29, I merged 124 pull requests, closed 44 issues, and opened 79 across 49 repositories, and most of that implementation came from agents working under my gates: CI green, a head-pinned merge watcher, and resolved review threads.

<!--more-->

## Agents at production scale

This is the point of the system, and it is also the risk.

The lead session does not implement. Implementer agents make changes and commit them, then the lead checks the remote, pushes, watches CI against the exact head SHA, resolves review threads, and merges only when the named gate is green. That separation matters because an agent status report is evidence to check, not state to trust. “Done” from an agent means I now know what to verify.

The busiest public control-plane repository was `scrum-around-and-find-out`, with 18 merged pull requests. Several of those changes tightened the boundary between what models can suggest and what code will accept. PR #677 added a shared model-output validator to evaluation and headline paths. PR #676 checked reader and actor separation per path. PR #700 established a provider-neutral agent sandbox policy with an implementer host allowlist. PR #723 restricted the cyber tier to security work and its reports.

Those are not cosmetic policy statements. If an agent reads untrusted text and also holds tools that can act, the reader and actor boundary is part of the security model. If a security-specific model tier silently becomes the default for ordinary work, the routing system is wrong even if the output looks good.

The same repository also got an opt-in local command capture with verdicts in PR #678, truncation-trap defenses with instructions at both ends of a prompt in PR #694, configurable heavy-command execution with preflight and local fallback in PR #722, and a pre-clone wrapper around `git-bouncer` in PR #737. That wrapper added an envelope, refusal handling, and pinned acquisition. Follow-up issues now track signing the verdict envelope with a key the agent cannot read, preventing launches from inheriting a provider’s default model when a cyber tier is configured, and per-provider concurrency limits.

The machinery also had ordinary failure modes. A live API rejected a `fields=` parameter, fixed in PR #691. The ship watcher needed one bounded retry when a run lookup returned a server error, handled in PR #716. A signal harness wait was unbounded until PR #718. A guard-capture test depended on runner speed and went flaky on Python 3.14, so PR #732 removed that timing dependency. One runner image lacked `ssh-keygen`, producing 21,700 suite setup errors and zero real failures. PR #724 made the OpenSSH client optional and counted the skips.

That is what engineering judgment is for. Vibe coding sees a wall of output and starts changing code. I look for whether the environment invalidated the test before accepting the apparent result.

## FAFO watches the watchers

FAFO, Framework Activity & Flow Observability, received 18 merged pull requests and 17 commits to `main`. Its job is deliberately narrow: observe Claude, Codex, Gemini, Copilot cloud, Ollama, and CI runners without being able to kill, dispatch, or merge anything.

The tagline remains accurate: “Fuck Around and Find Out. Now with real-time telemetry.” Your agents fuck around. You find out.

Each collector polls its source on its own interval with a hard timeout and writes one timestamped snapshot. One hung source cannot blank the rest. Renderers read that snapshot for `fafo table`, JSON, the six-page Textual TUI, a compact `fafo line` status, and the Claude Code pane. `fafo doctor` runs every enabled source once and reports whether it is okay, absent, down, or stale.

PR #145 added local-model lease state, including in-flight leases and busy counters. PR #161 taught `doctor` to count those lease rows. PR #158 made the Codex quota row read like the Claude row, while PR #159 fixed empty elapsed values on unattached processes. PR #163 grouped sessions by project with one line per session, and PR #188 improved repository attribution using recent activity.

The Claude Code pane changed substantially. PRs #167 and #168 added a local-only recap of the last prompt, opened only the current project by default, exposed hidden rows, added keyboard navigation, and introduced `table --all`. PR #170 added context usage with a compact warning at 85 percent. PR #176 made the whole tree scrollable and gave process kinds readable names. PR #180 added a model-written one- or two-sentence recap with a last-prompt fallback. PR #181 added an identity row, marked the current project with a star, moved quotas under context, and gave unattached work a proper heading. PR #184 divided projects into MAIN, OTHER AI, and CI blocks.

PR #175 added an installer that refreshes the pane copy when FAFO changes. PR #183 added a “What it looks like” section, a clean-machine quickstart, and synthetic dark-theme screenshots generated by `scripts/make_screenshots.py`. Those screenshots use invented projects, hosts, and runners. Pane screenshots are not in the README yet.

The pane was checked live only at the end of the day. The group-writable-file hardening in PR #156 went through adversarial review on a cyber-tier model and closed at round three after the Medium findings were fixed, but its ACL probe was never exercised against a real ACL or FUSE filesystem. Those are gaps, not footnotes to hide.

CI also caught a recap fix that used `re.I` and `re.S` on three lines. Ruff required `re.IGNORECASE` and `re.DOTALL`, so the failure stopped the merge. That tiny catch is the larger system working as intended.

## CI and release plumbing

A large part of the day was fleet maintenance. GYST callers were re-pinned across dozens of repositories, mostly to v1.41.0, with `pull-requests: read` added where required. `Reach-Around` later moved to v1.42.0 in PR #1007.

The shared workflow repository, `git-your-ship-together`, merged five changes. PR #473 made `setup-buildx` use BuildKit from `mirror.gcr.io` by digest. PRs #476, #477, and #479 updated pinned development and scanning dependencies. PR #480 added Dependabot prefixes to the fixture-title lint. An issue involving Docker Hub’s S3-backed blob host was closed, and a separate review remains open for existing S3 blob-host entries in egress allowlists.

`Reach-Around` shipped multi-segment redirect paths and a kit alias in PR #989, share-preview tags and canonical metadata across layouts in PR #990, and a case-insensitive reserved-folder check for image paths in PR #1000. It also prepared release candidates 0.3.0-rc.12 and 0.3.0-rc.13 in PRs #1003 and #1009. PR #1004 added the Effort field to `board.yaml`. Open work now includes sanitized structured validation errors, an exported route manifest, read-audit test coverage, PeerTube and Owncast support, and a cross-platform rate calculator.

`Strategic-Herding-of-IT-Tasks` restricted cyber-tier use in PR #119 and added a unified `shit` command and packaging in PR #126. Its next work includes a shared untrusted-text pipeline, provider concurrency limits, an optional pre-clone check, documentation repairs, and an actual pipx installation test that verifies role and pack assets ship in the distribution.

Across the fleet, dependency updates were not treated as free wins. New releases still have to satisfy the seven-day hold rule. FAFO’s TypeScript and Python group bumps merged only after that hold. Package and image failures created issues rather than guesses, including missing Python 3.15 wheels and `atproto` pins required by multiple projects.

## Streaming bots, publishing, and the public site

The streaming and creator tooling got a mixture of dependency maintenance, release plumbing, and focused repairs.

`hypeman` merged eleven pull requests, including Python, Markdown, MkDocs, Click, and runner-hardening updates. The dependency wave broke the documentation build on `main`; issue #150 tracked it, and PR #151 added the `tzdata` pin required by `python-dateutil` 3. The failure was discovered after the dependency merges, which is exactly why dependency automation still needs a real build gate.

`Boon-Tube-Daemon` updated `python-dateutil` and `google-genai`, then took the shared GYST re-pin. An image scan reported one High finding on a dependency pull request, so review is tracked rather than buried. `Stream-Daemon` also picked up the fleet CI change and opened follow-up work to align required-secret tests with `hypeman-social` 0.4 wording.

My public site repository merged nine pull requests. Two posts were published: “I Benchmarked Local LLMs, Then Tested What They Would Obey” and “I Asked About an 8 GB GPU and Ended Up Auditing the Auditors.” A staged research post stayed a draft, received a headline image, and was later published with the journal entry. Post-content tables also gained readable styling. An issue remains open because the journal index description reports a stale entry count.

Private infrastructure, brand, identity, secrets, and site-deployment work also landed across private repositories. That work accounted for 17 merged pull requests, two closed issues, and eight opened issues across 11 private repositories. The aggregate is public here. The repository names and operational details are not.

## Homelab and SIEM

The homelab, telemetry, and SIEM repositories mostly received the fleet CI re-pin, but that aggregate matters. `siem-docker-stack`, `pfsense-siem-stack`, `jumpcloud-wazuh-bridge`, `netpulse`, `speedtest-droplet`, `solarstorm_scout`, `Skid-Finder`, and `penguin-overlord` all moved with the shared workflow baseline.

The same update also crossed hardware and local-service projects including `dell-battery-balance`, `quectel-usbnet`, `pipewire_sink`, `uplink-flip`, `update-proton-ge`, `Knight-Rider`, `mother-ticker`, and `offline_pass_generator`. Local-model work reached `fml-local-models`, `LLMFAO`, and `FrankenLLM`.

That breadth is why shared CI exists. A workflow fix belongs in GYST when multiple repositories need it, then each repository calls the pinned reusable workflow. Copying the same repair across dozens of repositories would create dozens of implementations to audit later.

The day ended with 124 merged pull requests, but that number is not proof that everything worked. The proof is in the individual gates: the lint failure that blocked FAFO, the runner environment that explained 21,700 false setup errors, the review that needed three rounds, the head SHA watched through CI, the unresolved gaps recorded as issues, and the live pane check that happened only at the end.