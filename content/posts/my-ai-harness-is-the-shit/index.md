---
title: "My AI Harness Is the SHIT"
date: 2026-12-08T14:00:00-05:00
draft: false
image: "featured.webp"
imageAlt: "My AI Harness Is the SHIT. Who checks the agent’s work? A terminal held in an amber safety harness beside a checklist."
compactThumb: true
build:
  publishResources: false
description: "How I put controls around AI coding agents so their work is tracked, reviewed and gated instead of trusted, including three controls that failed."
slug: "my-ai-harness-is-the-shit"
categories: ["Security"]
tags: ["ai", "agents", "security", "ci", "workflow", "conferences"]
syndicate: false
---

An AI coding agent with a shell and a repository can change a lot very quickly, and the failure is rarely dramatic. It is work nobody tracked, a change the same agent wrote and approved, and a merge that happened because the summary sounded confident. I do not fix that with a better prompt. I fix it with controls outside the model.

<!--more-->

This post is the written version of my BSides Dayton talk, "My AI Harness Is the SHIT." It goes deeper on one harness than my general [AI and security crash course](/posts/ai-and-security-a-crash-course/). SHIT is Strategic Herding of IT Tasks, the public, portable edition of my harness. Its older sibling is Scrum Around and Find Out (SAFO), where I build and break new controls first. Both are on GitHub, and I keep them at parity on the base features. A control that only exists in my own copy is not one I can ask you to trust.

## The problem: who checks the agent?

Three failures come up again and again:

- **Untracked.** The agent changes things, and afterward nobody can say what changed or why.
- **Self-approved.** One agent writes the change, reviews it and reports it done. There is no second look.
- **Trusted.** It merges because it looked right. Nothing proved it.

Prompt injection makes all three worse, because a poisoned file or issue comment can tell an agent to skip a step. If the control lives in the prompt, the thing you are defending against can talk its way past it. So the controls have to live in code and process the model does not control.

## Agile, because people already understand it

I did not invent a new management model. Backlog, board, definition of done and retro are things teams and project managers already use, so I mapped them onto agents:

| Agile practice | What the harness does |
| --- | --- |
| Backlog | Every task is a GitHub issue before any work starts |
| Sprint board | One board card per task. The board is the record. |
| Scrum master | The lead manages and unblocks. It never implements. |
| Definition of done | A review round with no High or Critical finding, and a named CI check |
| Standup | An audit reports drift between the board and the work |
| Retro | Every failure becomes a rule, a hook or a test |

## The controls

**The lead never implements.** The lead acts as a project manager. It plans, assigns and tracks. Implementers write the code and reviewers attack it. This is plain separation of duties, and it also limits blast radius: the agent holding the plan is not the agent holding the editor.

**Reviewers attack every change.** Reviews are adversarial on purpose. Security-relevant changes go to a model tier set aside for my cybersecurity work, from a different vendor than the one that wrote the code. The loop is review, findings, fixes, review again, and it stops when a round finds no High or Critical finding. That is a result, not a feeling.

**No hidden work.** Every unit of work has an issue and a board card before it starts, and every pull request links its issue. An audit command reports work with no card and cards with no work.

**Merges go through a watcher.** The watcher pins the exact commit it evaluated and requires a named CI check to pass on that commit. If someone pushes after the check, the pin no longer matches and nothing merges. Agents never merge by their own hand.

**Guards live outside the model.** Hooks inspect each action and allow, log or block it. They stop accidents and prompt-injected shortcuts, and the model's opinion does not matter.

**Local-first, and measured.** Text work goes to a local model before an expensive one, and the harness counts whether that actually happens. My own audit once flagged six days with many text writes by the lead and zero local model calls. The policy existed and the behavior did not. That is why every rule needs a measurement behind it.

**Hardware-key approval for the costly tier.** The most expensive model runs only after a human approves the exact brief. An SSH FIDO2 key, with a PIN and a touch, signs the brief, a nonce and a 15-minute expiry. The approval is single use. A token is the either-or alternative, and several keys can be enrolled. A touch alone proves someone was present, not what they agreed to, so the signature covers the brief itself. That one feature took 16 rounds of adversarial review and ended with a 26,512-test suite.

## Which model does which job

This is my working stack, not a ranking of vendors.

| Model | Job |
| --- | --- |
| Local LLM | Sensitive text, triage, first drafts. Never a security decision. |
| Claude | The lead. Design, judgment, implementation and review. |
| Codex | Specified implementation and second reviews |
| Cyber-tier Codex | Attacks every security-relevant change |
| Copilot | Comments on each pull request. A second opinion, not a gate. |
| Cheap transcriber | Mechanical work from a complete spec, reporting every deviation |

One model family can miss the same flaw when it writes and when it reviews, so independent review needs a second vendor.

## Where the savings come from

Cost is structural, not a trick. Text work goes to the local model first. Mechanical work goes to the cheap transcriber. Routing moves work off the costly model through five pace modes (normal, shift, lean, hard and lockdown) before the weekly quota runs out, and the costliest tier needs a recorded approval.

My own numbers, with the caveat attached: I estimate roughly 3X the code output on my own projects, with fewer vulnerabilities reaching merge. One local run triaged 114 issues in minutes at no per-token cost. The sample behind the cost figures is small, 12 logged tasks on one day on one host. That is direction, not proof, so measure your own before you quote mine.

## Three controls that failed

Every failure became a rule, a hook or a test. These are the three I tell people about.

**1. A timeout that failed open.** A guard check timed out and let the action through. On my fast machine it always answered in time, so the tests passed. On a loaded CI runner it timed out and waved things through. A timeout now denies. Slow is not safe, and an unknown answer is a no.

**2. An apply that was never run end to end.** An apply was reported done and never run for real. A placeholder address went live and caused a false outage of about seven hours. The idle alarm that should have caught it failed on every run. A patched guard then blocked the local model command itself. One habit sat under all four failures: calling something done without proving it. The rule that came out of it has three parts: a live end-to-end check, automatic rollback, and a rehearsal with a deliberately broken input to confirm the safety net actually catches it.

**3. Tests that passed on stand-ins.** The suite was green, but it passed against stand-ins while the real blocked script was still being denied. A pass on a stand-in proves the stand-in works. Test the real artifact, then trust the result.

## Honest limits

These guards are speed bumps. They stop accidents and prompt-injected shortcuts. They are not a security boundary against a model that edits its own state files or signals the guard process. Closing that gap needs a protected component outside the model's reach. I have not built it yet, and I would rather say that than call a speed bump a wall.

## Try it

- Start with the habits. Make every task an issue, keep the lead from implementing, and require a named CI check before any merge.
- Pick the smallest control from the table above that you can verify, and measure it for a week.
- Read the repositories: [Strategic Herding of IT Tasks](https://github.com/ChiefGyk3D/Strategic-Herding-of-IT-Tasks) is the portable edition, and [Scrum Around and Find Out](https://github.com/ChiefGyk3D/scrum-around-and-find-out) holds the playbook and the lessons wiki.
- If you want the wider briefing for your own leaders, start with [AI and Security: A Crash Course](/posts/ai-and-security-a-crash-course/). Its [talk materials](https://github.com/ChiefGyk3D/AI-security-crash-course) include a leadership brief and rollout checklist you can adapt.

If you want to find me, everything is at [links.chiefgyk3d.com](https://links.chiefgyk3d.com).
