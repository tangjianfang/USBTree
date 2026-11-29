---
title: Lab3 · MSC Mass Storage
description: "A BOT/SCSI USB drive on RP2040 + TinyUSB: the mapping from TinyUSB callbacks to SCSI commands, a RAM disk in the last 512 KB of Flash with a 4 KB write-back cache, and an optional real-disk backend on an SPI SD card."
level: 2
---

:::note[Implementation snapshot]
Directory [labs/lab3-msc](labtree:labs/lab3-msc) · usb-labs @ `c990292` · implementation depth: **complete firmware (two storage backends)**
:::

## What it demonstrates

The RP2040 enumerates as **Mass Storage / SCSI transparent command set / Bulk-Only Transport** (interface triple `08h/06h/50h`), with demo VID/PID `0xCAFE/0x4002`. The host needs no driver; a formattable disk appears directly. The two backends are switched at compile time:

- **Default: Flash RAM disk**: take the last 1024 blocks × 512 B = 512 KB of the RP2040’s external Flash; a write goes into a 4 KB sector-window cache first, then is written back at erase granularity;
- **`MSC_USE_SD_CARD=1`: SPI TF card**: CMD0/8/41/58 to initialize, CMD9 to read the CSD and compute capacity, CMD17/24 for single-block read/write.

## Architecture

```mermaid
sequenceDiagram
  participant H as Host usbstor / usb-storage
  participant T as TinyUSB MSC class
  participant A as msc_app.c callbacks
  participant B as Block-device layer (Flash disk / SD)
  H->>T: CBW (31 B, bulk OUT 0x01)
  T->>A: Parse the SCSI opcode → the matching callback
  alt READ(10)
    A->>B: read(lba, offset)
    B-->>T: data → bulk IN 0x81
  else WRITE(10)
    T->>A: data block
    A->>B: write into the window cache (4 KB)
  else Other commands
    A-->>T: tud_msc_scsi_cb fallback / Sense
  end
  T-->>H: CSW (13 B, status + residue)
```

## Key code paths

| File | What it does | Matching concept |
|---|---|---|
| [msc_app.c · file header](labsrc:labs/lab3-msc/firmware/src/msc_app.c#L1-L30) | The SCSI-command → TinyUSB-callback map (INQUIRY, TEST UNIT READY, READ CAPACITY, READ/WRITE(10)…) | [SCSI commands and UFI](page:20-枝干-设备类协议/MSC-大容量存储/01-SCSI命令与UFI.md) |
| [msc_app.c · device-info callbacks](labsrc:labs/lab3-msc/firmware/src/msc_app.c#L232-L287) | LUN count, INQUIRY strings, ready state, capacity, START STOP UNIT (eject), write protect | [MSC overview and BOT](page:20-枝干-设备类协议/MSC-大容量存储/00-MSC概述与BOT.md) |
| [msc_app.c · read/write callbacks](labsrc:labs/lab3-msc/firmware/src/msc_app.c#L289-L370) | `read10/write10` split by `lba + offset`; a return value >0 is done, 0 is busy, and a negative is an error (STALL → the host REQUEST SENSE) | [Full table of SCSI opcodes and Sense](page:20-枝干-设备类协议/MSC-大容量存储/02-SCSI操作码与Sense全表.md) |
| [msc_app.c · fallback](labsrc:labs/lab3-msc/firmware/src/msc_app.c#L372-L397) | Commands outside TinyUSB’s built-in list: PREVENT/ALLOW MEDIUM REMOVAL (0x1E) is recorded, SYNCHRONIZE CACHE (0x35) is flushed, and the rest return ILLEGAL REQUEST / 20h (they do not succeed silently) | [Full table of SCSI opcodes and Sense](page:20-枝干-设备类协议/MSC-大容量存储/02-SCSI操作码与Sense全表.md) |
| [sd_spi.c](labsrc:labs/lab3-msc/firmware/src/sd_spi.c) | An SPI-mode SD driver: the init sequence, CSD capacity parsing, single-block read/write | — |

## Build and run

```bash
cd labs/lab3-msc/firmware
# Flash RAM disk (the default; no card needed)
cmake -S . -B build -DPICO_SDK_PATH=~/pico-sdk -DPICO_BOARD=pico
cmake --build build -j
# SPI TF card as a real disk
cmake -S . -B build-sd -DPICO_SDK_PATH=~/pico-sdk -DPICO_BOARD=pico -DMSC_USE_SD_CARD=1
cmake --build build-sd -j
```

Host verification: Linux `lsblk` + `sg_inq /dev/sdX`; in Windows Disk Management a 512 KB disk is visible.

## Production-test plan

[host/autotest.yaml](labsrc:labs/lab3-msc/host/autotest.yaml): INQUIRY → capacity check → write/read verify of LBA 0–7 (**destructive**, production line for blank disks only). The usbtest MSC backend builds the CBW/CSW itself ([msc_test.py](labsrc:tools/usbtest/msc_test.py#L61-L100)), and above 2 TB it switches automatically to READ CAPACITY(16)/READ(16); it is also the only backend wired end to end with [usbsim](page:labs/usbsim).

## When reading the code

- A 4 KB write-back cache means a power loss can drop the last window; there are only three moments that really flush to media: SYNCHRONIZE CACHE, START STOP UNIT (stop/eject), and a window change — the `write10_complete` callback deliberately does not flush.
- INQUIRY, REQUEST SENSE, READ CAPACITY(10), READ FORMAT CAPACITIES, MODE SENSE(6), and READ/WRITE(10) are handled inside TinyUSB; turning the `is_writable` callback to false is the “read-only export” mode (the dashcam case).
