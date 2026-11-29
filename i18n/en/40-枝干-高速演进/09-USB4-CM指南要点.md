---
title: "USB4 CM guide essentials (Connection Manager Guide 2.0)"
layer: 枝干/高速演进
doc-path: 40-枝干-高速演进/09-USB4-CM指南要点.md
---
# USB4 CM guide essentials (Connection Manager Guide 2.0)

> 🌳 Knowledge-tree location: trunk → branch [High-speed evolution] → leaf
> Parent: [07 USB4 at spec level: configuration space and tunnels](07-USB4规范级-配置空间与隧道.md) · [08 USB4 DROM](08-USB4-DROM设备ROM规范.md)
> Spec-text cache: `80-参考资料/usb-core/USB4-Specification-v2-2025-11.zip` contains `USB4 Connection Manager Guide 2.0 November 2025.pdf` (2.0 rev1.2, 2026-01, including 80G lane initialization alignment). This leaf extracts the implementation essentials of that guide (it is not the specification itself; an implementation follows the guide).

<!-- overview -->
**Article structure overview (mind map)**

```mermaid
mindmap
  root(("USB4 CM guide essentials"))
    What the CM guide is
    Initialization and the transmit/receive skeleton
    DROM and PCIe access
    Connection events and tunnel setup
    v2/80G deltas
```

## 1. What the CM guide is

The USB4 specification defines the "protocol." The CM guide defines the **reference implementation flow of the connection manager**: initialization order, transmit and receive paths, hot-plug handling, DROM access, PCIe BAR access, and the full pseudocode-level steps for setting up and tearing down a tunnel (2.0 rev1.2 is already aligned with USB4 v2/80G). People writing USB4 firmware/drivers follow it.

## 2. Initialization and the transmit/receive skeleton

| Stage | Essentials |
|---|---|
| Ring 0 initialization (§2.1) | The minimum runtime environment on the Host Router side: map register space, enable the Doorbell/Cookie mechanism |
| CM transmit flow (§2.2) | Build a Control Packet → write the Tx Ring → ring the Doorbell → wait for Completion |
| CM receive flow (§2.3) | Rx Ring event → decide the packet type (Config/Notification) → dispatch handling → return the buffer |
| Host Interface reset (§2.4) | State-retention requirements when a Host Interface Card/controller is reset |

## 3. DROM and PCIe access

- **DROM access (§2.5)**: a Read Configuration Request reads it directly (structure in [08 USB4 DROM](08-USB4-DROM设备ROM规范.md)). The CM should check CRC32 before trusting the content;
- **PCIe memory BAR access (§2.6)**: read and write an endpoint device's BAR through the PCIe tunnel — note that this access is unavailable before the tunnel is set up (build the PCIe Path first).

## 4. Connection events and tunnel setup (§3.x)

Connection-event detection → Hot Plug Event Packet (it can be masked by the Adapter's DHP bit; see the ADP_CS registers in [article 07](07-USB4规范级-配置空间与隧道.md)) → read DROM → allocate Adapter/HopID → configure Path by Path → enable the Path. Teardown is the reverse, and traffic must be stopped before the HopID is reclaimed.

## 5. v2/80G deltas (rev1.2)

- The **80G lane initialization** flow is aligned with USB4 v2 (the training-parameter entry for Gen4/PAM-3);
- DROM adds a **Generic Entry for tunneled path** (a vendor entry for a tunneled path; recorded in the rev1.2 change list).

## Related nodes

- [05 USB4 in depth: routing, tunnels, and configuration](05-USB4深入-路由隧道与配置.md) · [07 USB4 at spec level: configuration space and tunnels](07-USB4规范级-配置空间与隧道.md) · [08 USB4 DROM](08-USB4-DROM设备ROM规范.md)
- Cache index: [../../80-参考资料/README.md](../80-参考资料/README.md)
