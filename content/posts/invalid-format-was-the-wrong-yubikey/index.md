---
title: "OpenSSH said \"invalid format\" and the problem was the wrong YubiKey"
date: 2026-12-09T18:25:00-05:00
draft: false
description: "Couldn't sign message: invalid format blocked my hardware-key approvals more than once. The script was fine. OpenSSH was reporting a missing credential as a format error."
slug: "invalid-format-was-the-wrong-yubikey"
image: "featured.jpg"
imageAlt: "A cartoon penguin holding a YubiKey beside a speech bubble that reads: PIN worked. Key blinked. Wrong YubiKey. The headline above says Invalid format?"
build:
  publishResources: false
categories: ["Security"]
tags: ["yubikey", "openssh", "fido2", "ai-agents", "debugging", "safo"]
syndicate: false
affiliate: false
---

`Couldn't sign message: invalid format` is what OpenSSH told me when I had the wrong YubiKey plugged in. It said it several times, it held up other work every time, and I kept reading it as a bug in my own script.

<!--more-->

## What the key is guarding

SAFO is my custom setup for running AI coding agents with some discipline. One rule matters here: an expensive or risky model, a top-tier one for example, may only run if a human approves the exact task. Early on, approval was a typed token. A typed token can be forged by anything running as me, so I moved approval to a hardware security key.

The approval keys are `ed25519-sk` keys created with `verify-required`, so every signature needs the key's PIN and a physical touch. The public keys sit in a root-owned roster file. When the guard blocks a dispatch, it creates a challenge that is valid for 15 minutes and names the model, a digest of the exact brief and an expiry. I run `safo approve <id>`, read the task, type a reason, and `ssh-keygen -Y sign` signs it in the namespace `safo-model-approval-v1`. The next matching dispatch consumes the record.

The code never opens the private key file and never sees the PIN or the key passphrase. It passes the path to `ssh-keygen` and gets out of the way.

## The error

I enrolled a key, and `safo approve` kept ending like this:

```
Enter PIN for ED25519-SK key:
Confirm user presence for key ED25519-SK SHA256:...
Couldn't sign message: invalid format
```

The PIN worked and the key blinked, so everything on the hardware side looked fine and "invalid format" looked like our script handing ssh-keygen something malformed. It had happened several times by then. Our own error text even said it was not a SAFO failure, and that text was unsupported. I had no evidence for it.

## What the lower layer said

I ran `ssh-keygen -vvv` with `FIDO_DEBUG=1`. The output went `ssh_sk_sign: fido_dev_get_assert: FIDO_ERR_NO_CREDENTIALS`, then `sk_sign failed with code -1`, and only after that `Couldn't sign message: invalid format`.

So the token was saying it had no such credential. A FIDO credential works only on the token that made it, and the YubiKey I had plugged in and touched was not the one that created that key file.

The message lies because of how OpenSSH maps errors. In `ssh-sk.c`, `skerr_to_ssherr` turns only a few errors into specific messages, and everything else, "no such credential" included, falls into the default and becomes `SSH_ERR_INVALID_FORMAT`. I read that in current master and in V_10_0_P1. I did not read the exact 10.6p2 tag, which is what I run, so that part is inferred. A wrong PIN does not hit this path. It gives you a wrong-passphrase error.

It also explains why it picked the wrong token. The log shows `sk_probe: selecting sk by touch`. For a verify-required key, OpenSSH does not match the key handle to a device. It takes whichever token is attached and touched. I read that reason from the source, so it is inferred, but the log line is what I saw.

## Proving which key lives on which YubiKey

I have two YubiKeys, and I was not sure I had not enrolled the same one twice. FIDO does not expose a serial number, so comparing fingerprints proves nothing: enrolling twice on one YubiKey also gives you two different fingerprints.

What works on any setup is this. A small diagnostic script signs a harmless test message with a chosen key file, with `-vvv` and `FIDO_DEBUG=1`, and only one token plugged in. I type the passphrase and PIN myself, and the script never reads them. It hands the terminal to `ssh-keygen`. Run it for each key file with each YubiKey. A key file signs on its own token and fails with `FIDO_ERR_NO_CREDENTIALS` on the other.

Key file 1 signed on YubiKey A and failed on B. Key file 2 signed on B and failed on A. Two keys, two YubiKeys, a real backup. I also installed `ykman` (pinned 5.9.2, through pipx, in user space) so the two can be told apart by serial number, and the inspection record for that tool is still owed.

With one matching YubiKey plugged in at a time, the real `safo approve` then ran end to end with each key. I approved a clearly labeled test challenge with each key file and both signed records were written, one per key, with the fingerprints matching the right key file.

Those test challenges match no real dispatch, though. A real gated dispatch has not yet consumed a record signed by the second key, so the roster check on that path has not been exercised. What I can claim is that both keys sign through the real command on their own tokens. I am not going to call it fully proven until a real dispatch does it.

## What is still wrong in the product

The message still says "invalid format", and I own the unsupported text I wrote around it. The fix is in progress (SAFO #975): a wrong-YubiKey failure will name the likely cause and the fix, and `safo approve doctor` will say plainly that it cannot see which physical token holds which key, and how to find out.

The tests did not catch it because the suite uses software keys and a hermetic fake for signing. No test can reproduce a real token returning a generic error. A hardware-in-the-loop test is on the follow-up list.

The rest of the work around this is merged or in review: key management with a lockout guard (#941), doctor and a recovery guide (#942), guided setup (#943), askpass handling so the PIN prompt reaches a real terminal (#952), and a probe the older dispatch guard can call to learn whether the key gate is active. Next is a reviewed root command for the policy floor that forces key mode (#973).

The vibe coding answer to an error like this is to keep editing the script until the message goes away. It never would have, because the script was never the problem. What found it was boring: the debug flag, one token plugged in at a time, and a test that had to pass on one YubiKey and fail on the other before I believed anything about either key. That is the whole argument for discipline over vibes, and I had to relearn it the slow way.

## What I would tell you before you lose time to this

A generic error from a tool you trust is a message about the tool until proven otherwise. Turn on its debug output before you read your own code, and before you read its source.

"Invalid format" can mean "wrong device". When one error covers many causes, go log the layer below it.

Two keys prove nothing until each one is shown to work on exactly one token and fail on the other.

If you carry two PIN-protected hardware keys, keep only one plugged in while you sign. OpenSSH will not match the credential to the device for you.

And never write tooling that asks for or handles the PIN or the passphrase. Hand the terminal to `ssh-keygen`.

One more thing from the same stretch. The guard on my own machine blocked a legitimate command while I was working on this. It is reasonable to want to get around a guard like that, and the rule I hold myself to is that I report it and do not split the command up to slip past it.

## Where the tiers go next

Issue #970 is design only, not built. Three levels of assurance: a typed token is the weakest, a hardware key is good, and a hardware key on firmware 5.8 or later is the best. From Yubico's documentation, which I read on 2026-12-09, 5.8 adds PIN complexity and other changes and is the first firmware with CTAP 2.3. Ed25519 FIDO2 credentials already exist from 5.2, so the signing algorithm does not differ between a 5.7 key and a 5.8 key. I hold both. A policy will be able to demand a tier per model, and each approval will record which tier it used.
