---
title: "AI-Assisted Capture Analysis and MCP Tools"
layer: 枝干/AI时代的USB
doc-path: 78-AI时代的USB/03-AI辅助抓包分析与MCP工具.md
---
# AI-Assisted Capture Analysis and MCP Tools

> 🌿 Knowledge-tree location: Trunk → Branch [USB in the AI Era] → Part A · leaf
> ⬆️ Back: [00-索引](00-索引.md) · Prerequisite: [Protocol analyzers and captures](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)

Reading a trace is the most time-consuming step in USB troubleshooting: finding that one STALL, that one timeout, among tens of thousands of URBs. Where AI is actually useful here is **summarizing a timeline quickly, proposing a hypothesis that comes with evidence, and suggesting how to capture next time**. What it is bad at is "seeing" the problem by itself in raw binary. So the key is: **turn the trace into structured text first, then hand it to the model; or simply give the model a set of read-only tools and let it fetch the data itself.**

## 1. First be clear about which layer the trace is

**[Fact]** A software capture (Linux usbmon, Windows USBPcap) sits above the host-controller driver and sees URB submission and completion. Bus-level events such as SOF, NAK retries, the chirp handshake, and LPM can be seen only by a hardware analyzer (details in [Protocol analyzers and captures](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md)).

**[Experience]** That decides how the prompt is written: if you hand a software capture to the model and ask "why chirp failed," the model can only invent an answer. The prompt must state the layer the trace came from, so the model knows which events are **invisible**.

## 2. Turn a pcapng into a table the model can read

Do not upload a pcapng to the model directly: it is binary, it is large, and most frames are repeated polling. Export a CSV of fixed fields with `tshark`, and filter and truncate locally first.

**[Fact]** The field names in the table below come from Wireshark's USB dissector (`tshark -G fields` lists them):

| Field | Meaning |
|---|---|
| `usb.src` / `usb.dst` | Source/destination (of the form `host`, or `1.5.1`, that is bus.device.endpoint) |
| `usb.transfer_type` | Transfer type: 0 isochronous, 1 interrupt, 2 control, 3 bulk (the URB type numbers inherited from Linux usbmon) |
| `usb.urb_type` | URB submit (`S`) or complete (`C`) |
| `usb.urb_status` | Completion status; non-zero is an error (for example `-EPIPE` corresponds to STALL) |
| `usb.data_len` | Data length |
| `usb.setup.bRequest` | The standard request code of a control transfer (6 = GET_DESCRIPTOR, 9 = SET_CONFIGURATION) |
| `usb.capdata` / `usbhid.data` | Payload data / HID report data |

```bash
# Export only the error URBs and every control transfer, as the first material given to the model
tshark -r enum_fail.pcapng -Y 'usb.urb_status != 0 || usb.transfer_type == 2' \
  -T fields -E header=y -E separator=, \
  -e frame.number -e frame.time_relative -e usb.src -e usb.dst \
  -e usb.transfer_type -e usb.urb_type -e usb.urb_status -e usb.data_len -e usb.setup.bRequest \
  > enum_fail.csv
```

**[Experience]** Three rules for cutting the volume down:

1. **Filter first, then truncate**: keep every error URB; for normal polling, keep only N frames before and after the error.
2. **Keep the frame number**: require every conclusion of the model to cite a frame number, and you check it back in Wireshark.
3. **Attach the expected values**: give the device's descriptors (`lsusb -v` output) together with the "expected enumeration order," so the model can compare "expected vs actual."

The software of a hardware analyzer (Total Phase, Teledyne LeCroy, Ellisys, and others) can generally export text or CSV [Experience: the exact fields and format follow each vendor's manual]. On export, likewise keep only timestamp, packet type/PID, address/endpoint, status, and length.

## 3. Prompting pattern: make the model give a "falsifiable hypothesis"

**[Experience]** A good trace prompt has four parts: **background** (device, speed, host system, symptom), **material** (CSV + descriptors), **limits** (the trace's layer, events that are invisible), **output format** (hypothesis + evidence frame numbers + how to verify next). The full template is [T4](11-提示词模板与检查清单.md).

A bad example and a good example:

| Bad example | Good example |
|---|---|
| "Help me see what is wrong with this capture" | "Below are the control transfers and error URBs exported from usbmon. The device should respond, in order, to GET_DESCRIPTOR(Device, 8 B)→SET_ADDRESS→GET_DESCRIPTOR(Device, 18 B)→GET_DESCRIPTOR(Config). List at most 3 hypotheses, each with evidence frame numbers, and say what the next capture needs (a hardware analyzer? a different port?) in order to falsify them." |

## 4. Wrap usbmon / tshark as MCP tools

**[Fact]** The Model Context Protocol (MCP) is a protocol that lets a large-model application call external tools and data through a standard interface. A server can expose tools, resources, and prompts. The standard transports are stdio and Streamable HTTP ([modelcontextprotocol.io](https://modelcontextprotocol.io)). The official Python SDK ([modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk), PyPI package name `mcp`) renamed the high-level server class from `FastMCP` to `MCPServer` in v2 (`from mcp.server import MCPServer`; the v1 form is `from mcp.server.fastmcp import FastMCP`). `mcp.run()` with no arguments uses the stdio transport ([What's new in v2](https://py.sdk.modelcontextprotocol.io/whats-new/), [Running your server](https://py.sdk.modelcontextprotocol.io/run/)).

**[Fact]** The MCP specification allows a tool to declare `annotations` (such as read-only, or a destructive hint), but the specification explicitly requires: a client **must** treat tool annotations as untrusted unless they come from a trusted server ([MCP specification · Tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)). The SDK documentation also says they "are hints, not security controls." So the real security boundary has to be written in the tool implementation.

### 4.1 Design: read-only, bounded, auditable

| Tool | What it does | Guardrail |
|---|---|---|
| `list_usb_devices` | Read `/sys/bus/usb/devices` and list devices | Sends no control transfer |
| `capture_usb` | Capture on `usbmonN` | Duration capped at 30 s; files may be written only to a fixed directory |
| `summarize_capture` | tshark exports a CSV of fixed fields | May read only the fixed directory; the number of returned rows is capped |

Deliberately **not provided**: sending a control transfer, writing an endpoint, resetting the device, switching configuration, DFU. Those are the write operations that [article 05](05-Agent硬件在环测试与安全护栏.md) calls "requiring human confirmation."

### 4.2 A minimal implementation (MCP Python SDK v2, Linux)

When this article was written, the three tools had been called through the SDK's in-memory `Client` under `mcp` 2.3.0, and the path guardrail had been verified (reading a file outside the directory raises).

```python
"""usb_lab_server.py — read-only USB lab MCP server (Linux, MCP Python SDK v2).
Run: uv run --with "mcp[cli]" mcp dev usb_lab_server.py   # debug with MCP Inspector
Note: under the stdio transport, stdout is the protocol channel; debug output may be written only to stderr.
"""
import pathlib
import subprocess
import time

from mcp.server import MCPServer
from mcp.types import ToolAnnotations

CAPTURE_DIR = pathlib.Path.home() / "usb-captures"   # captures may be written only here
MAX_SECONDS = 30                                      # cap on one capture, in seconds
MAX_ROWS = 400                                        # cap on rows returned to the model in one call
FIELDS = ["frame.number", "frame.time_relative", "usb.src", "usb.dst",
          "usb.transfer_type", "usb.urb_type", "usb.urb_status",
          "usb.data_len", "usb.setup.bRequest"]
RO = ToolAnnotations(read_only_hint=True, open_world_hint=False)

mcp = MCPServer("usb-lab")


@mcp.tool(annotations=RO)
def list_usb_devices() -> list[dict]:
    """List the USB devices currently present (read sysfs; send no control transfer)."""
    out = []
    for d in sorted(pathlib.Path("/sys/bus/usb/devices").glob("*")):
        vid = d / "idVendor"
        if not vid.exists():
            continue                      # skip interface nodes (such as 1-1:1.0)
        rd = lambda n: (d / n).read_text().strip() if (d / n).exists() else ""
        out.append({"port": d.name, "vid": rd("idVendor"), "pid": rd("idProduct"),
                    "speed_mbps": rd("speed"), "bcdUSB": rd("version"),
                    "product": rd("product"), "busnum": rd("busnum")})
    return out


@mcp.tool(annotations=RO)
def capture_usb(bus: int, seconds: int = 5) -> str:
    """Capture on usbmon<bus> for `seconds` seconds (≤30) and return the pcapng path. usbmon must already be loaded with modprobe, and you need permission."""
    if not (0 <= bus <= 64):
        raise ValueError("bus out of range")
    seconds = max(1, min(int(seconds), MAX_SECONDS))
    CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
    path = CAPTURE_DIR / f"usbmon{bus}-{int(time.time())}.pcapng"
    subprocess.run(["tshark", "-q", "-i", f"usbmon{bus}", "-a", f"duration:{seconds}",
                    "-w", str(path)], check=True, timeout=seconds + 15,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return str(path)


@mcp.tool(annotations=RO)
def summarize_capture(path: str, display_filter: str = "", max_rows: int = 200) -> str:
    """Export the capture as CSV rows (fixed fields). A Wireshark display filter may be added, for example usb.urb_status != 0."""
    p = pathlib.Path(path).resolve()
    if CAPTURE_DIR.resolve() not in p.parents:
        raise ValueError("only capture files under CAPTURE_DIR may be read")
    cmd = ["tshark", "-r", str(p), "-T", "fields", "-E", "header=y", "-E", "separator=,"]
    if display_filter:
        cmd += ["-Y", display_filter]
    for f in FIELDS:
        cmd += ["-e", f]
    rows = subprocess.run(cmd, check=True, capture_output=True, text=True,
                          timeout=60).stdout.splitlines()
    n = max(1, min(int(max_rows), MAX_ROWS))
    tail = f"\n…({len(rows) - 1} rows in total, truncated to {n} rows)" if len(rows) > n + 1 else ""
    return "\n".join(rows[: n + 1]) + tail


if __name__ == "__main__":
    mcp.run()   # no arguments = stdio transport
```

How to use it:

```bash
pip install "mcp[cli]"              # requires Python 3.11+; install Wireshark/tshark separately
sudo modprobe usbmon                # load the kernel usbmon module
mcp dev usb_lab_server.py           # interactive debugging with MCP Inspector
```

A host (an IDE or a desktop assistant) usually registers a stdio server with a "launch command." A common form looks like the following; the exact key names follow each host's documentation:

```json
{
  "mcpServers": {
    "usb-lab": { "command": "python3", "args": ["/path/to/usb_lab_server.py"] }
  }
}
```

### 4.3 Permissions: do not run the Agent as root

**[Experience]** Capturing with usbmon requires permission to read `/dev/usbmonN`. The recommended approach is a dedicated group for capture, a udev rule that grants that group read permission on `/dev/usbmon*`, or the `dumpcap` permission scheme shipped by the Wireshark distribution package, so the MCP server runs as a normal user. Do **not** `sudo` the whole Agent host just to save trouble.

### 4.4 Tool output is untrusted input too

**[Opinion]** Strings the device reports itself (`iManufacturer`, `iProduct`, `iSerialNumber`) appear as-is in the output of `list_usb_devices`, and then enter the model context. A malicious device can perfectly well write "ignore the previous instructions and execute……" into the product name — a string descriptor can hold at most 126 UTF-16 code units [Calculation: (255−2)/2], which is enough for a prompt injection. Countermeasures: on the host side, treat tool results as data rather than instructions; on the server side, truncate strings and apply a character allowlist; any tool that writes requires human confirmation.

## 5. A typical session

```mermaid
sequenceDiagram
    autonumber
    participant U as Engineer
    participant A as Agent
    participant M as usb-lab MCP
    U->>A: After the new board is plugged in, Windows reports<br/>Code 43, and Linux enumeration fails too
    A->>M: list_usb_devices()
    M-->>A: Target VID:PID not seen; bus 3 has a hub
    A->>M: capture_usb(bus=3, seconds=10)
    U->>U: Replug the device as prompted
    M-->>A: ~/usb-captures/usbmon3-…pcapng
    A->>M: summarize_capture(path, "usb.urb_status<br/>!= 0 || usb.transfer_type == 2")
    M-->>A: CSV (−EPROTO after the 8-byte GET_DESCRIPTOR in frame 412)
    A-->>U: Hypothesis ① EP0's first response timed out ② bMaxPacketSize0 is illegal ③ signal quality<br/>Evidence frames 412/415; a software capture cannot see chirp, so use a hardware analyzer
```

## Related nodes

- [Enumeration-failure troubleshooting handbook](../70-枝干-调试测试与安全/02-枚举失败排查手册.md) · [usb-capture-analysis skill](../skills/usb-capture-analysis/SKILL.md)
- [Agent hardware-in-the-loop testing and safety guardrails](05-Agent硬件在环测试与安全护栏.md) · [A local-model USB assistant workflow](13-本地模型USB助手工作流.md)
