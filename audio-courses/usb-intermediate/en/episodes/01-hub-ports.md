---
id: 01-hub-ports
module: core-hub-power
title: Episode 1. Hub ports and hot-plug
cover: Hubs
sources:
  - 10-树干-USB核心/09-集线器与连接管理.md
---
# Episode 1. Hub ports and hot-plug

## Script

### Opening

- This voice is Azure Ava, a synthesized voice, not a human host.
- Every number follows the spec-check table in the show notes.
- This album is USB Intermediate, four episodes.
- The beginner course stopped at enumeration. This album picks up with hubs.
- This episode covers only ports and hot-plug. Split transactions come next time.

### You will learn

- A hub is itself a device, with interface class 0x09.
- A downstream port sees a device's pull-up through 15 kilohm pull-downs.
- In the change bitmap, bit 0 is the hub. Ports start at bit 1.
- Clear a change with ClearPortFeature, not by writing 0 into the status word.
- With ganged power, overcurrent on one port powers off the whole gang.

### Chapter: What is actually inside a hub

```diagram
caption: 集线器向上一个口，向下多个口，自己也要被枚举
caption_en: One upstream port, many downstream ports, and the hub itself is enumerated.
mermaid: |
  flowchart TB
  Up["Upstream port"]:::hw
  Rep["Repeater"]:::hw
  Ctl["Hub controller"]:::device
  Dn["Downstream ports"]:::state
  Up --> Rep --> Dn
  Ctl --> Dn
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
```

- A hub turns one upstream port into several downstream ports.
- The repeater handles electrical forwarding and connect detection.
- The controller is the device that the protocol actually talks to.
- It is enumerated from address 0, and it has endpoint 0 too.
- USB 2.0, section 11.23.1: the interface class code is 09H.
  朗读：USB 2.0, section 11.23.1: the interface class code is hex 0 9.
- A high-speed hub also has a transaction translator. How slow devices cross it is next episode.
- Function drivers cannot see the hubs in between.
- Whoever debugs must see them. The Windows hub driver revolves around port status.

### Chapter: After plug-in, how does the host find out

- A device uses a pull-up resistor to tell the downstream port: I am here.
- The downstream port has one pull-down on D+ and one on D−.
- USB 2.0 specifies 15 kilohms, plus or minus five percent, to ground.
- When the voltage changes, the connect bit in port status is set.
- At the same time, the change bit C_PORT_CONNECTION is set.
  朗读：At the same time, the change bit C PORT CONNECTION is set.
- A hub also has an interrupt endpoint just for the status-change bitmap.
- Section 11.12.4: bit 0 is a change on the hub itself.
- Bit 1 is port 1, bit 2 is port 2, and so on.
- A six-port hub still reports whole bytes. Unused bits are 0.
- When the host polls and sees a bit set, it sends GET_STATUS to that port.
- Hot-plug is not the device interrupting the host on the bus.
- It is this polling chain. If nobody asks, the change just sits in the hub.

### Chapter: The status bits the host actually reads

- GET_STATUS on a port returns status and change.
- Bit 0 is connect. Bit 1 is enable. Only host software can enable a port.
- A disconnect or fault clears enable.
- Bit 2 is suspend. Bit 3 is overcurrent. Bit 4 is reset in progress.
- Bits 5 to 7 are reserved and read as 0.
- Bit 8 is the logical port power state. It does not prove 5 volts are on the pin.
- Bit 9 means a low-speed device is attached.
- Bit 10 means a high-speed device is attached. Bits 9 and 10 both 0 means full-speed.
- Bit 11 is test mode. Bit 12 means the indicator is under software control.
- Change bits are a separate set: connect, enable, suspend, overcurrent, and reset.
- Feature selectors are not numbered the same as the status bits.
- The connect status feature is 0. The connect change feature is 16.
- Enable is 1, suspend 2, overcurrent 3, reset 4.
- Power is 8. Low speed is 9.
- Enable change is 17, suspend change 18, overcurrent change 19, reset change 20.
- Test mode is 21. Indicator is 22.
- Those numbers are in Table 11-17. In a capture, they are what wValue holds.

### Chapter: How to clear a change bit, and how to reset

- After seeing C_PORT_CONNECTION,
  朗读：After seeing C PORT CONNECTION,
- the host sends ClearPortFeature.
- wValue is 16. The low byte of wIndex is the port number, starting from 1.
- Section 11.24.2.7.2.1: this request is what clears that bit to 0.
- Writing 0 into the data returned by GET_STATUS clears nothing.
- If it is not cleared, the next interrupt reports the same port again.
- Then the host sends SetPortFeature with feature 4, which is PORT_RESET.
- The hub drives reset on that port. When reset finishes, C_PORT_RESET is set.
  朗读：The hub drives reset on that port. When reset finishes, C PORT RESET is set.
- The host clears that change too, and only then is the port enabled and ready to enumerate.
- If reset fails, the host tries a few more times, then gives up.
- A device that seems frozen is sometimes stuck between reset and enable.
- A downstream reset lasts at least 10 milliseconds. A root port reset lasts at least 50.
- The timing episode connects this to chirp. For now: reset is a port request, not a replug.

### Chapter: Power and overcurrent

- Section 11.11: a bus-powered hub must have power switches.
- A self-powered hub may have them, but it is not required.
- Ports can be switched all together, one by one, or in several gangs.
- With per-port switching, PORT_POWER in SetPortFeature only powers the named port.
- With ganged switching, that request on any port in a gang powers the whole gang.
- To power a gang off, every port in it must be powered off or not configured.
- On overcurrent, every port in the gang powers off, and each sets its overcurrent change bit.
- So one shorted port makes its neighbors vanish too. That is not a flaky driver.
- A hub with no switches must report bPwrOn2PwrGood as 0.
  朗读：A hub with no switches must report b Power On 2 Power Good as 0.
- It still has to support the powered-off state, and its PortPwrCtrlMask bits must still be set.
  朗读：It still has to support the powered-off state, and its Port Power Control Mask bits must still be set.
- When reading bit 8, remember it is the logical power state.
- Whether a meter shows 5 volts depends on whether the hub really has a switch.

### Chapter: How deep the tree can go

- The physical topology is a tiered star. Section 4.1.1 sets the limits.
- At most seven tiers, counting the root hub.
- Within those seven, at most five non-root hubs in a chain.
- A compound device takes two tiers. A hub on tier seven cannot be enabled.
- Tier seven can only hold a function.
- The limit comes from cable and hub delay. Figure 7-41 draws the worst case as six cables.
- Addresses are 7 bits. 0 is kept for devices that have no address yet.
- So there are at most 127 addressable devices, counting the hubs along the way.
- Past a limit, the extra device often just fails to enumerate. The spec defines no error text.
- Count tiers first, then addresses, and only then look at descriptors.

### Recap

- Class code 09H. Downstream ports use 15 kilohm pull-downs.
  朗读：Class code hex 0 9. Downstream ports use 15 kilohm pull-downs.
- In the change bitmap, bit 0 is the hub, and ports start at bit 1.
- The connect change feature is 16, cleared with ClearPortFeature.
- The reset feature is 4. A ganged overcurrent powers off the whole gang.
- Seven tiers, five non-root hubs, 127 addresses: count all three limits together.

### Next

- Next episode is the transaction translator.
- A full-speed device under a high-speed hub cannot tie up the whole high-speed bus.
- The host's answer is the split transaction. Single-TT and multi-TT are different protocol codes.

## Spec check

| Claim | Source | Note | Status |
|---|---|---|---|
| Hub interface class code 09H | USB 2.0 section 11.23.1 | The controller itself is a device | 已核对 |
| Downstream RPD is 15 kΩ ±5% | USB 2.0 section 7.1.5.1 | On both D+ and D−, to ground | 已核对 |
| Status-change bitmap bit 0 is the hub, bit N is port N | USB 2.0 section 11.12.4 | Byte-aligned, unused ports are 0 | 已核对 |
| wPortStatus: connect 0, enable 1, suspend 2, overcurrent 3, reset 4, power 8, low-speed 9, high-speed 10 | USB 2.0 section 11.24.2.7.1 | Bits 9 and 10 both 0 means full-speed. Bit 8 is logical power | 已核对 |
| Feature selectors: PORT_RESET 4, PORT_POWER 8, C_PORT_CONNECTION 16, PORT_TEST 21 | USB 2.0 Table 11-17 | Change bits are cleared with ClearPortFeature, section 11.24.2.7.2.1 | 已核对 |
| Bus-powered hubs must have power switches; ganged overcurrent powers off the gang | USB 2.0 sections 11.11 and 11.11.1 | Optional for self-powered hubs. No switches means bPwrOn2PwrGood is 0 | 已核对 |
| At most 7 tiers including root; at most 5 non-root hubs | USB 2.0 section 4.1.1 | Compound devices take two tiers. No hub can be enabled on tier 7 | 已核对 |
| 7-bit address field, 128 codes, at most 127 devices | USB 2.0 section 8.3.2.1; feature list | 0 is the default address | 已核对 |
| Writing 0 into the GET_STATUS buffer clears a change bit | The spec requires ClearPortFeature | Not spoken | 待核实 |

## Show notes

- [Hubs and connection management](../../../../10-树干-USB核心/09-集线器与连接管理.md)

A USB 3.x hub is a SuperSpeed half and a USB 2.0 half back to back. It does not use split transactions to forward SuperSpeed packets. That part is in the SuperSpeed album.
