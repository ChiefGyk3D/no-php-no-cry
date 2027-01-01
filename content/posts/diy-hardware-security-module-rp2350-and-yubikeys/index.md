---
title: "I Built an RP2350 Hardware Security Module and I'm Still Buying YubiKeys"
date: 2027-01-01T17:45:00-05:00
draft: false
description: "I built and tested pico2hsm on an RP2350. Here's why I want more than one, and why I still carry a YubiKey."
slug: "diy-hardware-security-module-rp2350-and-yubikeys"
image: "featured.webp"
imageAlt: "A cartoon penguin holding a glowing USB-C hardware security key beside a dark-and-amber RP2350 microcontroller board with a glowing padlock-shield chip over circuit traces."
categories: ["Security"]
tags: ["rp2350", "hsm", "yubikey", "fido2", "webauthn", "totp", "ci-cd"]
syndicate: false
affiliate: true
---

I built a hardware security module using an RP2350. And one of the main reasons I want to use it is to avoid having to physically touch a YubiKey.

Which, if you read my last article on YubiKeys, was one of my main selling points for buying them.

<!--more-->

**Disclosure** I've been a Yubico ambassador for years. I've been using YubiKeys since the Mt. Gox Bitcoin days, long before I worked with Yubico. As an Amazon Associate I earn from qualifying purchases. I'm also a Proton and Trezor affiliate and earn commissions on qualifying purchases through those links.

## Who's going to touch the YubiKey?

When I [wrote about AI agents and YubiKeys](/posts/why-yubikeys-are-essential-in-the-age-of-ai/), I wanted to limit what an agent could do on my behalf. If I'm using SSH to log into one of my servers, I'm already sitting there. Requiring me to touch the key is fine.

Now say I release a piece of software and my CI/CD workflow builds it for Linux on both x86_64 and ARM64. I want a signature for each of those files. And if I add another architecture, why do I need to be sitting there waiting for that one to finish building?

I already decided to release the software. I'd like to be able to walk away from the computer.

There's quite a bit of overlap here. I can sign software with a YubiKey using OpenPGP, use it as a PIV smart card, or use it for SSH. That's in addition to FIDO2 passkeys and the OATH-TOTP codes I can generate with a YubiKey 5. And depending on the application and how you configure it, you can sign without touching the YubiKey.

But I also have absolutely no interest in leaving my personal YubiKey plugged into a build server.

A hardware security module (HSM) lets me give a service access to a specific cryptographic operation. With a PKCS#11 module, my signing software can ask the device to sign a digest of a file. I get a signature back and the private key can stay on the device. The person downloading the file can verify that signature with my public key.

For a high-volume signing service you may need to do that unattended thousands of times. You can also use an HSM to protect the root key for a certificate authority. I'd keep that one offline and bring it out to sign an intermediate CA certificate. How often you're using the key and who can use it are two entirely different discussions.

## The $650 problem

[Yubico sells the YubiHSM 2](https://www.yubico.com/products/hardware-security-module/) for about $650. And I'm not knocking Yubico at all here. My problem is I want redundancy, so now I'm looking at $1,300 for two of them to sign software I write on my own time.

If you're an enterprise, don't cheap out on this. Buy an HSM with the physical tamper resistance, throughput and vendor support you need. If you need FIPS validation, check the actual model, firmware and approved configuration. The YubiHSM 2 FIPS is a separate product. That $650 price is for the standard one.

I personally know mcarey42 through my cybersecurity circles and I'll vouch for them. They're the developer behind [pico2hsm](https://github.com/mcarey42/pico2hsm). I recently [built one live on stream](https://www.youtube.com/live/NQvbe0XYbYo) and tinkered with it myself.

It's open source SmartCard-HSM firmware written in Rust for off-the-shelf RP2350 boards like the [Raspberry Pi Pico 2](https://link.amazon/B01Dn9oL9) (Amazon link, I earn a commission on qualifying purchases). I also keep links to hardware on my [products page](/products/).

What I particularly like about this is I don't have to write my own software to talk to the Pico. It shows up over USB as a CCID smart card reader. OpenSC already knows how to talk to a SmartCard-HSM, so I can use `pkcs11-tool` to list the objects on it. And with the OpenPGP applet I can use GnuPG.

The [single device setup guide](https://github.com/mcarey42/pico2hsm/blob/main/docs/SINGLE_DEVICE_SETUP.md) lists P-256, P-384, P-521 and secp256k1 for elliptic curve cryptography. RSA-2048, RSA-3072 and RSA-4096 are optional, as are the PIV and OpenPGP applets. You can build the OpenPGP applet with Ed25519 for signing and X25519 for key agreement. Several of those options are already enabled in the default build.

The RP2350 has a hardware true random number generator that seeds the firmware's ChaCha20 generator. On a properly provisioned board, the firmware seals the keystore with AES-256-GCM using key material derived from the chip's one-time programmable (OTP) fuses. So copying the flash to a second Pico doesn't give me a working spare. Secure boot, once provisioned, restricts which firmware the board will boot.

And that brings me right back to why I wanted two of these in the first place. If I lose the first board, how does somebody who already has my public key verify the next release? I want to test restoring a wrapped signing key onto the spare and verifying a signature with the original public key. Booting a second Pico tells me absolutely nothing about whether I can do that.

I eventually plan on running an RP2350 in production to automatically sign my software and further isolate my CI workflows. The project recommends A4 silicon for production, and an unprovisioned board can use a publicly known storage key in development mode. I wouldn't put a real signing key on that. I've built and tested the device, but I haven't rolled it out to production.

The job building somebody's pull request has absolutely no business talking to my signing device. If I give every build access to sign whatever it wants, I can end up with a perfectly valid signature on software I never approved for release. Nobody had to steal my private key to do that.

## Can I make a $6 YubiKey?

For the part most people asking me that question actually want, yes. With about $6 worth of hardware and [Pico FIDO](https://github.com/polhenarejos/pico-fido), you can make a FIDO2 security key. This is a different firmware project.

Register it on a test account you own, then register another key on the same account. Look at the two registrations and remove one of them. You can still log in with the other one. That's a pretty inexpensive way to learn how a YubiKey works with WebAuthn.

The website gets a public key when you register. When you log in, the browser checks which site is requesting the credential and the authenticator signs a challenge bound to that site. That's why copying the login page to some other domain doesn't get you a working login for the original site.

Would I daily drive an exposed development board on the same keychain as my car keys? No. The YubiKey 5C NFC is IP68 rated for water and dust resistance and is crush resistant. And the Pico FIDO developer specifically warns about physical access to keys on RP2040 boards.

I'd still take it over having no MFA at all. At least 3D print one of the many cases available for it. Just don't confuse protecting the USB connector with protecting the private keys.

## I went from firmware 5.4 to 5.7 by buying more YubiKeys

Yubico intentionally doesn't let you upgrade the firmware on a YubiKey. So when I went from 5.4 to 5.7 I physically replaced hardware. There's no firmware update buried somewhere in Yubico Authenticator that you missed.

On the PIV side I went from a maximum RSA key size of 2048 bits to having RSA-3072 and RSA-4096 available, along with Ed25519 and X25519. I specify PIV because the different applications on the same YubiKey don't all support the same algorithms.

The other change I care about is how much I can put on the thing. On a standard YubiKey 5 Series with firmware 5.7 or newer, I get up to 100 discoverable FIDO2 passkeys and 64 OATH credentials for TOTP and HOTP combined. Those used to be 25 and 32. Adding a TOTP account doesn't cost me a passkey slot.

And now [YubiKey 5.8](https://www.yubico.com/blog/beyond-the-login-top-3-things-developers-need-to-know-about-yubikey-5-8/) is shipping with CTAP 2.3, the protocol your computer uses to talk to the authenticator. The WebAuthn signing extension is a developer preview. An application could have an AI agent prepare a change and require me to sign off on that specific change before it goes through. The application has to implement and enforce that approval. Plugging in a new YubiKey doesn't suddenly put a human in the loop for every AI agent on your computer.

If you're buying a [YubiKey 5C NFC](https://amzn.to/3PSRPp7) (Amazon link, I earn a commission on qualifying purchases), buy at least two. Use one and keep the backup somewhere else. Every key is unique and you can't just clone your YubiKey. Keeping those device-bound FIDO credentials from being copied off the key is part of the security model.

So register both keys individually wherever the service allows it and test each one. An unopened YubiKey in a drawer is a backup for exactly zero of your accounts.

## You may already own a security key

If you already have a [Trezor hardware wallet](https://affil.trezor.io/aff_c?offer_id=133&aff_id=32739) (I earn a commission on qualifying purchases), take a look at [Trezor's compatibility list](https://trezor.io/guides/bonus-tools/using-your-trezor-as-a-security-key-fido-2-and-u2f). With universal firmware, the Model T, Safe 3, Safe 5 and Safe 7 support both FIDO2 and U2F. The Model One supports U2F only. The Safe 7 requires USB for this.

You may already have phishing-resistant authentication sitting in a drawer. And if the whole reason you have that wallet tucked away is to keep it offline, I'd leave it there.

## Why I back up the seed and not the six digits

Say I add a TOTP account to Yubico Authenticator on my phone, then open Yubico Authenticator on my Linux desktop with the same YubiKey plugged in. How did that account get from my phone to my desktop?

I moved the YubiKey.

The OATH application on the key stores the seed. Yubico Authenticator supplies the time and displays the code the key calculates. I can password-protect access to the OATH application and require a touch to generate a code for an individual account over USB.

But if I type those six digits into a phishing site, somebody can still use them before they expire. And if somebody gets the original seed, they can keep generating new codes until I replace that seed. They don't need to touch my YubiKey.

That's also why I can add the same TOTP account to two YubiKeys during enrollment. The QR code contains a shared secret the service already knows. I can save the setup key at that point, but I can't go back later and export it from the YubiKey.

One option is a password manager like [Proton Pass](https://go.getproton.me/aff_c?offer_id=38&aff_id=8335) (I earn a commission on qualifying purchases). I've got Proton and Trezor on my [products page](/products/) as well. Just be aware that if you put the password and the TOTP seed in the same vault, somebody with access to that unlocked vault can get both.

I like KeePassXC for keeping a separate database of seeds strictly offline. And yes, I go as far as triple encrypting a small VeraCrypt container to put an already encrypted KeePassXC database in. For a database of text entries, 1 to 3 MB can be plenty. Leave enough room to save an updated copy.

VeraCrypt's AES-Twofish-Serpent cascade, for example, runs the data through three different ciphers with separate keys. Use different passphrases for the container and the database. All of that encryption does absolutely nothing for me if I leave the database unlocked on a compromised computer.

I follow the 3-2-1 rule for the encrypted container. Three copies including the original, on two different types of media, with one copy offsite. And when you change a seed, update the backups.

If you reset MFA on an account this morning, last night's backup will still happily generate six digits for you. Good luck logging in with them.
