"""08 · 动手写：按 bLength 遍历配置描述符（USB 2.0 §9.5、§9.6.3；HID 1.11 附录 E）

画面里的 C 代码直接读自 videos/code/walk_config.c（>>> walk … <<< walk 之间），
输出读自 videos/code/walk_config.expected；两者由 videos/code/test.sh 编译、运行、比对。
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from xml.sax.saxutils import escape
from manim import *  # noqa: F401,F403
from usbstyle import *  # noqa: F401,F403

CODE_DIR = pathlib.Path(__file__).resolve().parents[1] / "code"
SRC = (CODE_DIR / "walk_config.c").read_text(encoding="utf-8")
WALK = SRC.split("/* >>> walk */\n", 1)[1].split("/* <<< walk */", 1)[0].rstrip("\n").splitlines()
OUTPUT = (CODE_DIR / "walk_config.expected").read_text(encoding="utf-8").rstrip("\n").splitlines()

DESCS = [  # HID 1.11 附录 E.2–E.9
    ("配置 E.2", "09 02 3B 00 02 01 00 A0 32", TEAL),
    ("接口 0 E.3", "09 04 00 00 01 03 01 01 00", BLUE),
    ("HID E.4", "09 21 01 01 00 01 22 3F 00", PURPLE),
    ("端点 E.5", "07 05 81 03 08 00 0A", AMBER),
    ("接口 1 E.7", "09 04 01 00 01 03 01 02 00", BLUE),
    ("HID E.8", "09 21 01 01 00 01 22 32 00", PURPLE),
    ("端点 E.9", "07 05 82 03 08 00 0A", AMBER),
]


def line_no(pattern: str) -> int:
    for i, ln in enumerate(WALK):
        if pattern in ln:
            return i
    raise KeyError(pattern)


class ConfigWalk(USBScene):
    TITLE = "动手写：遍历配置描述符"
    SLUG = "08-config-walk"

    def code_block(self):
        # Pango 会吃掉行首空格：按缩进字符数手动右移（等宽字体，一个 ASCII 字符宽 = cw）
        # JetBrains Mono 默认把 != 连写成 ≠：关掉 calt/liga，屏幕上和源码逐字一致
        lines = VGroup(*[MarkupText('<span font_features="calt=0,liga=0">' + escape(ln.strip() or ".") + "</span>",
                                    font=MONO, font_size=15, color=FG) for ln in WALK])
        lines.arrange(DOWN, aligned_edge=LEFT, buff=0.085)
        cw = M("x" * 40, size=15).width / 40
        for ln, mob in zip(WALK, lines):
            if not ln.strip():
                mob.set_opacity(0)
            mob.shift(RIGHT * cw * (len(ln) - len(ln.lstrip())))
        if lines.height > 5.0:
            lines.scale_to_fit_height(5.0)
        box = panel(lines.width + 0.5, lines.height + 0.4)
        lines.move_to(box)
        g = VGroup(box, lines)
        g.move_to([0, 0.12, 0])
        if g.width > 13.2:
            g.scale_to_fit_width(13.2)
        return g

    def mark(self, code, idx, color=AMBER, old=None):
        ln = code[1][idx]
        r = Rectangle(width=code[0].width - 0.2, height=ln.height + 0.08, stroke_width=0,
                      fill_color=color, fill_opacity=0.18).move_to([code[0].get_x(), ln.get_y(), 0])
        if old is None:
            self.play(FadeIn(r), run_time=0.3)
        else:
            self.play(Transform(old, r), run_time=0.35)
            r = old
        return r

    def construct(self):
        self.intro("动手写：遍历配置描述符", "20 多行 C 代码，按 bLength 走完一棵描述符树")

        # ── 1 字节流 ──
        self.chapter("59 个字节", 1)
        rows = VGroup()
        for name, hx, c in DESCS:
            lab = T(name, size=19, color=c)
            bs = VGroup(*[chip(b, c, size=20, mono=True, pad=0.1) for b in hx.split()]).arrange(RIGHT, buff=0.08)
            rows.add(VGroup(lab, bs))
        for r in rows:
            r[0].move_to([-4.9, 0, 0])
            r[1].next_to([-3.7, 0, 0], RIGHT, buff=0)
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.16).move_to([0, 0.15, 0])
        x0 = rows.get_left()[0] + max(r[0].width for r in rows) + 0.35
        for r in rows:
            r[1].align_to([x0, 0, 0], LEFT)
        self.say("这是 HID 1.11 附录 E 的示例配置：一个键盘接口加一个鼠标接口，共 59 字节")
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.15) for r in rows], lag_ratio=0.12), run_time=1.8)
        self.say("每个描述符都以两个字节开头：第一个是长度，第二个是类型")
        self.play(*[Indicate(r[1][0], color=FG) for r in rows], run_time=0.8)
        self.play(*[Indicate(r[1][1], color=FG) for r in rows], run_time=0.8)
        tot = T("wTotalLength = 0x003B = 59：配置 9 + 两组 (接口 9 + HID 9 + 端点 7)", size=21, color=TEAL).move_to([0, -2.45, 0])
        self.say("配置描述符里的总长是 0x3B，也就是 59：后面整棵树都算在里面")
        self.play(Indicate(rows[0][1][2:4], color=TEAL), FadeIn(tot, shift=UP * 0.1))
        self.wait(1.0)
        self.clear_stage()

        # ── 2 代码 ──
        self.chapter("遍历函数 walk()", 2)
        code = self.code_block()
        self.say("整个解析器只有一个循环。先看入口的两道检查")
        self.play(FadeIn(code[0]), LaggedStart(*[FadeIn(l) for l in code[1]], lag_ratio=0.02), run_time=1.6)
        hl = self.mark(code, line_no("buf[1] != 0x02"))
        self.say("第一道：必须以配置描述符开头，类型是 2，长度至少 9")
        hl = self.mark(code, line_no("total > len"), old=hl)
        self.say("第二道：缓冲区必须装得下总长；只读了一部分，就按总长再读一次")
        hl = self.mark(code, line_no("blen < 2"), RED, old=hl)
        self.say("循环里先取长度和类型；长度小于 2，或者越过总长，立即停下，不越界")
        hl = self.mark(code, line_no("switch (type)"), old=hl)
        self.say("再按类型分支：配置、接口、HID、端点各取自己的字段，不认识的就跳过")
        hl = self.mark(code, line_no("off += blen"), GREEN, old=hl)
        self.say("最关键的一行：偏移加上设备返回的长度，而不是你以为的长度")
        rule = T("USB 2.0 §9.5：bLength 比定义长时，多出的字节忽略，下一个描述符按返回的长度定位",
                 size=19, color=GREEN)
        rule.move_to([0, -2.95, 0])
        if rule.width > 12.8:
            rule.scale_to_fit_width(12.8)
        self.say("这是规范的明文要求：描述符比定义的长，多出的字节忽略，下一个照样按长度找")
        self.play(FadeIn(rule, shift=UP * 0.1))
        self.wait(1.0)
        self.clear_stage()

        # ── 3 运行 ──
        self.chapter("编译运行", 3)
        cmd = M("$ cc -std=c99 -Wall -Wextra -O2 walk_config.c -o walk_config && ./walk_config", size=17, color=MUTED)
        out = VGroup(*[M(ln, size=21, color=FG) for ln in OUTPUT]).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
        term = VGroup(cmd, out).arrange(DOWN, aligned_edge=LEFT, buff=0.25)
        box = panel(max(term.width, 7.0) + 0.6, term.height + 0.5, color=TEAL_DK)
        term.move_to(box)
        tg = VGroup(box, term).move_to([-2.5, 0.75, 0])
        if tg.width > 8.6:
            tg.scale_to_fit_width(8.6)
            tg.move_to([-2.4, 0.75, 0])
        self.say("编译运行。输出的每一行，都对应前面的一个描述符")
        self.play(FadeIn(box), FadeIn(cmd), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(l, shift=RIGHT * 0.1) for l in out], lag_ratio=0.15), run_time=1.6)

        side = panel(4.5, 4.4).move_to([4.6, 0.5, 0])
        self.play(FadeIn(side))
        notes = [
            ("配置描述符", ["MaxPower 0x32 × 2 mA = 100 mA", "SuperSpeed 改用 8 mA 单位", "bmAttributes 0xA0：", "D7 历史保留，必须为 1", "D5 = 1：支持远程唤醒"], TEAL, 0),
            ("HID 描述符", ["类型 0x21，紧跟在接口后面", "这就是类描述符交错存放", "报告描述符长度 0x3F = 63", "报告描述符本身不在这里"], PURPLE, 2),
            ("端点描述符", ["0x81：IN 方向、端点 1", "bmAttributes 低 2 位 = 3：中断", "wMaxPacketSize = 8", "bInterval = 10：全速下 10 ms"], AMBER, 3),
        ]
        cur = None
        hl = None
        caps = [
            "配置描述符：最大电流字段是 0x32，乘以 2 毫安单位得到 100 毫安",
            "HID 描述符紧跟在接口描述符后面，这就是规范说的类描述符交错存放",
            "端点 0x81 是输入方向的端点 1，属性低两位是 3，表示中断传输",
        ]
        for (title, items, c, oi), cap in zip(notes, caps):
            g = VGroup(T(title, size=22, color=c, weight="BOLD"),
                       *[T(s, size=18, color=FG) for s in items]).arrange(DOWN, aligned_edge=LEFT, buff=0.16)
            if g.width > 4.1:
                g.scale_to_fit_width(4.1)
            g.move_to(side).align_to(side, UP).shift(DOWN * 0.3)
            r = SurroundingRectangle(out[oi], color=c, buff=0.06, stroke_width=2)
            self.say(cap)
            anims = [FadeIn(g, shift=UP * 0.1)]
            if cur is not None:
                anims += [FadeOut(cur)]
            anims += [Create(r)] if hl is None else [Transform(hl, r)]
            self.play(*anims, run_time=0.6)
            if hl is None:
                hl = r
            cur = g
        self.wait(1.0)
        self.clear_stage()

        # ── 4 坏输入 ──
        self.chapter("喂坏数据", 4)
        self.say("真实设备和抓包文件都可能给出坏数据。测试脚本再喂三种：")
        cases = VGroup(
            VGroup(chip("只读了 9 字节", AMBER, size=20), T("总长 59 > 9 → 返回 -2：按总长重读", size=20)).arrange(RIGHT, buff=0.4),
            VGroup(chip("bLength = 0", RED, size=20, mono=True), T("off 永远不前进 → 必须检查，返回 -3", size=20)).arrange(RIGHT, buff=0.4),
            VGroup(chip("最后一项越界", RED, size=20), T("off + bLength > 总长 → 返回 -3，不读越界内存", size=20)).arrange(RIGHT, buff=0.4),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.35).move_to([0, 0.8, 0])
        self.play(LaggedStart(*[FadeIn(c, shift=RIGHT * 0.15) for c in cases], lag_ratio=0.3), run_time=1.6)
        self.say("长度为 0 是经典陷阱：不检查的话，偏移永远不动，循环原地打转")
        self.play(Indicate(cases[1], color=RED))
        res = VGroup(*[M(s, size=20, color=GREEN) for s in
                       ["ok  short → -2", "ok  zero → -3", "ok  over → -3", "ok  sample + file input（ASan/UBSan 无报告）"]]
                     ).arrange(DOWN, aligned_edge=LEFT, buff=0.12)
        rb = panel(res.width + 0.6, res.height + 0.4, color=TEAL_DK)
        res.move_to(rb)
        rg = VGroup(rb, res).move_to([0, -1.75, 0])
        self.say("开着地址检查和未定义行为检查跑一遍：三种都按预期报错，没有越界报告")
        self.play(FadeIn(rg, shift=UP * 0.1), run_time=0.8)
        self.wait(1.2)
        self.clear_stage()

        # ── 5 小结 ──
        self.chapter("小结", 5)
        sm = VGroup(
            T("① 先读 9 字节拿 wTotalLength，再按总长读整棵树", size=23),
            T("② 循环里只信两样：bLength 和 bDescriptorType", size=23),
            T("③ bLength < 2 或越过总长：立即停止", size=23, color=RED),
            T("④ 偏移加「返回的」bLength；不认识的类型直接跳过", size=23, color=GREEN),
            T("⑤ 用 libusb 时，类描述符在 extra 里，同样按 bLength 走", size=23, color=MUTED),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([0, 0.2, 0])
        self.say("记住这几条。用 libusb 也一样：类描述符放在 extra 字段，照样按长度走")
        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.15) for s in sm], lag_ratio=0.22), run_time=2.0)
        src = T("源码与测试：github.com/tangjianfang/USBTree/tree/main/videos/code", size=19, color=BLUE).move_to([0, -2.55, 0])
        self.play(FadeIn(src))
        self.wait(2.0)

        self.outro([
            "USB 2.0 §9.5（bLength 更长时忽略多余字节、按返回长度定位下一个；类描述符交错存放）",
            "USB 2.0 §9.6.3 表 9-10（配置描述符：D7 保留置 1、D5 远程唤醒、bMaxPower 2 mA 单位）",
            "USB 2.0 §9.6.6 表 9-13（端点描述符）；USB 3.2 §9.6.3 表 9-23（SuperSpeed bMaxPower 8 mA 单位）",
            "HID 1.11 附录 E.2–E.9（示例配置的全部字节）；libusb 1.0 API：libusb_interface_descriptor.extra",
        ], page="usbtree.gumuhub.com/10-树干-USB核心/07-描述符详解/")
