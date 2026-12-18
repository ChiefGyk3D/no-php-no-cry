---
title: "Ohio Lawmakers Passed a Data Center Bill. There's Some Good, Some Bad, and Some Pretty Big Loopholes."
date: 2026-12-17T20:00:00-05:00
draft: false
description: "Who pays for Ohio's data center boom? A Central Ohio cybersecurity engineer looks at HB 646, HB 176, electricity, water, tax breaks and the gaps."
slug: "ohio-data-center-regulations-hb-646-hb-176"
image: "featured.webp"
compactThumb: true
imageAlt: "Ohio’s Data Center Bill. Who Pays? The good, the bad, and the loopholes in HB 646 and HB 176. Server racks, a transmission tower and a lightning bolt inside an amber outline of Ohio."
build:
  publishResources: false
categories: ["Advocacy"]
tags: ["ohio", "data-centers", "artificial-intelligence", "policy", "security"]
syndicate: false
affiliate: false
---

Well, holy shit, Ohio lawmakers actually sent a data center bill to the governor.

For those unaware, Ohio lawmakers rolled the data center provisions of HB 646 into HB 176 during the final hours of the legislative session. Both chambers passed HB 176 and sent it to Governor Mike DeWine. As of December 17, that's the bill to follow. The section numbers and details below come from the Senate-passed version of HB 646, with the fiscal analysis for HB 176 linked at the end.

I live in Central Ohio, work in cybersecurity within critical infrastructure, run a fairly extensive homelab, and even operate my own private AI server. So I've been particularly interested in how Ohio was going to handle this.

I've been very vocal about my opposition to the TRACE Act and SAFE AI Act. I even [wrote an open letter to Congress opposing both bills](https://chiefgyk3d.com/posts/open-letter-to-congress-opposing-the-trace-act-and-safe-ai-act/) and physically mailed copies to my representatives.

Apparently some people took that to mean I'm opposed to regulating the AI industry altogether.

Y'all, I can run AI in my basement and still have a problem with subsidizing a multibillion-dollar corporation's electric bill. I've been asking who's paying for the infrastructure, how much water these facilities are consuming, and what we're doing to secure them.

Ohio actually addressed quite a few of those concerns. There are also some pretty substantial loopholes.

## What exactly qualifies as a data center?

For most of the operational requirements, Ohio sets the threshold at **greater than 25 megawatts of peak demand capacity** at a single building or physical location. Section 4941.01 covers facilities primarily or exclusively used for digital information services, including storage, processing, servers, networking and associated cooling. That covers cloud computing and AI, and yes, cryptocurrency mining is explicitly included.

The definition accounts for facilities spread across adjacent or otherwise aggregated properties. Some tax provisions use a broader definition, so smaller commercial facilities should pay attention to those too.

For those of you wondering about your homelabs, private AI servers or the server room you maintain at work, most of us are pretty damn far away from 25 MW.

If FrankenLLM ever gets to that point, I've got significantly larger problems to address.

## The good

### Who pays when somebody orders a substation and changes their mind?

One of my favorite provisions is what happens if a company requests electrical service, transmission infrastructure gets built to accommodate it, and the company decides it no longer needs the service.

Under Section 4941.03, the operator is still on the hook for the applicable transmission costs, subject to federal cost determinations. Ohio also assigns direct generation and distribution service costs and the costs of complying with the electricity requirements to data center operators. Other Ohio electric customers can't be charged those specified costs.

Section 9.93 covers infrastructure used to build or operate a data center, including water, wastewater, streets and highways. There's an exception for contracts signed before the provision takes effect.

Good. If I order equipment for a project and decide halfway through that I no longer want to proceed, I don't get to send my neighbors the invoice.

Why the hell should a multibillion-dollar corporation?

### Separate electricity rates

Electric distribution utilities without an approved data center tariff would have 60 days after the effective date to file one with the Public Utilities Commission of Ohio, or PUCO. Data centers get a separate customer class and lose access to the ordinary standard service offer.

The tariffs can include minimum demand commitments, collateral, contract lengths and early termination fees. PUCO would review existing tariffs for compliance and establish rules and any necessary fees.

If you're going to request enough electricity to power a city, there should be some pretty substantial financial commitments involved.

### Where's the electricity coming from?

Under Section 4941.02, new facilities with aggregate monthly maximum demand over 100 MW generally have to arrange enough electricity to offset their entire grid consumption.

They can build generation, generate their own power, use customer-owned or co-located generation, sign power purchase agreements or use accredited on-site energy storage. Certain regional electricity market arrangements and utility tariffs also qualify when combined with specified other sources. Generation and storage capacity are subject to reliability adjustments.

Before anyone starts celebrating that every AI company now has to build its own power plant, keep reading.

### Fewer tax breaks, with a catch

Ohio previously allowed equipment sales and use tax exemptions of up to 100%. For new qualifying applications, the exemption drops to 50%. Modern projects generally need at least $100 million in qualifying investment over three consecutive years and $1.5 million in annual qualifying payroll once the payroll requirement kicks in.

Here's where the different thresholds matter. A new 75 MW facility on an ordinary site falls below the general 100 MW electricity threshold. If it wants the equipment exemption, the electricity-offset condition generally kicks in above **25 MW**. Preferred sites get an exception.

Ohio also excludes data centers from certain enhanced megaproject incentives and restricts new local property tax exemptions under Section 5709.94.

| Aggregate monthly maximum demand | Most new local property tax exemptions |
| --- | --- |
| Below 25 MW | Generally ineligible |
| 25 MW or more | Generally capped at 50% of the increase in property value |

I'd love for somebody to explain why the smaller operation gets shut out of those local incentives while a hyperscaler can still qualify.

And while we're cutting the equipment exemption in half, we're also taking away the Tax Credit Authority's discretion to turn down an application that meets the statutory requirements. Approval becomes mandatory. The authority has to meet at least quarterly.

### What does the surrounding community get?

There are two different community benefit agreements here, and the dollar figure people are going to remember only applies to one of them.

Under Section 301.31, qualifying owners have to negotiate payments with their host counties. The ordinary agreement sets the amount, basis and duration. There's no universal minimum dollar amount.

- **25%** goes toward community capital projects such as housing, infrastructure and community spaces.
- **75%** can go toward other authorized purposes. The county can't dump it into the general fund or use it for ordinary operating expenses or employee compensation.

A municipality or township can formally request negotiations. If the county doesn't reach an agreement within the specified 182-day window, local officials can negotiate directly.

### The $25,000 per megawatt tax

The enhanced agreement under Section 301.32 applies to qualifying facilities receiving certain new local property tax incentives. The annual tax starts at **$25,000 per MW of peak demand capacity**. Local governments can negotiate a higher rate.

| Peak demand capacity | Minimum annual tax if covered |
| --- | --- |
| 50 MW | $1.25 million |
| 100 MW | $2.5 million |
| 250 MW | $6.25 million |
| 500 MW | $12.5 million |
| 1 GW | $25 million |
| 2 GW | $50 million |
| 5 GW | $125 million |

The tax generally runs from the year after the incentive first applies through the year after it last applies. Owners have to report changes in peak capacity.

That money goes toward property tax relief for eligible owner-occupied homes. Section 319.306 establishes who gets first dibs.

1. Homes in the municipality or township hosting the facility.
2. Other eligible homes in qualifying school districts that overlap the host municipality or township.
3. Remaining eligible homes in the host county.

Each group gets what's available before the next group gets anything. If there isn't enough to cover a group's taxes, relief is proportional to the tax bills. Unused funds carry forward.

Around Columbus, two people living a few minutes apart could have very different outcomes depending on their township, municipality and school district. Being able to see the damn building from your house doesn't tell you where you fall in that line.

### There's a separate statewide $150 credit

Ohio would redirect qualifying state sales tax revenue from data center equipment into a Property Tax Reduction Fund. Starting in 2028, the state checks annually whether there's enough money to give every eligible owner-occupied home a $150 reduction. Qualifying manufactured and mobile homes are included. Local taxing authorities get reimbursed.

**The $150 isn't guaranteed.** The Legislative Service Commission estimates it would take approximately $502 million a year to fund the credit. Its HB 176 fiscal analysis also estimates the state's General Revenue Fund could lose hundreds of millions of dollars annually from that diversion.

I'd love a lower property tax bill. I'd also like to know what happens to the things we were paying for with that money and what renters get out of this when they're dealing with the same electricity costs.

### Water consumption and independent wastewater testing

Covered facilities have to report quarterly on daily consumptive water use, broken down by drinking water, nonpotable water and reclaimed water. They also have to document conservation practices and efficiency improvements. That extends to certain major power facilities exclusively serving data centers.

Owners have to use site measurements when reasonably available. Otherwise, they can use a consumption coefficient to estimate usage. Ohio's Division of Water Resources compiles annual reports for lawmakers and can establish a reporting fee.

Sections 1521.301 through 1521.303 require industry best practices during design, construction and operation. They mention closed-loop cooling, recirculation, recycling, air and hybrid cooling, automated leak detection and reclaimed water.

Section 6111.70 requires the Ohio EPA to independently test covered wastewater discharges quarterly. Operators also have to monitor or test wastewater and submit quarterly reports including the EPA results and any anomalies.

Testing incoming water establishes a baseline so the facility is responsible for contamination it adds. Industrial and cooling wastewater is covered even when mixed with sanitary wastewater. Ordinary bathroom and break room wastewater by itself is excluded.

The EPA has 60 days to establish rules, has to publish annual reports, and charges operators a fee to cover implementation costs.

I have very little interest in allowing corporations to grade their own homework when it comes to our water supply.

### Government NDAs, tax transparency and local jobs

Section 9.662 might be one of my favorite parts of this bill. The language extends beyond data centers.

Public officials and employees can't sign NDAs that cause them to violate public records law or improperly prevent them from discussing their official responsibilities. Agreements that violate the section are void. Exceptions remain for certain matters covered by open meetings law and protected tax information.

If you're negotiating a massive development project that could fundamentally change the community you represent, the company involved shouldn't get to dictate everything you're allowed to tell your constituents.

A few other provisions worth mentioning:

- Local taxing authorities have to identify data center property tax revenue in their budgets.
- The Department of Development has to publish guidance for local governments evaluating exemptions.
- Port authorities can't enter capital leasebacks for data center projects outside their jurisdiction.
- People contracting for construction have to use their best efforts to hire Ohio residents.

I'd love to see the temporary construction jobs and permanent positions listed separately every time somebody announces how many jobs one of these projects will create. The hiring provision sets no minimum percentage of Ohio workers or permanent staffing target.

## The bad and the loopholes

### Apparently 499 MW is fine if you build in the right location

Remember that 100 MW threshold? Ohio defines a preferred location as a former coal mine, certain remediated properties with an Ohio EPA covenant not to sue, or qualifying vacant space. That last category generally requires at least 12 months of vacancy or underuse. A temporary vacancy during a renovation or tenant change generally doesn't count.

| Location | Mandatory electricity-offset threshold for new facilities |
| --- | --- |
| Ordinary site | Over 100 MW |
| Preferred site | Over 500 MW |

I actually support finding productive uses for abandoned industrial infrastructure. But a 499 MW facility running continuously at full capacity could consume about **4.37 billion kilowatt-hours a year** and fall below that general requirement.

Last I checked, electrons don't give a shit whether the building they're entering used to be a coal mine.

### Buying electricity doesn't necessarily create additional electricity

If a company contracts for existing generation capacity, what happens to everyone else competing for that electricity?

How much additional generation is actually being built? Where? When will it come online? What happens during peak demand?

Even if the utility can't directly bill me for transmission infrastructure built for a data center, increased regional demand can still affect wholesale electricity prices and capacity markets. Anyone telling you this guarantees your electric bill will stop increasing is getting ahead of themselves.

### How much of Central Ohio's development is already exempt?

Facilities energized before the effective date generally get grandfathered out of the new electricity-offset and tariff provisions unless they make a material capacity increase. PUCO gets to decide what “material” means. That exemption doesn't cover the entire bill.

Certain existing infrastructure contracts, community payment agreements and tax incentives also receive protections. Amending, renewing or extending an older incentive agreement doesn't necessarily trigger the enhanced tax.

The community agreement provisions exclude facilities solely owned by the state, a political subdivision or a state university. There's also an exception for certain federally owned and leased sites with agreements signed before the effective date. It can extend to adjacent property and future phases of an integrated campus.

Before anybody starts multiplying every proposed megawatt in Central Ohio by $25,000, I'd like to see a list of which projects actually qualify, which agreements are already signed and how much capacity those agreements cover.

### How much water is too much?

Quarterly reporting tells us how much water a facility consumed. What stops that consumption from becoming unsustainable?

The bill doesn't set a universal daily cap, mandatory recycled water percentage, blanket drinking water restriction for cooling, statewide water usage effectiveness target or a requirement that every facility use closed-loop cooling.

There are legitimate engineering tradeoffs here. Reducing water consumption can increase electricity consumption. I'd like to see measurable requirements that account for local water availability, drought conditions and the cumulative impact of several facilities operating in the same area.

### What about the people living next door?

I'd also like to see specific statewide provisions in this package addressing noise, residential setbacks, backup generator emissions, long-term remediation, decommissioning and financial guarantees for abandoned infrastructure. Other laws and local ordinances may cover some of this.

If a company can afford to build one of these facilities, it can afford to plan for what happens when it's done using it.

## Where the hell are the cybersecurity requirements?

Obviously, this is where my professional background starts influencing my opinion quite a bit.

Ohio would create a public registry of individuals and organizations considered threats to Ohio's or America's data center interests. The Department of Development has to consult federal sources covering foreign adversaries, terrorist organizations, state sponsors of terrorism and certain counterterrorism designations.

Being on that registry disqualifies an applicant from the equipment tax exemption. That provision alone doesn't prevent them from operating a facility.

Okay, that's a start. Now who's securing the systems that run the place?

We're talking about facilities with substantial backup generation, utility connections, industrial controls and building management systems. I'd like to see minimum requirements addressing:

- Independent cybersecurity assessments and vulnerability management
- Operational technology security and network segmentation
- Identity and access management, including phishing-resistant MFA
- Third-party access and supply chain risk
- Incident reporting, response planning and coordination with utilities
- Business continuity and disaster recovery

We already have frameworks and standards like the NIST Cybersecurity Framework and ISA/IEC 62443 to help guide that work.

I've worked in aviation and now work in critical infrastructure. People consistently underestimate how interconnected these systems are and how long legacy technologies and protocols stick around. I'd personally like to know who can remotely access the building management system and what the operator does if that access is compromised.

Checking whether somebody qualifies for a tax break doesn't answer either question.

I'm speaking for myself here, as always.

## This is what I've been talking about regarding AI regulation

I use AI extensively. I run private infrastructure, work with open-weight and proprietary models, develop open-source software, and use AI for everything from local processing to automated code reviews.

I also don't want my electricity bill increasing because a trillion-dollar corporation decided it needed another gigawatt of computing capacity. I don't want communities competing with corporations for drinking water, and I don't want taxpayers subsidizing companies perfectly capable of paying for their own infrastructure.

I especially don't want a handful of corporations using legislation to put independent researchers and smaller competitors out of business.

Ohio managed to address several of those concerns while leaving me free to operate my private AI server, research AI security and develop open-source software.

Imagine that. You can actually address problems associated with industrial-scale AI development without going after some random asshole with a couple of graphics cards in his basement.

## My final thoughts

I'd keep the dedicated infrastructure cost protections, independent wastewater testing, restrictions on government NDAs and reductions in corporate tax incentives. I'd revisit the fivefold difference in electricity thresholds and add measurable water and cybersecurity requirements.

What I want to see next is an accounting of the projects already underway here in Central Ohio. Which ones are covered? How much new generation will they bring online? How much water will they consume between them? How much are the communities hosting them actually going to receive?

Those answers will tell us a hell of a lot more about what this legislation accomplished than another press conference.

## Sources and further reading

- [Ohio HB 646, the full 106-page Senate-passed text](https://search-prod.lis.state.oh.us/api/v2/general_assembly_136/legislation/hb646/08_PS/pdf/)
- [Ohio Legislative Service Commission analysis of HB 646 as reported by Senate Energy](https://www.legislature.ohio.gov/download?key=29621)
- [Ohio HB 176 fiscal analysis as passed by the Senate, December 17, 2026](https://www.legislature.ohio.gov/download?key=29669)
- [My open letter to Congress opposing the TRACE Act and SAFE AI Act](https://chiefgyk3d.com/posts/open-letter-to-congress-opposing-the-trace-act-and-safe-ai-act/)

## A little transparency before I go

I'm going to be completely honest with y'all. I made it about 15 pages into the 106-page Senate version of HB 646 before my eyes started hurting. I'd been staring at computer screens all damn day for work, and I simply couldn't bring myself to read another 91 pages of legislative language tonight.

So I had ChatGPT Astra go through the entire document, break down the individual provisions, identify exemptions and help me draft this article. The opinions and criticisms are my own.

I regularly tell y'all to read the source material yourselves, and I'd be a hypocrite if I sat here pretending I personally read every single page when I didn't. I'll be revisiting the legislation myself once my eyes stop hurting.

If you catch anything that was missed or misinterpreted, please let me know so I can correct it.

As always, don't blindly trust politicians, news headlines, AI or some random asshole on the internet with a penguin for a profile picture.

That includes me.
