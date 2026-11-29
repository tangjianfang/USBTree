---
title: "macOS and Linux Host Development"
layer: 枝干/主机侧与实现
doc-path: 60-枝干-主机侧与实现/09-macOS与Linux主机开发.md
---
# macOS and Linux Host Development

> 🌿 Place in the knowledge tree: Trunk → Branch [Host Side and Implementation] → Leaf
> ⬆️ Back: [../10-树干-USB核心/02-体系架构与分层模型.md](../10-树干-USB核心/02-体系架构与分层模型.md) · Cached specification index: [../80-参考资料/README.md](../80-参考资料/README.md)
> Prerequisites: [Operating System USB Support](02-操作系统USB支持.md) (the three-platform overview) · [libusb and User-Space Access](04-libusb与用户态访问.md) (the unified user-space API)

Both macOS and Linux follow the pattern "a class driver binds, and user space is the fallback," but the permission models are entirely different: macOS gates access layer by layer with entitlements and signing, while Linux uses the open model of udev rules plus file permissions. This article lays out each platform's user-space and kernel-space development paths and a minimal skeleton. Platform APIs evolve with the version; **the official Apple and kernel documentation is authoritative**.

## 1. macOS

### 1.1 Three paths and the permission model

USB client development on macOS now has only two main trunks: **an app talking to IOKit directly (user space)** and **DriverKit (DEXT, a user-space driver)**. The kernel-extension (kext) path has been retired by Apple. The three compared:

| Dimension | Direct IOKit access from user space | DriverKit (DEXT) | kext (historical) |
|---|---|---|---|
| Stack / framework | `IOUSBHostFamily` (IOUSBHostDevice/IOUSBHostInterface), replacing the old IOUSBFamily | The `USBDriverKit` family (the driver-side mirror of IOUSBHostDevice) | IOUSBFamily + kext loading |
| Where it runs | The application process | A separate system-extension process | The kernel |
| Admission control | A sandboxed app needs the entitlement `com.apple.security.device.usb`. Once a DEXT has taken the device, the interface is unavailable | **Restricted entitlements**: `com.apple.developer.driverkit.family.usb.device` (the USB device family) plus `com.apple.developer.driverkit.transport.usb` for matching (VID/PID can be limited). An application form must be submitted to Apple | On Apple Silicon the system security policy must be lowered before it will load, which is not viable for production |
| Install bar | None | Developer signing + notarization; the user approves the system extension in System Settings | Lower the security policy |
| Fits | A tool or host application that controls your own device directly | The modern official path that replaces a kext: a dedicated driver that needs exclusive ownership of the device | Legacy maintenance only |

Key points:

- **The premise of direct access is that "nobody else bound it"**: once a DEXT that matches the device is installed, the user-space app's IOKit channel is taken. While debugging, uninstall it first or adjust the matching dictionary.
- The DEXT USB-family entitlement is a restricted resource. The application form is issued precisely by VID (details follow Apple's documentation and the application form). After the entitlement is in place, the matching dictionary in `Info.plist` (idVendor/idProduct/bInterfaceClass, and so on) decides which devices the DEXT binds.
- App Store distribution: an app that accesses USB directly must declare the sandbox entitlement and justify the use. Shipping a DEXT with an app needs companion entitlements such as `com.apple.developer.system-extension.install` (the names follow the official documentation).

### 1.2 User-space direct-access skeleton (IOKit)

Old code (old libusb, and a lot of open-source tools) reaches the `IOUSBDeviceInterface32x` series through the CFPlugIn plugin interface. **That path was deprecated together with IOUSBFamily starting in macOS 10.11, and it is shown here only as a flow sketch (pseudocode level).** The new `IOUSBHostFamily` stack has no public CFPlugIn wrapper for its user client. In practice, either use libusb (its backend is IOUSBHost; see [libusb and User-Space Access](04-libusb与用户态访问.md)), or `IOServiceOpen` an IOUSBHostDevice/Interface (the user-client type constants follow the official documentation). Flow skeleton:

```objc
/* mac_usb.m — IOKit user-space access skeleton (pseudocode level; API names follow the official documentation) */
#import <IOKit/IOKitLib.h>
#import <IOKit/usb/IOUSBLib.h>        /* Old-stack header (deprecated; shown only as an illustration) */

static void poke(io_object_t svc)
{
    IOCFPlugInInterface     **plugIn = NULL;
    IOUSBDeviceInterface320 **dev    = NULL;   /* The versioned interface evolves with the SDK */
    SInt32 score = 0;

    /* 1) io_service_t → CFPlugIn plugin interface */
    if (IOCreatePlugInInterfaceForService(svc, kIOUSBDeviceUserClientTypeID,
                                          kIOCFPlugInInterfaceID, &plugIn, &score) != KERN_SUCCESS)
        return;
    /* 2) QueryInterface to the concrete versioned device interface */
    (*plugIn)->QueryInterface(plugIn, CFUUIDGetUUIDBytes(kIOUSBDeviceInterfaceID320),
                              (LPVOID *)&dev);
    IODestroyPlugInInterface(plugIn);

    /* 3) Open the device → descriptors / control transfers */
    if ((*dev)->USBDeviceOpen(dev) == KERN_SUCCESS) {
        IOUSBConfigurationDescriptorPtr cfg = NULL;
        (*dev)->GetConfigurationDescriptorPtr(dev, 0, &cfg);       /* Read the configuration descriptor */
        /* Standard/vendor control requests go through (*dev)->DeviceRequest(dev, &req); interface-level
         * operations must open IOUSBHostInterface/IOUSBInterfaceInterface the same way */
        (*dev)->USBDeviceClose(dev);
    }
    (*dev)->Release(dev);
}

/* Enumeration entry: */
CFMutableDictionaryRef m = IOServiceMatching(kIOUSBDeviceClassName);
io_iterator_t it;
IOServiceGetMatchingServices(kIOMainPortDefault, m, &it);
io_object_t svc;
while ((svc = IOIteratorNext(it))) { poke(svc); IOObjectRelease(svc); }
```

Companion tools: `system_profiler SPUSBDataType`, `ioreg -p IOUSB -l`, and Xcode's IORegistryExplorer. Look at the device's IORegistry structure before you write a matching dictionary. Hotplug notification uses `IOServiceAddMatchingNotification`.

### 1.3 When a DEXT fits, and publishing constraints

- **When to write a DEXT**: the device needs a dedicated driver policy (exclusive interface, private class semantics), you want to reuse it on iPadOS (DriverKit has been brought there), or a kext has nowhere left to load (production Apple Silicon machines). Pure host-application communication does not need a DEXT. Try direct IOKit access or libusb first.
- **Signing chain**: a DEXT needs at least a Developer Program team signature plus notarization. Restricted entitlements (the USB/HID families) are bound to a specific VID after Apple approves the application form. During development, a temporary permission in the `com.apple.developer.driverkit.developer-mode` class can be used to debug on your own machine (the name follows the official documentation).
- **Install experience**: the first time, the user must approve the system extension under "System Settings → Privacy & Security". Carrying the DEXT inside one app bundle is the standard shape.

## 2. Linux

### 2.1 Four user-space paths

| Path | Where / dependency | What it can do | Where permission comes from | Fits |
|---|---|---|---|---|
| **libusb 1.0** | A user-space library; the backend is usbfs | Control transfers plus all 4 transfer types, hotplug events, cross-platform | File permission to open `/dev/bus/usb/BB/DD` | The first choice for the great majority of custom devices (see [04](04-libusb与用户态访问.md)) |
| **hidraw** | `/dev/hidraw*` exposed by the kernel HID stack | Raw report send and receive, without having to understand USB | Character-device permission (a udev group) | The simplest path for an HID device when you "only use reports and do not change the protocol" |
| **usbfs ioctl** | ioctl directly on `/dev/bus/usb/BB/DD` (what libusb sits on) | `USBDEVFS_CONTROL` (synchronous control transfer), `USBDEVFS_SUBMITURB`/`USBDEVFS_REAPURB` (asynchronous bulk/interrupt), `USBDEVFS_DISCARDURB` (cancel), `USBDEVFS_RESET` (port reset), `USBDEVFS_IOCTL` (used together with driver unbind) | Same as above | A tool that does not want a third-party library, or that needs a special operation (unbind a kernel driver, reset) |
| **uaccess udev tag** | The systemd-logind dynamic authorization mechanism | Not an API itself. After a device node is tagged `TAG+="uaccess"`, permission is **granted dynamically to the user logged in at the current seat** (the replacement, on modern distributions, for static MODE/GROUP authorization) | A udev rule | Shipping a udev rule for a desktop product so "plug it in and the host application works" |

A direct usbfs skeleton (no libusb dependency):

```c
/* usbfs_demo.c — Talk to the device directly through usbfs (gcc usbfs_demo.c -o demo) */
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <linux/usbdevice_fs.h>     /* Every ioctl and struct */
#include <stdio.h>
#include <string.h>

int main(void)
{
    unsigned char buf[64];
    int fd = open("/dev/bus/usb/001/004", O_RDWR);          /* Look up bus/dev with lsusb */
    if (fd < 0) { perror("open"); return 1; }

    /* 1) Synchronous control transfer: GET_DESCRIPTOR(Config), first 9 bytes */
    struct usbdevfs_ctrltransfer ctrl = {
        .bRequestType = 0x80, .bRequest = 0x06,
        .wValue = 0x0200, .wIndex = 0, .wLength = 9,
        .timeout = 1000, .data = buf };
    if (ioctl(fd, USBDEVFS_CONTROL, &ctrl) < 0) perror("control");

    /* 2) Asynchronous bulk read: submit a URB */
    struct usbdevfs_urb urb;
    memset(&urb, 0, sizeof(urb));
    urb.type          = USBDEVFS_URB_TYPE_BULK;
    urb.endpoint      = 0x81;                               /* IN endpoint (includes the direction bit) */
    urb.buffer        = buf;
    urb.buffer_length = sizeof(buf);
    if (ioctl(fd, USBDEVFS_SUBMITURB, &urb) < 0) perror("submit");

    /* 3) Reap the completed URB (blocking REAPURB; poll or timeout uses REAPURBNDELAY) */
    struct usbdevfs_urb *done = NULL;
    if (ioctl(fd, USBDEVFS_REAPURB, &done) == 0)
        printf("recv %d bytes\n", done->actual_length);

    /* To cancel an in-flight URB midway: ioctl(fd, USBDEVFS_DISCARDURB, &urb); */
    /* Emergency reset when the device is stuck: ioctl(fd, USBDEVFS_RESET);              (triggers re-enumeration) */
    close(fd);
    return 0;
}
```

If that interface is already bound by a kernel class driver, first send `USBDEVFS_DISCONNECT` through `USBDEVFS_IOCTL` to kick the driver off (this is what libusb's `libusb_kernel_driver_active`/`detach_kernel_driver` do internally), or use the sysfs unbind in [Operating System USB Support](02-操作系统USB支持.md).

### 2.2 A minimal kernel-mode driver skeleton

When you need kernel-level integration (as a standard device class, deeply custom error recovery, or to be consumed by another kernel subsystem), write a `usb_driver` client driver. A skeleton of about 50–70 lines (**the kernel-version API follows the [kernel documentation](https://www.kernel.org/doc/html/latest/driver-api/usb/index.html)**):

```c
/* my_usb.c — Minimal Linux USB client-driver skeleton */
#include <linux/module.h>
#include <linux/usb.h>

#define MY_VID 0x1234
#define MY_PID 0x5678
#define BUFLEN 512

struct my_dev {
    struct usb_device *udev;
    struct urb        *urb;
    unsigned char     *buf;
    dma_addr_t         dma;
};

static void bulk_in_complete(struct urb *urb)      /* Completion callback: atomic context */
{
    struct my_dev *dev = urb->context;

    switch (urb->status) {
    case 0:                     /* Success: urb->actual_length bytes are in urb->transfer_buffer */
        break;
    case -ECONNRESET: case -ENOENT: case -ESHUTDOWN:
        return;                 /* Cancelled, or the device is already gone: must not resubmit */
    default:                    /* Other errors: production code should rate-limit retries or reset and recover */
        break;
    }
    usb_submit_urb(urb, GFP_ATOMIC);   /* Example: a simple receive loop */
}

static int my_probe(struct usb_interface *intf, const struct usb_device_id *id)
{
    struct usb_device *udev = interface_to_usbdev(intf);
    struct usb_endpoint_descriptor *ep;
    struct my_dev *dev;
    int ret;

    ret = usb_find_bulk_in_endpoint(intf->cur_altsetting, &ep);  /* Production code should validate each descriptor */
    if (ret)
        return ret;

    dev = kzalloc(sizeof(*dev), GFP_KERNEL);
    if (!dev)
        return -ENOMEM;
    dev->udev = usb_get_dev(udev);
    dev->buf  = usb_alloc_coherent(dev->udev, BUFLEN, GFP_KERNEL, &dev->dma);
    dev->urb  = usb_alloc_urb(0, GFP_KERNEL);
    if (!dev->buf || !dev->urb)
        goto err;

    usb_fill_bulk_urb(dev->urb, dev->udev,
                      usb_rcvbulkpipe(dev->udev, ep->bEndpointAddress),
                      dev->buf, BUFLEN, bulk_in_complete, dev);
    usb_set_intfdata(intf, dev);
    return usb_submit_urb(dev->urb, GFP_KERNEL);     /* Submit, then receive asynchronously */
err:
    usb_free_urb(dev->urb);
    usb_free_coherent(dev->udev, BUFLEN, dev->buf, dev->dma);
    usb_put_dev(dev->udev);
    kfree(dev);
    return -ENOMEM;
}

static void my_disconnect(struct usb_interface *intf)
{
    struct my_dev *dev = usb_get_intfdata(intf);

    usb_kill_urb(dev->urb);                    /* Wait for the in-flight URB to finish before freeing */
    usb_free_urb(dev->urb);
    usb_free_coherent(dev->udev, BUFLEN, dev->buf, dev->dma);
    usb_put_dev(dev->udev);
    kfree(dev);
}

static const struct usb_device_id my_ids[] = {
    { USB_DEVICE(MY_VID, MY_PID) },
    { }                                        /* Terminator entry */
};
MODULE_DEVICE_TABLE(usb, my_ids);              /* Supports hotplug autoload */

static struct usb_driver my_driver = {
    .name       = "my_usb",
    .id_table   = my_ids,
    .probe      = my_probe,
    .disconnect = my_disconnect,
};
module_usb_driver(my_driver);                  /* Register and unregister in one step */
MODULE_LICENSE("GPL");
```

The companion Makefile is one line: `obj-m += my_usb.o && make -C /lib/modules/$(uname -r)/build M=$PWD modules`.

**DKMS packaging in one sentence**: put the source in `/usr/src/my_usb-1.0/` (with a `Makefile` and a `dkms.conf` that declares `PACKAGE_NAME/VERSION` and the `MAKE/INSTALL` commands), then run `sudo dkms add -m my_usb -v 1.0 && sudo dkms build -m my_usb -v 1.0 && sudo dkms install -m my_usb -v 1.0`. After that, DKMS rebuilds and reinstalls automatically on every kernel upgrade. That is the de facto standard for shipping a kernel module as a product.

## 3. Closing comparison of the two platforms

| Dimension | macOS | Linux |
|---|---|---|
| First choice for driverless user space | libusb (IOUSBHost backend) or direct IOKit access | libusb (usbfs backend) / hidraw |
| Permission model | entitlement + signing + notarization; restricted capabilities are requested from Apple | File permissions + udev rules (MODE/GROUP or uaccess); the administrator decides |
| Official driver path | DriverKit (DEXT); kext is retired | A kernel `usb_driver` client driver, distributed with DKMS |
| Cost of a kernel crash | A DEXT user-space process crash does not affect the system | oops/panic; watch URB and memory lifetimes |
| Hotplug | IOKit notification (IOServiceAddMatchingNotification) | udev/netlink (wrapped by libusb_hotplug) |
| Capture | No native capture (see [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)) | usbmon + Wireshark, native |

The shared rule of thumb: **if user space will do it, do not enter the kernel**. The official driver path on both platforms (a DEXT / a DKMS module) is the last resort. First get the protocol running and the descriptors stable in user space (see [Hands-on: A Cross-Platform libusb Host Program](06-实战-libusb主机程序.md) and [Hands-on: Linux USB Gadget (configfs) and usbip](07-实战-LinuxGadget与usbip.md)), and only then decide whether to move down.

## Related nodes

- [Operating System USB Support](02-操作系统USB支持.md): the three-platform component map and a udev-rule lookup
- [libusb and User-Space Access](04-libusb与用户态访问.md): the unified cross-platform API, the common shortcut for both platforms in this article
- [Hands-on: A Cross-Platform libusb Host Program](06-实战-libusb主机程序.md) · [Hands-on: Linux USB Gadget (configfs) and usbip](07-实战-LinuxGadget与usbip.md): hands-on pieces you can run directly
- [../70-枝干-调试测试与安全/04-USB安全与BadUSB.md](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md): why the platform permission model is "tight"
- [../10-树干-USB核心/10-电源管理与挂起唤醒.md](../10-树干-USB核心/10-电源管理与挂起唤醒.md): the protocol-layer constraints of suspend and wakeup
