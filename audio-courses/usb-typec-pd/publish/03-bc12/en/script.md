# Episode 3. BC 1.2 and three charger ports

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

Before Type-C, chargers already had a detect.

The name is BC 1.2. This episode is the three ports.

## You will learn

SDP, CDP, and DCP are three different ports.

A dedicated charger shorts D+ to D-.

That short has a resistance cap.

## Chapter: Three ports

SDP is an ordinary data port. It offers little current.

BC 1.2 tells SDP, CDP, and DCP apart on D+ and D-.

```mermaid
flowchart TB
Sdp["SDP data port"]:::host
Cdp["CDP data and charge"]:::state
Dcp["DCP charger, D+ shorted to D-"]:::hw
Det["Primary detect"]:::device
Det --> Sdp
Det --> Cdp
Det --> Dcp
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
```

CDP carries data and can charge harder.

DCP is a dedicated charging port. It does not carry USB data.

A DCP shorts D+ to D-.

The short resistance, RDCP_DAT, is at most 200 ohms.

The section is BC 1.2 section 1.4.7.

## Chapter: Proprietary fast charge stays off

Apple's divider, and QC timings, are not this table.

Those numbers are left out of the recording.

First ask whether the handshake is BC, or the vendor's own.

## Recap

Three ports: data, data plus charge, charge only.

Charge-only shorts D+ to D-.

The resistance cap is 200 ohms.

## Next

Next is USB PD, and how a contract is made.
