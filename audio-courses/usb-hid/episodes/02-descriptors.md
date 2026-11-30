---
id: 02-descriptors
module: cls-hid
title: 第02集 描述符和类请求
cover: 描述符
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md
  - 20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md
---

# 第02集 描述符和类请求

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 上一集把类放在了接口上。
- 这一集看描述符类型，和类请求号。

### 你将学到

- 类描述符和报告描述符不是同一张。
- 报告描述符要单独去取。
- 六个类请求号，先把读和写分开。

### 章节：两张描述符

```diagram
caption: 报告描述符要单独去取，不跟配置连读
caption_en: The report descriptor is fetched on its own, not with the configuration.
mermaid: |
  flowchart TB
  Cfg["Configuration"]:::state
  Iface["HID interface"]:::device
  Hid["HID descriptor 0x21"]:::note
  Rep["Report descriptor 0x22"]:::host
  Cfg --> Iface --> Hid
  Hid -.->|"separate GET_DESCRIPTOR"| Rep
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

- 类描述符的类型是十六进制 21。
- 它跟在接口后面，可以随配置读到。
- 报告描述符的类型是十六进制 22。
- 它不跟配置连读。
- 主机要再发一次 GET_DESCRIPTOR。
- 物理描述符的类型是十六进制 23。
- 没有物理描述符的设备，不必做这张。

### 章节：六个类请求

- 读报告，请求号十六进制 01。
- 读空闲率，是 02。
- 读协议，是 03。
- 写报告，是 09。
- 写空闲率，是 0A。
- 写协议，是 0B。
- 读的 bmRequestType 是十六进制 A1。
- 写的是十六进制 21。
- 接收者是接口，不是设备。
- 报告类型 1 是输入，2 是输出，3 是特性。
- 类型和报告号在 wValue 里的高低字节，两页写法相反。
- 那个位置，口播不念。

### 回顾

- 21 是类描述符，22 是报告描述符。
- 读用 A1，写用 21。
- 请求号 01、02、03，和 09、0A、0B。

### 下集预告

- 下一集讲报告项，和 Report ID。
- 有一个编号，全家都要有编号。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| HID 类描述符类型 0x21 | HID 1.11 §7.1，tech-doc 与课文 | 随配置出现 | 已核对 |
| Report 描述符类型 0x22 | HID 1.11 §7.1 | 必须单独 GET_DESCRIPTOR | 已核对 |
| Physical 描述符类型 0x23 | HID 1.11 §7.1，tech-doc | 可选 | 已核对 |
| GET_REPORT 0x01 到 SET_PROTOCOL 0x0B | HID 1.11 §7.2 | 课文写明与第 7.2 节一致 | 已核对 |
| 读 0xA1，写 0x21，接收者是接口 | HID 1.11 §7.2 | 类、接口，方向不同 | 已核对 |
| wValue 高低字节谁放报告类型 | 课文与 tech-doc 写反 | 口播不念。请求号两边一致 | 待核实 |

## 节目备注

- [HID 描述符](../../../20-枝干-设备类协议/HID-人机接口设备/01-HID描述符.md)
- [传输与类请求](../../../20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md)

wValue 里报告类型和 Report ID 哪一个在高字节，两页知识库不一致，这一集不当事实念。
