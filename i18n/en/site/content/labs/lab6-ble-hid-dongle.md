---
title: Lab6 · BLE Dual-Mode Keyboard and Mouse
description: "One HID report descriptor, two channels: a direct BLE HOGP connection and a 2.4G dongle (USB HID). Based on the nRF52840 + nRF Connect SDK official samples, it gives the integration points for the HOGP service, the private ESB link, the dongle bridge, and pairing."
level: 3
---

:::caution[Implementation depth: integration points and a skeleton]
Directory [labs/lab6-ble-hid-dongle](labtree:labs/lab6-ble-hid-dongle) · usb-labs @ `c990292`. The firmware directory contains only [architecture notes.md](labsrc:labs/lab6-ble-hid-dongle/firmware/src/架构说明.md): a skeleton of the key files + integration points, **not a project that can be flashed directly**. A complete project = the NCS official `peripheral_hids_keyboard` + a USB HID sample + the ESB library + the integration points in this document; API names follow the headers of the installed NCS version.
:::

## What it demonstrates

A **dual-mode, three-channel** keyboard of the Logitech K380 / MX Keys kind: channel 1 goes through a 2.4G dongle, and channels 2/3 connect to Bluetooth directly. The core claim is that **the HOGP Report Map (0x2A4B) is the USB HID report descriptor stuffed into GATT unchanged** — so the descriptors of [Lab1](page:labs/lab1-hid-composite) can be 100% shared by both sides.

## Architecture

```mermaid
flowchart TB
  keys["Key matrix / sensors"] --> gen["keyboard.c<br/>build a standard HID report"]
  desc["report_desc.c ★<br/>shared HID report descriptor"] -.-> gen
  gen --> sel{"channel select"}
  sel -- "BLE slot" --> ble["ble_hid.c · HOGP<br/>Report 0x2A4D · Notify"]
  sel -- "dongle" --> ptx["link_2g4.c · ESB PTX"]
  ble --> phone["phone / tablet / PC<br/>system HOGP driver"]
  ptx -- "2.4G private packet" --> prx["dongle: link_2g4.c · ESB PRX"]
  prx --> bridge["bridge.c<br/>private packet → standard report"]
  bridge --> usb["usb_hid.c<br/>USB full-speed interrupt endpoint"]
  desc -.-> usb
  usb --> pc["PC (driverless HID)"]
```

## Key integration points

| Integration point | Contents | Matching concept |
|---|---|---|
| HOGP service registration | Report Map 0x2A4B references the shared descriptor directly; each report is one Report 0x2A4D instance + Report Reference 0x2908 (ID, type 1/2/3); Boot Keyboard/Mouse Input 0x2A22/0x2A33; Protocol Mode 0x2A4E | [HOGP](page:50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT.md) · [ATT and GATT](page:50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md) |
| Battery service | BAS 0x180F, the system tray shows the battery, required for a commercial keyboard | [Full standard UUID table](page:50-枝干-无线关联/BLE-低功耗蓝牙/16-标准UUID全表.md) |
| Send path | A key event → the same function group builds the report as on the USB side → `bt_hids_report_send()` → ATT Notification (opcode 0x1B) | [HID across transports, I²C and BLE](page:20-枝干-设备类协议/HID-人机接口设备/10-HID跨传输I2C与BLE.md) |
| Pairing and the allow list | A pair button, multi-slot bonding, a dongle allow list | [SMP security and pairing](page:50-枝干-无线关联/BLE-低功耗蓝牙/06-SMP安全与配对.md) |
| Report-cadence mapping | USB interrupt-endpoint bInterval ↔ the BLE connection interval is the same “report cadence” mapped onto two physical layers | [Advertising and connection](page:50-枝干-无线关联/BLE-低功耗蓝牙/03-广播与连接.md) |

## Selection conclusion (from the experiment README)

The nRF52840 has full-speed USB built in, so “the same chip can be the keyboard and the dongle”; the USB on ESP32-C6 is only a Serial/JTAG debug port and cannot be a general HID device; ESP32-S3 has USB OTG and can be a single-chip alternative.

## Build and run

Per [firmware/README](labsrc:labs/lab6-ble-hid-dongle/firmware/README.md), install the nRF Connect SDK, start from `peripheral_hids_keyboard` with `west build -b nrf52840dk/nrf52840` (the board name on older NCS is `nrf52840dk_nrf52840`), then add the shared descriptor and the dongle-side project per the architecture notes. Capture HCI on the host: Linux `btmon` ([host/btmon.md](labsrc:labs/lab6-ble-hid-dongle/host/btmon.md)). The frame analysis is a teaching sample reconstructed from the Core Spec: [capture/BLE connection frame analysis.md](labsrc:labs/lab6-ble-hid-dongle/capture/BLE连接帧分析.md).

## Production-test plan

[host/autotest.yaml](labsrc:labs/lab6-ble-hid-dongle/host/autotest.yaml): BLE scan and connect (name prefix `USB-Labs Mouse`) → discover HOGP service 0x1812 → receive 3 HID notifications. The usbtest BLE backend is based on bleak.
