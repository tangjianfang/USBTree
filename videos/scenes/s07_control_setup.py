"""07 · 控制传输与 SETUP 包（USB 2.0 §8.5.3、§9.3、§9.4.3；HID 1.11 §7.2）"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from manim import *  # noqa: F401,F403
from usbstyle import *  # noqa: F401,F403

FIELDS = [("bmRequestType", 1, PURPLE), ("bRequest", 1, TEAL), ("wValue", 2, AMBER), ("wIndex", 2, BLUE), ("wLength", 2, GREEN)]


def setup_row(hexes, y=1.2, size=30):
    """8 个字节 + 下方字段名（按 USB 2.0 表 9-2 的偏移）。返回 (字节组, 字段标签组)。"""
    cells = VGroup()
    colors = []
    for _, n, c in FIELDS:
        colors += [c] * n
    for h, c in zip(hexes.split(), colors):
        cells.add(chip(h, c, size=size, mono=True, pad=0.2))
    cells.arrange(RIGHT, buff=0.14).move_to([0, y, 0])
    labs = VGroup()
    i = 0
    for name, n, c in FIELDS:
        grp = cells[i:i + n]
        lab = M(name, size=15, color=c)
        lab.next_to(grp, DOWN, buff=0.16)
        if i == 0:                       # bmRequestType 比一个字节宽：右对齐，向左伸出
            lab.align_to(grp, RIGHT)
        elif lab.width > grp.width + 0.1:
            lab.scale_to_fit_width(grp.width + 0.1)
        labs.add(lab)
        i += n
    return cells, labs


class ControlSetup(USBScene):
    TITLE = "控制传输与 SETUP 包"
    SLUG = "07-control-setup"

    def construct(self):
        self.intro("控制传输与 SETUP 包", "8 个字节逐位读：方向、类型、接收者，以及 wValue 的高低字节")

        # ── 1 三个阶段 ──
        self.chapter("三个阶段", 1)
        self.say("控制传输最多分三段：建立阶段、可选的数据阶段、状态阶段")
        stages = VGroup(
            chip("Setup 建立", PURPLE, size=24), chip("Data 数据（可选）", AMBER, size=24), chip("Status 状态", GREEN, size=24),
        ).arrange(RIGHT, buff=0.9).move_to([0, 2.1, 0])
        sarr = VGroup(*[Arrow(stages[i].get_right(), stages[i + 1].get_left(), buff=0.08, color=HAIR, stroke_width=2.5, tip_length=0.14) for i in range(2)])
        self.play(LaggedStart(*[FadeIn(s, shift=DOWN * 0.15) for s in stages], lag_ratio=0.25), FadeIn(sarr), run_time=1.4)

        def txn(parts, x, y):
            g = VGroup(*[chip(p, c, size=19, mono=True, pad=0.12) for p, c in parts]).arrange(DOWN, buff=0.1)
            return g.move_to([x, y, 0])

        read_t = T("控制读：GET_DESCRIPTOR", size=20, color=BLUE).move_to([-5.0, 0.95, 0])
        r1 = txn([("SETUP", BLUE), ("DATA0 · 8 字节", PURPLE), ("ACK", GREEN)], -2.9, 0.15)
        r2 = txn([("IN", BLUE), ("DATA1", AMBER), ("ACK", GREEN)], 0.0, 0.15)
        r3 = txn([("OUT", BLUE), ("DATA1 · 0 字节", GREEN), ("ACK", GREEN)], 2.9, 0.15)
        for g, s in zip([r1, r2, r3], stages):
            g.set_x(s.get_x())
        read_t.move_to([0, 1.3, 0]).to_edge(LEFT, buff=0.6)
        self.say("建立阶段固定是 SETUP 令牌加 8 字节的 DATA0，设备必须收下并回应答")
        self.play(FadeIn(read_t), FadeIn(r1, shift=UP * 0.15), run_time=0.8)
        note1 = T("设备不得对 SETUP 回 NAK 或 STALL（§8.4.6.4）", size=19, color=MUTED).move_to([0, -1.25, 0])
        self.play(FadeIn(note1))
        self.say("数据阶段方向一致，按端点 0 的最大包长切分，数据切换从 DATA1 开始")
        self.play(FadeIn(r2, shift=UP * 0.15), run_time=0.7)
        self.say("状态阶段换个方向，并且总用 DATA1：控制读时由主机发出零长度包")
        self.play(FadeIn(r3, shift=UP * 0.15), run_time=0.7)
        write_t = T("无数据的控制写：SET_ADDRESS", size=20, color=BLUE).move_to([-3.4, -2.0, 0])
        w = VGroup(chip("SETUP + DATA0", BLUE, size=18, mono=True), chip("IN → 设备回 DATA1 · 0 字节", GREEN, size=18)).arrange(RIGHT, buff=0.4).next_to(write_t, RIGHT, buff=0.5)
        self.say("没有数据阶段时，状态阶段是一次输入事务，设备回一个零长度包表示完成")
        self.play(FadeIn(write_t), FadeIn(w, shift=UP * 0.15), run_time=0.8)
        self.wait(1.0)
        self.clear_stage()

        # ── 2 bmRequestType ──
        self.chapter("第一个字节：bmRequestType", 2)
        self.say("第一个字节按位拆开：最高位是方向，接下来两位是类型，低五位是接收者")
        bits = VGroup(*[chip(b, c, size=30, mono=True, pad=0.2) for b, c in zip("10000000", [PURPLE] + [TEAL] * 2 + [AMBER] * 5)])
        bits.arrange(RIGHT, buff=0.12)
        bits[1:].shift(RIGHT * 0.9)      # 三组之间留出空隙，下方说明不互相压住
        bits[3:].shift(RIGHT * 0.9)
        bits.move_to([0.5, 1.75, 0])
        hx = M("0x80", size=34, color=FG).next_to(bits, LEFT, buff=0.6)
        l1 = T("D7 方向\n0 主机→设备\n1 设备→主机", size=18, color=PURPLE).next_to(bits[0], DOWN, buff=0.25)
        l2 = T("D6..5 类型\n0 标准  1 类\n2 厂商", size=18, color=TEAL).next_to(bits[1:3], DOWN, buff=0.25)
        l3 = T("D4..0 接收者\n0 设备  1 接口\n2 端点  3 其他", size=18, color=AMBER).next_to(bits[3:], DOWN, buff=0.25)
        self.play(FadeIn(hx), LaggedStart(*[FadeIn(b, shift=UP * 0.1) for b in bits], lag_ratio=0.06), run_time=1.0)
        self.play(FadeIn(l1), FadeIn(l2), FadeIn(l3), run_time=0.8)
        ex = VGroup(
            VGroup(M("0x80", size=24, color=FG), T("设备→主机 · 标准 · 设备：读描述符", size=21)).arrange(RIGHT, buff=0.4),
            VGroup(M("0x00", size=24, color=FG), T("主机→设备 · 标准 · 设备：设地址、选配置", size=21)).arrange(RIGHT, buff=0.4),
            VGroup(M("0xA1", size=24, color=FG), T("设备→主机 · 类 · 接口：HID 读报告", size=21)).arrange(RIGHT, buff=0.4),
            VGroup(M("0x21", size=24, color=FG), T("主机→设备 · 类 · 接口：HID 设置空闲率", size=21)).arrange(RIGHT, buff=0.4),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([0, -1.55, 0])
        self.say("0x80 表示设备到主机、标准请求、发给设备；读描述符都用它")
        self.play(FadeIn(ex[0], shift=RIGHT * 0.15))
        self.play(FadeIn(ex[1], shift=RIGHT * 0.15))
        self.say("类请求把类型改成一，接收者通常是接口：所以 HID 请求是 A1 或 21")
        self.play(FadeIn(ex[2], shift=RIGHT * 0.15))
        self.play(FadeIn(ex[3], shift=RIGHT * 0.15))
        self.wait(1.0)
        self.clear_stage()

        # ── 3 小端与 wValue ──
        self.chapter("小端：低字节在前", 3)
        cells, labs = setup_row("80 06 00 01 00 00 12 00", y=1.7)
        self.say("读设备描述符的 8 个字节是：80 06 00 01 00 00 12 00")
        self.play(LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in cells], lag_ratio=0.08), run_time=1.2)
        self.play(FadeIn(labs), run_time=0.6)
        self.say("后三个字段各占两个字节，在线上按小端排列：低字节在前，高字节在后")
        lo = T("低字节", size=18, color=AMBER).next_to(cells[2], UP, buff=0.18)
        hi = T("高字节", size=18, color=AMBER).next_to(cells[3], UP, buff=0.18)
        self.play(FadeIn(lo), FadeIn(hi), Indicate(cells[2:4], color=AMBER))
        wv = VGroup(M("wValue = 0x0100", size=28, color=AMBER),
                    T("高字节 0x01 = 描述符类型（设备）", size=22, color=FG),
                    T("低字节 0x00 = 描述符索引", size=22, color=FG)).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([-3.2, -1.2, 0])
        self.say("所以 wValue 是 0x0100：高字节是描述符类型，低字节是索引")
        self.play(FadeIn(wv, shift=UP * 0.15), run_time=0.9)
        wl = VGroup(M("wLength = 0x0012 = 18", size=28, color=GREEN),
                    T("描述符比 wLength 短：设备发短包提前结束", size=22, color=FG),
                    T("描述符更长：只返回前 wLength 字节", size=22, color=FG)).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([3.3, -1.2, 0])
        self.say("wLength 是 18 字节；描述符更短时，设备用短包提前结束数据阶段")
        self.play(FadeIn(wl, shift=UP * 0.15), run_time=0.9)
        self.wait(1.2)
        self.clear_stage()

        # ── 4 类请求：HID GET_REPORT ──
        self.chapter("类请求实例：HID 读报告", 4)
        cells, labs = setup_row("A1 01 00 01 00 00 08 00", y=1.7)
        self.say("类请求套用同一个格式。这是 HID 的读报告请求：A1 01 00 01 00 00 08 00")
        self.play(LaggedStart(*[FadeIn(c, shift=DOWN * 0.15) for c in cells], lag_ratio=0.08), run_time=1.2)
        self.play(FadeIn(labs), run_time=0.6)
        rows = VGroup(
            T("bRequest 0x01 = GET_REPORT（HID 1.11 §7.2）", size=21, color=TEAL),
            T("wValue 0x0100：高字节 01 = 报告类型「输入」，低字节 00 = 报告 ID", size=21, color=AMBER),
            T("wIndex 0x0000 = 接口号 0　·　wLength 0x0008 = 要 8 字节", size=21, color=BLUE),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.24).move_to([0, -0.55, 0])
        self.say("线上的 00 01 组成 0x0100：高字节 01 是输入报告，低字节 00 是报告编号")
        self.play(FadeIn(rows[0]), FadeIn(rows[1]), run_time=0.8)
        self.say("wIndex 放接口号 0，要读 8 个字节；报告类型 2 是输出，3 是特征")
        self.play(FadeIn(rows[2]), run_time=0.6)
        warn = VGroup(
            T("✗ 常见误读：把报告类型当成低字节", size=22, color=RED),
            T("✓ 规范原文：Report Type in the high byte, Report ID in the low byte", size=20, color=GREEN),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.18).move_to([0, -2.25, 0])
        self.say("最常见的错误是把高低字节读反；规范写得很清楚，类型在高字节")
        self.play(FadeIn(warn[0], shift=UP * 0.1))
        self.play(FadeIn(warn[1], shift=UP * 0.1))
        self.wait(1.2)
        self.clear_stage()

        # ── 5 小结 ──
        self.chapter("小结", 5)
        sm = VGroup(
            T("① 三段：建立（DATA0）→ 数据（从 DATA1 起）→ 状态（反向，DATA1）", size=23),
            T("② 第一个字节：方向 1 位 + 类型 2 位 + 接收者 5 位", size=23),
            T("③ 两字节字段按小端上线：先低字节，再高字节", size=23),
            T("④ wValue 的高字节放「类型」，低字节放「索引 / ID」", size=23, color=TEAL),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.32).move_to([0, 0.2, 0])
        self.say("记住四条，任何控制请求的八个字节都能手工读出来")
        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.15) for s in sm], lag_ratio=0.25), run_time=2.0)
        self.wait(2.0)

        self.outro([
            "USB 2.0 §8.4.6.4（SETUP 不得 NAK / STALL）、§8.5.3 图 8-37（三阶段与 DATA0/DATA1）、§8.5.3.1 表 8-7（状态阶段）",
            "USB 2.0 §9.3 表 9-2（Setup 数据格式）、§9.4.3（GET_DESCRIPTOR：wValue 高字节类型、低字节索引；短包）",
            "USB 2.0 §8.1（多字节字段小端，低字节先发）",
            "HID 1.11 §7.2、§7.2.1（GET_REPORT：wValue 高字节报告类型、低字节报告 ID）、§7.2.4（SET_IDLE）",
        ], page="usbtree.gumuhub.com/10-树干-USB核心/08-枚举流程与标准请求/")
