---
title: "People Kept Announcing Their Departures, So I Built Them an Airport"
date: 2026-12-28T18:00:00-05:00
draft: false
image: "departures-board-tech.webp"
imageAlt: "Page 4 of the This Is Not an Airport split-flap departures board showing six tech flights including DNS 053 to LOCALHOST with status UNRESOLVED and PR 042 to PRODUCTION ON A FRIDAY."
compactThumb: true
build:
  publishResources: false
description: "I spent a day building an over-engineered static airport terminal for people who announce their unfollow, complete with PA audio and zero tracking."
slug: "this-is-not-an-airport"
categories: ["Open Source", "Security"]
tags: ["open-source", "security", "cloudflare", "web", "privacy", "javascript"]
syndicate: false
affiliate: false
---

Every creator eventually gets the same comment: "I have been following you for years, but after that last post, I am unfollowing." The usual reply is that this is not an airport and nobody needs a departure announcement. So on December 26, I built them an actual international terminal at [thisisnotanairport.com](https://thisisnotanairport.com).

<!--more-->

The whole core site came together in a single five-phase sprint (`66ea351` through `fd7f5d1`, licensed under Apache-2.0). Then I followed it up with a December 27 polish pass covering issues `#35` through `#46` (PRs `#39` through `#47`). And because I apparently cannot build a joke without treating it like production infrastructure, it somehow ended up with 22,480 lines of tests, a custom QR encoder, 50 PA announcements, and a strict Content Security Policy.

## The split-flap board and reply routes

The centerpiece is an animated split-flap departures board with 258 individual tile cells arranged in 6 rows of 43. It rotates through 48 departures across 8 pages every 14 seconds. Leave it open and you will watch gates flip through social exits like `UNF 001` to `YOUR BIG EXIT` (`NO APPLAUSE`) and `SRC 001` to `TRUST ME BRO`. Corporate life gets its own rows too: `PTO 000` to `VACATION` (`DENIED`), `PAY 002` to `YOUR RAISE` (`DIVERTED`), and `RTO 005` to `ZOOM AT WORK`.

Page 4 is the tech and IT board shown at the top of this post. That page tracks `DNS 053` to `LOCALHOST` (`UNRESOLVED`), `PR 042` to `PRODUCTION` (`ON A FRIDAY`), and `AI 999` to `MY SOURCES` (`MADE UP`). Right below them sit `RAM 064` to `CHROME TAB TWO` (`OUT OF RAM`) and `CAB 500` to `ROLLBACK` (`APPROVED`).

There is also an ADHD page featuring `ADHD 001` to `THE KITCHEN` (`WHY AM I`), `ADHD 002` to `BACK UPSTAIRS` (`OH RIGHT`), and `ADHD 003` back to `THE KITCHEN` (`FORGOT AGAIN`). And if you flip over to the 12-row Arrivals tab, the header greets you with "Welcome back. We knew you couldn't stay away." It tracks `ALT 002` arriving from `BURNER ACCOUNT`, `LURK 001` from `YOUR BLOCK LIST`, and `COPE 404` from `PURE COPIUM` (`STILL MAD`).

Most people are going to drop this site into a reply thread, not browse it from a bookmark. So I added dedicated static reply routes with pre-rendered 1200x630 EXIF-stripped Open Graph cards. That way the link preview lands the joke before anyone even clicks.

- [`/unfollow`](https://thisisnotanairport.com/unfollow) handles the classic exit speech.
- [`/touchgrass`](https://thisisnotanairport.com/touchgrass) is for anyone who needs fresh air.
- [`/skillissue`](https://thisisnotanairport.com/skillissue) and [`/archbtw`](https://thisisnotanairport.com/archbtw) cover most tech arguments.
- [`/cope`](https://thisisnotanairport.com/cope), [`/actually`](https://thisisnotanairport.com/actually), and [`/ai`](https://thisisnotanairport.com/ai) take care of the rest of the timeline.

## A concourse PA system with zero runtime APIs

An airport feels too quiet without overhead announcements. So I built a PA system with 50 deadpan voice clips: 44 standard announcements and 6 rare clips that roll at a 5% chance, with the ultra-rare ones landing near 0.28%. Instead of calling a cloud speech API at runtime, I generated every single clip offline using Kokoro-82M.

From there, every clip ran through an `ffmpeg` bandpass and room-reverb chain with EBU R128 loudness normalization. That gives the audio the tinny overhead concourse feel instead of a clean studio recording. A pure-Python synthesizer prepends a 4-note airport chime (`G4-B4-D5-G5`) to each track.

On the page itself, every announcement updates an `aria-live` transcript so muted visitors still see the lines. There is also a mute toggle and a Gate Entry overlay so browsers do not immediately fight autoplay.

## Boarding Pass Studio and Emotional Baggage

Click any flight on the board and it opens the Boarding Pass Studio. Check-in gives you 10 departure reasons and a handle field. Everything you type stays strictly in browser memory and never touches a server.

Next up is the Emotional Baggage Scale. The carry-on allowance is 23 kg, and the checkboxes escalate fast: `Unsolicited opinions` (28 kg), `Fragile ego` (45 kg), `Main character syndrome` (72 kg), `LinkedIn thought leadership` (120 kg), and `Political identity` (180 kg). Anything past 23 kg trips the structural-limits notice. Cross 100 kg, like checking `Fragile ego` plus `Main character syndrome` at 117 kg, and ground crew requests a forklift. But check-in stays open and the overweight fee is `$0.00`.

![Emotional Baggage Scale set to 117 kg against a 23 kg allowance with Fragile ego and Main character syndrome checked, showing an approved forklift notice and zero dollar overweight fee.](emotional-baggage.webp)

After baggage, the Cabin Seat Map lets you pick a preferred window or aisle seat. But it immediately rejects your choice and assigns `42E`, the last middle seat beside the aft lavatory with recline disabled. From there, you can export Story, Feed, or Landscape PNG passes locally with Canvas2D, or print a clean one-page pass via `@media print`.

And the QR code on that boarding pass comes from a custom zero-dependency ISO/IEC 18004 encoder in `public/qr.js`. By design, it encodes ONLY the canonical flight URL and never your typed check-in fields. Nobody gets tricked into scanning a code carrying someone else's custom text.

## Concourse attractions, parody sponsors, and Easter eggs

Once the flight flow worked, I filled in the rest of the terminal. Lost & Found holds `Common sense`, `Reading comprehension`, `The last brain cell`, and `Context`. The Customer Complaint Desk takes whatever rant you want to type and feeds it straight into an animated paper shredder (`SHRED-MASTER 404`, estimated wait "The heat death of the universe", 0 bytes sent, discarded locally).

Down the concourse sits a wall of 15 custom SVG parody sponsors rendered locally with zero ad networks. That lineup includes `OnlyVLANs`, `NordVenting`, `BetterHelpDesk`, `LinkedOut`, `CrowdStrife`, `Dunning-Kruger University`, `Emotional Support VPN`, `GrassPass`, and `Rackonomics`.

![Terminal Concourse Sponsors wall showing three locally rendered parody ads: OnlyVLANs, NordVenting, and BetterHelpDesk.](parody-sponsors.webp)

There are a few hidden touches if you poke around. The Konami code works, and tapping the terminal clock five times flips it into Unix epoch time. You can also dig into a read-only Airline Maintenance Shell and Seasonal Flight Packs (`new-year-dev-null`, `leap-day-limbo`, and `april-fools-diversions`). Even [`/maintenance.html`](https://thisisnotanairport.com/maintenance.html) gets its own status line: "The infrastructure is fine. The users are experiencing difficulties."

## Over-engineering a joke like production

Under the hood, a one-day satire site has no business being built this strictly. The whole site is plain static HTML, CSS, and vanilla JavaScript. No frameworks, no bundler, and nothing calling out to a third-party domain. You can clone the repository, open it offline over `file://`, and everything still works.

I even wrote an Architecture Decision Record (ADR #28, `docs/reach-around-decision.md`) explicitly rejecting opt-in telemetry. That keeps cookies, analytics, and consent banners completely out of the codebase. HTTP headers enforce a strict 4-directive Content Security Policy (`default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'`). Motion accessibility also got real attention, with `prefers-reduced-motion` wired across 17 CSS files and 7 JS files.

The release pipeline follows the same baseline.

- `.github/workflows/ci.yml` runs my reusable GYST workflows (`python-ci.yml` and `security.yml`) with `egress-policy: block`.
- The Cloudflare Pages Direct Upload deploy workflow gates on `CI green`, enforces `egress-policy: block` on the deploy job, fetches Cloudflare credentials through GYST's Doppler OIDC action, and stores zero GitHub repository secrets.
- CI unit tests and Playwright browser smoke tests run from hash-locked Python requirements (`.github/requirements/test.txt` and `smoke.txt`) with a 7-day PyPI cooldown.
- `scripts/check-site-artifact.sh` fails closed on the build output before upload.
- `scripts/smoke-site.sh` verifies exact SHA-256 byte equality of the live served files after deploy.
- The test suite sits at 22,480 lines across 29 files.

## Bugs you only hit when you treat a joke like production

Shipping a satire site through real verification gates turned up a few bugs I did not expect.

EasyList ad blockers quietly hid the fake parody sponsors because they originally lived under `/ads`. I moved them to `/posters` and `#sponsors` (commit `e884e5e`, issue `#38`). Fixing an ad-blocker bug on a site with zero ad networks is a very specific kind of irony.

Cloudflare Pages SPA fallback also started returning `200 OK` on missing paths like `/README.md`. That happened because there was no real root `404.html` separate from the joke route. Shipping a dedicated root `public/404.html` (`4049678`) fixed the HTTP status codes cleanly.

Real browsers caught audio and layout edge cases right away too. Autoplay blocks, Safari audio element reuse behind the Gate Entry overlay, Firefox header wrapping, and mobile scroll jumps all took targeted fixes (`592b4e7`, `939a12d`, `707261d`, `4eea327`).

Next time someone announces their unfollow in your mentions, hand them a gate at [thisisnotanairport.com](https://thisisnotanairport.com). And if you want to inspect the QR encoder, the PA audio pipeline, or the test suite behind a fake airport, the Apache-2.0 source is on [GitHub](https://github.com/ChiefGyk3D/thisisnotanairport.com).
