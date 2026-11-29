---
name: build-usb-device
description: "Create a USB device-side or host-side project from scratch: TinyUSB firmware (HID/CDC/MSC), a libusb host program, or a Linux configfs gadget virtual device. Use it when the user wants to \"make a USB device\", \"write a host application that reads a USB device\", or \"make a dev board emulate a keyboard, mouse, or serial port\". Follow \"pick a form → generate from the template → verify against the checklist\"."
---

# Build a USB device/host project

## Step 0: pick a form (route by the user’s goal)

| User goal | Form | Template chapter | Prerequisites |
|---|---|---|---|
| Turn a dev board into a keyboard/mouse, serial port, or storage | TinyUSB device firmware | [Practice: TinyUSB device firmware](../../60-枝干-主机侧与实现/05-实战-TinyUSB设备固件.md) | The MCU has a USB peripheral (RP2040/STM32/ESP32-S3) |
| A PC program reads and writes an existing USB device | A libusb user-space program | [Practice: a libusb host program](../../60-枝干-主机侧与实现/06-实战-libusb主机程序.md) | The device interface is driverless (HID/CDC/WinUSB) or a driver is already installed |
| A Linux machine emulates a USB device | configfs gadget | [Practice: Linux Gadget and usbip](../../60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md) | UDC hardware or dummy_hcd; usbip needs port 3240 |
| Change only protocol behavior, not the hardware | Look first at [usbip](../../60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md) remote sharing or a gadget | Same as above | — |

## Step 1: the firmware form (the TinyUSB route)

1. Build the project from the template: `tusb_config.h` → `usb_descriptors.c` (device/configuration/string descriptor callbacks) → `main.c` (`tud_task()` polling + class callbacks);
2. Descriptor design follows the trunk contract: [descriptors in detail](../../10-树干-USB核心/07-描述符详解.md); a composite device (HID+CDC) must carry an IAD, see the [device-class index](../../20-枝干-设备类协议/00-设备类索引.md);
3. Use the official macro for an HID report descriptor (`TUD_HID_REPORT_DESC_KEYBOARD()`). For a custom device, read [report descriptors and Item encoding](../../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md) first.

**Verification checklist** (on any failure, go back to the matching knowledge-tree chapter):
- [ ] `lsusb -v` / USBTreeView can parse every descriptor in full (lengths are self-consistent);
- [ ] Enumeration succeeds once, with no dmesg error (the [troubleshooting skill](../usb-enum-troubleshoot/SKILL.md) is the backstop);
- [ ] A keystroke → the host receives an interrupt IN report; opening CDC → the DTR-toggle event reaches the firmware.

## Step 2: the host form (the libusb route)

1. Driverless prerequisite: HID/CDC interfaces are driverless by nature; a vendor-class device needs an MS OS descriptor or Zadig to replace it with WinUSB (the comparison is in the opening table of [Practice: libusb](../../60-枝干-主机侧与实现/06-实战-libusb主机程序.md));
2. On Linux, write a udev rule first so sudo is not required;
3. Follow the template: init → find by VID/PID → claim_interface → start with synchronous transfers → switch to asynchronous when throughput is needed.

**Verification checklist**:
- [ ] `libusb_get_device_list` can find the target device;
- [ ] `claim_interface` succeeds (failure = a kernel driver holds it; detach first, or use another interface);
- [ ] One bulk loopback (paired with loopback firmware or a gadget) sends and receives the same bytes.

## Step 3: the gadget form (a Linux emulated device)

Run the full bash script in [Practice: Linux Gadget and usbip](../../60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md) (libcomposite → functions → configs → bind the UDC).

**Verification checklist**:
- [ ] `lsusb` on the peer host shows the custom VID/PID;
- [ ] An hid gadget produces an input device on the peer; an acm gadget produces a ttyACM/ttyGS0 that talks both ways.

## General fallback

- Enumeration failure → [usb-enum-troubleshoot](../usb-enum-troubleshoot/SKILL.md);
- A question about a descriptor or a request code → [usb-spec-lookup](../usb-spec-lookup/SKILL.md) against the cached specification;
- Need to see what the host actually sent and received → [usb-capture-analysis](../usb-capture-analysis/SKILL.md).
