"""配音盲聽頁（2026-11-14 john：「我比較擔心配音，要慎重挑選模型處理」）。
把候選聲音轉成 AAC 嵌進一頁 HTML（不寫模型名稱，只標代號）；代號對照表另存本機 blind_key.json，不上網頁。
"""
import base64
import json
import os
import random
import subprocess
import tempfile

import imageio_ffmpeg

V = "/mnt/hdd/studio/voice/20261114"
OUT = "/tmp/claude-0/-home-john/90b3fe7c-cd1d-43e4-820b-74aa7971705e/scratchpad/voice_test/配音盲聽.html"
FF = imageio_ffmpeg.get_ffmpeg_exe()

NARR = {  # 候選旁白：台詞＝a＋b 兩句接起來；另附讀音檢查句
    "qwen_n1": (["qwen_n1_a_s1.wav", "qwen_n1_b_s1.wav"], "qwen_n1_chk_s1.wav"),
    "qwen_n2": (["qwen_n2_a_s1.wav", "qwen_n2_b_s1.wav"], "qwen_n2_chk_s1.wav"),
    "breezy_n1": (["breezy_n1_a.wav", "breezy_n1_b.wav"], "breezy_n1_chk.wav"),
    "breezy_n2": (["breezy_n2_a.wav", "breezy_n2_b.wav"], "breezy_n2_chk.wav"),
}
BOY = {"qwen_boy_s1": "qwen_boy_ama_s1.wav", "qwen_boy_s2": "qwen_boy_ama_s2.wav", "breezy_boy": "breezy_boy_ama.wav"}


def aac_b64(files, gap=0.6):
    """幾個 wav 接起來（中間停 gap 秒）→ AAC m4a → base64。"""
    with tempfile.TemporaryDirectory() as d:
        out = f"{d}/a.m4a"
        ins, fl = [], []
        for i, f in enumerate(files):
            ins += ["-i", f"{V}/{f}"]
            fl.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=mono,apad=pad_dur={gap if i < len(files) - 1 else 0}[a{i}]")
        fl.append("".join(f"[a{i}]" for i in range(len(files))) + f"concat=n={len(files)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]")
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + ins +
                       ["-filter_complex", ";".join(fl), "-map", "[o]", "-c:a", "aac", "-b:a", "96k", out], check=True)
        return base64.b64encode(open(out, "rb").read()).decode()


random.seed(int.from_bytes(os.urandom(4), "big"))
narr_keys = list(NARR); random.shuffle(narr_keys)
boy_keys = list(BOY); random.shuffle(boy_keys)
key = {"旁白": {chr(65 + i): k for i, k in enumerate(narr_keys)}, "孫子": {str(i + 1): k for i, k in enumerate(boy_keys)}}
json.dump(key, open(f"{V}/blind_key.json", "w"), ensure_ascii=False, indent=1)

narr_cards = []
for i, k in enumerate(narr_keys):
    lab = chr(65 + i)
    main, chk = NARR[k]
    narr_cards.append(f"""
    <article class="cand" data-group="narr" data-label="{lab}">
      <header><span class="tag">{lab}</span><span class="who">旁白候選 {lab}</span></header>
      <div class="clip"><span class="cue">台詞</span><audio controls preload="metadata" src="data:audio/mp4;base64,{aac_b64(main)}"></audio></div>
      <div class="clip"><span class="cue">讀音檢查</span><audio controls preload="metadata" src="data:audio/mp4;base64,{aac_b64([chk])}"></audio></div>
      <label class="pick"><input type="radio" name="narr" id="narr-{lab}" value="{lab}"> 選這個旁白</label>
    </article>""")
boy_cards = []
for i, k in enumerate(boy_keys):
    lab = str(i + 1)
    boy_cards.append(f"""
    <article class="cand small" data-group="boy" data-label="{lab}">
      <header><span class="tag">{lab}</span><span class="who">孫子候選 {lab}</span></header>
      <div class="clip"><span class="cue">阿嬤！</span><audio controls preload="metadata" src="data:audio/mp4;base64,{aac_b64([BOY[k]])}"></audio></div>
      <label class="pick"><input type="radio" name="boy" id="boy-{lab}" value="{lab}"> 選這個孫子</label>
    </article>""")

html = open(os.path.join(os.path.dirname(__file__), "blind_page_template.html")).read()
html = html.replace("{{NARR_CARDS}}", "".join(narr_cards)).replace("{{BOY_CARDS}}", "".join(boy_cards))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(html)
print(OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")
