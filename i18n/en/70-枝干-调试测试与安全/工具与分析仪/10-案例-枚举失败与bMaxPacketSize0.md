---
title: "Case: Enumeration Failure and a bMaxPacketSize0 Mismatch"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/10-案例-枚举失败与bMaxPacketSize0.md
---
# Case: Enumeration Failure and a bMaxPacketSize0 Mismatch

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [case 10]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Concepts: [Enumeration Flow and Standard Requests](../../10-树干-USB核心/08-枚举流程与标准请求.md) · [Descriptors in Detail](../../10-树干-USB核心/07-描述符详解.md) · Handbook: [Enumeration-Failure Troubleshooting Handbook](../02-枚举失败排查手册.md) · Data: [09 Hands-on Capture Data Set and Reproduction Lab](09-实战抓包数据集与复现实验室.md)

> 📌 **Data on this page**: the dmesg, usbmon, and Wireshark screenshots in §5 are all ✅ **measured** — reproduced on a real Linux 6.12 host stack with Raw Gadget, deliberately making the device "return only 8 bytes". The captures can be downloaded: [fault](../../site/public/data/ut-enum-short8-emsgsize.pcapng), [after the fix](../../site/public/data/ut-enum-ok-hid-mouse.pcapng), [variant bMaxPacketSize0=7](../../site/public/data/ut-enum-bmaxpacketsize0-7.pcapng). On-wire packet length (§5.6) is visible only to a hardware analyzer, and is shown with a 📦 Packetry real-hardware sample.

## 1. Principle

Before the host knows the maximum packet size of endpoint 0, it has to "guess" a value and use it to read the device descriptor:

- **Windows** (Microsoft USB blog "How does USB stack enumerate a device?"): at address 0 it sends the first GET_DESCRIPTOR(Device), length 64 (8 for a low-speed device). As long as at least 8 bytes come back, it ignores the error and takes `bMaxPacketSize0` from byte 8. Then SET_ADDRESS, then it reads the full 18 bytes and checks `bLength ≥ 18` and `bDescriptorType == 1`. Any step that fails is retried at most 3 times; otherwise it reports Unknown Device.
- **Linux** (`drivers/usb/core/hub.c`, v6.12): the new scheme first sends a 64-byte read (`GET_DESCRIPTOR_BUFSIZE 64`). `get_bMaxPacketSize0()` accepts only 8/16/32/64 (and 9 for SS) and `bDescriptorType == 1`; **otherwise it returns `-EPROTO`** and prints `device descriptor read/64, error -71`. After two rounds fail it falls back to the old scheme (read 8 bytes first, printing `read/8`). After a legal value is obtained it does SET_ADDRESS, then uses `usb_get_device_descriptor()` to read 18 bytes. **Fewer than 18 bytes returns `-EMSGSIZE`**, printing `device descriptor read/all, error -90`. `Invalid ep0 maxpacket: %d` appears only later, in the branch "the value changed after reset / an SS device has the wrong value".

The key point: **the host uses `bMaxPacketSize0` to decide whether the data stage has ended** — a packet shorter than the maximum packet size (a short packet) means the transfer is finished (USB 2.0 §5.5.3).

## 2. Architecture diagram

```mermaid
sequenceDiagram
    autonumber
    box rgba(219,234,254,0.45) Host Linux 6.12
    participant H as hub driver
    end
    box rgba(243,232,255,0.45) Device
    participant D as EP0 actual FIFO, 8 bytes
    end
    H->>D: GET_DESCRIPTOR Device address 0 wLength=64
    D-->>H: 8 bytes 12 01 00 02 00 00 00 40
    Note over H: 8 < 64 is treated as a short packet, transfer ends<br/>bMaxPacketSize0=0x40 is legal
    H->>D: SET_ADDRESS n
    H->>D: GET_DESCRIPTOR Device wLength=18
    D-->>H: still only 8 bytes
    Note over H,D: 8 < 18 → -EMSGSIZE<br/>device descriptor read/all, error -90
```

## 3. Where it applies

- After porting a USB stack to a new MCU, changing the USB IP, or changing the endpoint FIFO allocation, the device "does not enumerate at all".
- The same firmware works on one host and fails on another (the host's first read length and retry policy differ).

## 4. Limits

- A software capture (usbmon/USBPcap) can see only "8 bytes came back". It cannot see how many packets the device actually sent. A protocol analyzer is needed to confirm **the length of every DATA packet on the wire**.
- This case covers only "the descriptor value does not match the hardware". A failure at the address stage (`device not accepting address`) is usually an electrical problem or a timing problem after reset. See [11](11-案例-高速握手失败回落全速.md) and [19](19-案例-线缆信号完整性与CRC错误.md).

## 5. Hands-on case

### 5.1 Symptom (✅ measured)

A full-speed HID device (VID `1209` / PID `0001`, a pid.codes test ID). The device descriptor writes `bMaxPacketSize0 = 64`, but EP0 sends only 8 bytes each time — the equivalent of "a new MCU's EP0 buffer register defaults to 8 bytes, and the port did not change it". After it is plugged into Linux:

![Linux 6.12 measured: device descriptor read/all, error -90, and the matching usbmon lines](../../site/public/img/tools/term-enum-short8.webp)

*✅ Measured · environment: Debian 13 guest, Linux 6.12.117, dummy_hcd + Raw Gadget ([tools/usblab](../../tools/usblab/README.md)) · raw log [faults-short8.dmesg.txt](../../tools/usblab/logs/faults-short8.dmesg.txt)*

The same kind of problem on Windows: Device Manager shows "Unknown USB Device (Device Descriptor Request Failed)", problem code 43, a device ID shaped like `USB\VID_0000&PID_0002`, hardware ID `USB\DEVICE_DESCRIPTOR_FAILURE`, and port `ConnectionStatus = DeviceFailedEnumeration` — see the official UsbTreeView screenshot cited in [13](13-案例-Windows代码43与描述符请求失败.md).

### 5.2 Tools and why

| Step | Tool | Why |
|---|---|---|
| 1 | `dmesg` | Zero cost. The error code says directly which step it stuck on: `-90` length short, `-71` illegal value / protocol error, `-110` timeout |
| 2 | usbmon (text or Wireshark) | See how much the host requested and how many bytes actually arrived |
| 3 | A USB 2.0 protocol analyzer (Beagle USB 12/480, Ellisys EX200, Mercury T2, Cynthion) | The only way to prove "every DATA packet from the device was only 8 bytes" |

### 5.3 Capture setup

```bash
sudo modprobe usbmon
lsusb -t                                   # find the bus the device is on (Bus 001 in this example)
sudo dumpcap -i usbmon1 -w enum.pcapng &   # start the capture first, then plug the device in
sudo cat /sys/kernel/debug/usb/usbmon/1u   # text interface: a quick look
```

Wireshark display filter: `usb.transfer_type == 0x02 && usb.device_address != 1` (control transfers only, drop the root hub). Note: on a real xHCI host, SET_ADDRESS is completed by the controller's Address Device command and usbmon does not see it. This experiment uses dummy_hcd, so `s 00 05` is visible.

### 5.4 Field-by-field analysis (✅ measured capture)

The field table exported from [ut-enum-short8-emsgsize.pcapng](../../site/public/data/ut-enum-short8-emsgsize.pcapng) with the filter above (`tshark -T fields -e frame.number -e usb.urb_type -e usb.device_address -e usb.setup.wLength -e usb.urb_len -e usb.urb_status`):

| Frame | Direction | Address | Request | wLength | Actual length | Status | Reading |
|---|---|---|---|---|---|---|---|
| 26 | S | 0 | GET_DESCRIPTOR(Device) | 64 | — | -115 (in progress) | First read of the new scheme, buffered as 64 bytes |
| 27 | C | 0 | | | **8** | 0 | 8 < 64 → short packet ends it; `bMaxPacketSize0=0x40` is legal and passes |
| 36/37 | S/C | 0→3 | SET_ADDRESS(3) | 0 | 0 | 0 | Address stage succeeds |
| 38 | S | 3 | GET_DESCRIPTOR(Device) | 18 | — | -115 | At the new address, the full 18 bytes are required |
| 39 | C | 3 | | | **8** | 0 | **The URB itself succeeds**, but 8 < 18 → the hub driver decides `-EMSGSIZE` |
| 50… | | | | | | | Attempts 2–4 (including one port power-cycle restart) are identical → `unable to enumerate` |

Byte by byte, the 8 bytes of data in frame 27 (USB 2.0 Table 9-8):

| Offset | Value | Field | Judgment |
|---|---|---|---|
| 0 | `0x12` | bLength = 18 | The device **claims** there are 18 bytes |
| 1 | `0x01` | bDescriptorType = DEVICE | Correct |
| 2–3 | `0x0200` | bcdUSB = 2.00 | Correct |
| 4–6 | `00 00 00` | Class/SubClass/Protocol | Class defined at the interface level |
| 7 | `0x40` | **bMaxPacketSize0 = 64** | A legal value (§9.6.1), but it does not match the hardware's actual packet length of 8 |

![Wireshark 4.6.10 measured: frame 27's device descriptor is only 8 bytes and is marked Malformed](../../site/public/img/tools/ws-enum-short8.webp)

*✅ Measured screenshot · Wireshark 4.6.10 opening ut-enum-short8-emsgsize.pcapng, frame 27. Wireshark decodes according to bLength=18, runs past the end after 8 bytes, and marks `[Malformed Packet]` — the typical look of "a truncated descriptor".*

**Reading**: the device descriptor declares an EP0 maximum packet size of 64, but it gives only 8 bytes each time. On the first read (wLength=64) the 8 bytes happen to end the transfer "legally" as a short packet. On the second read of 18 bytes the host still gets only 8 bytes, so `-EMSGSIZE` (`-90`).

### 5.5 Variant: bMaxPacketSize0 itself is illegal (✅ measured)

Change byte 8 of the descriptor to `0x07` ([ut-enum-bmaxpacketsize0-7.pcapng](../../site/public/data/ut-enum-bmaxpacketsize0-7.pcapng)): the device returns a full 18 bytes every time, and the URB status is also 0, but Linux 6.12 gives up on the **first read**:

![Linux 6.12 measured: with bMaxPacketSize0=7, device descriptor read/64, error -71](../../site/public/img/tools/term-enum-badmps.webp)

Against the source: the `switch (buf->bMaxPacketSize0)` in `get_bMaxPacketSize0()` has only `case 8: case 16: case 32: case 64: case 9:`. Any other value sets `rc = -EPROTO`. So when you see `read/64, error -71` while the URB status in usbmon is 0, check byte 8 first. **The two error codes correspond to two kinds of root cause**: `-71` is "the value is illegal", and `-90` is "the value is legal but not enough bytes were actually given".

### 5.6 The on-wire view: what an analyzer sees (📦 official sample + vendor screenshot)

usbmon only tells you "8 bytes were received". An analyzer can see every transaction: the host sends an IN token → the device returns DATA1 (some number of bytes) → the host ACKs, plus a run of NAKs when the device is not ready. The figure below is Packetry 0.5.0 opening the Packetry project's real-hardware sample [packetry-bad-descriptor-length.pcap](../../site/public/data/packetry-bad-descriptor-length.pcap): the host reads a 255-byte configuration descriptor, every DATA packet from the device is 64 bytes, with a large number of NAKs in between, and **the packet length at the transaction layer is obvious at a glance**:

![Packetry 0.5.0: the Hierarchical view expands "Getting configuration descriptor", with the data length and NAKs of each IN transaction](../../site/public/img/tools/packetry-bad-descriptor-length.webp)

*✅ Screenshot from this repository (Packetry 0.5.0 window) · 📦 data from Packetry tests/bad-descriptor-length (BSD 3-Clause). What this case's fault looks like on an analyzer: the data stage of GET_DESCRIPTOR(Device, 18) has only one `DATA1 8 B` and then enters the status stage; after the fix it is one 18-byte DATA1 (18 < 64, a short packet ends it normally).*

A commercial analyzer's enumeration view lists this process directly as a "request—result" table, for example the Enumeration tab of Total Phase Data Center:

![The Enumeration tab of Total Phase Beagle USB 480 + Data Center (official screenshot)](../../site/public/img/tools/vendor-tp-beagle480-enumeration-tab.webp)

*Source: <https://www.totalphase.com/products/beagle-usb480/>, captured 2026-11*

### 5.7 Root cause

The USB peripheral's EP0 buffer-size register on the new MCU defaults to 8 bytes, and the port did not change it. The protocol stack's device-descriptor template still writes `bMaxPacketSize0 = 64`.

### 5.8 Fix

Pick one of the two, and make them agree:

1. Configure the EP0 hardware buffer as 64 bytes (64 is recommended at FS, and it reduces the number of control-transfer packets); or
2. Change the descriptor to `bMaxPacketSize0 = 8`.

### 5.9 Verification (✅ measured)

The same device after the fix ([ut-enum-ok-hid-mouse.pcapng](../../site/public/data/ut-enum-ok-hid-mouse.pcapng)): frame 39 returns a full 18 bytes, and then the configuration descriptor (9 → 34 bytes), strings, SET_CONFIGURATION, SET_IDLE, and the HID report descriptor (50 bytes) succeed in order. hid-generic creates `input4` and `hidraw0`.

![Wireshark 4.6.10 measured: after the fix, frame 39's device descriptor is a complete 18 bytes](../../site/public/img/tools/ws-enum-ok-device.webp)

![usb-devices and sysfs measured: Spd=12, MxPS=64, Ivl=1ms](../../site/public/img/tools/term-ok-usb-devices.webp)

Verification checklist:

- `dmesg` shows `New USB device found, idVendor=1209, idProduct=0001`, and there is no `read/all` or `read/64` error.
- `cat /sys/bus/usb/devices/1-1/bMaxPacketSize0` is `64`.
- Analyzer: the data stage of GET_DESCRIPTOR(Device, 18) is one 18-byte packet. When the configuration descriptor has `wTotalLength > 64`, it should be several 64-byte packets plus one short packet. When it is an exact multiple of 64, see whether the device appends a zero-length packet when one is required.
- Windows: UsbTreeView shows `bMaxPacketSize0: 0x40`, and the device is no longer `USB\DEVICE_DESCRIPTOR_FAILURE`.

## Sources

- USB 2.0 specification §5.5.3 (control-transfer data stage and short packets), §9.6.1 and Table 9-8 (device descriptor; bMaxPacketSize0 can only be 8/16/32/64)
- Linux v6.12.117 `drivers/usb/core/hub.c` (`get_bMaxPacketSize0` returns `-EPROTO`; the `read/64`, `read/8`, and `read/all` prints in `hub_port_init`; `GET_DESCRIPTOR_BUFSIZE`) <https://github.com/gregkh/linux/blob/v6.12.117/drivers/usb/core/hub.c>; `drivers/usb/core/message.c` (`usb_get_device_descriptor` returns `-EMSGSIZE`)
- Linux kernel documentation: USB error codes <https://docs.kernel.org/driver-api/usb/error-codes.html>; usbmon <https://docs.kernel.org/usb/usbmon.html>; Raw Gadget <https://docs.kernel.org/usb/raw-gadget.html>
- Microsoft USB Blog: How does USB stack enumerate a device? <https://techcommunity.microsoft.com/blog/microsoftusbblog/how-does-usb-stack-enumerate-a-device/270685>
- Microsoft Learn: Case Study – Troubleshooting an Unknown USB Device <https://learn.microsoft.com/windows-hardware/drivers/usbcon/case-study--troubleshooting-an-unknown-usb-device-by-using-etw-and-netmon>
- Packetry <https://github.com/greatscottgadgets/packetry>; Total Phase Beagle USB 480 <https://www.totalphase.com/products/beagle-usb480/>
