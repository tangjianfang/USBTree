---
title: "Browser Device APIs: Overview and Security Model"
layer: 枝干/框架与API
doc-path: 65-枝干-框架与API/01-浏览器设备API总览与安全模型.md
---
# Browser Device APIs: Overview and Security Model

> 🌿 Knowledge-tree location: Branch [Frameworks and APIs] → sub-branch [Browser] → overview
> ⬆️ Back: [Frameworks and APIs · Branch Index](00-索引.md)

The browser has four APIs that operate peripherals directly: **WebUSB, WebHID, Web Serial, and Web Bluetooth**. They share one design: available only in a secure context, the chooser must be triggered by a user gesture, permission is granted per device per origin, and the browser maintains a blocklist. This article covers what the four have in common. Details of each API are in [02](02-WebUSB详解.md), [03](03-WebHID详解.md), and [04](04-WebSerial与WebBluetooth.md).

## 1. Supported scope and standardization status

| API | Entry point | Device scope | Transfer capability | Specification status (checked 2026-11) |
|---|---|---|---|---|
| WebUSB | `navigator.usb` | USB devices whose interface class is not protected (typically vendor class 0xFF) | Control, interrupt, bulk, isochronous | WICG Draft Community Group Report (2026-06-05 edition); `wicg.github.io/webusb` now redirects to `usb.spec.whatwg.org` |
| WebHID | `navigator.hid` | HID devices (USB and Bluetooth HID), filtered by top-level collection | Input/output/feature reports | **WHATWG Living Standard** (`hid.spec.whatwg.org`, updated 2026-11-14) |
| Web Serial | `navigator.serial` | System serial ports, USB-to-serial adapters (CDC-ACM/bridge chips), Bluetooth RFCOMM serial ports | Byte streams (Streams API) | **WHATWG Living Standard** (`serial.spec.whatwg.org`, updated 2026-11-17) |
| Web Bluetooth | `navigator.bluetooth` | GATT services of BLE peripherals | GATT read/write/notify | Web Bluetooth CG Draft Community Group Report (2026-06-03 edition); the old address now redirects to `bluetooth.spec.whatwg.org` |

> ⚠️ In 2026 these four specifications are moving from W3C community groups to WHATWG: WebHID and Web Serial are already WHATWG Living Standards; the WHATWG addresses for WebUSB and Web Bluetooth still present CG report content. When citing, follow the status line at the top of the specification page.

### Where each browser stands

| Browser | WebUSB | WebHID | Web Serial | Web Bluetooth | Basis |
|---|---|---|---|---|---|
| Chrome / Edge / Opera (Chromium desktop) | ✅ 61+ | ✅ 89+ | ✅ 89+ | ✅ (Linux requires an experimental flag) | Chrome docs, Web Bluetooth implementation-status |
| Chrome for Android | ✅ | ❌ | ✅ Bluetooth RFCOMM since 138; wired serial since 148 (depends on the Android system serial API; the first wave is limited to some devices) | ✅ | Chrome 138 / 148 release notes, blink-dev PSA |
| Firefox | ❌ (Mozilla position: negative) | ❌ (negative) | Mozilla's position is positive, but limited to "Add-On Gated" | ❌ (negative) | mozilla/standards-positions |
| Safari / WebKit | ❌ (oppose) | ❌ (oppose) | ❌ (oppose) | ❌ (oppose) | WebKit/standards-positions |

Conclusion: **shipping a web peripheral tool to end users is equivalent to "Chromium-family browsers only."** Covering Safari/Firefox users requires a native client or Electron (which ships its own Chromium).

## 2. Architecture and implementation (Chromium)

Chromium splits device access across three processes: Blink in the renderer process holds only JS objects; the browser process does permissions and the chooser UI; a separate **Device Service** (`services/device/`) is what actually calls operating-system APIs. The three layers talk over Mojo IPC.

```mermaid
flowchart TB
    %% size: large — full architecture; splitting it would lose the cross-layer comparison
  subgraph R["Renderer process · Blink"]
    JS["Page JS<br/>navigator.usb / hid /<br/>serial / bluetooth"]
  end
  subgraph B["Browser process"]
    P["Permission context<br/>(Chooser Context:<br/>grants persisted per origin)"]
    UI["Device chooser dialog"]
    BL["Blocklist / enterprise policy<br/>(WebUsbAllowDevicesForUrls and others)"]
  end
  subgraph D["Device Service"]
    U["USB service"]
    H["HID service"]
    S["Serial service"]
  end
  subgraph OS["Operating system"]
    WIN["Windows<br/>WinUSB · HID.dll/ReadFile · COMx"]
    MAC["macOS<br/>IOKit (IOUSB/IOHIDManager)<br/>/dev/cu.*"]
    LNX["Linux/ChromeOS<br/>usbfs · hidraw · /dev/tty*<br/>(on ChromeOS<br/>permission_broker opens the node)"]
    AND["Android<br/>android.hardware.usb (WebUSB)"]
  end
  JS -->|"Mojo"| P
  P --> UI
  P --> BL
  P -->|"Mojo"| U & H & S
  U --> WIN & MAC & LNX & AND
  H --> WIN & MAC & LNX
  S --> WIN & MAC & LNX
    classDef host fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef os fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef state fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef note fill:#f3f4f6,stroke:#6b7280,color:#374151
    class P,UI,BL host
    class JS os
    class U,H,S state
    class WIN,MAC,LNX,AND note
```

Key consequences:

1. **The browser does not have its own USB driver.** On Windows, WebUSB can open only an interface already bound to WinUSB; WebHID can open only HID devices the OS HID stack has already enumerated; Web Serial can open only serial-port nodes the OS has already created. Whether a device can be reached from a web page depends first on **which driver the device is bound to on the OS side** — that is the point of the MS OS 2.0 descriptors in [article 10](10-设备端框架与WebUSB固件桥接.md).
2. **Bluetooth takes a different path**: Web Bluetooth is wrapped by `device/bluetooth/` around each platform's Bluetooth stack (the WinRT Bluetooth API on Windows, CoreBluetooth on macOS, BlueZ on Linux, BluetoothAdapter on Android), and does not go through the USB/HID services.

## 3. Permissions and security model

The four APIs follow the same set of constraints (all taken from the algorithm steps of their own specifications):

| Constraint | Specification wording / behavior | Engineering meaning |
|---|---|---|
| Secure context | The interface is marked `[SecureContext]` | Usable only under `https://` or `http://localhost` |
| User activation | `requestDevice()` / `requestPort()` require the global object to have *transient activation*, otherwise they reject with `SecurityError` | Can be called only from a click or similar event handler; cannot pop up automatically on page load |
| Chooser | The browser shows a device list and the user checks one; the page receives only the one that was selected | The page cannot enumerate "which devices are on the system" |
| Persistent grant | `getDevices()` / `getPorts()` return devices this origin has already been granted; `forget()` revokes | A later visit can reconnect without a dialog |
| Permissions policy | The policy-controlled feature names are `usb` (there is also `usb-unrestricted`), `hid`, `serial`, and `bluetooth`; the default allowlist is `'self'` | A cross-origin iframe needs an explicit `allow="hid"` or similar |
| Blocklist | WebUSB: interface-class blocklist + device blocklist; WebHID: report-level blocklist; Web Bluetooth: GATT UUID blocklist | Keyboards, mice, FIDO security keys, the HID over GATT service, and similar cannot be accessed directly from a web page |
| Worker | WebHID: DedicatedWorker, ServiceWorker, Window; WebUSB: Worker, Window; Web Serial: DedicatedWorker, Window | Send and receive can run in a Worker, but `requestDevice()` can be called only from a Window |

### Protected resources at a glance

- **WebUSB protected interface classes** (specification §6.4): 0x01 Audio, 0x03 HID, 0x08 Mass Storage, 0x09 Hub, 0x0B Smart Card, 0x0E Video, 0x10 Audio/Video, 0xE0 Wireless Controller. `claimInterface()` on these interfaces is rejected (unless the document is allowed to use the `usb-unrestricted` feature).
- **WebHID blocklist** (`hid.spec.whatwg.org/blocklist.txt`): the whole Usage Page 0xF1D0 (FIDO); Generic Desktop top-level collections Mouse(0x02), Keyboard(0x06), Keypad(0x07), and System Control(0x80); plus a few vendor-specific rules. A rule that does not specify `reportType` applies to input, output, and feature reports **in full**. Chrome's documentation also says Chrome itself maintains a separate list of "protected usages" (such as a generic keyboard or mouse); the Chromium source is authoritative.
- **Web Bluetooth GATT blocklist** (WebBluetoothCG/registries `gatt_blocklist.txt`): entire services blocked include 0x1812 (HID Service, so a web page cannot become a keylogger) and 0xFFFD (FIDO), among others; the 0x2A25 serial-number string characteristic is blocked; 0x2A02, 0x2902 (CCCD), and 0x2903 block writes only.

### Enterprise policy

Chrome enterprise policy can pre-authorize devices for a given URL and skip the chooser, for example `WebUsbAllowDevicesForUrls`, `WebHidAllowDevicesForUrls`, and `SerialAllowUsbDevicesForUrls` (the Chrome 138 release notes list serial policies such as `DefaultSerialGuardSetting`, `SerialAllowAllPortsForUrls`, `SerialAskForUrls`, and `SerialBlockedForUrls`). This fits production lines, retail, and kiosk deployments.

## 4. Platform differences

| Platform | WebUSB | WebHID | Web Serial |
|---|---|---|---|
| Windows | The interface must be bound to WinUSB (or bound automatically by an MS OS descriptor); a single function of a composite device can be too | Through the HID class driver; keyboard and mouse collections are exclusively owned by the OS | Opens `COMx` |
| macOS | An interface already claimed by a kernel driver cannot be claimed | IOHIDManager; some devices need the "Input Monitoring" privacy grant | `/dev/cu.*` |
| Linux | A udev rule is required so a normal user can read and write the usbfs node | Read/write permission on the hidraw node is required (udev rule) | The user must be in the `dialout` group or have a matching udev rule |
| ChromeOS | permission_broker opens the node on behalf of the browser | same as the cell to the left | same as the cell to the left |
| Android | ✅ (via the Android USB Host API) | ❌ | see the table above |

## 5. Electron and Chrome extensions

**Electron** ships Chromium, so all four APIs are available, but there is no browser chooser UI and the main process has to take over (Electron official documentation, *Device Access*):

- `select-hid-device` / `select-usb-device` / `select-serial-port` / `select-bluetooth-device` events on `session` (the last one is on `webContents`): the application picks the device itself and calls back `callback(deviceId)`;
- `ses.setDevicePermissionHandler(handler)`: grant known devices by default (skip `requestDevice`);
- `ses.setPermissionCheckHandler(handler)`: turn the `hid` / `usb` / `serial` permission on or off per origin;
- `ses.setUSBProtectedClassesHandler(handler)`: allow USB classes that are protected by default;
- command-line switches `disable-hid-blocklist` / `disable-usb-blocklist` / `disable-serial-blocklist`: turn off the Chromium blocklists. **This means an Electron app can access mouse/keyboard top-level collections that a web page cannot** — critical for a peripheral configuration client; see [article 12, case 7](12-实战案例-外设控制七例.md).

**Chrome extensions**: the specifications expose WebUSB and WebHID in a ServiceWorker, so a Chrome extension can do background send/receive with an already-granted device inside the extension Service Worker; the old Chrome Apps-only interfaces `chrome.usb` / `chrome.hid` were retired together with Chrome Apps, and new projects should not use them.

## 6. Limits and pitfalls

- **Compatibility**: only the Chromium family works; Safari and Firefox both explicitly oppose these APIs.
- **You cannot open "what the system already owns"**: WebUSB cannot claim an interface already bound by a kernel class driver; WebHID cannot read a collection that hits the blocklist; if a mouse's DPI configuration lives inside the Mouse collection, a web page can never get it — the firmware must put the configuration channel in **a separate top-level collection on a vendor-defined Usage Page**.
- **Permission is "per origin, per device"**: changing the domain, or the port (`localhost:3000` vs `localhost:5173` during development), requires granting again.
- **No background residency**: closing the page disconnects; a resident daemon (for example switching lighting by foreground application) still needs a native process.
- **The chooser UI cannot be customized**: you can only narrow the list with `filters`; you cannot customize the copy.

## 7. Practical code sample (example: feature detection and the common grant flow)

```html
<!-- Example: feature detection for the four APIs, plus requesting a device inside a user gesture -->
<button id="pick">Connect a device</button>
<script type="module">
const support = {
  usb: 'usb' in navigator,
  hid: 'hid' in navigator,
  serial: 'serial' in navigator,
  bluetooth: 'bluetooth' in navigator,
};
console.log('API support', support);

// On page load: only devices "granted earlier" can be obtained; no dialog appears
const known = support.hid ? await navigator.hid.getDevices() : [];
console.log('granted HID devices', known.map(d => d.productName));

document.getElementById('pick').addEventListener('click', async () => {
  // Must be called inside the click handler (transient activation)
  const [dev] = await navigator.hid.requestDevice({
    filters: [{ usagePage: 0xff00 }],   // list only devices that contain a vendor-defined collection
  });
  if (!dev) return;                      // the user cancelled
  await dev.open();
  console.log('opened', dev.productName, dev.collections);
});

navigator.hid?.addEventListener('disconnect', e => console.log('unplugged', e.device.productName));
</script>
```

## References

- WebUSB: <https://wicg.github.io/webusb/> (redirects to <https://usb.spec.whatwg.org/>); USB blocklist <https://raw.githubusercontent.com/WICG/webusb/main/blocklist.txt>
- WebHID: <https://hid.spec.whatwg.org/>; HID blocklist <https://hid.spec.whatwg.org/blocklist.txt>
- Web Serial: <https://serial.spec.whatwg.org/>
- Web Bluetooth: <https://webbluetoothcg.github.io/web-bluetooth/>; implementation status <https://github.com/WebBluetoothCG/web-bluetooth/blob/main/implementation-status.md>; GATT blocklist <https://github.com/WebBluetoothCG/registries/blob/master/gatt_blocklist.txt>
- Chrome docs: <https://developer.chrome.com/docs/capabilities/usb> · <https://developer.chrome.com/docs/capabilities/hid> · <https://developer.chrome.com/docs/capabilities/serial>
- Chrome release notes: <https://developer.chrome.com/release-notes/138> (Android Bluetooth serial) · <https://developer.chrome.com/release-notes/148> (Android Web Serial)
- Browser positions: <https://github.com/mozilla/standards-positions> · <https://github.com/WebKit/standards-positions>
- Electron device access: <https://www.electronjs.org/docs/latest/tutorial/devices>

## Related nodes

- [02-WebUSB详解](02-WebUSB详解.md) · [03-WebHID详解](03-WebHID详解.md) · [04-WebSerial与WebBluetooth](04-WebSerial与WebBluetooth.md)
- Device-side declaration: [WebUSB and vendor-defined classes](../20-枝干-设备类协议/其他设备类/06-WebUSB与厂商自定义类.md)
- Security background: [USB security and BadUSB](../70-枝干-调试测试与安全/04-USB安全与BadUSB.md)
