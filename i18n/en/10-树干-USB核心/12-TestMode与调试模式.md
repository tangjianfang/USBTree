---
title: "Test Mode and Debug Mode"
layer: 树干
doc-path: 10-树干-USB核心/12-TestMode与调试模式.md
---
# Test Mode and Debug Mode

> 🌳 Knowledge tree location: trunk → leaf
> ⬆️ Siblings: [11-错误处理与可靠性.md](11-错误处理与可靠性.md) · [10-电源管理与挂起唤醒.md](10-电源管理与挂起唤醒.md) · [09-集线器与连接管理.md](09-集线器与连接管理.md)
> Specification-text cache index: [80-参考资料/README.md](../80-参考资料/README.md)

Whether the protocol is correct can be checked with a capture, but **whether the electrical waveform is acceptable** requires the device to emit a signal that is "known, controllable, and repeatable", so that an oscilloscope or a bit-error instrument has a measurement reference. USB 2.0 defines Test Mode in specification §7.1.20. USB 3.x gives the same duty to the Compliance and Loopback states of the LTSSM. Separate from compliance testing there is also a debug channel (Debug Descriptor / Debug Mode), used for firmware debugging at the very bottom of the system. This leaf collects those three layers of mechanism.

## 1. Where test mode sits

| Dimension | Test Mode (USB 2.0) | Compliance Mode (USB 3.x) | Debug Mode |
|---|---|---|---|
| Who it serves | Electrical compliance measurement | Electrical compliance measurement | Software debugging |
| Who starts it | Host software (a SET_FEATURE request) | A test fixture / tester (an LFPS pattern) | The host debug port (EHCI/xHCI DbC) |
| Who must support it | Every HS-capable device, hub, and host controller | Every SuperSpeed link | Optional |
| How to exit | Power-cycle the upstream port | Reset / power off | Exit in software |

## 2. The entry: SET_FEATURE(TEST_MODE)

A device test mode is entered by a standard request. The request fields (compared with the Setup packet format in [08-枚举流程与标准请求.md](08-枚举流程与标准请求.md)):

| Field | Value | Description |
|---|---|---|
| bmRequestType | 0x00 | Recipient = device (TEST_MODE is defined only for the device recipient), Host→Device, no data stage |
| bRequest | 0x03 | SET_FEATURE |
| wValue | 0x0002 | Feature selector TEST_MODE = 2 (Table 9-6) |
| wIndex high byte | Test selector | Test_J=01H, Test_K=02H, Test_SE0_NAK=03H, Test_Packet=04H, Test_Force_Enable=05H |
| wIndex low byte | 0x00 | Must be 0 |
| wLength | 0 | No data stage |

Entry conditions and behavior (specification §9.4.9 / §7.1.20):

- **State requirement**: a high-speed device must be able to accept this request in all three device states, Default, Address, and Configured — it is not required that configuration finish first (this is often misunderstood as "it must be the configured state");
- Only a high-speed-capable device is required to support it. **A device that is not high-speed does not support it** (it returns STALL);
- An invalid test selector → the device answers with a request error (STALL). Behavior when wLength is not 0 is undefined;
- After the status stage the device returns ACK. **The switch into test mode must finish within 3 ms after the status stage completes**, and the switch must not happen before the status stage (otherwise the host mistakenly thinks the request failed);
- **Exit**: test mode on the upstream port can be left only by **powering the device off (a power cycle, including unplug and replug)** — there is no "exit in software" request. That is why, when troubleshooting, "plugging the device back in is what recovers it";
- **A hub downstream port** uses the hub class request SetPortFeature(PORT_TEST) (§11.24.2.13). The selector is likewise placed in the high byte of wIndex, and the way out is **to reset the hub**.

```mermaid
flowchart TB
    A["Host enumeration finished<br/>any device state"] --> B["SET_FEATURE TEST_MODE<br/>wIndex high byte = selector"]
    B --> C(["Selector valid?"])
    C -->|"no"| D["STALL<br/>keep operating normally"]
    C -->|"yes"| E["Status-stage ACK"]
    E --> F["Switch within ≤3 ms<br/>enter test mode"]
    F --> G["Keep driving the test signal"]
    G --> H["Power off / unplug and replug<br/>(hub port: reset the hub)"]
    H --> I["Enumerate again<br/>return to normal"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class A,B,D,E,F,G,H,I state
    class C decision
```

### 2.1 How the entry differs for a hub downstream port

A hub downstream port cannot send a standard request to a device that "does not exist". It uses the hub class request SetPortFeature(PORT_TEST) instead (specification §11.24.2.13):

| Field | Value | Description |
|---|---|---|
| bmRequestType | 0x23 | Recipient = other (class), recipient = hub |
| bRequest | 0x03 | SET_FEATURE |
| wValue | 0x0015 | Port feature selector PORT_TEST = 21 (distinct from device-level TEST_MODE = 2) |
| wIndex low byte | Port number | Downstream port number, numbered from 1 |
| wIndex high byte | Test selector | The same set of values as the device level (01H–05H, including Test_Force_Enable) |

Summary of how the two entries differ: after a device upstream port enters test mode, "only power-off exits"; a hub downstream port "exits only when the hub is reset", and Test_Force_Enable is meaningful only for a downstream port (it is designed for measuring the hub disconnect-detect threshold).

## 3. The five test modes in detail

In every mode, what the device does is put the upstream-port transceiver into the specified state and **hold** it until the exit action:

| Mode | Selector | Upstream-port behavior | What is measured |
|---|---|---|---|
| Test_J | 01H | Continuously send the high-speed J state | High-level drive level on D+ |
| Test_K | 02H | Continuously send the high-speed K state | High-level drive level on D− |
| Test_SE0_NAK | 03H | Enter the high-speed receive state and hold SE0; **return NAK to any IN token whose CRC is correct** | Output impedance, low-level output voltage, load characteristics, and the device squelch (squelch-level detection) sensitivity |
| Test_Packet | 04H | Endlessly repeat the fixed test packet defined by the specification | Rise/fall time, the eye diagram, jitter, and every other dynamic waveform metric |
| Test_Force_Enable | 05H | Hub downstream ports only: force the port enabled (high speed) even with no device attached, and forward packets received on the upstream port out of that port as usual | Hub disconnect-detect threshold (change the port load and poll the disconnect detect bit) |

Engineering points:

- Test_J/Test_K are **DC level** measurements (driver strength). Test_SE0_NAK is a mixed "static + stimulus/response" measurement. Only Test_Packet is a dynamic waveform measurement;
- The "return NAK" design in Test_SE0_NAK lets the tester also check the device's basic protocol response (a stimulus for a general functional test);
- After test mode is entered, the device "dropping off" the host is normal: once host software has sent the request, it should not expect any further response (tools of the USBHSET kind work this way).

### 3.1 Test_Packet: the standard signal source for eye diagrams and oscilloscope checks

The test-packet contents are defined by the specification as an **exact bit string**, field by field (specification §7.1.20 Table 7-9; the whole packet is about 53 bytes): SYNC → DATA0 PID → several characteristic sequences of 0/1 runs, alternation, and the longest run of 1s (including deliberately placed bit-stuff S marks) → CRC-16 → EOP. The design goal is to cover, inside one packet, all of the following at once:

- High and low level hold stretches (measure level and amplitude);
- The fastest transition stretch (measure rise/fall time and jitter);
- The longest run of 1s (measure bit-stuff behavior and clock-recovery ability);
- An all-0 stretch and a randomness sequence (measure how far the eye opens).

Send rhythm: repeat the packet. The gap between packets is not less than the minimum inter-packet gap (§7.1.18) and **not greater than 125 µs** — an oscilloscope in infinite persistence can stack them into an eye diagram. USB-IF SigTest software is exactly the tool that compares that waveform against a template (see section 4).

### 3.2 Which mode goes with which electrical measurement

The specification assigns a method to each electrical parameter (including the test-load conditions). Compliance testing matches them one by one:

| Measurement | Which mode | Load/conditions (specification points) |
|---|---|---|
| High-level drive voltage | Test_J / Test_K | Put a 45 Ω load from each data line to ground and measure D+ / D− separately |
| Eye diagram, rise/fall time, jitter | Test_Packet | The standard fixture shown in the specification; oscilloscope persistence + a SigTest template |
| Output impedance, low-level output voltage, load characteristics | Test_SE0_NAK | Hold SE0 in the high-speed receive state |
| Squelch (squelch detection) sensitivity | Test_SE0_NAK | The tester sends legal packets of gradually changing amplitude and watches whether the device responds |
| Transceiver parasitic capacitance (chip level) | Test_SE0_NAK | Measure line-to-ground capacitance in the powered-off state (a guidance value on the order of ≤5 pF each for the die and the package) |
| Hub disconnect-detect threshold | Test_Force_Enable | Enable the port with no load, change the load, and poll the disconnect detect bit |

This correspondence table is the underlying script of the electrical items in [USB-IF compliance certification](../70-枝干-调试测试与安全/03-USB-IF合规认证.md). The USB 3.x mechanism in section 6 continues the same idea on the high-speed-evolution branch.

## 4. Host-side tools

| Tool | Role | Typical use |
|---|---|---|
| USBHSET | Host-side high-speed electrical test tool | Through the host controller, send SET_FEATURE(TEST_MODE) to the target port, and with a test fixture switch the port to Test_J/K/SE0_NAK/Packet |
| SigTest (USB-IF) | Signal-quality analysis software | Automatically judge eye-diagram template, amplitude, and jitter on a Test_Packet waveform captured by an oscilloscope |
| Test fixture | Brings a board connector out to a coaxial port | Several fixtures, including ordinary and OTG. Part of the equipment list for [USB-IF compliance certification](../70-枝干-调试测试与安全/03-USB-IF合规认证.md) |

When an embedded or bare-metal setup has no USBHSET, any host that can send the standard request above (including another development board, or the traffic-injection function of a protocol analyzer) can enter test mode. On the device firmware side, the full path "receive the request → status-stage ACK → switch the transceiver within 3 ms" must be implemented.

## 5. The debug descriptor (0x0A) and Debug Mode

Test Mode serves the production line and the lab. Real "debug during development" uses an independent mechanism — the USB 2.0 Debug Device specification (including the Debug descriptor and Debug Mode):

- **Debug descriptor**: type code `bDescriptorType = 0x0A`. It declares debug capability and gives the debug-only **IN/OUT endpoint numbers** (bDebugInEndpoint / bDebugOutEndpoint). The host reads it with GetDescriptor(Debug);
- **Entering Debug Mode**: the host sends SetFeature(DEBUG_MODE) (device feature selector DEBUG_MODE = 6). After that the device enters a special state in which only the "debug slave" keeps working;
- **Electrical outline**: the debug slave is a stripped-down transceiver, working hung on **the D+ wire alone**. It allows the rest of the target system (the main PHY, and most logic outside the CPU power domain) to be powered off or in deep suspend — that is the value of "the system is already dead, and it can still be saved". Two **bulk pipes** carry firmware logs and debugger messages in both directions (message granularity, packet length, and similar details are in the text of the USB 2.0 Debug Device specification);
- **The host-side counterpart**: the EHCI Debug Port capability (together with Linux earlyprintk/dbgp and similar); in the xHCI era the counterpart is the **xHCI Debug Capability (DbC)**, which runs the same role on USB 3.x bulk endpoints (field-level detail is in the xHCI specification and is not expanded here).

A contrast to remember: Test Mode is "the device speaking alone to an oscilloscope", and Debug Mode is "the device speaking to another computer".

## 6. The USB 3.x counterparts

USB 3.x has no SET_FEATURE(TEST_MODE) — link training is taken over by the LTSSM (see [04-USB3x包格式与LTSSM.md](../40-枝干-高速演进/04-USB3x包格式与LTSSM.md)), and compliance mode becomes part of the state machine.

### 6.1 Compliance Mode

- **Entry**: during Polling, after the device receives the **compliance-entry LFPS pattern** sent by the tester or fixture (a burst sequence whose frequency and duration differ from normal Polling), the LTSSM moves to the Compliance state;
- **Behavior**: the link keeps sending compliance test patterns (Compliance Pattern, CP) for the tester to measure the eye diagram, jitter, return loss, and so on. Under Gen2 this also involves training and checking receiver-equalization parameters (CTLE and others);
- **Compliance Pattern overview**: the specification defines a family of patterns CP0–CP16. CP0 is a scrambled data pattern (the basic Gen1 eye-diagram and jitter pattern). From CP1 on, they cover loopback BER and the Gen2-specific cases (the encoding and use of each pattern are in the specification text);
- The same design idea as 2.0: "a controllable known signal + a measurement verdict". Only the entry changes, from a software request to an LFPS handshake.

### 6.2 Loopback mode

The LTSSM Loopback state: during training, receiving a TS1 ordered set with the **Loopback bit** set enters it, and from then on data that is received is sent back unchanged. The tester uses this to run a **bit error rate (BER) test** on the DUT — first send equalization and adaptation patterns, then switch to a known pattern and count errors. This is one of the foundations of Gen2 receiver-margin testing.

### 6.3 Comparison with USB 2.0 test modes

| Capability | USB 2.0 | USB 3.x |
|---|---|---|
| Static levels (J/K) | Test_J / Test_K | Level-hold stretches inside CP patterns + Lane Margining |
| Eye diagram / jitter | Test_Packet | Compliance Mode + CP0 and others |
| stimulus/response | Test_SE0_NAK (returns NAK) | Loopback (loopback BER) |
| What carries the entry | The SET_FEATURE standard request | The LTSSM Compliance-entry LFPS pattern |

## 7. Where this sits in compliance certification

The modes above are the entire measurement vehicle for the "electrical signal quality" item of [USB-IF compliance certification](../70-枝干-调试测试与安全/03-USB-IF合规认证.md): a 2.0 eye diagram is measured with Test_Packet, drive level with Test_J/K, and squelch with Test_SE0_NAK; 3.x eye diagram, jitter, and BER are all done through Compliance/Loopback. Protocol-conformance items are covered by captures ([protocol analyzers and captures](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)) and by standard-request sequences ([enumeration](08-枚举流程与标准请求.md)).

Troubleshooting hint: three frequent root causes of a device that "enters test mode and cannot get out" — firmware forgets to switch the transceiver after the ACK status stage (the tester cannot read a pattern), TEST_MODE is mistakenly implemented for an interface or endpoint recipient (it should STALL, but the behavior is strange), and traffic that should not be answered is answered while in test mode.

## Related nodes

- Siblings: [11-错误处理与可靠性.md](11-错误处理与可靠性.md) · [10-电源管理与挂起唤醒.md](10-电源管理与挂起唤醒.md) · [08-枚举流程与标准请求.md](08-枚举流程与标准请求.md) · [09-集线器与连接管理.md](09-集线器与连接管理.md)
- High-speed evolution: [USB 3.x packet formats and the LTSSM](../40-枝干-高速演进/04-USB3x包格式与LTSSM.md) · [USB3x and SuperSpeed](../40-枝干-高速演进/01-USB3x与SuperSpeed.md)
- In practice: [USB-IF compliance certification](../70-枝干-调试测试与安全/03-USB-IF合规认证.md) · [protocol analyzers and captures](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)
- Back to: [../00-知识树总图.md](../00-知识树总图.md)
