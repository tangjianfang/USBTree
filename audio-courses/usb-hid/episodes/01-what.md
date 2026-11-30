---
id: 01-what
module: cls-hid
title: 第01集 HID 是什么，插在哪一层
cover: 人机接口
sources:
  - 20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md
  - 20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md
---

# 第01集 HID 是什么，插在哪一层

> 口播只念「## 口播」。核对表和节目备注不合成。

## 口播

### 片头

- 本集语音由人工智能合成，不是真人主播。
- 声音是晓辰 Dragon HD，不是真人。
- 数字以节目备注里的规范核对表为准。
- 专辑叫 HID 人机接口，一共六集。
- 这一集只回答：它是哪一类，数据从哪条管道走。

### 你将学到

- 人机接口是接口上的类，不是另一种插头。
- 类代码是十六进制 03。
- 输入、输出、特性，三条路不要混。

### 章节：它长在接口上

- 枚举的顺序没有变。
- 还是设备、配置，然后接口。
- 人机接口写在接口描述符上。
- 类代码是十六进制 03。
- 键盘、鼠标、手柄，通常都是这一类。
- 子类 0，表示不支持启动协议。
- 子类 1，才是启动接口。
- 协议号 1 是键盘，2 是鼠标。
- 这两个号，只在子类为 1 时才有意义。

### 章节：三条报告，三条路

```diagram
caption: 输入走中断，特性报告只走控制管道
caption_en: Input uses interrupt. Feature reports use the control pipe only.
mermaid: |
  flowchart TB
  In["Input report"]:::device
  Out["Output report"]:::state
  Feat["Feature report"]:::note
  IntIn["Interrupt IN"]:::hw
  Ctrl["Default control pipe"]:::host
  In --> IntIn
  Out --> Ctrl
  Feat --> Ctrl
  classDef device fill:#f3e8ff,stroke:#9333ea,color:#581c87
  classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
  classDef hw fill:#cffafe,stroke:#0891b2,color:#164e63
  classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
```

- 输入报告是设备交给主机的状态。
- 它走中断输入端点。
- 输出报告可以走控制，也可以走中断输出。
- 特性报告是配置，不是按键流。
- 知识库写：特性报告只走控制管道。
- 用的是 GET_REPORT 和 SET_REPORT。
- 报告类型号 3 就是特性。

### 章节：不要讲成蓝牙

- 同一份报告模型，也可以搬到蓝牙上。
- 那是另一张专辑。
- 这一集的抓包、请求、端点，都还是 USB。

### 回顾

- 类代码十六进制 03，写在接口上。
- 子类 1 才谈启动键盘或启动鼠标。
- 特性报告不走中断流。

### 下集预告

- 下一集拆类描述符，和那一组类请求。
- 报告描述符不跟配置一起读上来。

## 规范核对表

| 说法 | 出处 | 要点 | 状态 |
|---|---|---|---|
| 接口类代码 0x03 | 知识树《HID 概述》 | 写在接口描述符，不改变枚举顺序 | 知识树 |
| SubClass 0 不支持 Boot，1 为 Boot | HID 1.11 §4.2，tech-doc | 协议号只在子类为 1 时有意义 | 已核对 |
| Protocol 1 键盘，2 鼠标 | HID 1.11 §4.3，tech-doc | 与上一行同一节的配套 | 已核对 |
| Feature 报告只走控制管道 | 知识树《传输与类请求》，HID 1.11 | GET_REPORT 与 SET_REPORT，类型 3 | 已核对 |
| Input 走中断 IN | 知识树《传输与类请求》 | 这一集的架构图按这条画 | 知识树 |
| 不讲 HOGP 的 UUID | 本专辑范围 | 只点明蓝牙是另一张专辑 | 知识树 |

## 节目备注

- [HID 概述](../../../20-枝干-设备类协议/HID-人机接口设备/00-HID概述与定位.md)
- [传输与类请求](../../../20-枝干-设备类协议/HID-人机接口设备/04-传输与类特定请求.md)

蓝牙上的同一套报告，不在这一张专辑里展开。
