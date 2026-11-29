---
title: "Windows USB Driver Development"
layer: 枝干/主机侧与实现
doc-path: 60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md
---
# Windows USB Driver Development

> 🌿 Place in the knowledge tree: Trunk → Branch [Host Side and Implementation] → Leaf
> ⬆️ Back: [../10-树干-USB核心/02-体系架构与分层模型.md](../10-树干-USB核心/02-体系架构与分层模型.md) · Cached specification index: [../80-参考资料/README.md](../80-参考资料/README.md)
> Prerequisites: [Operating System USB Support](02-操作系统USB支持.md) (the WDF/WinUSB overview) · [libusb and User-Space Access](04-libusb与用户态访问.md) (the cross-platform alternative)

Before writing a Windows USB driver, answer one question: **can you avoid writing one**. Standard classes (HID/CDC-ACM/MSC/UVC) and WinUSB devices that carry an MS OS descriptor are all driverless. Only a need for low latency, special power management, or filtering an existing driver stack falls back to the kernel. This article gives a selection decision tree, a continuous-reader skeleton for the KMDF USB target model, a comparison of the two driverless paths, and power and debugging points. API details evolve with the WDK version; **the official Microsoft Learn documentation is authoritative**.

## 1. Driver-selection decision tree

```mermaid
flowchart TB
    A["Custom USB device needs host software"] --> B(["Can a standard class be used?<br/>HID / CDC-ACM / MSC / UVC"])
    B -->|"yes"| C["Driverless<br/>the OS built-in class driver binds directly"]
    B -->|"no"| D(["Single interface + simple I/O?<br/>modest throughput and latency"])
    D -->|"yes"| E["WinUSB in user mode<br/>C#/.NET or C++ WinUsb_Xxx"]
    D -->|"no"| F(["Is a user-mode driver acceptable?<br/>low latency / special power policy"])
    F -->|"yes"| G["UMDF 2.x user-mode driver<br/>the same programming model as KMDF"]
    F -->|"kernel level required"| H["KMDF kernel driver<br/>add a filter only when controlling an existing stack"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class A,C,E,G,H state
    class B,D,F decision
```

Capability boundaries of each path:

| Path | Where it runs | Signature / install | Typical use | Limits |
|---|---|---|---|---|
| Standard class, driverless | OS built-in class driver | None | HID data collection, CDC serial, UVC camera | Message format is constrained by the class protocol |
| WinUSB in user mode | Application process (winusb.dll → winusb.sys) | An MS OS descriptor on the device, or a single INF, is enough | Sample devices, JTAG/ISP tools, instrument control | No kernel power or timing guarantee; it contends for the device with other programs |
| UMDF 2.x driver | User-mode host process (WUDFHost.exe) | The driver package must be signed | A finished device with modest throughput that needs a uniform install and power policy | Throughput is limited by the user-mode round trip |
| KMDF driver (including a filter) | Kernel | The driver package must be signed (outside HLK, WHQL or attestation signing is recommended) | Low-latency acquisition, DMA, filtering usbccgp or a class driver | A crash is a blue screen; development cost is the highest |

The smallest WinUSB user-mode call chain (C++; C#/.NET through P/Invoke or an official WinUSB wrapper library is the same idea, and interface names follow the official documentation):

```cpp
HANDLE h = CreateFile(L"\\\\?\\usb#vid_1234&pid_5678#...#{f72fe0d4-cbcb-402d-944e-ab0c1a2f4d2a}",
                      GENERIC_WRITE | GENERIC_READ, 0, NULL, OPEN_EXISTING,
                      FILE_ATTRIBUTE_NORMAL | FILE_FLAG_OVERLAPPED, NULL);
WINUSB_INTERFACE_HANDLE w;
WinUsb_Initialize(h, &w);                    /* Open the default interface */
UCHAR alt = 0; WinUsb_AbortPipe(w, 0x81);
ULONG len = 64; UCHAR buf[64];
WinUsb_ReadPipe(w, 0x81, buf, len, &len, NULL);   /* Receive on a bulk or interrupt pipe */
WinUsb_Free(w); CloseHandle(h);
```

## 2. The KMDF USB target model

KMDF abstracts a USB device as three target objects. The driver does not touch URBs; it sends requests to these objects:

| Object | Create / get API | Meaning |
|---|---|---|
| `WDFUSBDEVICE` | `WdfUsbTargetDeviceCreate` (UMDF 2.x uses `WdfUsbTargetDeviceCreateWithParameters`) | The I/O target for the whole USB device; send control requests, select a configuration |
| `WDFUSBINTERFACE` | Obtained from `WDF_USB_DEVICE_SELECT_CONFIG_PARAMS` after selecting a configuration; change the setting with `WdfUsbInterfaceSelectSetting` | One interface (the alternate setting is already selected) |
| `WDFUSBPIPE` | `WdfUsbInterfaceGetConfiguredPipe` | One endpoint pipe: reads, writes, interrupt, and isochronous all go through it |

Callback chain and initialization order:

```mermaid
flowchart TB
    A["DriverEntry<br/>WdfDriverCreate"] --> B["EvtDriverDeviceAdd<br/>SetExclusive / interface GUID / queue"]
    B --> C["WdfDeviceCreate"] --> D["EvtDevicePrepareHardware<br/>create the USB target / select config / set up the continuous reader"]
    D --> E["EvtDeviceD0Entry<br/>WdfIoTargetStart"]
    E --> F["Running: reader callback + EvtIoRead forwarding"]
    F --> G["EvtDeviceD0Exit<br/>WdfIoTargetStop"]
    G --> H["EvtDeviceReleaseHardware<br/>release hardware resources"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class A,B,C,D,E,F,G,H state
```

### 2.1 Continuous Reader skeleton

The usual pattern for an interrupt IN endpoint: the framework pre-posts N read requests on the pipe, and data arrival is a callback, avoiding high-rate allocation and submission. A compilable-level skeleton of about 60–80 lines follows (**the WDF version and DDI signatures follow the official documentation**):

```c
/* myusb.c — KMDF USB driver skeleton: interrupt IN uses the continuous reader; bulk IN is forwarded via EvtIoRead */
#include <wdm.h>
#include <wdf.h>
#include <usb.h>

#define VENDOR_ID 0x1234
#define PRODUCT_ID 0x5678
#define BULK_BUF_MAX 4096

DEFINE_GUID(GUID_DEVINTERFACE_MYUSB, 0x11111111,0x2222,0x3333,0x44,0x44,0x55,0x55,0x55,0x55,0x55,0x55);

typedef struct _DEVICE_CONTEXT {
    WDFUSBDEVICE    UsbDevice;        /* The three WDF USB target objects */
    WDFUSBINTERFACE UsbInterface;
    WDFUSBPIPE      InterruptInPipe;  /* Host of the continuous reader */
    WDFUSBPIPE      BulkInPipe;       /* EvtIoRead forward target */
} DEVICE_CONTEXT, *PDEVICE_CONTEXT;

WDF_DECLARE_CONTEXT_TYPE_WITH_NAME(DEVICE_CONTEXT, GetDeviceContext)

/* Continuous-reader receive callback (the data is already in the buffer) */
static VOID EvtIntInReadComplete(WDFUSBPIPE Pipe, WDFMEMORY Buffer,
                                 size_t Offset, size_t NumBytesTransferred, PVOID Ctx)
{
    PDEVICE_CONTEXT ctx = GetDeviceContext((WDFDEVICE)Ctx);
    UNREFERENCED_PARAMETER(Pipe); UNREFERENCED_PARAMETER(ctx);
    /* Example: take the memory pointer and parse the report; production code should queue it and handle it from a work item */
    UCHAR *p = (UCHAR *)WdfMemoryGetBuffer(Buffer, NULL) + Offset;
    UNREFERENCED_PARAMETER(p);
    /* After the data is consumed there is nothing to resubmit: the framework posts the next read */
}

/* Reader-failure callback: return TRUE to let the framework retry, FALSE to stop the reader */
static BOOLEAN EvtReadersFailed(WDFUSBPIPE Pipe, NTSTATUS Status, USBD_STATUS UsbdStatus)
{
    UNREFERENCED_PARAMETER(Pipe); UNREFERENCED_PARAMETER(UsbdStatus);
    return NT_SUCCESS(Status);
}

/* Queue read request → bulk IN pipe */
static VOID EvtIoRead(WDFQUEUE Queue, WDFREQUEST Request, size_t Length)
{
    PDEVICE_CONTEXT ctx = GetDeviceContext(WdfIoQueueGetDevice(Queue));
    WDF_MEMORY_DESCRIPTOR md;
    WDF_REQUEST_SEND_OPTIONS opt;
    NTSTATUS st;

    if (Length > BULK_BUF_MAX) { WdfRequestCompleteWithInformation(Request, STATUS_INVALID_PARAMETER, 0); return; }
    WDF_MEMORY_DESCRIPTOR_INIT_HANDLE(&md, WdfRequestGetOutputMemory(Request), NULL);
    st = WdfUsbTargetPipeFormatRequestForRead(ctx->BulkInPipe, Request, &md, NULL);
    if (!NT_SUCCESS(st)) { WdfRequestComplete(Request, st); return; }
    WDF_REQUEST_SEND_OPTIONS_INIT(&opt, WDF_REQUEST_SEND_OPTION_TIMEOUT);
    opt.Timeout = WDF_REL_TIMEOUT_IN_SEC(5);
    if (!WdfRequestSend(Request, WdfUsbTargetPipeGetIoTarget(ctx->BulkInPipe), &opt))
        WdfRequestCompleteWithInformation(Request, WdfRequestGetStatus(Request), 0);
}

static NTSTATUS EvtDeviceAdd(WDFDRIVER Driver, PWDFDEVICE_INIT pInit)
{
    WDF_OBJECT_ATTRIBUTES attrs;
    WDF_IO_QUEUE_CONFIG qCfg;
    WDF_PNPPOWER_EVENT_CALLBACKS pnp;
    WDFDEVICE device;
    NTSTATUS st;

    WDF_PNPPOWER_EVENT_CALLBACKS_INIT(&pnp);
    pnp.EvtDevicePrepareHardware = EvtDevicePrepareHardware;
    pnp.EvtDeviceReleaseHardware = NULL;             /* Simplified skeleton; production must implement this */
    WdfDeviceInitSetPnpPowerEventCallbacks(pInit, &pnp);
    WdfDeviceInitSetExclusive(pInit, TRUE);          /* Exclusive open, so several processes cannot access it at once */

    WDF_OBJECT_ATTRIBUTES_INIT_CONTEXT_TYPE(&attrs, DEVICE_CONTEXT);
    st = WdfDeviceCreate(&pInit, &attrs, &device);
    if (!NT_SUCCESS(st)) return st;
    st = WdfDeviceCreateDeviceInterface(device, &GUID_DEVINTERFACE_MYUSB, NULL);
    if (!NT_SUCCESS(st)) return st;

    WDF_IO_QUEUE_CONFIG_INIT_DEFAULT_QUEUE(&qCfg, WdfIoQueueDispatchSequential);
    qCfg.EvtIoRead = EvtIoRead;
    return WdfIoQueueCreate(device, &qCfg, WDF_NO_OBJECT_ATTRIBUTES, WDF_NO_HANDLE);
}

static NTSTATUS EvtDevicePrepareHardware(WDFDEVICE Device, WDFCMRESLIST R1, WDFCMRESLIST R2)
{
    PDEVICE_CONTEXT ctx = GetDeviceContext(Device);
    WDF_USB_DEVICE_SELECT_CONFIG_PARAMS sel;
    WDF_USB_CONTINUOUS_READER_CONFIG reader;
    NTSTATUS st;

    st = WdfUsbTargetDeviceCreate(Device, WDF_NO_OBJECT_ATTRIBUTES, &ctx->UsbDevice); /* UMDF2 uses the WithParameters variant */
    if (!NT_SUCCESS(st)) return st;
    WDF_USB_DEVICE_SELECT_CONFIG_PARAMS_INIT_SINGLE_INTERFACE(&sel);
    st = WdfUsbTargetDeviceSelectConfig(ctx->UsbDevice, WDF_NO_OBJECT_ATTRIBUTES, &sel);
    if (!NT_SUCCESS(st)) return st;
    ctx->UsbInterface    = sel.Types.SingleInterface.ConfiguredUsbInterface;
    ctx->InterruptInPipe = WdfUsbInterfaceGetConfiguredPipe(ctx->UsbInterface, 0, NULL); /* Index follows your own descriptor */
    ctx->BulkInPipe      = WdfUsbInterfaceGetConfiguredPipe(ctx->UsbInterface, 1, NULL);
    if (ctx->InterruptInPipe == NULL || ctx->BulkInPipe == NULL) return STATUS_INVALID_DEVICE_STATE;

    /* When a non-default alternate setting is needed, reselect here with WdfUsbInterfaceSelectSetting() */
    WDF_USB_CONTINUOUS_READER_CONFIG_INIT(&reader, EvtIntInReadComplete, Device, 8); /* The report is 8 bytes */
    reader.BufferCount = 8;                                    /* Pre-post 8 read requests */
    reader.EvtUsbTargetPipeReadersFailed = EvtReadersFailed;
    return WdfUsbTargetPipeConfigContinuousReader(ctx->InterruptInPipe, &reader); /* The buffer must be an integer multiple of MaxPacketSize */
}

NTSTATUS DriverEntry(PDRIVER_OBJECT DriverObject, PUNICODE_STRING RegistryPath)
{
    WDF_DRIVER_CONFIG cfg;
    WDF_DRIVER_CONFIG_INIT(&cfg, EvtDeviceAdd);
    return WdfDriverCreate(DriverObject, RegistryPath, WDF_NO_OBJECT_ATTRIBUTES, &cfg, WDF_NO_HANDLE);
}
```

The companion is to call `WdfIoTargetStart(WdfUsbTargetPipeGetIoTarget(ctx->InterruptInPipe))` in `EvtDeviceD0Entry` and `WdfIoTargetStop(...)` in `EvtDeviceD0Exit` (with the flag that waits for in-flight I/O to complete; the constant name follows the official documentation). The reader starts and stops with the I/O target. To change the alternate setting, reselect with `WdfUsbInterfaceSelectSetting` and then fetch the pipes again.

## 3. Two driverless paths: INF vs MS OS descriptors

There are two ways to make Windows bind WinUSB to a custom device. Both tell the PnP manager that "this device wants winusb":

| Dimension | The INF path | The MS OS descriptor path (WCID / MS OS 2.0) |
|---|---|---|
| Where it is configured | A driver-package file on the host | Device firmware (self-declared in a descriptor) |
| Install action | Files must be copied; "found new hardware" may pop up | Plug in and it binds automatically, zero INF |
| Maintenance cost | Edit the INF for every new VID/PID | If the firmware does not change, it never changes |
| Distribution limit | The driver package should be signed | No host-side package |
| Fits | Compatibility with old systems, cases that must install accompanying software | The first choice for a modern firmware device |

An MS OS 2.0 descriptor hangs on the BOS Platform Capability (`bcdUSB >= 0x0210`) and declares `compatibleID = "WINUSB"`. Writing it on the firmware side is the same construction as the WebUSB BOS descriptor; see [../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md). The install-binding mechanism and the hardware/compatible ID matching rules are in [Operating System USB Support](02-操作系统USB支持.md).

## 4. Power: selective suspend (Idle Usb)

KMDF implements USB selective suspend with the framework idle timer: after the device has been idle past the timeout, the framework sends the idle notification for you, and the hub suspends that port. The corresponding specification semantics are in [../10-树干-USB核心/10-电源管理与挂起唤醒.md](../10-树干-USB核心/10-电源管理与挂起唤醒.md). Skeleton:

```c
/* Call this inside EvtDeviceAdd, after WdfDeviceCreate */
static NTSTATUS SetupIdle(WDFDEVICE Device)
{
    WDF_DEVICE_POWER_POLICY_IDLE_SETTINGS idle;
    NTSTATUS st;

    WDF_DEVICE_POWER_POLICY_IDLE_SETTINGS_INIT(&idle, IdleUsbSelectiveSuspend);
    idle.IdleTimeout = 5000;                       /* After 5 s idle, request suspend (milliseconds) */
    idle.UserControlOfIdleSettings = IdleAllowUserControl;   /* Allow Device Manager / the power policy to override */
    st = WdfDeviceAssignS0IdleSettings(Device, &idle);       /* Enumeration constant names follow the official documentation */
    if (!NT_SUCCESS(st)) return st;

    /* When device firmware has set bmAttributes.bit5 (remote wakeup) and system-level (Sx) wake is required,
     * configure it with WDF_DEVICE_POWER_POLICY_SX_WAKE_SETTINGS + WdfDeviceAssignSxWakeSettings */
    return st;
}
```

Key points:

- **A continuous reader prevents idle**: the pre-posted read requests make the device always "have traffic," so IdleTimeout never arrives. When you need to suspend, `WdfIoTargetStop` first (or switch to a driver-managed idle timer and manually call `WdfDeviceStopIdle`/`WdfDeviceResumeIdle` at a quiet point in the application).
- Wake path: the device pulls Resume → the framework returns to D0 and re-enters `EvtDeviceD0Entry`, and the reader restarts with `WdfIoTargetStart`. The driver does not write a WDM power IRP.
- Selective-suspend semantics for a composite device are decided uniformly by usbccgp. A child driver only has to express the wish to be idle.

## 5. ETW logging and debugging (WPP)

The WDK's standard approach is **WPP tracing**: write `DoTraceMessage`-style record points in the source. At compile time the WPP preprocessor expands them into ETW registration and formatting metadata. At run time, collect them by GUID/flag with `tracelog`/`logman` (or TraceView), and decode with `tracefmt`/`netsh trace convert`. The overhead is low enough to leave in a shipping driver; when something goes wrong, turn the playback switch on. Minimal wiring:

```c
/* DriverEntry: */ WPP_INIT_TRACING(DriverObject, RegistryPath);   /* UMDF2 passes a context handle */
/* Unload callback: */ WPP_CLEANUP();
/* Any trace point: */ DoTraceMessage(FLAG_INFO, "select config %!STATUS!", status);
```

Dynamic debugging has two more legs: WinDbg's `!wdfkd.wdflogdump` dumps the framework's built-in black-box log directly (no WPP has to be planted in advance), and `!wdfkd.wdfusbpipe`/`wdfusbinterface` inspect pipe state. KMDF Verification On (registry/Verifier) breaks immediately on object misuse or an IRQL violation. To capture protocol-layer traffic, go back to [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md) (USBPcap/a hardware analyzer).

## 6. Common pitfalls (in WDF terms)

| Pitfall | Symptom | The right posture |
|---|---|---|
| Device access is not exclusive | Two applications open the device interface at once and their control requests step on each other | On the driver side, `WdfDeviceInitSetExclusive(TRUE)`; or open exclusively on the application side. For a composite device, watch interface ownership (after usbccgp splits it, each MI_xx binds on its own) |
| Cancelling I/O | At the instant of unplug, a callback runs again on an already-completed request, or freed memory is touched | A WDF queue automatically cancels and completes requests when the device is removed or the queue is purged. A long-waiting request on a self-managed queue needs `WdfRequestMarkCancelable` + `EvtRequestCancel`. A completed request must never be touched again |
| The "reuse a URB" misunderstanding | You want to hand-roll URB reuse the WDM way, and KMDF gives you no handle to do it | The WDF framework owns the URB. What you reuse is the **request object**: after completion, `WdfRequestReuse`, then `WdfUsbTargetPipeFormatRequestForWrite`/`WdfRequestSend`. Only when you need USB 3.x streams or a hand-built URB do you use the `WdfUsbTargetDeviceCreateWithParameters` (client-contract version) path |
| The continuous reader owns the pipe | A synchronous read on the same pipe fails or the request hangs while the reader is running | The documentation is explicit: while the reader is running, do not `WdfUsbTargetPipeReadSynchronously` or `WdfRequestSend` on that pipe. Either stop the reader or use a different pipe |
| The read buffer is not an integer multiple of the packet size | `WdfUsbTargetPipeConfigContinuousReader` returns `STATUS_INVALID_BUFFER_SIZE` | Round the buffer size to the pipe MaxPacketSize. Short packets are covered by the framework setting the `USBD_SHORT_TRANSFER_OK` semantics |
| The idle timer never fires | The device never suspends | Check whether the continuous reader was left running and whether an application holds the interface. If needed, switch to a driver-managed timer |
| Wrong IRQL in a callback | sleep or wait inside the reader callback | Each callback has a different IRQL constraint (follow the official documentation). Anything that takes time is posted to a queue or a work item |

## Related nodes

- [Operating System USB Support](02-操作系统USB支持.md): the Windows stack overview, binding rules, and error-code lookup
- [libusb and User-Space Access](04-libusb与用户态访问.md): the cross-platform alternative that needs no driver
- [../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md): the firmware-side implementation of MS OS descriptors / driverless WinUSB
- [../10-树干-USB核心/10-电源管理与挂起唤醒.md](../10-树干-USB核心/10-电源管理与挂起唤醒.md): the protocol-layer semantics of selective suspend
- [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md): driver problems eventually have to be looked at on the wire
