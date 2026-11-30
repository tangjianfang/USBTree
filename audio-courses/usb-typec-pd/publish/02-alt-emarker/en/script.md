# Episode 2. Alternate mode and the e-marker

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

CC answered orientation and current.

Display, or higher power, is a separate talk.

## You will learn

Alternate mode carries another protocol.

It starts after PD. It is not there at plug-in.

The lesson requires a marker for the higher current.

## Chapter: A mode is not a second USB device

Alternate mode lets the same plug carry another protocol.

Alternate mode starts after a PD contract. A marked cable is required for the higher current.

```mermaid
flowchart TB
Pd["PD contract"]:::state
Alt["Alternate mode"]:::host
Mark["E-marker"]:::hw
Fall["No marker, lower current"]:::note
Pd --> Alt
Pd --> Mark
Mark -.-> Fall
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

Display is the usual example.

It is not a second USB device appearing on the bus.

The lesson's order is: PD first, then the mode.

Without that step, do not hunt for it in the enumeration log.

## Chapter: Electronic marker

The lesson says a cable above 60 watts, or one that wants 5 amps, needs a marker.

With no marker, the source falls back to 3 amps.

The lesson gives no spec table number for that sentence.

Treat it as a knowledge-tree rule. Do not invent a section.

The marker chip is powered from VCONN.

VCONN is not the same rail as VBUS.

## Recap

Alternate mode comes after PD.

The lesson says a high-power cable needs a marker, or the source falls back to 3 amps.

There is no spec table number. Do not invent one.

## Next

Next leaves Type-C for the older BC 1.2 charger detect.
