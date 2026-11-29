---
title: "USB4 DROM: Device ROM specification"
layer: 枝干/高速演进
doc-path: 40-枝干-高速演进/08-USB4-DROM设备ROM规范.md
---
# USB4 DROM: Device ROM specification

> 🌳 Knowledge-tree location: trunk → branch [High-speed evolution] → leaf
> Parent: [05 USB4 in depth: routing, tunnels, and configuration](05-USB4深入-路由隧道与配置.md) · Spec-text cache: [../../80-参考资料/usb-core/USB4-Specification-v2-2025-11.zip](../80-参考资料/usb-core/USB4-Specification-v2-2025-11.zip) (contains `USB4 DROM Specification November 2025.pdf`, Rev 1.2)
> Every number in this leaf was taken from that PDF (extracted with pdftotext).

<!-- overview -->
**Article structure overview (mind map)**

```mermaid
mindmap
  root(("USB4 DROM:<br/>Device ROM specification"))
    What DROM is
    How it is accessed
    Structure
    Header Section
    Adapter Entries<br/>and Generic Entries
    TBT3 compatibility
    Engineering points
```

## 1. What DROM is

DROM (Device ROM) is a block of **static read-only descriptive data** in a USB4 product. The CM (Connection Manager, usually the host-side enumeration driver) reads it through the router configuration space, to learn the device's vendor information, adapter preferences, and vendor-defined entries. The key property (§4): **DROM is static and does not reflect the product's dynamic state** — dynamic capability lives in the Router/Adapter configuration-space registers (see [05 USB4 in depth](05-USB4深入-路由隧道与配置.md)).

## 2. How it is accessed (§2)

DROM is read with an ordinary **Read Configuration Request** (the same way Router configuration space is read), so the CM needs no special protocol. Bit-order convention (§3): multi-byte fields are described **big-endian** and organized as 32-bit DWords — consistent with the rest of USB4 configuration space.

## 3. Structure (§4)

```
USB4 DROM
├── Header Section (required, §5)
├── Adapter Entries (§6: DP Adapter entries and others)
└── Generic Entries (§7: vendor / generic entries)
```

- Reserved fields must be written as 0, and any Reserved value that is read is ignored;
- A field with the `bcd` prefix is a BCD version encoding: 0xJJMN = JJ.M.N (for example 2.1.3 → 0213H, 3.0 → 0300H).

## 4. Header Section (§5, required)

Key fields of the header (Figure 5-1 / Table 5-1):

| Offset | Content | Description |
|---|---|---|
| 0–8 | Reserved + basic identification area | Reserved fields set to 0 |
| 9 | CRC32 | Integrity check covering the DROM content |
| 13 | Version (bcd) | DROM format version |
| … | Length | Total DROM length (the CM uses it to bound the read range) |

(The byte-by-byte layout follows specification Figure 5-1/Table 5-1. This leaf gives field meaning and offset anchors.)

## 5. Adapter Entries and Generic Entries (§6/§7)

- **Adapter Entries**: override information given adapter by adapter — typically a **DP Adapter entry** (vendor-specific preferences of a DP IN/OUT adapter: DPCD capability overrides, pin-assignment preferences, and so on), which the CM reads before setting up a DP tunnel;
- **Generic Entries**: key-value general entries (vendor name, model string, certification information, and so on). The entry type is defined by the Type encoding in specification §7;
- Unused Adapter Entry slots are reserved (Unused Adapter Entries in the structure figure).

## 6. TBT3 compatibility (§8)

DROM also has to satisfy Thunderbolt 3 interoperation cases: a TBT3 CM may read the ROM the Thunderbolt way, so the DROM header/entry layout keeps a compatible mapping to the TBT3 ROM (§8 details the compatibility rules).

## 7. Engineering points

1. A self-developed USB4 dock/card: DROM must at least have a legal Header (CRC32 correct), or the CM may refuse to trust the rest of the configuration;
2. DP preferences (such as forcing a Pin Assignment, or disabling some DPCD) are preferably written in a DP Adapter Entry, rather than left for the CM to guess;
3. Debug: CM logs (Windows USB4 CM logs / the Linux thunderbolt-net adjacent tool) print the DROM read result.

## Related nodes

- Parent: [05 USB4 in depth: routing, tunnels, and configuration](05-USB4深入-路由隧道与配置.md) · [07 USB4 at spec level: configuration space and tunnels](07-USB4规范级-配置空间与隧道.md)
- Neighbor: [USB4 and Thunderbolt integration](02-USB4与雷电整合.md) (TBT3 compatibility background)
- Spec cache: [80 Reference material](../80-参考资料/README.md)
