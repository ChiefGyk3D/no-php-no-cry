---
title: "December 6, 2026: Dell Battery Balance"
date: 2026-12-06T18:20:00-05:00
draft: false
description: "Development notes on Dell Battery Balance from September through December 2026."
slug: "dell-battery-balance-september-to-december-2026"
categories: ["Journal"]
tags: ["linux","battery","dell","python","open-source"]
syndicate: false
image: "featured.webp"
imageAlt: "AI-generated illustration of two rugged laptop battery packs side by side on a dark background, each with a small ID chip, one with a green check mark"
build:
  publishResources: false
---

## September 12

I made the first commit, "Add dual-battery wear tracking and charge-ceiling balancing," for the Dell Latitude 5430 Rugged. Its embedded controller charges and discharges BAT0 and BAT1 sequentially, so one battery takes most of the cycle wear while the other sits near 100 percent taking calendar wear. One pack draining first is the design, not a broken battery.

The kernel's `cycle_count` was 0 for both packs because these ACPI batteries implement `_BIF`, not `_BIX`. It stayed at 0 after I had measured roughly three and four full cycles through the original packs, so I measured wear directly. EFC is cumulative charge out divided by design capacity, integrated from `charge_now` in microamp-hours without a voltage estimate. The calendar score weights time by charge and temperature, up to 4x at 100 percent with Arrhenius-style doubling for each 10 C.

The control is `dell-wmi-sysman`, which exposes separate start and stop thresholds for each pack. Lowering one ceiling shifts work away from that pack regardless of the controller's drain order.

That first day also added the Plasma 6 applet, design spec, package split, configuration, and the `daily`, `field`, `conference`, `travel`, and `storage` profiles. Balancing flips protect and work bands after a 0.5 EFC difference. The registry tracks physical packs through tenures, swaps, and time on the bench. Firmware writes use a scoped service account and polkit actions, and I closed a polkit-class bypass the same day.

## September 13 and 14

On September 13, I added the applet configuration pages, desktop notifications, Prometheus metrics on every tick, and three years of sample-log retention by default. Those changes became 0.3.0 and 0.3.1.

Hot-swapping BAT0 showed that its recreated kernel device can come back without `charge_control` files until reboot. Balancing still worked because the service account could set thresholds through sysman.

Version 0.4.0 landed on September 14 with the conference profile. It can keep the packs full by day, hold them overnight on AC, then wake by RTC for a top-off timed to finish before the leave-at time. The re-suspend has a still-going-out guard, warnings, and an extension path. The project had 325 tests.

## September 26 and 27

Version 0.5.0 started identifying packs by ePPID, Dell's per-unit part and sequence number read through `dell-wmi-ddv`. It stopped asking when it could vouch for a pack. Version 0.5.1 refused to guess that an identity change meant the same pack, and 0.6.0 recorded firmware cycle count beside measured EFC.

On September 27, BAT1's serial mirrored BAT0's for a whole session while BAT1 kept its own ePPID. I changed the fingerprint to ePPID alone in 0.6.1. Version 0.7.0 added a check command that reads twice, 15 seconds apart, and a lock to stop state writers colliding.

## October 5

The original Fake-A and Fake-B packs shared one serial and one ePPID, so the twin rule had a real purpose. But it condemned the genuine Alpha, Bravo, and Charlie packs after two mirrored samples. Version 0.7.1 required 15 identical samples in a row instead.

Version 0.8.0 added opt-in, root-only reads of each pack's firmware cycle count through Dell DDV WMI and `acpi_call`. The service account never uses that path. DDV reported 2 and 3 cycles that day, my measured EFC was 2.46 and 2.79, and the kernel still said 0 for both.

Version 0.9.0 stopped asking about packs it could recognize or vouch for and read them as soon as one went in or out. Genuine ePPIDs carried the pack's own Dell part number, unlike the clone pair's. The rotation hint continued to use EFC and the 0.5 deadband. Calendar stress stayed visible and exported, but out of the swap decision.

## December 6

The tool was forgetting installed batteries and asking me to confirm them repeatedly. Alpha, Bravo, and Charlie, all Dell DRPTT67 packs, were marked `identity unreadable` with no fingerprint even though both slots had distinct, confirmed ePPIDs for 143 samples in a row. The old recovery ran only once as a migration, so a later bad twin verdict stuck.

BAT1 also sometimes mirrored BAT0's readings. The charge value jumped away and returned about 15 seconds later, and both jumps looked like swaps. Its tenure count rose from 115 on November 13 to 337 on December 6, or 222 new records in about three weeks, mostly without the pack moving.

PR #71 lets an automated twin verdict recover when the slot has a confirmed ePPID different from the other slot. A hand-marked unreadable pack stays unreadable. When the confirmed ePPID matches the labeled pack, a charge or full-capacity jump no longer starts a tenure, and that interval is skipped for wear accounting. A different ePPID or real design-capacity change still counts as a swap.

Three new tests covered the fix, including the jump away and back. All 227 targeted tests passed, each new test failed without its fix, and CI was green across Debian 13 and Parrot on x86 and ARM plus Python 3.13.

At 5:54 PM Eastern, Alpha and Bravo relearned their identities on the first tick. I pulled Alpha and put it back, and it was recognized without a question. Charlie had no learned ePPID from its time on the bench, so I assigned it once. One tick later, at 6:00:39 PM, it was learned. All three packs read `id read`, with nothing pending.
