"""選角頁第五輪：依角色分組（女兒旁白／阿嬤／孫子），VoAI 台灣聲優＋Qwen 情感版，每組單選。"""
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
def d2(s): return [f"voai/d_{s}_a.wav", f"voai/d_{s}_b.wav"]
ROLES = [
  ("narr", "女兒（旁白）", "「媽總說沒關係，可是我知道，她很想聽清楚。」「這次，換我陪她去做聽力檢查。」", [
    ("VoAI 郁茹", "35 歲，第一句用「難過」風格", d2("郁茹")),
    ("VoAI 怡婷", "32 歲，第一句用「難過」風格", d2("怡婷")),
    ("VoAI 喬喬", "30 歲，第一句用「難過」風格", d2("喬喬")),
    ("VoAI 娜娜", "32 歲，第一句用「難過」風格（第二句「聽力」請確認）", d2("娜娜")),
    ("VoAI 秀琴", "45 歲（第二句「換我」請確認）", d2("秀琴")),
    ("VoAI 惠婷", "42 歲", d2("惠婷")),
    ("VoAI 佳雯", "38 歲", d2("佳雯")),
    ("VoAI 雅琪", "36 歲", d2("雅琪")),
    ("Qwen Serena 情感版", "你說不錯的那版（大陸模型）", ["qwen4_serena_a_s1.wav", "qwen4_serena_b_s1.wav"]),
    ("Qwen Vivian 情感版", "你說不錯的那版（大陸模型）", ["qwen4_vivian_a_s1.wav", "qwen4_vivian_b_s1.wav"]),
    ("Qwen 逐項格式女兒", "照你貼的格式寫角色卡，口音欄寫「台灣腔國語、不捲舌」", ["st_daughter_a_s1.wav", "st_daughter_b_s1.wav"]),
  ]),
  ("grandma", "阿嬤", "「乖孫，過來讓阿嬤看看。」", [
    ("VoAI 春枝", "67 歲", ["voai/g_春枝.wav"]),
    ("VoAI 美霞", "70 歲", ["voai/g_美霞.wav"]),
    ("Qwen 逐項格式阿嬤", "角色卡：七十多歲、溫和慈祥、略帶沙啞", ["st_grandma_g_s2.wav"]),
    ("Qwen 描述阿嬤", "七十歲左右、柔和偏低、滿臉笑意", ["cast_vd_grandma2.wav"]),
  ]),
  ("kid", "孫子（或孫女）", "「阿嬤！阿嬤！我回來了！」", [
    ("VoAI 辰辰", "7 歲男孩", ["voai/k_辰辰.wav"]),
    ("VoAI 子睿", "5 歲男孩", ["voai/k_子睿.wav"]),
    ("Qwen 逐項格式男孩", "角色卡：五六歲、偏高清脆、活潑黏人", ["st_boy_ama_s1.wav"]),
    ("Qwen 官方寫法男孩", "照官方示範寫法：天真稚嫩、音調偏高、興奮雀躍", ["cast_vd_boy3_s1.wav"]),
    ("Qwen 孫女（自然版）", "改成孫女的話：天真自然的小女孩", ["cast_vd_girl_natural_s1.wav"]),
    ("Qwen 孫女（官方原句）", "你在官方頁聽到的那段指令", ["cast_vd_girl_official_s1.wav"]),
  ]),
]
secs = []
for key, title, line, items in ROLES:
    cards = "".join(f'''
      <article class="cand" data-group="{key}" data-label="{name}">
        <header><span class="who">{name}</span></header>
        <p class="note">{desc}</p>
        <audio controls preload="metadata" src="data:audio/mp4;base64,{b64(files)}"></audio>
        <label class="pick"><input type="radio" name="{key}" id="{key}-{i}" value="{name}"> 選這位當{title.split("（")[0]}</label>
      </article>''' for i, (name, desc, files) in enumerate(items))
    secs.append(f'''
  <section aria-labelledby="h-{key}">
    <h2 id="h-{key}">{title}・{len(items)} 位</h2>
    <p class="note">台詞：{line}</p>
    <div class="cands">{cards}</div>
  </section>''')
t = open("blind_page_template3.html").read()
style = re.search(r"<style>.*?</style>", t, re.S).group(0)
html = f'''<title>配音選角</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&family=IBM+Plex+Mono:wght@500;600&display=swap">
{style}
<main class="wrap">
  <header style="display:grid;gap:8px">
    <span class="eyebrow">睿聲助聽器中正店・短片配音</span>
    <h1>配音選角：女兒、阿嬤、孫子</h1>
    <p class="lede">VoAI 是台灣廠商的台灣聲優；Qwen 是你說感情不錯的大陸模型。每個角色選一位，按最下面的「複製結果」貼回對話。全部樣本都用語音辨識檢查過，念錯、糊掉的已先淘汰。</p>
  </header>
  {"".join(secs)}
  <section class="result" aria-labelledby="h-res">
    <h2 id="h-res">你的選角</h2>
    <label for="memo" class="note">想補充的話（例如「郁茹再慢一點」「孫子改孫女」）</label>
    <textarea id="memo" placeholder="可以不填"></textarea>
    <pre id="summary">女兒：還沒選</pre>
    <button type="button" id="copy">複製結果</button>
    <p class="note" id="copy-msg" aria-live="polite"></p>
  </section>
</main>
<script>
(function () {{
  const summary = document.getElementById('summary'), memo = document.getElementById('memo'), msg = document.getElementById('copy-msg');
  const roles = [['narr', '女兒'], ['grandma', '阿嬤'], ['kid', '孫子']];
  function picked(n) {{ const e = document.querySelector('input[name="' + n + '"]:checked'); return e ? e.value : null; }}
  function render() {{
    const m = memo.value.trim();
    summary.textContent = '配音選角結果\\n' + roles.map(function (r) {{ return r[1] + '：' + (picked(r[0]) || '還沒選'); }}).join('\\n') + (m ? '\\n備註：' + m : '');
    document.querySelectorAll('.cand').forEach(function (c) {{ c.classList.toggle('is-picked', picked(c.dataset.group) === c.dataset.label); }});
  }}
  document.addEventListener('change', render);
  memo.addEventListener('input', render);
  document.getElementById('copy').addEventListener('click', function () {{
    const done = function () {{ msg.textContent = '已複製，貼回對話就可以了。'; }};
    const fallback = function () {{
      const r = document.createRange(); r.selectNodeContents(summary);
      const s = window.getSelection(); s.removeAllRanges(); s.addRange(r);
      msg.textContent = '已選取結果文字，請長按或按 Ctrl+C 複製。';
    }};
    try {{ navigator.clipboard.writeText(summary.textContent).then(done, fallback); }} catch (e) {{ fallback(); }}
  }});
  document.addEventListener('play', function (e) {{
    document.querySelectorAll('audio').forEach(function (a) {{ if (a !== e.target) a.pause(); }});
  }}, true);
  render();
}})();
</script>
'''
open(OUT, "w").write(html)
print(OUT, len(html) // 1000, "KB")
