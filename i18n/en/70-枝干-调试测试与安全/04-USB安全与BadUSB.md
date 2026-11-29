---
title: "USB Security and BadUSB"
layer: 枝干/调试测试与安全
doc-path: 70-枝干-调试测试与安全/04-USB安全与BadUSB.md
---
# USB Security and BadUSB

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → leaf
> ⬆️ Back: [../10-树干-USB核心/01-概述与版本演进.md](../10-树干-USB核心/01-概述与版本演进.md)

USB's security model rests on one assumption: **the device is a harmless peripheral, and the host is a trusted referee**. BadUSB-class attacks show that this assumption can be overturned as a whole — the protocol does not verify device firmware, and the host takes the descriptors at their word.

> ⚠️ **Legal-boundary statement**: every technical point in this article is only for understanding from a defensive point of view and for authorized security testing. Performing HID injection, firmware reprogramming, and similar operations on an unauthorized device is illegal in most jurisdictions. A penetration test must have written authorization and a defined scope.

## 1. Threat model: the collapse of "the host trusts the device"

USB enumeration only answers "what are you" (descriptors). It never answers "are you really running the firmware you claim":

```mermaid
flowchart LR
    D["Inserted USB device"] -->|"descriptor: HID keyboard"| OS["Operating system"]
    OS -->|"auto-bind hid class driver"| K["Keyboard input channel<br/>(no confirmation required)"]
    OS -->|"descriptor: RNDIS NIC"| N["Network stack takes over<br/>(can change routes / DNS)"]
    OS -->|"descriptor: serial port"| S["COM / tty device<br/>(consumed automatically by trusted tools)"]
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    classDef error fill:#fff1f2,stroke:#e11d48,color:#881337,stroke-dasharray:4 3
    class OS os
    class D device
    class K,N,S error
```

Three amplifying effects:

1. **Class drivers bind automatically**: HID / NIC / storage drivers load with zero interaction;
2. **HID input is unauthenticated**: the operating system fully trusts "keyboard" input and can execute an arbitrary command sequence directly;
3. **Firmware is invisible**: the OS sees descriptors, not firmware, and cannot tell whether a USB drive has been reprogrammed.

## 2. BadUSB historical thread

| Time | Event | Significance |
|---|---|---|
| 2010+ | Hak5 **Rubber Ducky** commercialized | Turned "HID injection" into a standard penetration-test tool, with the **Ducky Script** language |
| 2014 | Karsten Nohl and Jakob Lell published **BadUSB** research at Black Hat (Berlin SRLabs / security research lab) | Showed that a USB-drive controller (such as the Phison PS2251 series) can have its **firmware reprogrammed** so it enumerates as a keyboard or any other device, and that ordinary format / antivirus cannot clear it |
| 2016+ | Derivative hardware such as Bash Bunny and O.MG cables | Attack platforms: multi-form disguise (NIC / serial / HID), wireless remote control |
| To date | Real attack cases (finance, government drop attacks) | Moved from proof of concept to in-the-wild use, pushing zero-trust peripheral control |

**Principle-level understanding of Phison controller reprogramming** (defensive overview only): most low-cost USB-drive controller firmware lives in on-chip flash. Vendor-private flashing tools / firmware-update interfaces lack signature checks, so an attacker can use that channel to write modified firmware and make the same physical device switch among "storage device / keyboard / NIC" on demand. The defensive point follows: **you cannot judge a device's real identity from descriptors → you must rely on peripheral admission and an allowlist, not on "it looks like a USB drive"**. Building attack firmware is outside the scope of this article.

## 3. Ducky Script example (teaching demonstration)

Legitimate educational use: show the shape of HID injection (open Notepad and type a warning). **Run it on your own test machine**.

```
REM Teaching demo: show only the shape of keyboard injection
DELAY 2000
GUI r
STRING notepad
ENTER
DELAY 800
STRING Demo text: this machine's peripheral policy needs a check!
ENTER
```

Elements: `DELAY` waits for the system to be ready → `GUI r` (Win+R) → type a command → Enter. A real attack replaces "type text" with a command sequence that downloads and executes, adds a user, or changes policy. What the defensive view must understand is: **the speed and human-like timing are extremely strong, manual interception is almost impossible, and control must sit at the device layer**.

## 4. Attack-surface classification

| Attack surface | Mechanism | Typical scenario / concept | Primary defense |
|---|---|---|---|
| **HID injection** | Impersonate a keyboard / mouse and inject keystrokes without authentication | Rubber Ducky, Bash Bunny | Device allowlist, HID count / type control |
| **Disguised NIC** | Enumerate as an RNDIS/ECM Ethernet adapter; the host goes online automatically | Malicious DHCP/DNS hijack-framework concept: take over resolution traffic for a man-in-the-middle | Network side: disable automatic new NICs, force VPN |
| **Disguised serial port** | Enumerate CDC-ACM and exploit the habit that "a serial port is an operations channel" | Local privilege-escalation scenario against embedded / industrial hosts (a trusted tool auto-connects to the serial port and runs privileged commands) | Serial-tool allowlist, device admission |
| **DMA attack** | Reach memory directly through Thunderbolt/PCIe, bypassing the OS | Thunderspy-class research: read and modify memory, extract keys | **Kernel DMA Protection** + IOMMU/VT-d, Thunderbolt security level |
| **PD voltage attack** | A malicious source/sink violates the PD state machine: over-voltage / over-current | Burn the powered device | PD-certified devices, products with OVP |
| **Cable implant** | A wireless module and a tiny MCU embedded in the cable | O.MG cable concept: ordinary appearance, remote HID injection | Physical audit, cable intake control, Wi-Fi monitoring |

Addition: **Juice Jacking** (data theft at a charging station) belongs to the data-line attack surface. Use a charge-only cable / data blocker on public charge ports (see the defense section).

## 5. Why firmware-level attacks are hard to detect

- **OS blind spot**: the driver stack works at the descriptor layer; firmware integrity is not verified at any protocol step;
- **No firmware-signature ecosystem**: consumer USB peripherals rarely do Secure Boot;
- **Persistence and re-infection**: a reprogrammed device infects again after it is moved to another computer — "formatting the USB drive" only clears the data partition and does not touch controller firmware;
- **Indistinguishable appearance**: a malicious device looks exactly like the genuine product.

Conclusion: single-machine software defense (antivirus) is basically ineffective against this class of attack. Defense must sit at the **admission-control** layer.

## 6. Defense system

### 6.1 USBGuard (Linux device-level allowlist)

USBGuard implements "decide on insertion" on top of udev/netlink. The rule language matches device attributes. Default deny is the core idea:

```
# /etc/usbguard/rules.conf  — first match from the top wins; a trailing block is recommended

# 1) Allow the internal root hub
allow id 1d6b:0002 name "xHCI Root Hub"

# 2) Allow a numbered employee keyboard/mouse (interface-level constraint: HID boot keyboard/mouse only)
allow id 046d:c52b serial "12345678" name "USB Receiver" \
     with-interface { 03:01:01 03:01:02 }

# 3) Allow a company-purchased batch of USB drives
allow id 0781:55a3 serial "AA0102030405" with-interface 08:06:50

# 4) Fallback: reject everything else
block
```

Companion commands: `usbguard list-devices` (see the decision state), `usbguard allow-device <id>` (temporary allow), `usbguard watch` (live listen). Policy can be pushed from a central management endpoint.

### 6.2 Windows Group Policy device-installation restrictions

Path: `Computer Configuration → Administrative Templates → System → Device Installation → Device Installation Restrictions`:

- **"Prevent installation of devices not described by other policy settings"** = the master switch for default deny;
- **"Allow installation of devices that match any of these device IDs"** = the allowlist (as precise as the hardware ID `USB\VID_046D&PID_C52B`, or allow a whole class by setup class `{36fc9e60-...}` (USB) / `{4d36e96b-...}` (HID));
- Combined with registry `Start=4` to disable the removable-storage class driver, or the equivalent Intune/MDM policy for scaled rollout;
- Effect: a device outside the allowlist is rejected on insertion (Device Manager code 28 / policy block), and HID injection has no driver to bind.

### 6.3 macOS

- There is natively **no** device-installation allowlist by VID/PID; an MDM configuration profile can restrict removable-media mounting and restrict loading of `kext` / `DriverKit` drivers;
- The application layer is closed by **sandbox entitlements**: `com.apple.security.device.usb` controls which apps can access USB;
- A high-security environment implements peripheral admission with Apple Silicon startup security policy plus a third-party DEXT filter driver.

### 6.4 Linux udev policy (lightweight alternative)

```
# Allow only the plugdev group to read one known dongle; reject every other device of this VID
SUBSYSTEM=="usb", ATTRS{idVendor}=="1234", ATTRS{idProduct}=="5678", GROUP="plugdev", MODE="0660"
SUBSYSTEM=="usb", ATTRS{idVendor}=="1234", MODE="0000"
```

### 6.5 Organization-level and physical-layer controls

| Measure | Description |
|---|---|
| **Data blocker (USB condom)** | Physically disconnects D+/D− and leaves only VBUS/GND — standard equipment for public charge ports |
| Charge-only cable policy | High-risk roles use 2-conductor charge cables uniformly |
| Physical port lockout | Port locks, seals, BIOS disable of unused controllers |
| **NAC / peripheral admission** | EDR device-control module (approve by VID/PID/serial/class), linked with access-switch policy |
| Printer / scanner peripheral gateway | Peripherals attach through a protocol gateway; the host does not connect to USB directly |

## 7. Audit and forensics

- **Windows**: Event Viewer `Microsoft-Windows-Kernel-PnP` (device-configuration events), `DriverFrameworks-UserMode` logs; device history is available from the registry `SYSTEM\CurrentControlSet\Enum\USB` and `USBSTOR` (a forensics classic: who plugged in which USB drive, serial number, and time);
- **Linux**: udev events in journalctl (`udevadm monitor` live); usbmon traffic is **not persistent** (an in-memory ring buffer, gone on reboot) → when retention is required, feed USBPcap/usbmon output or USBGuard logs into a **SIEM** (osquery's `usb_devices` table is a common collection surface);
- **Forensics point**: HID injection leaves no file trace. The only clues are the device-enumeration record and the keystroke results inside the time window — the retention level of device-enumeration logs should be higher than that of ordinary peripherals.

## Related nodes

- [../60-枝干-主机侧与实现/02-操作系统USB支持.md](../60-枝干-主机侧与实现/02-操作系统USB支持.md): driver-binding mechanisms on each platform (where the attack lands)
- [../60-枝干-主机侧与实现/04-libusb与用户态访问.md](../60-枝干-主机侧与实现/04-libusb与用户态访问.md): userspace access shares ancestry with attack tools
- [../10-树干-USB核心/08-枚举流程与标准请求.md](../10-树干-USB核心/08-枚举流程与标准请求.md): why enumeration cannot verify firmware
- [01 Protocol Analyzers and Capture](01-协议分析仪与抓包.md): how to observe malicious-device behavior
- [../10-树干-USB核心/09-集线器与连接管理.md](../10-树干-USB核心/09-集线器与连接管理.md): the low-level source of insertion events
