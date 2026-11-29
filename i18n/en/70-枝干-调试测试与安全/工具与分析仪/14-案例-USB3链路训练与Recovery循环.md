---
title: "Case: USB 3 Link Recovery Loop and Fallback to USB 2.0"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/14-案例-USB3链路训练与Recovery循环.md
---
# Case: USB 3 Link Recovery Loop and Fallback to USB 2.0

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [case 14]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Concepts: [USB3x Packet Format and LTSSM](../../40-枝干-高速演进/04-USB3x包格式与LTSSM.md) · [USB3x Specification Level: Packet Format and Timers](../../40-枝干-高速演进/06-USB3x规范级-包格式与定时器.md)

> 📌 **Data on this page**: the count curve and LTSSM sequence in §5 are a 🧪 **example** (link training happens only on a real SS physical link and cannot be reproduced in a virtual machine). §5.2 attaches 📦 Total Phase and Ellisys official screenshots showing how to read an LTSSM view.

## 1. Principle

A SuperSpeed link is managed by the LTSSM (Link Training and Status State Machine). Specification points relevant to this case (USB 3.2 Rev 1.1):

- **Error classification (Table 7-11)**: a header CRC error is recovered by header retransmission (LBAD → resend) and counted in Soft Error Count. **It does not enter Recovery.** A header sequence-number error, or PENDING_HP_TIMER timing out without LGOOD_n, makes the link **enter Recovery** and is counted in Link Error Count.
- **Link Error Count (§7.3.3.1)**: it increments by 1 on each "entry from U0 into Recovery because of an error". An SS+ port counts at most to 65,535 and saturates. PowerOn/Hot/Warm Reset clears it. On the host side it is read from the **PORTLI** register of xHCI (xHCI 1.2 §5.4.10.1, bits 15:0). An external hub's port is read with the class request **GET_PORT_ERR_COUNT** (USB 3.2 §10.16.2.5).
- **LTSSM timeouts (Table 7-12)**: tRecoveryActiveTimeout 12 ms, tRecoveryConfigurationTimeout 6 ms, tRecoveryIdleTimeout 2 ms. A Recovery substate timeout enters **eSS.Inactive**, which needs a Warm Reset to recover. tPollingLFPSTimeout 360 ms, tPollingActiveTimeout 12 ms (x1).
- When the Linux hub driver still cannot enable a port after several resets, it prints `Cannot enable. Maybe the USB cable is bad?` (`hub.c`).

## 2. Architecture

```mermaid
stateDiagram-v2
    [*] --> RxDetect
    RxDetect --> Polling: far-end termination detected
    Polling --> U0: training complete
    U0 --> Recovery: sequence error / LGOOD timeout<br/>(Link Error Count +1)
    Recovery --> U0: Active→Configuration→Idle succeeds
    Recovery --> SSInactive: substate timeout (12/6/2 ms)
    SSInactive --> RxDetect: Warm Reset
    U0 --> U0: header CRC error → LBAD retransmit<br/>(Soft Error, does not enter Recovery)
```

## 3. Where it applies

- A USB 3 device disconnects and reconnects under heavy traffic, or ends up working only as USB 2.0.
- It appears only on certain cables / extensions / docks.
- Throughput is far below expectation but there is no error report (frequent Recovery eats the bandwidth).

## 4. Limits

- Software can see only the final result (disconnect, re-enumeration, rate) and Link Error Count. **It cannot see the LTSSM state sequence or ordered sets.** An SS analyzer is required.
- An SS analyzer (a bidirectional retimer design) itself changes the channel: the problem may disappear or get worse after the analyzer is inserted. Re-check the eye and LFPS with an oscilloscope (a compliance scheme such as D9020USBC) without the analyzer inserted.
- This library does not cover specific numbers for SS physical-layer equalization parameters. Follow the PHY chip manual.

## 5. Hands-on case

### 5.1 Symptom

A USB 3.2 Gen 1 capture card, used with a 2 m cable plus a 1 m extension, interrupts after about 5 minutes of high-bitrate capture, and the device reappears under USB 2.0.

> 🧪 **Example log** (constructed for teaching)

```text
usb 4-2: USB disconnect, device number 3
usb usb4-port2: Cannot enable. Maybe the USB cable is bad?
usb 3-2: new high-speed USB device number 9 using xhci_hcd
```

### 5.2 Tool and why

- **SS protocol analyzer** (Beagle USB 5000 v2 has a graphical LTSSM view; or LeCroy Advisor T3, which can trigger on ordered sets and drop SKP/idle in real time): see why Recovery was triggered and whether a substate timed out.
- **PORTLI / GET_PORT_ERR_COUNT**: quantify the growth rate of Link Error Count at zero cost first.
- **Oscilloscope + compliance fixture**: confirm channel insertion loss / the eye (the final root-cause evidence).

**What an LTSSM view looks like** (📦 official screenshots):

![Total Phase Data Center official screenshot: LTSSM state diagram, SS.Disabled → Rx.Detect → Polling → U0, with the count of each transition marked on the arrows](../../site/public/img/tools/vendor-tp-ltssm-view.webp)

*Source: <https://www.totalphase.com/products/data-center/>, captured 2026-11. The number beside each arrow is how many times that transition happened — what this case looks for is whether the count on the "U0 → Recovery" edge keeps growing over time.*

![Ellisys USB Explorer 350 official screenshot: the Instant Link State pane on the right lists each LTSSM transition and its cause, and the Instant Timing axis at the bottom marks Recovery.Active](../../site/public/img/tools/vendor-ellisys-ex350-soft-ltssm.webp)

*Source: <https://www.ellisys.com/products/usbex350/screenshots.php>, captured 2026-11. Ellisys's Instant Link State pane gives the **cause** of each transition (for example "Far-end Rx termination detected", "TS2 handshake"), which answers "why it entered Recovery" more directly than a bare count.*

### 5.3 Capture setup

1. Read the count first: read PORTLI every 10 s (or, through an external hub, send GET_PORT_ERR_COUNT: SETUP `A3 0D 00 00 <port number> 00 02 00`; request code 13 is in specification Table 10-8) and record the growth curve.
2. Insert the analyzer between the device and the extension. Capture filter: drop SKP and idle symbols. **Keep** every LTSSM transition, TS1/TS2, LFPS, and link commands (LGOOD/LBAD/LRTY).
3. Trigger: the Nth entry of LTSSM into Recovery (for example N=100), or entry into eSS.Inactive.

### 5.4 Annotated capture

> 🧪 **Example** (Link Error Count curve, constructed for teaching)

```text
t(s)   LinkErrCnt
0        0
60      41
120    118
240    502
290    -- port disconnect --
```

> 🧪 **Example** (LTSSM view, constructed for teaching; times are relative)

```text
Time          Dir  Event
0.000 000     ↓    HP Seq=12  (DPH+DPP 1024B)
0.000 000     ↑    LBAD                          ← device received a header CRC error: retransmit; does not count as a Link Error
0.000 001     ↓    LRTY + HP Seq=12              ← retransmit succeeded
…
4.212 330     ↓    HP Seq=7
4.212 333     —    (PENDING_HP_TIMER timed out; no LGOOD_7)
4.212 334     ↑↓   U0 → Recovery                 ← Link Error Count +1
4.212 336     ↑↓   Recovery.Active   TS1 ×N
4.212 351     ↑↓   Recovery.Configuration TS2 ×N
4.212 358     ↑↓   Recovery.Idle → U0             ← one normal Recovery, about 24 µs
…
290.104 220   ↑↓   U0 → Recovery
290.104 222   ↑↓   Recovery.Active  (device failed to recognize TS1)
290.116 222   ↑↓   tRecoveryActiveTimeout 12 ms → eSS.Inactive   ✗
290.180 000   ↓    Warm Reset (LFPS)
290.540 ...   ↑↓   Polling.LFPS timed out at 360 ms → port gives up on SS
```

**Reading**: the first 290 s are an accumulation of "error → Recovery → successful recovery" (each one on the order of tens of µs, eating throughput). In the last Recovery the device cannot reliably recognize even TS1, the substate times out into eSS.Inactive, training also fails after Warm Reset, and the host finally sees the device only on the USB 2.0 port.

### 5.5 Root cause

The total channel (2 m cable + 1 m passive extension + two connectors) has insertion loss beyond the Gen 1 budget. The device-end receiver's error rate rises after it heats up (device temperature rise after 5 minutes). The problem disappears when the extension is removed. An oscilloscope at the device receiver measured an insufficient eye opening (the number follows the compliance-software report).

### 5.6 Fix

- Product side: limit cable length in the manual and packaging, and do not support a passive extension;
- Hardware side (if a long cable must be supported): adjust the device PHY's receive equalization / transmit de-emphasis (per the PHY manual), or add a redriver;
- Firmware / driver side: a large amount of Recovery should be handled smoothly. Do not treat a brief Recovery as a fatal error.

### 5.7 Verification

- With a standard cable (≤ 2 m), 8 hours of full-bitrate capture in a high-temperature environment: Link Error Count growth < a team-defined threshold (for example < 10 per hour), and no eSS.Inactive;
- Oscilloscope compliance tests (Rx jitter tolerance, Tx eye) pass;
- Analyzer retest: no Recovery.Active timeout events.

## Sources

- USB 3.2 Revision 1.1 specification: §7.3.3.1 Link Error Count, Table 7-11 (error types and recovery methods), Table 7-12 (LTSSM state-transition timeouts), §10.16.2.5 Get Port Error Count (bmRequestType 10100011B, wLength 2), Table 10-8 (GET_PORT_ERR_COUNT = 13)
- xHCI 1.2 specification §5.4.10.1 USB3 Protocol PORTLI (Link Error Count bits 15:0)
- Linux `drivers/usb/core/hub.c` (`Cannot enable. Maybe the USB cable is bad?`, warm-reset logic)
- Total Phase Beagle USB 5000 v2 <https://www.totalphase.com/products/beagle-usb5000-v2-ultimate/>; Teledyne LeCroy Advisor T3 manual specifications (see [02](02-商用USB协议分析仪详解.md))
- Keysight D9020USBC USB 3.2 compliance test software (see [03](03-PD与Type-C分析仪及电气测试仪器.md))
