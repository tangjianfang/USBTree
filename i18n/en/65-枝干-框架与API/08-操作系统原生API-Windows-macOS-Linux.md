---
title: "Native USB/HID APIs of the Operating System: Windows, macOS, and Linux"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/08-操作系统原生API-Windows-macOS-Linux.md
---
# Native USB/HID APIs of the Operating System: Windows, macOS, and Linux

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Native API] → leaf
> ⬆️ Back: [Frameworks and APIs · Branch Index](00-索引.md)

Every framework ends up calling these native APIs. Once you understand them, you can explain "why WebHID and HID.dll behave differently" and "why libusb on Windows has to change the driver." Driver development (KMDF/UMDF/DriverKit/kernel modules) is in [Windows driver development](../60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md) and [macOS and Linux host development](../60-枝干-主机侧与实现/09-macOS与Linux主机开发.md). This article covers only interfaces that **an application can call directly, without writing a driver**.

## 1. Supported-scope overview

| Platform | General USB (vendor class) | HID report level | Device enumeration and notification |
|---|---|---|---|
| Windows (Win32) | **WinUSB** (`winusb.dll`: `WinUsb_Initialize`, `WinUsb_ControlTransfer`, `WinUsb_ReadPipe`, `WinUsb_WritePipe`…) | **HID.dll** (`HidD_*` / `HidP_*`) + `CreateFile`/`ReadFile`/`WriteFile` | **SetupAPI** (`SetupDiGetClassDevs`…), **CfgMgr32** (`CM_Get_Device_Interface_List`, `CM_Register_Notification`) |
| Windows (WinRT) | `Windows.Devices.Usb` (`UsbDevice`) | `Windows.Devices.HumanInterfaceDevice` (`HidDevice`) | `Windows.Devices.Enumeration` (`DeviceInformation`, `DeviceWatcher`) |
| macOS | **IOUSBHost** framework (macOS 10.15+: `IOUSBHostDevice`, `IOUSBHostInterface`, `IOUSBHostPipe`); the older IOKit `IOUSBLib` | **IOHIDManager / IOHIDDevice** (IOKit); **CoreHID** (macOS 15+: `HIDDeviceManager`, `HIDDeviceClient`, `HIDVirtualDevice`) | IOKit matching notifications (`IOServiceAddMatchingNotification`) |
| Linux | **usbfs**: `/dev/bus/usb/BBB/DDD` + `USBDEVFS_*` ioctl | **hidraw**: `/dev/hidrawN` + `HIDIOC*` ioctl | **udev** (libudev / netlink) |

## 2. Architecture and implementation

```mermaid
flowchart LR
    %% size: large — full architecture; splitting it would lose the cross-layer comparison
  subgraph WIN["Windows"]
    A1["Application"] --> W1["winusb.dll<br/>WinUsb_*"] --> W2["winusb.sys<br/>(KMDF generic driver)"]
    A1 --> H1["hid.dll<br/>HidD_* · ReadFile/WriteFile"] --> H2["hidclass.sys + hidusb.sys"]
    A1 --> S1["SetupAPI / CfgMgr32<br/>device-interface GUID enumeration"]
    W2 --> U1["usbccgp.sys (composite) →<br/>usbhub3.sys → usbxhci.sys"]
    H2 --> U1
  end
  subgraph MAC["macOS"]
    B1["Application"] --> M1["IOUSBHost.framework"] --> M3["IOUSBHostFamily (kernel)"]
    B1 --> M2["IOHIDManager / CoreHID"] --> M4["IOHIDFamily → IOUSBHostHIDDevice"]
    M4 --> M3
  end
  subgraph LNX["Linux"]
    C1["Application"] --> L1["open /dev/bus/usb/...<br/>ioctl USBDEVFS_SUBMITURB"] --> L3["usbcore (devio.c)"]
    C1 --> L2["open /dev/hidrawN<br/>ioctl HIDIOCGFEATURE"] --> L4["hid-core → usbhid"] --> L3
  end
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
    class A1,W1,W2,H1,H2,S1,U1 os
    class B1,M1,M3,M2,M4 state
    class C1,L1,L3,L2,L4 note
```

### Windows points

1. **Enumeration in two steps**: first use `SetupDiGetClassDevs(&GUID_DEVINTERFACE_HID or a custom DeviceInterfaceGUID, …, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE)` or `CM_Get_Device_Interface_List` to get the device-interface path, then `CreateFile` to open it. The HID interface GUID can also be obtained with `HidD_GetHidGuid`; a WinUSB device's GUID comes from the INF or from the `DeviceInterfaceGUIDs` registry value written by an MS OS descriptor.
2. **HID is split by top-level collection**: the Windows HID class driver creates a separate device interface for each TLC (the path contains `&col01`, `&col02`…). A native program sees "multiple HID devices"; WebHID sees "one device with multiple collections."
3. **Keyboards and mice are exclusive**: the system opens keyboard and mouse TLCs exclusively. An application can open them only with zero access rights (`dwDesiredAccess = 0`) to query properties (`HidD_GetAttributes` and similar), and cannot `ReadFile`.
4. **Report buffers**: `InputReportByteLength`, `OutputReportByteLength`, and `FeatureReportByteLength` returned by `HidP_GetCaps` all **include the report ID byte**; the buffer for `HidD_GetFeature`/`HidD_SetFeature` must be that length, with the report ID in byte 0 (0 when the device does not use report IDs).
5. **Hotplug**: Win32 uses `CM_Register_Notification` (recommended) or the window message `WM_DEVICECHANGE` + `RegisterDeviceNotification`; WinRT uses `DeviceWatcher`.
6. **WinRT limits**: a packaged app (UWP/MSIX) that accesses HID must declare VID/PID and Usage Page with the `humaninterfacedevice` device capability in the manifest; accessing USB requires the `usb` device capability, and the device must be bound to WinUSB.

### macOS points

1. **IOUSBHost** (Apple documentation: "Create host-mode user space drivers for USB devices"): `IOUSBHostDevice` claims the device, selects the configuration, and sends device requests; `IOUSBHostInterface` accesses interfaces; `IOUSBHostPipe` does control/bulk/interrupt/isochronous I/O and Streams. The framework also contains controller-interface classes such as `IOUSBHostCIController`, `IOUSBHostCIDevice`, and `IOUSBHostCIEndpoint` (related to virtual-USB research; details follow Apple's documentation).
2. **IOHIDManager**: enumerate with a matching dictionary (VID/PID/UsagePage/Usage); `IOHIDDeviceSetReport` / `IOHIDDeviceGetReport` read and write reports; passing `kIOHIDOptionsTypeSeizeDevice` to `IOHIDDeviceOpen` seizes the device.
3. **CoreHID** (macOS 15+, Swift): `HIDDeviceManager` discovers devices, `HIDDeviceClient` sends and receives reports (`dispatchSetReportRequest(type:id:data:timeout:)`, `dispatchGetReportRequest(type:id:timeout:)`, `monitorNotifications(reportIDsToMonitor:elementsToMonitor:)`), and `HIDVirtualDevice` can **create a virtual HID device in user space** — you can simulate a keyboard, mouse, or gamepad for testing without writing a driver.
4. **Privacy**: reading keyboard-class input requires the user to grant "Input Monitoring" (TCC).

### Linux points

1. **usbfs**: `USBDEVFS_CONTROL` (synchronous control transfer), `USBDEVFS_BULK`, `USBDEVFS_SUBMITURB`/`USBDEVFS_REAPURBNDELAY` (asynchronous URB), `USBDEVFS_CLAIMINTERFACE`, `USBDEVFS_DISCONNECT` (unbind a kernel driver). The Linux backend of libusb is a wrapper around this.
2. **hidraw**: `read()` gets an input report (with a report ID as the first byte, if the device uses report IDs), `write()` sends an output report; `HIDIOCGRDESCSIZE` / `HIDIOCGRDESC` read the report descriptor; `HIDIOCGRAWINFO` reads the bus type and VID/PID; `HIDIOCSFEATURE(len)` / `HIDIOCGFEATURE(len)` read and write feature reports.
3. **Permissions**: a udev rule, for example `SUBSYSTEM=="hidraw", ATTRS{idVendor}=="1532", TAG+="uaccess"`.
4. **Virtual devices**: `uhid` (user-space HID device) and `uinput`; at the USB level, use a gadget (see [Linux Gadget and usbip](../60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md)).

## 3. Permissions and security model, compared

| Platform | Can a normal user open a vendor USB device directly? | Can it read keyboard input reports? | Create a virtual HID in user space? |
|---|---|---|---|
| Windows | Yes, provided the device is bound to WinUSB | No (the system holds it exclusively) | Requires a driver (such as the VHF framework, which is driver development) |
| macOS | Yes (an interface with no kernel-driver match) | Requires the "Input Monitoring" grant | Yes (CoreHID `HIDVirtualDevice`, macOS 15+) |
| Linux | Requires a udev rule | hidraw can read it (permission is enough; it is not exclusive) | Yes (`/dev/uhid`, permission required) |

## 4. Limits and pitfalls

- **Windows overlapped I/O**: a HID read must use overlapped I/O or a dedicated thread, otherwise `ReadFile` blocks until the next input report; call `CancelIoEx` before closing the handle.
- **WinUSB single open**: the same device can be `WinUsb_Initialize`d by only one process; a debug tool and the application will contend.
- **The length of `WinUsb_ReadPipe`**: if the read buffer is not an integer multiple of `MaximumPacketSize`, a full packet from the device errors; you can set pipe policies such as `ALLOW_PARTIAL_READS` and `RAW_IO` (`WinUsb_SetPipePolicy`).
- **macOS kernel drivers already hold the interface**: HID, audio, and mass-storage interfaces are matched by system drivers, and IOUSBHost cannot claim them directly.
- **Linux hidraw report IDs**: hidraw read and write data both carry a report ID as the first byte (when the device uses report IDs), which differs from WebHID's `inputreport.data`.

## 5. Practical code samples

```c
/* Example: Windows HID.dll reads and writes a feature report (MSVC: link hid.lib setupapi.lib) */
#include <windows.h>
#include <setupapi.h>
#include <hidsdi.h>
#include <hidpi.h>
#include <stdio.h>

int main(void) {
  GUID hidGuid; HidD_GetHidGuid(&hidGuid);
  HDEVINFO set = SetupDiGetClassDevsW(&hidGuid, NULL, NULL, DIGCF_PRESENT | DIGCF_DEVICEINTERFACE);
  SP_DEVICE_INTERFACE_DATA ifd = { sizeof ifd };
  for (DWORD i = 0; SetupDiEnumDeviceInterfaces(set, NULL, &hidGuid, i, &ifd); ++i) {
    DWORD need = 0;
    SetupDiGetDeviceInterfaceDetailW(set, &ifd, NULL, 0, &need, NULL);
    PSP_DEVICE_INTERFACE_DETAIL_DATA_W det = malloc(need);
    det->cbSize = sizeof *det;
    if (!SetupDiGetDeviceInterfaceDetailW(set, &ifd, det, need, NULL, NULL)) { free(det); continue; }
    HANDLE h = CreateFileW(det->DevicePath, GENERIC_READ | GENERIC_WRITE,
                           FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    free(det);
    if (h == INVALID_HANDLE_VALUE) continue;          /* keyboard/mouse TLCs fail here */
    HIDD_ATTRIBUTES a = { sizeof a };
    PHIDP_PREPARSED_DATA pp; HIDP_CAPS caps;
    if (HidD_GetAttributes(h, &a) && a.VendorID == 0x1532 &&          /* example VID */
        HidD_GetPreparsedData(h, &pp)) {
      HidP_GetCaps(pp, &caps);
      if (caps.UsagePage == 0xFF00 && caps.FeatureReportByteLength) {
        BYTE buf[256] = {0};
        buf[0] = 0x05;                                  /* put the report ID in byte 0 */
        buf[1] = 0x01;                                  /* example command */
        HidD_SetFeature(h, buf, caps.FeatureReportByteLength);
        ZeroMemory(buf, sizeof buf); buf[0] = 0x05;
        if (HidD_GetFeature(h, buf, caps.FeatureReportByteLength))
          printf("feature[1]=%02X len=%u\n", buf[1], caps.FeatureReportByteLength);
      }
      HidD_FreePreparsedData(pp);
    }
    CloseHandle(h);
  }
  SetupDiDestroyDeviceInfoList(set);
}
```

```c
/* Example: Linux hidraw reads and writes a feature report and the report descriptor */
#include <fcntl.h>
#include <linux/hidraw.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(int argc, char **argv) {
  int fd = open(argc > 1 ? argv[1] : "/dev/hidraw0", O_RDWR);
  if (fd < 0) { perror("open"); return 1; }
  struct hidraw_devinfo info; ioctl(fd, HIDIOCGRAWINFO, &info);
  printf("bus=%u vid=%04hx pid=%04hx\n", info.bustype, info.vendor, info.product);

  int size = 0; ioctl(fd, HIDIOCGRDESCSIZE, &size);
  struct hidraw_report_descriptor rd = { .size = size };
  ioctl(fd, HIDIOCGRDESC, &rd);
  printf("report descriptor %d bytes, first item %02x\n", size, rd.value[0]);

  unsigned char buf[65] = { 0x05, 0x01 };                 /* [report ID, command...] */
  if (ioctl(fd, HIDIOCSFEATURE(sizeof buf), buf) < 0) perror("SFEATURE");
  buf[0] = 0x05;
  int n = ioctl(fd, HIDIOCGFEATURE(sizeof buf), buf);     /* the returned length includes the report ID */
  printf("GFEATURE %d bytes\n", n);
  close(fd);
}
```

```swift
// Example: macOS 15+ CoreHID finds a vendor collection and reads and writes a feature report (signatures taken from Apple's CoreHID documentation)
import CoreHID

let manager = HIDDeviceManager()
let criteria = HIDDeviceManager.DeviceMatchingCriteria(
  primaryUsage: HIDUsage(page: 0xFF00, usage: 0x01))       // vendor-defined collection
for try await note in await manager.monitorNotifications(matchingCriteria: [criteria]) {
  guard case .deviceMatched(let ref) = note,
        let client = HIDDeviceClient(deviceReference: ref) else { continue }
  let id = HIDReportID(rawValue: 5)                         // the report ID is passed separately
  try await client.dispatchSetReportRequest(type: .feature, id: id,
                                            data: Data([0x01, 0x02]), timeout: nil)
  let reply = try await client.dispatchGetReportRequest(type: .feature, id: id, timeout: nil)
  print("feature:", reply as NSData)
}
```

## References

- WinUSB: <https://learn.microsoft.com/windows-hardware/drivers/usbcon/using-winusb-api-to-communicate-with-a-usb-device> · <https://learn.microsoft.com/windows/win32/api/winusb/>
- HID clients (HidD/HidP, TLC, exclusive-access rules): <https://learn.microsoft.com/windows-hardware/drivers/hid/introduction-to-hid-concepts> · <https://learn.microsoft.com/windows-hardware/drivers/hid/top-level-collections> · <https://learn.microsoft.com/windows-hardware/drivers/hid/keyboard-and-mouse-hid-client-drivers>
- CfgMgr32 notifications: <https://learn.microsoft.com/windows/win32/api/cfgmgr32/nf-cfgmgr32-cm_register_notification>
- WinRT: <https://learn.microsoft.com/uwp/api/windows.devices.humaninterfacedevice> · <https://learn.microsoft.com/uwp/api/windows.devices.usb> · HID device capability <https://learn.microsoft.com/uwp/schemas/appxpackage/how-to-specify-device-capabilities-for-hid>
- Apple: IOUSBHost <https://developer.apple.com/documentation/iousbhost> · CoreHID <https://developer.apple.com/documentation/corehid> · IOKit HID <https://developer.apple.com/documentation/iokit>
- Linux: hidraw <https://docs.kernel.org/hid/hidraw.html> · uhid <https://docs.kernel.org/hid/uhid.html> · USB host-side API (usbfs) <https://docs.kernel.org/driver-api/usb/usb.html>

## Related nodes

- [Operating-system USB support](../60-枝干-主机侧与实现/02-操作系统USB支持.md) · [Windows USB driver development](../60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md) · [macOS and Linux host development](../60-枝干-主机侧与实现/09-macOS与Linux主机开发.md)
- Measured differences: [12-实战案例-外设控制七例](12-实战案例-外设控制七例.md) (case 5)
