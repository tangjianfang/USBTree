---
title: "Agent Hardware-in-the-Loop Testing and Safety Guardrails"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/05-Agent硬件在环测试与安全护栏.md
---
# Agent Hardware-in-the-Loop Testing and Safety Guardrails

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part A · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Prerequisite: [Hubs and connection management](../10-树干-USB核心/09-集线器与连接管理.md)

Letting an Agent plug and unplug devices, capture, run functional tests, and record results can turn "overnight regression" from a person watching into a machine running. But hardware is not software: **when software goes wrong you can `git revert`; when a device is flashed badly you can only take the board apart.** This article first covers how to build hardware-in-the-loop (HIL), then the guardrails.

## 1. Automating "plug and unplug": power off port by port

**[Fact]** The USB 2.0 specification allows a hub to declare three port-power switching modes: no switching, ganged switching (all ports together), and per-port switching, indicated by bit1:0 of the hub descriptor `wHubCharacteristics` (USB 2.0 §11.23.2.1, Table 11-13). The host sends `ClearPortFeature(PORT_POWER)` / `SetPortFeature(PORT_POWER)` to a per-port switching hub to power a given port off or on (§11.24.2).

**[Fact]** The open-source tool [uhubctl](https://github.com/mvp/uhubctl) controls a "smart hub" on exactly this mechanism (its definition is a hub that supports per-port power switching). The README also reminds you: hubs that truly and correctly support per-port switching are not many; you can use `sudo lsusb -v` to see the hub's power-switching type; uhubctl compiles on Windows but cannot switch power (a limit of libusb on Windows).

```bash
uhubctl                        # list hubs that support per-port switching, and the port status
uhubctl -l 1-1 -p 2 -a cycle   # power port 2 of hub 1-1 off, then back on
```

**[Experience]**

- Before you choose a hub, look at `wHubCharacteristics` with `lsusb -v`. Do not trust the words "independent switch" on a product page — some of them only cut the VBUS indicator LED.
- A USB 3.x hub appears in the system as two logical devices, a USB 2.0 hub plus a SuperSpeed hub. When you cut power you have to handle both sides, otherwise the device may re-enumerate at USB 2.0 speed.
- Cutting VBUS does not actually power down a self-powered device (one with its own power adapter). You need an external relay or a programmable power supply to control its power.

## 2. Device emulation and bus observation: Cynthion / Facedancer

**[Fact]** [Cynthion](https://cynthion.readthedocs.io/) is Great Scott Gadgets' open-source USB test instrument. Together with the open-source analysis software [Packetry](https://github.com/greatscottgadgets/packetry) it can capture the USB protocol, and it can also be a backend for [Facedancer](https://facedancer.readthedocs.io/) — Facedancer is a framework for writing USB device emulation in Python (a piece of Python code plays an arbitrary USB device on the bus).

**[Opinion]** This combination is very well suited to being handed to an Agent: the device model is Python, which AI edits comfortably; the capture is done by independent hardware, which can see bus events a software capture cannot. An example of use: have the Agent generate "deliberately non-compliant" device variants from a device-class specification (`wTotalLength` wrong, interface numbers skipping, a class request timing out), plug each one into the host under test, and record how the host driver reacts.

## 3. An overnight regression loop

```mermaid
flowchart TB
    START["Overnight task starts"] --> P["uhubctl powers the port off → on"]
    P --> E(["Within 30 s, is the target<br/>VID:PID seen in sysfs?"])
    E -->|"No"| CAP["capture_usb captures the next plug<br/>with dmesg attached"]
    E -->|"Yes"| F["Functional test<br/>(HID report rate / loopback / read-write)"]
    F --> R(["Pass?"])
    R -->|"No"| CAP
    R -->|"Yes"| N["Record the result, go to the next round"]
    CAP --> AI["AI generates a first analysis<br/>(hypothesis + evidence frame numbers)"]
    AI --> HUMAN["A person reviews it in the morning"]
    N --> P
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef decision fill:#ffffff,stroke:#334155,color:#0f172a,stroke-width:1.5px
    class START,P,CAP,F,N,AI,HUMAN state
    class E,R decision
```

**[Experience]** Let the Agent do only "observe + reversible operations + write a report," and leave every action that changes device state until the morning for a person to confirm. Then anything that goes wrong overnight is at most "a wrong report."

## 4. Guardrails: graded by reversibility

**[Experience]** Grade every hardware tool you give the Agent by the table below. The grade is written **in the tool implementation**, not only in the prompt or in an MCP annotation (the MCP specification explicitly requires clients to treat tool annotations as untrusted; see [article 03](03-AI辅助抓包分析与MCP工具.md)).

| Level | Examples | Run automatically? | Required guardrails |
|---|---|---|---|
| L0 read-only | List devices, read the descriptor cache, capture, read logs | Yes | Truncate output; path allowlist |
| L1 reversible | Power-cycle an allowlisted port, reset the device | Yes, rate-limited | Port allowlist; a cap on times per hour; an audit log |
| L2 changes state | A vendor control write, `SET_CONFIGURATION`, switching mode, changing PD policy | **No, human confirmation required** | Preview the bytes that will be sent; execute after confirmation |
| L3 irreversible / high risk | DFU/firmware flash, OTP/eFuse burn, writing a serial number/MAC, updating PD-controller firmware | **No, human confirmation + a double check required** | VID:PID allowlist, firmware-image hash comparison, confirm a recovery path exists, one device once |

**[Fact]** DFU 1.1 defines the flow that enters the manifestation phase after a download (`DFU_DNLOAD`). Whether the device can return to an upgradable state if it is interrupted during download or manifestation depends on the implementation (see [DFU firmware update](../20-枝干-设备类协议/其他设备类/01-DFU固件升级.md)). That is why L3 must confirm that "a recovery path exists" (for example a read-only bootloader, dual images, or SWD that can unbrick it).

### 4.1 The "plan–confirm–execute" pattern for a flashing tool

Do not give the Agent a `flash_firmware(path)` tool. Give it a tool that only generates a plan, and leave execution to a person:

```python
import hashlib, json, pathlib

ALLOWED = {("cafe", "4011"): "sha256-of-approved-image"}   # allowlist: VID:PID → hash of the allowed image

def plan_dfu_flash(vid: str, pid: str, image: str) -> str:
    """Only generate a flash plan; do not execute it. Return the command and the check result for a person to read."""
    p = pathlib.Path(image).resolve()
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    expect = ALLOWED.get((vid.lower(), pid.lower()))
    plan = {
        "device": f"{vid}:{pid}",
        "image": str(p),
        "sha256": digest,
        "allowed": expect == digest,
        "command_for_human": f"dfu-util -d {vid}:{pid} -D {p}",
        "checklist": ["confirm a recovery path (read-only bootloader / dual images / SWD)", "confirm the power supply is stable", "confirm only one target device is connected"],
    }
    return json.dumps(plan, ensure_ascii=False, indent=2)
```

**[Opinion]** The benefit is: the Agent can still finish 95% of the work (find the image, check the hash, assemble the command, list the checklist), while the last irreversible action stays in a person's hands. This is the same idea as this library's convention for git: reversible things are done automatically, and irreversible operations such as rewriting history or force-pushing require a person to confirm.

## 5. Other safety notes

- **Connect only one target device at a time**: when several devices of the same model are online, an Agent that selects by VID:PID will pick the wrong one. Locate it by port path (such as `1-1.2`) or serial number.
- **Isolate the test host**: fuzzing and "deliberately non-compliant device" tests will crash the host kernel. Put them on a VM or a dedicated test machine.
- **Power**: if a device the Agent powers on repeatedly has a large capacitor or a motor, frequent VBUS switching brings inrush current. Set a minimum interval according to the device's specification.

## Related nodes

- [AI-assisted capture analysis and MCP tools](03-AI辅助抓包分析与MCP工具.md) · [AI-assisted driver/firmware development and fuzzing](04-AI辅助驱动固件开发与模糊测试.md)
- [Linux Gadget and usbip in practice](../60-枝干-主机侧与实现/07-实战-LinuxGadget与usbip.md) · [Lessons and pitfalls](12-经验与坑.md)
