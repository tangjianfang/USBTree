---
title: "AI Wearables, Voice Remotes, and USB Security for AI Devices"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/10-AI可穿戴语音遥控与AI设备USB安全.md
---
# AI Wearables, Voice Remotes, and USB Security for AI Devices

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part B · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Prerequisite: [HOGP: HID over GATT](../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) · [USB security and BadUSB](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md)

AI rings, AI glasses, AI pins, remotes with a voice key — these devices use BLE day to day, and USB-C for charging, debug, and updates. They sit close to the old USB/HID trade, and they carry USB's old security problems into a new setting.

<!-- overview -->
**Structure of this article at a glance (mind map)**

```mermaid
mindmap
  root(("AI wearables,<br/>voice remotes, and USB<br/>security of AI devices"))
    The protocol puzzle of AI<br/>wearables and voice remotes
    BadUSB has not gone<br/>out of date in the AI era
    Authorization mechanisms on the host
    USB Type-C<br/>Authentication
    A USB security checklist for AI devices
```

## 1. The protocol puzzle of AI wearables and voice remotes

**[Fact]** HOGP (HID over GATT Profile) lets a BLE device reuse the report descriptors and the Usage system of USB HID. The HID driver on the host side barely has to distinguish the transport (see [HOGP](../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md), [HID across transports: I2C and BLE](../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md)). The Consumer page (0x0C) of the HUT defines Usages such as Voice Command (0xCF) for a voice entry point (see the [HID specification-level appendix](../20-枝干-设备类协议/HID-人机接口设备/12-HID规范级附录.md)).

**[Fact]** HOGP defines only the carriage of HID reports. It does not define an audio channel. The standardized audio on BLE is LE Audio (LC3 codec; see [LE Audio and LC3](../50-枝干-无线关联/BLE-低功耗蓝牙/09-LEAudio与LC3.md)). A product that does not use LE Audio can only send voice over a vendor-defined GATT service.

| Function | Common practice | Standard basis |
|---|---|---|
| Key and voice-key events | An HOGP consumer-control report (for example Voice Command 0xCF) | HOGP + HUT |
| Voice data upstream | LE Audio, or a vendor-defined GATT service | LE Audio is a Bluetooth SIG standard; a custom service has no single specification |
| Charging | USB-C (Type-C current advertisement or PD) | Type-C / USB PD |
| Debug, logs, production test | CDC-ACM or a vendor interface on USB-C | CDC / vendor-defined |
| Firmware update | BLE OTA (a vendor scheme) or USB DFU | DFU 1.1 (on the USB side) |

**[Opinion]** For a peripheral engineer, the hard part of this kind of product is usually not the protocol. It is **the tradeoff between power and latency**: the latency from pressing the voice key until the host starts recording, the connection interval versus battery life, and when to switch from an HID report to an audio stream. The experience you built tuning BLE connection parameters on keyboards and mice (connection interval, slave latency, supervision timeout; see [LLCP control-procedure tables](../50-枝干-无线关联/BLE-低功耗蓝牙/12-LLCP控制过程全表.md)) transfers directly.

## 2. BadUSB has not gone out of date in the AI era

**[Fact]** In 2014 Karsten Nohl and Jakob Lell presented the BadUSB research at Black Hat: by reprogramming a USB flash drive's controller firmware, the device enumerates as a keyboard or any other type, and ordinary formatting and antivirus cannot clear it (see [USB security and BadUSB](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md)). The root is that the host binds a driver automatically from the descriptors, and the USB protocol itself does not verify device firmware.

**[Opinion]** AI devices give this old problem a few new variants:

1. **Composite devices are more common**: it is not rare for an "AI voice recorder / AI camera" to enumerate UAC + UVC + HID + a network adapter (NCM/RNDIS) at the same time. Every extra interface is another driver the host binds automatically, and another attack surface.
2. **Device strings enter a large model's context**: if descriptor strings read by an Agent tool are treated as instructions, that is a prompt-injection path from a physical device into the AI (see [section 4.4 of article 03](03-AI辅助抓包分析与MCP工具.md)).
3. **"AI assistant" class HID devices**: a keyboard or remote with macro keys that can summon an AI with one press is, in essence, a HID device that can inject keystrokes. If its firmware-update channel is unsigned, it is a ready-made BadUSB carrier.

## 3. Authorization mechanisms on the host

**[Fact] Linux USB authorization.** The kernel can set new devices on a bus to be unauthorized by default, and user space then allows them one by one ([kernel documentation · Authorizing USB devices](https://docs.kernel.org/usb/authorization.html)):

```bash
echo 0 > /sys/bus/usb/devices/usb1/authorized_default            # new devices on bus 1 are not authorized by default
echo 1 > /sys/bus/usb/devices/1-2/authorized                      # allow one device
echo 0 > /sys/bus/usb/devices/usb1/interface_authorized_default  # this can also be controlled per interface
```

**[Fact] USBGuard** builds a rule language on top of that, and allows or rejects a device by attributes such as VID:PID, serial number, interface class, and connection port ([usbguard.github.io](https://usbguard.github.io/); rule examples are in [USB security and BadUSB](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md)).

**[Fact] Windows** can restrict device installation with Group Policy, allowing or blocking by device ID, setup class, and similar ([Manage Device Installation with Group Policy](https://learn.microsoft.com/en-us/windows/client-management/client-tools/manage-device-installation-with-group-policy)). DMA from an external PCIe/Thunderbolt device is constrained by Kernel DMA Protection (see [article 08](08-USB4雷电外接GPU与AI设备供电.md)).

**[Experience]** For a composite AI device, authorizing by **interface** fits better than authorizing by device: for example, allow only its UVC and UAC interfaces, and reject its HID and network-adapter interfaces, unless the product really needs them.

## 4. USB Type-C Authentication

**[Fact]** The USB Type-C Authentication specification defines certificate-based **one-way** product authentication: the authentication initiator (usually the host or a PD Sink) can verify whether the responder (a device, a PD supply, a cable) is the vendor and product it claims to be. The points ([USB-IF Authentication](https://usb.org/authentication), [USB-IF program announcement](https://usb.org/sites/default/files/2019-01/USB-IF_USB%20Type-C%20Authentication%20Program%20Press%20Release_FINAL_20181227.pdf), IEC 62680-1-4):

| Item | Contents |
|---|---|
| Nature | An optional specification; the specification provides only the mechanism, and the accept/reject policy is decided by the product or the user |
| Carriage | USB PD messages, or control requests on the USB data bus |
| Cryptography | Certificates X.509v3 (DER encoded), signature ECDSA NIST P-256, hash SHA-256, targeting 128-bit security strength |
| Certificates | Issued on behalf of applicants by the USB-IF certificate authority; the applicant must own its own VID |
| Current version | Rev 1.0 (including ECNs and errata through 2019-01-07) |

**[Opinion]** For an AI edge device and a high-power charging scenario, it can answer "is this charger/cable a certified genuine product," but it cannot answer "has this device's firmware been modified" — that requires the device's own secure boot and signed updates. The two have to be designed together.

## 5. A USB security checklist for AI devices

- [ ] The device exposes only the interfaces the product needs; debug interfaces (CDC, vendor interfaces) are closed in production firmware, or require authentication before they open
- [ ] Firmware update (USB DFU or BLE OTA) verifies a signature, can roll back on failure, and does not accept a downgrade to a vulnerable version
- [ ] String descriptors contain nothing that could be misread as an instruction; host-side tools treat descriptors as data and truncate them
- [ ] The host deploys an authorization policy at interface granularity (Linux `authorized`/USBGuard, Windows device-installation restrictions)
- [ ] An external-PCIe (Thunderbolt/USB4) AI device has IOMMU/Kernel DMA Protection confirmed on
- [ ] High-power supply scenarios assess whether USB Type-C Authentication is necessary
- [ ] Microphone/camera devices provide a physical mute or an indicator the firmware cannot bypass (privacy)

## Related nodes

- [AI-assisted driver/firmware development and fuzzing](04-AI辅助驱动固件开发与模糊测试.md) · [Agent hardware-in-the-loop testing and safety guardrails](05-Agent硬件在环测试与安全护栏.md)
- [Consumer control and multimedia](../20-枝干-设备类协议/HID-人机接口设备/07-消费控制与多媒体.md) · [USB-IF compliance certification](../70-枝干-调试测试与安全/03-USB-IF合规认证.md)
