# 《USB 基础入门》

六集中文口语课，对应通用基础路线的前六个模块。正文在 `episodes/`。封面、`publish/` 文本包和网站数据由下面的命令生成，不手改：

```bash
python3 tools/audio-course/course.py export usb-beginner
python3 tools/audio-course/course.py validate usb-beginner
```

配音尚未合成。`publish/<集>/timing.json` 的 `start` 和 `end` 是 null。不要补静音 MP3，也不要写假时间轴的 SRT。

网站专辑页是 `/audio-courses/usb-beginner/`。英文站同一路径加 `/en` 前缀，控件为英文，课文仍是中文。
