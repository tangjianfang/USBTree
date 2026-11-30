# 音频课

每门课一个目录，里面是 `course.yaml`、`episodes/`，以及可选的 `en/episodes/`。口播稿是源。封面 PNG、节目备注和播放器数据由工具导出。

现在的专辑：`usb-beginner`、`usb-intermediate`、`usb-advanced`、`usb-hid`、`usb-typec-pd`、`usb-superspeed`。英文口播和英文 MP3 走 `en/episodes/` 与 `/audio-courses/<课>/<集>/en/audio.mp3`，不要放到 `/en/audio-courses/`。英文界面没有英文 MP3 时不改播中文。

WAV 母带和给平台的 MP3 不入库。没有合成之前，不要放静音文件。

做法见 `skills/usb-audio-course/SKILL.md`。
