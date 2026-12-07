---
title: "Nine Workstreams, One Day of Review"
date: 2026-12-02T09:00:00-05:00
draft: false
description: "December 1 covered bounded session parsing, safer recovery, quota accounting, documentation splits and another round of guard hardening across nine projects. This is the complete record of what merged."
slug: "nine-workstreams-one-day-of-review"
categories: ["Journal"]
tags: ["open-source", "security", "linux", "testing", "documentation"]
syndicate: false
---

On December 1, I put merged work into nine projects: FAFO, SAFO, Reach Around, quectel-usbnet, the Hammunition tray, Clouds Against Humanity, git-your-ship-together, a private CI runner client and a private lab project.

<!--more-->

## FAFO

I shipped the largest batch in FAFO, with 36 distinct commits covering Codex sessions, metrics, installers, process inspection and history cleanup.

In FAFO #228, I added Codex session collection with the project, model, runtime and token count. The rollout reader gained process matching and optional session fields, then the review rounds I requested tightened the boundaries around that work. Every read was limited by the pass budget. Long unfinished lines could be skipped. Head reads happened in blocks, with a byte budget that could still hold one line, and early lines from long rollouts were read so the model name did not disappear. Ambiguous session pairs remained unassigned instead of being guessed into place.

The same work validated hook ID matches, used one clock read per usage tick and fixed stale wiring tests. Restarted sessions added the new Codex token rise to the day's earlier usage row, while a persisted token high-water mark and a bounded rollout-start gap protected the accounting. Separator, first-line and stronger guard tests were added throughout the review rounds. The rendered views and usage feed then exposed the model and token totals.

FAFO #226 and #230 added per-provider daily token totals with an explicit inexact flag. Each metrics field was bounded by `MAX_SUM`, rather than the smaller per-message bound. The optional metrics export from FAFO #196 and #227 stayed off by default.

FAFO #217 and #233 made numeric handling in `build_views` total, rejected negative IDs and normalized project stamps and LLM server rows. FAFO #210 and #236 merged live and activity-derived sessions from one repository into one project group, with an unmarked header, a live-equivalent activity key and a stable sort tie-break.

FAFO #225 and #231 added an optional host-wide zombie attention line, also off by default. Host-zombie processing handled every row's creation time and capped the read at exactly 4,096 rows.

FAFO #216 and #232 protected history temporary-file cleanup with a writer lease and a same-file check. FAFO #194 classified every argument token from every reading, preserved ordinary marked words and removed combining marks before credential masking so argument classification and masking shared one decision.

The generic `scripts/install.sh` work in FAFO #209 and #234 made dry run the default and refused to rewrite an existing configuration. It also generated unique backup names and rendered the unit with the actual configuration and pipx binary directories. An empty f-string in its tests was removed. The documentation was corrected so hook-ID rollout matching followed the same checks as folder matching.

## SAFO

I merged 24 SAFO commits across routing, pace warnings, usage reading, shipping, board metadata, merge control and documentation.

SAFO #434 and #787 added `safo-pace-guard` as an advisory warning that never blocks. Its reads were read-only, state-directory walks did not follow links, standard input was bounded and model checks were explicit. The work also added the sidebar and README links, an SPDX header, an output module and privacy fixes, followed by lint, formatting and type corrections.

The pace routing work in SAFO #774 and #779 made unknown pace route hot and isolated the tests. SAFO #801 added a web-read class so a web-fetch dispatch could pass in every mode.

SAFO #784 read the Codex weekly limit from the newest session and explained unknown readings. Session walking did not follow links, `window_minutes` gained fixtures, the `five_hour` value continued to load and a malformed latest row failed loudly. The weekly meter tests were typed so the CI type check passed.

SAFO #790 and #794 added `--gate-setup-line` to `safo-ship`. It attested one exact raw setup line, treated the feature as an allowlist for `apt-get` and `apt` update or install commands, applied the check to library callers and documented the `NEEDS-HUMAN` exit code 10. The shipping documentation was also checked so it did not expose a dotted module-and-function token.

SAFO #762, #767 and #769 added the lead's head-pinned merge path with a per-repository stage marker. Synthetic test constants from that merge branch received explicit gitleaks history entries in SAFO #778.

Guard hardening continued in SAFO #776 and #781 by recognizing a brace-built command word as an expansion at the command, followed by scanner hardening after a post-merge review in SAFO #782 and #783.

The All Projects board's Kind and Effort options were aligned with the live board in SAFO #792 and #793. Documentation gained corrected journey commands, a worked path from issue to merge, pace-guard and Codex-run examples, and a threat-model overview split from its update rule and measurement history in SAFO #796 through #799.

## Reach Around

I merged 20 Reach Around commits centered on quota accounting, validation, staging safety and stable rule identities.

Reach Around #968 and #1039 changed the ceiling alert reserve so a unit was spent only after a confirmed send. A failed event refunded the ceiling unit in one query and released its deduplication claim. The code retained one purge-style batch pattern in `quota.ts`, stated the true three-channel bound and added tests that made the ceiling guards bite. Reach Around #1047 and #1048 then tested a reserve rollover wave crossing midnight, with the changelog fragment corrected to name the right epic.

Reach Around #1044 and #1046 gave each kit rule a fixed reason code, including separate codes for the peak-below-average and metric-label rules. Reach Around #1037 and #1041 did the same for model-level configuration rules.

Reach Around #1017 and #1043 sanitized `ImportedHistory` and the kit models, bounded imported-history bytes and improved errors for long values. Reach Around #1033 and #1040 added a counted allowlist that scanned all source files for read-audit coverage.

The Worker route scanner was replaced by the exported route manifest in Reach Around #1023 and #1045. The instance renderer vocabulary gained `staging_indexable`, and the staging check now failed unless `page.noindex` was true in Reach Around #1030 and #1042.

## quectel-usbnet

I merged 18 quectel-usbnet commits that moved modem resume recovery into a safer execution boundary and made its health decision match the real device state.

quectel-usbnet #30, #31 and #37 ran resume recovery in a transient systemd unit. That let recovery survive outside the resume hook that launched it. A unit that failed to start was logged as a start failure instead of being mislabeled as already running.

The hands-off recovery path added a USB port power-cycle rung, hook state, status reporting, tests and documentation. Scratch names in the tests were kept separate, and the shell changes were formatted with the same `shfmt` flags used by CI.

quectel-usbnet #32 and #33 hardened the resume hook and added an identity re-check at rung four. quectel-usbnet #34 and #35 defined healthy as both a working modem state and a managed device, tested the device-name check and documented the late-object window. An unreadable modem state was documented explicitly rather than silently treated as healthy.

## Hammunition tray

I merged 13 Hammunition tray commits, representing 12 distinct subjects, around modem visibility, reset control and process containment.

Hammunition tray #53 and #54 added a modem-not-detected state and a Reset modem action, then hardened the reset path. Hammunition tray #55 added a Modem group to the Qt tray.

Hammunition tray #56 and #57 contained the modem reset child in a systemd unit, tightened that containment, bounded the stuck-process test and cleaned up the reset deadline. Hammunition tray #58 and #59 made cleanup share one deadline instead of allowing each cleanup step to start a fresh wait. The containment docstring was updated to describe that shared deadline.

## Clouds Against Humanity

I merged 11 Clouds Against Humanity commits, mostly restructuring long wiki material into navigable sets.

The OpenTofu From Zero guide became a hub and four parts in Clouds Against Humanity #562 and #573. Its hub banner pointed to the claims register in part four. The IDS and IPS guide for Snort and Suricata became another hub with four parts in #562 and #572, while retaining the original checkpoint wording. Secrets From Day One received the same hub-and-four-parts treatment in #562 and #571.

Clouds Against Humanity #563 added a verified-first reading order, an authoring guide and a tested size guideline. Its status wording and the size-test docstring were then corrected. Two automated growth-chart updates also landed during the day.

## git-your-ship-together

In git-your-ship-together issue #482, I fixed the fixture mirror guard so it recognized lowercase, indented and flagged `FROM` lines instead of accepting only the easiest spelling of a container build stage.

## Private projects

A private CI runner client merged 14 commits. I added ordered backend failover before a job begins, without replaying a job that may already have started.

A private lab project merged 15 commits. I kept alert-rule generation opt-in and paused by default, with historical fixture findings excepted only by exact fingerprint.
