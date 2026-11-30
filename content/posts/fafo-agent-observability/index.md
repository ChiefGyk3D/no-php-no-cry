---
title: "FAFO: Agent Status Is Evidence, Not Truth"
date: 2026-11-29T22:30:00-05:00
draft: false
description: "FAFO is a read-only observer that turns agent, model, quota and runner activity into one resilient snapshot."
slug: "fafo-agent-observability"
categories: ["Open Source"]
tags: ["ai-agents", "observability", "python", "homelab", "cybersecurity"]
syndicate: false
image: "featured.webp"
imageAlt: "AI-generated dark illustration of the FAFO penguin mascot with a circled A beside a terminal view."
---

Seventeen commits landed on main today, and CI rejecting three shorthand regex flags was more trustworthy than any agent telling me the work was finished.

<!--more-->

## Agent status is a claim

FAFO is Framework Activity & Flow Observability, a read-only observer for Claude, Codex, Gemini, Copilot cloud, Ollama and CI runners.

The README says it more directly: “Fuck Around and Find Out. Now with real-time telemetry.” Or, if you prefer the operational summary, “Your agents fuck around. You find out.”

I built it because running several AI agent sessions at once creates a visibility problem. I need to know which sessions are busy, which are idle, whether a helper process is running away, how much quota remains, and whether the local model server and CI runners are healthy. I do not need the monitoring tool killing processes, dispatching more agents or merging code.

FAFO does none of those things. It observes.

That boundary matters because vibe coding encourages treating generated status reports as authoritative state. They are not. An agent can say a task is complete while its process is stuck, its changes are uncommitted, its CI run is red or its quota is nearly exhausted. The report is evidence to check against the system, not truth to inherit.

Engineering judgment is knowing which claims need another source of evidence. Read-only access makes that verification safer because the observer cannot quietly become another controller. If FAFO has a bug, it can display the wrong thing, which is bad. It cannot kill the session, dispatch a replacement or merge whatever happens to be sitting on a branch.

![Synthetic plain-text FAFO table grouped by project](table.webp)

## One snapshot, several views

The collector polls every enabled source on its own interval and gives each poll a hard timeout. A hung source therefore becomes one bad section of the next result instead of blanking the entire dashboard.

That distinction is easy to lose in a happy-path design. If collection is one long serial operation, a blocked API, wedged subprocess or unavailable local service can prevent every later source from reporting. The dashboard looks dead even though most of the underlying systems are fine. FAFO isolates those failures and writes one timestamped snapshot from the information it could collect.

The renderers only read that snapshot. `fafo table` produces the plain-text view. There is a JSON view for anything that needs structured data. `fafo tui` uses Textual and has six pages: Sessions, Processes, Local LLM, Runners, Quota and Session. `fafo line` compresses the current state into a status-bar-sized line such as `cl 2/6 cx 1/1 ol 1/1 rn 1/2`. There is also a Claude Code pane.

![Synthetic dark FAFO Textual interface with six monitoring pages](tui.webp)

That separation keeps presentation code away from live collection. The table, TUI, status line and pane are different readings of the same timestamped state, not four competing attempts to interrogate every source.

And when I want to test the collectors directly, `fafo doctor` runs every enabled source once and reports `ok`, `absent`, `down` or `stale`. Installation is through pipx and requires Python 3.11 or newer.

![Synthetic FAFO one-line status output for a terminal bar](line.webp)

## What shipped today

The 17 commits merged to main on November 29 covered the collector, table, Claude Code pane and documentation.

The collector gained local model lease state in #145, including in-flight leases and busy counters. The Codex quota row now reads like the Claude row through #158. UNATTACHED rows either fill the ELAPSED column or omit it correctly after #159, and `doctor` counts lease rows after #161. Sessions are grouped by project with one line per session through #163.

The pane changed much more visibly. Work from #167 and #168 added a one-line recap of the chat’s last prompt, kept locally, plus current-project-only opening, hidden-row reveal, keyboard navigation and `table --all`. Issue #170 added a context-usage row with a compact warning at 85 percent. The install script now refreshes the pane copy through #175.

In #176, the engine learned to scroll the whole tree, gained a key hint and started using readable process kinds. Issue #180 added a model-written one- or two-sentence recap with a last-prompt fallback. Issue #181 added the identity row, marks my own project with a star, puts quotas below context and gives UNATTACHED sessions a heading. Issue #184 divides projects into MAIN, OTHER AI and CI blocks.

By the evening, #188 had merged session attribution based on recent repository activity. That is useful, but the route to merge is the more important detail. Implementer agents commit the changes. The lead session does not implement, and it pushes only after checking the remote. Every merge waits for `CI green` through a watcher pinned to the head commit, and Copilot review threads have to be resolved.

That process caught a recap fix before merge because Ruff rejected three lines using `re.I` and `re.S`; it required `re.IGNORECASE` and `re.DOTALL`. The agent’s account of the change could sound complete, but CI had the better evidence.

Security hardening in #156 also changed the file checks to accept group-writable files only when the group is private and has a single member. That work went through adversarial review on a cyber-tier model and closed after round three with the Medium findings fixed.

The documentation gained a “What it looks like” section, a clean-machine quickstart and the three README screenshots shown here through #183. Those images are synthetic, use invented projects, hosts and runners, and are generated in the dark theme by `scripts/make_screenshots.py`. No real screenshot or private project name belongs in public documentation.

Dependency updates for the TypeScript and Python groups also merged, but only after the required seven-day hold.

## What I have not verified

The Claude Code pane screenshots are not in the README yet. They will be added later, and I am not going to describe an absent screenshot as shipped documentation.

The pane itself was first checked live only at the end of the day. That is a real check, but it is not the same thing as having exercised it throughout the work.

The access-control probe behind #156 was never run against a real ACL or FUSE filesystem. The adversarial review found and drove fixes in the logic, but those environments remain unverified.

That is the current state: the collector and snapshot design are in place, the renderers expose the same observed state without controlling it, today’s changes passed the merge gates, and those three gaps are still gaps.