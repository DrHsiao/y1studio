"""衛教影片直式短版（YouTube Shorts／Facebook Reels）。用法：make_short.py <資料夾>

12-02 john：「以後標準版和 shorts 都出，shorts 可以精簡。facebook 的 reel 也同步推送」。
做法：不重畫、不重配音，直接用標準版 QA 過的鏡頭（<資料夾>/v2/*.mp4）和旁白重新組：
- 精簡：拿掉店長講大綱那段（約 13 秒，內容和後面重複）；總長超過 60 秒再拿掉店長結尾。上限 90 秒（Reels API 規定）。
- 直式 1080×1920：上方「聽力小知識＋大標題」（第 1 幀就有標題，分享縮圖用第 1 幀）；中間放原本橫式畫面（1280→1080，只縮小不放大）；
  上下空白用同一鏡頭放大模糊、壓暗補滿；字幕放大、放在畫面下方，避開 Reels／Shorts 右側按鈕和底部說明欄。
- 標準版 QA 沒過就不做；短版自己的 QA（qa_short.json、qa_sheet_short.jpg）沒過就不放進成品資料夾。
成品：/mnt/hdd/studio/final/knowledge/shorts/<日期>_<草稿id>_<題目>_short.mp4（19:30 post_knowledge_daily.py 會一起發）。
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = "/home/john/studio/knowledge"
sys.path.insert(0, ROOT)
from qa_video import BANNED  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
TC = 3
RED = (200, 32, 47)
WHITE = (255, 255, 255)
SW, SH = 1080, 1920
VY = 640                                  # 橫式畫面放的高度（1080×608，y 640～1248）
SUB_SIZE, SUB_MAX, SUB_MV = 68, 16, 400   # 字幕：實際字寬約 47px、每行最多 16 字、底邊在 y=1520（下方 400px 留給平台說明欄）
SIDE = 120                                # 左右各留 120px（右側是按讚／留言按鈕）
TARGET, LIMIT = 60.0, 90.0
FINAL = "/mnt/hdd/studio/final/knowledge/shorts"


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def probe_len(p):
    s = run([FF, "-hide_banner", "-i", p]).stderr
    h, m, sec = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s).groups()
    return int(h) * 3600 + int(m) * 60 + float(sec)


def pick_title(sp):
    post = sp.get("post") or {}
    t = (post.get("topic") or "").strip("、，。 ")
    if not t or len(t) > 14:                       # 草稿題目太長（#79 那種整句）就用第 1 頁標題
        t = sp["slides"][0]["title"]
    return t


def title_lines(dr, text, maxw):
    """大標題：一行放得下就一行，不然拆兩行（盡量平均、優先在標點後斷），字放不下就縮小。"""
    for size in (96, 88, 80, 72, 64):
        f = ImageFont.truetype(BOLD, size, index=TC)
        if dr.textlength(text, font=f) <= maxw:
            return [text], f
        best = None
        for k in range(2, len(text) - 1):
            a, b = text[:k].rstrip("，、"), text[k:].lstrip("，、")
            if len(a) < 2 or len(b) < 2:
                continue
            wa, wb = dr.textlength(a, font=f), dr.textlength(b, font=f)
            if max(wa, wb) > maxw:
                continue
            score = abs(wa - wb) - (200 if text[k - 1] in "，、？！" else 0)
            if best is None or score < best[0]:
                best = (score, [a, b])
        if best:
            return best[1], f
    raise SystemExit(f"標題太長放不下：{text}")


def header_png(title, out):
    img = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    pad, x0 = 40, 70
    tag_f = ImageFont.truetype(BOLD, 40, index=TC)
    lines, tf = title_lines(dr, title, SW - 2 * x0 - 2 * pad - 10)
    lh = int(tf.size * 1.25)
    tag_h = 40 + 24
    ph = pad + tag_h + 22 + lh * len(lines) + pad - int(tf.size * 0.25)
    y0 = VY - 36 - ph                                   # 面板底邊離橫式畫面 36px
    lay = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x0, y0, SW - x0, y0 + ph], 28, fill=(16, 18, 20, 190))
    img.alpha_composite(lay)
    dr = ImageDraw.Draw(img)
    dr.rectangle([x0, y0 + 30, x0 + 8, y0 + ph - 30], fill=RED)
    y = y0 + pad
    tw = dr.textlength("聽力小知識", font=tag_f)
    dr.rounded_rectangle([x0 + pad, y - 6, x0 + pad + tw + 36, y + 40 + 18], 22, fill=RED)
    dr.text((x0 + pad + 18, y), "聽力小知識", font=tag_f, fill=WHITE)
    y += tag_h + 22
    for ln in lines:
        dr.text((x0 + pad, y), ln, font=tf, fill=WHITE)
        y += lh
    img.save(out)
    return lines, y0


def vertical(src, header, out, fps):
    fc = (f"[0:v]split=2[a][b];"
          f"[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,gblur=sigma=8,"
          f"scale={SW}:{SH}:flags=bilinear,eq=brightness=-0.22:saturation=0.75[bg];"
          f"[b]scale={SW}:-2:flags=lanczos[fg];[bg][fg]overlay=0:{VY}[base];"
          f"[base][1:v]overlay=0:0:shortest=1,fps={fps},format=yuv420p[v]")
    r = run(["nice", "-n", "15", FF, "-hide_banner", "-y", "-i", src, "-loop", "1", "-i", header,
             "-filter_complex", fc, "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "16", "-preset", "medium", out])
    if r.returncode:
        raise SystemExit(r.stderr[-1500:])


def qa(d, out, title, spec):
    res = []

    def check(name, ok, detail=""):
        res.append({"項目": name, "通過": bool(ok), "說明": detail})

    info = run([FF, "-hide_banner", "-i", out]).stderr
    dur = probe_len(out)
    check("尺寸 1080×1920（直式）", f"{SW}x{SH}" in info)
    check("有聲音", "Audio:" in info)
    check(f"長度 15～{LIMIT:.0f} 秒（Reels 上限 90 秒）", 15 <= dur <= LIMIT, f"{dur:.1f} 秒")
    check("第 1 幀就有標題（上方大標題整支都在）", bool(title), title)
    # 字幕：寬度要避開左右按鈕區、最多兩行、句尾不留標點、字夠大
    probe = ImageFont.truetype(REG, 100, index=TC)
    a, dsc = probe.getmetrics()
    em = SUB_SIZE * 100 / (a + dsc)
    f = ImageFont.truetype(REG, max(1, round(em)), index=TC)
    too_wide, too_many, punct, subs = [], [], [], []
    for line in open(os.path.splitext(out)[0] + ".ass", encoding="utf-8"):
        if not line.startswith("Dialogue:") or ",Sub," not in line:
            continue
        text = line.rstrip("\n").split(",", 9)[9]
        subs.append(text)
        rows = text.split("\\N")
        if len(rows) > 2:
            too_many.append(text)
        for r in rows:
            if f.getlength(r) > SW - 2 * SIDE or len(r) > SUB_MAX:
                too_wide.append(r)
            if r and r[-1] in "，。、；：":
                punct.append(r)
    check(f"字幕每行在中間 {SW - 2 * SIDE}px 內（不被右側按鈕擋到）", not too_wide, "；".join(too_wide[:3]))
    check("字幕每個畫面最多兩行", not too_many, "；".join(too_many[:3]))
    check("字幕句尾不留，。", not punct, "；".join(punct[:3]))
    check("字幕字夠大（實際字寬 ≥ 40px）", em >= 40, f"{em:.0f}px")
    hit = [w for w in BANNED if w.lower() in (" ".join(subs) + title).lower()]
    check("標題和字幕沒有禁用字", not hit, str(hit) if hit else "")
    lo = run([FF, "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    mi = re.findall(r"I:\s+(-?[\d.]+) LUFS", lo)
    mp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lo)
    li, tp = (float(mi[-1]) if mi else -99), (float(mp[-1]) if mp else 0)
    check("響度 -16±1.5 LUFS", abs(li + 16) <= 1.5, f"{li:.1f} LUFS")
    check("峰值 ≤ -1 dBTP", tp <= -1.0, f"{tp:.1f}")
    lines = spec["lines"]
    gaps = [round(b["at"] - (a_["at"] + a_["dur"]), 2) for a_, b in zip(lines, lines[1:])]
    check("旁白之間空白 ≤ 2.5 秒", all(g <= 2.5 for g in gaps), f"最長 {max(gaps or [0]):.1f} 秒")
    # 純色／黑畫面：只看中間橫式畫面那一塊
    raw = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-i", out, "-vf",
                          f"fps=2,crop={SW}:608:0:{VY},scale=160:90,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160)[:, :72, :]
    flat = [i for i, fr in enumerate(frames) if fr.std() < 8 or fr.mean() < 10]
    longest, cur, prev = 0, 0, None
    for i in flat:
        cur = cur + 1 if prev is not None and i == prev + 1 else 1
        longest, prev = max(longest, cur), i
    check("沒有純色或黑畫面", longest < 2, f"最長 {longest / 2:.1f} 秒" if longest else "")
    n = math.ceil(dur / 2)
    run([FF, "-hide_banner", "-loglevel", "error", "-y", "-i", out, "-vf",
         f"fps=1/2,scale=216:384,tile=8x{max(1, math.ceil(n / 8))}", "-frames:v", "1", f"{d}/qa_sheet_short.jpg"])
    ok = all(x["通過"] for x in res)
    json.dump({"通過": ok, "檢查": res}, open(f"{d}/qa_short.json", "w"), ensure_ascii=False, indent=1)
    for x in res:
        print(("✅" if x["通過"] else "❌"), x["項目"], x["說明"])
    print("短版品質檢查：" + ("全部通過" if ok else "沒過"), flush=True)
    return ok, dur


def main(d):
    d = d.rstrip("/")
    q = json.load(open(f"{d}/qa.json"))
    if not q.get("通過"):
        sys.exit("標準版品質檢查沒過，不做短版")
    sp = json.load(open(f"{d}/slides.json"))
    spec = json.load(open(f"{d}/spec.json"))
    man = json.load(open(f"{d}/manifest.json"))
    if len(man) != len(spec["shots"]):
        sys.exit(f"manifest {len(man)} 段和鏡頭 {len(spec['shots'])} 個對不上")
    xf = float(spec.get("xfade", 0.5))
    starts, t = [], 0.0
    for m in man:
        starts.append(t)
        t += m["dur"]
    keep = [i for i, m in enumerate(man) if m.get("slide") != "outline"]
    total = sum(man[i]["dur"] for i in keep) + xf
    if total > TARGET:
        keep2 = [i for i in keep if man[i].get("slide") != "presenter_outro"]
        if len(keep2) < len(keep):
            keep, total = keep2, sum(man[i]["dur"] for i in keep2) + xf
    if total > LIMIT:
        sys.exit(f"精簡後還有 {total:.1f} 秒，超過 Reels 上限 {LIMIT:.0f} 秒，沒做")
    work = f"{d}/short"
    os.makedirs(work, exist_ok=True)
    title = pick_title(sp)
    tl, _ = header_png(title, f"{work}/header.png")
    fps = spec.get("fps", 25)
    shots, lines, nt = [], [], 0.0
    for i in keep:
        s0, dur = starts[i], man[i]["dur"]
        out = f"{work}/{os.path.basename(spec['shots'][i])}"
        vertical(spec["shots"][i], f"{work}/header.png", out, fps)
        shots.append(out)
        for ln in spec["lines"]:
            if s0 <= ln["at"] < s0 + dur:
                lines.append({**ln, "at": round(ln["at"] - s0 + nt, 2)})
        nt += dur
    sspec = {"out": f"{d}/short.mp4", "size": [SW, SH], "fps": fps, "shots": shots, "lines": lines, "xfade": xf,
             "style": {"sub_size": SUB_SIZE, "sub_max": SUB_MAX, "sub_margin_v": SUB_MV}}
    json.dump(sspec, open(f"{d}/spec_short.json", "w"), ensure_ascii=False, indent=1)
    kept = [str(man[i]["slide"]) for i in keep]
    print(f"短版：標題「{'／'.join(tl)}」、用 {kept}、預估 {total:.1f} 秒", flush=True)
    r = subprocess.run(["nice", "-n", "15", "/home/john/studio/venv/bin/python", "/home/john/studio/compose_film.py",
                        f"{d}/spec_short.json"], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"短版合成失敗：{r.stdout[-500:]}{r.stderr[-1500:]}")
    ok, dur = qa(d, f"{d}/short.mp4", title, sspec)
    if not ok:
        sys.exit(f"短版品質檢查沒過，沒有放進成品資料夾：{d}/qa_short.json")
    os.makedirs(FINAL, exist_ok=True)
    topic = re.sub(r'[\\/:*?"<>|\s]+', "", (sp.get("post") or {}).get("topic", ""))[:30]
    dst = f"{FINAL}/{os.path.basename(d)}_{topic}_short.mp4"
    shutil.copyfile(f"{d}/short.mp4", dst)
    os.chmod(dst, 0o644)
    try:
        shutil.chown(dst, "john", "john")
        shutil.chown(FINAL, "john", "john")
    except Exception:  # noqa: BLE001
        pass
    print(f"短版成品：{dst}（{dur:.1f} 秒）", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
