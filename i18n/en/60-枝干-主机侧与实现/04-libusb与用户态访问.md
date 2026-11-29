---
title: "libusb and User-Space Access"
layer: 枝干/主机侧与实现
doc-path: 60-枝干-主机侧与实现/04-libusb与用户态访问.md
---
# libusb and User-Space Access

> 🌿 Place in the knowledge tree: Trunk → Branch [Host Side and Implementation] → Leaf
> ⬆️ Back: [../10-树干-USB核心/06-四种传输类型.md](../10-树干-USB核心/06-四种传输类型.md)

Most custom USB devices do not need a kernel driver. Modern operating systems all provide a user-space channel (WinUSB / usbfs / IOKit), and **libusb 1.0** unifies the three paths into one API. This article gives the full programming model, how to choose in the ecosystem, and the practical pitfalls.

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("libusb and User-Space Access"))
    Why access directly from user space
    The libusb 1.0 programming model
      Asynchronous transfers
      Hotplug
    Per-platform kernel backends
      claim / detach a kernel driver
    The Python ecosystem and how to choose
    USB/IP and device-passthrough options
    A debugging combination
    Common pitfalls
```

## 1. Why access directly from user space

| The kernel-driver path | The user-space path |
|---|---|
| Needs a signature / an INF install, and a separate write per platform | One binary across the three major platforms |
| A crash is a blue screen or a kernel oops | A crash is only the process exiting |
| Slow to iterate | Debug with printf directly |
| Exclusive: a kernel class driver binds first, and user space cannot get it | You control the binding, and interface ownership is clear |

The limits of user space should be clear too: you do not get special scheduling beyond the hardware-level priority guarantee of isochronous transfers, and you cannot take part in kernel plug-and-play semantics (a case such as pretending to be a keyboard, which needs an HID class driver to parse reports, is outside that — libusb can send raw reports, but the system-level "keyboard" semantics are implemented by the HID stack). At high throughput you are constrained by user-space polling and memory caps.

## 2. The libusb 1.0 programming model (C)

The full lifecycle: `init → enumerate devices → read descriptors → open → claim_interface → transfer → release → close → exit`.

```mermaid
flowchart TB
    INIT["libusb_init"]
    LIST["get_device_list<br/>read the device descriptor"]
    OPEN["open"]
    DET["detach the kernel driver"]
    CLM["claim_interface"]
    XFER["control, bulk, or interrupt"]
    REL["release_interface"]
    DONE["close, then exit"]
    INIT --> LIST --> OPEN --> DET --> CLM --> XFER --> REL --> DONE
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    class INIT,LIST,OPEN,DET,CLM,XFER,REL,DONE os
```

On the asynchronous path, after claim you instead allocate a transfer, fill it, submit it, and then run the event loop; see the next section. Detaching the kernel driver corresponds to `libusb_set_auto_detach_kernel_driver` in the example below.

```c
#include <libusb-1.0/libusb.h>
#include <stdio.h>

int main(void) {
    libusb_context *ctx = NULL;
    libusb_init(&ctx);                                /* 1. Initialize the library */

    libusb_device **list;
    ssize_t n = libusb_get_device_list(ctx, &list);   /* 2. Enumerate every device */
    for (ssize_t i = 0; i < n; i++) {
        struct libusb_device_descriptor d;
        libusb_get_device_descriptor(list[i], &d);    /* 3. Read the device descriptor (18 B) */
        printf("%04x:%04x bus=%03d addr=%03d\n",
               d.idVendor, d.idProduct,
               libusb_get_bus_number(list[i]),
               libusb_get_device_address(list[i]));
    }
    libusb_free_device_list(list, 1);

    /* 4. Open the target device (it is also common to walk get_device_list, compare, then libusb_open) */
    libusb_device_handle *h =
        libusb_open_device_with_vid_pid(ctx, 0x1234, 0x5678);
    if (!h) { libusb_exit(ctx); return 1; }

    libusb_set_auto_detach_kernel_driver(h, 1);       /* 5. Auto-detach the kernel driver */
    if (libusb_claim_interface(h, 0) != 0) {          /* 6. Claim interface 0 */
        fprintf(stderr, "claim failed: is the interface held by a kernel driver?\n");
        return 1;
    }

    unsigned char buf[512]; int done = 0;
    /* 7a. Synchronous bulk read: EP 0x81, timeout 1000 ms */
    int rc = libusb_bulk_transfer(h, 0x81, buf, sizeof buf, &done, 1000);
    if (rc == 0) printf("bulk: %d bytes\n", done);

    /* 7b. Synchronous interrupt read: EP 0x83 */
    rc = libusb_interrupt_transfer(h, 0x83, buf, 64, &done, 1000);

    /* 7c. Synchronous control transfer: GET_DESCRIPTOR(device descriptor, first 18 bytes) */
    rc = libusb_control_transfer(h,
            0x80,           /* bmRequestType: IN | standard | device */
            0x06,           /* GET_DESCRIPTOR */
            0x0100,         /* wValue: type=DEVICE */
            0x0000,         /* wIndex */
            buf, 18, 1000);

    libusb_release_interface(h, 0);                   /* 8. Release */
    libusb_close(h);                                  /* 9. */
    libusb_exit(ctx);
    return 0;
}
```

Build: `gcc main.c -o demo $(pkg-config --cflags --libs libusb-1.0)`

### Asynchronous transfers (required for high throughput)

A synchronous API blocks one thread per transfer. The asynchronous model is **allocate a transfer → fill → submit → event loop → callback**, and you can keep dozens or hundreds of transfers outstanding so the USB pipe stays full.

```c
static void LIBUSB_CALL on_done(struct libusb_transfer *t) {
    if (t->status == LIBUSB_TRANSFER_COMPLETED)
        printf("%d bytes\n", t->actual_length);
    else
        fprintf(stderr, "status=%d\n", t->status);
    libusb_free_transfer(t);          /* In production, usually refill and submit again */
}

void submit_read(libusb_device_handle *h, libusb_context *ctx) {
    struct libusb_transfer *t = libusb_alloc_transfer(0);
    unsigned char *buf = malloc(512);
    libusb_fill_bulk_transfer(t, h, 0x81, buf, 512, on_done, NULL, 2000);
    libusb_submit_transfer(t);

    while (1)
        libusb_handle_events_completed(ctx, NULL);   /* Drive the event loop */
}
```

Throughput experience: submitting several transfers at once (commonly 8–64) times a large buffer is an order of magnitude faster than looping a single transfer.

### Hotplug

```c
static int LIBUSB_CALL hot_cb(libusb_context *ctx, libusb_device *dev,
                              libusb_hotplug_event ev, void *user) {
    /* ev == LIBUSB_HOTPLUG_EVENT_DEVICE_ARRIVED / _DEVICE_LEFT */
    return 0;   /* Return 0 to continue; nonzero deregisters the callback */
}

libusb_hotplug_register_callback(ctx,
    LIBUSB_HOTPLUG_EVENT_DEVICE_ARRIVED | LIBUSB_HOTPLUG_EVENT_DEVICE_LEFT,
    0, 0x1234, 0x5678, LIBUSB_HOTPLUG_MATCH_ANY, hot_cb, NULL, &handle);

while (1) libusb_handle_events(ctx);   /* The hotplug callback fires on the event thread */
```

Probe first with `libusb_has_capability(LIBUSB_CAP_HAS_HOTPLUG)`. Older Windows backends may not support it.

## 3. Per-platform kernel backends

| Platform | libusb backend | Underlying channel | Notes |
|---|---|---|---|
| Linux | usbfs backend | `/dev/bus/usb/BB/DD` | Limited by `usbfs_memory_mb` (default 16 MB; high throughput needs it raised: `usbcore.usbfs_memory_mb=1024`, or echo it at runtime) |
| Windows | **WinUSB** backend (the default) | `winusb.sys` | The device must be bound to the WinUSB driver (WCID/Zadig). Some older features (such as certain isochronous options) are limited |
| Windows | **libusbK** backend | `libusbK.sys` (KMDF) | More complete (including isochronous). It can be selected by hand in Zadig |
| Windows | usbDk (optional) | Filter driver | Allows parallel access **without replacing** the original driver, for cases where a vendor driver must coexist |
| macOS | Darwin backend | IOKit | The first access triggers a system authorization prompt |

### claim / detach a kernel driver

On Linux a standard class driver (`usb-storage`, `usbhid`, and so on) binds automatically when the device appears. Once the interface is taken, `claim_interface` returns `LIBUSB_ERROR_BUSY`:

```c
/* Method 1: auto-detach (recommended) */
libusb_set_auto_detach_kernel_driver(h, 1);

/* Method 2: explicit detach (needs permission; Windows/macOS return an unsupported error) */
if (libusb_kernel_driver_active(h, 0) == 1)
    libusb_detach_kernel_driver(h, 0);
```

The tradeoff: after you detach `usb-storage`, that device no longer has a block-device node. When the process exits you should rebind it, or unplug and replug to recover.

## 4. The Python ecosystem and how to choose

| Library | Position | Backend / dependency | When to choose it |
|---|---|---|---|
| **pyusb** | A Python wrapper around libusb 1.0 | Needs the system libusb | General devices: bulk/control/interrupt in one go |
| **hidapi** (the `hid` package) | A dedicated cross-platform HID library | Windows: hid.dll; Linux: hidraw; macOS: IOHidManager; there is also a libusb backend | **First choice for an HID device**: it handles the report protocol for you, and you do not detach the kernel HID driver |
| pyserial | CDC-ACM/FTDI/CH340 serial ports | The OS serial stack | Virtual-serial cases; do not parse them yourself with libusb |
| libusb C + ctypes | Call the native API directly | — | When you need hotplug/async and other abilities pyusb does not cover |

```python
# pyusb quick example
import usb.core
dev = usb.core.find(idVendor=0x1234, idProduct=0x5678)
dev.set_configuration()
print(dev.write(0x01, b'hello', 1000))       # EP1 OUT bulk
print(bytes(dev.read(0x81, 512, 1000)))      # EP1 IN bulk

# hidapi quick example (recommended for HID devices)
import hid
h = hid.device(0x1234, 0x5678); h.open()
print(h.read(64, timeout_ms=1000))
```

Recommended combination: HID → hidapi; virtual serial → pyserial; other custom protocols → pyusb/libusb.

## 5. USB/IP and device-passthrough options

| Option | Composition | Typical use |
|---|---|---|
| **usbip** | Linux kernel modules + the `usbip` tool; the Windows client is the usbip-win project | Remote device passthrough: a lab dongle shared among several machines (exclusive at any one moment) |
| **usbipd-win** | A Windows server | **WSL2 USB passthrough**: Windows shares it → attach inside WSL, and the Linux toolchain accesses it directly |
| **usbredir** | A SPICE protocol component, used with the QEMU `usb-redir` chardev | Remote USB into a virtual machine (redirect a local device inside a SPICE remote desktop) |
| QEMU usb-host | `-device usb-host,vendorid=0x1234,productid=0x5678` | Pass a local device straight into a VM (works best with a Linux host) |
| Commercial options | VirtualHere and others | Share a network camera or dongle across platforms without building it yourself |

When debugging passthrough, remember: both usbip and usbredir move **raw URB-level traffic** across the network. Class-driver behavior on the host side does not change, and a capture has the same meaning at both ends.

## 6. A debugging combination

```bash
lsusb                        # One device per line: VID:PID
lsusb -v -d 1234:5678        # Full descriptor tree (look here first for enumeration problems)
lsusb -t                     # Tree: speed / driver / bandwidth
usbhid-dump -a 1:2           # Dump the HID report descriptor and raw reports (usbutils)
udevadm info -q all -n /dev/bus/usb/001/005   # All sysfs attributes
```

The Windows equivalent is UsbTreeView (see [Operating System USB Support](02-操作系统USB支持.md)), together with Wireshark+USBPcap (see [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)).

## 7. Common pitfalls

| Pitfall | Symptom | What to do |
|---|---|---|
| Timeout set to 0 | `*_transfer` blocks forever | Give an explicit 1000–5000 ms; asynchronously, use the transfer's own timeout |
| Interface cannot be claimed | `LIBUSB_ERROR_BUSY` | A kernel driver owns it: auto-detach / switch drivers with `new_id` / unload the module |
| Linux usbfs memory cap | A large-throughput submit returns `LIBUSB_ERROR_NO_MEM` | Raise `usbfs_memory_mb` (sysfs or a kernel parameter) |
| Windows driver mismatch | `LIBUSB_ERROR_NOT_SUPPORTED` | Use Zadig to install WinUSB/libusbK for that VID/PID |
| Zadig risk | The vendor driver is overwritten and the official software stops working | Zadig is a **global replacement** of that device's driver binding: confirm the VID/PID/description string before you click. To recover, uninstall the device with "delete the driver" checked and reinstall the vendor package. Never use it on a keyboard, mouse, storage device, or anything else the system depends on |
| Configuration not set | A transfer returns `LIBUSB_ERROR_NOT_FOUND` | Call `set_configuration(1)` first |
| No response on first access on macOS | Everything is NAK | The system prompt was not confirmed. Allow it under "System Settings → Privacy & Security" |

## Related nodes

- [../10-树干-USB核心/06-四种传输类型.md](../10-树干-USB核心/06-四种传输类型.md): the transfer semantics behind the transfer API
- [../10-树干-USB核心/08-枚举流程与标准请求.md](../10-树干-USB核心/08-枚举流程与标准请求.md): these are the requests `control_transfer` sends
- [Operating System USB Support](02-操作系统USB支持.md): the kernel layer libusb lands on, per platform
- [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md): capturing to verify libusb behavior
- [../70-枝干-调试测试与安全/04-USB安全与BadUSB.md](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md): user-space access is an attack surface too; know the controls
