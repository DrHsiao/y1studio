#!/usr/bin/env bash
# 換衛教影片店長聲音：use_voice.sh q1|q3（11-23 john「再自然一點」：q1 最像本人、q3 最不像念稿）。換完要重做的影片自己重跑 render_slides.py。
set -e; P=/home/john/studio/knowledge/assets/presenter; v=${1:?q1 或 q3}
cp $P/$v/intro.* $P/$v/outro.* $P/ && cp $P/$v/voice.json $P/voice.json && echo "店長聲音換成 $v"
