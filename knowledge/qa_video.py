"""知識影片品質檢查（2026-11-15 john：「其餘不專業的地方……給予指導，以後不要再發生」）。
用法：qa_video.py <資料夾>　→ 結果寫 <資料夾>/qa.json；有任何一項不過 exit 1（render_slides.py 就不會放進成品資料夾）。
每一項對應 影片規範.md 的一條。
"""
import json
import os
import re
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import ImageFont

FF = imageio_ffmpeg.get_ffmpeg_exe()
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BRAND = "/home/john/studio/knowledge/assets/brand"
STORE = "睿聲助聽器中正店"
W, H = 1280, 720
# 畫面上不能出現的字：AI 聲明（john 11-15 不要）、太離譜的錯誤做法、醫療器材法規禁用詞
BANNED = ["AI", "合成", "配音為", "微波", "療效", "改善聽力", "保證", "最好", "第一", "唯一", "免費", "優惠",
          "折扣", "價格", "贈品", "抽獎", "預防失智", "延緩", "治好", "恢復聽力", "立刻聽", "ReSound", "Phonak",
          "Widex", "Signia", "Oticon", "Starkey", "Unitron", "Bernafon"]


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main(d):
    video = f"{d}/knowledge.mp4"
    spec = json.load(open(f"{d}/spec.json"))
    manifest = json.load(open(f"{d}/manifest.json"))
    slides = json.load(open(f"{d}/slides.json"))["slides"]
    st = spec.get("style", {})
    res = []

    def check(name, ok, detail=""):
        res.append({"項目": name, "通過": bool(ok), "說明": detail})

    # 1. 基本規格
    info = run([FF, "-hide_banner", "-i", video]).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0
    check("尺寸 1280×720", f"{W}x{H}" in info)
    check("有聲音", "Audio:" in info)
    check("長度 20～120 秒", 20 <= dur <= 120, f"{dur:.1f} 秒")

    # 2. 每一頁都有圖、不能太糊
    miss = [x["slide"] for x in manifest if not (x.get("source") and os.path.exists(x["source"]))]
    check("每一頁都有圖", not miss, f"缺圖：{miss}" if miss else f"{len(manifest)} 頁")
    # 11-23 john：FB 和分享連結的縮圖用第 1 幀 → 第一個畫面一定要有標題；開頭片段只用自己的角色（不用 Pexels 外國人）
    first = manifest[0]
    check("第 1 幀就有標題", bool(first.get("text_lines")), f"第一段：{first.get('slide')} {first.get('kind')}")
    # 11-23 20:0x john：先店長（打招呼＋大綱）→ AI 內容 → 店長結尾，不要太短的穿插
    seq = [x.get("voice") == "mgr" for x in manifest if x.get("slide") != "end"]
    if any(seq):
        flips = sum(1 for a_, b_ in zip(seq, seq[1:]) if a_ != b_)
        check("店長開頭、AI 內容、店長結尾（中間不穿插）", seq[0] and seq[-1] and flips == 2, str(["店長" if v else "AI" for v in seq]))
    check("開頭動態只用自己的角色", not any(x.get("kind") == "stock_video" or "/pexels/" in str(x.get("source", "")) for x in manifest))
    blur = [(x["slide"], x["upscale"]) for x in manifest if x.get("upscale", 1) > 1.5 and x["kind"] != "store"]
    check("圖片沒有過度放大（≤1.5 倍；片尾壓暗的門市照除外）", not blur, str(blur) if blur else "")
    bad_prod = [x["source"] for x in manifest if x["kind"] == "product" and not x["source"].startswith(f"{BRAND}/products/")]
    check("商品照只用審過沒有品牌字的", not bad_prod, str(bad_prod) if bad_prod else "")
    bad_cut = [(x["slide"], x.get("cutout_ratio")) for x in manifest if x["kind"] == "product" and (x.get("cutout_ratio") or 0) < 0.2]
    check("商品照有去背（沒有白框）", not bad_cut, str(bad_cut) if bad_cut else "")
    orphan = [(x["slide"], ln) for x in manifest for ln in x.get("text_lines", [])
              if len(x.get("text_lines", [])) > 1 and len(ln.strip("，、；：。！？ ")) <= 1]
    check("畫面文字斷行沒有孤字", not orphan, str(orphan) if orphan else "")
    led = manifest[-1].get("led_text", [])
    led = " ／ ".join(led) if isinstance(led, list) else led
    gift = [w for w in ["送", "贈", "免費", "優惠", "折", "抽獎", "禮", "價", "聽力師"] + BANNED if w and w in led]
    check("片尾跑馬燈：本業句＋公益宣導，沒有贈品、價格、聽力師字眼", not gift and "／" in led, f"{led} {gift if gift else ''}")
    souv = [x for x in led.split(" ／ ") if "紀念品" in x and any(w in x for w in ("檢查", "試戴", "驗配", "購買", "買", "配戴"))]
    check("紀念品只綁「參觀」，不和檢查、試戴、購買放在一起", not souv, str(souv) if souv else "")
    end = manifest[-1]
    last_sub = max((ln["at"] + ln["dur"] + 0.25 for ln in spec.get("lines", [])), default=0)
    end_start = dur - end.get("dur", 0)
    check("片尾資訊在字幕收掉後才出現", end_start + end.get("info_reveal", 99) >= last_sub - 0.05,
          f"字幕到 {last_sub:.1f} 秒、資訊 {end_start + end.get('info_reveal', 0):.1f} 秒出現")
    end = manifest[-1]
    check("片尾是門市資訊卡、店名正確", end.get("slide") == "end" and end.get("text") == STORE, str(end.get("text")))

    # 3. 純色／黑畫面：每 0.5 秒取一張，畫面上方 80%（避開字幕）幾乎沒有變化就算純色，連續 1 秒以上不過
    raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-i", video, "-vf", "fps=2,scale=160:90,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160)[:, :72, :]
    flat = [i for i, f in enumerate(frames) if f.std() < 8 or f.mean() < 10]
    runs, cur = [], []
    for i in flat:
        if cur and i != cur[-1] + 1:
            runs.append(cur)
            cur = []
        cur.append(i)
    if cur:
        runs.append(cur)
    long_runs = [(r[0] / 2, len(r) / 2) for r in runs if len(r) >= 2]
    check("沒有純色或黑畫面", not long_runs, "；".join(f"{a:.1f} 秒起 {b:.1f} 秒" for a, b in long_runs))

    # 4. 字幕：每行在畫面內、字數、行數、句尾不留標點
    ass_path = os.path.splitext(video)[0] + ".ass"
    sub_size = st.get("sub_size", round(H * 0.068))
    probe = ImageFont.truetype(REG, 100, index=3)
    a, dsc = probe.getmetrics()
    em = sub_size * 100 / (a + dsc)                        # libass 依字型上下高度縮放，換算成實際字寬
    f = ImageFont.truetype(REG, max(1, round(em)), index=3)
    too_wide, too_many, punct = [], [], []
    subs_text = []
    for line in open(ass_path, encoding="utf-8"):
        if not line.startswith("Dialogue:") or ",Sub," not in line:
            continue
        text = line.rstrip("\n").split(",", 9)[9]
        rows = text.split("\\N")
        subs_text.append(text)
        if len(rows) > 2:
            too_many.append(text)
        for r in rows:
            if f.getlength(r) > W - 2 * 60 or len(r) > st.get("sub_max", 99):
                too_wide.append(r)
            if r and r[-1] in "，。、；：":
                punct.append(r)
    check("字幕每行都在畫面內", not too_wide, "；".join(too_wide[:3]))
    check("字幕每個畫面最多兩行", not too_many, "；".join(too_many[:3]))
    check("字幕句尾不留，。", not punct, "；".join(punct[:3]))
    check("字幕字夠大（實際字寬 ≥ 34px）", em >= 34, f"{em:.0f}px")

    # 5. 禁用文字（字幕＋畫面上的標題條列＋片尾）
    screen = " ".join(subs_text + [s.get("title", "") + " ".join(s.get("bullets", [])) for s in slides] + [STORE])
    hit = [w for w in BANNED if w.lower() in screen.lower()]
    check("畫面和字幕沒有禁用字（AI 聲明、品牌、療效、價格…）", not hit, str(hit) if hit else "")

    # 6. 聲音：響度、峰值、旁白之間不要冷場
    lo = run([FF, "-hide_banner", "-nostats", "-i", video, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    mi = re.findall(r"I:\s+(-?[\d.]+) LUFS", lo)
    mp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lo)
    li, tp = (float(mi[-1]) if mi else -99), (float(mp[-1]) if mp else 0)
    check("響度 -16±1.5 LUFS", abs(li + 16) <= 1.5, f"{li:.1f} LUFS")
    check("峰值 ≤ -1 dBTP", tp <= -1.0, f"{tp:.1f}")
    lines = spec.get("lines", [])
    gaps = [round(b["at"] - (a_["at"] + a_["dur"]), 2) for a_, b in zip(lines, lines[1:])]
    check("旁白之間空白 ≤ 2.5 秒", all(g <= 2.5 for g in gaps), f"最長 {max(gaps or [0]):.1f} 秒")

    # 7. 抽格總覽（每 2 秒一格）給人看：自動檢查抓不到「好不好看」，11-15 第一版全過但商品白框、孤字都是人眼看到的
    run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", video, "-vf",
         "fps=1/2,scale=426:-1,tile=4x6", "-frames:v", "1", f"{d}/qa_sheet.jpg"])

    ok = all(x["通過"] for x in res)
    json.dump({"通過": ok, "檢查": res}, open(f"{d}/qa.json", "w"), ensure_ascii=False, indent=1)
    for x in res:
        print(("✅" if x["通過"] else "❌"), x["項目"], x["說明"])
    print("品質檢查：" + ("全部通過" if ok else "沒過"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(sys.argv[1])
