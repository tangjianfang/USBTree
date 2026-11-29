# Traceable specification knowledge base (tech-doc)

This directory is a **structured knowledge base traceable to official specifications**, with an **HTML reading copy** of the same name. The body was compiled by the [tech-doc](https://github.com/tangjianfang/tech-doc) skill in Reverse mode from official specifications and platform documents. Each fact is marked, as far as possible, to a chapter, a table number, or an official page. Open the `.html` file of the same name in a browser to read it offline (figures are embedded in the page and do not depend on external images).

The learning path for human readers still follows the knowledge tree at the repository root. This directory is for checking which section a sentence comes from.

## Relationship to the body and ai-kb

| | Knowledge tree (`10`–`90`) | [ai-kb/](../ai-kb/README.md) | tech-doc/ (this directory) |
|---|---|---|---|
| For whom | Study by trunk / branch | Agents retrieve by topic | Trace an official source, or want the HTML reading copy |
| Where the material comes from | Body text of this repository | `tools/ai-kb/build_kb.py` cleans the body text | The tech-doc skill compiles it from specification text and official platform documents |
| When numbers conflict | Learning narrative follows the body text | Official specification > core facts in the topic > cleaned original text | The specification text cited by this knowledge base wins |
| `validate.sh` | Content pages and article counts | Not counted | Not counted in content pages or article counts; in-site links are still checked |

`/workspace/usb-specs` and `/workspace/usb-os-kb-src` in `00-README.md` are the specification cache paths used while compiling. They are not in this repository. The reading entry points inside the repository are this file and the 13 documents below.

## Structure

| Path | Role |
|---|---|
| [00-README.md](00-README.md) · [HTML](00-README.html) | Knowledge-base index, document table, and notes on the original workspace |
| [01-usb2-ch9-control.md](01-usb2-ch9-control.md) | USB 2.0 / 3.2 Chapter 9: standard requests, descriptors, enumeration |
| [02-hid-class-hogp.md](02-hid-class-hogp.md) | HID class requests and HID over GATT |
| [03-usb-pd-messages-timers.md](03-usb-pd-messages-timers.md) | USB PD R3.3: message header, message types, timers |
| [04-bc12-charger-detection.md](04-bc12-charger-detection.md) | BC 1.2: SDP / CDP / DCP |
| [05-ble-llcp-ifs.md](05-ble-llcp-ifs.md) | BLE link-layer control procedures and inter-frame spacing |
| [06-linux-virtual-usb.md](06-linux-virtual-usb.md) | USB/IP, ConfigFS, FunctionFS, Raw Gadget |
| [07-linux-usb-stack.md](07-linux-usb-stack.md) | Linux host stack, HID, gadget, dummy_hcd |
| [08-arm-embedded-usb.md](08-arm-embedded-usb.md) | ARM SoC controllers, device tree, dual role, TinyUSB |
| [09-macos-usb.md](09-macos-usb.md) | macOS: IOKit, DriverKit, HID |
| [10-ios-ipados-usb.md](10-ios-ipados-usb.md) | iOS / iPadOS: MFi, DriverKit, accessories |
| [11-android-usb.md](11-android-usb.md) | Android: Host API, AOA, Gadget HAL |
| [12-cross-platform-comparison.md](12-cross-platform-comparison.md) | Comparison of the platforms above with Windows |
| `.html` of the same name | The reading copy of each document in the table above. In-site links in the HTML point at `.html`; in-site links in the Markdown point at `.md` |
| [llms-full.md](llms-full.md) | A single file concatenating `00`–`12` in order, with `<!-- FILE: … -->` between documents |
| [build/](build/README.md) | Scripts that regenerate `07`–`12` |

## Rebuild

`07`–`12` can be rebuilt from external source notes by [build/all.sh](build/README.md). `00`–`06` and `llms-full.md` are finished texts committed with the repository; that script does not overwrite them.

The scripts depend on the skill repository [github.com/tangjianfang/tech-doc](https://github.com/tangjianfang/tech-doc) (`scripts/check_doc.py` and `scripts/mermaid-tools/export_html.mjs`). Neither the source notes nor the skill checkout live inside USBTree. Environment variables, paths, and optional screenshots are in [build/README.md](build/README.md).

From the repository root:

```bash
git clone https://github.com/tangjianfang/tech-doc.git
export TECH_DOC_SKILL="$PWD/../tech-doc"   # or ~/.claude/skills/tech-doc
export USB_OS_KB=/path/to/os-kb            # 01-linux.md … 06-cross-platform-comparison.md
bash tech-doc/build/all.sh
```

After exporting HTML, `all.sh` runs `build/relink_html.py`, which changes same-repository links in the reading copies back to `.html`.
