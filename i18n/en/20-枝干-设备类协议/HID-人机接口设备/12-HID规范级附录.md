---
title: "HID Specification Appendix: Requests, Usages, and Item Encoding"
layer: 枝干/设备类协议
section: HID-人机接口设备
doc-path: 20-枝干-设备类协议/HID-人机接口设备/12-HID规范级附录.md
---
# HID Specification Appendix: Requests, Usages, and Item Encoding

> 🌿 Knowledge-tree location: trunk → branch [device class] → sub-branch [HID] → appendix [specification quick reference]
> ⬆️ Parent: [00-HID概述与定位.md](00-HID概述与定位.md)
> 📖 This article is the numeric appendix to [04-传输与类特定请求.md](04-传输与类特定请求.md), [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md), and [03-Usage体系与集合.md](03-Usage体系与集合.md): every table is taken directly from **Device Class Definition for HID 1.11** and **HID Usage Tables 1.3** (cached at [../../80-参考资料/README.md](../../80-参考资料/README.md)). It gives only numbers and values. Narrative is in the detail pages.

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  %% size: large — expanded from every second-level heading of this article
  root(("HID specification appendix:<br/>requests, Usages, and<br/>Item encoding"))
    Complete class-specific request table
    Complete bCountryCode table
    Complete Usage Page table
    Generic Desktop<br/>page, complete Usage table
    Keyboard/<br/>Keypad page key-value table
    Complete LED page
    Button page
    Consumer page, complete table of common ranges
    Complete Digitizers page
    Complete Collection type table
    Complete Item encoding table
      Main
      Global
      Local
```

## 1. Complete class-specific request table (HID 1.11 §7.2)

Valid bRequest values (§7.2 main table): `0x01 GET_REPORT` (required on every device), `0x02 GET_IDLE`, `0x03 GET_PROTOCOL` (required on a Boot device), `0x04–0x08 reserved`, `0x09 SET_REPORT`, `0x0A SET_IDLE`, `0x0B SET_PROTOCOL` (required on a Boot device).

bmRequestType allows only two values: `10100001b (0x81)` = Direction:Device-to-Host / Type:Class / Recipient:Interface; `00100001b (0x21)` = Host-to-Device / Class / Interface.

| bRequest | Code | bmRequestType | wValue | wIndex | wLength | Data stage |
|---|---|---|---|---|---|---|
| GET_REPORT (§7.2.1) | 0x01 | 0x81 | Report Type (high byte) + Report ID (low byte) | Interface number | Report length | IN: report contents |
| GET_IDLE (§7.2.3) | 0x02 | 0x81 | 0 (high byte) + Report ID | Interface number | 1 | IN: 1-byte idle rate |
| GET_PROTOCOL (§7.2.5) | 0x03 | 0x81 | 0 | Interface number | 1 | IN: 0 = Boot protocol, 1 = Report protocol |
| SET_REPORT (§7.2.2) | 0x09 | 0x21 | Report Type (high) + Report ID (low) | Interface number | Report length | OUT: report contents |
| SET_IDLE (§7.2.4) | 0x0A | 0x21 | Duration (high byte) + Report ID (low byte) | Interface number | 0 | None |
| SET_PROTOCOL (§7.2.6) | 0x0B | 0x21 | 0 = Boot protocol, 1 = Report protocol | Interface number | 0 | None |

Points:

- **Report Type** (high byte of wValue, shared by GET/SET_REPORT): `01` Input, `02` Output, `03` Feature, `04–FF` reserved (§7.2.1).
- When Report ID is not used, the low byte of wValue is 0.
- SET_IDLE Duration: high byte 0 = suppress forever (report only on change); when non-zero, each unit = 4 ms, range 0.004–1.020 s, accuracy ±(10% + 2 ms); when Report ID=0 it applies to every input report (§7.2.4).
- Recommended default idle rate: keyboard 500 ms, mouse/joystick infinity (§7.2.4).
- Power-on default is the Report protocol; the host must not assume the current protocol before it switches (§7.2.6).
- Descriptor class request `GET_DESCRIPTOR`: bmRequestType `10000001b (0x81)`, high byte of wValue `0x21` (HID descriptor) / `0x22` (Report) / `0x23` (Physical), wIndex = interface number (§7.1.1).

## 2. Complete bCountryCode table (HID 1.11 §6.2.1, table attached after)

| Code (decimal) | Country | Code (decimal) | Country |
|---|---|---|---|
| 00 | Not supported (most devices fill in 0) | 18 | Netherlands |
| 01 | Arabic | 19 | Norway |
| 02 | Belgium | 20 | Persia |
| 03 | Canadian bilingual | 21 | Poland |
| 04 | Canadian French | 22 | Portugal |
| 05 | Czech | 23 | Russia |
| 06 | Denmark | 24 | Slovakia |
| 07 | Finland | 25 | Spain |
| 08 | France | 26 | Sweden |
| 09 | Germany | 27 | Swiss/French |
| 10 | Greece | 28 | Swiss/German |
| 11 | Hebrew | 29 | Switzerland |
| 12 | Hungary | 30 | Taiwan, China |
| 13 | International (ISO) | 31 | Turkish-Q |
| 14 | Italy | 32 | United Kingdom |
| 15 | Japan (katakana) | 33 | United States |
| 16 | Korea | 34 | Yugoslavia |
| 17 | Latin America | 35–255 | Reserved |

The field layout of the descriptor is in [01-HID描述符.md](01-HID描述符.md). The specification text: a keyboard may use this to declare the keycap language; other devices are not required to fill a non-zero value (§6.2.1).

## 3. Complete Usage Page table (HUT 1.7 §3, Table 3.1 Usage Page Summary)

| Page ID | Name | | Page ID | Name |
|---|---|---|---|---|
| 0x00 | Undefined | | 0x42–0x58 | Reserved |
| 0x01 | Generic Desktop | | 0x59 | Lighting And Illumination |
| 0x02 | Simulation Controls | | 0x5A–0x7F | Reserved |
| 0x03 | VR Controls | | 0x80 | Monitor |
| 0x04 | Sport Controls | | 0x81 | Monitor Enumerated |
| 0x05 | Game Controls | | 0x82 | VESA Virtual Controls |
| 0x06 | Generic Device Controls | | 0x83 | Reserved |
| 0x07 | Keyboard/Keypad | | 0x84 | Power |
| 0x08 | LED | | 0x85 | Battery System |
| 0x09 | Button | | 0x86–0x8B | Reserved |
| 0x0A | Ordinal | | 0x8C | Barcode Scanner |
| 0x0B | Telephony Device | | 0x8D | Scales |
| 0x0C | Consumer | | 0x8E | Magnetic Stripe Reader |
| 0x0D | Digitizers | | 0x8F | Reserved |
| 0x0E | Haptics | | 0x90 | Camera Control |
| 0x0F | Physical Input Device | | 0x91 | Arcade |
| 0x10 | Unicode | | 0x92 | Gaming Device |
| 0x11 | SoC (HUT 1.7 §20; reserved in HUT 1.3) | | 0x93–0xF1CF | Reserved |
| 0x12 | Eye and Head Trackers | | 0xF1D0 | FIDO Alliance |
| 0x13 | Reserved | | 0xF1D1–0xFEFF | Reserved |
| 0x14 | Auxiliary Display | | 0xFF00–0xFFFF | Vendor-defined |
| 0x15–0x1F | Reserved | | 0x20 Sensors, 0x21–0x3F reserved, 0x40 Medical Instrument, 0x41 Braille Display | |

Convention (HUT §3.1): Usage ID 0 is always reserved; 0x01–0x1F are reserved for top-level collections; Usage = page (high 16 bits) + ID (low 16 bits). The page may be declared with a Usage Page Item to save bytes.

## 4. Complete Usage table of the Generic Desktop page (0x01) (HUT §4, Table 4.1)

| Usage ID | Name | Type | | Usage ID | Name | Type |
|---|---|---|---|---|---|---|
| 0x00 | Undefined | — | | 0x81 | System Power Down | OSC |
| 0x01 | Pointer | CP | | 0x82 | System Sleep | OSC |
| 0x02 | Mouse | CA | | 0x83 | System Wake Up | OSC |
| 0x03 | Reserved | — | | 0x84 | System Context Menu | OSC |
| 0x04 | Joystick | CA | | 0x85 | System Main Menu | OSC |
| 0x05 | Gamepad | CA | | 0x86 | System App Menu | OSC |
| 0x06 | Keyboard | CA | | 0x87 | System Menu Help | OSC |
| 0x07 | Keypad | CA | | 0x88 | System Menu Exit | OSC |
| 0x08 | Multi-axis Controller | CA | | 0x89 | System Menu Select | OSC |
| 0x09 | Tablet PC System Controls | CA | | 0x8A–0x8D | System Menu Right/Left/Up/Down | RTC |
| 0x0A | Water Cooling Device | CA | | 0x8E | System Cold Restart | OSC |
| 0x0B | Computer Chassis Device | CA | | 0x8F | System Warm Restart | OSC |
| 0x0C | Wireless Radio Controls | CA | | 0x90–0x93 | D-pad Up/Down/Right/Left | OOC |
| 0x0D | Portable Device Control | CA | | 0x94/0x95 | Index/Palm Trigger | MC/DV |
| 0x0E | System Multi-Axis Controller | CA | | 0x96 | Thumbstick | CP |
| 0x0F | Spatial Controller | CA | | 0x97/0x98 | System Function Shift(+Lock) | MC/OOC |
| 0x10 | Assistive Control | CA | | 0x99 | Function Shift Lock Indicator | DV |
| 0x11 | Device Dock | CA | | 0x9A | System Dismiss Notification | OSC |
| 0x12 | Dockable Device | CA | | 0x9B | System Do Not Disturb | OOC |
| 0x13 | Call State Management Control | CA | | 0x9C–0x9F | Reserved | — |
| 0x14–0x2F | Reserved | — | | 0xA0/0xA1 | System Dock/Undock | OSC |
| 0x30–0x38 | X,Y,Z,Rx,Ry,Rz,Slider,Dial,Wheel | DV | | 0xA2 | System Setup | OSC |
| 0x39 | Hat switch | DV | | 0xA3–0xA6 | (Debugger) Break class | OSC |
| 0x3A | Counted Buffer | CL | | 0xA7 | System Speaker Mute | OSC |
| 0x3B | Byte Count | DV | | 0xA8 | System Hibernate | OSC |
| 0x3C | Motion Wakeup | OSC/DF | | 0xA9–0xAF | Reserved | — |
| 0x3D/0x3E | Start/Select | OOC | | 0xB0–0xB7 | System Display Invert/Internal/External/Both/Dual/Toggle Int-Ext/Swap/Toggle LCD Autoscale | OSC |
| 0x3F | Reserved | — | | 0xB8–0xBF | Reserved | — |
| 0x40–0x46 | Vx,Vy,Vz,Vbrx,Vbry,Vbrz,Vno | DV | | 0xC0 | Sensor Zone | CL |
| 0x47 | Feature Notification | DV/DF | | 0xC1/0xC2 | RPM / Coolant Level | DV |
| 0x48 | Resolution Multiplier | DV | | 0xC3 | Coolant Critical Level | SV |
| 0x49–0x4C | Qx,Qy,Qz,Qw | DV | | 0xC4 | Coolant Pump | US |
| 0x4D–0x7F | Reserved | — | | 0xC5 | Chassis Enclosure | CL |
| 0x80 | System Control | CA | | 0xC6–0xC8 | Wireless Radio Button/LED/Slider | OOC |
| 0xC9/0xCA | Display Rotation Lock Button/Slider | OOC | | 0xD6 | Dockable Device Object Type | DV |
| 0xCB | Control Enable | DF | | 0xD7–0xDF | Reserved | — |
| 0xCC–0xCF | Reserved | — | | 0xE0/0xE2 | Call Active LED / Call Mute LED | OOC |
| 0xD0–0xD3 | Dock UDID/Vendor ID/Prim Usage Page/Prim Usage ID | DV | | 0xE1 | Call Mute Toggle | OSC |
| 0xD4/0xD5 | Docking State / Display Occlusion | DF/CL | | 0xE3–0xFFFF | Reserved | — |

A common mouse/keyboard combination: mouse = `Pointer(0x01)` + X/Y (0x30/0x31) + Wheel (0x38) (wheel-resolution extension uses 0x48 Resolution Multiplier; see [06-鼠标详解.md](06-鼠标详解.md)).

## 5. Keyboard/Keypad page (0x07) key-value table (HUT §10)

Every key-code type is Sel; the modifier keys (0xE0–0xE7) are DV. A Boot keyboard supports at least the keys marked Boot (see [05-键盘详解.md](05-键盘详解.md)).

| ID | Key | | ID | Key | | ID | Key |
|---|---|---|---|---|---|---|---|
| 0x00 | Reserved (no key pressed) | | 0x1E–0x27 | 1 2 3 4 5 6 7 8 9 0 | | 0x54 | Keypad / |
| 0x01 | ErrorRollOver | | 0x28 | Return (ENTER) | | 0x55 | Keypad * |
| 0x02 | POSTFail | | 0x29 | ESC | | 0x56 | Keypad - |
| 0x03 | ErrorUndefined | | 0x2A | DELETE (backspace) | | 0x57 | Keypad + |
| 0x04 | a A | | 0x2B | Tab | | 0x58 | Keypad ENTER |
| 0x05 | b B | | 0x2C | Spacebar | | 0x59–0x62 | Keypad 1–9, 0 (including the End/arrow/Insert reuse) |
| 0x06 | c C | | 0x2D | - _ | | 0x63 | Keypad . |
| 0x07 | d D | | 0x2E | = + | | 0x64 | Non-US \ \| |
| 0x08 | e E | | 0x2F | [ { | | 0x65 | Application (menu key) |
| 0x09 | f F | | 0x30 | ] } | | 0x66 | Power |
| 0x0A | g G | | 0x31 | \ \| | | 0x67 | Keypad = |
| 0x0B | h H | | 0x32 | Non-US # ~ | | 0x68–0x73 | F13–F24 (**not** multimedia keys) |
| 0x0C | i I | | 0x33 | ; : | | 0x74 | Execute |
| 0x0D | j J | | 0x34 | ' " | | 0x75 | Help |
| 0x0E | k K | | 0x35 | ` ~ | | 0x76 | Menu |
| 0x0F | l L | | 0x36 | , < | | 0x77 | Select |
| 0x10 | m M | | 0x37 | . > | | 0x78 | Stop |
| 0x11 | n N | | 0x38 | / ? | | 0x79 | Again |
| 0x12 | o O | | 0x39 | Caps Lock | | 0x7A | Undo |
| 0x13 | p P | | 0x3A–0x45 | F1–F12 | | 0x7B | Cut |
| 0x14 | q Q | | 0x46 | PrintScreen | | 0x7C | Copy |
| 0x15 | r R | | 0x47 | Scroll Lock | | 0x7D | Paste |
| 0x16 | s S | | 0x48 | Pause | | 0x7E | Find |
| 0x17 | t T | | 0x49 | Insert | | 0x7F | Mute |
| 0x18 | u U | | 0x4A | Home | | 0x80 | Volume Up |
| 0x19 | v V | | 0x4B | PageUp | | 0x81 | Volume Down |
| 0x1A | w W | | 0x4C | Delete Forward | | 0x82–0x84 | Locking Caps/Num/Scroll (locking style, legacy) |
| 0x1B | x X | | 0x4D | End | | 0x85 | Keypad Comma |
| 0x1C | y Y | | 0x4E | PageDown | | 0x86 | Keypad Equal Sign |
| 0x1D | z Z | | 0x4F–0x52 | →←↓↑ | | 0x87–0x8F | International1–9 |
| 0x53 | Keypad Num Lock | | 0x9A | SysReq/Attention | | 0x90–0x98 | LANG1–LANG9 (Japanese/Korean IME and so on) |

Other ranges: `0x99–0xA4` editing keys near Alternate Erase/SysReq (see the table above), `0xA5–0xAF` reserved, `0xB0–0xDF` keyboard-specific Keypad extensions (00/000, thousands separator, hexadecimal Keypad A–F, Memory Store, and so on; the original of HUT §10 Table).

**Modifier keys 0xE0–0xE7** (byte bit order = bit0–bit7 of byte 1 of the report):

| ID | Bit | Key | ID | Bit | Key |
|---|---|---|---|---|---|
| 0xE0 | bit0 | Left Control | 0xE4 | bit4 | Right Control |
| 0xE1 | bit1 | Left Shift | 0xE5 | bit5 | Right Shift |
| 0xE2 | bit2 | Left Alt | 0xE6 | bit6 | Right Alt |
| 0xE3 | bit3 | Left GUI (Win/⌘) | 0xE7 | bit7 | Right GUI |

> Erratum note: 0x68–0x73 are the **F13–F24** function keys. "Media keys" (Play/Pause, volume, and so on) are on the **Consumer page (0x0C)**; see §8. Volume up and down also exist as 0x7F–0x81 (Mute/Volume Up/Down) on the keyboard page and as 0xE2/0xE9/0xEA on the Consumer page. Firmware picks one according to the product (HUT §10/§15).

## 6. Complete LED page (0x08) (HUT §11)

Every LED is OOC (single-button toggle semantics: 1 on, 0 off). Exceptions are in the subsections of §11.

| ID | Indicator | | ID | Indicator | | ID | Indicator |
|---|---|---|---|---|---|---|---|
| 0x00 | Undefined | | 0x18 | Recording Format Detect | | 0x30 | Remote |
| 0x01 | Num Lock | | 0x19 | Off-Hook | | 0x31 | Forward |
| 0x02 | Caps Lock | | 0x1A | Ring | | 0x32 | Reverse |
| 0x03 | Scroll Lock | | 0x1B | Message Waiting | | 0x33 | Stop |
| 0x04 | Compose | | 0x1C | Data Mode | | 0x34 | Rewind |
| 0x05 | Kana | | 0x1D | Battery Operation | | 0x35 | Fast Forward |
| 0x06 | Power | | 0x1E | Battery OK | | 0x36 | Play |
| 0x07 | Shift | | 0x1F | Battery Low | | 0x37 | Pause |
| 0x08 | Do Not Disturb | | 0x20 | Speaker | | 0x38 | Record |
| 0x09 | Mute | | 0x21 | Head Set | | 0x39 | Error |
| 0x0A | Tone Enable | | 0x22 | Hold | | 0x3A | Usage Selected Indicator (US) |
| 0x0B | High Cut Filter | | 0x23 | Microphone | | 0x3B | Usage In Use Indicator (US) |
| 0x0C | Low Cut Filter | | 0x24 | Coverage | | 0x3C | Usage Multi Mode Indicator (UM) |
| 0x0D | Equalizer Enable | | 0x25 | Night Mode | | 0x3D–0x41 | Indicator On/Flash/Slow Blink/Fast Blink/Off (Sel) |
| 0x0E | Sound Field On | | 0x26 | Send Calls | | 0x42–0x46 | Flash / slow blink / fast blink On/Off time (DV) |
| 0x0F | Surround On | | 0x27 | Conference | | 0x47 | Usage Indicator Color (UM) |
| 0x10 | Repeat | | 0x28 | Stand-by | | 0x48–0x4A | Indicator Color Red/Green/Amber |
| 0x11 | Stereo | | 0x29 | Camera On | | 0x4B | Reserved |
| 0x12 | Sampling Rate Detect | | 0x2A | Camera Off | | 0x4C | Paper Out |
| 0x13 | Spinning | | 0x2B | On-Line | | 0x4D | Paper Jam |
| 0x14 | CAV | | 0x2C | Off-Line | | 0x4E–0x4F | Embedded/Magnetic Card Indicator |
| 0x15 | CLV | | 0x2D | Busy | | 0x4F+ | Optical Card / … (tail of HUT §11 Table) |
| 0x16 | Recording Format Detect (repeated segment) | | 0x2E | Ready | | 0x47 and after, see the original table in HUT §11 |
| 0x17 | before Off-Hook | | 0x2F | Paper-Out | | |

> Note: the front of the table above (0x00–0x2F) and the back (0x30–0x4x) are both taken from HUT §11. A few rows are shifted because the PDF is two columns; for name ↔ ID, the original table in the specification wins. A keyboard commonly uses only 0x01–0x05 (Num/Caps/Scroll/Compose/Kana). The rest are indicators for telephone / audio-video devices.

## 7. Button page (0x09) (HUT §12)

- **No fixed upper bound on the number**: Usage ID = button index. `0x01` Primary (left button / trigger), `0x02` Secondary (right button), `0x03` Tertiary. The larger the index, the weaker the selection semantics; `0xFFFF` = Button 65535 (Table 12.1).
- `0x00` = "no button pressed" (when used as an Array selector).
- The type depends on the declaration: it may be Sel (Array; commonly keyboard wheel / mouse buttons), OOC, MC, or OSC (Table 12.1 Note).
- GUI convention: Button 1 = select / drag / double-click (the only physical button on macOS); Button 2 = properties / right-click menu; Button 3 and above rarely have a system-level function (HUT §12 body text).

## 8. Common ranges of the Consumer page (0x0C), in full (HUT §15, Table 15.1)

Consumer-page controls are all "application level" (they act on a concrete device, not on the system as a whole; declared at the top of the page). How multimedia-key firmware is written is in [07-消费控制与多媒体.md](07-消费控制与多媒体.md).

| ID | Name | Type | | ID | Name | Type |
|---|---|---|---|---|---|---|
| 0x01 | Consumer Control | CA | | 0xB7 | Stop | OSC |
| 0x02 | Numeric Key Pad | NAry | | 0xB8 | Eject | OSC |
| 0x03 | Programmable Buttons | NAry | | 0xB9 | Random Play | OOC |
| 0x04 | Microphone | CA | | 0xBA | Select Disc | NAry |
| 0x05 | Headphone | CA | | 0xBB | Enter Disc | MC |
| 0x06 | Graphic Equalizer | CA | | 0xBC | Repeat | SC |
| 0x20 | +10 | OSC | | 0xBD | Tracking | LC |
| 0x21 | +100 | OSC | | 0xBE | Track Normal | OSC |
| 0x22 | AM/PM | OSC | | 0xBF | Slow Tracking | OSC |
| 0x30 | Power | OOC | | 0xC0 | Frame Forward | RTC |
| 0x31 | Reset | OSC | | 0xC1 | Frame Back | RTC |
| 0x32 | Sleep | OSC | | 0xC2 | Mark | OSC |
| 0x33 | Sleep After | OSC | | 0xC3 | Clear Mark | OSC |
| 0x34 | Sleep Mode | RTC | | 0xC4 | Repeat From Mark | OSC |
| 0x35 | Illumination | OOC | | 0xC5 | Return To Mark | OSC |
| 0x36 | Function Buttons | NAry | | 0xC6 | Search Mark Forward | OSC |
| 0x40 | Menu | OSC | | 0xC7 | Search Mark Backwards | OSC |
| 0x41 | Menu Pick | OSC | | 0xC8 | Counter Reset | OSC |
| 0x42–0x45 | Menu Up/Down/Left/Right | OSC | | 0xC9 | Show Counter | OSC |
| 0x46 | Menu Escape | OSC | | 0xCA | Tracking Increment | RTC |
| 0x47/0x48 | Menu Value Increase/Decrease | OSC | | 0xCB | Tracking Decrement | RTC |
| 0x60 | Data On Screen | OSC | | 0xCC | Stop/Eject | OSC |
| 0x61/0x62 | Closed Caption (+Select) | OSC | | 0xCD | Play/Pause | OSC |
| 0x63 | VCR/TV | OSC | | 0xCE | Play/Skip | OSC |
| 0x64 | Broadcast Mode | OSC | | 0xCF | Voice Command | OSC |
| 0x65 | Snapshot | OSC | | 0xD0–0xD9 | Game-recording / camera-capture switch segment [HUTRR35/66/68] | Sel/OOC |
| 0x66 | Still | OOC | | 0xE0 | Volume | LC |
| 0x67–0x6D | PiP Toggle/Swap, red/green/blue/yellow menu keys, Aspect | OSC/MC | | 0xE1 | Balance | LC |
| 0x6E–0x7F | 3D Mode, brightness / backlight / keyboard-backlight segment [HUTRR41/42] | OSC/OOC | | 0xE2 | **Mute** | OOC |
| 0x80–0x8F | Selection/Mode Step/Enter Channel, Media Select Computer/TV/WWW/DVD/Telephone/Guide/Video Phone/Games | OSC/Sel | | 0xE3 | Bass | LC |
| 0x90–0x9E | Media Select Messages/CD/VCR/Tuner…, Channel Increment/Decrement | Sel/OSC | | 0xE4 | Treble | LC |
| 0xA0–0xA4 | VCR Plus/Once/Daily/Weekly/Monthly | OSC | | 0xE5 | Bass Boost | OOC |
| 0xB0 | Play | OOC | | 0xE6 | Surround Mode | OSC |
| 0xB1 | Pause | OOC | | 0xE7 | Loudness | OOC |
| 0xB2 | Record | OOC | | 0xE8 | MPX | OOC |
| 0xB3 | Fast Forward | OOC | | 0xE9 | **Volume Increment** (volume +) | RTC |
| 0xB4 | Rewind | OOC | | 0xEA | **Volume Decrement** (volume −) | RTC |
| 0xB5 | Scan Next Track | OSC | | 0xEB–0xEF | Reserved | — |
| 0xB6 | Scan Previous Track | OSC | | 0xF0–0xF5 | Speed Select/Playback Speed/Standard/Long/Extended Play/Slow | OSC/NAry/Sel |

Other common ranges: `0x100–0x10D` environmental control (fan / lights / alarm), `0x150–0x155` Balance/Bass/Treble increment and decrement (RTC), `0x160–0x17F` speaker-channel layout (CL), `0x180–0x1C8` the AL application-launch range (AL Calculator 0x192, AL Email Reader 0x18A, AL Internet Browser 0x196, and so on, Sel), `0x200+` Generic GUI Application Controls and the AC range (AC New 0x206, AC Search 0x221, AC Home 0x223, AC Back 0x224, AC Forward 0x225, AC Refresh 0x227, AC Bookmarks 0x22A, Sel), `0x2C0–0x2CC` keyboard assistive properties [HUTRR15].

## 9. Complete Digitizers page (0x0D) (HUT §16)

> The two-column PDF extraction of this table is shifted. It is rearranged as "number + name + (type)." A few types follow the original of HUT §16.

| ID | Name (type) | | ID | Name (type) |
|---|---|---|---|---|
| 0x01 | Digitizer (CA) | | 0x30 | Tip Pressure (DV) |
| 0x02 | Pen (CA) | | 0x31 | Barrel Pressure (DV) |
| 0x03 | Light Pen (CA) | | 0x32 | **In Range (DV)** |
| 0x04 | Touch Screen (CA) | | 0x33 | **Touch (DV)** |
| 0x05 | Touch Pad (CA) | | 0x34 | Untouch (DV) |
| 0x06 | Whiteboard (CA) | | 0x35 | Tap (MC) |
| 0x07 | Coordinate Measuring Machine (CA) | | 0x36 | Quality (MC) |
| 0x08 | 3D Digitizer (CA) | | 0x37 | Data Valid (OSC) |
| 0x09 | Stereo Plotter (CA) | | 0x38 | Transducer Index (DV) |
| 0x0A | Articulated Arm (CA) | | 0x39 | Tablet Function Keys (CL) |
| 0x0B | Armature (CA) | | 0x3A | Program Change Keys (CL) |
| 0x0C | Multiple Point Digitizer (CA) | | 0x3B | Battery Strength (DV) |
| 0x0D | Free Space Wand (CA) | | 0x3C | Invert (MC) |
| 0x0E | Device Configuration (CA) | | 0x3D / 0x3E | **X Tilt / Y Tilt** (DV) |
| 0x0F | Capacitive Heat Map Digitizer (CA) | | 0x3F / 0x40 | Azimuth / Altitude (DV) |
| 0x10–0x1F | Reserved | | 0x41 | **Twist** (DV) |
| 0x20 | Puck (CA) | | 0x42 | **Tip Switch** (MC) |
| 0x21 | Finger (CA) | | 0x43 | Secondary Tip Switch (MC) |
| 0x22 | Device settings (CA) | | 0x44 | **Barrel Switch** (MC) |
| 0x23 | Character Gesture (CA) | | 0x45 | **Eraser** (MC) |
| 0x24–0x2F | Reserved | | 0x46 | Tablet Pick (MC) |
| 0x47 | Touch Valid (MC) | | 0x54 | **Contact Count** (DV) |
| 0x48 / 0x49 | Width / Height (DV) | | 0x55 | **Contact Count Maximum** (SV) |
| 0x4A–0x50 | Reserved | | 0x56 | Scan Time (DV) |
| 0x51 | Contact Identifier (DV) | | 0x57 / 0x58 | Surface Switch / Button Switch (DF) |
| 0x52 | Device Mode (DV) | | 0x59 | Pad Type (SF) |
| 0x53 | Device Identifier (DV/SV) | | 0x5A | Secondary Barrel Switch (MC) |
| 0x5B–0x69 | Pen serial number / preferred color / gesture-character segment (SV/DV/MC/Sel) | | 0x60–0x6D | Latency Mode / gesture data / capacitive heat-map segment [HUTRR45/51/54/63] |

The practical descriptor for the minimum set Windows multi-touch PIP needs (Touch trigger + Contact Count + coordinates + 0x47/0x48/0x49) is in [09-触摸屏触摸板与数字化仪.md](09-触摸屏触摸板与数字化仪.md).

## 10. Complete Collection type table (HID 1.11 §6.2.2.4 / §6.2.2.6)

Data field of the Collection Item (D7=1 means vendor-defined):

| Value | Type | Meaning |
|---|---|---|
| 0x00 | Physical | Geometric grouping (for example a set of axes, a Pointer collection) |
| 0x01 | Application | Top-level application collection (mouse/keyboard). The system loads a driver by it; each TLC must have exactly one |
| 0x02 | Logical | Data-structure association (for example a buffer + a byte count) |
| 0x03 | Report | Contains one Report ID and wraps every field of that report |
| 0x04 | Named Array | Names an array selector |
| 0x05 | Usage Switch | Modifies the semantics of the contained Usages (for example turning an LED-page usage into an indicator) |
| 0x06 | Usage Modifier | Extends a control's operating mode (for example letting an LED blink or change color) |
| 0x07–0x7F | Reserved | — |
| 0x80–0xFF | Vendor-defined | An application that meets an unknown vendor collection must ignore every Main Item inside it |

Rules: Collections may nest; everything except the top-level Application is optional; a Collection produces no data, but it must be associated with a Usage (§6.2.2.6).

## 11. Complete Item encoding table (HID 1.11 §5.3, §6.2.2.1–6.2.2.9)

Short Item prefix = `bTag(4bit) | bType(2bit) | bSize(2bit)`: bSize 0/1/2/3 = 0/1/2/4 bytes of data; bType 0 = Main, 1 = Global, 2 = Local, 3 = reserved. Long Item: the prefix is fixed at `0xFE` (bSize=2 means "long-item marker," bType=3/11b), followed by bDataSize (number of data bytes) and bLongItemTag. HID 1.11 defines no Long tag. The range `0xF0–0xFF` is vendor-defined (§6.2.2.3).

### Main (bType=00, data fields / grouping)

| Item | Prefix (excluding nn) | Full prefix example (bSize=1) | Description |
|---|---|---|---|
| Input | 1000 00 nn | 0x80 | Define an input field; D0 Data/Constant, D1 Array/Variable, D2 Absolute/Relative, D3 NoWrap/Wrap, D4 Linear/NonLinear, D5 Preferred/NoPreferred, D6 NoNull/NullState, D7 reserved, D8 BitField/BufferedBytes (§6.2.2.5) |
| Output | 1001 00 nn | 0x90 | Output field; D7 = NonVolatile/Volatile, other bits the same as Input |
| Feature | 1011 00 nn | 0xB0 | Feature field; bit definitions the same as Output |
| Collection | 1010 00 nn | 0xA1 | Data = collection type (see §10) |
| End Collection | 1100 00 nn | 0xC0 | Close the collection |
| Reserved | 1101–1111 00 nn | — | — |

### Global (bType=01, rewrites the global state table, in effect for every later Main)

| Item | Prefix (bSize=1) | Item | Prefix (bSize=1) |
|---|---|---|---|
| Usage Page | 0000 01 nn = 0x04 | Report Size | 0111 01 nn = 0x74 |
| Logical Minimum | 0001 01 nn = 0x14 | Report ID | 1000 01 nn = 0x84 |
| Logical Maximum | 0010 01 nn = 0x24 | Report Count | 1001 01 nn = 0x94 |
| Physical Minimum | 0011 01 nn = 0x34 | Push | 1010 01 nn = 0xA4 |
| Physical Maximum | 0100 01 nn = 0x44 | Pop | 1011 01 nn = 0xB4 |
| Unit Exponent | 0101 01 nn = 0x54 | Reserved | 1100 01–1111 01 nn |
| Unit | 0110 01 nn = 0x64 | — | — |

Note: when Physical Min/Max are undefined they fall back to the Logical values. The Unit/Exponent encoding table (nibble semantics, 0=None/1=cm, and so on) is in [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md) and §6.2.2.7.

### Local (bType=10, in effect only for the next Main, then cleared)

| Item | Prefix (bSize=1) | Item | Prefix (bSize=1) |
|---|---|---|---|
| Usage | 0000 10 nn = 0x08 | Reserved | 0110 10 nn |
| Usage Minimum | 0001 10 nn = 0x18 | String Index | 0111 10 nn = 0x78 |
| Usage Maximum | 0010 10 nn = 0x28 | String Minimum | 1000 10 nn = 0x88 |
| Designator Index | 0011 10 nn = 0x38 | String Maximum | 1001 10 nn = 0x98 |
| Designator Minimum | 0100 10 nn = 0x48 | Delimiter | 1010 10 nn = 0xA8 |
| Designator Maximum | 0101 10 nn = 0x58 | Reserved | 1011 10–1111 10 nn |

A Local item is cleared automatically when a Main item is met, with no global side effect. Delimiter defines an alias group for the same control (§6.2.2.8).

## Related nodes

- Parent sub-branch: [00-HID概述与定位.md](00-HID概述与定位.md); request practice: [04-传输与类特定请求.md](04-传输与类特定请求.md)
- Descriptor and Item derivation: [01-HID描述符.md](01-HID描述符.md) / [02-报告描述符与Item编码.md](02-报告描述符与Item编码.md)
- Device detail: [05-键盘详解.md](05-键盘详解.md) / [06-鼠标详解.md](06-鼠标详解.md) / [07-消费控制与多媒体.md](07-消费控制与多媒体.md) / [09-触摸屏触摸板与数字化仪.md](09-触摸屏触摸板与数字化仪.md)
- Cached originals: [../../80-参考资料/README.md](../../80-参考资料/README.md) (HID-1.11.pdf, HID-UsageTables-1.3.pdf)
