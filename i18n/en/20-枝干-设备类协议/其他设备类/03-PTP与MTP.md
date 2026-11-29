---
title: "PTP and MTP (Picture Transfer Protocol / Media Transfer Protocol)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/03-PTP与MTP.md
---
# PTP and MTP (Picture Transfer Protocol / Media Transfer Protocol)

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [PTP/MTP]
> ⬆️ Parent: Branch [Device class], at the same level as sibling sub-branches such as [../HID-人机接口设备/00-HID概述与定位.md]; the bulk/interrupt endpoint mechanism is in [../../10-树干-USB核心/06-四种传输类型.md]

## 1. Position

The USB "Still Image Capture Device" class carries **PTP** (Picture Transfer Protocol, ISO 15740 / PIMA 15740) on USB, used by a camera to transfer pictures and metadata to the host. Microsoft extended this into **MTP** (Media Transfer Protocol), generalizing "images" into arbitrary media/document objects. Today MTP is the default way an Android phone connects to a PC, and it is the standard protocol of the Windows phone/player ecosystem.

The relationship of the three: **ISO 15740 (PTP) + the USB Still Image class = PTP on USB; PTP + Microsoft extensions = MTP**.

## 2. Interface identification and endpoint composition

| Field | Value | Description |
|---|---|---|
| bInterfaceClass | 0x06 | Image |
| bInterfaceSubClass | 0x01 | Still Image Capture |
| bInterfaceProtocol | 0x01 | PIMA 15740 (PTP) |

Endpoint composition (3 in all):

| Endpoint | Type | Direction | Use |
|---|---|---|---|
| Bulk OUT | Bulk | Host → device | Operation-request containers, data containers (upload) |
| Bulk IN | Bulk | Device → host | Data containers (download), response containers |
| Interrupt IN | Interrupt | Device → host | Event containers (asynchronous notifications such as ObjectAdded) |

## 3. Object model: Device → Storage → Object

PTP abstracts a device into a three-level tree:

```mermaid
flowchart TB
    D["Device<br/>GetDeviceInfo describes capabilities"] --> S1["Storage ID 0x00010001<br/>built-in storage"]
    D --> S2["Storage ID 0x00020001<br/>SD card"]
    S1 --> O1["Object handle 0x00000010<br/>DCIM association object/folder"]
    O1 --> O2["Object 0x00000011<br/>IMG_0001.JPG"]
    O1 --> O3["Object 0x00000012<br/>VID_0001.MP4"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class D,S1,S2,O1,O2,O3 state
```

| Concept | Carrier | Description |
|---|---|---|
| StorageID | 32 bits | One storage volume (built-in storage / SD card); 0x00000000 means "all storage" |
| ObjectHandle | 32 bits | Object handle; 0x00000000 means "root"; 0xFFFFFFFF means "all objects" |
| Association object | ObjectFormatCode 0x3001 and others | A folder is an object whose format is "association"; the parent-child relationship is decided by ParentObject |
| ObjectFormatCode | 16 bits | Object type: 0x3000 undefined association, 0x3001 folder association, 0x3801 EXIF/JPEG, 0x3808 TIFF, 0xB982 MP4 (commonly used by MTP), 0xB901 WMA, and others |

## 4. Transaction model and container format

Every PTP operation is a three-phase transaction (the data phase may be absent):

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as Device
    Note over H,D: ① operation-request phase
    H->>D: bulk OUT: operation container (operation code + parameters)
    Note over H,D: ② data phase (optional)
    D-->>H: bulk IN: data container (image bytes of GetObject)
    Note over H,D: ③ response phase
    D-->>H: bulk IN: response container (result code)
    D--)H: interrupt IN: event container (such as ObjectAdded, independent and asynchronous)
```

A PTP container on USB uniformly starts with a 12-byte header:

| Offset | Length | Field | Description |
|---|---|---|---|
| 0 | 4 | dwLength | Total container length (little-endian) |
| 4 | 2 | Container type | 0x0001 operation/request, 0x0002 data, 0x0003 response, 0x0004 event |
| 6 | 2 | Code | Operation code / response code / event code (a data container echoes the current operation code) |
| 8 | 4 | TransactionID | Transaction number, the same across the three phases of one transaction; an event container echoes the related transaction number in this field (0 if no association is needed) |

When the data-phase length exceeds the limit, or the host wants to give up early, use `CancelTransaction` (control request 0x64) together with event code 0x4001 to cancel (control-request details are in the spec).

## 5. Core operation-code table (OperationsSupported)

| Operation code | Name | Parameter points |
|---|---|---|
| 0x1001 | GetDeviceInfo | None; returns the device capability description (version, extensions, supported operations/events/properties/format list, vendor model) |
| 0x1002 | OpenSession | Parameter SessionID (usually 1); a session must be opened before the other operations |
| 0x1003 | CloseSession | End the session |
| 0x1004 | GetStorageIDs | Returns the storage-ID array |
| 0x1005 | GetStorageInfo | Returns capacity / file-system type / description by StorageID |
| 0x1006 | GetNumObjects | Counts objects by storage/format |
| 0x1007 | GetObjectHandles | **List objects**: filter by storage ID + association handle + format code |
| 0x1008 | GetObjectInfo | Returns ObjectInfo: file name, size, format, parent object, timestamps, and so on |
| 0x1009 | GetObject | **Download the object body** (file bytes) |
| 0x100A | GetThumb | Download the thumbnail |
| 0x100B | DeleteObject | Delete an object (an association object may be recursive) |
| 0x100C | SendObjectInfo | Register object information before upload (paired with SendObject) |
| 0x100D | SendObject | Upload the object body |
| 0x100E | InitiateCapture | Trigger a capture |
| 0x1014 / 0x1015 / 0x1016 | GetDevicePropDesc / GetDevicePropValue / SetDevicePropValue | Read/set device properties (battery level, capture mode, and so on) |

The complete operation-code list is in ISO 15740 and in the value returned by the device's GetDeviceInfo.

## 6. Events (interrupt endpoint)

The device sends event containers on interrupt IN (12-byte header, type 0x0004). Common event codes:

| Event code | Name | Scene |
|---|---|---|
| 0x4002 | ObjectAdded | A new object appears after a shot (the host perceives it in real time when the camera side generates a photo) |
| 0x4003 | ObjectRemoved | An object was deleted |
| 0x4004 / 0x4005 | StoreAdded / StoreRemoved | Storage card inserted or removed |
| 0x4006 | DevicePropChanged | A device property changed |
| 0x4007 | ObjectInfoChanged | Object metadata changed |
| 0x4009 | RequestObjectTransfer | The device actively asks the host to take an object away (the "transfer right after capture" flow) |
| 0x400D | CaptureComplete | Capture finished |

Events are sent actively by the device at any moment, with no request — that is exactly why the interrupt IN endpoint exists. The complete event table is in the spec.

## 7. Response codes (ResponseCode, commonly used)

| Response code | Name |
|---|---|
| 0x2001 | OK |
| 0x2002 | General_Error |
| 0x2003 | Session_Not_Open |
| 0x2005 | Operation_Not_Supported |
| 0x2009 | Invalid_ObjectHandle |
| 0x200F | Access_Denied |
| 0x2019 | Device_Busy |

## 8. MTP: the Microsoft extensions

On top of the PTP command set, MTP adds an **object property system**, so metadata query/set does not travel with the file body:

- In GetDeviceInfo the device declares vendor extension ID = 6 (Microsoft) and the extension description "microsoft.com: 1.0;", and thereby enters MTP compatibility mode;
- New operation codes: GetObjectPropsSupported 0x9801, GetObjectPropDesc 0x9802, GetObjectPropValue 0x9803, SetObjectPropValue 0x9804, GetObjectPropList 0x9805 (bulk property query), and others;
- Common object property codes (ObjectPropCode): StorageID 0xDC01, ObjectSize 0xDC04, ObjectFileName 0xDC07, ParentObject 0xDC0B, PersistentUniqueObjectIdentifier 0xDC41, Artist 0xDC46, Title 0xDC48;
- MTP also extends device properties (such as DeviceFriendlyName 0xD402) and a large number of media format codes.

Background: MTP grew out of the Microsoft Windows Media Device Manager (WMDM) system. One design goal was to support secure transfer of media assets protected by DRM (Digital Rights Management), and phones/players still use its permission model.

## 9. Why Android moved from USB Mass Storage to MTP

| Comparison | MSC (mass storage / block level) | MTP (file level) |
|---|---|---|
| Access granularity | The host exclusively owns the **block device** and reads and writes the partition directly | The host requests by **file**, and the file system stays in the device's hands |
| Mount behavior | After USB is attached, the phone itself **must unmount** that partition, and apps cannot access storage at all | Phone storage stays available the whole time, and both sides can work at once |
| File system | Requires a file system both sides can read (FAT/exFAT); the corruption risk is the host writing it badly | The device can use its own file system such as ext4; consistency is guaranteed by the device |
| Permission/DRM | None | Access can be controlled per object, protecting copyrighted content |
| Driver | Simple and generic | The host needs an MTP stack (built into modern systems) |

MSC's "partition lock" problem is unacceptable on a smartphone (connecting USB is the same as the SD card being pulled out). This is the root reason Android moved fully to MTP starting with 4.x. MSC sub-branch details are in [../MSC-大容量存储/](../MSC-大容量存储/).

## 10. Host-side ecosystem

| Component | Description |
|---|---|
| gphoto2 / libgphoto2 | The de facto standard for camera access on Linux/macOS. Its ptp2 camlib supports PTP/MTP camera remote control and download |
| libmtp / libptp2 | Pure user-space MTP/PTP protocol libraries. libmtp has spun off a large number of player tools |
| Windows WPD | Windows Portable Devices API + the built-in MTP driver (shipped with the system since Vista) |
| macOS | Image Capture natively supports PTP; MTP needs a third-party tool (such as OpenMTP) |
| GNOME/KDE | gvfs-mtp and kio-mtp let the file manager mount an MTP device directly |

Photos transferred when an iPhone connects to a PC also travel over PTP, but with Apple-proprietary extensions layered on; full file access travels a different proprietary system (AFC, Apple File Conduit, on top of usbmuxd/lockdownd). It has nothing to do with USB device classes and is noted here only to distinguish it.

## 11. Byte-level example: OpenSession

The host opens a session (SessionID=1):

```
0C 00 00 00  01 00  02 10  01 00 00 00
│  total length 12 │ type 1 │ opcode │ TransactionID=1
│                  │ operation container │ 0x1002 │
```

The device responds with success:

```
0C 00 00 00  03 00  01 20  01 00 00 00
│           │ type 3 │ response code │ same transaction ID
│           │ response container │ 0x2001=OK │
```

## 12. Practical points

- The bulk pipe is used half-duplex and serially: request → (data) → response. The order is strict, and several transactions cannot run concurrently.
- Interrupt IN events are decoupled from bulk transactions. The application should listen to the event endpoint independently (such as gphoto2's "--watch").
- A large-file download relies on the multi-packet bulk transfer of the GetObject data container. The host accumulates and concatenates according to the container dwLength.
- When the session is not open (0x2003), operations other than GetDeviceInfo/OpenSession are rejected.

## Related nodes

- [../../10-树干-USB核心/06-四种传输类型.md]（bulk/interrupt transfer）
- [../../10-树干-USB核心/05-包格式与事务.md]（transactions and packet-structure basics）
- [../../10-树干-USB核心/07-描述符详解.md]（interface/endpoint descriptors）
- [../MSC-大容量存储/](../MSC-大容量存储/)（contrast: block level vs file level）
- [../HID-人机接口设备/00-HID概述与定位.md]（a sibling sub-branch of the same kind）
