---
id: 02-descriptors
module: cls-hid
title: Episode 2. Descriptors and class requests
cover: Descriptors
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md
  - 20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md
---
# Episode 2. Descriptors and class requests

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Numbers follow the spec-check table in the show notes.
- The class sits on the interface.
- This episode is descriptor types and request numbers.

### You will learn

- The HID descriptor and the report descriptor are different.
- The report descriptor is fetched on its own.
- Six class requests: separate the reads from the writes.

### Chapter: Two descriptors

```diagram
caption: 报告描述符要单独去取，不跟配置连读
caption_en: The report descriptor is fetched on its own, not with the configuration.
mermaid: |
  flowchart TB
  Cfg["Configuration"]:::state
  Iface["HID interface"]:::device
  Hid["HID descriptor 0x21"]:::note
  Rep["Report descriptor 0x22"]:::host
  Cfg --> Iface --> Hid
  Hid -.->|"separate GET_DESCRIPTOR"| Rep
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

- The class descriptor type is hex 21.
- It follows the interface and can be read with the configuration.
- The report descriptor type is hex 22.
- It is not read with the configuration.
- The host sends GET_DESCRIPTOR again.
- The physical descriptor type is hex 23.
- A device with no physical descriptor can skip it.

### Chapter: Six class requests

- Get report is request hex 01.
- Get idle is 02. Get protocol is 03.
- Set report is 09. Set idle is 0A. Set protocol is 0B.
- A read uses bmRequestType hex A1.
- A write uses hex 21.
- The recipient is the interface, not the device.
- Report type 1 is input, 2 is output, 3 is feature.
- Which byte of wValue holds the type, and which holds the id, disagrees across two pages.
- That byte position is left out of the recording.

### Recap

- 21 is the class descriptor. 22 is the report descriptor.
- Reads use A1. Writes use 21.
- Request numbers 01, 02, 03, and 09, 0A, 0B.

### Next

- Next is report items, and the rule for report IDs.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| HID class descriptor type hex 21 | HID 1.11 section 7.1 | Read with the configuration | 已核对 |
| Report descriptor type hex 22 | HID 1.11 section 7.1 | A separate GET_DESCRIPTOR | 已核对 |
| Physical descriptor type hex 23 | HID 1.11 section 7.1 | Optional | 已核对 |
| GET_REPORT hex 01 through SET_PROTOCOL hex 0B | HID 1.11 section 7.2 | The lesson says these match section 7.2 | 已核对 |
| Read hex A1, write hex 21, recipient interface | HID 1.11 section 7.2 | Class, interface, opposite directions | 已核对 |
| Which wValue byte holds the report type | The lesson and the tech note disagree | Left out of the recording. The request numbers agree | 待核实 |

## Show notes

- [HID descriptor](../../../../20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md)
- [Class requests](../../../../20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md)
The two knowledge-base pages disagree on which byte of wValue holds the report type. This episode does not speak that layout as fact.
