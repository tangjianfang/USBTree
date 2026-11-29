---
title: "Hands-on: A Cross-Platform libusb Host Program"
layer: 枝干/主机侧与实现
doc-path: 60-枝干-主机侧与实现/06-实战-libusb主机程序.md
---
# Hands-on: A Cross-Platform libusb Host Program

> 🌳 Place in the knowledge tree: Trunk → Branch [Host Side and Implementation] → Leaf
> ⬆️ Parent: [04-libusb与用户态访问](04-libusb与用户态访问.md)
> Tool and cached official-documentation index: [../80-参考资料/README.md](../80-参考资料/README.md)

This article writes a [libusb](https://libusb.info) 1.0 host program that actually runs, from zero: environment setup → a complete single-file example (about 120 lines, explained section by section) → asynchronous transfers → hotplug → a Python counterpart → an error-code lookup. The programming-model overview is in [04-libusb与用户态访问](04-libusb与用户态访问.md). Everything here is practical code you can copy.

- Dependency version: libusb ≥ 1.0.23 (the example uses only APIs that were already stable in the 1.0.16 era; for the latest version, the official API documentation at [github.com/libusb/libusb](https://github.com/libusb/libusb) is authoritative)
- Matching device side: any custom device that provides bulk IN/OUT endpoints. You can extend the approach in [05-实战-TinyUSB设备固件](05-实战-TinyUSB设备固件.md) with a vendor interface and test the pair

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("Hands-on: a libusb<br/>cross-platform host program"))
    Environment setup:<br/>drivers and permissions per platform
      Windows: Zadig replacement<br/>vs driverless MS OS descriptors
      Linux: udev rules
    Complete example: bulk_demo.c
      Section-by-section walkthrough
    Asynchronous transfer skeleton
    Hotplug: open on arrival
    Python counterpart
    Error-code lookup table
    Build and install commands
```

## 1. Environment setup: drivers and permissions per platform

libusb uses a different kernel backend on each platform. **Driver binding on the device side decides whether the program can open the device**:

| Platform | Requirement | Notes |
|---|---|---|
| Linux | A udev rule grants permission | No driver to install. A kernel class driver can be bypassed with auto-detach |
| Windows | The device must be bound to the WinUSB/libusbK driver | Two paths: replace it by hand with Zadig, or ship an MS OS descriptor in the device firmware and skip the driver |
| macOS | No driver at all | The first access triggers a system authorization prompt; allow it |

### Windows: Zadig replacement vs driverless MS OS descriptors

| Dimension | Manual replacement with Zadig | MS OS descriptor (driverless) |
|---|---|---|
| Principle | The tool changes the device's driver binding to WinUSB/libusbK | The firmware declares `CompatibleID = "WINUSB"` at the descriptor level, and Windows installs WinUSB automatically |
| How | Plug in the device → select VID/PID → choose WinUSB as the target driver → Install Device | The firmware implements an MS OS 1.0 string (index 0xEE) or an MS OS 2.0 descriptor (hung off the BOS, Win8.1+) |
| Risk | A **global replacement** of that device's driver: the vendor software may stop working. Never use it on a keyboard, mouse, storage device, or anything else the system depends on | Non-invasive; it travels with the firmware. But the firmware descriptors have to change |
| Fits | A temporary device during debugging, a second-hand module | The standard approach for a production product |

Conclusion: **if you are writing the firmware yourself, implement the MS OS descriptor directly; if you are debugging someone else's device, use Zadig and confirm the VID/PID/description string before you click**.

### Linux: udev rules

A non-root user needs udev (userspace dev) authorization to access the device. Create `/etc/udev/rules.d/99-usbtree.rules`:

```
# VID=cafe PID=4004: open read/write permission
SUBSYSTEM=="usb", ATTRS{idVendor}=="cafe", ATTRS{idProduct}=="4004", MODE="0666"
```

```bash
sudo udevadm control --reload-rules && sudo udevadm trigger
# takes effect after the device is replugged; query the device node: udevadm info -n /dev/bus/usb/001/005
```

## 2. Complete example: bulk_demo.c (a single file of about 120 lines)

What it does: find the device → open it and claim the interface → synchronous bulk write + read (loopback) → a control transfer that reads the device descriptor and sends a vendor-specific request → release and exit.

```c
/* bulk_demo.c — a cross-platform libusb 1.0 example
 * platforms: Linux / Windows (needs the WinUSB driver) / macOS; depends on: libusb >= 1.0.16
 * build: gcc bulk_demo.c -o bulk_demo $(pkg-config --cflags --libs libusb-1.0)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "libusb.h"

#define VENDOR_ID  0xCAFE
#define PRODUCT_ID 0x4004
#define EP_OUT     0x02      // bulk OUT endpoint address (must match the firmware descriptor)
#define EP_IN      0x82      // bulk IN
#define IFACE      0         // interface number

/* on error, print a readable error name and exit */
static void check(int rc, const char *what) {
    if (rc != LIBUSB_SUCCESS) {
        fprintf(stderr, "%s failed: %s (%d)\n", what, libusb_error_name(rc), rc);
        exit(1);
    }
}

int main(void) {
    libusb_context *ctx = NULL;
    libusb_device_handle *h = NULL;
    int rc;

    /* 1. initialize the library (libusb_init_context can also attach log options, >=1.0.27) */
    rc = libusb_init(&ctx);
    check(rc, "libusb_init");
    libusb_set_option(ctx, LIBUSB_OPTION_LOG_LEVEL, LIBUSB_LOG_LEVEL_WARNING);

    /* 2. find by VID/PID: internally walks the device list and compares device descriptors */
    h = libusb_open_device_with_vid_pid(ctx, VENDOR_ID, PRODUCT_ID);
    if (!h) {
        fprintf(stderr, "not found %04x:%04x; check the connection / driver binding (Windows) / udev permissions (Linux)\n",
                VENDOR_ID, PRODUCT_ID);
        libusb_exit(ctx);
        return 1;
    }

    /* 3. configuration and interface: enter configuration 1, detach the kernel driver, claim the interface */
    int cfg = 0;
    libusb_get_configuration(h, &cfg);
    if (cfg != 1)
        check(libusb_set_configuration(h, 1), "set_configuration");

    libusb_set_auto_detach_kernel_driver(h, 1);   /* on Linux, automatically unbind the class driver; harmless on other platforms */
    check(libusb_claim_interface(h, IFACE), "claim_interface");

    /* 4. synchronous bulk write + read (the device firmware must echo received data unchanged) */
    unsigned char wr[64], rd[64];
    int transferred = 0;
    for (int i = 0; i < 64; i++) wr[i] = (unsigned char)i;

    rc = libusb_bulk_transfer(h, EP_OUT, wr, sizeof wr, &transferred, 2000);
    check(rc, "bulk OUT");
    printf("bulk OUT %d bytes\n", transferred);

    memset(rd, 0, sizeof rd);
    rc = libusb_bulk_transfer(h, EP_IN, rd, sizeof rd, &transferred, 2000);
    check(rc, "bulk IN");
    printf("bulk IN  %d bytes, rd[0]=0x%02X\n", transferred, rd[0]);

    /* 5a. control transfer: standard request GET_DESCRIPTOR reads the 18-byte device descriptor
     * bmRequestType=0x80: direction IN | standard request | recipient device */
    unsigned char desc[18];
    rc = libusb_control_transfer(h, 0x80, 0x06, 0x0100, 0x0000,
                                 desc, sizeof desc, 1000);
    check(rc, "GET_DESCRIPTOR");
    printf("device descriptor: bcdUSB=%04x VID=%04x PID=%04x\n",
           desc[0] | (desc[1] << 8),
           desc[8] | (desc[9] << 8), desc[10] | (desc[11] << 8));

    /* 5b. control transfer: a vendor-specific OUT request (bRequest is agreed with the firmware; standard requests occupy 0x00–0x0C)
     * bmRequestType=0x40: direction OUT | vendor request | recipient device */
    unsigned char payload[4] = { 0xA1, 0xB2, 0xC3, 0xD4 };
    rc = libusb_control_transfer(h, 0x40, 0xB0,   /* vendor command number 0xB0 is only an example */
                                 0x0001, 0x0000,  /* wValue/wIndex have a custom meaning */
                                 payload, sizeof payload, 1000);
    check(rc, "vendor control OUT");
    printf("vendor control request sent: %d bytes\n", rc);

    /* 6. release and exit (order: release → close → exit) */
    libusb_release_interface(h, IFACE);
    libusb_close(h);
    libusb_exit(ctx);
    return 0;
}
```

### Section-by-section walkthrough

1. **init (step 1)**: `libusb_context` is the session handle. A multithreaded program can share one ctx, or give each thread its own ctx. Start the log level at WARNING; while debugging, temporarily turn on LIBUSB_LOG_LEVEL_DEBUG to see each URB (USB Request Block) kernel call.
2. **Find (step 2)**: `libusb_open_device_with_vid_pid` is a convenience function. When you need to filter by interface class, serial number, or by walking several devices, use `libusb_get_device_list` + `libusb_get_device_descriptor`, compare one by one, then `libusb_open` (the pattern is in [04-libusb与用户态访问](04-libusb与用户态访问.md)).
3. **Configuration and interface (step 3)**: `set_configuration` must come before claim. `claim_interface` is an exclusive claim; if a kernel class driver owns the interface it returns `LIBUSB_ERROR_BUSY`. `set_auto_detach_kernel_driver` takes effect only on Linux. On Windows the call returns 0 and does nothing.
4. **Synchronous transfer (step 4)**: `libusb_bulk_transfer` blocks until completion, timeout, or error. Give a timeout of 2000 ms, and **do not pass 0** (that means wait forever). `transferred` is the actual byte count. A short packet (shorter than the requested length) is not an error.
5. **Control transfer (steps 5a/5b)**: `libusb_control_transfer` passes the five-tuple bmRequestType/bRequest/wValue/wIndex/wLength in one call. An IN request returns the number of bytes received; an OUT request returns the number of bytes sent. It does not need the interface claimed first (it uses endpoint 0).
6. **Cleanup (step 6)**: forgetting release/close is usually harmless when the process exits, but a long-running process must release in pairs, or the interface stays owned by itself.

## 3. Asynchronous transfer skeleton

The synchronous API sends one transfer per thread. Filling the bandwidth needs "several transfers in flight + an event loop":

```c
/* async_demo.c skeleton — continuous bulk IN: submit N transfers and requeue them in the callback
 * depends on: libusb >= 1.0.16; build the same way as bulk_demo.c
 */
#include "libusb.h"
#include <stdio.h>
#include <stdlib.h>

#define QUEUE_DEPTH 16          /* number of transfers in flight at once */
#define BUF_SIZE    16384       /* a larger single buffer means fewer interrupts */

static int pending = 0;

static void LIBUSB_CALL on_bulk_in(struct libusb_transfer *t) {
    pending--;
    if (t->status == LIBUSB_TRANSFER_COMPLETED) {
        /* process t->actual_length bytes of data (t->buffer)… */
        libusb_fill_bulk_transfer(t, t->dev_handle, t->endpoint, t->buffer,
                                  BUF_SIZE, on_bulk_in, t->user_data, 5000);
        if (libusb_submit_transfer(t) == 0) pending++;   /* reuse the transfer and queue it again */
        return;
    }
    /* error / unplug: free the buffer and stop */
    free(t->buffer);
    libusb_free_transfer(t);
}

void run(libusb_device_handle *h, libusb_context *ctx) {
    for (int i = 0; i < QUEUE_DEPTH; i++) {
        struct libusb_transfer *t = libusb_alloc_transfer(0);
        unsigned char *buf = malloc(BUF_SIZE);            /* lifetime is owned by the callback */
        libusb_fill_bulk_transfer(t, h, 0x82, buf, BUF_SIZE,
                                  on_bulk_in, NULL, 5000);
        libusb_submit_transfer(t);
        pending++;
    }
    while (pending > 0)
        libusb_handle_events_completed(ctx, NULL);        /* blocking event loop */
}
```

Rule of thumb: `QUEUE_DEPTH × BUF_SIZE` sets the throughput ceiling. On Linux, a single submit past the usbfs limit returns `LIBUSB_ERROR_NO_MEM`. What to do is in [04-libusb与用户态访问](04-libusb与用户态访问.md).

## 4. Hotplug: open on arrival

```c
/* hotplug_demo.c skeleton — open and claim automatically when a device is plugged in
 * depends on: libusb >= 1.0.16, and a backend that supports LIBUSB_CAP_HAS_HOTPLUG (probe first)
 */
#include "libusb.h"
#include <stdio.h>

static int LIBUSB_CALL on_hotplug(libusb_context *ctx, libusb_device *dev,
                                  libusb_hotplug_event event, void *user_data) {
    libusb_device_handle *h = NULL;
    if (libusb_open(dev, &h) != 0) return 0;          /* if it cannot be opened, let it go */
    libusb_set_auto_detach_kernel_driver(h, 1);
    if (libusb_claim_interface(h, 0) == 0) {
        printf("device arrived and interface 0 is claimed\n");
        /* hand it to a worker thread for transfers; this demo just holds it */
    } else {
        libusb_close(h);
    }
    return 0;   /* return 0 to keep listening; non-zero deregisters this callback */
}

int main(void) {
    libusb_context *ctx = NULL;
    libusb_init(&ctx);
    if (!libusb_has_capability(LIBUSB_CAP_HAS_HOTPLUG)) {
        fprintf(stderr, "this backend does not support hotplug; fall back to polling the device list\n");
        return 1;
    }
    libusb_hotplug_callback_handle ch;
    libusb_hotplug_register_callback(ctx,
        LIBUSB_HOTPLUG_EVENT_DEVICE_ARRIVED | LIBUSB_HOTPLUG_EVENT_DEVICE_LEFT,
        0,                        /* flags: 1.0.27+ may use LIBUSB_HOTPLUG_NO_FLAGS */
        0xCAFE, 0x4004,           /* VID/PID filter; LIBUSB_HOTPLUG_MATCH_ANY matches anything */
        LIBUSB_HOTPLUG_MATCH_ANY, /* device-class filter */
        on_hotplug, NULL, &ch);

    while (1)
        libusb_handle_events(ctx);   /* the callback is invoked inside this event loop */
}
```

Note: the callback runs on the thread that called `libusb_handle_events`. **Do not** do a blocking transfer inside the callback. Save the handle and hand it to a worker thread.

## 5. Python counterpart (pyusb, about 20 lines)

```python
# pyusb_demo.py — the pyusb (Python wrapper of libusb 1.0) version equivalent to bulk_demo.c
# depends on: pip install pyusb; the system needs libusb (built into Linux / the official libusb release package works on Windows)
import usb.core
import usb.util

dev = usb.core.find(idVendor=0xCAFE, idProduct=0x4004)
if dev is None:
    raise SystemExit("device not found")

dev.set_configuration()                       # default configuration 1
if dev.is_kernel_driver_active(0):            # required on Linux; can be skipped on Windows
    dev.detach_kernel_driver(0)

print(dev.write(0x02, bytes(range(64)), 2000))   # bulk OUT: returns the number of bytes written
print(bytes(dev.read(0x82, 64, 2000)))           # bulk IN
print(dev.ctrl_transfer(0x80, 0x06, 0x0100, 0, 18))  # control transfer: read the device descriptor
usb.util.dispose_resources(dev)               # release the interface and resources
```

For an HID device, use hidapi directly (`pip install hid`). You do not detach the kernel HID driver. The selection comparison is in [04-libusb与用户态访问](04-libusb与用户态访问.md).

## 6. Error-code lookup table

| Error code | Value | Typical cause | What to do |
|---|---|---|---|
| `LIBUSB_SUCCESS` | 0 | — | — |
| `LIBUSB_ERROR_IO` | -1 |
> 🔍 Adversarial spot check (evolve #34): the error-code values were compared one by one with the libusb master `libusb.h` enum and match (IO=-1/ACCESS=-3/NO_DEVICE=-4/NOT_FOUND=-5/BUSY=-6/TIMEOUT=-7/OVERFLOW=-8/PIPE=-9/NO_MEM=-11/NOT_SUPPORTED=-12).
 Poor cable / device hung / low-level backend error | Retry; change the cable or the port; locate it with a capture (see [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)) |
| `LIBUSB_ERROR_ACCESS` | -3 | Insufficient permission on Linux; the handle is taken on Windows | Add a udev rule or use sudo; close other programs that hold the device |
| `LIBUSB_ERROR_NO_DEVICE` | -4 | The device was unplugged in the middle of a transfer | Release the handle and go back to the hotplug logic to wait for the device again |
| `LIBUSB_ERROR_NOT_FOUND` | -5 | The endpoint or interface does not exist, or the configuration was not set | Check the endpoint address against the descriptor; call `set_configuration` first |
| `LIBUSB_ERROR_BUSY` | -6 | The interface is owned by a kernel driver | auto-detach, unload the driver module, or use a different interface number |
| `LIBUSB_ERROR_TIMEOUT` | -7 | The device keeps NAKing the request (firmware did not receive or did not send) | Check endpoint handling in the firmware; increase the timeout; capture and see whether IN/OUT is stuck waiting |
| `LIBUSB_ERROR_PIPE` | -9 | The endpoint returned STALL (halted) | Recover with `libusb_clear_halt(h, ep)`; check why the firmware stalled |
| `LIBUSB_ERROR_OVERFLOW` | -8 | The data is larger than the buffer (the device sent too much) | Enlarge the buffer or check the endpoint packet size |
| `LIBUSB_ERROR_NO_MEM` | -11 | The Linux usbfs memory cap (default 16 MB) | Raise `usbcore.usbfs_memory_mb` (see [04-libusb与用户态访问](04-libusb与用户态访问.md)) |
| `LIBUSB_ERROR_NOT_SUPPORTED` | -12 | The platform does not support this call (for example calling detach_kernel_driver on Windows) | Skip it per platform in the code; do not treat it as fatal |

For printing in general: `libusb_error_name(rc)` gives the symbolic name, and `libusb_strerror(rc)` gives a human-readable description.

## 7. Build and install commands

```bash
# Linux (Debian/Ubuntu)
sudo apt install libusb-1.0-0-dev pkg-config
gcc bulk_demo.c -o bulk_demo $(pkg-config --cflags --libs libusb-1.0)

# macOS
brew install libusb          # same command as above

# MSYS2 (Windows)
pacman -S mingw-w64-ucrt-x86_64-gcc mingw-w64-ucrt-x86_64-libusb
gcc bulk_demo.c -o bulk_demo.exe $(pkg-config --cflags --libs libusb-1.0)

# Windows + vcpkg (a CMake project)
vcpkg install libusb:x64-windows
# the target name that find_package links in CMake follows the usage hint vcpkg prints when the install finishes
```

## Related nodes

- [04-libusb与用户态访问](04-libusb与用户态访问.md): the API overview and per-platform backend differences; this article is the one that gets it running
- [02-操作系统USB支持](02-操作系统USB支持.md): the usbfs/WinUSB/IOKit layers libusb depends on
- [05-实战-TinyUSB设备固件.md](05-实战-TinyUSB设备固件.md): the matching homemade device side
- [../10-树干-USB核心/06-四种传输类型.md](../10-树干-USB核心/06-四种传输类型.md): the transfer semantics behind the bulk/control APIs
- [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md): what to capture when an error code does not make sense
