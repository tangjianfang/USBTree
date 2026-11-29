# Architecture document: ARM / embedded USB (SoC controllers, device tree, dual role, and MCU stacks)

> Type: arch ｜ Mode: Reverse ｜ Code baseline: `torvalds/linux master (Kconfig and DT bindings); TinyUSB README` ｜ Last checked: 2026-11-28 ｜ Scope: `drivers/usb/{dwc2,dwc3,chipidea,musb,cdns3,typec,roles}, Documentation/devicetree/bindings/usb, hathach/tinyusb` ｜ lang: en

## Overview

ARM has no independent OS stack at the USB layer: when Linux/Android runs on an ARM SoC, the differences concentrate in **5 families of controller IP** (DWC2, DWC3, ChipIdea, MUSB, Cadence), the device-tree description (`dr_mode` defaults to `otg` when unspecified), dual-role switching, and Type-C management; on an MCU it is a bare-metal/RTOS stack such as TinyUSB.

**TL;DR**

- The controller IP decides the driver: dwc2/dwc3/ci_hdrc/musb-hdrc/cdns3; host-side USB3-class traffic goes through xhci-plat.
- The role chain: connector → TCPM or UCSI → Role Switch → dual-role controller.
- The same IP has a driver in both Linux and TinyUSB, the register model is the same, and that is the entry point for moving from firmware to kernel-driver research.
- The Synopsys, Cadence, and Mentor databooks require an NDA, so this document does not cite them. Register details follow the Linux driver and the bindings.
- How virtual USB and gadgets are done is in [07-linux-usb-stack.md](07-linux-usb-stack.md) and [06-linux-virtual-usb.md](06-linux-virtual-usb.md).

Blue = user-space application, red = kernel/system-level driver, green = user-space driver or daemon, orange = system framework, gray = hardware and external.

## Key Facts (verified)

| # | Fact | Value / notes | Source |
|---|---|---|---|
| 1 | DWC2 | Synopsys DesignWare **HS OTG USB 2.0** controller (Hi-Speed dual role), Linux driver `dwc2.ko`, Kconfig selects `USB_ROLE_SWITCH` | [A1][A6] |
| 2 | DWC3 | DesignWare **USB3 DRD** controller (SuperSpeed dual role); host mode reuses `xhci-plat` (`select USB_XHCI_PLATFORM`)| [A2][A7] |
| 3 | DWC3 DT structure | Usually a child node under a vendor glue node, and it can also be a standalone node (`compatible = "snps,dwc3"`)| [A7] |
| 4 | ChipIdea | Highspeed dual-role controller, supporting ID/OTG FSM/sysfs role switching, host only, and peripheral only | [A3] |
| 4.2 | ChipIdea | Module `ci_hdrc.ko` | [A3] |
| 4.3 | ChipIdea | The host side depends on EHCI | [A3] |
| 5 | MUSB | Mentor Graphics Inventra (M)HDRC high-speed dual-role controller | [A4] |
| 5.2 | MUSB | Used by TI DaVinci/OMAP3, Allwinner A10/A13/A20, and others | [A4] |
| 5.3 | MUSB | Module `musb-hdrc` | [A4] |
| 6 | Cadence | USBSS (USB 3.0) and USBSSP (SuperSpeed Plus gen2x1) DRD controllers, sharing the DRD/OTG register interface, identified by the driver at runtime; the host side goes through xHCI platform | [A5][A8] |
| 7 | `dr_mode` | Values `host` / `peripheral` / `otg`; **defaults to `otg` when unspecified** | [A9] |
| 8 | `usb-role-switch` | A boolean property meaning the controller can assign a data role for the connector; `role-switch-default-mode` takes host/peripheral, default `peripheral` (when the role is NONE)| [A9] |
| 9 | `otg-rev` | The OTG revision (for example `<0x0200>`), related to the HNP/SRP/ADP features | [A9] |
| 10 | `maximum-speed` | low-speed … super-speed-plus-gen2x2; when unspecified, the hardware’s maximum capability is used | [A10] |
| 11 | Connector node | `compatible` is `usb-a-connector` / `usb-b-connector` / `usb-c-connector`; Type-C properties `power-role` (source/sink/dual), `try-power-role`, `data-role` (host/device/dual), `source-pdos`, `sink-pdos`, `op-sink-microwatt`, and others | [A11] |
| 12 | TCPM | `CONFIG_TYPEC_TCPM`: USB Type-C Port Controller Manager (software state machine), selects `USB_ROLE_SWITCH` and `POWER_SUPPLY` | [A12] |
| 13 | USB Role Switch abstraction | The device that selects a port as host or device; in most cases the dual-role controller itself is the switch, and it may also be a mux that switches the data lines between separate host and device controllers | [A13] |
| 14 | TinyUSB design | No dynamic memory allocation | [A14] |
| 14.2 | TinyUSB design | Every interrupt event is queued to a non-ISR task (thread-safe) | [A14] |
| 14.3 | TinyUSB design | Supports 50+ MCU families | [A14] |
| 14.4 | TinyUSB design | Can be bare metal or FreeRTOS/RT-Thread/Mynewt | [A14] |

## The role chain inside an SoC: connector to controller

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#6b7280","primaryTextColor":"#111827","lineColor":"#4b5563","tertiaryColor":"#ffffff","edgeLabelBackground":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"flowchart":{"nodeSpacing":40,"wrappingWidth":360}}}%%
flowchart TB
    %% level: L1
    CONN["<b>usb-c-connector</b><br/><span style='color:#6b7280;font-size:12px'>CC / VBUS</span>"]
    MUX["<b>Type-C mux / retimer</b>"]
    TCPM["<b>TCPM or UCSI</b><br/><span style='color:#6b7280;font-size:12px'>typec class</span>"]
    RS["<b>USB Role Switch</b>"]
    DRD["<b>Dual-role controller</b><br/><span style='color:#6b7280;font-size:12px'>DWC3 / DWC2 / ChipIdea<br/>Cadence / MUSB</span>"]
    PHY["<b>USB2 / USB3 PHY</b>"]
    XH["<b>xhci-plat / ehci / musb host</b>"]
    UDC["<b>UDC → gadget / composite</b>"]
    CONN -->|"<b>①</b> CC detect"| TCPM
    TCPM -->|"<b>②</b> role notification"| RS
    RS -->|"<b>③</b> switch data role"| DRD
    DRD -->|"<b>④</b> host"| XH
    DRD -->|"<b>⑤</b> device"| UDC
    PHY --> DRD
    CONN -.->|"SBU / SS lines"| MUX
    classDef driver fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef outside fill:#f3f4f6,stroke:#6b7280,color:#374151
    class TCPM,RS,DRD,XH,UDC driver
    class CONN,MUX,PHY outside
    %% fix-style: generated below, do not edit
    classDef faded opacity:0.6,stroke-dasharray:4 3
    class MUX faded
    linkStyle 6 stroke:#9ca3af,stroke-opacity:0.7,color:#6b7280
```

① through ③ are the Type-C role-negotiation chain, and ④ and ⑤ are the two paths the controller chooses by role; the dashed line is data-line reuse and does not follow the role chain.

- Controller: IP core (DWC2/DWC3/ChipIdea/MUSB/Cadence) + vendor glue (clocks, reset, power, wrapper registers) [A7][A3].
- PHY: referenced in the DT through `phys`/`phy-names` (example: DWC3’s `usb2-phy`/`usb3-phy`) [A15].
- Role management: ID pin/extcon, OTG FSM, Type-C (TCPM/UCSI) → Role Switch → controller [A3][A12][A13].

## Controller IP comparison

| IP | Highest rate | Host-side implementation | Device side | Linux directory | Common uses | Source |
|---|---|---|---|---|---|---|
| DWC2 (HSOTG) | USB 2.0 HS | DWC2’s own host driver | dwc2 gadget | `drivers/usb/dwc2` | Raspberry Pi BCM2835, Rockchip, Ingenic, and others | [A1][A6] |
| DWC3 | USB 3.x (SS/SSP, depending on the SoC) | xhci-plat | dwc3 gadget | `drivers/usb/dwc3` | Mainstream phone/tablet/dev-board SoCs | [A2][A7] |
| ChipIdea | USB 2.0 HS | EHCI | ci_hdrc UDC | `drivers/usb/chipidea` | NXP i.MX and others (**to be verified**: the concrete SoC list follows the binding’s compatible) | [A3][A16] |
| MUSB | USB 2.0 HS | musb host | musb gadget | `drivers/usb/musb` | TI, Allwinner | [A4] |
| Cadence USBSS/USBSSP | USB 3.0 / 3.1 Gen2x1 | xhci-plat | cdns3 gadget | `drivers/usb/cdns3` | TI J7, NXP i.MX8, and others (**to be verified**) | [A5][A8] |

## Key device-tree (DT) fragments

DWC3 dual role + a Type-C connector (every field name comes from the official binding; node addresses and glue properties differ by SoC) [A7][A9][A11]:
```dts
usb@a600000 {
    compatible = "snps,dwc3";
    dr_mode = "otg";            /* host | peripheral | otg (default) */
    usb-role-switch;
    role-switch-default-mode = "peripheral";
    maximum-speed = "super-speed";
    phys = <&usb2_phy>, <&usb3_phy>;
    phy-names = "usb2-phy", "usb3-phy";
    port { dwc3_hs_ep: endpoint { remote-endpoint = <&conn_hs_ep>; }; };
};

connector {
    compatible = "usb-c-connector";
    power-role = "dual";        /* source | sink | dual(DRP) */
    try-power-role = "sink";
    data-role = "dual";         /* host | device | dual(DRD) */
    source-pdos = <PDO_FIXED(5000, 2000, PDO_FIXED_USB_COMM)>;
    sink-pdos = <PDO_FIXED(5000, 3000, PDO_FIXED_USB_COMM)>;
    op-sink-microwatt = <10000000>;
};
```
- `usb-role-switch` is used together with the OF graph (`port`/`endpoint`) to connect the controller to the connector / Type-C controller [A15][A9].
- Some DWC3 quirk properties (such as `snps,dis_u3_susphy_quirk`) work around problems of a particular SoC. The full property table is in `snps,dwc3-common.yaml` [A15].

## OTG, DRD, and role switching

- **OTG** (the On-The-Go specification): HNP/SRP/ADP, declared by `otg-rev` [A9]. Modern phones mostly use Type-C DRP/DRD rather than OTG HNP (**to be verified**: industry practice, with no single official source).
- **DRD**: the controller has both host and device functions; the switch source can be the ID pin (Micro-AB), extcon, sysfs (ChipIdea supports it), or Role Switch [A3][A13].
- **Type-C**: CC detect → TCPM (a software PD state machine, suited to embedded systems with no independent PD firmware) or UCSI (the PD firmware is in the EC/controller, and the OS only reads status and issues commands) → notify Role Switch and power_supply [A12][A17].
- The user-visible interface: the typec class presents port/partner/cable/Alt Mode in sysfs, and the data role and power role can be read and written [A17].

## MCU protocol stacks (context)

| Stack | Maintainer | Traits (official description) | Source |
|---|---|---|---|
| TinyUSB | Open-source project (hathach/tinyusb) | Device stack: UAC1/2, BT HCI, CDC, DFU, HID (generic/keyboard/mouse/gamepad), Printer, MSC multi-LUN, MIDI, MTP/PTP, RNDIS/ECM/NCM, USBTMC, UVC (WIP), Vendor+WebUSB (can pair with an MS OS 2.0 descriptor to load WinUSB without an INF) | [A14] |
| TinyUSB | Open-source project (hathach/tinyusb) | Host stack: CDC-ACM, common USB-serial chips, HID, MSC, MIDI, multi-level hub | [A14] |
| TinyUSB | Open-source project (hathach/tinyusb) | The PD3.0 stack is still early and STM32G4 only | [A14] |
| STM32Cube USB Device | STMicroelectronics | The USB Device library of the STM32Cube MCU middleware, covering the whole STM32 series | [A18] |
| Eclipse ThreadX USBX | Eclipse Foundation | A high-performance USB host/device/OTG embedded stack, integrated with the ThreadX RTOS | [A19] |
| Zephyr USB, Nordic nRF Connect SDK, ESP-IDF (ESP32-S2/S3 and others use TinyUSB) | Each vendor/foundation | The full text of the official pages could not be fetched this round, **to be verified** | — |

TinyUSB’s driver layer maps directly onto the controller IP of an SoC/MCU: `dwc2`, `musb`, `ci_hs` (ChipIdea HS), `fsdev` (STM32 FS device), `rp2040`, `nrf5x`, and others all appear in its support table [A14]. That means **the same IP (such as DWC2) is driven by dwc2.ko on Linux and by the TinyUSB dwc2 port on an MCU**, the register model is the same, and it is a good entry point for moving from firmware to Linux driver research.

## Virtual USB / device mode on ARM

- An ARM board with a UDC (DWC2/DWC3/ChipIdea/MUSB/Cadence) can run a Linux gadget directly (ConfigFS/FunctionFS/Raw Gadget) and turn the board into an arbitrary USB device (HID, NCM, UVC…) — the method is in the “device side” section of [07-linux-usb-stack.md](07-linux-usb-stack.md).
- An environment with no UDC uses dummy_hcd for the loopback (see the “dummy_hcd” subsection of [07-linux-usb-stack.md](07-linux-usb-stack.md)).

## BLE / HID-over-GATT

- ARM Linux is the same as x86 Linux: BlueZ user-space HoG + uhid (see the “HID subsystem” section of [07-linux-usb-stack.md](07-linux-usb-stack.md)) [A20].
- On the MCU side (as an HID peripheral) the HOGP Device role is usually implemented by the SoC vendor’s BLE stack; vendor documents were not checked this round, **to be verified**.

## References

### Source group 1

- [A1] drivers/usb/dwc2/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/dwc2/Kconfig
- [A2] drivers/usb/dwc3/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/dwc3/Kconfig
- [A3] drivers/usb/chipidea/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/chipidea/Kconfig
- [A4] drivers/usb/musb/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/musb/Kconfig
- [A5] drivers/usb/cdns3/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/cdns3/Kconfig
- [A6] DT binding dwc2.yaml (title: DesignWare HS OTG USB 2.0 controller) https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/usb/dwc2.yaml
- [A7] DT binding snps,dwc3.yaml https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/usb/snps,dwc3.yaml ; driver document https://docs.kernel.org/driver-api/usb/dwc3.html
- [A8] DT binding cdns,usb3.yaml https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/usb/cdns,usb3.yaml

### Source group 2

- [A9] DT binding usb-drd.yaml https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/usb/usb-drd.yaml
- [A10] DT binding usb.yaml https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/usb/usb.yaml
- [A11] DT binding connector/usb-connector.yaml https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/connector/usb-connector.yaml
- [A12] drivers/usb/typec/tcpm/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/typec/tcpm/Kconfig
- [A13] drivers/usb/roles/Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/roles/Kconfig
- [A14] TinyUSB README https://github.com/hathach/tinyusb/blob/master/README.rst ; documentation https://docs.tinyusb.org/
- [A15] DT binding snps,dwc3-common.yaml https://github.com/torvalds/linux/blob/master/Documentation/devicetree/bindings/usb/snps,dwc3-common.yaml
- [A16] DT binding chipidea,usb2-common.yaml / ci-hdrc-usb2.yaml https://github.com/torvalds/linux/tree/master/Documentation/devicetree/bindings/usb

### Source group 3

- [A17] USB Type-C connector class https://docs.kernel.org/driver-api/usb/typec.html ; UCSI Kconfig https://github.com/torvalds/linux/blob/master/drivers/usb/typec/ucsi/Kconfig
- [A18] STMicroelectronics stm32-mw-usb-device https://github.com/STMicroelectronics/stm32_mw_usb_device
- [A19] Eclipse ThreadX USBX https://github.com/eclipse-threadx/usbx
- [A20] BlueZ profiles/input/hog.c https://github.com/bluez/bluez/blob/master/profiles/input/hog.c

## Items to be confirmed

- [ ] …B 2.0 HS | EHCI | ci_hdrc UDC | `drivers/usb/chipidea` | NXP i.MX and others (**to be verified**: the concrete SoC list follows the binding’s compatible) | [A3][A16]…
- [ ] … xhci-plat | cdns3 gadget | `drivers/usb/cdns3` | TI J7, NXP i.MX8, and others (**to be verified**) | [A5][A8]…
- [ ] …: HNP/SRP/ADP, declared by `otg-rev` [A9]. Modern phones mostly use Type-C DRP/DRD rather than OTG HNP (**to be verified**: industry practice, with no single official source).…
- [ ] …nnect SDK, ESP-IDF (ESP32-S2/S3 and others use TinyUSB) | each vendor/foundation | the full text of the official pages could not be fetched this round, **to be verified** | —…
- [ ] …On the MCU side (as an HID peripheral) the HOGP Device role is usually implemented by the SoC vendor’s BLE stack; vendor documents were not checked this round, **to be verified**.…
