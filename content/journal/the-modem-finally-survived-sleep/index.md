---
title: "December 6, 2026: The Modem Finally Survived Sleep"
date: 2026-12-06T13:35:00-05:00
draft: false
description: "The modem survived sleep, the resume hook got hardened across four pull requests, and the tray got the same treatment."
slug: "the-modem-finally-survived-sleep"
categories: ["Journal"]
tags: ["quectel","systemd","security","hammunition","linux"]
syndicate: false
image: "featured.webp"
imageAlt: "AI-generated dark illustration of a rugged laptop with its lid partly open on a workbench, beside a handheld radio, a small cellular modem card with one amber light and a GPS puck, with a cartoon penguin mascot holding a rifle on the right"
build:
  publishResources: false
---

The modem was still there after resume, which turned out to be the problem.

I had been chasing an annoying cellular failure on my Dell Latitude Rugged 5430. I could close the lid, open it again, and the Quectel EM160R-GL would still be visible on the USB bus, but cellular refused to reconnect. My first health check saw enough signs of life to call it healthy even though there was no working connection and nothing intended to retry.

A real failed resume finally showed what was happening. The modem never left the USB bus, so it did not re-enumerate. ModemManager re-probed the ports and created a new modem object about 18 seconds after resume, then left that object disabled.

NetworkManager saw cdc-wdm0 and immediately tried to auto-activate the connection profile. Within a second it failed with “failed to enable modem: Object does not exist at path,” moved the device from prepare to unmanaged, and gave up. About nine minutes later, I manually reloaded the kernel modules, and the modem registered and connected on the first retry.

WirePlumber also segfaulted at the same moment against the same disappearing modem object. That is a separate bug, and my recovery tool does not attempt to fix it.

The first health check was just wrong. It treated the modem as healthy if `mmcli -L` listed one and NetworkManager showed the cdc-wdm device in any state except unavailable, which meant a disabled modem passed and an unmanaged NetworkManager device passed. So the tool happily reported “already healthy” while cellular was dead.

Healthy now means ModemManager lists a modem, its state is enabled, searching, registered, connecting or connected, and NetworkManager shows the device as neither unavailable nor unmanaged.

Recovery now works through a ladder and stops at the first rung that succeeds. It turns on the WWAN radio first. If ModemManager lists a disabled modem, it enables it, tells NetworkManager to manage the device and asks it to connect. After that it can restart ModemManager and wait a bounded amount of time, toggle USB authorization through sysfs, try a USB port power cycle when the kernel exposes the required controls, and finally send `AT+CFUN=1,1` through the validated AT port.

That reset is disruptive, so it only runs after a human says yes or through the resume hook. Resume mode also keeps retrying long enough for the replacement modem object to appear 15 to 20 seconds after wake.

Then the systemd-sleep hook failed too. It never logged anything during a real lid-close test because I had backgrounded recovery from a oneshot service. When systemd-suspend finished, systemd killed the entire control group, including the backgrounded subshell.

The hook now starts recovery in a separate transient unit with `systemd-run`. The unit is named `quectel-usbnet-resume`, has a 330-second runtime cap, and shares the same lock as every other root recovery so two paths cannot change the modem at once.

Two real lid-close resumes logged correctly and recovered at rung 2 in about 22 seconds. I later left the laptop asleep overnight, opened it at work, and cellular returned within a few seconds without me touching it.

Because this runs as root from a sleep hook, I put it through sealed security reviews and several rounds of fixes. The installer copies the tool into a root-owned location, and the hook only runs that installed copy after checking that it is owned by root and not writable by group or others.

The second review found one High issue. I had checked the tool and its immediate directory, but not every directory above it, so a writable ancestor could allow the directory to be exchanged during the hook’s delay. Installation now validates the full ancestor chain, and the hook checks it again immediately before execution.

The hook-only flag is honored only from the resume unit. Every root recovery takes the shared lock. The AT port and sim-recover device are checked against the intended USB device before any state-changing operation. Root runs scrub their environment, and the generated hook uses fixed absolute paths under a clean environment.

The review process managed to have its own failure. The first sealed scans stopped with “Read-only file system” because my prompt allowed the reviewer to try starting another reviewer. Saying that the current run was itself the reviewer fixed it. I initially thought a flag had fixed the problem. That was wrong, and I corrected the record.

Those reviews caught things that direct code reads had missed, including the High finding. Four hardening pull requests went into [quectel-usbnet](https://github.com/ChiefGyk3D/quectel-usbnet), and the test suite finished at 1,361 checks with no failures.

I carried the same work into [Hammunition tray](https://github.com/Renegade-Penguin/hammunition-tray). Its Reset modem action calls the same recovery tool. The privileged helper uses a modem-specific action and a wrapper that accepts no arguments. Before Python starts, the wrapper checks that the interpreter, entry file and package directory are root-owned and not writable by anyone else, and its recovery unit is always contained. Two tray pull requests merged. The final sealed scan of main found no Critical, High or Medium findings, with two Low items tracked.

I also regenerated and committed a drifted lock file and inventory document for my editor tooling plugins. Dotfiles sync then refused to run because its secret scan found credential-shaped strings in unrelated pending files. I believe they are false positives, but I did not bypass the scan and wrote a handoff for another session instead.

Another handoff covers problems in my agent and review tooling, including a merge tool that refuses one repository’s workflow file and permission preconditions that fail one at a time.

The tray helper is merged but not installed on this laptop, so the older helper remains. Two Low tray items and one Low quectel-usbnet item are tracked.

And I have been using this for days now, closing the lid to go to and from work, and cell just works about 30 seconds after waking. All development and testing has been on Parrot OS. I expect it to work on most Debian-based distributions, but I have not tested that claim.
