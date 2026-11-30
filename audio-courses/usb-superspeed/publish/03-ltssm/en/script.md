# Episode 3. LTSSM from Polling to U0

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

Once packets can be acknowledged, the link still has states.

This episode goes from the handshake to U0, then three sleeps.

## You will learn

The first handshake is a low-frequency pulse. It does not need the high-speed clock.

U0 is the state that carries data.

U1, U2, and U3 are deeper sleep.

## Chapter: Handshake first

Polling.LFPS is a burst of low-frequency pulses.

Low-frequency pulses handshake first. U0 is the link. U1 to U3 are the sleep states.

```mermaid
flowchart TB
Lfps["Polling.LFPS"]:::hw
U0["U0"]:::state
U1["U1"]:::note
U2["U2"]:::note
U3["U3 suspend"]:::device
Lfps --> U0
U0 --> U1
U0 --> U2
U0 --> U3
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

The two sides do not need the high-speed clock locked yet.

The burst width, tBurst, is 0.6 to 1.4 microseconds.

The repeat, tRepeat, is 6 to 14 microseconds.

The source is Table 6-30.

After the handshake comes training, then U0.

## Chapter: Four U states

U0 is the link at work.

U1 is a light sleep, and it wakes quickly.

U2 sleeps deeper.

U3 is suspend, the link-level match for device suspend.

Leaving these states still uses LFPS.

Two older timer names do not appear in the spec text the appendix searched.

Those two timeouts are left out of the recording.

## Recap

LFPS first, then U0.

The pulse is 0.6 to 1.4 microseconds. The repeat is 6 to 14.

U3 is the suspend.

## Next

The SuperSpeed album ends here.

USB4 tunnels are not in these three episodes.
