---
title: "Hands-on: TinyUSB Composite Device Firmware (HID Keyboard + CDC Serial)"
layer: 枝干/主机侧与实现
doc-path: 60-枝干-主机侧与实现/05-实战-TinyUSB设备固件.md
---
# Hands-on: TinyUSB Composite Device Firmware (HID Keyboard + CDC Serial)

> 🌳 Place in the knowledge tree: Trunk → Branch [Host Side and Implementation] → Leaf
> ⬆️ Parent: [03-设备端固件栈](03-设备端固件栈.md)
> Tool and cached official-documentation index: [../80-参考资料/README.md](../80-参考资料/README.md)

This article goes from zero to a working TinyUSB (Tiny USB Stack) composite device: an **HID keyboard + a CDC-ACM virtual serial port**. The main platform is the **RP2040 (Raspberry Pi Pico; the Pico SDK integrates TinyUSB)**. Differences when porting to STM32 / ESP32-S3 are called out separately. The code is a complete set you can copy into a project. The firmware stack is TinyUSB 0.17.0 (bundled with Pico SDK 2.x; for a newer version, the API in the official repository github.com/hathach/tinyusb is authoritative). Descriptor principles are in [../10-树干-USB核心/07-描述符详解.md](../10-树干-USB核心/07-描述符详解.md); the keyboard report is in [../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md](../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md); CDC is in [../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md](../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md).

<!-- overview -->
**Structure of this article (mind map)**

```mermaid
mindmap
  root(("Hands-on: TinyUSB<br/>composite device firmware"))
    Goal and project layout
    tusb_config.h: stack configuration
    usb_descriptors.c:<br/>descriptor assembly and callbacks
    main.c: the application
    Build and flash
    An RTOS skeleton
    Common problems
```

## 1. Goal and project layout

The end result: after the board is plugged into USB, the host sees both a keyboard (pressing the onboard button types `hello`) and a virtual serial port (loopback). Project layout:

```
cdc_hid_kbd/
├── CMakeLists.txt          # 构建脚本
├── pico_sdk_import.cmake   # 从 pico-sdk 仓库/external 目录复制
├── tusb_config.h           # TinyUSB 配置（栈裁剪、缓冲）
├── usb_descriptors.c       # 全部描述符 + TinyUSB 描述符回调
└── main.c                  # 应用逻辑 + 类回调（HID get/set report）
```

> Note: the official TinyUSB examples put descriptors and callbacks together in `usb_descriptors.c`. Some tutorials split them into `usb_desc.c` (descriptor data only) + `usb_descriptors.c` (callbacks). The content is equivalent.

Key design of a composite device:

| Item | Value | Why |
|---|---|---|
| Device class bDeviceClass | `0xEF / 0x02 / 0x01` (Miscellaneous/Common/IAD) | An IAD (Interface Association Descriptor) aggregates CDC's two interfaces, and this triple is required |
| Interface layout | ITF0 CDC control + ITF1 CDC data + ITF2 HID | CDC always takes two interfaces; HID takes one |
| Endpoints | EP 0x81 interrupt (notification), 0x02/0x82 bulk (CDC data), 0x83 interrupt (HID input) | 5 non-zero endpoint addresses, well under the RP2040 limit (16 in each direction) |

## 2. tusb_config.h: stack configuration

```c
/* tusb_config.h —— TinyUSB 裁剪与缓冲配置
 * 依赖：TinyUSB 0.17.x；RP2040 + Pico SDK（其他 MCU 只需改 CFG_TUSB_MCU/CFG_TUSB_OS） */
#ifndef _TUSB_CONFIG_H_
#define _TUSB_CONFIG_H_

//---- MCU 与 OS：Pico SDK 集成下也可由构建系统注入 ----
#define CFG_TUSB_MCU               OPT_MCU_RP2040
#define CFG_TUSB_OS                OPT_OS_PICO

//---- 设备栈总开关：本例只做设备（device），不开主机（host）----
#define CFG_TUD_ENABLED            1
#define CFG_TUD_MAX_SPEED          OPT_MODE_FULL_SPEED  // RP2040 仅全速（Full Speed, 12 Mbps）

//---- 端点 ----
#define CFG_TUD_ENDPOINT0_SIZE     64   // EP0 最大包：全速设备 64
// 可用端点地址数上限；老版本该宏拼写为 CFG_TUD_ENDPPOINT_MAX（以所用版本头文件为准）
#define CFG_TUD_ENDPPOINT_MAX      8    // 注意官方拼写就是双 P（ENDPPOINT），见 tusb_option.h

//---- 内存对齐（DMA 需按字对齐）----
#ifndef CFG_TUSB_MEM_SECTION
#define CFG_TUSB_MEM_SECTION
#endif
#ifndef CFG_TUSB_MEM_ALIGN
#define CFG_TUSB_MEM_ALIGN         TU_ATTR_ALIGNED(4)
#endif

//---- 类使能：只用 HID 与 CDC，其余关掉省 ROM/RAM ----
#define CFG_TUD_CDC                1
#define CFG_TUD_MSC                0
#define CFG_TUD_HID                1
#define CFG_TUD_MIDI               0
#define CFG_TUD_VENDOR             0

//---- CDC 缓冲：端点包大小与环形缓冲（Ring Buffer）----
#define CFG_TUD_CDC_EP_BUFSIZE     64   // 批量端点包大小
#define CFG_TUD_CDC_RX_BUFSIZE     256  // 设备→主机方向缓冲
#define CFG_TUD_CDC_TX_BUFSIZE     256  // 主机→设备方向缓冲
#define CFG_TUD_CDC_NOTIF_EP_BUFSIZE 8  // 通知端点（中断 IN）

//---- HID 缓冲：Boot 键盘 8 字节足够，给 64 通用 ----
#define CFG_TUD_HID_EP_BUFSIZE     64

#endif
```

The point: `CFG_TUD_ENABLED` is the master gate of the device stack. Each class driver has a count macro (`CFG_TUD_HID` is the number of HID instances; several instances are allowed). Buffer macros affect RAM use directly. Size them for the throughput you need; do not enlarge all of them by habit.

## 3. usb_descriptors.c: descriptor assembly and callbacks

Layout of the whole configuration descriptor (100 bytes). This is the core of the composite device:

| Block | Length | Contents |
|---|---|---|
| Configuration descriptor | 9 | wTotalLength=100, bNumInterfaces=3 |
| IAD | 8 | Declares "interfaces 0–1 belong to the CDC function" |
| CDC control interface | 9 | Class 0x02, with 4 functional descriptors: Header(5)+Call Mgmt(5)+ACM(4)+Union(5) |
| Notification endpoint | 7 | 0x81 interrupt IN, bInterval=1 (for a full-speed interrupt endpoint the unit is a frame = 1 ms, the value is 1–255, and the value itself is the polling period; only high-speed interrupt/isochronous endpoints are converted as 2^(bInterval−1), USB 2.0 Table 9-13) |
| CDC data interface | 9 | Class 0x0A, two bulk endpoints |
| Bulk endpoints ×2 | 14 | 0x02 OUT / 0x82 IN, 64 bytes |
| HID interface | 9 | Class 0x03, Boot keyboard |
| HID descriptor | 9 | Report descriptor length 63, EP 0x83 |
| HID endpoint | 7 | 0x83 interrupt IN, bInterval=1 |

```c
/* usb_descriptors.c —— 设备/配置/HID 报告/字符串描述符 + TinyUSB 回调
 * 依赖：TinyUSB 0.17.x；与 tusb_config.h 同一工程 */
#include "tusb.h"

/* VID/PID：仅测试用（pid.codes 测试段），量产请换成自己注册的 VID */
#define USB_VID        0xCAFE
#define USB_PID        0x4004
#define USB_BCD        0x0200   // USB 2.0；用 0x0210+ 需要 BOS 描述符配合

// 接口编号（顺序必须与配置描述符一致）
enum {
  ITF_NUM_CDC_CTRL = 0,
  ITF_NUM_CDC_DATA,
  ITF_NUM_HID,
  ITF_NUM_TOTAL
};

// 端点分配
#define EPNUM_CDC_NOTIF  0x81   // CDC 通知（中断 IN）
#define EPNUM_CDC_OUT    0x02   // CDC 数据 OUT
#define EPNUM_CDC_IN     0x82   // CDC 数据 IN
#define EPNUM_HID_IN     0x83   // HID 键盘输入（中断 IN）

// 配置描述符总长 = 各宏展开长度之和，杜绝手算错
#define CONFIG_TOTAL_LEN    (TUD_CONFIG_DESC_LEN + TUD_CDC_DESC_LEN + TUD_HID_DESC_LEN)

// 设备描述符（18 字节）
tusb_desc_device_t const desc_device = {
    .bLength            = sizeof(tusb_desc_device_t),
    .bDescriptorType    = TUSB_DESC_DEVICE,
    .bcdUSB             = USB_BCD,
    // IAD 复合设备的固定三元组，缺了主机不会按 IAD 聚合接口
    .bDeviceClass       = 0xEF,
    .bDeviceSubClass    = 0x02,
    .bDeviceProtocol    = 0x01,
    .bMaxPacketSize0    = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor           = USB_VID,
    .idProduct          = USB_PID,
    .bcdDevice          = 0x0100,
    .iManufacturer      = 0x01,
    .iProduct           = 0x02,
    .iSerialNumber      = 0x03,
    .bNumConfigurations = 0x01
};

// HID 报告描述符：标准 Boot 键盘（Input 8 字节 + Output 1 字节 LED），
// 与《HID 键盘详解》中的 Boot 键盘描述符逐字节一致
uint8_t const desc_hid_report[] = {
    TUD_HID_REPORT_DESC_KEYBOARD()
};

// 配置描述符：9 配置 + [8 IAD + CDC 双接口] + HID 接口 = 100 字节
uint8_t const desc_configuration[] = {
    // 配置描述符: 配置号1, 3个接口, 无字符串, 总长, 属性(总线供电), 100mA
    TUD_CONFIG_DESCRIPTOR(1, ITF_NUM_TOTAL, 0, CONFIG_TOTAL_LEN, 0x00, 100),

    // 接口 0+1: CDC-ACM。宏内部自动展开 IAD(8B) + 控制接口(9B) +
    // Header/CallMgmt/ACM/Union 功能描述符(19B) + 通知端点(7B) + 数据接口(9B) + 2 批量端点(14B)
    TUD_CDC_DESCRIPTOR(ITF_NUM_CDC_CTRL, 4, EPNUM_CDC_NOTIF, 8,
                       EPNUM_CDC_OUT, EPNUM_CDC_IN, 64),

    // 接口 2: HID Boot 键盘。参数: 接口号, 字符串, 子类/协议, 报告描述符长度, 端点, 包大小, 轮询间隔
    TUD_HID_DESCRIPTOR(ITF_NUM_HID, 5, HID_SUBCLASS_BOOT, HID_PROTOCOL_KEYBOARD,
                       sizeof(desc_hid_report), EPNUM_HID_IN,
                       CFG_TUD_HID_EP_BUFSIZE, 1)
};

// 字符串描述符（UTF-16 由回调转换）
char const *string_desc_arr[] = {
    (const char[]) { 0x09, 0x04 },  // 0: 语言 ID = 英语美国 0x0409
    "USBTree",                      // 1: 厂商
    "TinyUSB HID+CDC Composite",    // 2: 产品
    "20260001",                     // 3: 序列号（建议每板唯一）
    "TinyUSB CDC",                  // 4: CDC 接口
    "TinyUSB HID",                  // 5: HID 接口
};

static uint16_t desc_str[32];  // 转换缓冲：UTF-16 最多 31 字符 + 头

//---- TinyUSB 描述符回调：枚举时协议栈调用它们取描述符 ----

// 设备描述符请求（GET_DESCRIPTOR Device）
uint8_t const *tud_descriptor_device_cb(void) {
  return (uint8_t const *) &desc_device;
}

// 配置描述符请求（GET_DESCRIPTOR Configuration，index 从 0 起）
uint8_t const *tud_descriptor_configuration_cb(uint8_t index) {
  (void) index;  // 单配置，忽略
  return desc_configuration;
}

// HID 报告描述符请求（类特定请求 GET_DESCRIPTOR Report）
uint8_t const *tud_hid_report_descriptor_cb(uint8_t instance) {
  (void) instance;
  return desc_hid_report;
}

// 字符串描述符请求
uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
  (void) langid;
  uint8_t len = 0;

  if (index == 0) {
    desc_str[1] = 0x0409;           // 返回支持的语言
    len = 1;
  } else {
    if (index >= sizeof(string_desc_arr) / sizeof(string_desc_arr[0])) return NULL;
    const char *str = string_desc_arr[index];
    for (; *str && len < 31; str++) {   // ASCII 逐字节升位为 UTF-16
      desc_str[1 + len++] = (uint16_t)(*str);
    }
  }
  desc_str[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * len + 2));  // bLength 含 2 字节头
  return desc_str;
}
```

`TUD_HID_REPORT_DESC_KEYBOARD()` is TinyUSB's built-in standard Boot keyboard report-descriptor macro (63 bytes: 8 modifier bits + 1 reserved + a 6-keycode array + an LED Output report). To understand the Item encoding item by item, compare [../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md](../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md).

## 4. main.c: the application (polling skeleton)

```c
/* main.c —— 应用逻辑：按键敲 "hello" + CDC 回环透传
 * 依赖：Pico SDK 2.x（pico_stdlib / hardware_gpio）+ TinyUSB */
#include "pico/stdlib.h"
#include "hardware/gpio.h"
#include "tusb.h"

#define BUTTON_GPIO 15   // 按键接 GPIO15 与 GND 之间，内部上拉

// 'a'~'z' → HID 键码 0x04~0x1D；数字键 0x1E~0x27（键码表见《键盘详解》）
static uint8_t char_to_keycode(char c) {
  if (c >= 'a' && c <= 'z') return (uint8_t)(0x04 + (c - 'a'));
  if (c >= '1' && c <= '9') return (uint8_t)(0x1E + (c - '1'));
  if (c == '0') return 0x27;
  return 0;
}

// 敲一段文本：按下-抬起各发一帧 8 字节 Boot 键盘报告
static void send_text(const char *text) {
  for (const char *p = text; *p; p++) {
    uint8_t kc = char_to_keycode(*p);
    if (!kc) continue;

    uint8_t down[6] = { kc, 0, 0, 0, 0, 0 };
    if (!tud_hid_keyboard_report(0, 0, down)) return;   // 参数: 报告ID, 修饰键, 6键码
    while (!tud_hid_ready()) tud_task();                // 等上一帧送达

    uint8_t up[6] = { 0, 0, 0, 0, 0, 0 };
    tud_hid_keyboard_report(0, 0, up);
    while (!tud_hid_ready()) tud_task();
  }
}

static void hid_task(void) {
  static bool last = true;                 // 上拉：松开为高
  static uint32_t t_last = 0;
  bool now = gpio_get(BUTTON_GPIO);
  uint32_t now_ms = to_ms_since_boot(get_absolute_time());

  if (last && !now && (now_ms - t_last) > 200) {   // 下降沿 + 200ms 消抖
    t_last = now_ms;
    send_text("hello");
  }
  last = now;
}

// CDC 透传：主机发什么就回什么。tud_cdc_* 是 0 号实例的便捷宏
static void cdc_task(void) {
  if (tud_cdc_connected()) {               // 主机打开串口并拉起 DTR 才为真
    uint8_t buf[64];
    uint32_t n = tud_cdc_read(buf, sizeof(buf));
    if (n > 0) {
      tud_cdc_write(buf, n);
      tud_cdc_write_flush();               // 不 flush 会滞留在 TX 缓冲
    }
  }
}

int main(void) {
  stdio_init_all();                        // 仅用于 UART 日志，与 USB 无关
  gpio_init(BUTTON_GPIO);
  gpio_set_dir(BUTTON_GPIO, GPIO_IN);
  gpio_pull_up(BUTTON_GPIO);

  tud_init(0);                             // 初始化设备栈，rhport=0

  while (true) {
    tud_task();                            // USB 协议栈心跳，绝不能饿着
    cdc_task();
    hid_task();
    sleep_ms(1);
  }
  return 0;
}

//---- TinyUSB HID 类要求应用实现的两个回调（缺了直接链接失败）----
uint16_t tud_hid_get_report_cb(uint8_t instance, uint8_t report_id,
                               hid_report_type_t report_type,
                               uint8_t *buffer, uint16_t reqlen) {
  (void)instance; (void)report_id; (void)report_type; (void)buffer; (void)reqlen;
  return 0;   // 本例不支持 GET_REPORT
}

void tud_hid_set_report_cb(uint8_t instance, uint8_t report_id,
                           hid_report_type_t report_type,
                           uint8_t const *buffer, uint16_t bufsize) {
  (void)instance; (void)report_id; (void)bufsize;
  if (report_type == HID_REPORT_TYPE_OUTPUT && bufsize >= 1) {
    // 主机写 LED 状态：bit0=NumLock bit1=CapsLock bit2=ScrollLock，可驱动板上 LED
  }
}
```

## 5. Build and flash

```cmake
# CMakeLists.txt
cmake_minimum_required(VERSION 3.13)
include(pico_sdk_import.cmake)          # 从 pico-sdk/external/ 复制
project(cdc_hid_kbd C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_executable(cdc_hid_kbd main.c usb_descriptors.c)
target_include_directories(cdc_hid_kbd PRIVATE ${CMAKE_CURRENT_LIST_DIR})  # 提供 tusb_config.h
target_link_libraries(cdc_hid_kbd pico_stdlib hardware_gpio tinyusb_device)

pico_enable_stdio_usb(cdc_hid_kbd 0)    # 关闭 SDK 自带 USB stdio，避免与本设备冲突
pico_enable_stdio_uart(cdc_hid_kbd 1)
pico_add_extra_outputs(cdc_hid_kbd)
```

```bash
export PICO_SDK_PATH=~/pico-sdk
cmake -B build -S . -DPICO_BOARD=pico
cmake --build build
# 烧录：按住 BOOTSEL 插 USB → 出现 U 盘 RPI-RP2 → 拷入 build/cdc_hid_kbd.uf2
# 或使用 picotool: picotool load build/cdc_hid_kbd.uf2 -fx
```

**Porting notes**:

| Platform | Difference |
|---|---|
| STM32 (for example F072/G071) | Change `CFG_TUSB_MCU` to the matching `OPT_MCU_STM32F0/...` (the full list is in `tusb_option.h`). You must provide a 1 ms time base that drives `tud_task`. The official example `examples/device/cdc_msc_hid` can be built directly with make `BOARD=` and then trimmed |
| ESP32-S3 | Use the ESP-IDF `esp_tinyusb` component (`idf.py add-dependency "espressif/esp_tinyusb"`). `CFG_TUSB_MCU` is set automatically by the component for the chip; the application only writes descriptors and callbacks. S2/S3 share the DWC2 device driver |
| Changing speed | The RP2040 is FS only. The ESP32-S2/S3 are also FS only. An STM32 needs OTG_HS plus an external ULPI PHY to get HS |

## 6. An RTOS skeleton (FreeRTOS)

```c
/* RTOS 版骨架：USB 任务独立，应用任务另起。tusb_config.h 需:
 * #define CFG_TUSB_OS OPT_OS_FREERTOS，并保证 FreeRTOSConfig.h 在包含路径中 */
static void usb_device_task(void *arg) {
  (void)arg;
  tud_init(0);
  while (1) {
    tud_task();          // FreeRTOS 下内部阻塞在事件队列，无需额外 delay
  }
}

static void app_task(void *arg) {
  (void)arg;
  while (1) {
    cdc_task();
    hid_task();
    vTaskDelay(pdMS_TO_TICKS(1));
  }
}

int rtos_main(void) {
  xTaskCreate(usb_device_task, "usbd", 2048, NULL, 5, NULL);  // 优先级高于应用
  xTaskCreate(app_task, "app", 2048, NULL, 4, NULL);
  vTaskStartScheduler();
  return 0;
}
```

Rules: `tud_task` runs in exactly one task in the whole system. A task stack of ≥ 1.5 KB is suggested (2 KB is the safe choice for a composite device). Class callbacks run in the `tud_task` context; do not block for long inside a callback.

## 7. Common problems

| Symptom | Root cause | What to do |
|---|---|---|
| The host reports "device descriptor request failed", or `wTotalLength` in `lsusb -v` does not match reality | Configuration-descriptor `wTotalLength` ≠ the sum of the `bLength` values (the easiest mistake in a hand-written descriptor) | Always sum `TUD_CONFIG_DESC_LEN + TUD_xxx_DESC_LEN`. How to check is in [../70-枝干-调试测试与安全/01-协议分析仪与抓包.md](../70-枝干-调试测试与安全/01-协议分析仪与抓包.md) |
| Enumeration stalls halfway / enumeration succeeds but every transfer is silent | `tud_task()` is not being fed: the main loop is stuck in `while(!ready)` or a long `sleep` | Every wait loop must keep calling `tud_task()`. Do not block the main loop for more than about 1 ms at a time |
| The build reports not enough endpoints / endpoint allocation fails at runtime | `CFG_TUD_ENDPPOINT_MAX` (the official spelling has a double P) is smaller than actual use, or it exceeds the chip's endpoint count (RP2040: 16 per direction; STM32 FS: usually 8; ESP32-S2/S3: fewer) | Drop features or raise the macro. Non-zero endpoint addresses are counted separately for IN and OUT; follow the chip manual |
| The serial port will not open, and `tud_cdc_connected()` is always false | The host did not assert DTR (the serial port was not really opened), or there is no `write_flush` | Call `tud_cdc_write_flush()` first. On the host, open the port with pyserial and test again |
| The keyboard never reports | `tud_hid_keyboard_report` is called before `tud_hid_ready()`, returns false, and the report is dropped | Poll ready before sending. A new frame must wait while the previous frame is in flight |
| Windows sees the device but no serial port | A CDC functional descriptor or the IAD is missing, or the VID/PID conflicts with a driver | Expand the full `TUD_CDC_DESCRIPTOR`. In UsbTreeView, check that the interface classes are 0x02/0x0A |

## Related nodes

- [03-设备端固件栈](03-设备端固件栈.md): stack selection and the peripheral-IP overview; this article is the hands-on companion
- [04-libusb与用户态访问](04-libusb与用户态访问.md): the host program that talks to this device directly
- [../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md](../20-枝干-设备类协议/HID-人机接口设备/05-键盘详解.md): byte-by-byte comparison of the Boot protocol's 8-byte report and this example's report descriptor
- [../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md](../20-枝干-设备类协议/CDC-通信设备类/01-虚拟串口ACM.md): the protocol basis of this example's CDC dual interface and functional descriptors
- [../10-树干-USB核心/08-枚举流程与标准请求.md](../10-树干-USB核心/08-枚举流程与标准请求.md): the order in which the descriptor callbacks are called
- [第一个固件：RP2040 HID 键盘](固件开发入门/06-第一个固件-RP2040-HID键盘.md): the introductory prerequisite for this article (a single HID interface, UF2 flashing, and item-by-item verification)
