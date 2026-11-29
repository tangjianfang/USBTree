---
title: "Case: BLE HOGP Keyboard Paired but No Input (Report Map Too Long)"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/16-案例-BLE-HOGP配对与ReportMap.md
---
# Case: BLE HOGP Keyboard Paired but No Input (Report Map Too Long)

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [case 16]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Concepts: [HOGP](../../50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) · [ATT and GATT](../../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md) · [SMP Security and Pairing](../../50-枝干-无线关联/BLE-低功耗蓝牙/06-SMP安全与配对.md) · [HID across transports](../../20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md)

> 📌 **Data on this page**: the btmon and air records are a 🧪 **example** (this repository has no BLE keyboard or nRF Sniffer hardware). The method of checking the report descriptor itself can be ✅ **measured**: a full USB-side reproduction of "one missing End Collection → Linux refuses to create the HID device" is in [06 §9](06-软件抓包工具实操.md), and a real `hid-decode` output is in [06 §6](06-软件抓包工具实操.md). The failure after a Report Map is truncated is the same class (the parser finds an unbalanced collection at the end of the descriptor).

## 1. Principle

- **HOGP v1.1 §7 security requirements**: an HID device must be in Bondable mode. Characteristic **read, write, and notify of the HID Service all require an encrypted link**. The host must perform bonding. After reconnect the host should encrypt as early as possible.
- **HID Service 1.1 §2.6.1**: the Report Map characteristic (UUID 0x2A4B) is read with the GATT Read Characteristic Value or Read Long Characteristic Value sub-procedure, with a **length ceiling of 512 bytes**. This matches the ATT attribute-value ceiling in the Bluetooth core specification (Core 6.0 Vol 3 Part F §3.2.9: "The maximum length of an attribute value shall be 512 octets").
- **Read Long Characteristic Value**: first ATT_READ_REQ, which returns at most ATT_MTU−1 bytes. If that is not enough, continue with ATT_READ_BLOB_REQ (with an offset) until a response shorter than ATT_MTU−1 comes back.
- After the host has the Report Map it parses it as an HID report descriptor. Linux `hid-core.c` reports `unbalanced collection at end of report description` when a collection is unbalanced. If parsing fails, no input device is created.

**Division of tools**: the host-side HCI log (Linux `btmon`) sees ATT **already decrypted**. An air sniffer (nRF Sniffer, Ellisys Bluetooth Tracker) sees timing, channels, and retransmissions, but after encryption a key is required to recover the contents.

## 2. Architecture

```mermaid
sequenceDiagram
    participant H as Host (Central)
    participant K as Keyboard (Peripheral, HID Service 0x1812)
    H->>K: CONNECT_IND (the sniffer must see it to follow the connection)
    H->>K: Pairing / bonding (SMP) → link encryption
    H->>K: ATT_EXCHANGE_MTU (247)
    H->>K: ATT_READ_REQ Report Map (0x2A4B)
    K-->>H: 246 bytes
    H->>K: ATT_READ_BLOB_REQ offset=246 / 492
    K-->>H: 246 / 20 bytes (512 total)
    Note over H: Report-descriptor parse fails<br/>(the trailing End Collection was cut off)
    Note over H: Input Report notification is not enabled → no input
```

## 3. Where it applies

- A BLE HID device is "connected / paired" but cannot provide input, or some functions (media keys, a vendor configuration channel) do not work.
- When a report descriptor is ported from USB HID to HOGP (USB has no 512-byte limit; wDescriptorLength is 16 bits).

## 4. Limits

- nRF Sniffer follows only one connection at a time, and it must capture CONNECT_IND. After link encryption a key (such as the LTK of LE Secure Connections) is required to decode ATT contents. Ellisys Bluetooth Tracker captures all 40 channels concurrently and does not need to "follow", but it still needs a key to decrypt.
- How to obtain an HCI log differs on Windows and macOS. This page gives only the Linux btmon method.

## 5. Hands-on case

### 5.1 Symptom

A new dual-mode keyboard firmware added a vendor configuration report matching the USB version (a 64-byte Feature report ×2) to HOGP. The Report Map grew from 380 bytes to 540 bytes. After the upgrade, both Windows and Linux show connected, but there is no input at all. USB wired mode is normal.

### 5.2 Tool and why

1. **Linux btmon** (host-side HCI log): look at the decrypted GATT procedure and confirm the length actually read for the Report Map;
2. **nRF Sniffer** (nRF52840 Dongle): confirm there is no abnormal disconnect on the air, and confirm when encryption was established;
3. **hid-decode** (hid-tools): parse the bytes that were read as a report descriptor and confirm where it is damaged.

### 5.3 Capture setup

```bash
sudo btmon -w hogp.btsnoop            # start recording first
bluetoothctl                          # remove <addr>, then pair/connect again to reproduce the full flow
# Sniff: in Wireshark select the nRF Sniffer interface, pick the target during advertising, then have the host start the connection
```

### 5.4 Annotated capture

> 🧪 **Example** (btmon, constructed for teaching, field format simplified)

```text
< ACL  ATT: Exchange MTU Request (0x02)   Client RX MTU: 247
> ACL  ATT: Exchange MTU Response (0x03)  Server RX MTU: 247
< ACL  ATT: Read Request (0x0a)           Handle: 0x001c          ← Report Map 0x2A4B
> ACL  ATT: Read Response (0x0b)          len 246
< ACL  ATT: Read Blob Request (0x0c)      Handle: 0x001c  Offset: 246
> ACL  ATT: Read Blob Response (0x0d)     len 246
< ACL  ATT: Read Blob Request (0x0c)      Handle: 0x001c  Offset: 492
> ACL  ATT: Read Blob Response (0x0d)     len 20                  ← 512 in total; short response → read ends
```

```text
$ dmesg | tail -2
hid-generic 0005:1209:0001.0007: unbalanced collection at end of report description
hid-generic 0005:1209:0001.0007: probe with driver hid-generic failed with error -22
```

(The second line is illustrative. The exact error text follows the kernel version.)

> 🧪 **Example** (nRF Sniffer, constructed for teaching)

```text
No.  Time      Info
 41  0.000000  CONNECT_IND
 57  0.211     LL_ENC_REQ / LL_ENC_RSP / LL_START_ENC_REQ    → ATT after this is encrypted PDUs (undecryptable without the LTK)
...  no LL_TERMINATE_IND; the connection stays up               → the air is fine; the problem is the content
```

### 5.5 Root cause

The Report Map of 540 bytes exceeds the 512-byte ceiling of HID Service / ATT. The protocol stack truncated the attribute to 512 when it was registered (with no error). The last 28 bytes (including the second vendor Feature report and the trailing End Collection `C0`) were lost. The host's parse failed, it did not enable Input Report notification, and the keyboard produced no input.

### 5.6 Fix

- Compress the Report Map: make the vendor configuration report a single one, or use a tighter Item encoding (merge Main items with the same Report Size/Count, drop repeated Usage Pages);
- Or move the vendor configuration channel out of the HID Service into a custom GATT service (not subject to the HID Report Map limit);
- Add a build-time check: a Report Map longer than 512 fails the build outright.

### 5.7 Verification

- btmon: the total length read for the Report Map equals the descriptor's actual length (< 512). The host then writes each Input Report's CCCD (0x2902) to `01 00`, and Handle Value Notification appears;
- `hid-decode` parses with no error. Linux creates an input device. Input is normal on Windows/macOS;
- Disconnect and reconnect: the host encrypts early (HOGP §7), and the first key is not lost.

## Sources

- Bluetooth SIG: HID over GATT Profile v1.1 (2025-08-05) §7 Security requirements; HID Service v1.1 §2.6 / §2.6.1 (Report Map ≤ 512 octets)
- Bluetooth Core Specification 6.0 Vol 3 Part F §3.2.9 (attribute value maximum 512 octets), §3.4.4 (Read / Read Blob)
- Linux `drivers/hid/hid-core.c` (`unbalanced collection at end of report description`) <https://github.com/torvalds/linux/blob/master/drivers/hid/hid-core.c>
- BlueZ btmon <https://github.com/bluez/bluez>; hid-tools <https://gitlab.freedesktop.org/libevdev/hid-tools>
- Nordic nRF Sniffer for Bluetooth LE <https://www.nordicsemi.com/Products/Development-tools/nRF-Sniffer-for-Bluetooth-LE>; Ellisys Bluetooth Tracker <https://www.ellisys.com/products/btr1/technical.php>
