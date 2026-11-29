---
title: "USB-IF Compliance Certification"
layer: 枝干/调试测试与安全
doc-path: 70-枝干-调试测试与安全/03-USB-IF合规认证.md
---
# USB-IF Compliance Certification

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → leaf
> ⬆️ Back: [../10-树干-USB核心/07-描述符详解.md](../10-树干-USB核心/07-描述符详解.md)

Compliance certification answers two questions: **does your device really work according to the specification** (interoperability and safety), and **may you legally use the USB trademark / logo**. For a developer, what matters more is turning the tests behind certification into a self-check method.

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("USB-IF Compliance Certification"))
    USB-IF and the compliance program
    Test-item panorama
      Electrical tests
      Protocol tests
      Interoperability tests
      x / USB4 extras
    Logo licensing system
      Speed marks
      Two levels of USB-IF participation
    WHQL and Windows hardware compatibility
    Certification flow and cost outline
    A developer's practical self-check
    Common non-compliance checklist
```

## 1. USB-IF and the compliance program

**USB-IF (USB Implementers Forum)** is the body that writes the USB specifications and administers the trademarks (a non-profit made up of the USB founding vendors). Its **Compliance Program** covers three independent dimensions:

| Dimension | Object | Typical test vehicle |
|---|---|---|
| Device / host certification | USB drives, phones, host-controller chips… | Three gates: electrical + protocol + interoperability |
| Cable / connector certification | C-to-C cables, charge cables, eMarker chips | Electrical + mechanical + eMarker data (a VIF must be submitted to obtain a TID) |
| Power certification | PD chargers / powered devices | PD protocol + power quality (see [../30-枝干-接口与供电/](../30-枝干-接口与供电/)) |

## 2. Test-item panorama

### 2.1 Electrical tests

- **Signal-integrity eye diagram**: sample the eye in test mode (test_J/K, test_Packet) at the speed grade, and judge whether jitter, amplitude, and rise/fall time fall inside the template. HS requires a pass/fail judgment on the 480 Mbps eye. SS/SSP/USB4 have stricter channel insertion-loss and return-loss limits.
- **Rise/fall time**: a driver edge rate that is out of spec is an interoperability killer (radiation + reflection).
- **Inrush**: the limit on the charging surge into a 100 µF equivalent load at the instant of insertion, so the host port is not dragged down (matches symptom D in the troubleshooting handbook; see [02 Enumeration-Failure Troubleshooting Handbook](02-枚举失败排查手册.md)).
- **VBUS voltage drop / ripple, Drop/Droop**: the ability to hold voltage under full load and burst load.
- Type-C extras: **CC termination (Rp/Rd) detection**, VBUS path resistance, eMarker communication (SOP' packets), and so on.

### 2.2 Protocol tests (Chapter 9 Tests)

Protocol compliance tests named after Chapter 9 of the specification (the device framework). The official tool is **USB Command Verifier (USBCV)**:

- Descriptor legality: value domains of descriptor fields, length self-consistency, and `bcdUSB` matching the actual capability;
- Standard-request responses: status codes of the 11 standard requests, STALL semantics, and the rule that an illegal request must STALL rather than hang;
- **Suspend current**: unconfigured suspend ≤0.5 mA, configured suspend ≤2.5 mA;
- Resume / remote-wakeup behavior, and when the address takes effect;
- Endpoint response timing (NAK rate limit, status-stage timing).

> USBCV mainly covers the 2.0 family. Protocol and link-layer tests for 3.x/USB4 are run by authorized laboratories with dedicated equipment.

### 2.3 Interoperability tests (Interop / PlugFest)

- **PlugFest**: a vendor cross-test event that USB-IF holds regularly, plugging your device against hosts and hubs from dozens of vendors;
- Covers a typical combination matrix: different speeds, through a hub, suspend and wake, hot-plug fatigue, many devices at once;
- This is the filter, inside certification, for problems that "the lab cannot measure and the user can".

### 2.4 3.x / USB4 extras

- **Link-training tests**: LFPS handshake, the full LTSSM state-machine path, equalization (FFE/CTLE) negotiation;
- **Tunneling tests**: correct encapsulation and bandwidth arbitration of PCIe / DisplayPort tunnels by a USB4 router, and Thunderbolt 3 compatible behavior;
- Speed-negotiation matrix (fallback compatibility at each of 5/10/20/40/80 Gbps).

## 3. Logo licensing system

### 3.1 Speed marks

The certification mark may be used only after certification passes and a trademark agreement is signed. **The naming system in force since 2019 names capability, and retired the 3.0/3.1/3.2 consumer marketing names**:

| Certification mark | Corresponding specification rate | Old name (for comparison) |
|---|---|---|
| USB 5Gbps | 5 Gbps | USB 3.0 / 3.1 Gen1 / 3.2 Gen1 (SuperSpeed) |
| USB 10Gbps | 10 Gbps | USB 3.1 Gen2 / 3.2 Gen2 (SuperSpeed+) |
| USB 20Gbps | 20 Gbps | USB 3.2 Gen2x2 |
| USB 40Gbps | 40 Gbps | USB4 Gen 3x2 |
| USB 80Gbps | 80 Gbps (asymmetric) | USB4 v2 |

| Power mark | Meaning |
|---|---|
| USB Certified Power 60W | 20 V/3 A (standard power range, SPR) |
| USB Certified Power 100W | 20 V/5 A (SPR ceiling) |
| USB Certified Power 240W | 48 V/5 A (EPR range) |

A cable label must mark **bandwidth + power** at the same time (for example "USB 10Gbps · 240W"). Cables at 5 Gbps and above are required to have an eMarker.

Basic rules for using the logo (overview):

- Without passing certification / without signing the agreement, you **may not** use the USB trademark and certification marks on the product, packaging, or promotion (you may describe the interface with a specification name, such as "USB 2.0 interface", which is a technical description; the exact boundary follows the trademark agreement);
- Certification is listed **by product model**. After a board change or a descriptor change, it must be re-evaluated;
- Enforcement is strictest for cables and connectors (a high-incidence area for counterfeit marks).

### 3.2 Two levels of USB-IF participation

| Path | Obligation | What you can do |
|---|---|---|
| Adopters Agreement (free) | Promise to follow the specification, and not to assert a patent barrier based on the specification | Take compliance tests; after passing, be listed on the Integrator's List; logo use must follow the agreement |
| Full membership (annual fee) | Pay the annual fee and join working groups | Take part in writing specifications, get drafts early, vote; full rights in the compliance program |

A common path for a small team: certify the product first as an Adopter, and upgrade to membership when you need to influence the specification.

## 4. WHQL and Windows hardware compatibility

- **WHQL (Windows Hardware Quality Labs)**, now called the **Windows Hardware Compatibility Program**: Microsoft's compatibility certification, running HLK (Hardware Lab Kit) cases;
- It is **independent of** USB-IF certification: holding a USB-IF logo does not mean WHQL is passed, and the reverse is also true. But the USB cases in HLK are highly homologous with the USB-IF test methods (the protocol / interoperability thinking matches), so passing a USB-IF self-check first significantly reduces HLK rework;
- Practical relationship: if you need a "compatible with Windows" logo → go through WHQL; if you need a USB logo → go through USB-IF. The two are often planned in the same submission.

## 5. Certification flow and cost outline

> The following is an order-of-magnitude outline. The exact amounts follow the current notice on the USB-IF website.

1. **Become a member / adopter**: USB-IF annual membership (on the order of several thousand US dollars per year) or sign the Adopters Agreement (free tier, but logo use is limited);
2. **Prepare a VIF**: Vendor Information File, a standardized description of the device / cable, the basis of the certification application and product-database registration (cable products **must** submit a VIF to obtain a TID);
3. **Submit for test**: a USB-IF authorized laboratory (Authorized Independent Test Labs, several worldwide) runs electrical + protocol + interoperability. Fees are charged by test combination, on the order of several thousand to tens of thousands of US dollars;
4. **Take the report → get listed**: after the tests pass, the product is listed on the USB-IF Integrator's List, and the logo may be used on that basis.

## 6. A developer's practical self-check (without submitting for certification)

| Tool | What it can test | Platform |
|---|---|---|
| **USBCV (USB Command Verifier)** | The full Chapter 9 protocol suite: descriptor legality, standard requests, suspend current, enumeration state machine | Windows (needs a specific environment to run) |
| **USBHSET** | High-speed electrical-test aid: put the device into test_J/K/test_Packet and similar test modes, and take the eye with a scope | Windows |
| Built-in xHCI/EHCI test mode | Host-side test-mode generation (for line measurement) | Firmware / driver entry |
| Capture + script checks | Automatic checks of descriptor self-consistency (bLength chain, wTotalLength, value domains) | Any |

Self-check priority: protocol (USBCV) → suspend current (measured) → interoperability (plug into as many host / hub combinations as possible) → electrical (measure the eye when you have the means).

Descriptor self-consistency can be fully scripted (a low-cost line of defense besides USBCV):

```python
# desc_check.py — skeleton that self-checks descriptor structure (read the raw descriptor under /sys, or extract it from a capture)
def check_cfg(buf: bytes):
    total = int.from_bytes(buf[2:4], "little")      # wTotalLength
    assert total == len(buf), f"wTotalLength={total} != actual {len(buf)}"
    i, n_if = 9, buf[4]                              # skip the configuration descriptor
    seen_if = 0
    while i < len(buf):
        ln, typ = buf[i], buf[i+1]
        assert ln >= 2, f"illegal bLength={ln} @ {i}"  # bLength must be self-consistent
        if typ == 0x04:                              # interface descriptor
            n_ep = buf[i + 4]
            seen_if += 1
            eps = 0
            i += ln
            while i < len(buf) and buf[i+1] == 0x05: # count this interface's endpoints
                eps += 1; i += buf[i]
            assert eps == n_ep, f"interface {seen_if-1}: bNumEndpoints={n_ep} actual {eps}"
            continue
        i += ln
    assert seen_if == n_if, f"bNumInterfaces={n_if} actual {seen_if}"
    print("descriptor structure self-check passed")
```

Wire this check into CI: automatically check the descriptor binary on every firmware build, and catch most low-level mistakes before "it falls over on another computer".

## 7. Common non-compliance checklist (high frequency from practice)

| Problem | Consequence |
|---|---|
| **Forgot to multiply bMaxPower by 2**: filled in 500 meaning 500 mA | Actually requests 1000 mA, over spec; or the reverse, filled in 50 and only got 100 mA, so the peripheral cannot be driven |
| **Dangling string index**: iProduct=3 but only 1 string is provided | The host request fails / the display is wrong; USBCV fails it outright |
| **Suspend current over limit**: the LED is still on after suspend | >2.5 mA is a FAIL; energy-saving certification fails along with it |
| **bcdUSB does not match capability**: the device can only do FS but writes 0x0300 | The host tests it as if it were 3.x → behavior does not match; also, a missing BOS makes a 3.x host treat it as a legacy device |
| Descriptor lengths are not self-consistent (bLength/wTotalLength) | Some hosts are lenient, some are strict → "it works on this computer and not on that one" |
| A composite device has no IAD and the class code is not 0xEF/0x02/0x01 | Windows usbccgp fails to split it → code 10 |
| An illegal request returns a timeout instead of STALL | The state machine hangs, and the interoperability test fails |
| The address is used before SET_ADDRESS / the timing is wrong | Intermittent enumeration failure (see [02 Enumeration-Failure Troubleshooting Handbook](02-枚举失败排查手册.md)) |

## Related nodes

- [../10-树干-USB核心/07-描述符详解.md](../10-树干-USB核心/07-描述符详解.md): the object of Chapter 9 tests
- [../10-树干-USB核心/08-枚举流程与标准请求.md](../10-树干-USB核心/08-枚举流程与标准请求.md): compliance semantics of standard requests
- [02 Enumeration-Failure Troubleshooting Handbook](02-枚举失败排查手册.md): the troubleshooting view of compliance problems
- [../30-枝干-接口与供电/](../30-枝干-接口与供电/): certification detail on the PD/Type-C side
- [../10-树干-USB核心/01-概述与版本演进.md](../10-树干-USB核心/01-概述与版本演进.md): where the old and new naming systems come from
