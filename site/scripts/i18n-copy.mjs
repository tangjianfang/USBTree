// 站点生成期的英文界面文案。中文仍以 prepare.mjs 里的原文为准；这里只供 LANG==='en' 使用。
export const DIR_LABEL_EN = {
  '10-树干-USB核心': 'USB 2.0 core',
  '20-枝干-设备类协议': 'Device classes',
  '30-枝干-接口与供电': 'Connectors and power',
  '40-枝干-高速演进': 'USB 3.x / USB4',
  '50-枝干-无线关联': 'Wireless',
  '60-枝干-主机侧与实现': 'Host and implementation',
  '65-枝干-框架与API': 'Frameworks and APIs',
  '70-枝干-调试测试与安全': 'Debug, test, and security',
  '72-枝干-具身机器人协议': 'Embodied-robot protocols',
  '78-AI时代的USB': 'USB in the AI era',
  '80-参考资料': 'References',
  '90-附录': 'Appendix',
  'HID-人机接口设备': 'HID',
  'CDC-通信设备类': 'CDC',
  'MSC-大容量存储': 'MSC',
  'Video-UVC': 'UVC video',
  'Audio-UAC': 'UAC audio',
  '其他设备类': 'Other classes',
  'BLE-低功耗蓝牙': 'BLE',
  '固件开发入门': 'Firmware introduction',
  '工具与分析仪': 'Tools and analyzers',
};

export const TOPIC_EN = {
  guide: 'Start',
  core: 'Protocol core',
  classes: 'Device classes',
  power: 'Connectors and power',
  ble: 'Bluetooth LE',
  robot: 'Embodied robots',
  platform: 'Platforms and drivers',
  debug: 'Debug and security',
  tools: 'Tools and analyzers',
  hub: 'Tool catalog',
  frameworks: 'Frameworks and APIs',
  ai: 'USB in the AI era',
  spec: 'Spec readings',
  labs: 'Labs',
  reference: 'Reference',
  learn: 'Learn',
};

// 与学习阶段同口径（curriculum.yaml / i18n.yaml stages）：入门、基础、进阶、专家。
export const LEVEL_EN = { 1: 'Beginner', 2: 'Foundation', 3: 'Intermediate', 4: 'Expert' };

export const VIDEO_GROUP_EN = {
  signal: { title: 'Signaling and encoding', blurb: 'How bits on the wire become 0s and 1s. Start here.' },
  core: { title: 'Protocol core', blurb: 'Packets, transfers, and enumeration: how an insertion finishes.' },
  class: { title: 'Device classes', blurb: 'Class descriptors and class requests turn bytes into devices such as keyboards, mice, and cameras.' },
  power: { title: 'Connectors and power', blurb: 'How Type-C CC and USB PD agree on voltage and current.' },
  host: { title: 'Host side and code', blurb: 'How the host controller puts requests on the bus, and writing code to parse descriptors.' },
  wireless: { title: 'Wireless HID', blurb: 'How Bluetooth keyboards and mice reuse the same HID report descriptor.' },
};

export const VIDEO_EN = {
  '01-enumeration': {
    title: 'USB enumeration, end to end',
    summary: 'From attach, debounce, and reset through the device descriptor, SET_ADDRESS, the configuration descriptor, and SET_CONFIGURATION. Host and device timelines side by side, with the spec time limits for each step.',
  },
  '02-packets': {
    title: 'Packets, transactions, and DATA toggle',
    summary: 'The PID’s 4-bit type plus 4-bit complement, token / data / handshake packets, IN, OUT, and SETUP transactions, and how DATA0/DATA1 prevents duplicate data when an ACK is lost.',
  },
  '03-transfers': {
    title: 'Four transfer types and frame scheduling',
    summary: 'Control, bulk, interrupt, and isochronous transfers: what each is for and the max packet size. Who is scheduled first in a 1 ms full-speed frame and a 125 µs high-speed microframe, how bInterval becomes a polling period, and the 90% / 80% periodic caps.',
  },
  '04-hid-report': {
    title: 'Parsing a HID report descriptor',
    summary: 'The HID 1.11 Appendix E.10 boot mouse descriptor, byte by byte: prefix (bTag/bType/bSize), how parser state changes, how the 3-byte input report is laid out, and one real report.',
  },
  '05-typec-pd': {
    title: 'Type-C CC detect and PD negotiation',
    summary: 'How the Rp/Rd divider tells the Sink default / 1.5 A / 3.0 A, VBUS after tCCDebounce, then Source_Capabilities → Request → Accept → PS_RDY for a 9 V explicit contract, with the key timers marked.',
  },
  '06-nrzi': {
    title: 'NRZI and bit stuffing',
    summary: 'SYNC, the ACK PID, and EOP as NRZI waveforms. A stuffed 0 after six 1s, how the receiver removes it, and why high-speed EOP deliberately violates bit stuffing.',
  },
  '07-control-setup': {
    title: 'Control transfers and the SETUP packet',
    summary: 'The Setup, Data, and Status stages of a control transfer and their DATA0/DATA1 rules; the direction, type, and recipient bits of bmRequestType; little-endian 2-byte fields; and the high and low bytes of wValue, read from GET_DESCRIPTOR and HID GET_REPORT.',
  },
  '08-config-walk': {
    title: 'Hands-on: walking a configuration descriptor',
    summary: 'About 20 lines of C that walk the 59-byte HID 1.11 Appendix E sample configuration by bLength and decode the configuration, interface, HID, and endpoint fields, then feed it a truncated read, a zero bLength, and an overrun, checked under ASan/UBSan. Source and tests are in videos/code/.',
  },
  '09-xhci-rings': {
    title: 'xHCI: TRB rings, doorbells, and events',
    summary: 'The Command, Transfer, and Event rings and the doorbell registers; the cycle bit of the 16-byte TRB and the Link TRB toggle; from the Port Status Change Event through Enable Slot and Address Device to reading 8 bytes of the device descriptor with Setup, Data, and Status Stage TRBs.',
  },
  '10-uvc-probe': {
    title: 'UVC probe and commit',
    summary: 'Why an isochronous video interface needs a zero-bandwidth alternate setting 0; which fields of the 48-byte probe/commit structure the host and the device fill; the request bytes of SET_CUR(PROBE), GET_CUR(PROBE), SET_CUR(COMMIT), and SET_INTERFACE; and the FID, EOF, PTS, SCR, ERR, and EOH bits of the payload header.',
  },
  '11-ble-hogp': {
    title: 'BLE HOGP: HID for Bluetooth keyboards and mice',
    summary: 'How the Report Map, Report, Protocol Mode, and Control Point characteristics of HID Service 0x1812 map to USB HID; the Report ID and type in the Report Reference descriptor; bonding and encryption, writing the CCCD, and the bytes of a Handle Value Notification; and why the host adds back the Report ID that notifications leave out.',
  },
};

export const PATH_EN = {
  s1: { title: 'Start here: what USB is', goal: 'Build the map: generations, layers, connectors, and speed names.' },
  s2: { title: 'Protocol core: packets, transfers, descriptors, enumeration', goal: 'Read an enumeration capture field by field, and compute bInterval and bandwidth.' },
  s3: { title: 'Device classes: HID / CDC / MSC / UVC / UAC', goal: 'Write a report descriptor and know which transfer and class requests each class uses.' },
  s4: { title: 'Connectors, power, and high speed: Type-C / PD / USB3 / USB4', goal: 'CC detect, PD negotiation timing, LTSSM, and USB4 tunneling.' },
  s5: { title: 'Bluetooth LE: from the link layer to HOGP', goal: 'Advertising and connections, ATT/GATT, SMP pairing, and HID over GATT.' },
  s6: { title: 'Host stacks on each platform', goal: 'Compare the USB stacks and driver models of Windows, Linux, macOS, iOS, and Android.' },
  s7: { title: 'Research: virtual USB, drivers, and firmware', goal: 'Build a device in software with Gadget, Raw Gadget, USB/IP, and simulators, and connect firmware to drivers.' },
  s8: { title: 'Spec readings and reference', goal: 'Trace each claim to a spec section or table, and use the cheat sheets as tools.' },
  s9: { title: 'Tools and analyzers: from capture to case studies', goal: 'Pick the right observation layer and follow the case patterns for enumeration, link, PD, and audio faults.' },
  s10: { title: 'Frameworks and APIs: browser, Node.js, and native stacks', goal: 'Use WebUSB, WebHID, Web Serial, node-usb, node-hid, libusb, hidapi, and OS APIs, and choose among them.' },
  s11: { title: 'USB in the AI era', goal: 'Use RAG and MCP so a model can read specs, review descriptors, and read captures, and understand USB bandwidth and power limits in AI hardware.' },
};

export const NAV_EN = {
  '分枝概览': 'Branch overview',
  '学习路线': 'Learning paths',
  'USB 整体架构图（海报 · 壁纸）': 'USB architecture posters',
  '研究路线：虚拟 USB · 驱动 · 固件': 'Research path: virtual USB, drivers, firmware',
  '知识树总图': 'Knowledge-tree map',
  '关于 USBTree': 'About USBTree',
  '如何阅读本站': 'How to read this site',
  '项目记录': 'Project notes',
  '覆盖度清单': 'Coverage list',
  '贡献指南': 'Contributing',
  '总览': 'Overview',
  '无线关联': 'Wireless',
  '站内相关': 'On this site',
  '协议分析仪与抓包': 'Protocol analyzers and captures',
  '枚举失败排查手册': 'Enumeration failure handbook',
  '抓包教学样本': 'Teaching captures',
  'usbtest 产测框架': 'usbtest production-test framework',
  'USB DevStudio': 'USB DevStudio',
  'libusb 与用户态访问': 'libusb and userspace access',
  '实战：libusb 主机程序': 'Hands-on: libusb host program',
  'WebUSB 与厂商自定义类': 'WebUSB and vendor classes',
  'macOS 与 Linux 主机开发': 'macOS and Linux host development',
  '给 AI 用（llms.txt / ai-kb）': 'For AI (llms.txt / ai-kb)',
  'ai-kb 主题知识库': 'ai-kb topic library',
  '可执行技能：抓包分析': 'Skill: capture analysis',
  '可执行技能：枚举排障': 'Skill: enumeration troubleshooting',
  '可执行技能（skills）': 'Executable skills',
  '各平台 USB 栈': 'USB stacks by platform',
  '虚拟 USB': 'Virtual USB',
  'usbsim 协议仿真器': 'usbsim protocol simulator',
  '规范可追溯知识库': 'Spec-traceable knowledge base',
  '实验室总览': 'Lab overview',
  '七个全栈实验': 'Seven full-stack labs',
  '工具链': 'Toolchain',
  '速查与参考': 'Cheat sheets and reference',
  '速查卡': 'Cheat sheets',
  '全部速查卡': 'All cheat sheets',
  '知识图谱': 'Knowledge graph',
  '术语表': 'Glossary',
  '规范索引': 'Specification index',
  '附录': 'Appendix',
  '附录概览': 'Appendix overview',
  '参考资料缓存索引': 'Cached reference index',
  '给 AI 用': 'For AI',
  'AI 接入说明': 'How to connect an AI',
  '规范级': 'Spec',
  '本分枝文档': 'Documents in this branch',
  '配套实验': 'Related labs',
  '有配套实验': 'has a lab',
  '其他': 'Other',
};

export const SHEET_EN = {
  'usb2-protocol': {
    title: 'USB 2.0 protocol cheat sheet',
    description: 'Descriptor type codes, the 11 standard requests, the bmRequestType bit fields, PID encoding, max packet size by transfer, and the bInterval conversion.',
  },
  descriptors: {
    title: 'Standard descriptor fields',
    description: 'Byte offsets, fields, and values for the device, configuration, interface, and endpoint descriptors.',
  },
  enumeration: {
    title: 'Enumeration and standard requests',
    description: 'The 8-byte Setup packet, the eleven standard requests, the full enumeration sequence, and the usual failure at each step.',
  },
  'classes-hid': {
    title: 'Class codes and HID',
    description: 'The bDeviceClass / bInterfaceClass table, HID key codes (Usage ID), and HID class requests.',
  },
  'power-pd': {
    title: 'Power and PD',
    description: 'PD fixed-voltage profiles and power, the core PD timers, and timing parameters.',
  },
  ble: {
    title: 'Bluetooth LE cheat sheet',
    description: 'Common ranges of GATT UUIDs, ATT opcodes, and LLCP opcodes.',
  },
  'speed-usb3': {
    title: 'Speed names and USB 3.x',
    description: 'USB-IF marketing name, spec name, and rate, plus USB 3.x Header Packet fields.',
  },
};

export const LAB_EN = {
  'lab1-hid-composite': 'Lab 1 · HID composite device',
  'lab2-cdc-dfu': 'Lab 2 · CDC virtual serial port + DFU',
  'lab3-msc': 'Lab 3 · MSC mass storage',
  'lab4-uvc-uac': 'Lab 4 · UVC camera + UAC microphone',
  'lab5-pd-charger': 'Lab 5 · USB PD supply (Sink/Source)',
  'lab6-ble-hid-dongle': 'Lab 6 · BLE dual-mode keyboard and mouse',
  'lab7-dock-altmode': 'Lab 7 · Type-C / USB4 dock (outline)',
  usbsim: 'usbsim · protocol simulator',
  usbtest: 'usbtest · production-test framework',
  devstudio: 'USB DevStudio · native host app',
  captures: 'Capture samples for teaching',
};
