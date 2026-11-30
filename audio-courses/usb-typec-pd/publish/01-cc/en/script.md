# Episode 1. Type-C CC and orientation

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

This album is Type-C and USB PD, five episodes.

This one is only CC: orientation and debounce.

## You will learn

The plug is reversible because there are two CC pins.

The source presents Rp. The sink presents Rd.

Attach waits through a debounce window.

## Chapter: Which pin connected

Type-C has two CC pins.

CC shows plug orientation and the current advertisement.

```mermaid
flowchart TB
Rp["Rp on the source"]:::host
Rd["Rd on the sink"]:::device
Cc["One CC connects"]:::hw
Deb(["Debounce, then attached"]):::decision
Rp --> Cc
Rd --> Cc
Cc --> Deb
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
```

The cable connects only one of them.

That pin tells the host the orientation.

The source uses Rp to advertise a current level.

The sink uses Rd to say it wants power.

The level names are default, 1.5 amp, and 3 amp.

The ohm table is in the lesson. This episode does not recite it.

## Chapter: Debounce

The voltage bounces just after connect.

Wait for tCCDebounce.

The table is 100 to 200 milliseconds.

The source is Type-C Table 4-34.

Do not call it attached before that window.

## Recap

Orientation is which CC pin connected.

Rp is on the source. Rd is on the sink.

Debounce is 100 to 200 milliseconds.

## Next

Next is alternate mode, and the electronic marker in the cable.
