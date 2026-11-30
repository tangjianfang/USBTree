# 音频课工具

从 `audio-courses/<id>/course.yaml` 和口播稿生成封面、上传文本包和网站播放器数据。合成是另一步，需要本机的 Azure 密钥，本目录的脚本不会把密钥打出来。

```bash
python3 tools/audio-course/course.py self-test
python3 tools/audio-course/course.py --dry-run usb-beginner
python3 tools/audio-course/course.py gather usb-beginner
python3 tools/audio-course/course.py export usb-beginner
python3 tools/audio-course/course.py validate usb-beginner
```

有密钥时才运行 `synth`。步骤、声音锁定、48 kHz 优先与 24 kHz 回退，写在 `skills/usb-audio-course/SKILL.md`。

`tools/validate.sh` 第 17 项会不带课程 id 跑 `validate`，因此目录里的每一门课都会查。不要只对 `usb-beginner` 做这一项。
