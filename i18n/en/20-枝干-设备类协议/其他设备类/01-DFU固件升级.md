---
title: "DFU Firmware Upgrade (Device Firmware Upgrade 1.1)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/01-DFU固件升级.md
---
# DFU Firmware Upgrade (Device Firmware Upgrade 1.1)

> 🌿 Place in the knowledge tree: Trunk → Branch [Device class] → Sub-branch [Other device classes] → Leaf [DFU]
> ⬆️ Parent: Branch [Device class], at the same level as sibling sub-branches such as [../HID-人机接口设备/00-HID概述与定位.md]; its download/upload transactions all run on top of USB standard requests (control transfers). See [../../10-树干-USB核心/08-枚举流程与标准请求.md]

## 1. Position

DFU (Device Firmware Upgrade) is a device-class specification published by USB-IF (current version 1.1). It defines a general upgrade channel that **does not depend on a file system and can transfer a firmware image using only control transfers**. It is the de facto boot-protocol standard in the MCU (microcontroller) and embedded USB-device field: a host-side tool (such as dfu-util) and a device-side bootloader can interoperate as long as both implement DFU 1.1.

There are only two directions at the core:

| Operation | Direction | Description |
|---|---|---|
| Download | Host → device | Write the firmware image into device Flash |
| Upload | Device → host | Read back the firmware/storage contents in the device (optional to implement) |

## 2. Two operating modes and interface identification

A DFU device has two operating modes, distinguished by **two same-named interfaces in different firmware**:

| Mode | bInterfaceProtocol | Who runs | Typical scene |
|---|---|---|---|
| Runtime mode | 0x01 | Application firmware | The device works normally, and DFU is just one of its interfaces; the host sends a `DFU_DETACH` request to "persuade" the device to detach and reset |
| DFU mode (upgrade mode) | 0x02 | Bootloader firmware | After reset/reboot the device enumerates again and offers only the DFU interface, dedicated to upgrade; it cannot return to the application |

Interface identification: DFU does not occupy an official class number. It hangs under "Application Specific":

| Field | Value | Description |
|---|---|---|
| bInterfaceClass | 0xFE | Application Specific |
| bInterfaceSubClass | 0x01 | DFU |
| bInterfaceProtocol | 0x01 / 0x02 | Runtime mode / DFU mode (see the table above) |

Typical upgrade flow: Runtime mode receives `DFU_DETACH` → the device detaches from the bus → it resets into the bootloader → it re-enumerates in DFU mode (the PID often changes; STM32 shows this as PID 0xDF11) → the host performs the download with the DFU-mode interface.

## 3. DFU Functional Descriptor

Every DFU interface is followed by a class-specific descriptor:

| Offset | Length | Field | Description |
|---|---|---|---|
| 0 | 1 | bLength | Fixed at 9 |
| 1 | 1 | bDescriptorType | 0x21 (DFU_FUNCTIONAL) |
| 2 | 1 | bmAttributes | Capability bitmap; see the table below |
| 3 | 2 | wDetachTimeOut | Timeout, after `DFU_DETACH`, waiting for the host to finish detach/reset (milliseconds, little-endian) |
| 5 | 2 | wTransferSize | Maximum block size in bytes of one DNLOAD/UPLOAD (little-endian); STM32 is often 1024 |
| 7 | 2 | bcdDFUVersion | BCD version number; 0x0110 for the 1.1 spec |

`bmAttributes` bit definitions:

| Bit | Name | Meaning |
|---|---|---|
| 0 | bitDownloadCapable | Download supported (firmware write) |
| 1 | bitUploadCapable | Upload supported (readback) |
| 2 | bitWillDetach | In Runtime mode, receiving `DFU_DETACH` will detach from the bus by itself and re-enumerate |
| 3 | bitManifestationTolerant | After programming, the device can switch back to dfuIDLE by itself and keep responding on USB (=1); otherwise a reset is required (=0) |
| 4–7 | Reserved | Must be 0 |

## 4. Class-specific requests (all interface requests)

bmRequestType of every DFU request is **0x21** (host → device, class request, interface recipient), wIndex = DFU interface number:

| bRequest | Name | wValue | Data stage | Role |
|---|---|---|---|---|
| 0x00 | DFU_DETACH | Detach timeout (milliseconds) | None | Valid only in Runtime mode; asks the device to detach and enter DFU mode (receiving it in DFU mode STALLs) |
| 0x01 | DFU_DNLOAD | Block number wBlockNum | wLength bytes of data | Send one block of firmware data; wLength=0 means "download finished" |
| 0x02 | DFU_UPLOAD | Block number | IN data | Read back one block of data |
| 0x03 | DFU_GETSTATUS | 0 | Returns 6 bytes | Query status / device state-machine state / expected wait time (the workhorse of polling) |
| 0x04 | DFU_CLRSTATUS | 0 | None | Clear the error and return from dfuERROR to dfuIDLE |
| 0x05 | DFU_GETSTATE | 0 | Returns 1 byte | Query bState only |
| 0x06 | DFU_ABORT | 0 | None | Abandon the current operation and return to dfuIDLE |

## 5. The 6-byte GETSTATUS response

`DFU_GETSTATUS` is the "heartbeat" of the whole protocol. It returns a fixed 6 bytes:

| Offset | Length | Field | Description |
|---|---|---|---|
| 0 | 1 | bStatus | Error code (see section 7) |
| 1 | 3 | bwPollTimeout | Milliseconds the host still needs to wait for the current operation to finish (**LSB first**, 24 bits) |
| 4 | 1 | bState | Current state-machine state of the device (see section 6) |
| 5 | 1 | iString | String-descriptor index of the error description (may be 0) |

## 6. Full state-machine diagram

DFU defines 11 states (bState values):

| bState | State name | Meaning |
|---|---|---|
| 0 | appIDLE | Idle in Runtime mode, working normally |
| 1 | appDETACH | DFU_DETACH has been received; waiting for bus detach/reset (on timeout, fall back to appIDLE) |
| 2 | dfuIDLE | Idle in DFU mode; download/upload may start |
| 3 | dfuDNLOAD-SYNC | A download block has been received; waiting for the host GETSTATUS to synchronize |
| 4 | dfuDNBUSY | Writing Flash; cannot respond to requests other than GETSTATUS |
| 5 | dfuDNLOAD-IDLE | One block has been written; DNLOAD of the next block may continue |
| 6 | dfuMANIFEST-SYNC | Download finished; waiting for the host to confirm manifestation (programming wrap-up) progress |
| 7 | dfuMANIFEST | Finishing programming (remap / verify / wrap-up) |
| 8 | dfuMANIFEST-WAIT-RESET | Wrap-up finished; waiting for the host to reset (the device will re-enumerate as the new firmware) |
| 9 | dfuUPLOAD-IDLE | Upload ready / in progress |
| 10 | dfuERROR | An error occurred; CLRSTATUS or ABORT is required to recover |

```mermaid
stateDiagram-v2
    direction TB
    state "appIDLE (0)" as s0
    state "appDETACH (1)" as s1
    state "dfuIDLE (2)" as s2
    state "dfuDNLOAD-SYNC (3)" as s3
    state "dfuDNBUSY (4)" as s4
    state "dfuDNLOAD-IDLE (5)" as s5
    state "dfuMANIFEST-SYNC (6)" as s6
    state "dfuMANIFEST (7)" as s7
    state "dfuMANIFEST-WAIT-RESET (8)" as s8
    state "dfuUPLOAD-IDLE (9)" as s9
    state "dfuERROR (10)" as s10
    s0 --> s1: DFU_DETACH(wValue=timeout ms)
    s1 --> s2: detach and re-enumerate within the timeout window (DFU mode)
    s1 --> s0: timeout without detach
    s0 --> s2: a device that powers up already in DFU mode enters directly
    s2 --> s3: DNLOAD(wLength>0)
    s2 --> s9: UPLOAD
    s2 --> s2: ABORT / GETSTATUS
    s3 --> s4: GETSTATUS (device starts writing Flash)
    s4 --> s3: GETSTATUS after waiting bwPollTimeout
    s3 --> s5: GETSTATUS (block accepted)
    s5 --> s3: DNLOAD(wLength>0) next block
    s5 --> s6: DNLOAD(wLength=0) declares the end
    s5 --> s2: ABORT
    s6 --> s7: GETSTATUS (manifestation required)
    s6 --> s2: GETSTATUS (already finished)
    s7 --> s8: finished and bit3=0 (device will reset by itself)
    s7 --> s2: finished and bit3=1 (manifestation tolerant)
    s8 --> s2: host reset / re-enumeration yields the new firmware
    s9 --> s9: UPLOAD(wLength>0) continue readback
    s9 --> s2: DNLOAD(0) or ABORT
    s2 --> s10: any operation returns an error
    s3 --> s10: write error
    s10 --> s2: CLRSTATUS / ABORT
```

## 7. Error codes (bStatus)

The DFU 1.1 spec (Table 4.2) defines 16 error codes, 0x00–0x0F (the descriptions in the table below are paraphrases; see the spec for the original wording):

| bStatus | Name | Meaning (paraphrase) |
|---|---|---|
| 0x00 | OK | No error |
| 0x01 | errTARGET | The file does not match this device's target |
| 0x02 | errFILE | The file itself is not suitable for this device |
| 0x03 | errWRITE | Writing Flash failed |
| 0x04 | errERASE | Erase failed |
| 0x05 | errCHECK_ERASED | Verification after erase failed (not truly erased clean) |
| 0x06 | errPROG | Programming (burning) failed |
| 0x07 | errVERIFY | Verification after programming failed |
| 0x08 | errADDRESS | Address illegal / out of range |
| 0x09 | errNOTDONE | The programming operation is not finished |
| 0x0A | errFIRMWARE | The firmware image is illegal (for example a checksum/signature error) |
| 0x0B | errVENDOR | Vendor-defined error |
| 0x0C | errUSBR | A USB reset was detected |
| 0x0D | errPOR | A power loss was detected (power-on reset) |
| 0x0E | errUNKNOWN | Unknown error |
| 0x0F | errSTALLEDPKT | The device is still in the STALL state (the previous request was rejected) |

## 8. The complete sequence for downloading one block

Firmware is split into blocks of `wTransferSize`; the flow of each block is **DNLOAD → poll GETSTATUS until bState returns to dfuDNLOAD-IDLE**. wValue of DFU_DNLOAD is the block number (0, 1, 2…), and the data stage carries this block's contents:

```mermaid
sequenceDiagram
    autonumber
    participant H as Host
    participant D as Device (DFU mode)
    H->>D: DNLOAD(wValue=0, wLength=1024) + block 0 data
    H->>D: GETSTATUS
    D-->>H: bStatus=OK, bState=dfuDNBUSY, bwPollTimeout=T
    Note over H,D: host waits T milliseconds (Flash write in progress)
    H->>D: GETSTATUS
    D-->>H: bStatus=OK, bState=dfuDNLOAD-IDLE
    Note over H,D: block 0 done, continue with the next block
    H->>D: DNLOAD(wValue=1, wLength=1024) + block 1 data
    H->>D: GETSTATUS → (dfuDNBUSY/<br/>dfuDNLOAD-SYNC → dfuDNLOAD-IDLE)
    Note over H,D: ...loop until the last block...
    H->>D: DNLOAD(wValue=last block+1, wLength=0)
    Note over H,D: wLength=0 declares the download finished → dfuMANIFEST-SYNC
    H->>D: GETSTATUS
    D-->>H: bState=dfuMANIFEST →<br/>dfuMANIFEST-WAIT-RESET or dfuIDLE
    H->>D: reset the device → the new firmware enumerates
```

Key points:
- Upload (UPLOAD) is symmetric: from dfuIDLE, send UPLOAD → enter dfuUPLOAD-IDLE, read back block by block, and exit with ABORT or DNLOAD(0).
- On error, any step may return bStatus≠OK and bState=dfuERROR; the host recovers with CLRSTATUS.
- Every transaction is a control transfer. No interrupt/bulk endpoint takes part (for transfer-type background see [../../10-树干-USB核心/06-四种传输类型.md]).

## 9. DFU file format

### 9.1 The common DFU suffix (DFU 1.1, 16 bytes, placed at the end of the file)

| Offset | Length | Field | Description |
|---|---|---|---|
| 0 | 2 | bcdDevice | Matching device version (0xFFFF often means a wildcard, decided by the tool) |
| 2 | 2 | idProduct | Matching product PID |
| 4 | 2 | idVendor | Matching vendor VID |
| 6 | 2 | bcdDFU | Suffix format version identifier |
| 8 | 3 | ucDfuSignature | Signature "DFU", that is 0x44 0x46 0x55 |
| 11 | 1 | bLength | Suffix total length 0x10 (16) |
| 12 | 4 | dwCRC | CRC-32, covering the file body plus the first 12 bytes of the suffix |

Host tools use this suffix to check "which device the file matches".

### 9.2 DfuSe (the ST variant)

STMicroelectronics extended the DfuSe format, adding a multi-image / multi-target (Target) structure at the **head** of the file:

- File header: signature "DfuSe" (5 bytes) + bVersion (1 byte, 0x01) + DFUImageSize (4 bytes, whole-file size) + bTargets (1 byte);
- Prefix of each Target: signature "Target" (6 bytes) + bAlternateSetting (1 byte) + named-or-not flag (4 bytes) + 255-byte target name + dwTargetSize (4 bytes);
- Element: dwElementAddress (4 bytes, target Flash address) + dwElementSize (4 bytes) + data;
- The file tail is still the 16-byte common suffix of 9.1. ST devices conventionally use idVendor=0x0483, idProduct=0xDF11.

DfuSe also extends command semantics inside the DNLOAD payload (such as erase, write by address, and `:leave` jump). This differs from the pure-data semantics of DFU 1.1. The concrete encoding is in ST's official application note AN3156.

## 10. Toolchain

| Tool | Description |
|---|---|
| dfu-util | General open-source tool (Linux/macOS/Windows). Supports DFU 1.1 and DfuSe. Commonly `-l` lists devices, `-a 0 -D fw.bin` downloads, `-U` uploads, `-s :leave` (DfuSe jump) |
| dfu-programmer | Aimed at the on-chip DFU bootloader of Atmel/Microchip AVR/UC3 series |
| DfuSe Utility | ST's official graphical tool, paired with STM32 DfuSe |
| Teensy Loader | PJRC Teensy's download tool; its onboard bootloader (HalfKay) uses a private protocol rather than DFU, with a similar functional position |

## 11. Platform examples

| Platform | Status |
|---|---|
| STM32 | Built-in system bootloader (ROM). Entered by the BOOT0 pin. It can provide USART/I2C/USB and other interfaces. USB DFU enumerates as VID 0x0483 / PID 0xDF11 and uses the DfuSe protocol. **This is the most widely used USB DFU implementation in the industry** |
| Nordic nRF52/nRF52840 | The official/open-source bootloader (Open DFU bootloader) uses Nordic's private DFU protocol; the nRF52840 USB scheme carries that protocol over **USB CDC ACM** (a serial-port form), and **it is not the USB DFU class** |
| ESP32 | Does not use USB DFU: native USB appears as CDC/JTAG-Serial; firmware download goes through esptool on UART (ROM bootloader) or OTA over-the-air upgrade |
| Others | A large number of homemade devices (keyboards, drone flight controllers, development boards) use an open-source DFU bootloader directly (for example schemes based on STM32) to implement "plug in USB and you can flash" |

### The modern combination of WebUSB + DFU

With WebUSB (see [06-WebUSB与厂商自定义类.md]), a browser page can execute the DFU state machine directly through `navigator.usb` — the open-source project webdfu ports dfu-util onto WebUSB, implementing "open a web page and flash firmware", and the user does not need to install any driver or tool. This has become a common form for developer tools and tutorial pages.

## 12. Practical points

- `wTransferSize` decides the block size. The host must not send more than that; block-boundary alignment requirements are decided by the bootloader implementation.
- Writing Flash is slow: wait according to bwPollTimeout, otherwise GETSTATUS may be rejected during dfuDNBUSY.
- A device with bit3 (manifestation tolerant) = 0 (such as most STM32s) "disappears" during wrap-up and then appears as the new firmware. A host script has to handle the enumeration wait.
- A rejected DFU request (such as receiving DFU_DETACH in DFU mode) appears as STALL. The error-recovery path is in [../../10-树干-USB核心/11-错误处理与可靠性.md].

## Related nodes

- [../../10-树干-USB核心/08-枚举流程与标准请求.md]（standard requests and enumeration; DFU requests all sit inside that framework）
- [../../10-树干-USB核心/06-四种传输类型.md]（control transfer: DFU's only data channel）
- [../../10-树干-USB核心/07-描述符详解.md]（interface and class-specific descriptor structure）
- [../../10-树干-USB核心/11-错误处理与可靠性.md]（STALL and error recovery）
- [../HID-人机接口设备/00-HID概述与定位.md]（a sibling sub-branch of the same device-class branch）
- [06-WebUSB与厂商自定义类.md]（the channel that executes DFU inside a browser）
- [Boot loading and firmware upgrade: DFU and UF2](../../60-枝干-主机侧与实现/固件开发入门/08-引导加载与DFU-UF2升级.md)（bootloader structure on the firmware side, compared with UF2）
