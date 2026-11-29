---
title: "USBTMC Test and Measurement Class (USB Test & Measurement Class)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/08-USBTMC测试测量类.md
---
# USBTMC Test and Measurement Class (USB Test & Measurement Class)

> 🌳 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [USBTMC/USB488]
> ⬆️ Sibling-directory reference: [../HID-人机接口设备/00-HID概述与定位.md](../HID-人机接口设备/00-HID概述与定位.md)
> Spec-text cache index: [../../80-参考资料/README.md](../../80-参考资料/README.md)

## 1. Position: moving GPIB onto USB

USBTMC (USB Test & Measurement Class, USB-IF specification 1.0, published 2003-04-14) defines a **message channel based on bulk transfer** for programmable instruments such as oscilloscopes, power supplies, multimeters, spectrum analyzers, and electronic loads. Its historical mission is to replace GPIB (the IEEE 488 bus): as long as the instrument and the host software both speak USBTMC, the instrument's "program message" (SCPI command text) can be sent and received the way it once traveled over GPIB, but the physical layer is replaced by cheap USB.

USBTMC itself **contains no instrument semantics** — it is only responsible for moving a byte stream reliably in both directions and marking "end of message"; the semantics of the command contents are decided by the upper ecosystem:

| Layer | Name | Duty |
|---|---|---|
| Application | IVI driver / test program | Interchangeable drivers and automation scripts aimed at instruments |
| Command | SCPI (Standard Commands for Programmable Instruments) | Standard command text such as `*IDN?` and `:MEAS:VOLT?` |
| API | VISA (Virtual Instrument Software Architecture, VPP-4.3) | A unified session/resource addressing and read/write interface |
| Transport | **USBTMC** (this article) | Message frames, abort, and status on a USB bulk channel |
| Physical | USB 2.0/3.x bulk endpoints | A reliable byte pipe |

The specification family is two documents: the **USBTMC 1.0 base specification** + the **USB488 subclass specification** (published the same day). The USB488 subclass fills in the legacy semantics of IEEE 488.1/488.2 on top of the base (trigger, status byte, SRQ service request, remote/local switching). The complete tables are in the USBTMC 1.0 specification and the USB488 subclass specification text.

## 2. Interface identification and endpoint requirements

| Field | Value | Description |
|---|---|---|
| bInterfaceClass | 0xFE | Application Specific (hung under 0xFE together with [01-DFU固件升级.md](01-DFU固件升级.md)) |
| bInterfaceSubClass | 0x03 | USBTMC |
| bInterfaceProtocol | 0x00 | Pure USBTMC, no subclass applies |
| bInterfaceProtocol | 0x01 | USBTMC + USB488 subclass |

Endpoint configuration (mandatory in the base specification):

| Endpoint | Count | Use |
|---|---|---|
| Bulk-OUT | Exactly 1 | Host → instrument: command messages (SCPI text, TRIGGER, and so on) |
| Bulk-IN | Exactly 1 | Instrument → host: response messages |
| Interrupt-IN | At most 1 | Optional in the base specification; if the USB488 subclass declares SR1 (can send a service request) it **must** be present, used for SRQ/status-byte notification |

Detail constraints: `wMaxPacketSize` of Bulk-OUT must be a multiple of 4; the base specification requires the device descriptor `bcdUSB ≥ 0x0200`, and the three string indexes iManufacturer/iProduct/iSerialNumber **must be nonzero** (VISA uniquely locates one instrument by "VID+PID+serial number"). One line in `lsusb`, `bInterfaceClass 254 App. Specific, bInterfaceSubClass 3, bInterfaceProtocol 1`, is a typical USB488 instrument interface.

## 3. Message model
> 🔍 Adversarial spot-check (evolve #28): MsgID=0x01 DEV_DEP_MSG_OUT and vendor 0x7E/0x7F match the USBTMC 1.0 source text (Table 3 and others).
: the 12-byte header settles everything

Every bulk communication of USBTMC starts with a **12-byte message header**, followed immediately by the message data:

| Offset | Field | Size | Description |
|---|---|---|---|
| 0 | MsgID | 1 | Message type (see the table in section 4) |
| 1 | bTag | 1 | Transfer identifier. The host adds 1 for each new header it sends. Values 1–255 |
| 2 | bTagInverse | 1 | The one's complement of bTag (for example 0x5B ↔ 0xA4), used to check frame integrity |
| 3 | Reserved | 1 | Must be 0x00 |
| 4-7 | TransferSize | 4 | Number of message-data bytes (not including the header and alignment bytes), little-endian (LSB first) |
| 8-11 | bmTransferAttributes and others | 4 | Specific to each message; see below |

**bTag/bTagInverse pair checking** is the soul of the synchronization mechanism:

- Every bulk OUT header sent by the host carries a new bTag; the device's bulk IN response header must **echo unchanged** the MsgID/bTag/bTagInverse of the command that caused that response;
- If the response header does not match the request (bTagInverse ≠ the complement of bTag, bTag does not match, MsgID is not recognized), the host discards the data per the spec and recovers synchronization through abort (INITIATE_ABORT_BULK_IN); if the device side finds a parameter illegal it halts the bulk endpoint;
- The total length of every bulk OUT transaction sent by the host must be **4-byte aligned** (pad 0–3 alignment bytes at the end); a bulk IN transfer from the device **must end with a short packet (including a zero-length packet)**.

One typical `*IDN?` query (a USB488 device):

```mermaid
sequenceDiagram
    autonumber
    participant H as Host PyVISA/VISA
    participant D as Instrument USB488 interface
    H->>D: Bulk-OUT header MsgID=0x01 DEV_DEP_MSG_OUT<br/>bTag=n TransferSize=6 EOM=1
    H->>D: data "*IDN?\n" + alignment bytes
    H->>D: Bulk-OUT header MsgID=0x02 REQUEST_DEV_DEP_MSG_IN<br/>bTag=n+1 TransferSize=upper bound
    D-->>H: Bulk-IN header MsgID=0x02 DEV_DEP_MSG_IN<br/>echo bTag=n+1 TransferSize=actual length EOM=1
    D-->>H: data "TEKTRONIX,MSO54,..." + short packet ends it
```

## 4. Core message table (MsgID)

| MsgID | Direction | Macro name | Use |
|---|---|---|---|
| 0x00 | — | Reserved | Reserved |
| 0x01 | OUT | DEV_DEP_MSG_OUT | Device-dependent command message: the host writes data to the instrument (SCPI command text sits here) |
| 0x02 | OUT | REQUEST_DEV_DEP_MSG_IN | Request a response: the host tells the instrument "please send data back on bulk IN". TransferSize = the most the host is willing to receive |
| 0x02 | IN | DEV_DEP_MSG_IN | The response message to REQUEST_DEV_DEP_MSG_IN (**shares MsgID 2 with the request**, distinguished by direction and bTag) |
| 0x03–0x7D | — | Reserved | Reserved by USBTMC |
| 0x7E | OUT | VENDOR_SPECIFIC_OUT | Vendor-defined command message |
| 0x7F | OUT/IN | REQUEST_VENDOR_SPECIFIC_IN / VENDOR_SPECIFIC_IN | Vendor-defined request/response |
| 0x80–0xBF | — | Reserved | **Left for USBTMC subclasses**: the USB488 subclass defines 0x80 TRIGGER here |
| 0xC0–0xFF | — | Reserved | Left for the VISA specification |

> Two easy mistakes: first, **the response message is MsgID=2, not 3** (0x03 and above are all reserved values; the Linux kernel usbtmc driver checks `MsgID == 2`); second, the host must send the whole command message in **one transfer** (DEV_DEP_MSG_OUT is the exception and allows a continuation across several transfers). The complete table is in USBTMC 1.0 specification Table 2.

Field differences of the three main messages:

| Message | Offset 8 | Offset 9 |
|---|---|---|
| DEV_DEP_MSG_OUT | bmTransferAttributes: D0=**EOM** (the last data byte of this transfer is the last byte of the whole USBTMC message), D1–D7 reserved | Reserved |
| REQUEST_DEV_DEP_MSG_IN | bmTransferAttributes: **D1=TermCharEnabled** (the device must have declared support in GET_CAPABILITIES), D0 must be 0 | TermChar (termination-character value) |
| DEV_DEP_MSG_IN | bmTransferAttributes: D0=EOM; D1=it really was truncated because of TermChar | Reserved |

## 5. EOM and transfer-termination semantics

The USBTMC specification uses **EOM (End Of Message)** to take the role of the **EOI (End Or Identify)** line in GPIB — this is also the echo of "488" in the USB488 subclass name:

| Termination condition | Who decides | Semantics |
|---|---|---|
| The last data byte with EOM=1 | Host write / device read | The whole USBTMC message ends here, and the instrument may start parsing and executing |
| TransferSize bytes have been received | Both sides | The data-volume quota of this USB transfer (note: the device may hand over only part of it at once; the host must send REQUEST_DEV_DEP_MSG_IN again to continue reading the remainder) |
| TermChar match | Device | Only when TermCharEnabled=1 in the request and the device supports it; when the device sends back it sets D1=1 |
| Short packet | Device | The USB-layer termination condition of a bulk IN transfer (at most wMaxPacketSize-1 alignment bytes can be used to avoid a zero-length packet) |

The normal read loop on the host side is: send REQUEST_DEV_DEP_MSG_IN → receive DEV_DEP_MSG_IN → if EOM=0 and not enough has been received yet, keep sending a new request to read the remaining bytes.

## 6. Class-specific requests (control transfers)

The "management plane" of USBTMC travels on control transfers, all of them class requests, with the recipient an interface (0xA1) or an endpoint (0xA2). Abort and clear use an **INITIATE + CHECK_STATUS split transaction**: when INITIATE returns 0x02 PENDING, the host must poll the corresponding CHECK_STATUS until it is not PENDING.

| bRequest | Name | bmRequestType | wValue | Data stage (IN) | Required |
|---|---|---|---|---|---|
| 0x01 | INITIATE_ABORT_BULK_OUT | 0xA2 | bTag | 2 bytes: status + current bTag | Required |
| 0x02 | CHECK_ABORT_BULK_OUT_STATUS | 0xA2 | 0 | 8 bytes: status + reserved 3 + NBYTES_RXD (4B) | Required |
| 0x03 | INITIATE_ABORT_BULK_IN | 0xA2 | bTag | 2 bytes: status + current bTag | Required |
| 0x04 | CHECK_ABORT_BULK_IN_STATUS | 0xA2 | 0 | 8 bytes: status + bmAbortBulkIn + reserved + NBYTES_TXD (4B) | Required |
| 0x05 | INITIATE_CLEAR | 0xA1 | 0 | 1 byte: status | Required |
| 0x06 | CHECK_CLEAR_STATUS | 0xA1 | 0 | 2 bytes: status + bmClear (D0 = Bulk-IN FIFO still has a residual packet) | Required |
| 0x07 | GET_CAPABILITIES | 0xA1 | 0 | 24-byte capability packet (see below) | Required |
| 0x40 | INDICATOR_PULSE | 0xA1 | 0 | 1 byte: status | Optional (light an indicator to help find the instrument) |

Semantics crib: INITIATE_ABORT_BULK_OUT/BULK_IN only "aborts the USB transfer" and restores frame synchronization; **INITIATE_CLEAR is "discard the whole unfinished message inside the instrument"** (corresponding to the device-clear semantics of IEEE 488; under USB488 it is equivalent to Selected Device Clear).

**GET_CAPABILITIES 24-byte response** (merging the extended fields of the base specification and the USB488 subclass):

| Offset | Field | Meaning |
|---|---|---|
| 0 | bStatus | Status; see the table below |
| 1 | Reserved | 0x00 |
| 2-3 | bcdUSBTMC | Specification version, from 0x0100 |
| 4 | USBTMC interface capabilities | D2 = accepts INDICATOR_PULSE, D1 = talk-only, D0 = listen-only |
| 5 | USBTMC device capabilities | D0 = supports TermChar truncation |
| 6-11 | Reserved | 0 |
| 12-13 | bcdUSB488 | From 0x0100 (USB488 interface only) |
| 14 | USB488 interface capabilities | D2 = 488.2 interface, D1 = accepts REN_CONTROL/GO_TO_LOCAL/LOCAL_LOCKOUT, D0 = accepts TRIGGER |
| 15 | USB488 device capabilities | D3 = understands all mandatory SCPI, D2 = SR1 (can send SRQ), D1 = RL1, D0 = DT1 |
| 16-23 | Reserved | 0 |

**USBTMC_status values** (the first byte of every class-request response):

| Value | Macro | Meaning |
|---|---|---|
| 0x01 | STATUS_SUCCESS | Success |
| 0x02 | STATUS_PENDING | Split transaction in progress; keep polling |
| 0x80 | STATUS_FAILED | Failed (not subdivided) |
| 0x81 | STATUS_TRANSFER_NOT_IN_PROGRESS | The transfer to be aborted is not in progress |
| 0x82 | STATUS_SPLIT_NOT_IN_PROGRESS | An unexpected CHECK_STATUS was received |
| 0x83 | STATUS_SPLIT_IN_PROGRESS | A new class request arrived before INITIATE finished |
| 0x20 | STATUS_INTERRUPT_IN_BUSY | USB488-specific: the interrupt IN FIFO is full, and the status byte cannot be delivered for the moment |

## 7. USB488 subclass: let SCPI pass straight through, and fill in 488 semantics

The core design of the USB488 subclass (bInterfaceProtocol=0x01) is "**SCPI/IEEE 488.2 program messages pass straight through as-is**": the DEV_DEP_MSG_OUT data on bulk OUT is equivalent to a program message on GPIB when ATN=FALSE (such as `*IDN?\n`), and the function layer named Function Layer inside the device feeds it directly to the command parser. The subclass adds:

| Mechanism | Carrier | Description |
|---|---|---|
| TRIGGER | Bulk OUT, **MsgID=0x80**, no data after the 12-byte header | Equivalent to GET (Group Execute Trigger) of IEEE 488, kept in time order with bulk OUT messages; capability bit D0 (interface) / D0 (device DT1) declares support |
| Half-duplex rule | Protocol constraint | Before a bulk IN transfer finishes, the host must not send DEV_DEP_MSG_OUT/TRIGGER again — inherited from the IEEE 488.2 message exchange protocol (MEP). On a violation the device performs the UNTERMINATED action |
| SRQ service request | Interrupt IN endpoint |
> 🔍 Adversarial spot-check (evolve #60): the bNotify1 D7=1 + bNotify2 status-byte structure matches USB488 subclass specification §4.3.1.3.
 **bNotify1=0x81** (D7=1 subclass format, D6..D0=bTag=0x01) + **bNotify2 = Status Byte**; after enqueue the device must clear the RQS bit in the status byte. Once the host reads the SRQ it can serial-poll to find out who is asking for help |
| READ_STATUS_BYTE | Control request 0x80 | The host specifies bTag (2–127), and the response is 3 bytes; **the status-byte body is sent back from the interrupt IN endpoint** (the bTag field of bNotify1 echoes the request bTag, bNotify2 = status byte); only when there is no interrupt endpoint is it given directly in the control response (RQS is always 0) |
| Remote/local | Control requests 0xA0/0xA1/0xA2 | REN_CONTROL (wValue=1/0 sets/clears REN), GO_TO_LOCAL (panel unlock), LOCAL_LOCKOUT (local lockout), capability bit RL1 |
| Status-byte MAV bit | — | A 488.2 interface must set MAV when "the output queue has data waiting to be read", so the host can wait synchronously |

Implementation hint: the ioctls of the Linux kernel usbtmc driver (`USBTMC488_IOCTL_TRIGGER`, `USBTMC488_IOCTL_READ_STB`, `USBTMC488_IOCTL_WAIT_SRQ`, and so on) are exactly the encapsulation of the mechanisms above; a standard SCPI instrument almost always implements the full capability "488.2 + SR1 + SCPI".

## 8. Host-side practical paths

**Linux (kernel driver)**: the `usbtmc` kernel module binds automatically on 0xFE/0x03/0x00 or 0x01 and creates `/dev/usbtmc0`; `echo "*IDN?" > /dev/usbtmc0` can run too, but EOM/framing is managed by kernel ioctls (`USBTMC_IOCTL_EOM_ENABLE` and so on). Under sysfs that interface directory exposes readable capability files such as `interface_capabilities`.

**VISA layer (recommended)**: PyVISA / NI-VISA / Keysight IO Libraries wrap the device as a VISA resource. The resource-name format is `USB[board]::manufacturer ID::model code::serial number[::interface]::INSTR`, for example (Tektronix, VID 0x0699):

```python
import pyvisa
rm = pyvisa.ResourceManager()          # pure Python backend: use ResourceManager("@py")
print(rm.list_resources())             # 'USB0::0x0699::0x0368::C000001::INSTR'
scope = rm.open_resource("USB0::0x0699::0x0368::C000001::INSTR")
print(scope.query("*IDN?"))            # write *IDN? and wait for the response
```

At open_resource, VISA completes: enumerate → match 0xFE/0x03 → GET_CAPABILITIES → subsequent reads and writes are all mapped to the messages of sections 3–5 of this article. For debugging, Wireshark + usbmon (Linux) or a BusBee/hardware capture analyzer can be used. Focus on whether bTag increments, where EOM sits, and the short-packet ending.

**Windows**: most instruments are taken over by a vendor VISA driver after NI-VISA/Keysight/ TekVISA is installed; the system's own usbtmc.sys also supports the basic channel.

## 9. Typical devices and identification

| Device | Common form | Examples (VID) |
|---|---|---|
| Oscilloscope/logic analyzer | Benchtop instrument, USB Device port "USB 2.0 high-speed" | Tektronix 0x0699, Keysight/Agilent 0x0957, RIGOL 0x1AB1 |
| Programmable power supply/electronic load | Benchtop or semi-benchtop | Keysight, RIGOL, ITECH, and others |
| Digital multimeter | Benchtop 6½ digits and above | Keysight 344xx series |
| Function/arbitrary-waveform generator, spectrum analyzer | Benchtop | The same vendor ecosystem |

Quite a few instruments are "composite devices": one configuration contains a USBTMC interface + a USB-disk (MSC) interface + a vendor-specific interface at the same time, and the interfaces do not interfere with each other.

## 10. The tradeoff with WebUSB/vendor-specific class

Facing the need "host software connects straight to the instrument", a common question is: can VISA be bypassed, talking directly with WebUSB or libusb? Comparison:

| Dimension | USBTMC/USB488 | Vendor-specific + WebUSB/libusb (see [06-WebUSB与厂商自定义类.md](06-WebUSB与厂商自定义类.md)) |
|---|---|---|
| Driver occupancy | The kernel usbtmc/VISA driver binds automatically | Can be made to bind WinUSB/libusb, and a browser can access it |
| Ecosystem compatibility | PyVISA/LabVIEW/IVI ecosystem works out of the box | Entirely self-built; no third-party software can recognize it |
| Protocol cost | The frame format is fixed, and the implementation threshold is low | A custom protocol: free, but self-borne |
| Interoperability | Unified across brands (SCPI passes straight through) | Each house has its own |
| Browser scene | Hard: the interface is already occupied by a system driver | This is its home ground (instrument-vendor web debug tools) |

Conclusion: **USBTMC is the only right answer for a standard instrument**; consider a WebUSB scheme only when the device itself is not a programmable instrument, or when zero-install web access is required and an independent vendor interface can be provided.

## 11. Device-side implementation points (embedded view)

- A minimum usable implementation: 1 bulk IN + 1 bulk OUT + GET_CAPABILITIES + the INITIATE/CLEAR/ABORT group, and Linux/Windows can already recognize it as a usable instrument;
- After bTag increments to 0xFF it wraps back to 1 (skipping 0); the response header must strictly echo the request-header triple;
- Bulk OUT receives an unrecognized MsgID: halt the endpoint and wait for the host to recover (spec Table 7);
- Implement USB488 SR1 + interrupt IN only when active reporting is needed (such as measurement complete, over-limit alarm); an interrupt endpoint can be omitted if only passive query is done;
- Firmware-stack references: TinyUSB's usbtmc class, libusb_stm32, and the TMC examples in the USB libraries of ST/NXP.

## Related nodes

- Parent index: [../00-设备类索引.md](../00-设备类索引.md)
- Also application-specific class 0xFE: [01-DFU固件升级.md](01-DFU固件升级.md)
- Bulk transfer and short-packet semantics: [../../10-树干-USB核心/06-四种传输类型.md](../../10-树干-USB核心/06-四种传输类型.md)
- The alternative route of a user-space direct connection: [06-WebUSB与厂商自定义类.md](06-WebUSB与厂商自定义类.md)
- A reference for the same kind of "application-layer protocol between host and peripheral": [03-PTP与MTP.md](03-PTP与MTP.md)
