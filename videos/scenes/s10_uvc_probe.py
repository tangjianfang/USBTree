"""10 · UVC 探测与提交：摄像头怎么谈好分辨率和带宽（UVC 1.5 §2.4.3、§2.4.3.3、§4.3.1、§4.3.1.1）"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from manim import *  # noqa: F401,F403
from usbstyle import *  # noqa: F401,F403


class UvcProbe(USBScene):
    TITLE = "UVC 探测与提交"
    SLUG = "10-uvc-probe"

    def construct(self):
        self.intro("UVC 探测与提交", "摄像头和主机怎么谈好格式、帧率和总线带宽")

        # ── 1 为什么要协商 ──
        self.chapter("为什么要协商", 1)
        self.say("同步传输要预留总线带宽，所以视频流接口准备了多个带宽不同的备用设置")
        alts = VGroup(
            chip("备用设置 0：没有同步端点 · 零带宽（默认）", MUTED, size=20),
            chip("备用设置 1：小包长", TEAL, size=20),
            chip("备用设置 2：中包长", TEAL, size=20),
            chip("备用设置 N：最大包长（高带宽）", TEAL, size=20),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.22).move_to([-2.6, 0.4, 0])
        self.play(LaggedStart(*[FadeIn(a, shift=RIGHT * 0.15) for a in alts], lag_ratio=0.2), run_time=1.4)
        side = VGroup(
            T("规范要求：", size=21, color=AMBER),
            T("有同步视频端点的接口", size=20),
            T("必须有零带宽的备用设置 0", size=20),
            T("并且它就是默认设置", size=20),
            T("UVC 1.5 §2.4.3", size=17, color=MUTED),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.14).move_to([4.2, 0.4, 0])
        self.say("规范要求：备用设置 0 是默认设置，不带同步端点，也就不占带宽")
        self.play(FadeIn(side, shift=LEFT * 0.15))
        self.say("先谈好格式和帧率，设备算出每次最多传多少字节，主机再挑一个够用的备用设置")
        self.play(Indicate(alts[2], color=TEAL))
        self.wait(0.8)
        self.clear_stage()

        # ── 2 探测结构 ──
        self.chapter("探测结构：48 字节", 2)
        self.say("谈判用的是一个 48 字节的结构，探测控制和提交控制共用同一个格式")
        rows = [
            ("0", "bmHint", "2", "哪些字段尽量保持不变（D0 = 帧间隔）", MUTED),
            ("2", "bFormatIndex", "1", "选第几个格式描述符（从 1 开始）", TEAL),
            ("3", "bFrameIndex", "1", "选第几个帧描述符：即分辨率", TEAL),
            ("4", "dwFrameInterval", "4", "帧间隔，单位 100 ns", TEAL),
            ("18", "dwMaxVideoFrameSize", "4", "一帧最大字节数（设备填）", AMBER),
            ("22", "dwMaxPayloadTransferSize", "4", "一次载荷传输最大字节数（设备填）", AMBER),
        ]
        tbl = VGroup()
        for off, name, size, desc, c in rows:
            tbl.add(VGroup(M(off, size=18, color=MUTED), M(name, size=19, color=c), M(size, size=18, color=MUTED), T(desc, size=19)))
        hdr = VGroup(T("偏移", size=16, color=MUTED), T("字段", size=16, color=MUTED), T("字节", size=16, color=MUTED), T("含义", size=16, color=MUTED))
        allr = VGroup(hdr, *tbl).arrange(DOWN, buff=0.26)
        COLS = [-6.3, -5.4, -0.9, -0.2]
        for r in allr:
            for col, x in enumerate(COLS):
                r[col].set_x(x + r[col].width / 2)
        allr.move_to([0, 0.35, 0])
        self.play(FadeIn(hdr), LaggedStart(*[FadeIn(r, shift=RIGHT * 0.1) for r in tbl[:4]], lag_ratio=0.15), run_time=1.4)
        self.say("主机填前面这些：格式序号、帧序号、帧间隔。帧间隔以 100 纳秒为单位")
        ex = T("例：30 帧/秒 → 1/30 s = 333 333 × 100 ns → dwFrameInterval = 333333（0x00051615）", size=19, color=TEAL).move_to([0, -2.45, 0])
        if ex.width > 13:
            ex.scale_to_fit_width(13)
        self.say("每秒 30 帧，帧间隔就是 333333")
        self.play(FadeIn(ex, shift=UP * 0.1))
        self.say("设备填后面两个：一帧最多多少字节，以及一次载荷传输最多多少字节")
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.1) for r in tbl[4:]], lag_ratio=0.2), run_time=0.9)
        self.wait(1.0)
        self.clear_stage()

        # ── 3 协商流程 ──
        self.chapter("探测 → 提交 → 选带宽", 3)
        seq = Seq(self, left_x=-5.6, right_x=0.0, step=0.8)
        seq.show()
        side = panel(6.2, 4.5).move_to([3.75, -0.3, 0])
        self.play(FadeIn(side))

        def note(lines, old=None):
            g = VGroup(*[(M if mono else T)(s, size=18 if mono else 19, color=c) for s, c, mono in lines]).arrange(DOWN, aligned_edge=LEFT, buff=0.18)
            if g.width > 5.7:
                g.scale_to_fit_width(5.7)
            g.move_to(side).align_to(side, UP).shift(DOWN * 0.3)
            if old is not None:
                self.play(FadeOut(old), FadeIn(g, shift=UP * 0.1), run_time=0.5)
            else:
                self.play(FadeIn(g, shift=UP * 0.1), run_time=0.5)
            return g

        self.say("第一步，主机把想要的参数写进探测控制：类请求设置当前值")
        seq.msg("SET_CUR(PROBE) · 48 字节", True, BLUE)
        nt = note([("SETUP：21 01 00 01 01 00 30 00", BLUE, True),
                   ("bmRequestType 0x21：类请求、发给接口", FG, False),
                   ("bRequest 0x01 = SET_CUR", FG, False),
                   ("wValue 高字节 0x01 = 探测控制", AMBER, False),
                   ("wIndex = 视频流接口号（例中为 1）", FG, False),
                   ("wLength 0x0030 = 48", FG, False)])
        self.say("wValue 的高字节放控制选择子：1 是探测，2 是提交；wIndex 放视频流接口号")
        self.say("第二步，主机读回探测控制：设备把不支持的值改成最接近的，并填好最大载荷")
        seq.msg("GET_CUR(PROBE)", True, BLUE)
        seq.msg("48 字节：设备调整后的参数", False, AMBER)
        nt = note([("SETUP：A1 81 00 01 01 00 30 00", BLUE, True),
                   ("bRequest 0x81 = GET_CUR", FG, False),
                   ("设备返回可接受的组合", FG, False),
                   ("dwMaxPayloadTransferSize 由设备给出", AMBER, False),
                   ("主机可以改参数再探测，反复几轮", MUTED, False)], nt)
        self.say("第三步，把读回的这组值原样写进提交控制，设备真正切换到这组参数")
        seq.msg("SET_CUR(COMMIT) · 同一组 48 字节", True, BLUE)
        nt = note([("SETUP：21 01 00 02 01 00 30 00", BLUE, True),
                   ("wValue 高字节 0x02 = 提交控制", AMBER, False),
                   ("提交的值必须来自一次成功的探测读回", FG, False),
                   ("UVC 1.5 表 4-77", MUTED, False)], nt)
        self.say("最后选一个包长够用的备用设置，同步端点才开始出图像数据")
        seq.msg("SET_INTERFACE(备用设置 N)", True, TEAL)
        seq.msg("同步 IN：载荷头 + 图像数据 …", False, GREEN)
        nt = note([("选哪个备用设置：按 dwMaxPayloadTransferSize", TEAL, False),
                   ("挑端点包长够装下一次载荷的", FG, False),
                   ("带宽不够：设备回 STALL（Wrong State）", RED, False),
                   ("主机降低分辨率或帧率，重新探测", FG, False),
                   ("UVC 1.5 §4.3.1.1.2", MUTED, False)], nt)
        self.say("如果带宽不够，设备会拒绝，主机就降低分辨率或帧率，从头再谈一次")
        self.wait(0.8)
        self.clear_stage()

        # ── 4 载荷头 ──
        self.chapter("每个载荷都有头", 4)
        self.say("每一次载荷传输都以一个头开始：第一个字节是头长度，第二个字节是标志位")
        hdr = VGroup(chip("0C", TEAL, size=26, mono=True), chip("8D", AMBER, size=26, mono=True),
                     chip("PTS · 4 字节", PURPLE, size=20), chip("SCR · 6 字节", BLUE, size=20),
                     chip("图像数据 …", GREEN, size=20)).arrange(RIGHT, buff=0.12).move_to([0, 2.0, 0])
        self.play(LaggedStart(*[FadeIn(h, shift=DOWN * 0.1) for h in hdr], lag_ratio=0.15), run_time=1.0)
        lab = T("bHeaderLength = 12 = 2 + 4 + 6", size=19, color=TEAL).next_to(hdr[0], DOWN, buff=0.25).align_to(hdr[0], LEFT)
        self.play(FadeIn(lab))
        bits = VGroup(*[chip(b, c, size=24, mono=True, pad=0.16) for b, c in zip("10001101", [AMBER, MUTED, MUTED, MUTED, BLUE, PURPLE, MUTED, TEAL])]).arrange(RIGHT, buff=0.1).move_to([0, 0.2, 0])
        names = ["EOH", "ERR", "STI", "PSB", "SCR", "PTS", "EOF", "FID"]
        bl = VGroup(*[M(n, size=15, color=MUTED).next_to(bits[i], DOWN, buff=0.1) for i, n in enumerate(names)])
        d = VGroup(*[M(f"D{7 - i}", size=14, color=MUTED).next_to(bits[i], UP, buff=0.08) for i in range(8)])
        self.say("0x8D 拆开：最低位帧标识是 1，有显示时间戳和源时钟参考，最高位表示头到此结束")
        self.play(FadeIn(bits), FadeIn(bl), FadeIn(d), run_time=0.8)
        ex = VGroup(
            T("D0 FID：每开始新的一帧就翻转一次 → 主机据此切帧", size=20, color=TEAL),
            T("D1 EOF：本次载荷是这一帧的最后一块（可选）", size=20),
            T("D6 ERR：本次载荷传输出错，原因查流错误码控制", size=20, color=RED),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.2).move_to([0, -1.75, 0])
        self.say("最要紧的是帧标识：每开始新的一帧就翻转一次，主机靠它把载荷拼成完整的帧")
        self.play(FadeIn(ex[0], shift=UP * 0.1))
        self.say("结束标志可选；错误位置 1，表示这一块数据出了问题")
        self.play(FadeIn(ex[1], shift=UP * 0.1), FadeIn(ex[2], shift=UP * 0.1))
        self.wait(1.2)
        self.clear_stage()

        # ── 5 小结 ──
        self.chapter("小结", 5)
        sm = VGroup(
            T("① 备用设置 0 零带宽且为默认；其余备用设置提供不同包长", size=23),
            T("② 探测：SET_CUR → GET_CUR，设备改成可接受的值、填最大载荷", size=23),
            T("③ 提交：把读回的 48 字节原样 SET_CUR 到提交控制", size=23),
            T("④ SET_INTERFACE 选够用的带宽；不够就降参数重谈", size=23),
            T("⑤ 载荷头：FID 每帧翻转，EOH 收尾，ERR 报错", size=23, color=TEAL),
        ).arrange(DOWN, aligned_edge=LEFT, buff=0.3).move_to([0, 0.2, 0])
        self.say("记住顺序：先探测，再提交，最后选带宽；看抓包时，先找这三个请求")
        self.play(LaggedStart(*[FadeIn(s, shift=RIGHT * 0.15) for s in sm], lag_ratio=0.22), run_time=2.0)
        self.wait(2.0)

        self.outro([
            "UVC 1.5 §2.4.3（同步视频接口必须有零带宽的备用设置 0，且为默认）、§2.4.3.1（带宽选择）",
            "UVC 1.5 §2.4.3.3 表 2-5 / 2-6（载荷头：bHeaderLength、FID/EOF/PTS/SCR/ERR/EOH，SCR 6 字节）",
            "UVC 1.5 §4.3.1 表 4-74（wValue 高字节为控制选择子）、§4.3.1.1 表 4-75（探测 / 提交结构 48 字节）",
            "UVC 1.5 表 4-76 / 4-77、§4.3.1.1.2 图 4-5；附录 A.8 表 A-8（请求码）、A.9.8 表 A-16（选择子 1 / 2）",
        ], page="usbtree.gumuhub.com/20-枝干-设备类协议/Video-UVC/00-UVC详解/")
