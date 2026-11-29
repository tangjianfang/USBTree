---
title: usbtest · Production-Test Framework
description: "A USB production-line test framework driven by a YAML plan: plan → backend handlers → verdict → JSON report + exit code (MES integration). It covers 8 backends, HID, CDC, MSC, UVC, UAC, PD, BLE, and dock, and --mock can run the whole flow in CI with no hardware."
level: 2
---

:::note[Implementation snapshot]
Directory [tools/usbtest](labtree:tools/usbtest) · usb-labs @ `c990292` · the status matrix is in [STATUS.md](labsrc:tools/usbtest/STATUS.md)
:::

## What it demonstrates

The host application that runs on a production-test station (an industrial PC + a fixture): it reads a YAML plan, dynamically loads the protocol backend by `device.backend`, executes step by step, judges quantitatively, writes a JSON report, and tells the MES pass or fail with **exit code 0/1**. Each experiment’s `host/autotest.yaml` is one plan; Windows [DevStudio](page:labs/devstudio) and the macOS edition read the same fields, and the report format is the same on all three ends.

## Architecture

```mermaid
flowchart LR
  plan["autotest.yaml<br/>device: backend / vid / pid …<br/>steps: type / limits …"] --> core
  subgraph core["core.py"]
    load["load_plan()"] --> run["run_plan()<br/>importlib loads usbtest.&lt;backend&gt;_test"]
    run --> disp["look up HANDLERS by step.type<br/>unknown type / exception → record FAIL and continue"]
  end
  disp --> be["backend handlers<br/>hid · cdc · msc · uvc · uac · pd · ble · dock · mock"]
  be --> sr["StepResult<br/>name · passed · measured · note"]
  sr --> rep["TestReport<br/>JSON report + console table"]
  rep --> exit["exit code 0 = PASS / 1 = FAIL → MES"]
```

## Key code paths

| File | What it does |
|---|---|
| [core.py · run_plan](labsrc:tools/usbtest/core.py#L69-L103) | Dynamically load the backend, build the context, and dispatch step by step; a device unplug or a driver exception only FAILs that step and does not stop the whole station |
| [core.py · command line](labsrc:tools/usbtest/core.py#L105-L122) | `--plan` `--dut-sn` `--station` `--mock` `--report-dir` |
| [msc_test.py](labsrc:tools/usbtest/msc_test.py#L61-L160) | Builds the CBW (31 B) / CSW (13 B) itself: INQUIRY, READ CAPACITY (10→16 automatic upgrade), READ/WRITE(10/16) |
| [hid_test.py](labsrc:tools/usbtest/hid_test.py) | Enumeration, polling-rate measurement (the number of reports received inside the statistics window converted to Hz), output-report write, loopback |
| [pd_test.py](labsrc:tools/usbtest/pd_test.py) | Read `cc_state / contract_v / contract_i / vbus_v` from the DUT telemetry port inside a 2 s window, matching the telemetry contract of [Lab5](page:labs/lab5-pd-charger) one to one |

## Handler list

| Backend | Handlers (step.type) | Matching experiment |
|---|---|---|
| hid | `enumerate` `hid_polling_rate` `hid_output_write` `hid_report_loopback` | [Lab1](page:labs/lab1-hid-composite) |
| cdc | `serial_loopback` `line_coding` `dfu_verify` | [Lab2](page:labs/lab2-cdc-dfu) |
| msc | `msc_inquiry` `msc_capacity` `msc_write_verify` (destructive) | [Lab3](page:labs/lab3-msc) |
| uvc / uac | `uvc_formats` `uvc_capture_frames` / `uac_record_level` | [Lab4](page:labs/lab4-uvc-uac) |
| pd | `pd_attach` `pd_negotiate` `measure_voltage` | [Lab5](page:labs/lab5-pd-charger) |
| ble | `ble_scan_connect` `ble_gatt_discover` `ble_hid_notify` | [Lab6](page:labs/lab6-ble-hid-dongle) |
| dock | `dock_topology` `hub_port_cycle` | [Lab7](page:labs/lab7-dock-altmode) |

## Running it

```bash
cd usb-labs/tools
pip install -r usbtest/requirements.txt              # or a minimal install for the backend you use
python -m usbtest --plan ../labs/lab1-hid-composite/host/autotest.yaml --mock
python -m usbtest --plan ../labs/lab1-hid-composite/host/autotest.yaml \
                  --dut-sn SN0001 --station STN-01  # real device
echo $?                                              # 0=PASS 1=FAIL
```

## Verification status

- **mock**: the plans of all 7 experiments PASS under `--mock` (repository CI `usbtest-mock.yml`; the Lab1 plan also PASSed in a local re-run this time).
- **Offline backend self-tests**: `tests/test_backends.py` passed 34 of 35 cases on Linux this time. The failure is one decoding case that depends on the Windows local code page (GBK), which is an environment difference; `tests/test_msc.py` passed.
- **Real hardware** (according to STATUS.md, 2026-09-10): HID enumeration, UVC frame capture, UAC host-side level, and dock topology ran through on real devices; CDC, MSC, PD, and BLE are still waiting for a fixture / DUT.
