---
title: "Case: First Key Lost after Selective Suspend, and LPM Wake Problems"
layer: 枝干/调试测试与安全
section: 工具与分析仪
doc-path: 70-枝干-调试测试与安全/工具与分析仪/18-案例-选择性挂起与LPM唤醒.md
---
# Case: First Key Lost after Selective Suspend, and LPM Wake Problems

> 🌿 Knowledge-tree location: trunk → branch [Debug, Test, and Security] → sub-branch [Tools and Analyzers] → leaf [case 18]
> ⬆️ Parent: [00-工具与分析仪索引.md](00-工具与分析仪索引.md) · Concept: [Power Management, Suspend, and Wake](../../10-树干-USB核心/10-电源管理与挂起唤醒.md) · Timing: [Timing-Parameter Tables](../../90-附录/03-时序参数全表.md)

> 📌 **Data on this page**: the suspend / wake / LPM timeline in §5 is a 🧪 **example** (bus suspend and LPM timing can be measured only by a hardware analyzer; a virtual HCD does not simulate these states). §5.2 attaches a 📦 Total Phase official screenshot showing how to read the timing view.

## 1. Principle

**USB 2.0 suspend / wake (§7.1.7.6, §7.1.7.7, Tables 7-13/7-14)**

| Event | Specification requirement |
|---|---|
| Enter suspend | Bus idle > 3.0 ms starts entry into suspend; the device must drop to suspend current within 10 ms |
| Before remote wake | The device may start a wake only after bus idle has lasted **TWTRSM = 5 ms** |
| Device drives Resume (K) | **TDRSMUP = 1–15 ms** |
| Host / hub downstream Resume | **TDRSMDN ≥ 20 ms** |
| Recovery time | System software provides a **TRSMRCY = 10 ms** recovery period, during which it sends no transactions to that device |

**USB 2.0 LPM (L1)**: an extended-token transaction introduced by the LPM ECN, carrying BESL (originally called HIRD) and bRemoteWake. The device replies ACK/NYET/STALL. Entering and leaving L1 is on the order of microseconds, much faster than L2 (suspend). The device needs `bcdUSB ≥ 0x0201` and an LPM declaration in the USB 2.0 Extension inside BOS (see [13](13-案例-Windows代码43与描述符请求失败.md)). Linux has `USB_QUIRK_NO_LPM` (`usbcore.quirks=VID:PID:k`) for devices that cannot handle LPM, and `USB_QUIRK_RESET_RESUME` (`b`) for devices that cannot resume correctly.

**Linux runtime suspend control**: `/sys/bus/usb/devices/<dev>/power/control` (`on` / `auto`), `power/autosuspend_delay_ms`, `power/wakeup` (kernel document power-management.rst).

## 2. Architecture

```mermaid
sequenceDiagram
    participant H as Host
    participant D as Keyboard
    Note over H,D: Idle → host stops SOF → bus idle >3 ms → L2 suspend
    Note over D: User presses key A
    Note over D: Wait until bus idle has lasted 5 ms (TWTRSM)
    D->>H: Resume K (1–15 ms, TDRSMUP)
    H->>D: Downstream Resume K (≥20 ms, TDRSMDN) → EOP → SOF resumes
    Note over H: TRSMRCY 10 ms recovery period
    H->>D: IN (interrupt-endpoint polling resumes)
    D-->>H: Expected: the report for key A<br/>Actual (bug): NAK — A is lost
```

## 3. Where it applies

- After a keyboard or mouse sits idle, the first key or the first movement "does nothing" (it woke, but the event was lost).
- After LPM is enabled, occasional disconnects, or L1 exit fails on some hosts.
- The device draws too much during suspend (suspend-current measurement together with a power analyzer).

## 4. Limits

- A software capture sees only the PM events of "device suspended / resumed" and the URBs after resume. **It cannot see the duration of Resume K, or the LPM token and its reply.** You need a USB 2.0 hardware analyzer (Ellisys EX200 measures bus states such as Suspend/Resume; Beagle USB 480 has suspend/resume detection).
- Wireshark's usbll dissector can decode LPM fields (`usbll.lpm_besl`, `usbll.lpm_remote_wake`, and so on), but only if the pcap comes from a hardware sniffer (Cynthion/OpenVizsla and similar).

## 5. Hands-on case

### 5.1 Symptom

An HS gaming keyboard, when `power/control = auto` on Linux or selective suspend is in effect on Windows, does not produce a character for the first key after idle (the keyboard wakes; keys from the second onward are normal).

### 5.2 Tool and why

- **USB 2.0 analyzer**: precisely measure the timeline from suspend → wake → first IN, and the device's reply;
- Firmware GPIO markers: the scan detected a key, and the report was written into the endpoint buffer;
- On Linux, `power/control` can force the reproduction (no need to wait for Windows policy).

**Timing view** (📦 official screenshot):

![Total Phase Data Center official screenshot: the Timing view draws each transaction on a time axis, with timestamp and duration marked](../../site/public/img/tools/vendor-tp-general-timing.webp)

*Source: <https://www.totalphase.com/products/data-center/>, captured 2026-11.*

In this view, this case measures three stretches: 3 ms of bus idle → Suspend; the duration of Resume (K state); the gap from the end of Resume to the first IN transaction.

### 5.3 Capture setup

```bash
echo auto > /sys/bus/usb/devices/1-4/power/control
echo 2000 > /sys/bus/usb/devices/1-4/power/autosuspend_delay_ms
cat /sys/bus/usb/devices/1-4/power/wakeup        # should be enabled
```

Analyzer: do not filter bus events. Trigger = Resume (initiated by the device). Record digital inputs (GPIO) at the same time.

### 5.4 Annotated capture

> 🧪 **Example** (bus events + transactions, constructed for teaching; time is relative to the key press)

```text
Time        Event / Transaction                    Notes
-2.100 s    Suspend (bus idle > 3 ms)
 0.000 ms   DIN0 ↑ scan detected key A
 0.020 ms   DIN1 ↑ report written to the EP1 buffer               ← report is ready
 5.000 ms   Resume K (device)  2.0 ms             started after TWTRSM 5 ms; TDRSMUP 2.0 ms ✓
 7.000 ms   Resume K (host)   20.4 ms             TDRSMDN ≥ 20 ms ✓
27.400 ms   EOP → SOF restored
27.402 ms   DIN2 ↑ firmware "resume" callback                   ← the callback flushed the EP buffer
37.600 ms   IN EP1 → NAK                           first poll after TRSMRCY 10 ms
45.900 ms   IN EP1 → DATA 'B'                      second key
```

### 5.5 Root cause

The firmware's "bus resume" callback reused the "bus reset" handler and cleared every endpoint buffer — including the key report that triggered the wake.

### 5.6 Fix

- The resume callback only restores the clock / PHY and does not clear endpoints. Endpoint flush happens only on bus reset and on SET_CONFIGURATION / SET_INTERFACE;
- Keys that arrive during wake go into a queue first, and are reported in order after resume;
- If the product enables LPM: confirm the L1 exit path also does not drop data. If there is a host-side LPM compatibility problem, first turn LPM off with `usbcore.quirks=1209:0001:k` to localize it, then fix the firmware.

### 5.7 Verification

- Analyzer: the first DATA after wake is the key that triggered the wake (in this example it should be 'A'), and it appears after TRSMRCY;
- Automation: idle → single-key wake, 500 cycles, zero first-key losses;
- Retest on Windows at the same time (selective suspend on); measure suspend current against the product specification.

## Sources

- USB 2.0 specification §7.1.7.6 (Suspending), §7.1.7.7 (Resume), Tables 7-13/7-14 (TWTRSM, TDRSMUP, TDRSMDN, TRSMRCY)
- USB 2.0 Link Power Management ECN and the LPM Errata (BESL replaces HIRD)
- Linux kernel documentation: Power Management for USB <https://docs.kernel.org/driver-api/usb/power-management.html>; kernel-parameters (`usbcore.quirks` letters b/k) <https://docs.kernel.org/admin-guide/kernel-parameters.html>
- Wireshark usbll field reference <https://www.wireshark.org/docs/dfref/u/usbll.html>
- Ellisys USB Explorer 200 Technical Data; Total Phase Beagle USB 480 product page (see [02](02-商用USB协议分析仪详解.md))
