/* walk_config.c · 按 bLength 遍历 USB 配置描述符（视频 08-config-walk 的源码，画面里显示的就是本文件）
 *
 * 输入：GET_DESCRIPTOR(配置) 返回的完整字节（wTotalLength 字节）。
 * 规则：USB 2.0 §9.5——下一个描述符按“返回的 bLength”定位，不按预期长度；
 *       类 / 厂商描述符交错在它所扩展的标准描述符后面（HID 描述符跟在接口描述符后）。
 * 编译：cc -std=c99 -Wall -Wextra -O2 walk_config.c -o walk_config
 * 运行：./walk_config            （解析内置的 HID 1.11 附录 E.2–E.9 示例）
 *       ./walk_config file.bin   （解析自己抓到的配置描述符）
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

/* HID 1.11 附录 E.2–E.9：配置 + 键盘接口/HID/端点 + 鼠标接口/HID/端点，共 0x3B = 59 字节 */
static const uint8_t SAMPLE[] = {
    0x09, 0x02, 0x3B, 0x00, 0x02, 0x01, 0x00, 0xA0, 0x32, /* 配置   E.2 */
    0x09, 0x04, 0x00, 0x00, 0x01, 0x03, 0x01, 0x01, 0x00, /* 接口 0 E.3 键盘 */
    0x09, 0x21, 0x01, 0x01, 0x00, 0x01, 0x22, 0x3F, 0x00, /* HID    E.4 */
    0x07, 0x05, 0x81, 0x03, 0x08, 0x00, 0x0A,             /* 端点   E.5 */
    0x09, 0x04, 0x01, 0x00, 0x01, 0x03, 0x01, 0x02, 0x00, /* 接口 1 E.7 鼠标 */
    0x09, 0x21, 0x01, 0x01, 0x00, 0x01, 0x22, 0x32, 0x00, /* HID    E.8 */
    0x07, 0x05, 0x82, 0x03, 0x08, 0x00, 0x0A,             /* 端点   E.9 */
};

static unsigned le16(const uint8_t *p) { return p[0] | (p[1] << 8); } /* 多字节字段小端 */

static const char *XFER[4] = {"控制", "同步", "批量", "中断"};  /* bmAttributes 低 2 位 */

/* >>> walk */
int walk(const uint8_t *buf, size_t len) {
    if (len < 9 || buf[1] != 0x02) return -1;         /* 必须以配置描述符开头 */
    size_t total = le16(buf + 2);                      /* wTotalLength */
    if (total > len) return -2;                        /* 只读到一部分：按总长再读 */
    for (size_t off = 0; off < total; ) {
        uint8_t blen = buf[off], type = buf[off + 1];
        if (blen < 2 || off + blen > total) return -3; /* 坏长度：停下，别越界 */
        const uint8_t *d = buf + off;
        switch (type) {
        case 0x02: printf("配置  %u 个接口  值=%u  %u mA\n", d[4], d[5], d[8] * 2); break;
        case 0x04: printf("  接口 %u  类=%02X 子类=%02X 协议=%02X\n", d[2], d[5], d[6], d[7]); break;
        case 0x21: printf("    HID  报告描述符 %u 字节\n", le16(d + 7)); break;
        case 0x05: printf("    端点 %02X  %s  包长 %u  间隔 %u\n",
                          d[2], XFER[d[3] & 3], le16(d + 4), d[6]); break;
        default:   printf("    其他 类型=%02X 长度=%u（跳过）\n", type, blen);
        }
        off += blen;                                   /* 关键：按返回的 bLength 前进 */
    }
    return 0;
}
/* <<< walk */

int main(int argc, char **argv) {
    static uint8_t buf[65535];
    size_t len = sizeof SAMPLE;
    const uint8_t *p = SAMPLE;
    if (argc > 1) {
        FILE *f = fopen(argv[1], "rb");
        if (!f) { perror(argv[1]); return 1; }
        len = fread(buf, 1, sizeof buf, f);
        fclose(f);
        p = buf;
    }
    int r = walk(p, len);
    if (r) fprintf(stderr, "解析失败：%d\n", r);
    return r ? 2 : 0;
}
