---
title: "C and C++: Architecture and Backends of libusb and hidapi"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/07-C与C++-libusb与hidapi.md
---
# C and C++: Architecture and Backends of libusb and hidapi

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [C/C++] → leaf
> ⬆️ Back: [Frameworks and APIs · Branch Index](00-索引.md)

Almost every higher-level language's USB/HID binding lands, in the end, on two C libraries: **libusb** (general user-space USB access) and **hidapi** (HID report-level access). The basic programming model of libusb is already given in [libusb and user-space access](../60-枝干-主机侧与实现/04-libusb与用户态访问.md) and [libusb in practice](../60-枝干-主机侧与实现/06-实战-libusb主机程序.md). This article focuses on **architecture, OS backends, hotplug, and version history**, and on hidapi.

## Part 1 · libusb

### 1. Supported scope

| Item | Contents |
|---|---|
| Transfers | Control, bulk, interrupt, isochronous (isochronous support on the Windows backend depends on the driver) |
| API | Synchronous API (`libusb_control_transfer` / `libusb_bulk_transfer` / `libusb_interrupt_transfer`) and asynchronous API (`libusb_alloc_transfer` → `libusb_fill_*_transfer` → `libusb_submit_transfer` → `libusb_handle_events*`) |
| Platforms | Linux, Android, macOS, Windows, OpenBSD, NetBSD, Haiku, SunOS, and Emscripten (WebAssembly + WebUSB) |
| License | LGPL-2.1 |

### 2. Architecture and implementation

```mermaid
flowchart LR
  APP["Application: libusb_submit_transfer()"] --> CORE["libusb core<br/>context · device list<br/>transfer state machine · event handling"]
  CORE --> LNX["linux_usbfs.c<br/>/dev/bus/usb · USBDEVFS_SUBMITURB<br/>hotplug: linux_udev.c /<br/>linux_netlink.c"]
  CORE --> DAR["darwin_usb.c<br/>IOKit user-space USB interface"]
  CORE --> WIN["windows_winusb.c<br/>SetupAPI enumeration + sub-backends:<br/>WinUSB · libusbK/libusb0 · HID (limited)"]
  CORE --> DK["windows_usbdk.c<br/>UsbDk filter driver"]
  CORE --> WH["windows_hotplug.c<br/>(since 1.0.30)"]
  CORE --> EM["emscripten_webusb.c<br/>(since 1.0.27, browser WebUSB)"]
  CORE --> BSD["openbsd/netbsd/haiku/sunos"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class APP host
    class CORE,LNX,DAR,WIN,DK,WH,EM,BSD os
```

Key points:

1. **On Windows, libusb is not a driver.** It picks a sub-backend according to the driver the device is currently bound to: WinUSB (preferred, shipped with the system), libusbK/libusb0 (third-party drivers), HID (only limited report access). **UsbDk** is another path: after installing a filter driver you can temporarily take over a device without rebinding its original driver, enabled with `LIBUSB_OPTION_USE_USBDK`.
2. **On Linux**, each transfer is split into one or more URBs, submitted to the kernel with `USBDEVFS_SUBMITURB`, and reaped by libusb event handling when complete (`USBDEVFS_REAPURBNDELAY`).
3. **The WebAssembly backend** (since 1.0.27) lets C code compiled with Emscripten run in the browser through WebUSB — existing libusb tools can be "ported into a web page."

### 3. Version history (from the official ChangeLog)

| Version | Date | Changes relevant to application development |
|---|---|---|
| 1.0.27 | 2024-01-31 | Added `libusb_init_context` (replacing `libusb_init`), `libusb_get_platform_descriptor` (read a BOS platform capability), WebAssembly + WebUSB backend |
| 1.0.28 | 2025-03-18 | Added SuperSpeedPlus capability-descriptor APIs, with support for reporting USB 3.2 Gen2x2 speed |
| 1.0.29 | 2025-06-01 | Fixed a macOS enumeration-timeout regression |
| 1.0.30 | 2026-05-17 | **Windows hotplug support**; the WinUSB backend supports RAW_IO; adapted to macOS 26; added `libusb_get_device_string()` (read a string without opening the device) |
| 1.0.31 | Unreleased (in-progress ChangeLog entries) | New Windows option `LIBUSB_OPTION_WINDOWS_EXCLUSIVE_CLAIM`; added `libusb_get_config_string()` / `libusb_get_interface_string()` |

> The claim in older material that "libusb hotplug does not support Windows" has not held since 1.0.30; use `libusb_has_capability(LIBUSB_CAP_HAS_HOTPLUG)` to decide at runtime.

### 4. Permissions and security model

- **Linux**: usbfs node permissions are decided by udev; accessing an interface held by a kernel driver requires `libusb_detach_kernel_driver()` or `libusb_set_auto_detach_kernel_driver()`.
- **Windows**: a WinUSB device can be opened by only one process at a time (libusb header comment: "WinUSB permits a single open of the device"); in 1.0.30 and earlier, `claim_interface` under the libusbK driver takes effect only inside the process, and 1.0.31's `LIBUSB_OPTION_WINDOWS_EXCLUSIVE_CLAIM` is what pushes the claim down to the driver; Windows is designed so HID devices are shared by multiple applications, and that option returns `LIBUSB_ERROR_NOT_SUPPORTED` for HID.
- **macOS**: an interface already matched by a kernel driver can be claimed only after unloading the driver or using a privilege (such as a DriverKit entitlement).

### 5. Limits and pitfalls

- **The event-handling thread**: the asynchronous API requires some thread to call `libusb_handle_events_timeout_completed()`; under multiple threads, use the `completed` flag to avoid races.
- **Throughput comes from queueing**: high-speed bulk needs several transfers in flight at once (for example 8–32, each 16–64 KiB). A loop of a single synchronous `libusb_bulk_transfer` has a gap after every completion. See [article 12, case 4](12-实战案例-外设控制七例.md).
- **Data after a timeout**: when a synchronous transfer returns on timeout, some data may already have been transferred; look at the `transferred` output parameter.
- **Composite devices on Windows**: each function can be bound to a different driver; libusb can access only the interfaces bound to WinUSB/libusbK.

## Part 2 · hidapi

### 1. Supported scope

| Item | Contents |
|---|---|
| Capabilities | Enumerate (including Usage Page/Usage), open, `hid_write` (output report), `hid_read`/`hid_read_timeout` (input report), `hid_send_feature_report`/`hid_get_feature_report`, `hid_send_output_report`, `hid_get_input_report`, `hid_get_report_descriptor` |
| Devices | USB and Bluetooth HID (the Windows, macOS, and Linux hidraw backends all support Bluetooth HID) |
| Backends | Windows (hid.dll), macOS (IOHIDManager), Linux/FreeBSD hidraw, NetBSD uhid, libusb (Linux/BSD and other Unix-like systems) |
| Version | Mainline `HID_API_VERSION` 0.16.0 (`hidapi.h`) |
| License | One of three: GPLv3, BSD, or the original HIDAPI license (see LICENSE.txt) |

### 2. Architecture and implementation

```mermaid
flowchart LR
  API["hidapi.h unified API"] --> W["windows/hid.c<br/>SetupAPI/CfgMgr32 enumeration<br/>HidD_* · ReadFile/WriteFile"]
  API --> M["mac/hid.c<br/>IOHIDManager · IOHIDDeviceSetReport"]
  API --> H["linux/hid.c (hidraw)<br/>/dev/hidrawN · HIDIOC* ioctl"]
  API --> L["libusb/hid.c<br/>parses the HID descriptor itself<br/>sends and receives interrupt endpoints/control requests directly"]
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class API host
    class W,M,H,L os
```

Linux has two backends: **hidraw** goes through the kernel HID stack (supports Bluetooth, and does not seize the kernel driver); the **libusb** backend bypasses the kernel HID driver and operates USB directly (needs to detach `usbhid`, and does not support Bluetooth). Link one of the two: `libhidapi-hidraw` or `libhidapi-libusb`.

### 3. Limits and pitfalls

- **Report ID as the first byte**: byte 0 of the buffer for `hid_write` and `hid_send_feature_report` is the report ID (0 when there is no report ID), and `length` must include that 1 byte; before calling `hid_get_feature_report`, set `data[0]` to the report ID.
- **Mainline has no hotplug API**: you have to fill it in yourself with OS notifications (Windows `CM_Register_Notification`, a Linux udev monitor, macOS IOHIDManager callbacks) or libusb hotplug.
- **Thread safety**: hidapi itself does not guarantee thread safety. Do not read and write the same device handle concurrently from multiple threads (higher-level bindings such as node-hid add their own lock).
- **Windows output reports**: on Windows `hid_write` goes through `WriteFile`. When the device has no interrupt OUT endpoint, the HID class driver turns it into `SET_REPORT(Output)`.

## Part 3 · Practical code samples

```c
/* Example: libusb 1.0.27+ init + hotplug (Windows is supported too starting with 1.0.30)
 * Build: cc hotplug.c $(pkg-config --cflags --libs libusb-1.0) */
#include <libusb.h>
#include <stdio.h>

static int LIBUSB_CALL on_hotplug(libusb_context *ctx, libusb_device *dev,
                                  libusb_hotplug_event ev, void *user) {
  struct libusb_device_descriptor d;
  libusb_get_device_descriptor(dev, &d);
  printf("%s %04x:%04x\n", ev == LIBUSB_HOTPLUG_EVENT_DEVICE_ARRIVED ? "ARRIVED" : "LEFT",
         d.idVendor, d.idProduct);
  return 0;                                   /* returning 0 means keep receiving events */
}

int main(void) {
  libusb_context *ctx = NULL;
  if (libusb_init_context(&ctx, NULL, 0) != LIBUSB_SUCCESS) return 1;
  if (!libusb_has_capability(LIBUSB_CAP_HAS_HOTPLUG)) { puts("no hotplug"); return 1; }
  libusb_hotplug_callback_handle h;
  libusb_hotplug_register_callback(ctx,
      LIBUSB_HOTPLUG_EVENT_DEVICE_ARRIVED | LIBUSB_HOTPLUG_EVENT_DEVICE_LEFT,
      LIBUSB_HOTPLUG_ENUMERATE, LIBUSB_HOTPLUG_MATCH_ANY, LIBUSB_HOTPLUG_MATCH_ANY,
      LIBUSB_HOTPLUG_MATCH_ANY, on_hotplug, NULL, &h);
  for (;;) libusb_handle_events(ctx);         /* event loop */
}
```

```c
/* Example: hidapi opens the vendor collection by Usage Page and reads and writes a feature report */
#include <hidapi.h>
#include <stdio.h>
#include <string.h>

int main(void) {
  hid_init();
  struct hid_device_info *all = hid_enumerate(0x1532, 0x0000), *it; /* example VID; PID=0 means any */
  hid_device *dev = NULL;
  for (it = all; it; it = it->next)
    if (it->usage_page == 0xFF00) { dev = hid_open_path(it->path); break; }
  hid_free_enumeration(all);
  if (!dev) { puts("not found"); return 1; }

  unsigned char buf[65] = {0};
  buf[0] = 0x05;                     /* report ID */
  buf[1] = 0x01; buf[2] = 0x02;      /* example command */
  if (hid_send_feature_report(dev, buf, sizeof buf) < 0) fwprintf(stderr, L"%ls\n", hid_error(dev));

  memset(buf, 0, sizeof buf); buf[0] = 0x05;
  int n = hid_get_feature_report(dev, buf, sizeof buf);  /* the returned byte count includes the report ID */
  printf("got %d bytes\n", n);

  unsigned char desc[HID_API_MAX_REPORT_DESCRIPTOR_SIZE];
  int dl = hid_get_report_descriptor(dev, desc, sizeof desc);
  printf("report descriptor %d bytes\n", dl);
  hid_close(dev); hid_exit();
}
```

## References

- libusb website and API documentation: <https://libusb.info/> · <https://libusb.sourceforge.io/api-1.0/>
- libusb source and ChangeLog: <https://github.com/libusb/libusb> · <https://github.com/libusb/libusb/blob/master/ChangeLog>
- libusb Windows notes: <https://github.com/libusb/libusb/wiki/Windows>
- hidapi: <https://github.com/libusb/hidapi> (README backend notes, `hidapi/hidapi.h`)
- Linux usbfs: <https://docs.kernel.org/driver-api/usb/usb.html> · hidraw: <https://docs.kernel.org/hid/hidraw.html>

## Related nodes

- [libusb and user-space access](../60-枝干-主机侧与实现/04-libusb与用户态访问.md) · [A practical libusb host program](../60-枝干-主机侧与实现/06-实战-libusb主机程序.md)
- [08-操作系统原生API-Windows-macOS-Linux](08-操作系统原生API-Windows-macOS-Linux.md) (the native APIs called by each hidapi backend)
- [09-多语言绑定-Python-Rust-Go-dotNET-Android](09-多语言绑定-Python-Rust-Go-dotNET-Android.md)
