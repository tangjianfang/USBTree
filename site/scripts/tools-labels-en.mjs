// English labels for the tools hub. Keys match site/src/data/tools/_schema.yaml.
// Per-tool English prose lives in site/src/data/tools/_en.yaml. These labels are the shared facet names.
export const LABEL_EN = {
  category: { sw: 'Software', hw: 'Hardware' },
  type: { official: 'Official', 'open-source': 'Open source', commercial: 'Commercial', freeware: 'Freeware', 'self-developed': 'In-house' },
  group: {
    diag: 'System diagnostics and enumeration',
    capture: 'Capture',
    analyze: 'Protocol and descriptor analysis',
    compliance: 'Compliance and certification',
    host: 'Host-side libraries',
    firmware: 'Device stacks and firmware',
    emulate: 'Emulation, virtualization, and fuzzing',
    analyzer: 'Protocol analyzers and sniffers',
    power: 'Type-C / PD and power',
    board: 'Development boards',
    self: 'In-house tools',
  },
  platforms: { windows: 'Windows', linux: 'Linux', macos: 'macOS', android: 'Android', web: 'Browser', embedded: 'MCU / embedded', hardware: 'Standalone hardware' },
  price: { free: 'Free', low: 'Low', mid: 'Mid', high: 'High', quote: 'Quote' },
  protocols: { usb2: 'USB 2.0', usb3: 'USB 3.x', usb4: 'USB4', tbt: 'Thunderbolt', typec: 'Type-C', pd: 'USB PD', hid: 'HID', uvc: 'UVC', uac: 'UAC', msc: 'MSC', cdc: 'CDC', dfu: 'DFU', ble: 'BLE', bt: 'Classic Bluetooth' },
  use_cases: {
    enumerate: 'Enumeration / device info', descriptor: 'Descriptors', capture: 'Capture', analyze: 'Protocol analysis',
    compliance: 'Compliance test', electrical: 'Electrical / signal', power: 'Power measurement', fuzz: 'Fuzzing',
    emulate: 'Device emulation', firmware: 'Firmware', 'host-dev': 'Host software',
  },
  lifecycle: { active: 'Active', slow: 'Slow updates', unmaintained: 'Mostly unmaintained', deprecated: 'Deprecated by the vendor', eol: 'End of life' },
  verify_status: { ok: 'Verified', '待核实': 'To be verified' },
};
