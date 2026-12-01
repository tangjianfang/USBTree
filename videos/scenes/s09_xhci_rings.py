"""09 · xHCI：TRB 环、门铃与事件（xHCI 1.2 §4.3、§4.6.5、§4.9.2、§5.6、§6.4、表 6-91）"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from manim import *  # noqa: F401,F403
from usbstyle import *  # noqa: F401,F403


class XhciRings(USBScene):
    TITLE = "xHCI：TRB 环、门铃与事件"
    SLUG = "09-xhci-rings"

    def trb(self, title, sub, color, w=3.1):
        t = T(title, size=19, color=color, weight="BOLD")
        s = M(sub, size=14, color=FG)
        g = VGroup(t, s).arrange(DOWN, buff=0.08)
        box = RoundedRectangle(corner_radius=0.08, width=max(w, g.width + 0.3), height=g.height + 0.25,
                               stroke_color=color, stroke_width=2, fill_color=color, fill_opacity=0.12)
        g.move_to(box)
        return VGroup(box, g)

    def construct(self):
        self.intro("xHCI：TRB 环、门铃与事件", "驱动和主机控制器之间，靠共享内存里的三种环对话")

        # ── 1 三种环 ──
        self.chapter("三种环", 1)
        sw = chip("驱动（软件）", BLUE, size=24).move_to([-5.0, 0.6, 0])
        hc = chip("xHC 主机控制器", AMBER, size=24).move_to([5.0, 0.6, 0])
        self.say("主机控制器和驱动之间不靠一条条寄存器命令，而是靠共享内存里的环形队列")
        self.play(FadeIn(sw, shift=RIGHT * 0.2), FadeIn(hc, shift=LEFT * 0.2), run_time=0.8)
        cr = chip("命令环 Command Ring · 全局 1 条", BLUE, size=20).move_to([0, 1.9, 0])
        tr = chip("传输环 Transfer Ring · 每个端点 1 条", TEAL, size=20).move_to([0, 0.6, 0])
        er = chip("事件环 Event Ring · 控制器写回", AMBER, size=20).move_to([0, -0.7, 0])
        a1 = Arrow(sw.get_right(), cr.get_left(), buff=0.1, color=BLUE, stroke_width=3)
        a2 = Arrow(sw.get_right(), tr.get_left(), buff=0.1, color=TEAL, stroke_width=3)
        a3 = Arrow(er.get_left(), sw.get_right(), buff=0.1, color=AMBER, stroke_width=3)
        b1 = Arrow(cr.get_right(), hc.get_left(), buff=0.1, color=HAIR, stroke_width=2)
        b2 = Arrow(tr.get_right(), hc.get_left(), buff=0.1, color=HAIR, stroke_width=2)
        b3 = Arrow(hc.get_left(), er.get_right(), buff=0.1, color=HAIR, stroke_width=2)
        self.say("驱动往命令环里放命令，往每个端点的传输环里放传输；控制器把结果写进事件环")
        self.play(FadeIn(cr), GrowArrow(a1), GrowArrow(b1), run_time=0.6)
        self.play(FadeIn(tr), GrowArrow(a2), GrowArrow(b2), run_time=0.6)
        self.play(FadeIn(er), GrowArrow(b3), GrowArrow(a3), run_time=0.6)
        db = chip("门铃寄存器：写一下＝“环里有新活了”", RED, size=19).move_to([0, -1.95, 0])
        self.say("放好以后写一下门铃寄存器，控制器才去取；门铃 0 专门对应命令环")
        self.play(FadeIn(db, shift=UP * 0.1))
        self.wait(0.8)
        self.clear_stage()

        # ── 2 TRB 与循环位 ──
        self.chapter("TRB 与循环位", 2)
        self.say("环上的每一项叫 TRB，固定 16 字节，最后一个双字里有类型和循环位")
        dws = VGroup(
            chip("双字 0–1：参数（指针或立即数）", PURPLE, size=18),
            chip("双字 2：状态（长度、中断目标）", BLUE, size=18),
            chip("双字 3：控制（位 15:10 TRB 类型 · 位 0 循环位 C）", TEAL, size=18),
        ).arrange(RIGHT, buff=0.12).move_to([0, 2.1, 0])
        if dws.width > 13:
            dws.scale_to_fit_width(13)
        self.play(LaggedStart(*[FadeIn(d, shift=DOWN * 0.1) for d in dws], lag_ratio=0.2), run_time=1.0)

        n = 8
        slots = VGroup(*[RoundedRectangle(corner_radius=0.06, width=1.15, height=0.62, stroke_color=HAIR, stroke_width=2,
                                          fill_color=PANEL, fill_opacity=1) for _ in range(n)]).arrange(RIGHT, buff=0.12).move_to([0, 0.35, 0])
        slots[-1].set_stroke(PURPLE)
        idx = VGroup(*[T(("链接" if i == n - 1 else f"TRB {i}"), size=15, color=PURPLE if i == n - 1 else MUTED).next_to(slots[i], UP, buff=0.08) for i in range(n)])
        cbits = ["1", "1", "1", "0", "0", "0", "0", "0"]
        cb = VGroup(*[M(f"C={c}", size=18, color=GREEN if c == "1" else MUTED).move_to(slots[i]) for i, c in enumerate(cbits)])
        self.play(FadeIn(slots), FadeIn(idx), FadeIn(cb), run_time=0.8)
        enq = VGroup(Arrow(UP * 0.0, DOWN * 0.5, buff=0, color=BLUE, stroke_width=3), T("入队指针（生产者）", size=16, color=BLUE)).arrange(DOWN, buff=0.05)
        deq = VGroup(Arrow(UP * 0.0, DOWN * 0.5, buff=0, color=AMBER, stroke_width=3), T("出队指针（消费者）", size=16, color=AMBER)).arrange(DOWN, buff=0.05)
        enq.next_to(slots[3], DOWN, buff=0.1)
        deq.next_to(slots[0], DOWN, buff=0.1)
        st = VGroup(T("生产者周期状态 PCS = 1", size=19, color=BLUE), T("消费者周期状态 CCS = 1", size=19, color=AMBER)).arrange(DOWN, aligned_edge=LEFT, buff=0.14).move_to([0, -1.85, 0])
        self.say("谁拥有哪个 TRB，看循环位：生产者写入时，把循环位设成自己的周期状态")
        self.play(FadeIn(enq), FadeIn(st[0]))
        self.say("消费者只处理循环位等于自己周期状态的 TRB；一旦不相等，就说明环暂时空了")
        self.play(FadeIn(deq), FadeIn(st[1]))
        self.play(Indicate(cb[3], color=RED), run_time=0.8)
        loop = CurvedArrow(slots[-1].get_bottom() + DOWN * 0.05, slots[0].get_bottom() + DOWN * 0.05, angle=-TAU / 6, color=PURPLE, stroke_width=2.5)
        loop.shift(DOWN * 0.15)
        self.say("环尾放一个链接 TRB 指回环头；带翻转标志时，双方经过它就把周期状态取反")
        self.play(FadeOut(enq), FadeOut(deq), Create(loop), run_time=0.9)
        # 第一圈写满 TRB 0–6（C=1），双方都经过链接 TRB → 周期状态翻成 0
        self.play(*[Transform(cb[i], M("C=1", size=18, color=GREEN).move_to(slots[i])) for i in range(3, n - 1)], run_time=0.6)
        st2 = VGroup(T("第二圈：PCS = 0", size=19, color=BLUE), T("第二圈：CCS = 0", size=19, color=AMBER)).arrange(DOWN, aligned_edge=LEFT, buff=0.14).move_to(st)
        self.play(Transform(st, st2), *[Transform(cb[i], M("C=0", size=18, color=BLUE).move_to(slots[i])) for i in (0, 1)])
        self.say("所以旧 TRB 不用清零：上一圈留下的循环位，天然和这一圈相反")
        stop = T("TRB 2 仍是上一圈的 C=1 ≠ CCS 0 → 消费者停在这里", size=18, color=RED).move_to([0, 1.35, 0])
        self.play(Indicate(cb[2], color=RED), FadeIn(stop), run_time=0.9)
        self.wait(1.0)
        self.clear_stage()

        # ── 3 设备初始化 ──
        self.chapter("从插入到分配地址", 3)
        seq = Seq(self, left_x=-5.4, right_x=0.2, step=0.82, left_label="驱动", right_label="xHC")
        seq.show()
        side = panel(5.8, 4.5).move_to([4.1, -0.3, 0])
        self.play(FadeIn(side))

        def note(lines, old=None):
            g = VGroup(*[T(s, size=19, color=c) for s, c in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
            if g.width > 5.3:
                g.scale_to_fit_width(5.3)
            g.move_to(side).align_to(side, UP).shift(DOWN * 0.3)
            if old is not None:
                self.play(FadeOut(old), FadeIn(g, shift=UP * 0.1), run_time=0.5)
            else:
                self.play(FadeIn(g, shift=UP * 0.1), run_time=0.5)
            return g

        self.say("设备插入后，控制器在事件环上报一条端口状态变化事件，类型 34")
        seq.msg("端口状态变化事件（34）", False, AMBER, note="事件环")
        nt = note([("端口状态变化事件 · 类型 34", AMBER), ("驱动读 PORTSC 确认连接", FG), ("USB 2.0 端口：软件写 PR 位复位端口", FG), ("USB 3 端口：链路训练后自动使能", FG), ("§4.3 步骤 1–3", MUTED)])
        self.say("驱动在命令环放一条启用槽位命令，类型 9，再写门铃 0")
        seq.msg("启用槽位命令（9） + 门铃 0", True, BLUE, note="命令环")
        self.say("控制器回一条命令完成事件，类型 33，里面带着分配到的槽位号")
        seq.msg("命令完成事件（33）：槽位号", False, AMBER)
        nt = note([("每个设备占一个槽位（Slot）", FG), ("槽位号由控制器挑选，不由驱动指定", FG), ("驱动随后准备设备上下文和输入上下文", FG), ("§4.3.2 · §4.3.3", MUTED)], nt)
        self.say("接着发地址设备命令，类型 11：控制器自己向设备发出设置地址请求")
        seq.msg("地址设备命令（11） + 门铃 0", True, BLUE)
        seq.msg("命令完成事件（33）：成功", False, GREEN)
        nt = note([("地址设备命令替代了驱动手发 SET_ADDRESS", TEAL), ("地址由控制器挑选并发给设备", FG), ("BSR = 1：只开端点 0，不发 SET_ADDRESS", FG), ("（给需要在默认状态下先通信的老设备）", MUTED), ("§4.3.4 · §4.6.5", MUTED)], nt)
        self.say("注意顺序和老主机不同：先分配地址，再读描述符；地址也由控制器决定")
        self.wait(0.8)
        self.clear_stage()

        # ── 4 一次控制传输 ──
        self.chapter("一次控制传输 = 三个 TRB", 4)
        self.say("全速设备的端点 0 包长未知，驱动先读 8 字节设备描述符。看端点 0 的传输环：")
        t1 = self.trb("建立阶段 TRB · 类型 2", "IDT=1  TRT=3(IN)  长度=8\n80 06 00 01 00 00 08 00", PURPLE, w=4.0)
        t2 = self.trb("数据阶段 TRB · 类型 3", "DIR=1(IN)  长度=8\n缓冲区指针 → 8 字节", AMBER, w=4.0)
        t3 = self.trb("状态阶段 TRB · 类型 4", "DIR=0(OUT)  长度=0\nIOC=1：完成时报事件", GREEN, w=4.0)
        row = VGroup(t1, t2, t3).arrange(RIGHT, buff=0.3).move_to([0, 1.3, 0])
        if row.width > 13:
            row.scale_to_fit_width(13)
        self.play(FadeIn(t1, shift=UP * 0.1))
        self.say("建立阶段 TRB：8 字节请求直接写在 TRB 里，立即数标志置 1，传输类型 3 表示输入数据")
        self.play(FadeIn(t2, shift=UP * 0.1))
        self.say("数据阶段 TRB：方向为输入，指向 8 字节的接收缓冲区")
        self.play(FadeIn(t3, shift=UP * 0.1))
        self.say("状态阶段 TRB：方向反过来是输出，并要求完成时产生事件")
        dbr = chip("写槽位门铃 · 目标 1 = 控制端点 0", RED, size=20).move_to([-3.2, -0.6, 0])
        ev = chip("传输事件（32） · 完成码 1 = 成功", GREEN, size=20).move_to([3.2, -0.6, 0])
        self.say("然后写这个槽位的门铃，目标 1 表示控制端点 0")
        self.play(FadeIn(dbr, shift=UP * 0.1))
        self.say("控制器执行完，在事件环上报传输事件，类型 32，完成码 1 表示成功")
        self.play(FadeIn(ev, shift=UP * 0.1))
        tail = T("拿到 bMaxPacketSize0 后，用评估上下文命令更新端点 0 的最大包长", size=20, color=MUTED).move_to([0, -1.75, 0])
        self.say("驱动拿到端点 0 的包长，再用评估上下文命令告诉控制器")
        self.play(FadeIn(tail))
        self.wait(1.0)
        self.clear_stage()

        # ── 5 小结 ──
        self.chapter("小结", 5)
        sm = VGroup(
            T("① 三种环：命令环（1 条）、传输环（每端点 1 条）、事件环", size=23),
            T("② TRB 16 字节；循环位 + 周期状态决定归属，链接 TRB 翻转", size=23),
            T("③ 放好 TRB → 写门铃 → 等事件环上的完成事件", size=23),
            T("④ 槽位和地址都由控制器分配；控制传输 = 建立 + 数据 + 状态 三个 TRB", size=23, color=TEAL),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.32).move_to([0, 0.2, 0])
        if sm.width > 13:
            sm.scale_to_fit_width(13)
        self.say("一句话：放 TRB、按门铃、等事件。抓包里看不到的这一层，就是这样工作的")
        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.15) for s in sm], lag_ratio=0.25), run_time=2.0)
        self.wait(2.0)

        self.outro([
            "xHCI 1.2 §4.3 步骤 1–7（插入、启用槽位、地址设备、全速设备先读 8 字节）、§4.3.2、§4.3.4（BSR）、§4.6.5",
            "xHCI 1.2 §4.9.2 图 4-6（入队 / 出队指针、PCS / CCS、链接 TRB 翻转循环位）；§4.9 “TRB 均为 16 字节”",
            "xHCI 1.2 §5.6 表 5-43（门铃：0 号为命令门铃，目标 1 为控制端点 0）",
            "xHCI 1.2 §6.4.1.2.1（建立阶段 TRB：IDT=1、TRT 0/2/3）；表 6-91（TRB 类型 2/3/4/9/11/32/33/34）；表 6-90（完成码 1 = Success）",
        ], page="usbtree.gumuhub.com/60-枝干-主机侧与实现/01-主机控制器栈全景/")
