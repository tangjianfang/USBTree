---
title: "Mesh Networking Overview"
layer: 枝干/无线关联
section: BLE-低功耗蓝牙
doc-path: 50-枝干-无线关联/BLE-低功耗蓝牙/10-Mesh网络概述.md
---
# Mesh Networking Overview

> 🌳 Knowledge-tree location: trunk → branch [wireless] → sub-branch [BLE] → leaf
> ⬆️ Parent: [00 BLE overview](00-BLE概述.md)
> Cached-specification index: [../../80-参考资料/README.md](../../80-参考资料/README.md)

---

Bluetooth Mesh (Mesh Profile Specification 1.0 adopted in 2017, 1.1 revised in 2023) is a **many-to-many network independent of the GATT connection model**: nodes do not need to establish a connection. "Managed flooding" spreads messages across the whole network. It is a world parallel to the "point-to-point connection" of the earlier pages — the only intersection is that a Mesh message can travel inside a BLE advertising packet, and it can also cross a dead corner where "only the phone has a Mesh radio" by riding an ordinary GATT connection.

## 1. Relation to a single-hop BLE connection

The BLE link layer is single-hop: a connection or an advertisement is only one hop. Mesh adds a "network layer" on top that forwards across many hops:

| Bearer | Carrier | Notes |
|---|---|---|
| Advertising Bearer (ADV Bearer) | BLE advertising packets (channels 37/38/39) | Dedicated AD Types: Mesh Message = 0x2A, Mesh Beacon = 0x2B; no connection required, naturally one reception and many forwards |
| GATT Proxy Bearer | Mesh Proxy Service on a GATT connection (UUID 0x1828) | A phone/gateway packs a Mesh PDU into a Proxy PDU (three types: Network PDU / Mesh Beacon / Proxy Configuration) and injects it into the network over the connection |

```mermaid
flowchart LR
    A["Switch node<br/>(sent on the ADV Bearer)"] -->|"advertising, one hop"| R["Relay node<br/>forwards"]
    R -->|"advertising, second hop"| B["Bulb node"]
    P["Phone<br/>(no Mesh radio stack)"] -->|"GATT connection"| X["Proxy node<br/>Mesh Proxy Service 0x1828"]
    X -->|"forwarded on the ADV Bearer"| B
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,R,B,P,X state
```

## 2. The four core roles

| Role | Function | Power character |
|---|---|---|
| Relay | After receiving a network-layer PDU, decrement TTL by 1 and flood it onward (forward only if TTL≥2; the same message is deduplicated by cache) | Mains powered |
| Proxy | Bridge between the GATT and ADV bearers; runs the Mesh Proxy Service | Mains powered, or medium power |
| Friend | Caches messages for an LPN (Friend Queue) and delivers them when the LPN polls | Mains powered; the cache has a capacity limit |
| LPN (Low Power Node) | Asleep most of the time; after Friendship is established, wakes periodically to receive messages | Battery powered (the typical sensor) |

**Establishing Friendship**: the LPN sends Friend Request (specifying Receive Window, queue needs, timeout, and so on), candidate Friends reply with Friend Offer (the quote: Receive Window size, queue capacity, RSSI), and the LPN accepts one (Friend Poll / Friend Update complete the friendship). After that the LPN wakes on the poll interval and takes the messages accumulated in the Friend Queue; Friendship has a timeout when it breaks. Details are in the Friendship part of the Mesh Profile.

Note: one node may hold several roles at once (for example Relay+Proxy+Friend); whether a role is supported is declared in the node capabilities/configuration.

## 3. The network layering model

```mermaid
flowchart TB
    subgraph Stack["Mesh protocol stack"]
        M["Model layer<br/>models/states/messages (Generic OnOff and others)"]
        AC["Access layer<br/>opcode + parameter assembly/dispatch"]
        UT["Upper Transport layer<br/>AppKey/DeviceKey encryption + TransMIC"]
        LT["Lower Transport layer<br/>segmentation and reassembly (SAR), control messages"]
        NL["Network layer<br/>NetKey encryption, IV Index, TTL, addressing"]
        BE["Bearer layer<br/>ADV Bearer / GATT Proxy Bearer"]
    end
    M --> AC --> UT --> LT --> NL --> BE
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class M,AC,UT,LT,NL,BE os
```

### 3.1 Outline of the Network-layer PDU format

| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 1 bit | IVI | Least significant bit of the IV Index; the receiver uses it to match the current or previous IV Index |
| 0 | 7 bit | NID | Network identifier derived from the NetKey (k2 algorithm); a node uses it to decide "whether I know this network" |
| 1 | 1 bit + 7 bit | CTL + TTL | CTL=1 is a control message (uses the DeviceKey; may skip application-layer encryption); TTL is decremented by 1 on each forward |
| 2–4 | 3 bytes | SEQ | Sequence number, against replay (the same SRC may not repeat) |
| 5–6 | 2 bytes | SRC | Source unicast address |
| 7–8 | 2 bytes | DST | Destination address (unicast / group / virtual; see the table below) |
| 9– | Variable | Transport PDU + NetMIC | Lower-transport PDU + network-layer MIC (4 bytes when CTL=0, 8 bytes when CTL=1) |

The whole Network PDU is at most **29 bytes** — so the useful application payload is tiny, and long content must be segmented.

**Address types**:

| Address range | Type |
|---|---|
| 0x0000 | Unassigned |
| 0x0001–0x7FFF | Unicast (one per Element) |
| 0x8000–0xBFFF | Virtual (a hash tag of a 16-byte Label UUID) |
| 0xC000–0xFFFF | Group (for example 0xFFFF all nodes; SIG-reserved groups from 0xC000) |

### 3.2 Lower Transport: segmentation and reassembly (SAR)

| Form | Useful-payload limit | Mechanism |
|---|---|---|
| Unsegmented | 15 bytes | One packet goes straight through; the smallest overhead |
| Segmented | 12 bytes × (SegN+1) segments | Each segment carries SeqZero (the segment-group identifier of one upper-layer datum) + SegO/SegN; the receiver returns a **Segment Acknowledgment** (a CTL=1 control message) to fill in lost segments |

### 3.3 Upper Transport and the double-encryption design

The signature security design of Mesh: **one piece of data, two layers of encryption**.

| Layer | Key | What it protects | MIC |
|---|---|---|---|
| Network layer | **NetKey** (shared by the whole network) | Source/destination addresses, transport PDU (including application data) | NetMIC, 4/8 bytes |
| Application layer | **AppKey** (bound per application) | Access Payload (opcode + parameters) | TransMIC, 4/8 bytes |
| Special | **DeviceKey** (unique per node) | Configuration messages (Configuration Model) | Same as the application layer |

The point: a relay node has only the NetKey — it can "understand" the routing information and forward, and it **can never open the application data**; different applications (lighting AppKey1, lock AppKey2) are isolated from each other, so a compromised lighting node still cannot move the lock. The encryption algorithm is AES-CCM.

### 3.4 Access and Model layers

The Access layer dispatches the payload unpacked by Upper Transport to the matching Model by opcode. **Three concepts of the message model**:

- **Element**: the smallest independently addressable unit on a node. Each Element has one unicast address. A bulb can be 1 Element (containing an on/off model and a brightness model), or it can be split into 2.
- **Model**: the definition of a class of function = states + messages (opcodes) + behavior. Split into Server (holds state, responds to messages) and Client (sends commands).
- **State**: for example the OnOff boolean of Generic OnOff, or the int16 of Generic Level.

**Publish/Subscribe**: a sender "publishes" to a group address or virtual address, and every node subscribed to that address handles the message. This is the decoupling core of many-to-many — a switch does not need to know how many lights there are, or what their addresses are.

**An example SIG foundation model — Generic On/Off**:

| Message | Opcode | Direction |
|---|---|---|
| Generic OnOff Get | 0x8201 | Client → Server |
| Generic OnOff Set | 0x8202 | Client → Server (a Status reply is required) |
| Generic OnOff Set Unacknowledged | 0x8203 | Client → Server (no reply; reliability comes from publishing again) |
| Generic OnOff Status | 0x8204 | Server → Client (current state + target state + remaining time) |

A Set message carries **Transaction Number + source address** for transaction deduplication: duplicate packets from flooding are normal, and deduplicating inside a (SRC, TID) window is enough to make the operation idempotent. The Foundation Model layer also has Configuration Server/Client (after the network is formed: change the subscription table, the publish address, add an AppKey) and the Health Model. Configuration messages are encrypted with the DeviceKey.

## 4. The security system: the Provisioning flow

A new device leaves the factory as a "blank slate". A **Provisioner (usually a phone/gateway)** must run provisioning before it can join the network:

```mermaid
sequenceDiagram
    autonumber
    participant P as Provisioner
    participant D as New device
    D->>P: Unprovisioned Device Beacon (contains UUID, OOB information)
    P->>D: Provisioning Invite (invitation; may include an attention test)
    D->>P: Provisioning Capabilities (algorithms /<br/>public-key type / OOB method / output and input size)
    P->>D: Provisioning Start + Public Key (P-256)
    D->>P: Public Key
    Note over P,D: Both sides compute a shared secret with ECDH (an OOB secret may be mixed in)
    P->>D: Authentication: Output OOB<br/>(the device blinks / beeps / displays a number)
    P->>D: Confirmation + Random (the check passes)
    D->>P: Provisioning Data (NetKey, DeviceKey,<br/>AppKey index, IV Index, assigned unicast address)
    Note over D: AES-CCM the whole way (the session key is derived from ECDH)
```

**OOB (Out of Band) authentication methods** (the key to stopping MITM; the idea is the same as BLE pairing MITM, see [06 SMP security and pairing](06-SMP安全与配对.md)):

| Method | Form | Example |
|---|---|---|
| Output OOB | The device "outputs" a secret: blink count / beep count / vibration / displayed number / string | The light blinks 3 times; the user enters 3 in the app |
| Input OOB | The user "inputs" a secret: press a button / type | The user presses the device button |
| Static OOB | A pre-placed static key (a factory sticker / QR code) | Scan the QR code on the bottom of the device |
| No OOB | No authentication (the same as "Just Works"; no MITM protection) | Development and debug |

After provisioning the device holds: a NetKey (network identity), a DeviceKey (its own configuration key), an initial AppKey, an IV Index snapshot, and a unicast address range. After that, changing an AppKey or adding a network goes through Key Refresh / NetKey management of the Configuration Model.

**IV Index and the IV Update procedure**: the IV Index is a network-wide 32-bit counter, and it takes part in the nonce to prevent replay. After at least **96 hours** in Normal Operation, a node may enter IV Update In Progress (the IV Index is incremented for sending, while reception still tolerates the old value, so a node whose clock is behind is not locked out), then returns to Normal after at least another 96 hours. The specification also allows "IV Recovery" for a node that has been offline for a long time (constraints are in the Mesh Profile).

## 5. Scenarios and limits

| Dimension | Assessment |
|---|---|
| Scale | Mature at the level of hundreds of nodes; duplicate packets from flooding rise with density, and a very large scale needs the relay density planned carefully |
| Latency | Each hop has queueing and scan-interval overhead; multi-hop link delay jitters noticeably; not suitable for high-real-time control |
| Delay vs determinism | Managed flooding builds no routes; it is robust, but the delay is not deterministic |
| One sentence against Zigbee | Zigbee is "a mesh that builds a routing table" (AODV style: low delay, but route maintenance is complex); Bluetooth Mesh is "managed flooding" (zero route state, simple to deploy, at the cost of duplicate packets and scheduling overhead) |
| Typical scenarios | Smart lighting, building sensor networks, industrial monitoring (low rate, wide coverage, many battery devices) |

Version 1.1 added directed forwarding (Directed Forwarding), an EDCA-based subset, and other improvements to ease scale and latency. See Mesh Protocol 1.1.

## 6. Implementation stacks

| Stack | Notes |
|---|---|
| Zephyr BLE Mesh | Built into Zephyr RTOS; broad 1.0/1.1 feature coverage; the status of an open-source reference implementation |
| Nordic Mesh | The Mesh library in Nordic's nRF Connect SDK (the lower layer is in the same family as Zephyr) |
| Silicon Labs Mesh | Built into the Gecko SDK; large shipments in the lighting market |
| ESP-IDF BLE Mesh | Espressif provides esp_ble_mesh (a port of Zephyr Mesh) |

On the chip side, any SoC that supports BLE advertising and has enough Flash/RAM can run it (Mesh does not need a special radio function; the LPN feature does require sleep power). The link to USB: USB gateway/HAT devices often join a Mesh network to a host in the "Provisioner + Proxy" role (see [00 Wireless overview and the USB intersection](../00-无线概览与USB交汇.md)).

## 7. Relation to HomeKit / Matter

The three do not compete on the same layer: Matter is an **application-layer** smart-home standard, running on Wi-Fi/Thread/Ethernet (provisioning guidance uses BLE). Its underlying mesh is Thread (802.15.4), not Bluetooth Mesh. HomeKit is the application standard of the Apple ecosystem; its direct BLE connection uses Apple's own HAP specification and does not adopt Bluetooth Mesh either. Bluetooth Mesh is positioned as the SIG's "own" lighting/sensing network. In practice a **Bluetooth Mesh ↔ Matter bridge** is common (exposing a lighting subnet as Matter endpoints to a whole-home system), as are Mesh + GATT dual-stack products. When choosing a product, fix the application-layer ecosystem first (Matter/HomeKit), then work backward to the underlying network, so you do not end up "using Bluetooth Mesh and unable to enter the Matter ecosystem".

## Related nodes

- [03 Advertising and connections](03-广播与连接.md) — extended advertising / advertising sets that the ADV Bearer depends on
- [04 ATT and GATT](04-ATT与GATT.md) — the carrier of the GATT Proxy Bearer (Mesh Proxy Service)
- [06 SMP security and pairing](06-SMP安全与配对.md) — the same MITM/OOB idea as pairing, but a completely independent key system
- [00 BLE overview](00-BLE概述.md) — overview of the branch
- [00 Wireless overview and the USB intersection](../00-无线概览与USB交汇.md) — the intersection view of a USB gateway joining a wireless subnet
