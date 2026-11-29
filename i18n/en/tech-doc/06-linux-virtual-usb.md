# Protocol specification: Linux virtual USB (USB/IP, ConfigFS, FunctionFS, Raw Gadget)

> Type: api ｜ Mode: Reverse ｜ Status: Stable ｜ Version: USB/IP v1.1.1 / Linux kernel documentation ｜ Code baseline: `docs.kernel.org (fetched 2026-11)` ｜ Last checked: 2026-11-28 ｜ Scope: `usb-specs/linux/usbip_protocol.html`, `usb-specs/linux/gadget_configfs.html`, `usb-specs/linux/functionfs.html`, `usb-specs/linux/raw-gadget.html` ｜ lang: en

## Overview

The content of this document comes from the official Linux kernel documentation, not from a USB-IF specification; it is the only authoritative definition of these interfaces.

- **USB/IP**: the server exports a USB device and the client imports it; the device driver runs on the client (usbip_protocol §Architecture).
- Every field is in network byte order (big-endian); header version `0x0111` means v1.1.1.
- **ConfigFS**: assemble a gadget from directories and symbolic links, then write `UDC` to bind the controller (gadget_configfs).
- **FunctionFS**: user space writes descriptors and strings to `ep0`, after which `ep#` files appear (functionfs).
- **Raw Gadget**: open `/dev/raw-gadget` and use ioctl to implement an arbitrary gadget (raw-gadget).

## Message Flow

Blue = client (virtual host controller), gray = server (the host that exports the device).

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#d1d5db","primaryTextColor":"#111827","lineColor":"#4b5563","actorBkg":"#ffffff","actorBorder":"#6b7280","actorLineColor":"#9ca3af","noteBkgColor":"#ffffff","noteBorderColor":"#9ca3af","noteTextColor":"#374151","signalColor":"#4b5563","sequenceNumberColor":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"sequence":{"width":120,"height":50,"actorMargin":40,"mirrorActors":false,"messageFontSize":14}}}%%
sequenceDiagram
    autonumber
    %% level: L1
    box rgba(219,234,254,0.45) Client
        participant C as vhci client
    end
    box rgba(243,244,246,0.45) Server
        participant S as usbip server
    end
    C->>S: OP_REQ_DEVLIST (0x8005)
    S-->>C: OP_REP_DEVLIST (0x0005), then close TCP
    C->>S: New TCP connection: OP_REQ_IMPORT (0x8003)
    S-->>C: OP_REP_IMPORT (0x0003); on success the connection stays up
    C->>S: USBIP_CMD_SUBMIT (seqnum = n)
    S-->>C: USBIP_RET_SUBMIT (seqnum = n)
    C->>S: USBIP_CMD_UNLINK (unlink_seqnum = n)
    alt URB is still not complete
        S-->>C: USBIP_RET_UNLINK (status = -ECONNRESET)
    else URB has already returned RET_SUBMIT
        S-->>C: USBIP_RET_UNLINK (status = 0)
    end
```

| # | Participant | Action | Source |
|---|---|---|---|
| 1 | Client | Open a TCP connection and request the export list | usbip_protocol §Architecture |
| 2 | Server | Return the exported-device list, then close the connection | §Architecture |
| 3 | Client | Open a new TCP connection and request import of a busid | §Message Format |
| 4 | Server | After a successful import, that connection carries URB traffic | §Architecture |
| 5 | Client | Submit a URB; seqnum increments per connection and matches requests with responses | usbip_header_basic |
| 6 | Server | Return the URB result; `status` of 0 means success | USBIP_RET_SUBMIT |
| 7 | Client | Unlink a previously submitted URB | USBIP_CMD_UNLINK |
| 8 | Server | On a successful unlink, status is -ECONNRESET | USBIP_RET_UNLINK |
| 9 | Server | When UNLINK arrives after RET_SUBMIT, status is 0 | USBIP_RET_UNLINK |

## Operations

| Operation | Direction | Request | Response | Errors | Since |
|---|---|---|---|---|---|
| `OP_REQ_DEVLIST` (0x8005) | Client → server | Version + command code + status | `OP_REP_DEVLIST` (0x0005) | `OP_STATUS_ERROR` | USB/IP v1.1.1 |
| `OP_REQ_IMPORT` (0x8003) | Client → server | busid (32 bytes) | `OP_REP_IMPORT` (0x0003) | `OP_STATUS_ERROR` | USB/IP v1.1.1 |
| `USBIP_CMD_SUBMIT` (0x00000001) | Client → server | usbip_header + transfer buffer | `USBIP_RET_SUBMIT` (0x00000003) | `URB_STATUS` | USB/IP v1.1.1 |
| `USBIP_CMD_UNLINK` (0x00000002) | Client → server | unlink_seqnum | `USBIP_RET_UNLINK` (0x00000004) | `URB_STATUS` | USB/IP v1.1.1 |
| ConfigFS bind | User space → kernel | `echo <udc name> > UDC` | Gadget comes online | `UDC_BIND_FAIL` | Linux kernel documentation |
| FunctionFS mount | User space → kernel | `mount -t functionfs <name> <dir>` | `ep0` appears | `UDC_BIND_FAIL` | Linux kernel documentation |
| Raw Gadget start | User space → kernel | `USB_RAW_IOCTL_INIT`, then `USB_RAW_IOCTL_RUN` | Events via `USB_RAW_IOCTL_EVENT_FETCH` | `UDC_BIND_FAIL` | Linux kernel documentation |

## Data Types

| Type | Field | Format | Required | Notes |
|---|---|---|---|---|
| usbip_header_basic | `command` | 4 bytes, big-endian | Yes | 1 SUBMIT, 2 UNLINK, 3 RET_SUBMIT, 4 RET_UNLINK |
| usbip_header_basic | `seqnum` | 4 bytes | Yes | Increments per connection |
| usbip_header_basic | `devid` | 4 bytes | Yes | The requester uses `(busnum << 16) \| devnum`; the server writes 0 |
| usbip_header_basic | `direction` | 4 bytes | Yes | 0 OUT, 1 IN; used only by the client, the server writes 0 |
| usbip_header_basic | `ep` | 4 bytes | Yes | Endpoint number; the server and UNLINK write 0 |
| ConfigFS path | `usb_gadget/g1`, `strings/0x409`, `configs/c.1/MaxPower`, `functions/ncm.usb0` | Directories and attribute files | Yes | gadget_configfs sections 1–4 |
| Raw Gadget | `USB_RAW_IOCTL_EPS_INFO` | ioctl | No | Query UDC endpoints after `USB_RAW_EVENT_CONNECT` |

## Errors

| Code | Meaning | Caller action |
|---|---|---|
| `OP_STATUS_ERROR` | The status of an OP_REP is non-zero; on import failure the reply stops at the status field (named in this document) | Close the connection and check the busid and export state |
| `URB_STATUS` | The `status` in a RET packet, with the same meaning as a Linux URB status; a successful unlink is `-ECONNRESET` (named in this document) | Handle it as an errno; `-ECONNRESET` means the unlink took effect |
| `UDC_BIND_FAIL` | Writing `UDC` or starting Raw Gadget failed (named in this document, inferred) | Check whether `/sys/class/udc/*` has a usable UDC |

## Versioning & Compatibility

| Version | Change | Breaking |
|---|---|---|
| USB/IP v1.1.1 | Header version `0x0111`, defined in `tools/usb/usbip/configure.ac` | No |
| Linux kernel documentation | ConfigFS, FunctionFS, and Raw Gadget documentation evolves with the kernel and has no independent version number | No |

## Examples

Assemble an NCM network-gadget with ConfigFS (commands from the gadget_configfs original):

```bash
mount none $CONFIGFS_HOME -t configfs
mkdir $CONFIGFS_HOME/usb_gadget/g1 && cd $CONFIGFS_HOME/usb_gadget/g1
echo <VID> > idVendor; echo <PID> > idProduct
mkdir strings/0x409 configs/c.1 functions/ncm.usb0
echo 120 > configs/c.1/MaxPower
ln -s functions/ncm.usb0 configs/c.1
echo <udc name> > UDC      # <udc name> is taken from /sys/class/udc/*
echo "" > UDC              # unbind
```

A failing call: a FunctionFS gadget is not registered until every function filesystem is mounted and descriptors have been written to each `ep0`.

```text
mount -t functionfs hid /dev/ffs-hid   # ep0 descriptors not written -> the gadget is not registered
```

## Items to be confirmed

- [ ] The USB/IP TCP port number is not stated in the kernel documentation, so this document does not list it.
- [ ] `OP_STATUS_ERROR`, `URB_STATUS`, and `UDC_BIND_FAIL` are names coined in this document for structure. The kernel documentation does not use these names.
