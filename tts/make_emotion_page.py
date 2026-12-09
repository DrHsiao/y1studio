"""第四輪：情感對照頁（之前＝平順指令＋繁體；這次＝情感指令＋簡體）。"""
import base64, re, subprocess, tempfile, imageio_ffmpeg
V = "/mnt/hdd/studio/voice/20261114"
OUT = "/tmp/claude-0/-home-john/90b3fe7c-cd1d-43e4-820b-74aa7971705e/scratchpad/voice_test/配音盲聽.html"
FF = imageio_ffmpeg.get_ffmpeg_exe()
def b64(files, gap=0.6):
    with tempfile.TemporaryDirectory() as d:
        ins, fl = [], []
        for i, f in enumerate(files):
            ins += ["-i", f"{V}/{f}"]
            fl.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=mono,apad=pad_dur={gap if i < len(files)-1 else 0}[a{i}]")
        fl.append("".join(f"[a{i}]" for i in range(len(files))) + f"concat=n={len(files)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]")
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + ins + ["-filter_complex", ";".join(fl), "-map", "[o]",
                        "-c:a", "aac", "-b:a", "96k", f"{d}/a.m4a"], check=True)
        return base64.b64encode(open(f"{d}/a.m4a", "rb").read()).decode()
def clip(label, files):
    return f'<div class="clip"><span class="cue">{label}</span><audio controls preload="metadata" src="data:audio/mp4;base64,{b64(files)}"></audio></div>'
cards = []
for spk, desc in (("serena", "溫暖、溫柔的年輕女聲"), ("vivian", "明亮、帶點個性的年輕女聲")):
    cards.append(f'''
    <article class="cand" data-group="narr" data-label="{spk}">
      <header><span class="tag">{spk[0].upper()}</span><span class="who">{spk.capitalize()}（{desc}）</span></header>
      {clip("之前", [f"qwen3_cv_{spk}_a.wav", f"qwen3_cv_{spk}_b.wav"])}
      {clip("這次 1", [f"qwen4_{spk}_a_s1.wav", f"qwen4_{spk}_b_s1.wav"])}
      {clip("這次 2", [f"qwen4_{spk}_a_s2.wav", f"qwen4_{spk}_b_s2.wav"])}
      <div class="pickrow">
        <label class="pick"><input type="radio" name="narr" id="p-{spk}-1" value="{spk.capitalize()} 這次 1"> 這次 1</label>
        <label class="pick"><input type="radio" name="narr" id="p-{spk}-2" value="{spk.capitalize()} 這次 2"> 這次 2</label>
      </div>
    </article>''')
t = open("blind_page_template3.html").read()
t = t.replace("<h1>配音盲聽第三輪：年輕、沒有口音的聲音</h1>", "<h1>配音第四輪：加入感情</h1>")
t = re.sub(r'<p class="lede">.*?</p>', '<p class="lede">先前聽起來沒感情，是因為我給的指令寫「語氣溫柔、平順自然」，等於要它念平。這一輪照官方範例改用具體情緒：第一句「心疼、微微哽咽、放慢」，第二句「溫柔而堅定、帶一點釋懷」。每位都有「之前」和兩個「這次」可以對照。口音仍是大陸模型，這輪先比感情。</p>', t, count=1, flags=re.S)
t = re.sub(r'\n  <section class="listen".*?</section>\n', '\n', t, flags=re.S)
t = t.replace("旁白・{{N}} 位候選", "旁白・2 位聲音").replace("{{NARR_NOTE}}", "台詞：「媽總說沒關係，可是我知道，她很想聽清楚。」「這次，換我陪她去做聽力檢查。」八個新樣本用語音辨識檢查，全部一字不差。")
t = t.replace("{{NARR_CARDS}}", "".join(cards)).replace("配音盲聽第三輪結果", "配音第四輪結果")
t = t.replace(".pick {", ".pickrow { display: flex; gap: 18px; flex-wrap: wrap; }\n.pick {")
t = t.replace("c.classList.toggle('is-picked', g === c.dataset.label);", "c.classList.toggle('is-picked', !!g && g.toLowerCase().indexOf(c.dataset.label) === 0);")
open(OUT, "w").write(t)
print(OUT, len(t) // 1000, "KB")
