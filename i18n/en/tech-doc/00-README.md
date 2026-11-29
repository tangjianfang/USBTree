# USB / Bluetooth specification knowledge base

> Type: readme ｜ Last checked: 2026-11-28 ｜ lang: en

For engineers building USB, Type-C PD, and BLE: every fact is marked with the chapter or table number of the official specification.

## Overview

This knowledge base was compiled by the tech-doc skill in Reverse mode from the official specification text, and it complements the USBTree repository.

- Specification sources are limited to official sites: usb.org, bluetooth.com, intel.com, learn.microsoft.com, and kernel.org.
- Local cache of 96 items: 93 downloaded and recorded with sha256, 3 Bluetooth documents that can only be downloaded manually.
- Documents 07–12 are the platform software-stack chapters (Linux, ARM, macOS, iOS/iPadOS, Android, and the comparison). Their sources are likewise limited to official documentation; points that could not be verified are marked **to be verified**.
- Non-goal: this does not replace the specification text; bit-level field layouts follow the original.

## Quick Start

Prerequisites: Python 3, curl, poppler-utils (`pdftotext`), unzip.

```bash
cd /workspace/usb-specs
python3 tools/fetch_all.py        # download from the list, check official domains, and write manifest.json / manifest.md
bash tools/extract_text.sh        # unzip ZIPs and convert PDFs to text under text/
grep -n "tSenderResponse" text/*PD_R3.3_V1.0_2026_10_16.pdf.txt
```

## Usage

- To look up a number: read the matching topic document first, then grep the original in `text/` using the chapter number given there.
- To look up a specification version: read `/workspace/usb-specs/manifest.md`. It has the version, date, URL, and sha256.
- To read the rendered form: open the `.html` file of the same name. It can be read offline.

| Document | Topic | Primary source |
|---|---|---|
| [01-usb2-ch9-control.md](01-usb2-ch9-control.md) | Standard requests, descriptors, enumeration timing | USB 2.0 / 3.2 Chapter 9 |
| [02-hid-class-hogp.md](02-hid-class-hogp.md) | HID class requests and HID over GATT | HID 1.11, HUT 1.7, HOGP 1.1, HIDS 1.1 |
| [03-usb-pd-messages-timers.md](03-usb-pd-messages-timers.md) | PD message header, message types, timers | USB PD R3.3 V1.0 |
| [04-bc12-charger-detection.md](04-bc12-charger-detection.md) | SDP / CDP / DCP detection | BC 1.2 |
| [05-ble-llcp-ifs.md](05-ble-llcp-ifs.md) | LL control procedures and inter-frame spacing | Bluetooth Core 7.0 |
| [06-linux-virtual-usb.md](06-linux-virtual-usb.md) | USB/IP, ConfigFS, FunctionFS, Raw Gadget | docs.kernel.org |
| [07-linux-usb-stack.md](07-linux-usb-stack.md) | Linux host stack, HID, gadget framework, dummy_hcd, usbmon | docs.kernel.org, torvalds/linux |
| [08-arm-embedded-usb.md](08-arm-embedded-usb.md) | ARM SoC controller IP, device tree, dual role, Type-C, TinyUSB | Linux DT bindings and Kconfig, TinyUSB |
| [09-macos-usb.md](09-macos-usb.md) | IOKit, DriverKit, HID path, signing and notarization | developer.apple.com |
| [10-ios-ipados-usb.md](10-ios-ipados-usb.md) | MFi, iPad DriverKit, USB-C accessories, accessory security | developer.apple.com, support.apple.com |
| [11-android-usb.md](11-android-usb.md) | Host API, AOA, Gadget HAL, MTP, HID | developer.android.com, source.android.com |
| [12-cross-platform-comparison.md](12-cross-platform-comparison.md) | Similarities and differences across five platforms plus Windows, and the mapping | Documents 07–11, learn.microsoft.com |

## Architecture at a Glance

```mermaid
%%{init:{"theme":"base","themeVariables":{"fontSize":"14px","primaryColor":"#f3f4f6","primaryBorderColor":"#6b7280","primaryTextColor":"#111827","lineColor":"#4b5563","tertiaryColor":"#ffffff","edgeLabelBackground":"#ffffff","fontFamily":"Segoe UI, Microsoft YaHei, PingFang SC, sans-serif"},"flowchart":{"nodeSpacing":40,"wrappingWidth":360}}}%%
flowchart TB
    %% level: L0
    O["<b>Official sites</b>"] -->|"fetch_all.py download"| C[("<b>usb-specs cache</b>")]
    C -->|"pdftotext to text"| T[("<b>text directory</b>")]
    T -->|"check item by item"| K["<b>tech-doc knowledge base</b>"]
    T -->|"check item by item"| U["<b>USBTree revision patches</b>"]
    K -->|"export_html"| H["<b>HTML documents</b>"]
    classDef renderer fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef main fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef outside fill:#f3f4f6,stroke:#6b7280,color:#374151
    class O outside
    class C,T renderer
    class K,U,H main
```

## Project Structure

| Path | Purpose |
|---|---|
| `/workspace/usb-specs/usb-core/` | Core specifications such as USB 2.0/3.2/USB4, PD, Type-C, and BC 1.2 (16 items) |
| `/workspace/usb-specs/device-classes/` | Device-class specifications such as HID, CDC, MSC, UAC, and UVC (40 items) |
| `/workspace/usb-specs/host-controllers/` | xHCI 1.2, EHCI 1.0 (2 items) |
| `/workspace/usb-specs/bluetooth/` | Core 6.0/7.0, HOGP, HIDS, BAS, DIS, Assigned Numbers (12 downloaded, 3 manual) |
| `/workspace/usb-specs/microsoft/`, `linux/` | Official online documents from Microsoft and the kernel (10 + 13 items) |
| `/workspace/usb-specs/manifest.md` | Manifest: name, version, date, URL, sha256, status |
| `/workspace/usb-os-kb-src/` | Cached official page text fetched for documents 07–12 (about 100 pages) |
| `/workspace/usb-techdoc/kb/` | Markdown and HTML of this knowledge base |
| `/workspace/usb-techdoc/llms-full.md` | Single-file concatenation of documents 00–12, for AI use |

## Configuration

| Option | Default | Description |
|---|---|---|
| Entry table inside `tools/fetch_all.py` | 96 items | Edit this when adding or removing specifications; unofficial domains are rejected |

## Development

After editing any document, run the check and the export:

```bash
python3 -I ~/.claude/skills/tech-doc/scripts/check_doc.py kb/03-usb-pd-messages-timers.md --fix-style && rm -f kb/*.bak
node ~/.claude/skills/tech-doc/scripts/mermaid-tools/export_html.mjs kb/03-usb-pd-messages-timers.md
```

## Troubleshooting

- bluetooth.com returns HTML instead of a PDF: that file requires a login or a browser download, and the manifest marks it `manual-only`.
- intel.com returns 403: do not set a browser User-Agent; use the curl default.
- A number disagrees with USBTree: the specification text cited by this knowledge base wins. USBTree revisions are in `/workspace/usbtree-full-patch/`.
