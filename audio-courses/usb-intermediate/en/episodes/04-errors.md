---
id: 04-errors
module: core-hub-power
title: Episode 4. Errors, Babble, and retry
cover: Errors
sources:
  - 10-树干-USB核心/11-错误处理与可靠性.md
  - 90-附录/03-时序参数全表.md
---
# Episode 4. Errors, Babble, and retry

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- This episode is a bad packet, a halted endpoint, and a device that will not stop.
- The bit-time timeout is the next album. The easy-to-mix number is not spoken here.

### You will learn

- A bad CRC gets no handshake.
- A wrong toggle drops the payload, and still answers.
- STALL waits for the host. It is not try again.
- Babble makes the hub disable that port.

### Chapter: A bad packet

- Control, bulk, and interrupt retry.
- A bad CRC or a bit-stuff error is dropped in silence. No handshake.
- The sender times out, and sends the same data and the same toggle again.
- Stuffing runs from the last 1 of SYNC through the PID and the CRC.
- The end of packet is not stuffed. Sections 7.1.9 and 8.3.5.
- A toggle that is not the expected one is usually a replay of data already kept.
- Drop the payload, and still ACK, so the sender moves on.
- Isochronous has no such loop. It does not handshake, and it does not retry.

### Chapter: When the toggle returns to DATA0

- CLEAR_FEATURE of endpoint halt returns both sides to DATA0.
- SET_CONFIGURATION and SET_INTERFACE also return the toggle to DATA0.
- A control setup uses DATA0. The data stage starts on DATA1.
- If one side forgets to reset the toggle, the first payload is dropped.

### Chapter: STALL is not NAK

```diagram
caption: NAK 是忙，过会儿再试。STALL 是请求被拒绝
caption_en: NAK means busy, try again. STALL means the request is refused.
mermaid: |
  flowchart TB
  Nak["NAK"]:::state
  Stall["STALL"]:::error
  Retry["Retry later"]:::host
  Stop["Do not repeat unchanged"]:::note
  Nak --> Retry
  Stall --> Stop
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
```

- NAK means not now. Please come again.
- STALL means this endpoint has stopped, and the host must act.
- A function stall stays on the endpoint, for example a bad storage medium.
- The host clears endpoint halt, and the toggle returns to DATA0.
- A protocol stall refuses a request the device does not know.
- The next SETUP clears it.
- Setup itself is still ACKed. The refusal is in the data stage or the status stage.
- The class driver can remember the error. It does not have to unplug the device.

### Chapter: Babble and PING

- Babble is activity on the bus after the packet should have ended.
- The hub disables that port, so one bad device does not take the tree.
- That is the repeater's job.
- A high-speed bulk OUT that keeps getting NAK can fill a microframe.
- NYET tells the host: I kept this packet. Ask before the next one.
- The host then sends PING. PING answers ACK or NAK, not NYET.
- The sections are 5.8.4 and 8.5.1. Do not merge the two handshakes.
- One page wrote the high-speed timeout next to full speed. That sentence is not spoken.

### Recap

- A bad packet gets no handshake. A stale toggle is ACKed, and the data is not delivered again.
- Clear a function stall, and the toggle returns to DATA0.
- Babble disables the port. PING answers ACK or NAK.

### Next

- The next album matches reset, chirp, suspend, and timeouts to the tables.
- The last episode there is the five test-mode selectors.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Bit stuffing from the last 1 of SYNC through CRC | USB 2.0 section 7.1.9 and 8.3.5 | EOP is not stuffed | 已核对 |
| A bad CRC is dropped with no handshake | Knowledge-tree error chapter | The sender retries the same toggle | 知识树 |
| CLEAR_FEATURE halt returns the toggle to DATA0 | Knowledge-tree error chapter | SET_CONFIGURATION and SET_INTERFACE do too | 知识树 |
| PING answers ACK or NAK, not NYET | USB 2.0 section 5.8.4 and 8.5.1 | NYET is the OUT-data handshake | 已核对 |
| Babble disables the downstream port | Knowledge-tree error chapter | The repeater, not the class driver | 知识树 |

## Show notes

- [Errors](../../../../10-树干-USB核心/11-错误处理与可靠性.md)
- [Timing appendix](../../../../90-附录/03-时序参数全表.md)
