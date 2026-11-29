---
title: Lab1 · HID Composite Device
description: An RP2040 + TinyUSB “keyboard + mouse + consumer control” three-interface HID composite device, with an hidapi host monitor and a production-test plan; descriptors are commented field by field, with 1 kHz interrupt polling.
level: 2
---

:::note[Implementation snapshot]
Directory [labs/lab1-hid-composite](labtree:labs/lab1-hid-composite) · usb-labs @ `c990292` · implementation depth: **complete firmware + host tool**
:::

## What it demonstrates

One USB device, three independent HID interfaces: **Interface 0 keyboard / Interface 1 mouse / Interface 2 consumer control** (volume, play/pause). The reference platform is the Raspberry Pi RP2040 (a USB 1.1 full-speed device), and the firmware stack is the TinyUSB built into pico-sdk. With no custom board, it can run directly on a Raspberry Pi Pico: shorting GP13/14/15 to ground is the three demo keys.

The production category it corresponds to is a 2.4G keyboard-mouse receiver, a game peripheral, a multimedia remote, a KVM/test fixture — once the receiver is plugged into a PC it is a “keyboard + mouse” composite HID. [Lab6](page:labs/lab6-ble-hid-dongle) reuses the report descriptors from here directly.

## Architecture

```mermaid
flowchart LR
  btn["3 keys<br/>GP13/14/15"] --> app["main.c · app_task()<br/>1 kHz main loop"]
  app --> hid["hid_app.c<br/>send wrappers + class callbacks"]
  hid --> tusb["TinyUSB device stack<br/>tud_task()"]
  desc["usb_descriptors.c/.h<br/>device · configuration · HID · report · string"] --> tusb
  tusb -- "EP 0x81 / 0x82 / 0x83<br/>interrupt IN, bInterval=1" --> host["host HID class driver"]
  host --> mon["host/hid_monitor.py<br/>hidapi, decoded by Report ID"]
```

## Key code paths

| File | What it does | Matching concept |
|---|---|---|
| [usb_descriptors.h](labsrc:labs/lab1-hid-composite/firmware/src/usb_descriptors.h#L25-L56) | Demo VID/PID (`0x1234/0x0002`, must be replaced for production), Report ID `0x01/0x02/0x03`, endpoints `0x81/0x82/0x83` | [Descriptors in detail](page:10-树干-USB核心/07-描述符详解.md) |
| [usb_descriptors.c · configuration descriptor](labsrc:labs/lab1-hid-composite/firmware/src/usb_descriptors.c#L88-L127) | Total length 84 bytes = 9 + 25×3; keyboard and mouse declare the boot subclass (usable under BIOS), consumer-control protocol = 0; all three interfaces `bInterval=1` → 1 ms polling at full speed | [HID descriptors](page:20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md) · [the four transfer types](page:10-树干-USB核心/06-四种传输类型.md) |
| [usb_descriptors.c · report-descriptor callback](labsrc:labs/lab1-hid-composite/firmware/src/usb_descriptors.c#L79-L86) | Return the three report descriptors by interface instance | [Report descriptors and Item encoding](page:20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md) |
| [hid_app.c · send wrappers](labsrc:labs/lab1-hid-composite/firmware/src/hid_app.c#L29-L51) | Keyboard (modifier + 6 keycodes), mouse (buttons + dx/dy/wheel), consumer control (16-bit Usage; sending `0x0000` means release) | [Keyboard](page:20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md) · [mouse](page:20-枝干-设备类协议/HID-人机接口设备/06-鼠标详解.md) · [consumer control](page:20-枝干-设备类协议/HID-人机接口设备/07-消费控制与多媒体.md) |
| [hid_app.c · class-request callbacks](labsrc:labs/lab1-hid-composite/firmware/src/hid_app.c#L58-L106) | GET_REPORT / SET_REPORT (keyboard LED output report), boot-protocol switch callback | [Transfers and class-specific requests](page:20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md) |
| [main.c · app_task](labsrc:labs/lab1-hid-composite/firmware/src/main.c#L123-L172) | A 1 ms tick: key debounce → play/pause (a release is sent 150 ms later), the mouse draws a square, type character by character; a 1 Hz heartbeat LED | — |
| [tusb_config.h](labsrc:labs/lab1-hid-composite/firmware/src/tusb_config.h#L38-L49) | `CFG_TUD_HID 3`, EP0 64 bytes, HID endpoint buffer 16 bytes | [TinyUSB practice](page:60-枝干-主机侧与实现/05-实战-TinyUSB设备固件.md) |
| [host/hid_monitor.py](labsrc:labs/lab1-hid-composite/host/hid_monitor.py#L40-L95) | hidapi opens the device and decodes the three reports by Report ID | — |

## Build and run

```bash
# pico-sdk (tinyusb is its submodule; the clone must be complete)
git clone -b 1.5.1 https://github.com/raspberrypi/pico-sdk.git
cd pico-sdk && git submodule update --init && cd ..
export PICO_SDK_PATH=$(pwd)/pico-sdk

cd usb-labs/labs/lab1-hid-composite/firmware
mkdir build && cd build && cmake .. && make
# Hold BOOTSEL, plug in USB, and drag lab1_hid_composite.uf2 onto the drive that appears

pip install hidapi
python host/hid_monitor.py --list
python host/hid_monitor.py --vid 0x1234 --pid 0x0002
```

Capture: usbmon on Linux, USBPcap on Windows, and the Wireshark filter `usb.transfer_type == 0x01` to see interrupt transfers (the experiment’s own [frame analysis](labsrc:labs/lab1-hid-composite/capture/HID帧序列分析.md)).

## Production-test plan

[host/autotest.yaml](labsrc:labs/lab1-hid-composite/host/autotest.yaml) is handed to [usbtest](page:labs/usbtest) or [DevStudio](page:labs/devstudio): enumeration check → descriptor compliance → polling rate ≥ 900 Hz (measured for 2 s) → write the LED output report → fixture loopback. Polling rate and loopback need a fixture or a firmware self-test mode (repository risk table R-005: the firmware self-loop mode is not implemented yet).

## When reading the code

- The three interfaces are independent, but each report descriptor still declares a Report ID, so the first byte of a report is the ID (the monitor decodes by ID).
- Callback names change with the TinyUSB version (the source comments mention 0.15’s `tud_hid_boot_protocol_cb`); follow the header of the SDK in use.
- [experience.md](labsrc:labs/lab1-hid-composite/experience.md) is production experience: polling-rate marketing wording, NKRO, sleep power, compatibility on three ends, lifetime, and production programming.
