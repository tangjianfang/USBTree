# Episode 1. Reset and chirp, from the table

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Every number follows the spec-check table in the show notes.

This album is USB Advanced, four episodes.

The Intermediate course already covered port reset and suspend.

This episode walks the reset and high-speed handshake windows through section 7.1.7.5.

## You will learn

A hub's downstream reset is 10 to 20 milliseconds. A root port's is at least 50.

A device decides it is being reset after seeing just 2.5 microseconds of SE0.

The device's chirp K is 1 to 7 milliseconds. Each host chirp is 40 to 60 microseconds.

With no K-J alternation seen, the device falls back to full-speed within 1 to 2.5 milliseconds.

These windows are steps in order, not interchangeable "few milliseconds".

## Chapter: How wide is reset, and who is counting

A hub drives its downstream port to SE0. That reset is called TDRST.

The host drives a long reset. The device detects reset from a much shorter SE0.

```mermaid
flowchart TB
Hub["Hub SE0 at least 10 ms"]:::hw
Root["Root port at least 50 ms"]:::host
Dev["Device detects 2.5 us"]:::device
Hub --> Dev
Root --> Dev
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

In response to SetPortFeature, it lasts at least 10 and at most 20 milliseconds.

That is section 7.1.7.5, Table 7-13.

A root port drives it wider, at least 50 milliseconds: TDRSTR. The table gives no upper limit.

A root port may do it in several pieces.

Each piece of SE0 is still at least 10 milliseconds.

The gap between pieces must be under 3 milliseconds. That is TRHRSI.

If a gap grows long enough to look like suspend, the device goes to the wrong state.

The device itself detects reset from upstream SE0, with a minimum of only 2.5 microseconds.

That one is TDETRST.

Do not file the device's 2.5 microseconds and the host's 10 milliseconds as one action.

The host drives it that long so every device on the path sees it, and finishes the handshake.

The device only needs to confirm it is not a burst of short glitches.

## Chapter: Two steps for a high-speed device during reset

A high-speed-capable device starts reset still looking full-speed, with its pull-up on.

It must begin the high-speed handshake inside a window.

Starting from full-speed, that window is TWTRSTFS.

At the earliest 2.5 microseconds, at the latest 3.0 milliseconds.

Too early, and reset has not been recognized yet. Too late, and the host is ready to end reset.

A device already in high-speed first reverts to full-speed, in 3.0 to 3.125 milliseconds.

That one is TWTREV.

After reverting, it samples the bus in a window of 100 to 875 microseconds, called TWTRSTHS.

These are step 3 timings. On an analyzer, pick the window by the device's previous speed.

A full-speed-only device does no chirp. It simply waits out those 10 milliseconds.

## Chapter: Chirp K, then alternating K and J

The chirp K the device sends lasts 1.0 to 7.0 milliseconds.

Those are TUCH and TUCHEND, still step 4 of section 7.1.7.5.

A hub must filter out glitches shorter than 2.5 microseconds before it accepts a chirp.

That filter is TFILT.

It is the same size as the 2.5 microsecond reset detection, but it is not the same step.

The hub must begin alternating K and J within 100 microseconds. That is TWTDCH.

Each chirp is 40 to 60 microseconds wide. That is TDCHBIT.

The unit is microseconds. Call each chirp a millisecond, and they no longer fit inside reset.

The alternation must stop 100 to 500 microseconds before reset ends. That is TDCHSE0.

Once the device sees chirp K, J, K, J, K, J,

within 500 microseconds it drops its full-speed pull-up and enables high-speed termination.

That 500 microseconds is TWTHS. Step 8a of section 7.1.7.5 describes exactly this sequence.

If, at least 1.0 and at most 2.5 milliseconds after its own chirp ends,

it still has not seen that sequence,

the device must revert to full-speed default and wait for reset to end. That window is TWTFS.

So failure is not "chirp again". It is back to full-speed, and enumeration goes on from there.

## Chapter: How to read this stretch in a capture

First measure the total length of SE0. On a hub port, it should be 10 to 20 milliseconds.

Shorter than 10, or longer than 20, fails.

A root port under 50 milliseconds fails too. If it is split, check every piece reaches 10.

Then look inside SE0 for the device's long K. It should be one long millisecond-scale stretch.

The short tens-of-microseconds pieces are the hub's alternation that follows.

A long K with no alternation means the device gives up high-speed within TWTFS.

Port status then ends at full-speed: bits 9 and 10 both 0, as the Intermediate course explained.

If alternation is there but the device misses high-speed termination within 500 microseconds,

the device violates step 8a.

Then the two sides may disagree on speed when reset ends, and enumeration will go wrong.

## Recap

Reset lasts 10 milliseconds or more, 50 at a root port. A device detects it in 2.5 microseconds.

Chirp K is 1 to 7 milliseconds. Each hub chirp is 40 to 60 microseconds.

After six alternating chirps, the device enters high-speed within 500 microseconds.

If it sees none, it reverts to full-speed within 1 to 2.5 milliseconds.

Chirps are in microseconds. The whole handshake fits inside those few milliseconds of reset.

## Next

Next episode goes over suspend and resume again, against sections 7.1.7.6 and 7.1.7.7.

The Intermediate course already separated 3 milliseconds from 10.

Here the 20 millisecond resume and the 5 millisecond remote-wake wait share one timeline.
