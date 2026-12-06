---
title: "Closing the Lid Killed My Cellular Modem"
date: 2026-12-06T13:30:00-05:00
draft: false
description: "Closing the lid left my Quectel modem disabled and nothing retried. Why my health check called it healthy, and the recovery ladder and fix."
slug: "closing-the-lid-killed-my-cellular-modem"
categories: ["Open Source"]
tags: ["ham-radio","linux","cellular","quectel","systemd","modemmanager"]
syndicate: false
image: "featured.webp"
imageAlt: "AI-generated dark illustration of a rugged laptop with its lid partly open on a workbench, beside a handheld radio, a small cellular modem card with one amber light and a GPS puck, with a cartoon penguin mascot holding a rifle on the right"
build:
  publishResources: false
---

The modem did not disappear when I closed the lid. It stayed on the USB bus, came back as a new ModemManager object about 18 seconds after resume, and then sat there disabled while NetworkManager tried once and gave up.

<!--more-->

That was the most annoying problem with cellular on my Dell Latitude Rugged 5430. It worked normally until I closed the lid, then I would open it again to find the modem still present, the connection profile still there, and no cellular connection. Nothing retried, so it stayed broken until I intervened.

This laptop is part of my Hammunition project, and I bought it as a ham radio laptop with the intention of adding real GPS and cellular from the start. It has both now, and I can even send and receive text messages from the laptop along with using cellular for some other tasks.

Getting there took going through several modems, because of course it did.

## Finding the modem

I bought every modem Dell lists as compatible with the Latitude Rugged 5430, covering every Dell part number. All except the eventual Quectel came from eBay, and every one of them was confirmed working in Windows.

Linux was a different story. Some kind of worked, some did not work at all, and I had various degrees of success without any of them reaching 100 percent.

After several deep dives, I found out on a Lenovo forum that the Quectel EM160R-GL works in this Dell. It was the first modem that actually worked, and the tweaks were small compared to buying and testing everything Dell calls compatible. Here they are, since this is the part that will save you time.

**Tweak 1: switch it from MBIM to QMI.** The card ships in MBIM mode, and ModemManager 1.24 never finished setting it up that way on my machine. I turned ModemManager's logging up to debug (`mmcli -G DEBUG`) and read what it was actually sending. It made it through about twenty normal MBIM transactions (device caps, SIM slots, UICC access), then sent a request on the `qdu` service, and the modem never answered. After ten timeouts of about twenty seconds each, ModemManager marked the modem invalid and never tried again.

QDU is the firmware-update service, and ModemManager has a Quectel path that uses it, so I suspect that request is the cause. I could not confirm that, so it stays a suspicion. What I did observe is that switching the card to QMI mode with `AT+QCFG="usbnet",0` made it register on LTE, connect and pass traffic right away. It binds as `cdc-wdm0` with `qmi_wwan`. My script handles that with `sudo quectel-usbnet set qmi`, and `set mbim` puts it back. Add `--dry-run` if you want to see the steps first.

One thing I got wrong while debugging, so you do not: do not point `mbimcli` at `cdc-wdm0` while ModemManager is still initializing. It opens and closes the device, which tears down ModemManager's own MBIM session and makes its next command fail with `NotOpened`. That muddied one of my tests.

**Tweak 2: set a route metric so cellular does not quietly win.** Once the modem works, NetworkManager's gsm profile leaves `ipv4.route-metric` at -1, which means automatic, and the modem's default route can beat Wi-Fi. I did not want the laptop running on cellular with Wi-Fi sitting right there, so I raised it:

`nmcli connection modify "<gsm profile>" ipv4.route-metric 1100 ipv6.route-metric 1100`

That keeps cellular up as a fallback, and `ip route show default` should show the Wi-Fi route first.

**Tweak 3: the SIM can wedge after a wake.** The modem can come back with the USIM application stuck in a state QMI calls `illegal` even though `AT+CPIN?` still says READY. ModemManager then marks the modem `failed: sim-missing` and never retries. Powering the SIM off and back on through `qmicli --uim-sim-power-off=1` and `--uim-sim-power-on=1` fixes it, and `quectel-usbnet sim-recover` does that for you.

For the exact setup I tested, my unit is the AU firmware variant (`EM160RGLAUR02A07M4G`) on USB 3, on Debian 13 base (Parrot 7.3), kernel 7.1, ModemManager 1.24.0, libmbim 1.32.0 and libqmi 1.36.0. MBIM mode failed every time there. QMI mode worked. A newer firmware might make the QDU request work, but Quectel does not publish builds, so I have not tried one.

And this fix is for the card, not specifically the Latitude Rugged 5430. The slot is technically M.2, but the modem appears to the system as a USB device (`lsusb` lists it as 2c7c:0620). Anyone with a compatible slot should be able to use the same tooling on a Debian-type system.

I developed and tested it on Parrot OS, which I daily drive on the Hammunition laptop for security and radio work. I expect it to work on most or all Debian-based distributions, but only Parrot OS is tested.

The result is [quectel-usbnet](https://github.com/ChiefGyk3D/quectel-usbnet), a Bash script with an installer for the resume hook, a recovery ladder, status and dry-run commands, and a test suite that finished this round at 1,361 checks with no failures.

## Using cellular first

The modem is not there just so I can say it works. The `uplink` command changes connection priority, including a cell-first mode that puts cellular ahead of Wi-Fi and Ethernet.

Normally I want Ethernet, then Wi-Fi, then cellular. But when I am working on the network itself, cell-first lets the laptop stay online without depending on the network I am currently taking apart.

That has already come in handy a few times while rebuilding my homelab after a flood about two months ago. If the local network is down because I am repairing it, I still have internet over cellular while I fix it.

The [Hammunition tray](https://github.com/Renegade-Penguin/hammunition-tray), a small system tray and Plasma applet for device controls in my Hammunition ham radio software project, also has an uplink control. It now has a Reset modem action that calls the same recovery tool instead of growing another recovery path.

## Resume was actually broken

A real failed lid-close cycle finally produced useful evidence.

The Quectel stayed on the USB bus through suspend and did not re-enumerate after resume. ModemManager re-probed the available ports and created a new modem object about 18 seconds later, but left it disabled.

NetworkManager saw cdc-wdm0 and tried to auto-activate the cellular connection profile. Within a second it failed with:

`failed to enable modem: Object does not exist at path`

Then the device moved from prepare to unmanaged and NetworkManager gave up. The modem sat there for about nine minutes until I manually reloaded the kernel modules, at which point it registered and connected on the first retry.

WirePlumber, the audio session manager, also segfaulted at the same moment against the same vanishing modem object. That is a separate bug and my tool does not attempt to repair it, but another process losing the same object during the transition helped show what was happening.

My first health check made the whole thing harder to find because it was wrong. It called the modem healthy when `mmcli -L` listed one and NetworkManager reported the cdc-wdm device in any state except unavailable.

A disabled modem passed. An unmanaged NetworkManager device passed. So the tool could report “already healthy” when there was no cellular connection and nothing in the stack planned to try again.

The corrected check requires ModemManager to list a modem in the enabled, searching, registered, connecting or connected state. NetworkManager must also show the device as something other than unavailable or unmanaged.

Once it could recognize the actual failure, I turned recovery into a ladder that checks health after each rung and stops when the modem works:

1. Turn the WWAN radio on with `nmcli radio wwan on`.
2. If ModemManager lists a disabled modem, enable it with `mmcli`, tell NetworkManager to manage the device, and ask NetworkManager to connect it.
3. Restart ModemManager, then wait a bounded amount of time for the modem to appear.
4. Toggle the USB device’s authorized state from 0 to 1 through sysfs. If that is not enough (rung 4b), power cycle the USB port: hub port disable and enable when the kernel exposes it, otherwise driver unbind and bind.
5. Send `AT+CFUN=1,1` to the modem’s AT port.

The final command resets the modem, so it only runs after an explicit human yes or when recovery is running through the resume hook. An ordinary status or recovery command should not silently jump to the most disruptive option.

Resume mode also retries long enough for the timing I actually observed. The replacement modem object may take 15 to 20 seconds to appear after resume, and a quick one-shot check will miss it.

## Then the hook broke

Fixing the health check exposed another bug: the systemd-sleep hook logged nothing during a real lid-close cycle.

I had launched recovery in a backgrounded subshell, but systemd-suspend is a oneshot service. When it finishes, systemd kills the entire control group, and my backgrounded process was still in that group. It died before doing anything useful.

The hook now launches recovery as a separate transient systemd unit using `systemd-run`. The unit is named `quectel-usbnet-resume`, has a 330-second runtime cap, and shares a lock with every other root recovery. A tray action, manual recovery and resume recovery cannot all start changing the modem at once.

With that change, I ran two real lid-close tests. Both logged correctly and recovered at rung 2 in about 22 seconds. The modem existed but was disabled, so the tool enabled it, returned it to NetworkManager management and connected without escalating to a USB or modem reset.

Then I left the laptop asleep overnight. I opened it at work, and cellular came back within a few seconds without me touching it.

## Hardening the root path

The recovery hook runs as root, so I put it through sealed security reviews and fixed the findings over several rounds.

The installer copies the tool into a root-owned location, and the hook executes only that installed copy. It refuses to run unless the copy is root-owned and cannot be written by group or others.

The second review found one High issue. I checked the installed tool and its immediate directory, but not every directory above it. A writable ancestor could allow that directory to be exchanged during the few-second delay before execution.

Installation now checks the complete ancestor chain, and the hook checks it again immediately before running the tool.

The `--from-hook` flag is accepted only when the process is inside the resume unit created for it. Every root recovery takes the shared lock. Before changing state, the tool checks that the AT port and sim-recover device belong to the intended USB device. Root execution scrubs the inherited environment, and the generated hook uses fixed absolute paths under a clean environment.

The review tooling had its own stupid failure. My first sealed scans stopped with “Read-only file system” because the prompt allowed the reviewer to call another reviewer, so it tried. Explicitly stating that the current run was itself the reviewer fixed it.

I initially credited a flag with fixing the problem. That was wrong, and I corrected the record.

The reviews caught problems that direct code reads missed, including the High finding. Four hardening pull requests merged into quectel-usbnet.

I gave Hammunition tray the same treatment. Its privileged helper uses a separate modem-specific action and a wrapper that takes no arguments. Before Python starts, the wrapper verifies that the interpreter, entry file and package directory are root-owned and not writable by anyone else. The recovery unit is always contained.

Two tray pull requests merged, and the final sealed scan of the tray’s main branch found no Critical, High or Medium findings. Two Low items are tracked.

## Carrying the laptop

Under heavy load, the Dell Latitude Rugged 5430 runs for roughly four to six hours, and under regular loads it lasts more than a work day. It also has a hot-swappable spare battery, and I found a third-party external charger for it.

I already proved this setup at GrrCon and QueenCity Con. I can carry the laptop on its shoulder strap, take my water bottle and keep a spare battery in a pocket or bag. When battery bay 0 drops to 10 percent, I swap it.

The laptop does balanced charging, and the two packs wear differently, so I wrote a tool for it: [dell-battery-balance](https://github.com/ChiefGyk3D/dell-battery-balance). It tracks wear per pack (equivalent full cycles and calendar stress) and shifts the charge ceilings to even them out, through the `dell-wmi-sysman` charge attributes (`CustomChargeStart` and `CustomChargeStop` for the primary, the `Slice` ones for the second pack). It is built for and tested on this one machine, a Latitude 5430 Rugged on BIOS 1.45.0 with Parrot 7.3, Dell DRPTT67 packs, and it needs Python 3.13. Day to day I cap both batteries at 80 percent. For conferences or field days I unlock them to 100 percent.

With the shoulder strap, hot-swappable batteries, cellular uplink and true GPS, this is the field laptop I intended to build.

## Still open

The tray’s new privileged helper is merged but is not installed on this laptop yet, so the older helper remains installed.

Two Low tray findings and one Low quectel-usbnet finding are tracked. There are no open Critical, High or Medium findings from the final tray scan.

I have been using this for days now, closing the laptop to go to and from work, and cell just works about 30 seconds after waking it up.

And actual distribution testing is still limited to Parrot OS. I expect the tool to work on most or all Debian-based distributions, but I have not tested those systems.

The GPS is separate hardware from the cellular modem. It is a u-blox GNSS receiver in the laptop, connected over USB as `1546:01a9` and read through gpsd at `/dev/gps0`, and it is way more accurate than the alternatives. When I start wardriving, I plan to use the two together: the GPS to properly plot Wi-Fi and Bluetooth, and the cellular modem to keep the laptop online. The full GPS setup is its own writeup and is coming later.
