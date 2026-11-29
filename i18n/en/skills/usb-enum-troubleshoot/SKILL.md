---
name: usb-enum-troubleshoot
description: Diagnose USB device enumeration failure (device not recognized / unknown device / Windows codes 10, 28, and 43 / descriptor errors). Use it when the user reports "nothing happens when I plug it in", "Device Manager reports an error", or "dmesg shows a device descriptor read error". Walk the staged fault tree power → insertion detect → reset/Chirp → descriptor read → configuration, item by item, and give a verification command and the expected result at each step.
---

# Troubleshooting USB device enumeration failure

## Symptoms it applies to (trigger conditions)

- After a USB device is plugged in, the host **does not react at all** (no chime, no change in lsusb/dmesg);
- The device appears but reports an error: Windows "USB device not recognized" / code 10/28/43, Linux `device descriptor read/64, error -71/-110`;
- The device works sometimes and not others, or it works after changing the port / changing the cable;
- A high-speed device keeps running at full speed.

## Before troubleshooting

1. Be clear about the role: are you the device-firmware developer, or the host side / a user? The firmware side focuses on stage B, the host side on stage D;
2. Prepare tools: a multimeter (VBUS voltage), a swappable **known-good cable**, a capture environment (Linux usbmon / Windows USBPcap; the method is in [protocol analyzers and capture](../../70-枝干-调试测试与安全/01-协议分析仪与抓包.md));
3. Open the full background manual: [enumeration-failure troubleshooting manual](../../70-枝干-调试测试与安全/02-枚举失败排查手册.md).

## Troubleshooting flow (advance by stage; verify a stage before entering the next)

### Stage A: power and the physical layer (matches the symptom “no reaction at all”)

| Step | Action | Pass criterion |
|---|---|---|
| A1 | Measure VBUS at the device end with a multimeter | 4.75–5.25 V; below 4.4 V, check the cable / the port’s power capability |
| A2 | Swap in a known-good cable (rule out a charge-only cable) | The host shows an insertion event |
| A3 | Firmware side: confirm the D+/D− 1.5 kΩ pull-up is enabled (after firmware init) | The host detects the attach |

Failure → typical root causes: a charge-only cable, an undervoltage self-powered supply, a pull-up that was not enabled. Background: [physical layer and electrical characteristics](../../10-树干-USB核心/03-物理层与电气特性.md).

### Stage B: reset and speed negotiation

| Step | Action | Pass criterion |
|---|---|---|
| B1 | Observe the device speed (lsusb -t / Device Manager) | An HS device should show 480M; if it is always 12M, check the Chirp handshake |
| B2 | Firmware side: confirm the reset interrupt arrives and that address 0 can respond | The capture shows tokens the host sent to address 0 |

Background: [signaling and the bitstream](../../10-树干-USB核心/04-信号编码与比特流.md) (Chirp timing).

### Stage C: descriptor reads (matches “unrecognized device” / code 43)

| Step | Action | Pass criterion |
|---|---|---|
| C1 | Filter the capture for `usb.transfer_type == 0x02` (interrupt) and SETUP packets, and find GET_DESCRIPTOR(Device) | The device returns 18 bytes (or truncated to wLength) |
| C2 | Check that the device descriptor’s `bMaxPacketSize0` matches the firmware endpoint 0 buffer | They match |
| C3 | Check that `wTotalLength` = the real total length of configuration + interface + endpoint + class descriptors | In the capture, the full length the host reads in one go matches what the device sends |
| C4 | Check bLength/bNumEndpoints/bInterfaceClass item by item | No field contradicts another |

Failure → typical root causes: clock error (the internal RC oscillator), the wrong moment for SET_ADDRESS to take effect, descriptor lengths that contradict themselves. Background: [enumeration flow and standard requests](../../10-树干-USB核心/08-枚举流程与标准请求.md), [descriptors in detail](../../10-树干-USB核心/07-描述符详解.md).

### Stage D: host-side judgment (translating Linux/Windows error codes)

| Symptom | Meaning | Action |
|---|---|---|
| Linux `error -110` | Timeout: the device did not answer | Go back to stage B/C |
| Windows code 28 | No driver: enumeration actually succeeded | Install a driver / check the interface class code ([device-class index](../../20-枝干-设备类协议/00-设备类索引.md)) |
| Windows code 43 | The device reported a fault / a descriptor was rejected | Go back to stage C; check class-specific descriptors |
| Linux `error -71` | A protocol error (toggle/STALL confusion) | See [error handling](../../10-树干-USB核心/11-错误处理与可靠性.md) |

### Stage E: functional failure after configuration

SET_CONFIGURATION succeeded but there is no function → check the interface class-code triple and class-driver binding, whether the IAD is complete (a composite device), and whether class requests are answered correctly (for example CDC GET_LINE_CODING must be readable back).

## Close with a verification

After the fix: plug in → `dmesg | tail` (Linux) or Device Manager (Windows) confirms there is no error code → run one full capture and confirm the enumeration sequence is clean (no retry/STALL storm).

## Fallback and escalation

- If the firmware side cannot locate it → capture the electrical layer with a hardware analyzer ([tool tiers](../../70-枝干-调试测试与安全/01-协议分析仪与抓包.md));
- If a specification detail is in doubt → look up the cached official specification text with the [usb-spec-lookup](../usb-spec-lookup/SKILL.md) skill.
