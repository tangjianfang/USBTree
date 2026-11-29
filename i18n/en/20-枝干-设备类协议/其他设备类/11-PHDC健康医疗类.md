---
title: "PHDC Personal Healthcare Class in Detail (Personal Healthcare Device Class, bInterfaceClass 0x0F)"
layer: 枝干/设备类协议
section: 其他设备类
doc-path: 20-枝干-设备类协议/其他设备类/11-PHDC健康医疗类.md
---
# PHDC Personal Healthcare Class in Detail (Personal Healthcare Device Class, bInterfaceClass 0x0F)

> 🌳 Place in the knowledge tree: Trunk → Branch [Device-class protocols] → Sub-branch [Other device classes] → Leaf [11-PHDC personal healthcare class]
> This article is the full expansion of the "Personal Healthcare" section in [09-A quick look at the long-tail device classes](09-长尾设备类-AV-Billboard-Healthcare-I3C.md).
> Spec-text cache: [../../80-参考资料/device-classes/PHDC-1.0.zip](../../80-参考资料/device-classes/PHDC-1.0.zip) (PHDC 1.0 + the 2008-02-15 Errata, the public usb.org edition); extracted text PHDC-1.0.txt / PHDC-1.0-errata.txt is in the same directory. Cache index: [../../80-参考资料/README.md](../../80-参考资料/README.md)
> Transfer basics: [../../10-树干-USB核心/06-四种传输类型.md](../../10-树干-USB核心/06-四种传输类型.md), [../../10-树干-USB核心/08-枚举流程与标准请求.md](../../10-树干-USB核心/08-枚举流程与标准请求.md)

## 1. Position and version: give a health peripheral a "standard USB cable"

| Item | Contents (source: the cover/body of the cached specification, except where otherwise noted) |
|---|---|
| Formal name | USB Device Class Definition for Personal Healthcare Devices |
| Version | **Release 1.0, 2007-11-08**; Errata 2008-02-15 (corrects wLength=2 of Get Data Status, and the name FEATURE_PHDC_METADATA) |
| Class code | **0x0F** — exactly one of `bInterfaceClass` or `bDeviceClass` **must** be filled with 0x0F; subclass and protocol are both 0x00 (no subclasses) (specification §5.1.1/§5.1.3) |
| Target devices | Blood-pressure monitors, glucose meters, scales, thermometers, pulse oximeters, heart-rate straps, fitness watches, spin bikes, motion/fall sensors, pill monitors, and so on |
| Core idea | PHDC is only a **transport framework** (transparently carrying "message frames + metadata"), and all medical semantics are delegated to the **ISO/IEEE 11073** family (the 20601 optimized exchange protocol + 10101 nomenclature encoding) — "the wired-USB edition of a Continua health gateway" |

Specification §2.1 groups the use cases into three themes:

| Theme | Example scenes |
|---|---|
| Health & Wellness | A sports watch / heart-rate strap / exercise-bike data goes to a PC, then to a coach or a community |
| Disease Management | Blood-pressure monitor / glucose meter / scale / pulse oximeter → PC or health terminal → uploaded to a medical institution |
| Aging Independently | Everyday monitoring such as a motion sensor or a pill box → uploaded to a caregiver/family |

Three forms in which data arrives at the host (§3.1): **episodic** (step on a scale once, transfer once, and even disconnect as soon as the transfer finishes), **store-and-forward** (a sports watch comes home, plugs into a PC, and uploads in bulk), **continuous stream** (a pulse oximeter clipped on a finger monitors continuously).

## 2. Architecture: layering and "do not interpret the data"

PHDC deliberately stays at the transport layer and is **completely transparent** to the payload: the application layer packs messages into **APDUs (application protocol data units, ≤ 63KB)** and hands them to PHDC, with metadata attached (QoS and so on); PHDC is responsible for choosing the endpoint, queueing, and framing (§4.1/§4.2). Security relies on the physical security of the wire, and the specification does not define encryption.

```mermaid
flowchart TB
    subgraph DEV["Personal health device"]
        A1["Health application (device specialization semantics)"] --> D1["Data/message layer: ISO/IEEE 11073-20601<br/>APDU ≤ 63KB"]
        D1 --> P1["PHDC: metadata + QoS bins + framing"]
        P1 --> E1["Bulk / interrupt endpoints"]
    end
    subgraph HST["USB host (PC/phone/gateway)"]
        E2["Bulk / interrupt endpoints"] --> P2["PHDC driver (pass-through + QoS handling)"]
        P2 --> D2["11073-20601 Manager (associate/parse)"]
        D2 --> A2["Health application / cloud upload"]
    end
    E1 <-->|"USB bulk + interrupt"| E2
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
    class E2,P2,D2,A2 host
    class A1,D1,P1,E1 device
```

When one device has **several health functions** (such as blood pressure + heart rate), there are two ways to organize them (§5.1.3, exactly one must be chosen): ① **multiple interfaces** — one 0x0F interface per function, each with its own endpoints; ② **a composite device** — a single interface carries several functions, and the data/message layer distinguishes them inside the same channel (the 11073 scene declares them with a specialization-code list).

## 3. Six QoS bins: the soul of PHDC

After analyzing the use cases, the specification sums up six "latency × reliability" combinations (QoS Bins, §3.2/§4.2 Table 4) and maps them to USB endpoint types — this is the only "clever" part of the whole class:

| QoS Bin | Latency ceiling | Reliability | Typical payload | Endpoint mapping |
|---|---|---|---|---|
| Low.Good | < 20 ms | Good | Continuous physiological stream (raw ECG/pulse-oximetry waveform) | **Interrupt endpoint** (only this bin is allowed) |
| Medium.Good | < 200 ms | Good | Device status/alarm | Bulk |
| Medium.Better | < 200 ms | Better | | Bulk |
| Medium.Best | < 200 ms | Best | | Bulk |
| High.Best | < 2 s | Best | Configuration/query | Bulk |
| VeryHigh.Best | < 20 s | Best | Large blocks of stored-and-forwarded historical data | Bulk |

The raw data-rate range is about 50 bit/s – 1.2 Mbit/s, and the analog sampling period is 1–50 ms (Table 4) — so USB bulk/interrupt is entirely enough, and isochronous transfer is not needed.

## 4. Descriptor chain (checked against specification §5.2, §8 Table 15–17)

Class-specific descriptor type codes: **CLASSFUNCTION=0x20, QOS=0x21, METADATA=0x22**.

| Descriptor | Position | Key fields |
|---|---|---|
| PHDC Class Function (0x20) | Follows the interface descriptor it belongs to | `bPHDCDataCode`: **0x01=PHDC_VENDOR** (vendor-defined format), **0x02=PHDC_11073_20601** (ISO/IEEE 11073-20601 optimized exchange protocol); `bmCapability` bit0 = whether the Meta-Data Message Preamble feature is implemented |
| Function Extension (the 0x20 family) | After Class Function, before the endpoints | Defined separately by the data/message standard; the 11073 scene is the 11073 PHD Function Extension below |
| PHDC QoS (0x21) | **One follows each endpoint descriptor** | `bQoSEncodingVersion`=01h; bits bit0–bit5 of the `bmLatencyReliability` bitmap correspond to the six bins in the table above: a bulk endpoint may set several bits to 1 according to the combinations it supports, and **an interrupt endpoint may set only bit0** (specification §5.2.3 + Table 9) |
| PHDC Meta-Data (0x22) | Optional, follows the QoS descriptor | "Static metadata" delivered once at enumeration time. The contents are vendor-defined (the specification does not prescribe a format) |
| 11073 PHD Function Extension | Required on a device that implements the 11073 extension | `bNumDevSpecs` + `wDevSpecializations[]` (**little-endian 16-bit** device specialization codes, taken from the device-specialization segment of MDC_PART_INFRA in the ISO/IEEE 11073-10101 nomenclature; fill 0 if no specialization is supported) — the host uses this to recognize "this is a blood-pressure monitor or a scale" |

**Outline of 11073 device specialization codes** (the values are seen in public Continua/11073-10101 material; the specification body only gives the rule for taking the code, and the values themselves take the nomenclature appendix of 11073-10101/20601 as the final authority — see the specification):

| Device | Code (16 bits) |
|---|---|
| Blood-pressure monitor (BP meter) | 0x3060 |
| Thermometer | 0x30A4 |
| Weighing scale | 0x30DF |

Glucose meters, pulse oximeters, heart-rate sensors, and so on likewise have corresponding specialization codes (the values were not checked one by one; see specification 11073-10101). A descriptor can declare several on one interface (bNumDevSpecs > 1).

### 4.1 Configuration-descriptor skeleton (a 11073 scale, single interface, as the example)

```text
Device descriptor        bDeviceClass=0x0F (or leave 00 and declare it at the interface level)
└─ Configuration descriptor
   └─ Interface descriptor  bInterfaceClass=0x0F, SubClass=0x00, Protocol=0x00
      ├─ PHDC Class Function descriptor (0x20)
      │    bPHDCDataCode=02h (PHDC_11073_20601)
      │    bmCapability.bit0=1  → metadata preamble supported
      ├─ 11073 PHD Function Extension descriptor
      │    bNumDevSpecs=1, wDevSpecializations=0x30DF (weighing scale)
      ├─ Bulk IN endpoint descriptor
      │  └─ PHDC QoS descriptor (0x21)   bmLatencyReliability=bit4(High.Best)…
      │     └─ (optional) PHDC Meta-Data descriptor (0x22)
      ├─ Bulk OUT endpoint descriptor
      │  └─ PHDC QoS descriptor (0x21)
      └─ (optional) interrupt IN endpoint descriptor
         └─ PHDC QoS descriptor (0x21)  only bit0 (Low.Good)
```

### 4.2 How the host determines the real QoS of one stream (Figure 10 of the specification, put into words)

```mermaid
flowchart TB
    A["Read the Class Function descriptor"] --> B(["bmCapability: preamble feature implemented?"])
    B -->|"no"| C["Read the endpoint QoS descriptor:<br/>bmLatencyReliability has only 1<br/>bit = the QoS of all data on that endpoint"]
    B -->|"yes"| D["Read the endpoint QoS descriptor:<br/>possibly several bits = the set of bins that endpoint can carry"]
    D --> E(["Has the preamble feature been turned on by SET_FEATURE?"])
    E -->|"no"| F["QoS cannot be determined<br/>(the only blind spot the specification states in so many words)"]
    E -->|"yes"| G["Read the preamble bitmap per transfer:<br/>1 bit at a time = the QoS of this<br/>group of bNumTransfers transfers"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class A,C,D,F,G state
    class B,E decision
```

## 5. Message model: metadata preamble + two class requests

### 5.1 Meta-Data Message Preamble

The mechanism that embeds "the QoS semantics of each USB transfer" into the data stream (§5.2.4/§6). The feature starts **off**, and the host turns it on with a class request; once it is on, **a preamble packet must be sent before every new transfer group**:

| Offset | Field | Contents |
|---|---|---|
| 0 | aSignature (16B) | The constant string **"PhdcQoSSignature"** (an anti-forgery check) |
| 16 | bNumTransfers | The number of data transfers that follow this preamble (a large value may be filled when replaying historical data, to gain efficiency; it must not be 0) |
| 17 | bQoSEncodingVersion | 01h |
| 18 | bmLatencyReliability | The six-bin bitmap. **Only 1 bit may be set at a time** |
| 19 | bOpaqueDataSize + bOpaqueData | 0–(MaxPacket−21) bytes of opaque metadata |

Error handling (§6.3): a preamble was expected and not received, or the bitmap is illegal → the device STALLs the endpoint / the host SET_FEATURE ENDPOINT_HALT, then the host CLEAR_FEATURE, and both sides resynchronize the preamble.

### 5.2 Class-specific requests (§7)

| Request | Encoding | Role |
|---|---|---|
| SET_FEATURE / CLEAR_FEATURE (extended) | Feature value **FEATURE_PHDC_METADATA = 0x01** (renamed by the Errata; originally misnamed FEATURE_PHDC_QOS) | Turn the preamble feature on/off; wIndex = target interface. Before starting, confirm the device has no transfer pending |
| GET_STATUS (extended as Get Data Status) | bRequest=0x00, bmRequestType=10100001B (interface recipient), wLength=2 | Returns a 16-bit **endpoint data bitmap**: bit n=1 means endpoint n has data waiting to be received (EP0 is not tracked) — the host can know who to read "without polling" from this (the Errata states that behavior when wLength is not 2 is undefined) |

```mermaid
sequenceDiagram
    autonumber
    participant H as Host (Manager side)
    participant D as Scale (Agent side, 0x30DF)
    Note over H,D: enumeration: 0x0F interface → Class Function(bPHDCDataCode=02h)<br/>→ 11073 extension (bNumDevSpecs=1, wDevSpec=0x30DF)<br/>→ bulk endpoints + QoS descriptor
    H->>D: GET_STATUS(Get Data Status, wLength=2)
    D-->>H: bitmap bit4=1 (bulk IN has data)
    H->>D: SET_FEATURE(FEATURE_PHDC_METADATA)
    D-->>H: ACK (preamble feature on)
    D-->>H: bulk IN: Preamble{"PhdcQoSSignature",<br/>bNumTransfers=1, VeryHigh.Best}
    D-->>H: bulk IN: 11073 APDU<br/>(association request → MDS object → weight measurement report)
    Note over H,D: delivery within 20 s is enough — stored scale history is exactly the VeryHigh.Best bin
```

## 6. The division of labor with IEEE 11073-20601, and the replacement relationship with BLE health services

11073-20601 defines the "association establishment → MDS (Medical Device System) object report → measurement event" semantics between the device and the host (**Agent/Manager**), and the volume itself has been optimized (designed specifically for a low-power gateway); PHDC moves its APDU across USB as-is. The same 11073 semantics are also carried by Bluetooth **HDP** (the classic-Bluetooth Health Device Profile) — the three are "the same data, three pipes".

What the consumer market finally chose was a fourth road: **BLE GATT health services** — the data model of 11073-20601 (the floating-point/SFLOAT format is kept) is split into individual GATT Services, and a phone connects directly with no gateway. The replacement relationship at a glance:

| Health device | USB PHDC route | BLE GATT route (the current mainstream) |
|---|---|---|
| Thermometer | 0x0F + 11073 (specialization 0x30A4) | **Health Thermometer Service** (0x1809, Temperature Measurement characteristic) |
| Blood-pressure monitor | 0x0F + 11073 (0x3060) | **Blood Pressure Service** (0x1810, including Feature/Measurement) |
| Scale | 0x0F + 11073 (0x30DF) | **Weight Scale Service** (0x181D) |
| Pulse oximeter | 0x0F + 11073 | **Pulse Oximeter Service (PLX, 0x1822)** |
| Heart-rate strap | 0x0F + 11073 | **Heart Rate Service** (0x180D) |
| Glucose meter | 0x0F + 11073 | Glucose Service (0x1808) + Record Access |

The reason the BLE route won has nothing to do with USB topology and everything to do with the ecosystem: no gateway, a direct phone connection, low power, and native iOS/Android support (service details are in [../../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md](../../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md)). The PHDC "USB health peripheral" route is in fact little adopted. It is mostly seen in: medical-grade devices uploaded through a gateway/base, dedicated instruments that import measurement data into a PC, and embedded teaching/research projects.

### 6.1 What happens after a PHDC device powers on (a quick look from the 11073 point of view)

Take a blood-pressure monitor plugged into a PC as the example. Under the USB layer there is still a layer of 11073-20601 "business establishment" (semantic details are in the specification/11073-20601; an engineering outline is given here):

1. The host reads the descriptors, confirms 0x0F + PHDC_11073_20601 + specialization 0x3060 → loads/wakes the corresponding "blood-pressure-monitor Manager";
2. The Agent (blood-pressure monitor) sends an **Association Request** (containing the local configuration list); after checking it, the Manager returns an **association response** (accept/reject/refer and send onward);
3. The Manager reads the Agent's **MDS object** attributes (system type, power state, clock, configuration object);
4. When a measurement happens, the Agent reports it upward as an event report (containing a timestamp and systolic/diastolic pressure/pulse rate encoded as SFLOAT/INT), and it leaves through the PHDC bulk endpoint;
5. On disconnect it takes **association release**; if the preamble feature is on, the PHDC layer also has to pack the APDUs above by QoS bin.

These five steps are split, in a BLE health service, into a GATT connection + characteristic notifications. The semantics have the same origin — so when a gateway is built between the two (such as a "blood-pressure monitor USB → phone BLE" bridge) the protocol conversion is almost lossless, which was exactly the design intent of Continua at the time.

## 7. OS drivers and ecosystem status (describe the "niche" as it is)

| Link | Status (source marked) |
|---|---|
| Windows | **No dedicated class driver**; Microsoft's official built-in driver table recommends the generic **WinUSB (Winusb.sys)** for Personal Healthcare (0Fh). UWP provides the `Windows.Devices.Usb.UsbDeviceClasses.PersonalHealthcare` class, and an application can talk to a 0x0F device directly through WinUSB (learn.microsoft.com). A historical pitfall: Win 8.1/Server 2012 R2 once failed to enumerate because 0x0F conflicted with the SuperSpeed endpoint companion descriptor (fixed by a Microsoft KB) |
| Linux | **No PHDC class driver on mainline** (no entry under drivers/usb/class); libusb user-space access is the norm |
| Device-side protocol stack | Embedded vendor stacks were active for a while: the NXP/MCU (formerly Freescale) USB stack, the TI MSP430 USB API, Micrium µC/USB-Device, Weston Embedded Cs/USB, and others all shipped a PHDC component (public documents of each vendor) |
| Conformance | The ITU-T H.810 series (personal health system interfaces) and H.840 (USB host-side conformance) cite PHDC 1.0 + 11073-20601 as normative references (the public itu.int catalogue) |
| Market outcome | It was bypassed by BLE health services + Wi-Fi/cloud direct connection before it ever scaled; a 0x0F device torn down today is mostly a Continua pilot product from around 2010, or a medical-only gateway |

## 8. Debug suggestions

1. **Enumeration recognition**: if `lsusb -v` / Usbview shows bInterfaceClass=0x0F (or device-level 0x0F), first read the 0x20 class function descriptor behind it — `bPHDCDataCode=02h` means a 11073 device; then count the specialization codes in the 11073 extension descriptor, and the device type can be judged directly (0x3060 blood-pressure monitor…).
2. **QoS check**: a 0x21 QoS descriptor should follow immediately after each endpoint descriptor; an interrupt endpoint allows only bit0. A bitmap filled at random is a common firmware bug, and host behavior is then undefined.
3. **Capture**: a generic USB analyzer will do; the payload is a 11073-20601 APDU, and pairing it with an open-source 11073-20601 parser (or decoding it by hand against the MDER encoding rules) can restore the measurement value. After the preamble feature is on, locate the "PhdcQoSSignature" string first, then split the messages.
4. **Driver binding**: no class driver under Windows is "normal". Bind Winusb.sys by hand / use the UWP PersonalHealthcare class and communication can start; under Linux, libusb claims the interface.
5. **Conformance reference**: ITU-T H.840 publishes, free of charge, an acceptance approach for USB host-side behavior, and it is a faster way in than chewing through the original USB-IF specification.

## Related nodes

- Upstream quick look: [09-长尾设备类-AV-Billboard-Healthcare-I3C.md](09-长尾设备类-AV-Billboard-Healthcare-I3C.md) (this article expands its PHDC section)
- Sister article: [10-AV设备类详解.md](10-AV设备类详解.md) (a comparison group of "class failures" from the same 0x10/0x0F era)
- Wireless competitors: [../../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md](../../50-枝干-无线关联/BLE-低功耗蓝牙/04-ATT与GATT.md), [../../50-枝干-无线关联/BLE-低功耗蓝牙/08-经典蓝牙与BLE对比.md](../../50-枝干-无线关联/BLE-低功耗蓝牙/08-经典蓝牙与BLE对比.md) (the bearer comparison of HDP and GATT health services)
- Host-side communication: [06-WebUSB与厂商自定义类.md](06-WebUSB与厂商自定义类.md) (the WinUSB/libusb user-space route)
- Descriptor and request basics: [../../10-树干-USB核心/07-描述符详解.md](../../10-树干-USB核心/07-描述符详解.md), [../../10-树干-USB核心/08-枚举流程与标准请求.md](../../10-树干-USB核心/08-枚举流程与标准请求.md)
- Cache index: [../../80-参考资料/README.md](../../80-参考资料/README.md)
