---
title: usbsim · Protocol Logic Simulator
description: "A pure-Python USB / PD / BLE protocol simulator: packet-level encode and decode (CRC5/CRC16 computed per the specification), an EP0 state machine, standard enumeration, Hub/HID/MSC device models, PD source/sink negotiation, and BLE GATT. The protocol can be read packet by packet with no hardware."
level: 2
---

:::note[Implementation snapshot]
Directory [simulator/](labtree:simulator) · usb-labs @ `c990292` · self-test [test_sim.py](labsrc:simulator/tests/test_sim.py), 6 groups, **all re-run and passed on Linux this time**
:::

## What it demonstrates

It simulates the **communication-link behavior** of USB in pure software: a virtual host polls a virtual device on a virtual bus, every packet is really encoded, its CRC is really computed, and it really walks a state machine, and a JSONL capture stream is exported. It is the “executable comment” on the USBTree protocol chapters: after reading [the enumeration flow](page:10-树干-USB核心/08-枚举流程与标准请求.md), running `run_enumeration.py` once shows the same sequence.

| Layer | Simulated | Not simulated |
|---|---|---|
| Electrical layer | — | Waveforms, NRZI / bit stuffing, the BMC carrier, LFPS timing |
| Protocol layer | Packet encode/decode (CRC computed), transactions, state machines | — |
| Link layer | Frame cadence, NAK retry, DATA0/1 toggle | Timing exact to the microsecond |

## Architecture

```mermaid
flowchart LR
  subgraph usbsim
    host["host.py<br/>Host: enumerate()<br/>control / bulk / interrupt"]
    bus["bus.py<br/>Bus: frame count · token/data/handshake routing<br/>capture log"]
    dev["device.py<br/>UsbDevice: EP0 state machine · descriptor service<br/>HubDevice · HidDevice · MscDevice"]
    pk["packets.py<br/>PID · CRC5 · CRC16 · parse"]
    cap["capture.py<br/>JSONL + annotated text"]
    pd["pd.py<br/>Source / Sink · PDO / RDO · negotiate()"]
    ble["ble.py<br/>GapPeripheral / GapCentral · GATT"]
  end
  host --> bus --> dev
  bus --> pk
  bus --> cap
  ut["usbtest MSC backend"] -. "wired end to end" .-> dev
```

## Key code paths

| File | What it does | Matching concept |
|---|---|---|
| [packets.py · CRC](labsrc:simulator/usbsim/packets.py#L19-L60) | CRC5 (token, 11 bits) and CRC16 (data) implemented as the shift register of USB 2.0 §8.3.5 | [Packet format and transactions](page:10-树干-USB核心/05-包格式与事务.md) · [signaling and the bitstream](page:10-树干-USB核心/04-信号编码与比特流.md) |
| [packets.py · build/parse](labsrc:simulator/usbsim/packets.py#L62-L106) | Construction and parsing of Token / SOF / DATA / handshake packets | [Packet format and transactions](page:10-树干-USB核心/05-包格式与事务.md) |
| [host.py · enumerate](labsrc:simulator/usbsim/host.py#L73-L99) | Bus reset → read 8 bytes of the device descriptor to get the EP0 MPS → SET_ADDRESS → read the full device descriptor → read the configuration → SET_CONFIGURATION | [Enumeration flow and standard requests](page:10-树干-USB核心/08-枚举流程与标准请求.md) |
| [host.py · transfer API](labsrc:simulator/usbsim/host.py#L29-L143) | The three stages of a control transfer, bulk read/write, interrupt polling, DATA0/1 toggle tracking | [The four transfer types](page:10-树干-USB核心/06-四种传输类型.md) |
| [device.py · device models](labsrc:simulator/usbsim/device.py#L121-L237) | Hub (port reset/attach), HID (keyboard/mouse reports), MSC (CBW/CSW, SCSI, including READ CAPACITY(16)/READ(16) for >2 TB) | [Hubs and connection management](page:10-树干-USB核心/09-集线器与连接管理.md) · [MSC and BOT](page:20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md) |
| [pd.py](labsrc:simulator/usbsim/pd.py#L18-L130) | The PD message header, Fixed PDO, RDO; the Source sends capabilities, the Sink picks a level, and `negotiate()` runs one complete round | [USB PD protocol](page:30-枝干-接口与供电/04-USBPD协议.md) |
| [ble.py](labsrc:simulator/usbsim/ble.py#L15-L73) | AD-structure advertising, scan/connect, service discovery, read, subscribe to notifications | [Advertising and connection](page:50-枝干-无线关联/BLE-低功耗蓝牙/03-广播与连接.md) · [ATT and GATT](page:50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md) |

## Running it

```bash
cd usb-labs
python simulator/examples/run_enumeration.py     # enumerate one virtual HID composite device and poll reports
python simulator/examples/run_pd_negotiation.py  # Source/Sink negotiate a 9 V contract
python simulator/tests/test_sim.py               # all self-tests
```

This re-run: the enumeration example assigned the device address 5 and read VID `0x1234` / PID `0x0002` (the same as [Lab1](page:labs/lab1-hid-composite)), and recorded 3124 bus events over the whole run.

:::caution[Discrepancy with the repository docs]
The quick start in `simulator/README.md` lists `examples/run_msc_rw.py`, but it **does not exist** in the `examples/` directory of `c990292` (only `run_enumeration.py` and `run_pd_negotiation.py`). MSC read/write can be seen in the cases inside `tests/test_sim.py`, or driven end to end through the usbtest MSC backend.
:::
