---
title: "OhioHealth’s data breach and the two dates I’m still asking for"
date: 2026-12-28T12:00:00-05:00
draft: false
slug: "ohiohealth-breach-timeline"
description: "OhioHealth went public 149 days after spotting suspicious activity. I asked when it considered the breach discovered and when it notified federal regulators."
categories: ["Security"]
tags: ["ohiohealth", "hipaa", "data-breach", "privacy"]
syndicate: false
affiliate: false
image: "featured.webp"
imageAlt: "A medical chart sticks out of an amber envelope resting on calendar pages beside a stethoscope."
build:
  publishResources: false
---

I asked OhioHealth when they notified federal regulators about a data breach affecting roughly 3 million people. They told me they don't discuss their data security program.

Y'all, I didn't ask for your damn firewall configuration. I asked for a date.

<!--more-->

I live in Ohio. I've spent 16 years in IT and cybersecurity, including aviation and critical infrastructure. If somebody emailed me out of the blue asking how we monitor our network, I'd have a pretty short response for them, too. Hell, that's why I explicitly told OhioHealth up front that I wasn't asking for sensitive technical details.

Here's what got me digging in the first place.

## Where the 149 days came from

In its [December 18 announcement](https://newsroom.ohiohealth.com/ohiohealth-takes-steps-to-protect-individuals-following-data-security-incident/), OhioHealth said someone had accessed systems belonging to OhioHealth and one of its business associates and copied personal information. The people affected included patients, physicians, and advanced practice providers.

Depending on the person, that information could include a name, date of birth, Social Security number, medical record number, provider name, or details about treatment. OhioHealth says patient care continued uninterrupted and that it had no indication anyone had misused the information.

I went back and read [OhioHealth's incident notice](https://www.ohiohealth.com/security-incident-notice) alongside the announcement. Here's the timeline they gave us for 2026.

- **July 20 through July 24.** The unauthorized access took place.
- **July 22.** OhioHealth spotted suspicious activity, brought in an independent cybersecurity forensics firm, and notified law enforcement.
- **November 2.** OhioHealth confirmed that personal information was involved.
- **December 18.** OhioHealth publicly announced the breach and said it was mailing notification letters.

That's 103 days from spotting suspicious activity to confirming personal information was involved, then another 46 days to the public announcement.

**Those 149 days tell us how long it took to go public.** They don't tell us when the first letter went out or when OhioHealth notified the Office for Civil Rights (OCR) at the U.S. Department of Health and Human Services (HHS).

OhioHealth says it took considerable work to figure out whose information was involved and what had been copied. I believe it. Let me give you an example of why I still have questions.

## When did they know what was in the files?

Say I get an alert on a Wednesday that somebody accessed a file server. That alert alone might tell me very little about what they did. Now say that on Friday my team confirms somebody copied a folder full of patient records.

How long is it going to take us to go through every file, figure out how many times the same person shows up, and determine exactly what information each person had exposed? Depending on how that data was stored, we could be at it for quite a while.

But if you ask me on Friday whether somebody copied patient records, I can already answer that question.

That's a hypothetical. I have no idea what OhioHealth's investigators could see on July 22. What I want to understand is **when they had enough information to know a breach had occurred** and how that date relates to November 2.

## What actually starts the HIPAA clock?

Under [45 CFR § 164.404](https://www.law.cornell.edu/cfr/text/45/164.404), discovery happens on the first day the organization knew of the breach or would have known about it had it exercised reasonable diligence.

OCR addressed the timing directly in its [October 2022 cybersecurity newsletter](https://www.hhs.gov/hipaa/for-professionals/security/guidance/cybersecurity-newsletter-october-2022/index.html). It says the reporting period “begins when the incident is first known, not when the investigation of the incident is complete” even if it's initially unclear whether the incident qualifies as a breach.

For a breach of unsecured protected health information affecting 500 or more people, the organization generally has to notify affected individuals **without unreasonable delay and no later than 60 calendar days after discovering the breach**, and notify [HHS through OCR](https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-D/section-164.408) contemporaneously with those individual notices under 45 CFR § 164.408(b) (subject to that same 60-day outer limit). As OCR points out, even waiting until day 60 can be an unreasonable delay.

There's also a provision for [a law enforcement delay under § 164.412](https://www.law.cornell.edu/cfr/text/45/164.412). OhioHealth says it contacted law enforcement. Did an official tell OhioHealth that sending notices would impede a criminal investigation or damage national security? That's a separate question, and I asked it.

Here's why those details matter. If November 2 was the discovery date, December 18 falls within 60 days. If the clock started in July, the math looks very different. And in either case, the date on a press release can't tell me when OCR got the report.

## What OhioHealth sent me

I asked about the discovery date, the timing of the OCR notification, whether law enforcement requested a delay, and what accounted for both stretches of time. Here's their reply, with the greeting removed.

> I received questions you submitted to our compliance email.
>
> Here’s our response:
>
> We do not discuss our data security program. We comply with all applicable laws and regulations related to data security and incident notification.
>
> Hope you have a great week.

## A note on transparency

In my follow-up correspondence with OhioHealth, I indicated that I wanted to provide them another opportunity to respond before proceeding with my public coverage.

I've historically been transparent with my community about what I'm researching, what I'm working on, and the conversations I'm having with organizations. In keeping with that practice, I shared the publicly available timeline, my initial questions, and OhioHealth's original response on social media while awaiting further clarification.

My intention was to hold off on publishing my full analysis and producing dedicated video or livestream coverage until OhioHealth had a reasonable opportunity to respond. I recognize that my original wording could reasonably have been interpreted more broadly, and I should have made that distinction clearer.

I hold organizations accountable for their transparency and communication. I believe I should hold myself to that same standard.

## Why that response concerns me

Personally, I found that response pretty damn dismissive, and it concerns me for everyone who trusts OhioHealth with their data. It reads like the kind of blanket response you'd get if you asked AI to write a vague corporate email. I have no idea whether they used AI. I can't even tell if anyone bothered to look up either date.

One of the first things we teach people in cybersecurity is the CIA triad. **Confidentiality, integrity, and availability.** Think about the chart your doctor pulls up when you walk into an exam room. Who can see it? Can your doctor trust that the medication list is accurate and nobody has tampered with it? Can they pull it up when they need it?

I'm glad OhioHealth says patient care continued uninterrupted. But if somebody copied my chart, they could walk away with my entire medical history without changing a damn thing or taking a single system offline. That's why confidentiality matters even when everything keeps working.

If that's your chart, I think you deserve to know when OhioHealth knew your information was at risk and when they told the people responsible for enforcing HIPAA. Those are basic questions any of us should be able to ask, whether we work in cybersecurity or not.

## I've already followed up

I sent OhioHealth the HHS guidance and asked them to escalate my questions to their privacy or compliance leadership if the person responding couldn't answer them. These are the two dates I'd like them to put on the record.

1. **What date did OhioHealth consider the breach discovered for HIPAA notification purposes?**
2. **What date did OhioHealth first notify HHS OCR about this breach?**

I'm not alleging OhioHealth violated HIPAA. I'd like to give them the opportunity to explain how they arrived at that discovery date. I'll update this post if I hear back.

In the meantime, if you received a letter, [OhioHealth's official notice](https://www.ohiohealth.com/security-incident-notice) explains the credit monitoring and identity protection services they're offering.

## How many free credit monitoring plans do I need?

I've said it before. I think offering free credit monitoring and identity protection after a breach has become a cop-out. At this point, how many of y'all are already getting free credit monitoring from the last company that lost your information? Hell, how many of you have overlapping plans?

If you can use the service, by all means, use it. My issue is how often that offer seems to be the extent of the accountability we get. It feels like someone's more concerned with limiting the company's liability than explaining what happened to the people who have to live with the consequences.

Let's say somebody opens a credit card in my name. A credit alert might help me catch that. **What alert am I going to get if somebody reads through my medical history?**

I'm sick of the status quo. I'm sick of watching companies collect information they have a responsibility to protect, underinvest in the people and infrastructure needed to protect it, and then expect the rest of us to spend our time keeping an eye out for fraud.

I don't know what OhioHealth spends on cybersecurity or whether more funding would've prevented this breach. I do know what happened when I asked them two basic questions about reporting it. Based on that response, it sure feels like OhioHealth is dodging those questions, too.

This is exactly why I argued in [my open letter to Congress](/posts/open-letter-to-congress-opposing-the-trace-act-and-safe-ai-act/#congress-needs-to-establish-and-enforce-meaningful-minimum-cybersecurity-standards) for stricter, enforceable minimum cybersecurity standards based on the risks a business takes on. If you're responsible for millions of people's medical records, you should have to demonstrate that you're fixing known security issues and replacing unsupported systems. We've let executives put that work off for far too damn long.

HIPAA already sets a minimum standard for breach notification. I'm asking OhioHealth to explain how they applied it here. What date did they consider the breach discovered, and when did they notify OCR?

**I can't even get them to give me those two dates.**
