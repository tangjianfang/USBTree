# Episode 4. How a PD contract is made

## Opening

This voice is Azure Ava, a synthesized voice, not a human host.

Numbers follow the spec-check table in the show notes.

BC 1.2 only names the kind of port.

PD negotiates voltage and current. This episode is the order.

## You will learn

Capabilities first, then a request.

Accept is not the new voltage yet.

The PPS keep-alive is not the message-response timer.

## Chapter: Four steps

The source offers the levels it can give.

The source offers capabilities. The sink requests one. That is the contract.

```mermaid
flowchart TB
Src["Source_Capabilities"]:::host
Req["Request"]:::device
Acc["Accept"]:::state
Ps["PS_RDY"]:::hw
Src --> Req --> Acc --> Ps
classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
```

The sink picks one and sends a request.

The source accepts, or it rejects.

When the supply is actually ready, it sends PS_RDY.

Before PS_RDY, do not treat the new voltage as present.

For SPR, the lesson gives a transition maximum of 550 milliseconds.

EPR is longer. The maximum is 1020 milliseconds.

A diagram that only says 550 is SPR, not every contract.

## Chapter: Do not grab the wrong timer

There is a timer called tSenderResponse.

It is a message reply, on the order of milliseconds.

It is not the PPS keep-alive window.

The keep-alive is the next episode.

## Recap

Capabilities, request, accept, then PS_RDY.

550 milliseconds is the SPR cap.

The reply timer is not the life of PPS.

## Next

Next episode separates the two PPS timers.
