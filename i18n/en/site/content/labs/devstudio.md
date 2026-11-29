---
title: USB DevStudio · Windows Workstation
description: "The Windows native host application in usb-labs (Win32 + C++20): six workbenches — project, a three-way descriptor compiler, a C++ virtual-device debugger, a protocol-trace DSL, a test bench, and a production-line bench — plus an engineer console with HID/serial/WinUSB/MSC channels; a macOS edition, USBTestStudio, is attached."
level: 3
---

:::caution[Verification status]
Directory [apps/win/USBTestStudio](labtree:apps/win/USBTestStudio) · usb-labs @ `c990292`. Repository CI compiles with MSVC and runs the offline self-test targets (zero warnings), but README section 8 states explicitly: **the device-access layer has not been brought up on real hardware**, and the first real-hardware bring-up is expected to need small corrections against the “uncertain API list”. The macOS edition is **not compiled and verified**.
:::

## What it demonstrates

Turn USBTree’s knowledge into a tool an engineer uses every day: one exe can show the device tree, edit and check descriptors, single-step enumeration on a virtual device, filter a protocol trace, run a production-test plan, and go onto the production line. The production-test plan and the report have **exactly the same fields** as [usbtest](page:labs/usbtest), so they can go straight into an MES.

Startup modes: DevStudio workstation by default · `--console` the engineer communication console · `--legacy` the old production-test UI · `--smoke` a smoke test. Exit codes `0` PASS, `1` FAIL, `2` aborted, `3` plan load failed, for an MES to read after starting with `--auto`.

## The six workbenches

| Workbench | Engine | Key source | Matching concept |
|---|---|---|---|
| W1 Project | Project model `.ustsproj`, device catalog, diagnostics | [project_tree.h](labsrc:apps/win/USBTestStudio/src/shell/project_tree.h) · [device_catalog.h](labsrc:apps/win/USBTestStudio/src/discovery/device_catalog.h) | [Windows USB driver development](page:60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md) |
| W2 Descriptors | **Three-way compiler**: binary ⇄ model ⇄ C source, plus a linter of 25 rules | [desc_parse.h](labsrc:apps/win/USBTestStudio/src/shell/desc_parse.h) · [desc_build.h](labsrc:apps/win/USBTestStudio/src/shell/desc_build.h) · [desc_gen_c.h](labsrc:apps/win/USBTestStudio/src/shell/desc_gen_c.h) · [desc_lint.h](labsrc:apps/win/USBTestStudio/src/shell/desc_lint.h) | [Descriptors in detail](page:10-树干-USB核心/07-描述符详解.md) |
| W3 Virtual debugger | A C++ native virtual-device kernel: the USB state machine + a subset of EP0 standard requests + an HID interrupt report stream + breakpoints + error injection; `.ustssim` scenario scripts | [vd_core.h](labsrc:apps/win/USBTestStudio/src/shell/vd_core.h#L17-L80) · [vd_script.h](labsrc:apps/win/USBTestStudio/src/shell/vd_script.h) | [Enumeration flow](page:10-树干-USB核心/08-枚举流程与标准请求.md) · [error handling and reliability](page:10-树干-USB核心/11-错误处理与可靠性.md) |
| W4 Protocol trace | A filter DSL (`&&` `||` `!` comparisons) + statistics | [trace_dsl.h](labsrc:apps/win/USBTestStudio/src/shell/trace_dsl.h) | — |
| W5 Test bench | Dual-backend regression + a `.ustsflow` linear Pipeline | [pipeline.h](labsrc:apps/win/USBTestStudio/src/shell/pipeline.h) · [te_runner.h](labsrc:apps/win/USBTestStudio/src/shell/te_runner.h) · [test_engine.cpp](labsrc:apps/win/USBTestStudio/src/engine/test_engine.cpp) | — |
| W6 Production line | The production-test execution view, the line big screen, the report center | [design document §6](labsrc:apps/设计-USBDevStudio六工作台.md) | — |

W3’s error-injection points map directly onto the abnormal paths in the knowledge tree: `StallNext`, `NakTimes`, `DropPower`, `ToggleErr`, `Babble`; a breakpoint can be set on a control request, an enumeration step, an endpoint transfer, a state change, or an error count.

## Architecture and threading

```mermaid
flowchart TB
  ui["UI main thread<br/>MainWindow / LogView: consume events only, zero blocking I/O"]
  eng["Engine thread (std::jthread)<br/>TestEngine: parse plan → dispatch steps → judge → report"]
  sess["Session read thread (one per session)<br/>EP-4 console"]
  subgraph io["Device-access layer"]
    enumr["DeviceEnumerator<br/>SetupDi / CfgMgr32"]
    hid["HidPort<br/>hid.dll + overlapped I/O"]
    ser["SerialPort<br/>\\.\COMx + DCB"]
    wu["WinUsbPort<br/>winusb.dll bulk/interrupt pipes"]
    msc["MscScsi<br/>IOCTL_SCSI_PASS_THROUGH_DIRECT"]
  end
  eng -- "PostMessage WM_APP+1/2/3<br/>log · step · done" --> ui
  sess -- PostMessage --> ui
  eng --> io
  sess --> io
```

The four channels (HID, serial, WinUSB, MSC) share the `IChannel` contract in [channel.h](labsrc:apps/win/USBTestStudio/src/channel/channel.h), and the console and the production-test engine use the same implementation. Logs all go through vendored spdlog v1.14.1, with a format aligned to the Python side’s `logbase.py`.

## Build and run

```powershell
# Method A: open USBTestStudio.sln in VS2022 (v143), Release | x64
# Method B: CMake
cd apps\win\USBTestStudio
cmake -S . -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release
USBTestStudio.exe                                  # DevStudio workstation
USBTestStudio.exe --console                        # engineer communication console
USBTestStudio.exe --plan plan.json --dut-sn SN0001 --auto   # production line: exit automatically when finished and return the exit code
```

CMake also produces several `*_selftest` self-test targets (channel, discovery, descriptors, parse, session, engine, trace, virtual device, workstation shell, and others), and CI runs them one by one.

## Known limits (from README §8)

- Not run on real hardware; `msc_write_verify`, `line_coding`, and `dfu_verify` are not implemented in the Windows edition yet, and hitting them is a FAIL.
- Loopback-style steps depend on echo firmware or a fixture.
- At high DPI, ListView column widths are not adjusted with `WM_DPICHANGED`.

## The macOS edition, USBTestStudio

[apps/mac/USBTestStudio](labtree:apps/mac/USBTestStudio): Swift 5.9 + AppKit + IOKit, zero third-party dependencies, built with SPM (`swift build` / `swift run`), with the same plan and report fields as usbtest. The repository marks it **not compiled and verified**.
