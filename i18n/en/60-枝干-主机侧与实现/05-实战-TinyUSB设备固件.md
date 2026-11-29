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
├── CMakeLists.txt          # build script
├── pico_sdk_import.cmake   # copied from the pico-sdk repository's external/ directory
├── tusb_config.h           # TinyUSB configuration (stack trim, buffers)
├── usb_descriptors.c       # all descriptors + TinyUSB descriptor callbacks
└── main.c                  # application logic + class callbacks (HID get/set report)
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
/* tusb_config.h — TinyUSB trim and buffer configuration
 * Depends on: TinyUSB 0.17.x; RP2040 + Pico SDK (other MCUs only need CFG_TUSB_MCU/CFG_TUSB_OS changed) */
#ifndef _TUSB_CONFIG_H_
#define _TUSB_CONFIG_H_

//---- MCU and OS: under the Pico SDK integration the build system may inject these too ----
#define CFG_TUSB_MCU               OPT_MCU_RP2040
#define CFG_TUSB_OS                OPT_OS_PICO

//---- device-stack master switch: this example is device-only and does not enable host----
#define CFG_TUD_ENABLED            1
#define CFG_TUD_MAX_SPEED          OPT_MODE_FULL_SPEED  // RP2040 is full speed only (Full Speed, 12 Mbps)

//---- endpoints ----
#define CFG_TUD_ENDPOINT0_SIZE     64   // EP0 max packet: 64 for a full-speed device
// upper bound on usable endpoint addresses; older versions spell this macro CFG_TUD_ENDPPOINT_MAX (the header of the version in use is authoritative)
#define CFG_TUD_ENDPPOINT_MAX      8    // note: the official spelling really is a double P (ENDPPOINT); see tusb_option.h

//---- memory alignment (DMA needs word alignment)----
#ifndef CFG_TUSB_MEM_SECTION
#define CFG_TUSB_MEM_SECTION
#endif
#ifndef CFG_TUSB_MEM_ALIGN
#define CFG_TUSB_MEM_ALIGN         TU_ATTR_ALIGNED(4)
#endif

//---- class enables: only HID and CDC; the rest are off to save ROM/RAM ----
#define CFG_TUD_CDC                1
#define CFG_TUD_MSC                0
#define CFG_TUD_HID                1
#define CFG_TUD_MIDI               0
#define CFG_TUD_VENDOR             0

//---- CDC buffers: endpoint packet size and ring buffers----
#define CFG_TUD_CDC_EP_BUFSIZE     64   // bulk endpoint packet size
#define CFG_TUD_CDC_RX_BUFSIZE     256  // device→host direction buffer
#define CFG_TUD_CDC_TX_BUFSIZE     256  // host→device direction buffer
#define CFG_TUD_CDC_NOTIF_EP_BUFSIZE 8  // notification endpoint (interrupt IN)

//---- HID buffer: 8 bytes is enough for a Boot keyboard; 64 is for general use ----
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
/* usb_descriptors.c — device/configuration/HID report/string descriptors + TinyUSB callbacks
 * Depends on: TinyUSB 0.17.x; same project as tusb_config.h */
#include "tusb.h"

/* VID/PID: for testing only (the pid.codes test range); use your own registered VID in production */
#define USB_VID        0xCAFE
#define USB_PID        0x4004
#define USB_BCD        0x0200   // USB 2.0; 0x0210 or above needs a BOS descriptor as well

// interface numbers (order must match the configuration descriptor)
enum {
  ITF_NUM_CDC_CTRL = 0,
  ITF_NUM_CDC_DATA,
  ITF_NUM_HID,
  ITF_NUM_TOTAL
};

// endpoint assignment
#define EPNUM_CDC_NOTIF  0x81   // CDC notification (interrupt IN)
#define EPNUM_CDC_OUT    0x02   // CDC data OUT
#define EPNUM_CDC_IN     0x82   // CDC data IN
#define EPNUM_HID_IN     0x83   // HID keyboard input (interrupt IN)

// configuration-descriptor total length = sum of each macro's expanded length, so it cannot be miscounted by hand
#define CONFIG_TOTAL_LEN    (TUD_CONFIG_DESC_LEN + TUD_CDC_DESC_LEN + TUD_HID_DESC_LEN)

// device descriptor (18 bytes)
tusb_desc_device_t const desc_device = {
    .bLength            = sizeof(tusb_desc_device_t),
    .bDescriptorType    = TUSB_DESC_DEVICE,
    .bcdUSB             = USB_BCD,
    // fixed triple for an IAD composite device; without it the host will not group interfaces by IAD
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

// HID report descriptor: standard Boot keyboard (8-byte Input + 1-byte LED Output),
// byte-for-byte the same as the Boot keyboard descriptor in HID Keyboard in Detail
uint8_t const desc_hid_report[] = {
    TUD_HID_REPORT_DESC_KEYBOARD()
};

// configuration descriptor: 9 configuration + [8 IAD + CDC dual interface] + HID interface = 100 bytes
uint8_t const desc_configuration[] = {
    // configuration descriptor: config number 1, 3 interfaces, no string, total length, attributes (bus powered), 100 mA
    TUD_CONFIG_DESCRIPTOR(1, ITF_NUM_TOTAL, 0, CONFIG_TOTAL_LEN, 0x00, 100),

    // interfaces 0+1: CDC-ACM. The macro expands IAD (8 B) + control interface (9 B) +
    // Header/CallMgmt/ACM/Union functional descriptors (19 B) + notification endpoint (7 B) + data interface (9 B) + 2 bulk endpoints (14 B)
    TUD_CDC_DESCRIPTOR(ITF_NUM_CDC_CTRL, 4, EPNUM_CDC_NOTIF, 8,
                       EPNUM_CDC_OUT, EPNUM_CDC_IN, 64),

    // interface 2: HID Boot keyboard. Parameters: interface number, string, subclass/protocol, report-descriptor length, endpoint, packet size, polling interval
    TUD_HID_DESCRIPTOR(ITF_NUM_HID, 5, HID_SUBCLASS_BOOT, HID_PROTOCOL_KEYBOARD,
                       sizeof(desc_hid_report), EPNUM_HID_IN,
                       CFG_TUD_HID_EP_BUFSIZE, 1)
};

// string descriptors (the callback converts them to UTF-16)
char const *string_desc_arr[] = {
    (const char[]) { 0x09, 0x04 },  // 0: language ID = English (United States) 0x0409
    "USBTree",                      // 1: manufacturer
    "TinyUSB HID+CDC Composite",    // 2: product
    "20260001",                     // 3: serial number (unique per board is recommended)
    "TinyUSB CDC",                  // 4: CDC interface
    "TinyUSB HID",                  // 5: HID interface
};

static uint16_t desc_str[32];  // conversion buffer: UTF-16, at most 31 characters + header

//---- TinyUSB descriptor callbacks: the stack calls these during enumeration to fetch descriptors ----

// device-descriptor request (GET_DESCRIPTOR Device)
uint8_t const *tud_descriptor_device_cb(void) {
  return (uint8_t const *) &desc_device;
}

// configuration-descriptor request (GET_DESCRIPTOR Configuration; index starts at 0)
uint8_t const *tud_descriptor_configuration_cb(uint8_t index) {
  (void) index;  // single configuration, ignored
  return desc_configuration;
}

// HID report-descriptor request (class-specific GET_DESCRIPTOR Report)
uint8_t const *tud_hid_report_descriptor_cb(uint8_t instance) {
  (void) instance;
  return desc_hid_report;
}

// string-descriptor request
uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
  (void) langid;
  uint8_t len = 0;

  if (index == 0) {
    desc_str[1] = 0x0409;           // return the supported language
    len = 1;
  } else {
    if (index >= sizeof(string_desc_arr) / sizeof(string_desc_arr[0])) return NULL;
    const char *str = string_desc_arr[index];
    for (; *str && len < 31; str++) {   // promote ASCII one byte at a time to UTF-16
      desc_str[1 + len++] = (uint16_t)(*str);
    }
  }
  desc_str[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * len + 2));  // bLength includes the 2-byte header
  return desc_str;
}
```

`TUD_HID_REPORT_DESC_KEYBOARD()` is TinyUSB's built-in standard Boot keyboard report-descriptor macro (63 bytes: 8 modifier bits + 1 reserved + a 6-keycode array + an LED Output report). To understand the Item encoding item by item, compare [../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md](../20-枝干-设备类协议/HID-人机接口设备/02-报告描述符与Item编码.md).

## 4. main.c: the application (polling skeleton)

```c
/* main.c — application logic: the button types "hello" + CDC loopback
 * Depends on: Pico SDK 2.x (pico_stdlib / hardware_gpio) + TinyUSB */
#include "pico/stdlib.h"
#include "hardware/gpio.h"
#include "tusb.h"

#define BUTTON_GPIO 15   // button between GPIO15 and GND, internal pull-up

// 'a'–'z' → HID keycodes 0x04–0x1D; digit keys 0x1E–0x27 (keycode table is in HID Keyboard in Detail)
static uint8_t char_to_keycode(char c) {
  if (c >= 'a' && c <= 'z') return (uint8_t)(0x04 + (c - 'a'));
  if (c >= '1' && c <= '9') return (uint8_t)(0x1E + (c - '1'));
  if (c == '0') return 0x27;
  return 0;
}

// type a string: press and release each send one 8-byte Boot keyboard report
static void send_text(const char *text) {
  for (const char *p = text; *p; p++) {
    uint8_t kc = char_to_keycode(*p);
    if (!kc) continue;

    uint8_t down[6] = { kc, 0, 0, 0, 0, 0 };
    if (!tud_hid_keyboard_report(0, 0, down)) return;   // parameters: report ID, modifiers, 6 keycodes
    while (!tud_hid_ready()) tud_task();                // wait until the previous report is delivered

    uint8_t up[6] = { 0, 0, 0, 0, 0, 0 };
    tud_hid_keyboard_report(0, 0, up);
    while (!tud_hid_ready()) tud_task();
  }
}

static void hid_task(void) {
  static bool last = true;                 // pull-up: released reads high
  static uint32_t t_last = 0;
  bool now = gpio_get(BUTTON_GPIO);
  uint32_t now_ms = to_ms_since_boot(get_absolute_time());

  if (last && !now && (now_ms - t_last) > 200) {   // falling edge + 200 ms debounce
    t_last = now_ms;
    send_text("hello");
  }
  last = now;
}

// CDC loopback: echo whatever the host sends. tud_cdc_* are convenience macros for instance 0
static void cdc_task(void) {
  if (tud_cdc_connected()) {               // true only after the host opens the port and asserts DTR
    uint8_t buf[64];
    uint32_t n = tud_cdc_read(buf, sizeof(buf));
    if (n > 0) {
      tud_cdc_write(buf, n);
      tud_cdc_write_flush();               // without flush it stays in the TX buffer
    }
  }
}

int main(void) {
  stdio_init_all();                        // UART logs only; unrelated to USB
  gpio_init(BUTTON_GPIO);
  gpio_set_dir(BUTTON_GPIO, GPIO_IN);
  gpio_pull_up(BUTTON_GPIO);

  tud_init(0);                             // initialize the device stack, rhport=0

  while (true) {
    tud_task();                            // USB stack heartbeat; it must never be starved
    cdc_task();
    hid_task();
    sleep_ms(1);
  }
  return 0;
}

//---- the two callbacks the TinyUSB HID class requires (missing them fails the link)----
uint16_t tud_hid_get_report_cb(uint8_t instance, uint8_t report_id,
                               hid_report_type_t report_type,
                               uint8_t *buffer, uint16_t reqlen) {
  (void)instance; (void)report_id; (void)report_type; (void)buffer; (void)reqlen;
  return 0;   // this example does not support GET_REPORT
}

void tud_hid_set_report_cb(uint8_t instance, uint8_t report_id,
                           hid_report_type_t report_type,
                           uint8_t const *buffer, uint16_t bufsize) {
  (void)instance; (void)report_id; (void)bufsize;
  if (report_type == HID_REPORT_TYPE_OUTPUT && bufsize >= 1) {
    // host writes LED state: bit0=NumLock bit1=CapsLock bit2=ScrollLock; can drive the onboard LED
  }
}
```

## 5. Build and flash

```cmake
# CMakeLists.txt
cmake_minimum_required(VERSION 3.13)
include(pico_sdk_import.cmake)          # copied from pico-sdk/external/
project(cdc_hid_kbd C CXX ASM)
set(CMAKE_C_STANDARD 11)
pico_sdk_init()

add_executable(cdc_hid_kbd main.c usb_descriptors.c)
target_include_directories(cdc_hid_kbd PRIVATE ${CMAKE_CURRENT_LIST_DIR})  # provides tusb_config.h
target_link_libraries(cdc_hid_kbd pico_stdlib hardware_gpio tinyusb_device)

pico_enable_stdio_usb(cdc_hid_kbd 0)    # turn off the SDK's built-in USB stdio so it does not conflict with this device
pico_enable_stdio_uart(cdc_hid_kbd 1)
pico_add_extra_outputs(cdc_hid_kbd)
```

```bash
export PICO_SDK_PATH=~/pico-sdk
cmake -B build -S . -DPICO_BOARD=pico
cmake --build build
# flash: hold BOOTSEL and plug in USB → the RPI-RP2 drive appears → copy in build/cdc_hid_kbd.uf2
# or use picotool: picotool load build/cdc_hid_kbd.uf2 -fx
```

**Porting notes**:

| Platform | Difference |
|---|---|
| STM32 (for example F072/G071) | Change `CFG_TUSB_MCU` to the matching `OPT_MCU_STM32F0/...` (the full list is in `tusb_option.h`). You must provide a 1 ms time base that drives `tud_task`. The official example `examples/device/cdc_msc_hid` can be built directly with make `BOARD=` and then trimmed |
| ESP32-S3 | Use the ESP-IDF `esp_tinyusb` component (`idf.py add-dependency "espressif/esp_tinyusb"`). `CFG_TUSB_MCU` is set automatically by the component for the chip; the application only writes descriptors and callbacks. S2/S3 share the DWC2 device driver |
| Changing speed | The RP2040 is FS only. The ESP32-S2/S3 are also FS only. An STM32 needs OTG_HS plus an external ULPI PHY to get HS |

## 6. An RTOS skeleton (FreeRTOS)

```c
/* RTOS skeleton: the USB task stands alone and the application task is separate. tusb_config.h needs:
 * #define CFG_TUSB_OS OPT_OS_FREERTOS, and FreeRTOSConfig.h must be on the include path */
static void usb_device_task(void *arg) {
  (void)arg;
  tud_init(0);
  while (1) {
    tud_task();          // under FreeRTOS this blocks internally on the event queue; no extra delay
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
  xTaskCreate(usb_device_task, "usbd", 2048, NULL, 5, NULL);  // priority higher than the application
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
- [First Firmware: an RP2040 HID Keyboard](固件开发入门/06-第一个固件-RP2040-HID键盘.md): the introductory prerequisite for this article (a single HID interface, UF2 flashing, and item-by-item verification)
