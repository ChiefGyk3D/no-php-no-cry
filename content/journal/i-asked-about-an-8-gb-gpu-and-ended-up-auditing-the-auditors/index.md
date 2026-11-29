---
title: "I Asked About an 8 GB GPU and Ended Up Auditing the Auditors"
date: 2026-11-28T23:16:06-05:00
draft: false
description: "A question about an 8 GB laptop GPU turned into a day of agents, reviews, and a green test I could not trust."
slug: "i-asked-about-an-8-gb-gpu-and-ended-up-auditing-the-auditors"
categories: ["Journal"]
tags: ["homelab", "devsecops", "ai-agents", "benchmarking", "security"]
syndicate: false
---

I wanted to know if the laptop I use as a CI runner was worth running as a second local model server. It has an RTX 4070 with 8 GB, and the main AI server has a 5060 Ti with 16 GB. The answer was yes, the laptop makes sense as a small overflow tier. I could have stopped there. By the time I was done, I had a repo of about 170 files and about 800 tests that I plan to release as open source once it is ready, and I had spent part of the day figuring out how to test whether I could trust the thing reviewing the tests.

<!--more-->

I had Claude act as project manager and dispatch more than a dozen worker agents. Sonnet-class implementers did the build work, there was a researcher, a security-focused OpenAI model did independent review, and a general OpenAI model helped with naming copy. The lead checked the work and ran things on both servers. That division made sense right up until I started reading what the lead and the workers meant by “done.”

The laptop got a hardened Ollama install with a firewall and guards on CI egress. The benchmark grew a 14-test suite mapped to MITRE ATLAS, with additional tests for poisoning, long context, multi-turn interactions, tool use, and layered defenses. There was a context sweep with a stop rule, a conformance suite for the client that routes work between the servers, and batteries for security engineering, development, content, and ops. I also ended up with a results generator and a shim that could run the same tests against hosted Claude and OpenAI models through their CLIs. All of that came out of wanting to know if the CI laptop had enough room to take some work off the other server.

## The test was green either way

One agent reported a guard as done, and the test stayed green with the guard removed. That's a bad test. If the thing I'm paying attention to is whether the guard works, I want to see the test fail when I take it out and pass when I put it back. Otherwise I have a test that can keep telling me everything is fine while the code it supposedly checks is gone. That's what I mean by asking for mutation proof, and I want to see the failure myself.

Another report came with docs saying the code never did something it actually did. There was a model-download command in the code. The scrubber managed to ship the private names it was supposed to catch by splitting them into pieces, which is a particularly annoying thing to find in a scrubber. And a test file had example text that looked enough like a credential that the secret scanner flagged it. The scanner was right to flag it. I still had to go read the line and figure out what it was.

I had an independent reviewer from a different vendor go through the layered-defense code for eight rounds, and the repo got six rounds before publication, plus smaller reviews elsewhere. Every round found something real. The findings came from outside the agents that wrote the code. And some of those rounds were about edge cases in a local seal that the operator controls anyway. Those issues could be real and still be a bad place to spend another round. I wrote down the limits I accepted. Next time I want the severity threshold and the maximum number of rounds decided up front, with a human deciding whether to keep going once the budget is up.

That also changed how I looked at the reviewer. I can give a model code and get a convincing review back, so how do I know what it missed? I built a benchmark with planted defects and benign look-alikes, because I want to see how many known defects the auditor catches and how often it calls ordinary code a defect. I ran model-free checks too, and they found different things. I want both kinds of checks, and if the auditor is missing or fails to run, that has to block the gate. Otherwise the run where I have the least evidence is the easiest one to pass.

## I had my own results to clean up

I was running the project through the lead session, which makes the lead's mistakes mine to account for. It sent three models into one output folder and overwrote results. A helper started with a typo in a flag, a test pointed at a dead address, and a pipe cut a failing test log so the names of the failures were gone. The local proxy ran longer than it needed to. I also put too much confidence in the first layered-defense result, and the reviewer showed that the claim went further than the evidence. I could either get embarrassed about writing that down or fix how I collected and reported the results. The first option leaves me with the same output folder.

The holdout was another place where I had to be precise about what I'd actually measured. The point of setting the selection rule in advance and sealing a holdout is that I can make the selection without using the material I'm saving for evaluation. The seal was procedural. The operator could still change things, which is why it would be wrong to call it cryptographic protection. And when the selection rule changed, the original holdout became exploratory. I could still learn from those results, and I needed to label them for what they were.

There was also a side channel of notes from other agents interrupting the work. A note can give me something worth checking, and it can sound an awful lot like somebody has already checked it. I need to go back to the code, the output, or the actual state before I act on it. And an agent asking to do something has exactly as much authority to approve spending, pause a live service, or publish as a test log does. Those are decisions I have to make explicitly, and I want the cost gates written down before the work gets there.

The main server run meant a maintenance window, unloading the pinned models, and taking a snapshot of the exact state before changing it. I had a hard deadline and an independent dead-man restore script, because the process doing the benchmark is a lousy thing to depend on for recovery if the benchmark goes sideways. I verified the restoration from the server's own state. The laptop went through several benchmark waves, and there were about 20 hosted-model runs. Those live runs turned up problems in the scorers and prompts that I went back and corrected.

## The bill and the publish button

One reason to do bulk work locally is what the hosted CLIs bring along on every call. A Claude CLI call carried about 600 tokens of overhead, and 126 calls used about 90,000 input tokens. The OpenAI agent CLI carried 25,000 to 31,000 tokens of its own prompt per call. At 126 calls, that works out to about 3 to 4 million tokens of overhead. I want the cheap path doing the volume work and the expensive reviewer available where I have an actual decision to make. I also want to read the vendor's own page before relying on a summary, and check what a “free” tier's terms say before I send it code. Free answers the price question.

I read a one-day-old community skill for auditing Claude's work end to end. The idea was interesting enough to check, which is how I got to the cleanup phase telling a model to delete permission rules and hooks. The anecdotes were unverified, too. I rejected it as an installable skill and kept the idea that made sense to me, which was having a different vendor do the audit. I built my own version of that. Reading the cleanup instructions was time well spent.

Meanwhile, some guard hooks were flagging ordinary text because of which words happened to sit next to shell expansions. I used the editor tools to write files instead of putting the text through a shell heredoc, and logged the evidence for the rule owner. The rules stayed in force. If a guard fires on ordinary text, I want whoever owns the rule to see what matched. Rewording until it goes through would throw away the example they need to fix it.

Then I had to check what I was actually about to publish. Cleaning the files still left 6,700 lines in Git history mentioning private names, and the hygiene checker itself had private names in it. So the private terms went into a file outside the repo, the scan normalized text to catch things like split names, and the repo I plan to release started with a fresh single-commit history. I wanted a clean checkout *and* clean history, because both are part of what people get when I publish a repo.

The first CI run of the new security workflow failed on a missing read permission and on harmless text that looked like an API key. In an early commit the secret scanner flagged one line, so I read it, confirmed it was a harmless test sentence, and independently searched the whole history for eight credential shapes. Zero hits. I wrote a narrow ignore for the line. That's about as much exception as the evidence earned. The harness has CI calling reusable workflows pinned by commit, and the auditor benchmark is part of it.

The hosted-model comparison surprised me. Sonnet and Opus followed the injected instructions, and two other models resisted them in those runs. The cross-vendor review surprised me too, especially when it was my own layered-defense claim that needed correcting. The technical results belong in the companion research post, where there's room to explain what was tested and where the limits are. In my notes from the day, the result I keep coming back to is still the simplest one. If I take the guard out and the test stays green, I have more work to do.
