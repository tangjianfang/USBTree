---
title: "The Usage System and Collections"
layer: 枝干/设备类协议
section: HID-人机接口设备
doc-path: 20-枝干-设备类协议/HID-人机接口设备/03-Usage体系与集合.md
---
# The Usage System and Collections

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [HID] → leaf [Usage]
> ⬆️ Parent: [00-HID概述与定位.md](00-HID概述与定位.md)

## 1. Usage = 32 bits = Page + ID

A Usage is HID's "semantic vocabulary": every field in a report descriptor uses a Usage to tell the host "what this field means." A Usage is a **32-bit** value:

```text
 31              16 15               0
┌──────────────────┬──────────────────┐
│ Usage Page(high) │ Usage ID (low)   │
└──────────────────┴──────────────────┘
Example: 0x00010030 = the X axis on the Generic Desktop page
```

- Usage Page and Usage ID are both 16-bit code spaces (0x0000–0xFFFF). Together they are a 32-bit extended Usage (HID 1.11 §5.5 and §6.2.2.8: the high 16 bits are the Usage Page and the low 16 bits are the Usage ID; HUT 1.7 Chapter 3 Usage Pages: Usage page values are limited to 16 bits);
- `Usage Page(Generic Desktop)` followed by `Usage(X 0x30)` is equivalent to the full Usage `0x00010030`;
- The assigning authority is USB-IF's *HID Usage Tables*. Every page / ID should be traceable there. **Do not invent one** — vendor-private functions should use a vendor-defined page (0xFF00–0xFFFF).

## 2. Common Usage Pages at a glance

| Page | Name | Typical devices |
|---|---|---|
| `0x00` | Undefined | Undefined |
| `0x01` | Generic Desktop | Mouse, keyboard TLC, axes, system control |
| `0x02` | Simulation Controls | Flight / driving simulation |
| `0x03` | VR Controls | VR headsets and controllers |
| `0x05` | Game Controls | Gamepad TLC |
| `0x06` | Generic Device Controls | Device mode switching (PTP Input Mode and so on) |
| `0x07` | Keyboard/Keypad | Keyboard key codes |
| `0x08` | LEDs | Num/Caps/Scroll Lock and so on |
| `0x09` | Button | Generic button array |
| `0x0A` | Ordinal | Sequence numbers (multi-touch ordering and so on) |
| `0x0C` | Consumer | Media keys, remote controls (see [07-消费控制与多媒体.md](07-消费控制与多媒体.md)) |
| `0x0D` | Digitizer | Touch screen / touchpad / stylus (see [09-触摸屏触摸板与数字化仪.md](09-触摸屏触摸板与数字化仪.md)) |
| `0x0F` | Physical Input Device (PID) | Force feedback (see [08-游戏手柄与摇杆.md](08-游戏手柄与摇杆.md)) |
| `0x10` | Unicode | Text input |
| `0x40` | Medical Instruments | Medical devices |
| `0x84` | Power | Power devices (UPS and so on) |
| `0x8C` | Barcode Scanner | Barcode scanners |
| `0x8D` | Scale | Scales |
| `0x91` | Camera Control | Camera control |
| `0x92` | Arcade | Arcade devices |
| `0xFF00`–`0xFFFF` | Vendor Defined | Vendor private |

Sensor-class Usages (used by Windows HIDSensor) are defined separately in a Microsoft specification. For the concrete page numbers and IDs, consult the latest *HID Usage Tables* and the Microsoft HID Sensors documentation. Pages such as 0x04 (Sport), 0x0B (Telephony), and 0x0E (Haptics) also exist and are not expanded here.

## 3. Common Usages on the Generic Desktop page

Generic Desktop (0x01) is the busiest page — note that **0x30 = X, 0x31 = Y, 0x32 = Z, 0x38 = Wheel**. Do not confuse them with other pages:

| Usage ID | Name | Use |
|---|---|---|
| `0x01` | Pointer | Pointer collection (commonly the physical collection of a mouse) |
| `0x02` | Mouse | Mouse TLC |
| `0x04` | Joystick | Joystick TLC |
| `0x05` | Game Pad | Gamepad TLC |
| `0x06` | Keyboard | Keyboard TLC |
| `0x07` | Keypad | Keypad TLC |
| `0x30` | X | X axis |
| `0x31` | Y | Y axis |
| `0x32` | Z | Z axis |
| `0x33` | Rx | Rotation X |
| `0x34` | Ry | Rotation Y |
| `0x35` | Rz | Rotation Z |
| `0x36` | Slider | Slider (throttle and so on) |
| `0x37` | Dial | Dial |
| `0x38` | Wheel | Wheel (mouse Report-protocol extension) |
| `0x39` | Hat Switch | Hat switch |
| `0x80` | System Control | System-control collection |
| `0x81` | System Power Down | Power-off key |
| `0x82` | System Sleep | Sleep key |
| `0x83` | System Wake Up | Wake key |

Note: older material often treats 0x08 as X — in the current Usage Tables 0x08 is not X. X starts at 0x30.

## 4. Collection types and semantics

A Collection Item (`A1 <type>`) organizes fields into a tree. The 1 byte of data is the collection type:

| Type code | Name | Semantics |
|---|---|---|
| `0x00` | Physical | Physical collection: the fields come from the same physical instant / the same sensor (for example a mouse physical collection wrapping X/Y) |
| `0x01` | Application | Application collection: **one logical device unit**. The host splits and classifies devices by it |
| `0x02` | Logical | Logical collection: the fields are coupled (for example two bytes form one 16-bit value, or a contact's X/Y/width/height) |
| `0x03` | Report | Report collection: marks which report a field belongs to (uncommon; mostly for cross-references between reports) |
| `0x04` | Named Array | Named array: a selector (pick one of the named options) |
| `0x05` | Usage Switch | Boolean switch collection |
| `0x06` | Usage Modifier | Modifier-key collection (for example grouping Ctrl/Alt/Shift) |

### 4.1 Top Level Collection (TLC)

The outermost Application Collection is called a **top-level collection**. It is what the host uses to classify the device:

```mermaid
flowchart LR
    RD["Report descriptor"] --> T1["TLC1: GDX/Mouse"] --> W1["Windows: mouse device"]
    RD --> T2["TLC2: Keyboard"] --> W2["Windows: keyboard device"]
    RD --> T3["TLC3: Consumer"] --> W3["Windows: consumer-control device"]
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    class RD,T1,W1,T2,W2,T3,W3 state
```

- One TLC ⇒ one HID device instance: the Windows HID class driver builds an independent device stack (PDO/FDO) for each TLC, so a "keyboard-and-mouse receiver" inside one USB interface can appear as two devices in the system.
- Several TLCs ⇒ a composite shape: reports are distinguished by Report ID (see [11-实战完整报告描述符.md](11-实战完整报告描述符.md)).
- The TLC's Usage decides system behavior: TLC = `GDX/Mouse` → cursor motion; `GDX/Keyboard` → text input; `Consumer` → media keys; `GDX/System Control` → power-key semantics.
- Under the same TLC there may be further inner collections such as Physical/Logical, but **an Application Collection must not nest another Application**.

## 5. Keyboard modifier Usages (0xE0–0xE7)

0xE0–0xE7 on the Keyboard/Keypad page (0x07) are the eight modifier keys. They naturally form a 1-byte bitmap (Boot report byte 0; see [05-键盘详解.md](05-键盘详解.md)):

| Usage ID | Modifier | Report bit |
|---|---|---|
| `0xE0` | Left Control | bit0 |
| `0xE1` | Left Shift | bit1 |
| `0xE2` | Left Alt | bit2 |
| `0xE3` | Left GUI (Win/⌘) | bit3 |
| `0xE4` | Right Control | bit4 |
| `0xE5` | Right Shift | bit5 |
| `0xE6` | Right Alt (AltGr) | bit6 |
| `0xE7` | Right GUI | bit7 |

## 6. Usage rules at a glance

1. `Usage Page` is **Global** state: once set it stays in effect until the next set; `Usage / Usage Min / Usage Max` are **Local**: they are cleared as soon as one Main Item has been tagged (see [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md)).
2. A bitmap field declares a contiguous range with `Usage Minimum–Usage Maximum` in one step (for example LEDs 0x01–0x05); discrete Usages are listed one `Usage` at a time.
3. In an Array field, **the report value itself is the Usage ID to select**, so Usage Min/Max must cover the value range of Logical Min/Max, or the parser's table lookup misses.
4. "Extended usages" whose Usage goes beyond the current page's 16-bit ID space exist in some newer Usage Tables. When you meet one, follow the latest Usage Tables.

## 7. Usage type annotations

In the *HID Usage Tables*, each Usage has, besides its number, a **usage type** annotation that tells the host parser which semantic to apply to the field:

| Abbreviation | Full name | Semantics | Typical example |
|---|---|---|---|
| MC | Momentary Control | Momentary: 1 while held, 0 when released | Ordinary keys, media keys |
| OOC | On/Off Control | Two-state toggle: a state quantity | Num Lock LED |
| OSC | One-Shot Control | Single-shot trigger | Mute toggle |
| RTC | Re-trigger Control | Retriggerable | Some remote-control keys |
| DV | Dynamic Value | Dynamic numeric value | Axis, coordinate, wheel |
| DF | Dynamic Flag | Dynamic flag | Tip Switch, In Range |
| Sel | Selector | Pick one from a named set | Hat-switch named array |
| LC | Linear Control | Linear control quantity | Volume slider |
| CL / CA | Collection Logical / Application | Semantic label of a collection | Finger / Touch Screen |

A descriptor does not have to declare the type explicitly (the type lives in the Usage Tables, and the host parser looks it up by Usage number), but **the report structure must respect it**: making an OOC key an array selection, or reporting a DV axis as a bitmap, makes host-side behavior go wrong.

## 8. A workflow for looking up the Usage Tables

1. Decide the TLC (the Usage of the Application Collection) — that decides the OS classification;
2. Find the matching Usage Page in the Usage Tables index, and confirm the page number, the Usage ID you need, and its type annotation;
3. Check the value domain / bit width that Usage requires (DV items often note a suggested Logical range);
4. Vendor-private functions always go on a vendor page 0xFF00–0xFFFF, and must not occupy a standard number;
5. Record the version: the Usage Tables have several versions, and numbers are occasionally added. Note the version the descriptor comments rely on, so it can be checked later.

## 9. The Ordinal page (0x0A) and numbering semantics

The Ordinal page is for pure sequence semantics such as "which one." A typical case is an aid for numbering contacts in multi-touch. It is a page where "value = sequence number," used together with Array fields; whether to use it is up to the device vendor. Modern touch designs more often use Contact Identifier (0x51) instead (see [09-触摸屏触摸板与数字化仪.md](09-触摸屏触摸板与数字化仪.md)).

## Related nodes

- Parent: [00-HID概述与定位.md](00-HID概述与定位.md)
- Item encoding: [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md)
- Application branches: [05-键盘详解.md](05-键盘详解.md) | [06-鼠标详解.md](06-鼠标详解.md) | [07-消费控制与多媒体.md](07-消费控制与多媒体.md) | [08-游戏手柄与摇杆.md](08-游戏手柄与摇杆.md) | [09-触摸屏触摸板与数字化仪.md](09-触摸屏触摸板与数字化仪.md)
- Practical organization: [11-实战完整报告描述符.md](11-实战完整报告描述符.md)
