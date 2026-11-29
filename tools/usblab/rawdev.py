#!/usr/bin/env python3
"""USBTree 故障注入设备：基于 Linux Raw Gadget（docs.kernel.org/usb/raw-gadget.html）+ dummy_hcd。
用法: rawdev.py <scenario> [seconds]
  ok            正常的全速 HID 引导鼠标（VID 1209 / PID 0001，pid.codes 测试 ID）
  short8        设备描述符声明 bMaxPacketSize0=64，但 EP0 每次只回 8 字节（模拟 EP0 FIFO 只有 8 字节）
  badmps        bMaxPacketSize0 = 7（USB 2.0 §9.6.1 只允许 8/16/32/64）
  cfgstall      GET_DESCRIPTOR(Configuration) 回 STALL
  badhid        HID 报告描述符少一个 End Collection（0xC0）
  feat_bug      带 Feature 报告（ID 5，64 字节）的设备，固件 bug：wLength != 64 就 STALL
  feat_fix      同上，修复后：wLength == 65（含报告 ID）正常接收
  bosstall      bcdUSB = 0x0210（宣称有 BOS），但 GET_DESCRIPTOR(BOS) 回 STALL
  bosok         bcdUSB = 0x0210，BOS = 头 5 字节 + USB 2.0 Extension（LPM）7 字节
"""
import fcntl, os, struct, sys, threading, time

INIT, RUN, EVENT_FETCH, EP0_WRITE, EP0_READ = 0x41015500, 0x5501, 0x80085502, 0x40085503, 0xc0085504
EP_ENABLE, EP_WRITE, EP_READ, CONFIGURE, VBUS_DRAW, EP0_STALL = 0x40095505, 0x40085507, 0xc0085508, 0x5509, 0x4004550a, 0x550c
EV_CONNECT, EV_CONTROL, EV_SUSPEND, EV_RESUME, EV_RESET, EV_DISCONNECT = 1, 2, 3, 4, 5, 6
SPEED_FULL = 2

scenario = sys.argv[1] if len(sys.argv) > 1 else 'ok'
duration = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
def log(*a): print(f'[rawdev {time.monotonic():.6f}]', *a, flush=True)

# HID 1.11 附录 B.2 引导鼠标报告描述符（50 字节）
REPORT_MOUSE = bytes.fromhex('05010902a1010901a100050919012903150025019503750181029501750581010501093009311581257f750895028106c0c0')
# 厂商自定义 Feature 报告：Report ID 5，64 字节（HID 1.11 §5.6：用了 Report ID，数据首字节就是 ID）
REPORT_FEAT = bytes.fromhex('0600ff0901a1018505' '1500' '26ff00' '7508' '9540' '0901' 'b102' 'c0')
if scenario == 'badhid':
    report = REPORT_MOUSE[:-1]               # 去掉最后一个 End Collection → 集合不平衡
elif scenario.startswith('feat'):
    report = REPORT_FEAT
else:
    report = REPORT_MOUSE

mps0 = 7 if scenario == 'badmps' else 64
bcd = 0x0210 if scenario.startswith('bos') else 0x0200
dev_desc = struct.pack('<BBHBBBBHHHBBBB', 18, 1, bcd, 0, 0, 0, mps0, 0x1209, 0x0001, 0x0100, 1, 2, 3, 1)
# BOS（USB 3.2 §9.6.2）+ USB 2.0 Extension（USB 2.0 LPM ECN，bmAttributes bit1 = LPM）
bos_desc = struct.pack('<BBHB', 5, 0x0F, 12, 1) + struct.pack('<BBBI', 7, 0x10, 0x02, 0x00000002)
hid_desc = struct.pack('<BBHBBBH', 9, 0x21, 0x0111, 0, 1, 0x22, len(report))
EP_ADDR = 0x81
ep_desc = struct.pack('<BBBBHB', 7, 5, EP_ADDR, 3, 4 if scenario.startswith('feat') else 3, 1 if not scenario.startswith('feat') else 10)
proto = 0 if scenario.startswith('feat') else 2
sub = 0 if scenario.startswith('feat') else 1
if_desc = struct.pack('<BBBBBBBBB', 9, 4, 0, 0, 1, 3, sub, proto, 0)
body = if_desc + hid_desc + ep_desc
cfg_desc = struct.pack('<BBHBBBBB', 9, 2, 9 + len(body), 1, 1, 0, 0x80, 50) + body
def sdesc(s): b = s.encode('utf-16-le'); return bytes([2 + len(b), 3]) + b
strings = {0: bytes([4, 3, 0x09, 0x04]), 1: sdesc('USBTree Lab'), 2: sdesc(f'rawdev-{scenario}'), 3: sdesc('UT0001')}

fd = os.open('/dev/raw-gadget', os.O_RDWR)
fcntl.ioctl(fd, INIT, struct.pack('128s128sB', b'dummy_udc', b'dummy_udc.0', SPEED_FULL))
fcntl.ioctl(fd, RUN, 0)
log('scenario', scenario, 'started')

def ep0_write(data):
    buf = bytearray(struct.pack('<HHI', 0, 0, len(data)) + data)
    return fcntl.ioctl(fd, EP0_WRITE, buf)
def ep0_read(n):
    buf = bytearray(struct.pack('<HHI', 0, 0, n) + bytes(n))
    r = fcntl.ioctl(fd, EP0_READ, buf)
    return bytes(buf[8:8 + r])
def stall(): fcntl.ioctl(fd, EP0_STALL, 0)

ep_handle = None
def reporter():
    seq = [(0, 10, 0), (0, 10, 0xff), (1, 0, 0), (0, 0x81 & 0xff, 0x7f), (0, 0, 0)]
    i = 0
    while True:
        b, x, y = seq[i % len(seq)]; i += 1
        data = bytes([b, x, y])
        buf = bytearray(struct.pack('<HHI', ep_handle, 0, len(data)) + data)
        try: fcntl.ioctl(fd, EP_WRITE, buf)
        except OSError as e: log('ep write', e); return
        time.sleep(0.05)

deadline = time.monotonic() + duration
while time.monotonic() < deadline:
    ev = bytearray(struct.pack('<II', 0, 8) + bytes(8))
    try: fcntl.ioctl(fd, EVENT_FETCH, ev)
    except OSError as e: log('fetch', e); break
    etype, elen = struct.unpack_from('<II', ev)
    if etype != EV_CONTROL:
        log('event', {1: 'CONNECT', 3: 'SUSPEND', 4: 'RESUME', 5: 'RESET', 6: 'DISCONNECT'}.get(etype, etype)); continue
    bmrt, breq, wval, widx, wlen = struct.unpack_from('<BBHHH', ev, 8)
    log(f'SETUP {bmrt:02x} {breq:02x} {wval:04x} {widx:04x} {wlen:04x}')
    try:
        if bmrt == 0x80 and breq == 6:              # GET_DESCRIPTOR
            t = wval >> 8
            if t == 1:
                d = dev_desc[:min(wlen, 8)] if scenario == 'short8' else dev_desc
            elif t == 2:
                if scenario == 'cfgstall': log('-> STALL config'); stall(); continue
                d = cfg_desc
            elif t == 3 and (wval & 0xff) in strings: d = strings[wval & 0xff]
            elif t == 0x0F and scenario == 'bosok': d = bos_desc
            elif t == 0x0F and scenario == 'bosstall': log('-> STALL BOS'); stall(); continue
            else: log('-> STALL (unsupported desc)'); stall(); continue
            ep0_write(d[:wlen])
        elif bmrt == 0x81 and breq == 6 and (wval >> 8) == 0x22:  # HID Report descriptor
            ep0_write(report[:wlen])
        elif bmrt == 0x00 and breq == 9:            # SET_CONFIGURATION
            if ep_handle is None and (wval & 0xff) == 1:
                ep_handle = fcntl.ioctl(fd, EP_ENABLE, bytearray(ep_desc + b'\0\0'))
                fcntl.ioctl(fd, VBUS_DRAW, 50)
                fcntl.ioctl(fd, CONFIGURE, 0)
                if not scenario.startswith('feat'): threading.Thread(target=reporter, daemon=True).start()
            ep0_read(0)
        elif bmrt == 0x21 and breq == 0x0a:         # SET_IDLE
            ep0_read(0)
        elif bmrt == 0x21 and breq == 0x09:         # SET_REPORT
            rtype, rid = wval >> 8, wval & 0xff
            if scenario == 'feat_bug' and wlen != 64:
                log(f'-> STALL SET_REPORT type={rtype} id={rid} wLength={wlen} (fw expects 64)'); stall(); continue
            data = ep0_read(wlen); log('SET_REPORT data', len(data), data[:8].hex())
        elif bmrt == 0xa1 and breq == 0x01:         # GET_REPORT
            d = bytes([5]) + bytes(range(64)); ep0_write(d[:wlen])
        elif bmrt & 0x80:
            log('-> STALL'); stall()
        else:
            if wlen: ep0_read(wlen)
            else: ep0_read(0)
    except OSError as e:
        log('ep0 error', e)
log('done')
