---
title: "Case: Cable Signal Integrity, CRC Errors, and -EPROTO"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/19-案例-线缆信号完整性与CRC错误.md
---
# Case: Cable Signal Integrity, CRC Errors, and -EPROTO

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [case 19]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Concepts: [Physical Layer and Electrical Characteristics](../../10-树干-USB核心/03-物理层与电气特性.md) · [Error Handling and Reliability](../../10-树干-USB核心/11-错误处理与可靠性.md) · [TestMode and Debug Mode](../../10-树干-USB核心/12-TestMode与调试模式.md)

> 📌 **Data on this page**: the logs and statistics in §5.1–5.7 are a 🧪 **example** (CRC errors appear only on a real cable, and this repository's virtual environment cannot reproduce them); §6 uses 📦 **real-hardware captures from the Packetry project** (captured on the wire by Cynthion) to show what a CRC error looks like in analysis software, plus a 📦 Teledyne LeCroy official screenshot of a commercial analyzer's error-statistics view.

## 1. Principle

- **Three strikes**: USB 2.0 §5.3.2 — when a packet on a non-isochronous pipe meets **three bus errors**, the IRP is retired and the pipe stops accepting new IRPs. xHCI implements this with the 2-bit **CErr** counter in the endpoint context (xHCI 1.2 §4.10.2.7 Bus Error Counter, usually initialized to 3).
- **Error categories** (USB 2.0 §8.7.1): PID check error, CRC5/CRC16 error, bit-stuffing violation, timeout (no response), babble, and similar. An error that the host retries successfully is **completely invisible to software**. It is reported only when the retries are exhausted.
- **Linux error codes** (error-codes.rst): `-EPROTO` (bit-stuffing error, no response, and similar), `-EILSEQ` (CRC error), `-ETIME` (no response), `-EOVERFLOW` (babble). The document points out that these errors **usually mean a hardware, firmware, or cable problem**. The xHCI driver maps the USB Transaction Error completion code to `-EPROTO` (`xhci-ring.c`).
- **Division of tools**: a protocol analyzer counts CRC/bit-stuffing errors and retries (the Ellisys EX200 states that it detects bitstuff, CRC5, and CRC16 errors); an oscilloscope + Test Mode (Test_Packet) does the eye diagram and compliance ([Hands-on Compliance Testing](../05-合规测试实操.md)).

## 2. Architecture diagram

```mermaid
flowchart TB
    A["Software symptom<br/>occasional -EPROTO / -EILSEQ, reset, slowdown"] --> B(["usbmon · related to load/cable?"])
    B -->|"yes"| C["Protocol analyzer<br/>count CRC errors and retries"]
    C --> D(["Direction · which side are the errors concentrated on?"])
    D -->|"device→host DATA"| E["Device transmitter / cable / host receiver"]
    D -->|"host→device"| F["Host transmitter / cable / device receiver"]
    E --> G["Oscilloscope<br/>Test_Packet + far-end eye template"]
    F --> G
    G --> H["Locate<br/>cable, connector, ESD, impedance, termination"]
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class B,D decision
    class A,C,E,F,G,H state
```

## 3. Where it applies

- Occasional errors, disconnects, and throughput drops that appear only on certain cables, certain lengths, or a certain hub.
- A high defect rate in an individual production lot.
- A field report that "swapping the cable fixed it", when quantifiable evidence is needed.

## 4. Limits

- Inserting a protocol analyzer itself changes the channel (one more length of cable and a connector). It can make the problem worse or make it disappear. The final authority is an oscilloscope measurement taken without the analyzer inserted.
- Eye-diagram compliance needs a compliance fixture and software (such as Keysight D9010USBC), and the cost is high. Without that, only a relative comparison is possible (a good cable versus a bad cable).

## 5. Hands-on case

### 5.1 Symptom

An HS device (bulk transfer used for a firmware upgrade) fails the upgrade occasionally with the supplied 1.8 m cable. A 1 m cable is normal.

> 🧪 **Example log** (constructed for teaching)

```text
usb 1-2: usbfs: USBDEVFS_BULK failed ep 0x81 len 512 ret -71
usb 1-2: reset high-speed USB device number 6 using xhci_hcd
```

### 5.2 Tools and why

- **usbmon**: count how often `-71` (-EPROTO) appears, and its correlation with the cable;
- **A USB 2.0 analyzer** (EX200 / Beagle USB 480): see the CRC16 errors that retries hide, and confirm the direction;
- **Oscilloscope + Test Mode**: quantify the eye diagram.

### 5.3 Capture setup

1. Run the upgrade 100 times under usbmon and count the `-71`s of each run.
2. Analyzer: **do not filter** error packets; filter SOF; the statistics view is summarized as "error type × direction".
3. Oscilloscope: use SET_FEATURE(TEST_MODE, Test_Packet) to make the device send test packets continuously (Test Mode on the device needs firmware support), and measure the eye diagram at the host-end connector (1.8 m cable versus 1 m cable).

### 5.4 Annotated capture

> 🧪 **Example** (usbmon, constructed for teaching)

```text
S Bi:1:006:1 -115 512 <
C Bi:1:006:1 -71 0                 ← reported only after the third bus error
```

> 🧪 **Example** (analyzer statistics, constructed for teaching; one upgrade, about 4 MB)

```text
Direction        Transactions   CRC16 err   Bit-stuff err   Timeout   Host retry OK   Final fail
Device→host IN    8,412          57          5               0         59              1
Host→device OUT     211           0          0               0          0              0
```

> 🧪 **Example** (the transaction sequence of one failure)

```text
IN  EP1  DATA0 512B  CRC16 ✗        ← host discards it and does not ACK
IN  EP1  DATA0 512B  CRC16 ✗        ← retry 1
IN  EP1  DATA0 512B  bit-stuff ✗    ← retry 2; CErr exhausted → USB Transaction Error → -EPROTO
```

**Reading**: errors appear only in the device→host direction, and 98 % are hidden by retries. Software sees only the 1 that finally failed.

### 5.5 Root cause

Measured at the host end, the eye opening of the 1.8 m cable is clearly smaller than that of the 1 m cable, and the capacitance of the ESD protection device on D+/D− at the device side is high (the part selection). Stacked with the insertion loss of the long cable, the eye margin at the receiver is not enough. (The specific eye-diagram numbers follow the compliance-software report.)

### 5.6 Fix

- Replace it with a low-capacitance ESD device intended for USB 2.0 HS;
- Check the differential impedance and length matching of the routing; if needed, adjust the PHY's HS transmit amplitude / pre-emphasis (follow the chip manual);
- Replace the supplied cable with a qualified wire gauge and shield.

### 5.7 Verification

- Oscilloscope: the new hardware + the 1.8 m cable passes the HS eye template at the far end (compliance software);
- Analyzer: the CRC16 error count of one upgrade drops to 0 (or stays stably at a very low level);
- usbmon: 100 upgrades with no `-71`; production sampling adds a "long-cable bulk-transfer stress test".

## 6. CRC errors in a real-hardware capture (📦 Packetry samples)

### 6.1 A token CRC5 error: the address "became 55"

[packetry-bad-crcs.pcap](../../site/public/data/packetry-bad-crcs.pcap) (6 packets, `LINKTYPE_USB_2_0`) opened in Wireshark 4.6.10 uses the `usbll` dissector immediately:

![Wireshark 4.6.10: frame 4's IN token has address 55, endpoint 7, CRC5 0x1b is wrong, and it should be 0x0019](../../site/public/img/tools/ws-usbll-bad-crc.webp)

| Frame | PID | Address.endpoint | CRC5 | Wireshark judgment |
|---|---|---|---|---|
| 1 | IN `0x69` | 7.1 | `0x1b` | Correct |
| 2 | NAK `0x5a` | — | — | Device 7 returns NAK |
| 3 | IN | 7.1 | `0x1b` | Correct |
| 4 | IN | **55.7** | `0x1b` | **Wrong CRC [should be 0x0019]** |
| 5 | IN | **55.7** | `0x1b` | Same as above |
| 6 | SOF `0xa5` | frame number 1723 | `0x19` | Wrong CRC [should be 0x0001] |

**Bit-by-bit analysis**: the token's 11-bit field = address | endpoint << 7. A normal 7.1 is `0x087`, and frames 4/5 are `0x3B7` — they differ by 4 bits, while the CRC5 field is still the `0x1b` of 7.1, unchanged. So these two packets are most likely "an IN addressed to 7.1 that was corrupted on the wire", which CRC5 (USB 2.0 §8.3.5.1) detects. **There is no device response after frames 4/5** — no device responds to a token with a CRC error, and the host can only time out and retry. A software capture perceives none of this (the URB eventually succeeds). That is the "most errors are hidden by retries" of §1.

### 6.2 A data CRC16 error: the analyzer sees it wrong, but the receiver ACKed

Statistics of [packetry-analyzer-test-bad-cable.pcap](../../site/public/data/packetry-analyzer-test-bad-cable.pcap) (14 698 packets) (measured with tshark):

```bash
tshark -r packetry-analyzer-test-bad-cable.pcap -T fields -e usbll.pid | sort | uniq -c | sort -rn
#  14590 0xa5 (SOF)   36 0xd2 (ACK)   22 0x4b (DATA1)   18 0x69 (IN)   14 0xc3 (DATA0)   10 0x2d (SETUP)   8 0xe1 (OUT)
tshark -r packetry-analyzer-test-bad-cable.pcap -Y 'usbll.crc16.wrong' -T fields -e frame.number -e frame.len -e _ws.expert.message
#  14562 316 Wrong CRC [should be 0x1242]   14581 514 ...   14600 159 ...   … 8 in total
```

All 8 CRC16 errors are DATA packets inside IN transactions to device 1 endpoint 1 (once every 2 ms). The lengths are 316, 514, 159, 506, 61, … bytes, jumping between long and short (the normal data-packet length of the same endpoint ought to be stable), which means the **packet boundary the analyzer saw may itself already be damaged**. But about 9 µs after every bad DATA there is an **ACK**: the version the host received has a correct CRC, and only **the copy the analyzer saw** is bad. The sample name `analyzer-test-bad-cable` also indicates that this is a test scenario of the analyzer itself (the judgment is to be verified).

**What it means in practice**: when an analyzer reports a CRC error, first look at how the receiver replies —
- The receiver **does not reply / the host retries** (the situation in 6.1) → the error really happened on the link. Investigate as in §5.
- The receiver **ACKed** → it may be a poor probe cable or insertion point on the analyzer. First replace the short cables on both sides of the analyzer and shorten the insertion length, then draw a conclusion.

Display-filter quick lookup: `usbll.crc5.wrong || usbll.crc16.wrong` (every CRC error), `usbll.pid == 0x5a` (NAK).

### 6.3 A commercial analyzer's error-statistics view (📦 official screenshot)

![Teledyne LeCroy Voyager M4x official screenshot: Traffic Summary Report counts errors such as HEC/CRC/ECC by type, with the two directions in separate columns](../../site/public/img/tools/vendor-lc-m4x-error-report.webp)

*Source: <https://www.teledynelecroy.com/protocolanalyzer/usb/voyager-m4x>, captured 2026-11. The screenshot is an error report of a USB4 link. USB 2.0/3.x has the same Traffic Summary statistics.*

How to read it: select the error category on the left (`USB4 Rx/Tx Errors` in the figure), and the table on the right counts the **Left / Right** directions separately (HEC Error 3 / 3 in the figure) — this is exactly the data the "which direction are the errors concentrated in" step of the §5 decision tree needs.

## Sources

- Packetry test samples (BSD 3-Clause) <https://github.com/greatscottgadgets/packetry/tree/main/tests>; Wireshark `usbll` dissector fields <https://www.wireshark.org/docs/dfref/u/usbll.html>
- USB 2.0 §8.3.5 (CRC5 / CRC16)

- USB 2.0 specification §5.3.2 (three bus errors retire the IRP), §8.7.1 (Packet Error Categories), §7.1.20 (Test Mode)
- xHCI 1.2 specification §4.10.2.7 (Bus Error Counter / CErr)
- Linux kernel documentation, USB Error Codes <https://docs.kernel.org/driver-api/usb/error-codes.html>; `drivers/usb/host/xhci-ring.c` (`COMP_USB_TRANSACTION_ERROR` → `-EPROTO`)
- Ellisys USB Explorer 200 Technical Data (bitstuff/CRC5/CRC16 error detection) <https://www.ellisys.com/products/usbex200/technical.php>
- Keysight D9010USBC USB 2.0 compliance test software (see [03](03-PD与Type-C分析仪及电气测试仪器.md))
