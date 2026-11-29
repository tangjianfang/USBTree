---
title: "CCID Smart-Card Readers (USB Chip/Smart Card Interface Devices 1.1)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/02-CCID智能卡.md
---
# CCID Smart-Card Readers (USB Chip/Smart Card Interface Devices 1.1)

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [CCID]
> ⬆️ Parent: Branch [Device class], at the same level as sibling sub-branches such as [../HID-人机接口设备/00-HID概述与定位.md]; the underlying mechanism of bulk/interrupt transfers is in [../../10-树干-USB核心/06-四种传输类型.md]

## 1. Position

CCID (USB Chip/Smart Card Interface Devices) is the smart-card reader class specification published by USB-IF (the common version is 1.1, also called CCID 1.10). It abstracts "reader + card" into a set of **slots**. The host sends and receives standardized messages through bulk endpoints, and the message payload is an ISO 7816 **APDU** (Application Protocol Data Unit), so any operating system can access a smart card without a driver.

One-sentence model: **CCID = the USB encapsulation layer of the smart-card protocol (ISO 7816-3/4)**; the host-side PC/SC framework (Personal Computer/Smart Card) talks to the card through CCID.

## 2. Interface identification and endpoint composition

| Field | Value |
|---|---|
| bInterfaceClass | 0x0B (smart-card class) |
| bInterfaceSubClass / bInterfaceProtocol | Not subdivided by the spec; usually 0 |
| bNumEndpoints | 3 |

| Endpoint | Type | Direction | Use |
|---|---|---|---|
| Bulk OUT | Bulk | Host → reader | PC_to_RDR_* command messages |
| Bulk IN | Bulk | Reader → host | RDR_to_PC_* response messages |
| Interrupt IN | Interrupt | Reader → host | Asynchronous status events such as card insertion and removal |

## 3. Message model: a 10-byte-class message header

A CCID bulk message starts with a common header. The core fields are as follows (offsets are the same for both directions):

| Offset | Length | Field | Description |
|---|---|---|---|
| 0 | 1 | bMessageType | Message type code (the numbering space differs by direction; see the table below) |
| 1 | 4 | dwLength | Length of the following data abData (**little-endian**) |
| 5 | 1 | bSlot | Slot number (0–bMaxSlotIndex; most readers have only 1 slot and use 0) |
| 6 | 1 | bSeq | Sequence number assigned by the host, echoed unchanged in the response, used for pairing |
| 7 | 1 | bStatus | Valid only for RDR_to_PC_*: command status + ICC status (see section 4) |
| 8 | 1 | bError | Valid only for RDR_to_PC_*: error code / time-extension parameter |

After bSeq, a PC_to_RDR_* message has message-specific bytes (mostly reserved; XfrBlock and others have bBWI/wLevelParameter and so on; see each message table in chapter 6 of the CCID spec). The complete field definitions take the spec text as authoritative.

### Common message type codes (bMessageType)

| Direction | Message | Code | Use |
|---|---|---|---|
| PC → RDR | IccPowerOn | 0x62 | Power on and obtain the ATR; power selection is attached (0x00 automatic / 0x01 5.0V / 0x02 3.0V / 0x03 1.8V) |
| PC → RDR | IccPowerOff | 0x63 | Power off |
| PC → RDR | GetSlotStatus | 0x65 | Query slot/card status |
| PC → RDR | XfrBlock | 0x6F | The core **APDU pass-through** message (includes bBWI, wLevelParameter) |
| PC → RDR | SetParameters | 0x61 | Set protocol parameters (T=0 / T=1 parameter structures) |
| PC → RDR | GetParameters | 0x6C | Read protocol parameters |
| PC → RDR | ResetParameters | 0x6D | Restore default protocol parameters |
| PC → RDR | Secure | 0x69 | Secure operations such as PIN-pad entry (optional) |
| PC → RDR | Abort | 0x72 | Abort processing on a slot (paired with the Abort control request) |
| RDR → PC | DataBlock | 0x80 | Data response (both the ATR and the APDU response come back here) |
| RDR → PC | SlotStatus | 0x81 | Slot-status response |
| RDR → PC | Parameters | 0x82 | Protocol-parameter response |
| RDR → PC | Escape | 0x83 | Response to a vendor-private Escape command |
| RDR → PC | NotifySlotChange | 0x50 | Interrupt-endpoint message: reports the card-present bitmap of each slot |

## 4. bStatus encoding

bStatus of an RDR_to_PC_* message splits into two parts:

| Bits | Meaning |
|---|---|
| bit7–6 | Command status: 00b processed successfully; 01b failed (bError gives the reason); 10b requests a time extension (Time Extension; processing is not finished, check again later) |
| bit5–0 | ICC status: 0x00 card present and activated; 0x01 card present and not activated; 0x02 card not present |

Time extension is CCID's standard answer to a slow operation (such as key generation): the reader does not block the bulk pipe. It first replies "still need to wait", and the host inquires again later.

## 5. Clock/protocol selection: T=0 and T=1

ISO 7816-3 defines two transport protocols between the card and the terminal. CCID selects and tunes them with the protocol data structure of SetParameters:

| Protocol | Traits | Parameter points |
|---|---|---|
| T=0 | Byte-oriented asynchronous half-duplex; common on early SIM cards | Guard time, character waiting integer (CWT), and so on |
| T=1 | Block-oriented asynchronous half-duplex; common on modern bank cards / credentials | Block waiting time (BWT), check method CRC/LRC, and so on |

After a successful power-on, the reader returns the **ATR** (Answer To Reset) in a DataBlock. The TAi/TBi interface bytes in the ATR declare the available protocols and clock frequency, and the host finishes negotiation with SetParameters from that. The concrete encoding of the parameter structures is in the CCID spec Table 6.02 series.

## 6. One typical card-read flow

```mermaid
sequenceDiagram
    autonumber
    participant H as Host (PC/SC)
    participant R as CCID reader
    participant C as Smart card
    H->>R: IccPowerOn(0x62, power=automatic)
    R->>C: reset + activate (ISO 7816)
    C-->>R: ATR
    R-->>H: DataBlock(0x80) carrying the ATR
    H->>R: SetParameters(0x61, select T=1 and tune parameters)
    R-->>H: Parameters(0x82)
    loop APDU exchange
        H->>R: XfrBlock(0x6F) payload=APDU
        R->>C: T=0/T=1 framed send
        C-->>R: response (SW1 SW2 + data)
        R-->>H: DataBlock(0x80) payload=card response
    end
    R--)H: interrupt IN: NotifySlotChange(0x50) card-removal event
    H->>R: IccPowerOff(0x63)
```

## 7. Byte-level example

The host powers on slot 0 (automatic voltage), command 1 (bSeq=0x01):

```
62 00 00 00 00  00  01  00 00
│  └─dwLength=0─┘ │   │  └─message-specific (RFU/voltage selection)
│                 │   └─bSeq=01
│                 └─bSlot=0
└─IccPowerOn
```

The reader returns the ATR (example; the actual ATR varies by card):

```
80 0D 00 00 00  00  01  00  3B F8 13 00 00 ...
│ └─dwLength=13─┘ │   │   │  └─abData: ATR
│                 │   │   └─bError
│                 │   └─bStatus: 0x00=success + card active
│                 └─bSeq (echoes 01)
└─DataBlock
```

APDU pass-through (send one SELECT application; example APDU: `00 A4 04 00 07 A0 00 00 00 03 10 10 00`) travels in XfrBlock, dwLength = APDU length.

## 8. Application scenes

| Scene | Description |
|---|---|
| Security key | YubiKey and similar devices provide PIV (NIST SP 800-73, the U.S. government personal identity verification interface) and the OpenPGP card application in CCID mode; the same device is often made as an **HID+CCID composite** (FIDO over HID, PIV/OpenPGP over CCID) |
| Bank USB token / online banking | Domestic USB tokens and electronic-signature cards generally attach driverless through CCID |
| National ID / electronic passport | The terminal sends APDUs through CCID to read chip data |
| NFC reader | A common NFC reader has a built-in contactless front-end chip, and CCID messages pass through APDUs above the ISO 14443 layer; a CCID+HID composite-device form is also common |
| Telecom SIM management | A card writer manages a pluggable SIM/USIM through CCID |

## 9. Drivers and host-side architecture

```mermaid
flowchart TB
    APP["Application: browser/WebAuthn, bank client"] -->|"WinSCard / pcsc API"| SC["Smart-card resource manager<br/>pcscd / Windows SCardSvr"]
    SC -->|"IFDHandler interface"| LIB["libccid"]
    LIB -->|"libusb / system USB"| DEV["CCID reader"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class APP,SC,LIB,DEV state
```

| Platform | Scheme |
|---|---|
| Linux | The kernel does not provide a generic CCID driver; **pcscd** (the PC/SC daemon) + **libccid** (accessing the device through libusb) take it on, and applications use the PC/SC Lite API |
| Windows | Built-in CCID class driver and the system smart-card service (SCardSvr / WinSCard). Plug in and use; no vendor driver is required |
| macOS | Built-in CCID support and the CryptoTokenKit/PCSC framework |

## 10. Related classes and easily confused concepts

| Name | Relationship to CCID |
|---|---|
| ICCD (Integrated Circuit Card Device, USB-IF) | A specification aimed at a native USB interface of **the card itself** (rather than the reader). The card omits the reader intermediary; it is split into Type A/B, reuses CCID messages, and pairs them with a few control requests. Details are in its spec text |
| SDIO (Secure Digital I/O, SD Association) | A bus-interface standard of the SD Association. **It is not a USB device class**, and it has no direct correspondence with CCID; when an SD memory card attaches to a USB host it uses the MSC class, and a multi-in-one reader often manages slots with CCID and exposes storage with MSC |

## 11. Practical points

- bSeq pairing: the bulk pipe is strictly in order, but in multi-slot / time-extension scenes the response should still be checked against bSeq for ownership.
- Interrupt IN cannot be omitted: a reader that does not poll GetSlotStatus relies on NotifySlotChange to report insertion and removal.
- During a time extension (bStatus command status = 10b), do not resend the original command; inquire again later.
- Abort needs a control request paired with a message (the spec defines the paired flow of the Abort control request and PC_to_RDR_Abort). See the spec text for the details.

## Related nodes

- [../../10-树干-USB核心/06-四种传输类型.md]（bulk/interrupt transfer mechanism）
- [../../10-树干-USB核心/07-描述符详解.md]（interface descriptor and endpoint descriptor）
- [../../10-树干-USB核心/11-错误处理与可靠性.md]（STALL and error recovery）
- [../HID-人机接口设备/00-HID概述与定位.md]（the HID interface that sits beside CCID in a composite device）
- [../MSC-大容量存储/](../MSC-大容量存储/)（the sibling sub-branch where the SD card of a multi-in-one reader lives）
