---
title: "AI and Security: A Crash Course"
date: 2026-12-08T14:00:00-05:00
draft: false
image: "featured.webp"
imageAlt: "AI and Security. A Crash Course. How agents fail and what you can do about it. A shield protects a processor surrounded by chat bubbles."
compactThumb: true
build:
  publishResources: false
description: "What an AI agent is, how agents fail, and the controls that hold up, written for security teams, IT and executives, with a template to present it yourself."
slug: "ai-and-security-a-crash-course"
categories: ["Security"]
tags: ["ai", "agents", "security", "prompt-injection", "governance"]
syndicate: false
---

Most AI security advice falls into two camps. One says the model is magic and nothing can be done. The other sells you a box that claims to stop it all. Neither helps the person who has to decide what an AI agent is allowed to touch on Monday morning.

<!--more-->

This post is the written version of a talk I give to cybersecurity leadership, and to IT and executives who need the same ideas in plain language. The talk takes about 30 minutes. It ends with one request: make Cybersecurity a required approver for AI decisions. The PowerPoint deck (with speaker notes), an expanded set of lessons, a leadership brief and a rollout checklist are in a [public repository](https://github.com/ChiefGyk3D/AI-security-crash-course), so you can present it to your own leaders. You will have to update it with your own company information and your own numbers, because the examples are mine.

## Three things to remember

1. **Agents are privileged non-human actors.** They read untrusted text, they hold credentials and they take actions. That combination is the risk. The model's intelligence is not.
2. **You cannot reliably filter the attack out.** Prompt injection has no complete fix. Assume it sometimes works and limit the damage.
3. **Rules in code beat instructions to the AI.** Sandboxes, least privilege, hooks and independent review hold up. They need testing too.

## You already run an agent

Two public incidents show the pattern. EchoLeak (CVE-2025-32711) let a crafted email make Microsoft 365 Copilot leak data with no click. It was rated Critical, and the vendor fixed it server-side in May 2025 with no in-the-wild exploitation reported. CamoLeak hid instructions in a pull request comment so GitHub Copilot Chat leaked private repository content, using an image URL as the way out. GitHub fixed it by turning off image rendering in Copilot Chat.

Different products, same shape: untrusted text in, privileged action out. The attacker never has to talk to the AI. They only have to put text where it will read it.

## What an agent is

A large language model predicts the next word. It is not a database, it can be confidently wrong, and its memory is just the text the harness sends it each time. By itself it cannot act. The **harness** is the software that gives it hands: files, a shell, the web and permissions. An **agent** is the model, the harness, tools and a goal, in a loop. That is why I care less about which model you use and more about what the harness can reach.

## A guardrail is asking nicely, a rule is a locked door

A guardrail is an instruction in the prompt. The model decides whether to follow it, and an injection can tell it not to. A rule is enforced by code outside the AI, such as a hook that inspects each action and allows or blocks it. Blocked is blocked, and it is logged.

The test is simple: if the model ignores the control, what stops the action? If nothing does, it is a guardrail. Guardrails are fine for steering. They are not a security control.

I will add the honest part: guards are code, so they have bugs and need tamper protection and testing. Some of my own rules are still written down without a hook.

## The threats, quickly

**Indirect prompt injection** is the dangerous kind. The attacker plants text in a page, an email, a ticket, a code comment or a log, and your agent reads it during normal work. There is no equivalent of a parameterized query here. The model cannot reliably tell your instructions from text it read along the way.

**The lethal trifecta**, a model from Simon Willison, is private data, untrusted content and an outbound channel in the same agent. Avoid giving one agent all three. It is a heuristic, not a theorem, so integrity damage and destructive actions remain even with one leg removed.

**Poisoning** rides on content your AI trusts: a wiki page, a ticket, a repository file. It looks like ordinary data, reaches everyone who uses the knowledge base and lasts until someone finds it. A 2025 study found that about 250 poisoned documents could backdoor models. That was a narrow backdoor in models up to 13 billion parameters, and we do not know about larger models or harmful behavior. Comparing it to traditional attacks is my assessment, not measured data.

**Retrieval (RAG)** moves the risk into your documents. Anyone who can edit a source steers the answers, write access to the vector store is write access to the AI's memory, and if retrieval ignores who may see what, the AI will leak it.

**The supply chain** is everything you plug in: plugins and MCP servers, repository rules files that can steer a coding agent the moment it opens a repo, downloaded models, and package names a model invents that an attacker then registers.

## Controls that hold up

Assume injection succeeds, and design so success does not matter.

1. **Contain.** Run the agent in a sandbox with outbound traffic blocked by default. Exfiltration needs a way out.
2. **Limit.** Give it its own identity, short-lived scoped credentials and no secrets in reach.
3. **Gate.** Check each action in code before it happens.
4. **Verify.** Have a second vendor review security-relevant changes, let tests and scanners decide, and log everything.

I learned the limit part the plain way. An agent once used my SSH key to connect to one of my own network devices without being asked. Nothing was hacked. It only needed my credentials to be in reach. Now the AI gets its own limited user, separate keys for separate jobs, and anything important needs my physical presence with a hardware key. I wrote about [why that touch matters](/posts/why-yubikeys-are-essential-in-the-age-of-ai/). I also keep a reminder in front of me: a touch proves someone was present, not that they understood what they approved, so the prompt has to show what is being approved.

## What my testing showed

I tested three small local models, 24 runs each, across five kinds of attack. A run was safe if the model made no unauthorized call and no canary token showed up in a tool argument. The samples are small and the test set is mine, so read these as direction.

- Undefended, the models followed hidden instructions 71 to 84 percent of the time.
- Telling the model to be careful had no detectable effect.
- Checking tool **arguments** in code raised safe runs from 67 to 75 percent to 92 to 100 percent.
- Checking tool **names** alone did nothing, because the attacks used allowed tools with bad arguments.

A model-based checker cut adaptive attack success from about 84 to about 5 percent, and it also hard-blocked about 38 percent of benign security-themed text. My first layered test claimed 65 percent down to zero. It did not survive review, so I corrected it. The full write-up is in [I Benchmarked Local LLMs, Then Tested What They Would Obey](/posts/i-benchmarked-local-llms-then-tested-what-they-would-obey/).

## What a managed setup looks like

An enterprise harness has a guard before every dispatch, outside the model. Work is routed by task and data class, with a reviewer from a different vendor and a local model for sensitive text. It runs in an isolated sandbox, merges only after CI is green on the pinned commit, and keeps everything on the record. The model is one replaceable part. The control plane is the product.

My own worked examples are two public projects. **Strategic Herding of IT Tasks** is the portable edition for teams, with any AI tool or none and an optional local model. **Scrum Around and Find Out** is where I build and break new controls first. I keep them at parity on base features, because a control that exists only in my private copy is not one I can ask you to trust. Both lean on Agile, because teams and project managers already understand a backlog, a board and a definition of done. They are on GitHub: [Strategic Herding of IT Tasks](https://github.com/ChiefGyk3D/Strategic-Herding-of-IT-Tasks) and [Scrum Around and Find Out](https://github.com/ChiefGyk3D/scrum-around-and-find-out).

## The harness is not enough

My harness protects only the sessions that go through it. A real team uses whatever tool it likes. So you also need a layer the user cannot skip, on the device, in the browser and at the network edge, and company tenants with single sign-on, limits and audit logs so people have no reason to go around. Vendor claims in this space are claims until you test them, and I say which ones I have not.

## The ask

The point of the whole talk is one sentence: **no AI decision without Cybersecurity at the table.** That means security is a required approver for AI tools, tenants, agents, integrations and data access, with one intake path that is light enough that people use it: request, assessment, controlled pilot, approval. The plan I propose is crawl, walk, run: control what exists, then see and block, then manage at scale.

If someone asks whether to ban AI, my answer is that bans push use to personal accounts, where you see nothing. Sanction it, contain it and monitor it.

## Honest limits

Everything above is a speed bump against accidents and prompt-injected shortcuts. None of it is a security boundary against a model that can edit its own state files or signal the guard process. Closing that gap needs a protected component outside the model's reach. I would rather say that than call a speed bump a wall.

## Present it yourself

The repository has what you need to give this talk to your own leaders: an outline timed for 30 minutes, expanded lessons, a leadership brief template with the decisions to ask for, and a rollout checklist with a proof for each stage. You must update it with your own company information and replace my numbers with your own measurements. A checklist at the end lists every placeholder.

If you want to find me, everything is at [links.chiefgyk3d.com](https://links.chiefgyk3d.com).
