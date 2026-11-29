---
title: Frameworks and APIs
description: "Frameworks and APIs for reaching USB devices from application code: browser WebUSB / WebHID / Web Serial, Node.js node-usb / node-hid, C libusb / hidapi, Python pyusb, and the Rust, Go, and .NET ecosystems. This branch is being written; start with the in-site pages below."
topic: frameworks
---

:::note[This branch is being written]
“Frameworks and APIs” will organize host-side USB programming interfaces by language and runtime: capability boundaries, permission models, per-platform driver requirements, and sample code. After the formal content lands in the repository, this page will automatically become the directory page for that branch.
:::

## What you can read now

- [libusb and user-space access](page:60-枝干-主机侧与实现/04-libusb与用户态访问.md) and [Practice: a libusb host program](page:60-枝干-主机侧与实现/06-实战-libusb主机程序.md): the foundation of user-space access in C.
- [WebUSB and vendor-specific classes](page:20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md): what the firmware must provide for a browser to talk to a device directly.
- [macOS and Linux host development](page:60-枝干-主机侧与实现/09-macOS与Linux主机开发.md), [Windows USB driver development](page:60-枝干-主机侧与实现/08-WindowsUSB驱动开发.md): driver and permission prerequisites on each platform.
- [usbtest production-test framework](page:labs/usbtest): how hidapi / pyusb / pyserial / bleak are used in a production-line tool.
