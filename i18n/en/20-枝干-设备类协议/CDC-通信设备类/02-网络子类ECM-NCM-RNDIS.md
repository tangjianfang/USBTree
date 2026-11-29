---
title: "Network Subclasses: ECM, NCM, and RNDIS"
layer: 枝干/设备类协议
section: CDC-通信设备类
doc-path: 20-枝干-设备类协议/CDC-通信设备类/02-网络子类ECM-NCM-RNDIS.md
---
# Network Subclasses: ECM, NCM, and RNDIS

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [CDC] → leaf
> ⬆️ Parent: [00-CDC Overview](00-CDC概述.md)

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("Network subclasses:<br/>ECM, NCM, RNDIS"))
    Four ways to<br/>run Ethernet over USB
    ECM: the textbook model
    NCM: aggregated transfer
    RNDIS: Microsoft's head start
    Comparison at a glance
    Debugging notes
```

## 1. Four ways to run Ethernet over USB

| Model | Specification source | Interface signature | Role |
|---|---|---|---|
| ECM (Ethernet Control Model) | CDC 1.2 | 0x02/0x06/0x00 | Official baseline, weakest performance |
| NCM (Network Control Model) | CDC-NCM 1.0 (current 1.1: published 2025-05-22, Errata 1 merged 2026-02-05, adds extended capabilities) | 0x02/0x0D/0x00 | Official evolution, many frames per transfer |
| EEM (Ethernet Emulation Model) | CDC-EEM | 0x02/0x0C/0x07 | Lightweight frame encapsulation, uncommon |
| RNDIS | Microsoft proprietary | 0xEF/0x04/0x01 (or disguised as 0x02/0x06/0xFF) | De facto standard (historical), older Android approach |

To an operating system they all look like a USB network adapter. The difference is **how many frames fit in one bulk transaction, and how complicated the control plane is**.

## 2. ECM: the textbook model

- Data plane: one bulk transaction = one Ethernet frame (preamble / FCS are not transferred; the frame runs from the destination MAC through the payload);
- Control plane: the communications interface carries an **Ethernet Networking functional descriptor** (0x0F: 48-bit MAC address, bmEthernetStatistics, wMaxSegmentSize=1514, segment-filter capability bits);
- Class request: SET_ETHERNET_PACKET_FILTER (0x0E, wValue = filter bitmap: broadcast / multicast / unicast / promiscuous);
- Notifications: NETWORK_CONNECTION (0x00, link up/down), CONNECTION_SPEED_CHANGE (0x2A, wValue = upstream rate, wIndex = downstream rate, unit bps);
- Performance ceiling: **one frame per transaction + 52 bytes of protocol overhead per frame** (token + handshake + ACK chain). About 0.5–0.8 MB/s on full speed, and about 20–30 MB/s on high speed is already hard to beat — unusable in the gigabit era, which is why NCM exists.

## 3. NCM: aggregated transfer (the modern standard)

The core idea: **pack N Ethernet frames into one NTB (NCM Transfer Block) and send that on the bulk endpoint**, spreading the protocol overhead and cutting the number of transactions.

Skeleton of an NTB (16-bit NTB, NTB-16):

```
| NHHeader (12B): "NCMH" signature 0x484D434E, wHeaderLength,
|                 wSequence, wBlockLength (whole-block length), wNdpIndex |
| Ethernet frame 1 | frame 2 | ... | frame N |
| NDP (network datagram pointer): "NCDP"? → entry array: wDatagramIndex (offset), wDatagramLen |
```

- Device and host exchange NTBs; `GET_NTB_PARAMETERS` (0x86) negotiates the maximum block length, NDP alignment, and similar parameters;
- 16-bit / 16-bit DPS (Datagram Pointer Signature) mode and 32-bit NTB-32 target HS/SS;
- Linux `cdc_ncm` is the standard driver for 4G/5G data cards; Windows 8+ has it built in. Measured high-speed throughput can hold a steady 40+ MB/s, and with an SSD the bottleneck goes away;
- Composite form: MBIM (subclass 0x0E) runs an IP session protocol on top of the NCM transport. It is the standard for modern cellular modules (control-plane commands share the same bulk channel; the specification is independent of CDC 1.2).

## 4. RNDIS: Microsoft's head start

Remote NDIS is a proprietary protocol Microsoft defined before CDC-ECM matured (2001). Its traits:

- Message encapsulation: `REMOTE_NDIS_INITIALIZE_MSG → INITIALIZE_CMPLT`, `REMOTE_NDIS_PACKET_MSG` (one frame per packet, header on the order of 44 bytes), KEEPALIVE heartbeat;
- The control plane uses **the interrupt / control channel of interface 0**, and the data plane uses a bulk pair — it looks like CDC and is not;
- Two common interface signatures: `0xEF/0x04/0x01` (vendor self-declared + an MS OS descriptor that declares RNDIS) or disguised as `0x02/0x06/0xFF` (fake CDC, claimed by Windows through a compatible ID);
- History: before Android 4.x, "USB tethering" defaulted to RNDIS; every Windows release supports it (built-in rndis driver); Linux `rndis_host`. **It has been replaced by NCM** (Android 13 and later default to NCM), but it is still common on existing devices and older automotive / industrial systems;
- The trick that binds the driver is entirely the [Microsoft OS descriptor](../其他设备类/06-WebUSB与厂商自定义类.md) — to understand how an RNDIS device needs no extra driver, read that page.

## 5. Comparison at a glance

| | ECM | NCM | RNDIS | EEM |
|---|---|---|---|---|
| Standardization | USB-IF | USB-IF | Microsoft proprietary | USB-IF |
| Aggregation | None (1 frame/transaction) | Multi-frame NTB | None | Frame bundle |
| Measured HS throughput | ≈20 MB/s | 40+ MB/s | ≈30 MB/s | ≈35 MB/s |
| Driver coverage | Built in on every platform | Win8+ / Linux / macOS | Every platform (installed base) | Mostly Linux |
| Status | Teaching / compatibility | **Recommended** | Legacy maintenance | Uncommon |

## 6. Debugging notes

- Capturing a USB network adapter in Wireshark: on Linux, capturing the matching usbmon interface shows the NTB; capturing the "adapter side" shows ethX above cdc_ncm / rndis_host;
- A phone's "USB tethering" is not recognized: first look at the interface signature in Device Manager / lsusb and confirm which model the host driver claims (many phone firmwares can switch RNDIS/NCM);
- Throughput below expectation: check the negotiated maximum NTB block length and the firmware buffer (single-frame mode = aggregation was forgotten), and the ZLP boundary;
- MBIM/QMI modules: wwan0 appears but there is no network → the control-plane session was never established. That is a mobile-broadband protocol-layer problem, unrelated to the USB transport layer.

## Related nodes

- Parent: [00-CDC Overview](00-CDC概述.md) · Sibling: [01-Virtual Serial Port ACM](01-虚拟串口ACM.md)
- Trunk: [Packet format and transactions](../../10-树干-USB核心/05-包格式与事务.md) (where the "overhead" comes from)
- Neighbor: [MSC and BOT](../MSC-大容量存储/00-MSC概述与BOT.md) (the same design: bulk endpoints carrying a large flow)
