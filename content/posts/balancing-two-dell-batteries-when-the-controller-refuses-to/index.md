---
title: "Balancing Two Dell Batteries When the Controller Refuses To"
date: 2026-12-06T18:15:00-05:00
draft: false
description: "How Dell Battery Balance tracks wear and manages charge thresholds on a dual battery rugged laptop."
slug: "balancing-two-dell-batteries-when-the-controller-refuses-to"
categories: ["Open Source"]
tags: ["linux","battery","dell","python","open-source"]
syndicate: false
image: "featured.webp"
imageAlt: "AI-generated illustration of two rugged laptop battery packs side by side on a dark background, each with a small ID chip, one with a green check mark"
build:
  publishResources: false
---

The embedded controller in my Dell Latitude 5430 Rugged does not discharge its two hot-swappable batteries in parallel. It drains them sequentially. That means one pack can do nearly all the work while the other sits near 100 percent, even though the machine has two batteries installed and Linux reports both of them normally.

<!--more-->

"One battery drains faster" is not the fault here. That is the design.

The problem is what that design does to the packs over time. The working pack takes the cycle wear. The idle pack avoids those cycles, but spends its time pinned at a high state of charge, where lithium-ion batteries age fastest, especially when they are warm. Evening out wear requires dealing with both sides. I cannot just rotate which pack gets discharged. I also need to stop the idle pack from floating at 100 percent.

That is what `dell-battery-balance` grew around. It was built for and tested on one machine: a Dell Latitude 5430 Rugged with BAT0 as the primary pack and BAT1 as the slice pack. The tested stack is Debian 13 or Parrot Security 7.3, Linux 7.1, Python 3.13, and BIOS 1.45.0. It is not a claim that every dual-battery Dell behaves the same way. It is a tool built from what this machine actually does.

## The wear counters were not useful

Reading battery wear sounds simple until the counter says zero forever.

Both packs exposed `cycle_count` through the kernel, but both values were 0. That did not agree with reality. The ACPI batteries on this machine implement `_BIF`, which has no cycle-count field, rather than `_BIX`, which does. The two packs I started with still reported 0 after the tool had measured roughly three and four full cycles through them.

Those original packs also shared one serial and one ePPID, the pattern I had to treat as counterfeit or third-party hardware rather than a reliable physical identity. I named them Fake-A and Fake-B, and they are retired now. Between the shared identity and the permanently zero kernel counter, trusting the convenient fields would have meant tracking the wrong thing with bad data.

So the tool measures wear itself.

The cycle side is EFC, or equivalent full cycles:

```text
EFC = cumulative charge out / design capacity
```

It integrates changes in `charge_now`, measured in microamp-hours. There is no voltage estimate in that calculation, so voltage sag does not turn into invented battery wear. Two half-capacity discharges add up to one equivalent full cycle, even if neither one looks like a traditional charge-from-full cycle.

The other side is a calendar score. It counts hours weighted by charge level and temperature, rising to 4x at 100 percent and using an Arrhenius-style doubling for each 10 C increase. That score is comparative, not an attempt to declare the remaining life of a pack. It lets the tool compare how much high-charge, high-temperature exposure one pack has accumulated against the other, including time carried across a pack's removal and reinsertion.

I kept the rotation decision narrower. The "swap this pack in, pull that one" hint compares EFC with a 0.5 EFC deadband. Calendar stress is displayed and exported, but it does not decide which pack to swap. I looked at that choice again on December 6 and left it alone.

## The firmware has the lever Linux needs

Measurement only tells me the packs are drifting apart. The useful control is in `dell-wmi-sysman`, which exposes independent charge start and stop thresholds for each pack. Firmware allows a start threshold from 50 to 95 and a stop threshold from 55 to 100.

Lowering one pack's ceiling shifts load away from it, regardless of which pack the embedded controller prefers to drain first. That makes the policy safe to use before every detail of the controller's ordering is known. The tool still measures that ordering and reports which pack the "EC reaches for first," but the balancing lever does not depend on guessing correctly.

The balancing profiles put one pack in a protect band and the other in a work band. Once their EFC difference crosses the 0.5 deadband, the roles can flip. The deadband matters because a policy that changes direction on every tiny difference would spend its time oscillating instead of balancing anything.

And the apply layer does not blindly keep writing firmware settings. It writes ceilings only when they need to change, then reads the values back.

## September 12: one script became a system

The first commit landed on September 12, 2026: "Add dual-battery wear tracking and charge-ceiling balancing." The project did not stay one script for long. That same day it gained a Plasma 6 tray applet, a design specification, and a split into a package with configuration and profiles.

The profiles became `daily`, `field`, `conference`, `travel`, and `storage`. The policy engine handled the protect and work bands, while the apply layer owned the firmware writes and verification. A pack registry tracked the batteries separately from the slots.

That distinction matters on a machine with hot-swappable packs. A slot is BAT0 or BAT1. A physical battery can leave one of those slots, sit on the bench, and come back later. The registry calls each continuous occupancy of a slot a tenure. It detects swaps and carries bench aging across reinsertion rather than pretending a removed pack stopped existing.

Firmware writes also did not justify running the whole service as root. The privilege design used a scoped service account with polkit actions for the operations it needed. A bypass in the polkit-class handling was found and closed that same day.

## September 13 and 14: operating it like a real tool

On September 13, the tray applet gained a configuration dialog with profile, pack, and general pages. Desktop notifications arrived, along with a Prometheus export written to `metrics.prom` every tick. Sample-log retention defaulted to three years. Those changes became versions 0.3.0 and 0.3.1.

A hot-swap also exposed another kernel behavior. When BAT0 was removed and returned, the kernel recreated its device without the `charge_control` files until reboot. That looked bad from sysfs, but it did not break balancing. The scoped service account could still set the thresholds through sysman.

Version 0.4.0 followed on September 14 with the conference profile. Its job is more specific than "charge the batteries." It can keep the machine full during the day, hold it overnight on AC, then use an RTC wake alarm to begin a top-off timed to finish before a configured leave-at time. The re-suspend is guarded, with a still-going-out check, warnings, and an option to extend. The test count had reached 325.

## September 26 and 27: identifying the pack, not the slot

By September 26, version 0.5.0 could recognize a battery by its own ePPID. Dell's ePPID is a per-unit part and sequence identifier, read here through the `dell-wmi-ddv` kernel driver. Once the tool could vouch for that identity, it no longer needed to ask which known pack had been inserted.

Version 0.5.1 made the conservative case explicit: an identity change is never guessed to mean "same." Version 0.6.0 recorded a pack's firmware cycle count alongside the EFC measured by the tool, and the README was tightened to say exactly which hardware had actually been tested.

Then BAT1 demonstrated why a fingerprint built from several apparently useful fields can be worse than one good field. For an entire session, BAT1's serial mirrored BAT0's serial while BAT1's ePPID remained its own. Version 0.6.1 changed the fingerprint to the ePPID alone.

Version 0.7.0 added a check command that reads the installed packs twice, 15 seconds apart. It also added a lock so two state writers cannot collide. Waiting for a second reading is slower than declaring an identity from one sample, but BAT1 had already shown why one sample deserves skepticism.

## October 5: compare all three cycle counts

Python 3.13 became required on October 3. The tests were made safe to run as root, and Semgrep findings were triaged.

Two days later, version 0.7.1 corrected the twin rule. The rule exists because Fake-A and Fake-B shared an identity. If two installed packs keep reading identically, the tool cannot honestly claim that the shared value uniquely identifies either physical battery. But the earlier rule had condemned three genuine packs after only two mirrored samples. Version 0.7.1 raised that requirement to 15 matching samples in a row so one brief mirror would not classify genuine hardware as clones.

Version 0.8.0 added another view of cycle wear. It can read each pack's own firmware cycle count through Dell DDV WMI using the `acpi_call` module. That path is opt-in and root-only. The service account never touches it.

The comparison on October 5 was useful because it put all the counters next to each other. Dell DDV reported cycle counts of 2 and 3. The tool's own measurements were 2.46 and 2.79 EFC. The kernel still reported 0 for both packs. The firmware counts and measured EFC were not identical measures, but they were describing the same physical history while the kernel field described nothing.

Version 0.9.0 then stopped asking about packs the tool could recognize or vouch for. A genuine pack's ePPID carries that pack's own Dell part number. The clone pair's ePPID did not. The tool also started reading the packs immediately when one went in or out instead of waiting for the normal sampling path.

My three genuine packs are Alpha, Bravo, and Charlie, all Dell DRPTT67. New genuine packs are named from the NATO alphabet. The two clone-signature packs remain Fake-A and Fake-B.

On October 12 and 13, the project gained `SECURITY.md`, documentation for the group-writable state modes, and a fix for a benched pack with no learned ePPID. In that case the tool asks instead of inventing a battery.

## December 6: it forgot batteries that never left

By December 6, the identity machinery had a failure that was impossible to ignore. The tool kept forgetting installed batteries even when they had not been removed, which meant repeatedly confirming the same pack.

The live state showed two separate problems feeding each other. Alpha, Bravo, and Charlie had all been marked `identity unreadable` by the twin rule, with no fingerprint stored. An unreadable pack is never recognized by ePPID, so every apparent occupancy change triggered another question.

That verdict no longer matched the readings. Both slots had distinct, confirmed ePPIDs for 143 matching samples in a row. The existing self-heal ran once behind a migration flag. If the twin rule made a bad decision after that migration, the unreadable mark became permanent.

Separately, BAT1 sometimes mirrored BAT0's readings for a moment. Its charge value would jump away, then return about 15 seconds later. The tool treated the jump away as a possible battery swap and the jump back as another one. Each apparent swap opened a tenure even though nobody had removed the pack.

The count showed how often this happened. BAT1's tenure counter went from 115 on November 13 to 337 on December 6. That was 222 new tenures in about three weeks, most of them created by those paired glitches.

PR #71 fixed both paths. First, a pack marked unreadable by the automated twin rule can be read again once its slot has a confirmed ePPID different from the other slot's. A pack marked unreadable by hand stays unreadable. Real twins that continue reporting the same identity are still condemned.

Second, when the confirmed ePPID for a slot matches the labeled pack's fingerprint, a charge or full-capacity jump no longer opens a tenure. The jump interval is skipped for wear accounting too, so the glitch cannot add fake charge or discharge. A real design-capacity change or a different ePPID still counts as a swap.

Two tests covered the initial fix. A review caught the detail that the glitch jumps away AND back, so a third test was added for the other half of the pair. All 227 targeted tests passed, and each new test failed when its fix was removed. CI was green across Debian 13 and Parrot on x86 and ARM, plus the Python 3.13 jobs.

I installed the merged fix and checked the live machine in Eastern time. At 5:54 PM on December 6, Alpha and Bravo logged `identity read again` and `identity learned` on the first tick. I pulled Alpha, put it back, and the tool named it Alpha from its own ePPID without asking.

Charlie had been on the bench without a learned ePPID, so the tool asked about it once. After I assigned it, one tick learned its identity at 6:00:39 PM. Alpha, Bravo, and Charlie all read `id read`, and nothing was pending.
