---
title: "Case: Windows Code 43 and a Failed BOS Descriptor Request"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/13-案例-Windows代码43与描述符请求失败.md
---
# Case: Windows Code 43 and a Failed BOS Descriptor Request

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [case 13]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Concepts: [Descriptors in Detail](../../10-树干-USB核心/07-描述符详解.md) · [Windows USB Driver Development](../../60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md) · Handbook: [Enumeration-Failure Troubleshooting Handbook](../02-枚举失败排查手册.md)

> 📌 **Data on this page**: the Linux dmesg / usbmon / pcapng in §5.4 is ✅ **measured** (Linux 6.12 + Raw Gadget reproducing the same firmware fault, [fault capture](../../site/public/data/ut-bos-stall-bcd0210.pcapng), [capture after the fix](../../site/public/data/ut-bos-fixed-lpm.pcapng)); the UsbTreeView failed-port screenshot is a 📦 **screenshot from the author's site**; the Windows ETW and analyzer output is a 🧪 **example** (this repository has no Windows hardware).

## 1. Principle

- **Code 43** = `CM_PROB_FAILED_POST_START` (the driver reported a device fault). Microsoft's case study: when enumeration fails, the hub driver still reports a device to PnP. The device ID is `USB\VID_0000&PID_0000`, and the hardware ID and compatible ID are `USB\UNKNOWN`. Events that produce an Unknown Device include Set Address failure, device-descriptor request failure, device-descriptor validation failure, configuration-descriptor request failure, and configuration-descriptor validation failure. On Windows 7 this kind of device shows Code 43. (Code 28 means enumeration succeeded but no driver was found.) On newer Windows, a failed device's device ID is shaped like `USB\VID_0000&PID_0002`, and the hardware ID is a "failure-reason ID" of the `USB\DEVICE_DESCRIPTOR_FAILURE` kind (see the official UsbTreeView screenshot in §5.4).
- **BOS**: a device-descriptor `bcdUSB > 0x0200` (such as 0x0201 or 0x0210) means the device supports the BOS descriptor (introduced by the USB 2.0 LPM ECN). The Microsoft USB blog explains: starting with Windows 8.1 (on EHCI), and on the Windows 8/8.1 xHCI stack, a BOS is requested from a device with `bcdUSB > 0x0200`. If the device does not support it (STALL or an error return), it fails with Code 43. The workaround the blog gives: create a DWORD `SkipBOSDescriptorQuery = 1` under `HKLM\SYSTEM\CurrentControlSet\Control\UsbFlags\vvvvpppprrrr` (vvvv/pppp/rrrr are the hexadecimal VID/PID/bcdDevice) — **this is a remedy for a device already shipped; a new device should fix the descriptor**.
- **ETW is the first-choice tool for this kind of problem**: it records **why** the Windows hub driver gave up, which a bus analyzer cannot see.

## 2. Architecture diagram

```mermaid
sequenceDiagram
    autonumber
    box rgba(254,226,226,0.45) Windows hub driver
    participant HUB as USBHUB3 enumeration state machine
    end
    box rgba(243,232,255,0.45) Device
    participant D as device bcdUSB 0x0210, no BOS
    end
    HUB->>D: GET_DESCRIPTOR(Device, 64) @ address 0
    D-->>HUB: 18 bytes, bcdUSB=0x0210
    HUB->>D: SET_ADDRESS + GET_DESCRIPTOR(Device, 18)
    D-->>HUB: 18 bytes
    HUB->>D: GET_DESCRIPTOR(BOS, 5)
    D-xHUB: STALL
    Note over HUB,D: bcdUSB is greater than 0x0200 but there is no BOS → enumeration fails and retries
    HUB->>HUB: report an unknown device → Device Manager Code 43
```

## 3. Where it applies

- The device is Code 43 on Windows and works normally on Linux/macOS.
- A problem appears after firmware changed bcdUSB in order to add LPM or WebUSB/MS OS 2.0 (both depend on a BOS platform capability).
- In general: any problem of "Windows decided a descriptor is illegal" uses the same method.

## 4. Limits

- The blog describes Windows 8/8.1 behavior. The exact decision of later versions follows measurement and ETW. This case does not infer the internal implementation of Windows 10/11.
- `SkipBOSDescriptorQuery` affects only this machine, and it disables features that depend on BOS (LPM, MS OS 2.0).

## 5. Hands-on case

### 5.1 Symptom

Preparatory code for MS OS 2.0 descriptor support was added to new firmware of an FS/HS keyboard. `bcdUSB` was changed to 0x0210, but the BOS handler has not been merged yet. A Windows 11 test machine shows "Unknown USB Device", Code 43. Linux works normally: `hub_port_init()` calls `usb_get_bos_descriptor()` for a device with `bcdUSB ≥ 0x0201`, and a failure only prints `unable to get BOS descriptor or descriptor too short` (notice level) and does not block enumeration (`drivers/usb/core/hub.c`, `config.c`).

### 5.2 Tools and why

1. **USB ETW** (USBHUB3 StateMachine + Default keywords): see at which step, and for what reason, the hub driver failed;
2. **A USB 2.0 protocol analyzer**: confirm the device's actual reply to the BOS request (STALL, timeout, or a wrong length);
3. **UsbTreeView**: look at ConnectionStatus and the cached device descriptor.

### 5.3 Capture setup

- ETW: start a session with the logman steps in [06 §3.3](06-软件抓包工具实操.md). **Start the capture before plugging the device in** (the method of Microsoft's case study), and stop after the device becomes Unknown. Open the `.etl` in WPA and filter by port path.
- Analyzer: trigger condition = SETUP packet `80 06 00 0F` (GET_DESCRIPTOR, descriptor type 0x0F = BOS).

### 5.4 Annotated capture

#### On Linux: the real look of the same firmware fault (✅ measured)

Using the `bosstall` scenario of [rawdev.py](../../tools/usblab/rawdev.py) (`bcdUSB=0x0210`, every BOS request is STALLed) and the `bosok` scenario (after the fix), each plugged in once on Linux 6.12.117 (script [job-bos.sh](../../tools/usblab/job-bos.sh)):

![Measured: Linux prints only a notice for a BOS STALL, and enumeration still completes; after the fix a 12-byte BOS is read in two stages](../../site/public/img/tools/term-bos-stall.webp)

Field by field:

| usbmon line | Field | Meaning |
|---|---|---|
| `s 80 06 0f00 0000 0005` | bmRequestType 0x80, bRequest 6, high byte of wValue 0x0F | GET_DESCRIPTOR, descriptor type 0x0F = BOS (USB 3.2 §9.4 Table 9-6, §9.6.2); only the 5-byte header is read first |
| `C … -32 0` ×3 | status -EPIPE | The device STALLs; `usb_get_descriptor()` tries 3 times in total on -EPIPE |
| dmesg `unable to get BOS descriptor or descriptor too short` | — | The notice printed by `usb_get_bos_descriptor()` (config.c); `hub_port_init()` enables LPM only on success, and a failure does not interrupt enumeration. **Configuration and loading hid-generic continue as usual afterward** |
| After the fix, `0 5 = 050f0c00 01` | bLength 5, bDescriptorType 0x0F, wTotalLength 0x000C, bNumDeviceCaps 1 | The 5-byte read obtains the total length |
| After the fix, `0 12 = … 07 10 02 02000000` | bLength 7, 0x10 (DEVICE CAPABILITY), bDevCapabilityType 2 (USB 2.0 Extension), bmAttributes 0x00000002 | bit1 = LPM support (USB 2.0 LPM ECN) |

**This is why "Linux is fine and Windows is 43"**: for the same device, Linux treats a BOS failure as a problem that can be ignored, and Windows from 8.1 onward treats it as an enumeration failure (see the Microsoft blog cited in §1). So **"it works under Linux" cannot prove the firmware is fine** — look in usbmon for whether an `0f00` request was STALLed. Display filters: `usb.setup.bRequest == 6 && usb.setup.wValue == 0x0f00` (the request), `usb.urb_status == -32` (STALL).

#### On Windows: what a failed port looks like in UsbTreeView (📦 official screenshot)

![UsbTreeView official screenshot: port 3-3 Device failed enumeration, Problem Code 43, hardware ID USB\DEVICE_DESCRIPTOR_FAILURE](../../site/public/img/tools/vendor-uwe-usbtreeview-code43.webp)

*Source: <https://www.uwe-sieber.de/usbtreeview_e.html>, captured 2026-11 (an example on the author's site, a German system). The failure reason in this figure is a device-descriptor request failure, not BOS. When BOS fails the three markers are the same, and only the hardware ID differs (the specific ID name is to be verified).*

Read three places in this figure: ①`Connection Status : 0x02 (Device failed enumeration)`; ②`Device Manager Problem : 43 (CM_PROB_FAILED_POST_START)`; ③`Hardware IDs : USB\DEVICE_DESCRIPTOR_FAILURE`, `Device ID : USB\VID_0000&PID_0002` — a VID/PID of all zeros means Windows did not even keep a device descriptor. In the left tree that port is shown as `USB\VID_0000&PID_0002` with a warning icon.

#### Analyzer and ETW (🧪 example)

> 🧪 **Example** (analyzer, constructed for teaching)

```text
#   Addr EP  Transaction
21  4    0   SETUP 80 06 00 0F 00 00 05 00   ACK    ← GET_DESCRIPTOR(BOS), wLength=5
22  4    0   IN  → STALL                             ← device does not recognize descriptor type 0x0F
… reset, re-enumerate, repeated 3 times …
```

> 🧪 **Example** (ETW / WPA; event names are illustrative)

```text
USBHUB3  Device  PortPath 0.0.0.0.0.4  GetBosDescriptor   status=STALL
USBHUB3  Device  PortPath 0.0.0.0.0.4  Enumeration failure: BOS descriptor query failed
USBHUB3  Device  PortPath 0.0.0.0.0.4  Reporting device as unknown
```

#### The same kind of problem: a configuration descriptor STALL (✅ measured)

Another cause of an Unknown Device listed in Microsoft's case study is "configuration descriptor request failed". The `cfgstall` scenario ([capture](../../site/public/data/ut-cfg-descriptor-stall.pcapng)) is **not** ignorable on Linux:

![Measured: configuration descriptor STALL, Linux reports can't read configurations, error -32](../../site/public/img/tools/term-cfg-stall.webp)

![Wireshark 4.6.10 measured: frames 46/47, GET_DESCRIPTOR(CONFIGURATION, 9) completes with status -32, and the kernel retry still fails](../../site/public/img/tools/ws-cfg-stall.webp)

The comparison gives a practical judgment: **only Windows rejects a BOS failure; every system rejects a device/configuration descriptor failure**.

### 5.5 Root cause

`bcdUSB = 0x0210` claims BOS support, but the firmware replies STALL to GET_DESCRIPTOR(BOS). Windows treats that as a descriptor-request failure.

### 5.6 Fix

Pick one of the two:

1. Restore `bcdUSB = 0x0200` (when BOS features are not needed yet);
2. Implement BOS: at least a BOS header (5 bytes: bLength=5, bDescriptorType=0x0F, wTotalLength, bNumDeviceCaps) + a USB 2.0 Extension capability descriptor (7 bytes: bLength=7, 0x10, bDevCapabilityType=0x02, bit1=LPM in bmAttributes), plus the planned MS OS 2.0 platform capability descriptor. `wTotalLength` must equal the actual total length, and both stages of the read (5 bytes first, then wTotalLength) must be answered correctly.

### 5.7 Verification

- usbmon / analyzer: GET_DESCRIPTOR(BOS, 5) returns 5 bytes, then GET_DESCRIPTOR(BOS, wTotalLength) returns the full contents (✅ measured in this repository's `bosok` scenario: `050f0c00 01` → `050f0c00 01071002 02000000`, and dmesg no longer has a BOS notice).
- UsbTreeView: the BOS section decodes correctly (USB 2.0 Extension, LPM support bit).
- ETW: no enumeration-failure event; Device Manager has no Code 43.
- Regression: plug and unplug 20 times each on Windows 10/11, Linux, and macOS.

## Sources

- Microsoft USB Blog: Why does my USB device work on Windows 8.0 but fail on Windows 8.1 with code 43? <https://techcommunity.microsoft.com/blog/microsoftusbblog/why-does-my-usb-device-work-on-windows-8-0-but-fail-on-windows-8-1-with-code-43/270819>
- Microsoft Learn: Case Study – Troubleshooting an Unknown USB Device (ETW capture steps, USB\UNKNOWN, Code 43/28) <https://learn.microsoft.com/windows-hardware/drivers/usbcon/case-study--troubleshooting-an-unknown-usb-device-by-using-etw-and-netmon>
- Microsoft Learn: Device Manager error messages (Code 43) <https://learn.microsoft.com/windows-hardware/drivers/install/device-manager-error-messages>
- USB 2.0 LPM ECN (BOS, USB 2.0 Extension descriptor); USB 3.2 specification §9.6.2 (BOS descriptor structure)
- Linux 6.12.117 `drivers/usb/core/hub.c` (`hub_port_init` reads BOS only when `bcdUSB >= 0x0201`), `config.c` (the notice in `usb_get_bos_descriptor`), `message.c` (`usb_get_descriptor` tries at most 3 times)
- Uwe Sieber, USB Device Tree Viewer <https://www.uwe-sieber.de/usbtreeview_e.html>
- Microsoft OS 2.0 Descriptors Specification <https://learn.microsoft.com/windows-hardware/drivers/usbcon/microsoft-os-2-0-descriptors-specification>
