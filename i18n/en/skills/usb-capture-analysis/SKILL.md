---
name: usb-capture-analysis
description: Analyze a USB capture/trace (Wireshark+usbmon/USBPcap, or an export from a hardware analyzer). Use it when the user provides a .pcap/.pcapng capture file or a pasted USB trace and asks to locate a protocol problem, explain an enumeration sequence, count NAK/STALL, or extract descriptors or report data.
---

# USB trace analysis method

## When it applies (trigger conditions)

- A capture file from usbmon/USBPcap/a hardware analyzer is provided, with a request to "see where it went wrong";
- An enumeration sequence must be explained, descriptor contents found, or the parameters of a class request confirmed;
- Device behavior must be counted (NAK rate, polling interval, actual bandwidth used).

## Step 0: set up a capture environment (if the user does not have a capture yet)

| Platform | Method | Key point |
|---|---|---|
| Linux | `modprobe usbmon` → in Wireshark select the usbmonN interface | N matches the bus number (Bus N from lsusb) |
| Windows | After installing USBPcap, select USBPcapN in Wireshark | The device must be replugged before capture starts |
| Hardware layer | A logic analyzer on D+/D−, or a professional analyzer | A software capture cannot see electrical errors |

See [protocol analyzers and capture](../../70-枝干-调试测试与安全/01-协议分析仪与抓包.md).

## Step 1: a structured reading order (do not grind through the time stream)

1. **Look at the enumeration segment first** (usually at the start of the capture): check it packet by packet against the standard sequence — reset → GET_DESCRIPTOR(Device,64) → SET_ADDRESS → GET_DESCRIPTOR(18B) → read the configuration (9B, then the full length) → SET_CONFIGURATION. The standard sequence is in [enumeration flow and standard requests](../../10-树干-USB核心/08-枚举流程与标准请求.md);
2. **Then look for abnormal signatures** (see the table below);
3. **Look at the steady-state data flow last**, reading transaction by transaction in the three-part form (Token→Data→Handshake). The basics are in [packet format and transactions](../../10-树干-USB核心/05-包格式与事务.md).

## Step 2: abnormal-signature table

| Trace signature | Diagnostic direction | Background |
|---|---|---|
| The same SETUP repeats many times | The host retried after a device STALL, or the request was rejected | [STALL semantics](../../10-树干-USB核心/11-错误处理与可靠性.md) |
| A large number of NAKs with no progress | Device-side buffer / firmware stuck (flow control failed) | [The four transfer types](../../10-树干-USB核心/06-四种传输类型.md) |
| No ACK after a data packet, and the same toggle is resent | The receiver had a CRC error; retransmission is normal, but continued failure = an electrical problem | [Data toggle](../../10-树干-USB核心/11-错误处理与可靠性.md) |
| GET_DESCRIPTOR(config) returns a length ≠ wTotalLength | The descriptors contradict themselves → enumeration must fail | [Descriptors in detail](../../10-树干-USB核心/07-描述符详解.md) |
| After SET_ADDRESS the host still uses address 0 | The device switched address too early or too late (a firmware bug) | [Enumeration](../../10-树干-USB核心/08-枚举流程与标准请求.md) |
| No interrupt IN query for a long time | The host suspended that device (selective suspend) | [Power management](../../10-树干-USB核心/10-电源管理与挂起唤醒.md) |
| CSW Status=0x02 (MSC) | A phase error; the host will do reset recovery | [BOT](../../20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md) |
| An isochronous endpoint’s packet length jumps every microframe | Bandwidth contention, or an abnormal device clock | [UAC overview](../../20-枝干-设备类协议/Audio-UAC/00-UAC概述.md) |

## Step 3: common filters and extraction

```
usb.transfer_type == 0x02        # interrupt transfer
usb.transfer_type == 0x03        # bulk transfer
usb.bmRequestType == 0x80 && usb.setup.bRequest == 6   # GET_DESCRIPTOR IN
usb.src == "1.2.1"               # the device at bus 1, port 2, address 1
usb.capdata                      # raw data payload
```

Export the payload: `tshark -r trace.pcapng -T fields -e usb.capdata`.

## Step 4: go deeper by device class

Once the device class is identified, switch to the “how to read a capture” chapter of the matching branch: HID ([class requests](../../20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md)), MSC ([the CBW/CSW three-part form](../../20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md)), UVC ([Probe/Commit](../../20-枝干-设备类协议/Video-UVC/00-UVC详解.md)), UAC ([the feedback endpoint](../../20-枝干-设备类协议/Audio-UAC/01-UAC1.0详解.md)), a Bluetooth adapter ([HCI over USB endpoint mapping](../../20-枝干-设备类协议/其他设备类/05-蓝牙控制器类-HCIoverUSB.md)).

## Close with a verification

The conclusion must land on one of three: ① root cause + a fix suggestion; ② the capture must be upgraded to an electrical-layer hardware analyzer; ③ the protocol behavior matches the specification (the problem is elsewhere). When the judgment depends on the specification text, hand off to [usb-spec-lookup](../usb-spec-lookup/SKILL.md).
