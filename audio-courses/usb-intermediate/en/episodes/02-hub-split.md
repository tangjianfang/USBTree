---
id: 02-hub-split
module: core-hub-power
title: Episode 2. Hubs and split transactions
cover: Splits
sources:
  - 10-树干-USB核心/09-集线器与连接管理.md
---
# Episode 2. Hubs and split transactions

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB Intermediate. This is episode two.
- Last time, a port could already see a low-speed or full-speed device.
- This time: how a high-speed hub finishes slow transactions on their behalf.
- SuperSpeed has no such splitting. Do not treat the two hub generations as one.

### You will learn

- If a full- or low-speed transaction held the high-speed bus directly, microframes would choke.
- The host sends a start-split first, and a complete-split later.
- The slow transaction in between happens at the hub's transaction translator.
- If a complete-split arrives too early, the high-speed side may answer NYET.
- Single-TT versus multi-TT is told by bDeviceProtocol: 1 or 2.

### Chapter: Why split it in two

- A high-speed microframe is 125 microseconds.
- One full-speed transaction, counted in full-speed bit times, takes far longer.
- If the host waited on the high-speed wires for it, every other high-speed device would wait.
- The transaction translator takes the job over.
- Only high-speed hubs have one. Full-speed hubs do not.
- Between host and translator, the packets are still high-speed.
- Only between translator and downstream device is it full- or low-speed.
- So an analyzer between host and hub sees split tokens.
- Between the hub and a flash drive, it sees an ordinary full-speed transaction.
- When the two views do not match, it is often because you only probed one side.

### Chapter: Start-split and complete-split

```diagram
caption: 主机把慢事务拆成开始和完成两段高速事务
caption_en: The host splits a slow transaction into a start-split and a complete-split.
mermaid: |
  flowchart TB
  Ss["SSPLIT plus token"]:::host
  Tt["TT runs FS or LS"]:::hw
  Cs["CSPLIT"]:::host
  Rs["Result or NYET"]:::state
  Ss --> Tt --> Cs --> Rs
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- The split token is in USB 2.0, section 8.4.2.
- A start-split is called SSPLIT. A complete-split is CSPLIT.
  朗读：A start-split is called S SPLIT. A complete-split is C SPLIT.
- Take a bulk or control IN as the example.
- The host sends a start-split, then the IN token.
- The translator records the request and asks the device during its own full-speed frame.
- The data packet the device returns waits inside the translator.
- Later, the host sends a complete-split, then the same IN token.
- Only then does the translator hand the data and handshake back to the high-speed bus.
- For OUT, the data packet rides along with the start-split.
- The complete-split brings back the downstream handshake.
- The host never sits idle on the high-speed wires through the slow device's bit times.
- The scheduler must place the complete-split after the translator has had time to finish.

### Chapter: NYET and ERR

- If a complete-split comes too early, the translator has no result yet.
- The high-speed side may answer NYET. The spec's split state diagram labels this "CS Earlier".
  朗读：The high-speed side may answer NYET. The spec's split state diagram labels this C S earlier.
- The host should send the complete-split again later, not treat it as failure.
- High-speed bulk OUT also has a NYET, but there it answers an OUT data packet.
- It means: this packet is taken, but there is no room for the next. The host then asks with PING.
- PING's own answer is still ACK or NAK, never NYET.
- Do not file those two NYETs as the same action.
- If the downstream transaction fails, the high-speed handler can return an ERR handshake.
- A chapter 11 figure note: on a full-speed transaction error, the high-speed side returns ERR.
- ERR is a token identifier, listed in the table in section 8.3.1.
- It is not STALL. STALL is the endpoint itself refusing the request.
- When you see ERR, first check the downstream segment for CRC errors or timeouts.
- Do not start by clearing an endpoint halt.

### Chapter: One translator, or one per port

- Every high-speed hub must support a single translator.
- Section 11.23.1: with a single translator, bDeviceProtocol is 1.
- The interface protocol is 0.
- With multiple translators, the device protocol is 2.
- It has two interface settings. The first has interface protocol 1, and still works as single-TT.
- The second has interface protocol 2, and only that one works as multi-TT.
- The organization must not be changed while full- or low-speed transactions are in progress.
- On a single-TT hub, full-speed devices on several ports share one full-speed frame.
- If a camera on one port fills the translator, a flash drive on another port slows down too.
- Multi-TT gives each port its own time domain. It does not raise the line speed to high-speed.
- The device is still full-speed. It just no longer fights its neighbors for one translator.
- In a capture, check the protocol code in the device descriptor before blaming this.

### Chapter: How this ties to enumeration

- When a slow device sits on a high-speed hub, port status bit 9 or bit 10 tells its speed.
- Reset and chirp decide which speed it finally settles on.
- If chirp does not succeed, the device stays at full-speed, and every later transaction is split.
- The host controller's schedule then mixes high-speed transactions with split transactions.
- Periodic transfers, interrupt and isochronous, reserve time when a configuration is chosen.
- If the translator's frame cannot fit them, the host rejects the configuration outright.
- Bulk has no reservation. It queues behind periodic traffic, at full-speed rates at best.
- Plug the device straight into a root port and try again.
- If it is slow only through this hub, the translator is worth checking.

### Recap

- Split transactions keep slow devices from tying up the high-speed bus.
- The start-split hands the work to the translator. The complete-split fetches the result.
- A complete-split that is too early can get NYET. A downstream error can get ERR.
- Protocol 1 is single-TT. Protocol 2 is multi-TT.
- On a single-TT hub, one full-speed device can slow down the other slow devices on that hub.

### Next

- Next episode leaves forwarding behind and covers suspend.
- After more than 3.0 milliseconds of bus idle, a device must begin entering suspend.
- Remote wakeup cannot be sent in the first 5 milliseconds after suspend.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| The split token is in section 8.4.2, with start-split and complete-split | USB 2.0 section 8.4.2 | Packets between host and TT are still high-speed | 已核对 |
| A complete-split that arrives too early is answered with NYET | USB 2.0 appendix, CS Earlier NYET diagram | Not the same usage as PING's ACK or NAK | 已核对 |
| On a full-speed transaction error, the high-speed handler returns ERR | USB 2.0 chapter 11 figure note; ERR PID in Table 8-1, section 8.3.1 | ERR is not STALL | 已核对 |
| Single TT: bDeviceProtocol = 1, interface protocol 0 | USB 2.0 section 11.23.1 | Every high-speed hub must support single TT | 已核对 |
| Multi TT: bDeviceProtocol = 2; interface protocol 1 is single TT, protocol 2 is multi TT | Same | Not changed while full- or low-speed transactions are active | 已核对 |
| Full- and low-speed hubs have bDeviceProtocol 0 | Same | No TT | 已核对 |
| Saying PING is answered with NYET | Locked in the beginner course: PING is answered ACK or NAK | Not spoken | 待核实 |

## Show notes

- [Hubs and connection management](../../../../10-树干-USB核心/09-集线器与连接管理.md)

The hub address, port number, and endpoint type fields of the split token are in the figure in section 8.4.2. The script does not read them bit by bit.
