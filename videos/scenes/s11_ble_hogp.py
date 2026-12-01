"""11 · BLE HOGP：HID 报告怎么走 GATT（HIDS 1.1 §2；HOGP 1.1 §4.8.1、§7；Core 6.0 Vol 3 Part F §3.4.7.1、Part G §3.3.3.3 / §5.2.1）"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from manim import *  # noqa: F401,F403
from usbstyle import *  # noqa: F401,F403


class BleHogp(USBScene):
    TITLE = "BLE HOGP：蓝牙键鼠的 HID"
    SLUG = "11-ble-hogp"

    def construct(self):
        self.intro("BLE HOGP：蓝牙键鼠的 HID", "同一份报告描述符，从 USB 端点搬到 GATT 特征")

        # ── 1 映射 ──
        self.chapter("USB HID → HID 服务", 1)
        self.say("蓝牙键鼠没有 USB 端点，HID 那一套被搬到了 GATT 服务的特征上")
        usb = VGroup(T("USB HID", size=24, color=BLUE, weight="BOLD"),
                     *[T(s, size=20) for s in ["报告描述符（GET_DESCRIPTOR 0x22）", "中断 IN：输入报告", "GET_REPORT / SET_REPORT", "SET_PROTOCOL：启动 / 报告协议", "总线挂起 / 恢复"]]
                     ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([-3.6, 0.3, 0])
        ble = VGroup(T("HID 服务 0x1812", size=24, color=TEAL, weight="BOLD"),
                     *[M(s, size=19, color=FG) for s in ["报告映射 Report Map 0x2A4B", "报告 Report 0x2A4D：通知", "报告 Report 0x2A4D：读 / 写", "协议模式 Protocol Mode 0x2A4E", "控制点 HID Control Point 0x2A4C"]]
                     ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([3.4, 0.3, 0])
        for a, b in zip(usb[1:], ble[1:]):
            b.set_y(a.get_y())
        arrows = VGroup(*[Arrow(a.get_right(), [ble.get_left()[0], a.get_y(), 0], buff=0.15, color=HAIR, stroke_width=2, tip_length=0.12) for a in usb[1:]])
        self.play(FadeIn(usb[0]), FadeIn(ble[0]))
        self.say("服务编号是 0x1812；报告描述符原封不动，放进报告映射特征里")
        self.play(FadeIn(usb[1]), GrowArrow(arrows[0]), FadeIn(ble[1]))
        self.say("USB 的中断输入，变成报告特征的通知；读报告和设置报告，变成读和写")
        self.play(FadeIn(usb[2]), GrowArrow(arrows[1]), FadeIn(ble[2]))
        self.play(FadeIn(usb[3]), GrowArrow(arrows[2]), FadeIn(ble[3]))
        self.say("协议模式特征切换启动协议和报告协议；控制点特征告诉设备主机要挂起还是恢复")
        self.play(FadeIn(usb[4]), GrowArrow(arrows[3]), FadeIn(ble[4]))
        self.play(FadeIn(usb[5]), GrowArrow(arrows[4]), FadeIn(ble[5]))
        foot = T("协议模式：0 = 启动协议，1 = 报告协议（默认）　·　控制点：0 = 挂起，1 = 退出挂起", size=19, color=MUTED).move_to([0, -2.6, 0])
        self.play(FadeIn(foot))
        self.wait(1.0)
        self.clear_stage()

        # ── 2 报告引用 ──
        self.chapter("报告引用描述符", 2)
        self.say("USB 用报告编号区分报告；蓝牙则给每个报告特征单独挂一个报告引用描述符")
        tree = VGroup(
            chip("报告特征 0x2A4D · 值 = 报告数据", TEAL, size=21),
            chip("客户端特征配置 0x2902 · 只有输入报告才有", BLUE, size=19),
            chip("报告引用 0x2908 · 2 字节：报告 ID + 报告类型", AMBER, size=19),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.28).move_to([-1.8, 1.3, 0])
        tree[1:].shift(RIGHT * 0.8)
        lines = VGroup(*[Line(tree[0].get_left() + RIGHT * 0.3 + DOWN * 0.25, [tree[0].get_left()[0] + 0.3, t.get_y(), 0], color=HAIR, stroke_width=2) for t in tree[1:]])
        self.play(FadeIn(tree[0]), run_time=0.6)
        self.play(FadeIn(tree[1:], shift=RIGHT * 0.1), Create(lines), run_time=0.8)
        rr = VGroup(chip("00", AMBER, size=26, mono=True), chip("01", AMBER, size=26, mono=True)).arrange(RIGHT, buff=0.15).move_to([-1.0, -0.6, 0])
        rl = VGroup(T("报告 ID", size=18, color=MUTED).next_to(rr[0], DOWN, buff=0.12), T("类型", size=18, color=MUTED).next_to(rr[1], DOWN, buff=0.12))
        types = T("报告类型：1 输入 · 2 输出 · 3 特征（0 禁用）", size=20, color=FG).next_to(rr, RIGHT, buff=0.6)
        self.say("两个字节：报告编号和报告类型。类型和 USB 一样，1 输入、2 输出、3 特征")
        self.play(FadeIn(rr), FadeIn(rl), FadeIn(types))
        rule = T("同一类型的报告特征不止一个时，报告 ID 必须非零（HIDS 1.1 §2.5.3.2）", size=19, color=MUTED).move_to([0, -1.75, 0])
        self.say("同一类型的报告特征不止一个时，报告编号必须非零，主机才分得清")
        self.play(FadeIn(rule))
        self.wait(1.0)
        self.clear_stage()

        # ── 3 连接后的流程 ──
        self.chapter("连接之后", 3)
        seq = Seq(self, left_x=-5.6, right_x=-0.5, step=0.8, left_label="主机 Central", right_label="键鼠 Peripheral")
        seq.show()
        side = panel(6.2, 4.5).move_to([3.75, -0.3, 0])
        self.play(FadeIn(side))

        def note(rows, old=None):
            g = VGroup(*[(M if mono else T)(s, size=18 if mono else 19, color=c) for s, c, mono in rows]).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
            if g.width > 5.7:
                g.scale_to_fit_width(5.7)
            g.move_to(side).align_to(side, UP).shift(DOWN * 0.3)
            if old is not None:
                self.play(FadeOut(old), FadeIn(g, shift=UP * 0.1), run_time=0.5)
            else:
                self.play(FadeIn(g, shift=UP * 0.1), run_time=0.5)
            return g

        self.say("连接以后先配对并绑定：规范要求读、写和通知都必须在加密链路上进行")
        seq.marker("配对 · 绑定 · 加密链路", RED)
        nt = note([("安全要求（HOGP 1.1 §7）", RED, False), ("设备必须可绑定", FG, False), ("主机必须执行绑定", FG, False),
                   ("HID 服务的特征：读、写、通知都要求加密", FG, False), ("重连后主机应尽早加密", MUTED, False)])
        self.say("然后发现服务和特征，读报告映射，拿到完整的报告描述符")
        seq.msg("发现 0x1812 · 读报告映射", True, BLUE)
        seq.msg("报告描述符（与 USB 相同的字节）", False, AMBER)
        self.say("再给每个输入报告的客户端特征配置写入 01 00，打开通知")
        seq.msg("写 CCCD = 01 00（开通知）", True, BLUE)
        nt = note([("客户端特征配置描述符 0x2902", BLUE, False), ("位 0 = 通知，位 1 = 指示", FG, False),
                   ("值 0x0001 小端写出：01 00", AMBER, False), ("Core 6.0 Vol 3 Part G §3.3.3.3", MUTED, False)], nt)
        self.say("之后每动一下鼠标，设备就发一条句柄值通知：操作码 1B，加句柄和报告数据")
        seq.msg("通知 1B · 句柄 · 01 05 FB", False, GREEN)
        nt = note([("ATT 句柄值通知", GREEN, False), ("1B  [句柄 2 字节]  01 05 FB", GREEN, True),
                   ("数据最多 ATT_MTU − 3 字节", FG, False), ("LE 默认 ATT_MTU = 23 → 最多 20 字节", FG, False),
                   ("Core Vol 3 Part F §3.4.7.1 · Part G §5.2.1", MUTED, False)], nt)
        self.say("一条通知最多装最大传输单元减 3 个字节；默认是 23，也就是 20 字节")
        self.wait(0.8)
        self.clear_stage()

        # ── 4 报告 ID 的去与留 ──
        self.chapter("报告 ID 在哪里", 4)
        self.say("和 USB 最大的不同：通知里没有报告编号这个字节")
        a = VGroup(T("USB 中断 IN（报告 ID = 2）", size=20, color=BLUE),
                   VGroup(chip("02", PURPLE, size=24, mono=True), chip("01 05 FB", AMBER, size=24, mono=True)).arrange(RIGHT, buff=0.1)).arrange(DOWN, buff=0.2)
        b = VGroup(T("BLE 通知", size=20, color=TEAL),
                   VGroup(chip("01 05 FB", AMBER, size=24, mono=True)).arrange(RIGHT, buff=0.1)).arrange(DOWN, buff=0.2)
        c = VGroup(T("主机交给 HID 驱动", size=20, color=GREEN),
                   VGroup(chip("02", PURPLE, size=24, mono=True), chip("01 05 FB", AMBER, size=24, mono=True)).arrange(RIGHT, buff=0.1)).arrange(DOWN, buff=0.2)
        row = VGroup(a, b, c).arrange(RIGHT, buff=1.0).move_to([0, 1.1, 0])
        ar = VGroup(Arrow(b.get_right(), c.get_left(), buff=0.15, color=GREEN, stroke_width=3))
        self.play(FadeIn(a, shift=UP * 0.1))
        self.play(FadeIn(b, shift=UP * 0.1))
        self.say("主机查这个特征的报告引用，把编号补到最前面，再交给 HID 驱动；发给设备时反过来去掉")
        self.play(GrowArrow(ar[0]), FadeIn(c, shift=UP * 0.1))
        rule = VGroup(
            T("设备 → 主机：报告 ID 由主机按报告引用补到数据前面", size=20),
            T("主机 → 设备：发出前去掉报告 ID，写到对应的报告特征", size=20),
            T("HOGP 1.1 §4.8.1", size=17, color=MUTED),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.18).move_to([0, -1.2, 0])
        self.play(FadeIn(rule, shift=UP * 0.1))
        self.say("所以同一份报告描述符，在 USB 和蓝牙上都能直接用，驱动看到的字节一样")
        self.wait(1.2)
        self.clear_stage()

        # ── 5 小结 ──
        self.chapter("小结", 5)
        sm = VGroup(
            T("① HID 服务 0x1812：报告映射 = 报告描述符", size=23),
            T("② 输入报告用通知；读 / 写对应 GET_REPORT / SET_REPORT", size=23),
            T("③ 报告引用 0x2908：报告 ID + 类型（1 输入 · 2 输出 · 3 特征）", size=23),
            T("④ 先绑定加密，再写 CCCD 01 00 打开通知", size=23),
            T("⑤ 通知不带报告 ID，由主机按报告引用补回", size=23, color=TEAL),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([0, 0.2, 0])
        self.say("记住：描述符不变，端点换成特征；报告编号不进通知，由主机补回")
        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.15) for s in sm], lag_ratio=0.22), run_time=2.0)
        self.wait(2.0)

        self.outro([
            "HIDS 1.1 §2.2（特征一览）、§2.4.1.1 表 2.2（协议模式 0/1）、§2.5.1 表 2.5（报告特征与 GET/SET_REPORT 的对应）",
            "HIDS 1.1 §2.5.3.2 表 2.7（报告引用：报告 ID + 类型 1/2/3）、§2.11.2（控制点 0 挂起 / 1 退出挂起）",
            "HOGP 1.1 §4.8.1（报告 ID 由主机补回 / 去掉）、§7（绑定与加密要求）",
            "Core 6.0 Vol 3 Part F §3.4.7.1（通知 0x1B，最多 ATT_MTU−3）；Part G §3.3.3.3（CCCD）、§5.2.1（LE 默认 ATT_MTU 23）；Assigned Numbers（UUID）",
        ], page="usbtree.gumuhub.com/50-枝干-无线关联/BLE-低功耗蓝牙/07-HOGP-HIDoverGATT/")
