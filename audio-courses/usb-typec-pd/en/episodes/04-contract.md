---
id: 04-contract
module: pwr-pd
title: Episode 4. How a PD contract is made
cover: Contract
sources:
  - 30-枝干-接口与供电/04-USBPD协议.md
  - 30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md
shownotes_only:
  - tech-doc/03-usb-pd-messages-timers.md
---
# Episode 4. How a PD contract is made

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- BC 1.2 only names the kind of port.
- PD negotiates voltage and current. This episode is the order.

### You will learn

- Capabilities first, then a request.
- Accept is not the new voltage yet.
- The PPS keep-alive is not the message-response timer.

### Chapter: Four steps

```diagram
caption: 供电方先给能力，用电方回请求，两边才算订约
caption_en: The source offers capabilities. The sink requests one. That is the contract.
mermaid: |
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

- The source offers the levels it can give.
- The sink picks one and sends a request.
- The source accepts, or it rejects.
- When the supply is actually ready, it sends PS_RDY.
- Before PS_RDY, do not treat the new voltage as present.
- For SPR, the lesson gives a transition maximum of 550 milliseconds.
- EPR is longer. The maximum is 1020 milliseconds.
- A diagram that only says 550 is SPR, not every contract.

### Chapter: Do not grab the wrong timer

- There is a timer called tSenderResponse.
- It is a message reply, on the order of milliseconds.
- It is not the PPS keep-alive window.
- The keep-alive is the next episode.

### Recap

- Capabilities, request, accept, then PS_RDY.
- 550 milliseconds is the SPR cap.
- The reply timer is not the life of PPS.

### Next

- Next episode separates the two PPS timers.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Order: capabilities, request, accept, PS_RDY | Knowledge-tree USB PD | The new voltage is not up before PS_RDY | 知识树 |
| SPR tPSTransition maximum 550 ms | PD timing in the state-machine lesson | 450, 500, 550. A lone 550 is SPR only | 已核对 |
| EPR tPSTransition maximum 1020 ms | Same lesson | 830, 925, 1020 | 已核对 |
| tSenderResponse is not the PPS keep-alive | PD R3.3 compared with the lesson | A millisecond reply. Not used as the PPS window | 已核对 |
| tErrorRecovery pass-through values are not spoken | The lesson marked a table mis-alignment | Left out of the recording | 待核实 |

## Show notes

- [USB PD](../../../../30-枝干-接口与供电/04-USBPD协议.md)
- [State machine and messages](../../../../30-枝干-接口与供电/07-USBPD深入-状态机与消息全表.md)
- [PD timers note](../../../../tech-doc/03-usb-pd-messages-timers.md)
