"""選角試聽頁：9 個預設聲音＋阿嬤、孫子（文字描述做的聲音）。每張卡可勾「可以用」，最後複製名單。"""
import base64, re, subprocess, tempfile, imageio_ffmpeg
V = "/mnt/hdd/studio/voice/20261114"
OUT = "/tmp/claude-0/-home-john/90b3fe7c-cd1d-43e4-820b-74aa7971705e/scratchpad/voice_test/配音盲聽.html"
FF = imageio_ffmpeg.get_ffmpeg_exe()
def b64(f):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", f"{V}/{f}", "-af", "loudnorm=I=-16:TP=-1.5",
                        "-ac", "1", "-c:a", "aac", "-b:a", "96k", f"{d}/a.m4a"], check=True)
        return base64.b64encode(open(f"{d}/a.m4a", "rb").read()).decode()
GROUPS = [
  ("可用：中文母語、沒有地方腔", "台詞：「媽總說沒關係，可是我知道，她很想聽清楚。」（心疼、微微哽咽）", [
    ("Serena", "cast_cv_serena.wav", "溫暖、溫柔的年輕女聲", "女兒、旁白"),
    ("Vivian", "cast_cv_vivian.wav", "明亮、帶點個性的年輕女聲", "女兒、年輕店員"),
    ("Uncle_Fu", "cast_cv_uncle_fu.wav", "低沉、溫潤的成熟男聲", "爸爸、阿公"),
  ]),
  ("不建議：地方腔重", "同一句台詞，聽聽看捲舌和兒化音", [
    ("Dylan", "cast_cv_dylan.wav", "北京年輕男聲", "北京腔"),
    ("Eric", "cast_cv_eric.wav", "成都男聲", "四川腔"),
  ]),
  ("不建議：外語母語", "這四位的母語不是中文，念中文會帶外國腔", [
    ("Ryan", "cast_cv_ryan.wav", "英文男聲", "英文母語"),
    ("Aiden", "cast_cv_aiden.wav", "美式英文男聲", "英文母語"),
    ("Ono_Anna", "cast_cv_ono_anna.wav", "日文女聲", "日文母語"),
    ("Sohee", "cast_cv_sohee.wav", "韓文女聲", "韓文母語"),
  ]),
  ("新角色：用文字描述做的聲音", "預設聲音沒有老人和小孩，這幾位是照描述做出來的；「阿嬤」照你指定的「阿罵」音", [
    ("阿嬤 1", "cast_vd_grandma1.wav", "七十多歲、溫和慈祥、略帶沙啞、帶感動", "「乖孫，過來讓阿嬤看看。」"),
    ("阿嬤 2", "cast_vd_grandma2.wav", "七十歲左右、柔和偏低、滿臉笑意", "「乖孫，過來讓阿嬤看看。」"),
    ("孫子 1", "cast_vd_boy1.wav", "五歲左右、稚嫩清脆、遠遠大聲喊", "「阿嬤！」"),
    ("孫子 2", "cast_vd_boy2.wav", "六歲左右、可愛有活力、放學進門", "「阿嬤！我回來了！」"),
  ]),
]
secs = []
for gi, (title, note, items) in enumerate(GROUPS):
    cards = []
    for name, f, desc, role in items:
        cid = re.sub(r"\W", "", name) or f"g{gi}"
        cards.append(f'''
      <article class="cand" data-label="{name}">
        <header><span class="who">{name}</span><span class="role">{role}</span></header>
        <p class="note">{desc}</p>
        <audio controls preload="metadata" src="data:audio/mp4;base64,{b64(f)}"></audio>
        <label class="pick"><input type="checkbox" name="ok" id="ok-{gi}-{cid}" value="{name}"> 可以用</label>
      </article>''')
    secs.append(f'''
  <section aria-labelledby="h-g{gi}">
    <h2 id="h-g{gi}">{title}</h2>
    <p class="note">{note}</p>
    <div class="cands">{"".join(cards)}</div>
  </section>''')
t = open("blind_page_template3.html").read()
style = re.search(r"<style>.*?</style>", t, re.S).group(0)
style = style.replace(".pick {", ".role { color: var(--muted); font-size: .9rem; margin-left: auto; }\n.cand header { flex-wrap: wrap; }\n.pick {")
html = f'''<title>配音選角</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&family=IBM+Plex+Mono:wght@500;600&display=swap">
{style}
<main class="wrap">
  <header style="display:grid;gap:8px">
    <span class="eyebrow">睿聲助聽器中正店・短片配音</span>
    <h1>配音選角：哪些聲音可以用</h1>
    <p class="lede">全部用新方法做的：台詞和語氣指令用簡體送進模型、寫具體情緒。每位聽完，覺得可以就勾「可以用」，最後按「複製結果」把名單貼回對話。</p>
  </header>
  {"".join(secs)}
  <section class="result" aria-labelledby="h-res">
    <h2 id="h-res">你的選角名單</h2>
    <label for="memo" class="note">想補充的話（例如「阿嬤 1 太老」「Uncle_Fu 演阿公可以」）</label>
    <textarea id="memo" placeholder="可以不填"></textarea>
    <pre id="summary">可以用：還沒勾</pre>
    <button type="button" id="copy">複製結果</button>
    <p class="note" id="copy-msg" aria-live="polite"></p>
  </section>
</main>
<script>
(function () {{
  const summary = document.getElementById('summary'), memo = document.getElementById('memo'), msg = document.getElementById('copy-msg');
  function render() {{
    const ok = Array.from(document.querySelectorAll('input[name="ok"]:checked')).map(function (e) {{ return e.value; }});
    const m = memo.value.trim();
    summary.textContent = '配音選角結果\\n可以用：' + (ok.length ? ok.join('、') : '還沒勾') + (m ? '\\n備註：' + m : '');
    document.querySelectorAll('.cand').forEach(function (c) {{ c.classList.toggle('is-picked', ok.indexOf(c.dataset.label) >= 0); }});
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
