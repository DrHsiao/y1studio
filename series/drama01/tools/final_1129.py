"""11-29 john「用店長的聲音，趕快出一版完整影片吧」→ 四支小劇場完整版（第一版）。
- 畫面＋字幕＋配音：直接用 animatic_1126 的成果（edits/animatic_1126/mtNN_動態分鏡_配音初稿.mp4、mtNN_vo.wav、mtNN_timeline.json），
  台語用字、旁白（mt03 也用店長聲音）、片長都照現在的初稿，不刪台詞。
- 聲音：11-28 選定的配樂（ACE-Step）、環境音／音效（Stable Audio 3）：audio/{bgm,amb,sfx}/。
  配樂整支墊底、有人講話時自動壓低（ducking）；環境音照每鏡在哪裡換（鏡頭交界 0.6 秒交叉淡化）；音效照劇本動作放。
- 片尾：最後一格 1 秒淡黑＋3 秒片名卡（《巷口的回聲》第 N 話），配樂在片尾收掉。
- 響度：ffmpeg loudnorm 兩段式（線性）到 -16 LUFS、峰值 -1.5 dBTP（FB／YouTube 對白片）。
- 另出四支合輯。
用法：/home/john/studio/venv_audio/bin/python final_1129.py [mt01 …]"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import uniform_filter1d
from scipy.signal import resample_poly

A = "/mnt/hdd/studio/series/drama01"
AU = f"{A}/audio"
WK = f"{A}/edits/final_1129"
ED = f"{WK}/pic"          # 完整版自己重畫一次畫面（片頭拿掉「動態分鏡・配音初稿」字樣），不動 animatic_1126 的初稿
OUT = "/mnt/hdd/studio/final/drama01"
FF = "/home/john/studio/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SR, W, H, FPS = 48000, 1280, 720, 24
FADE_BLACK, CARD = 1.0, 3.0
SERIES = "巷口的回聲"
TAG = os.environ.get("DRAMA_TAG", "_v2")      # 第一版（11-29 16:4x）檔名是 _1129，留著
NO = {"mt01": "一", "mt02": "二", "mt03": "三", "mt04": "四"}
os.makedirs(WK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

# 每鏡的環境音（key → 相對音量 dB，0＝基準 -40 dBFS 左右）
INT = {"amb_shop_interior": 0}
AMB = {
    "mt01": {1: {"amb_alley_morning": 0, "amb_breakfast": -8}, 2: {"amb_main_road": 0}, **{k: INT for k in range(3, 12)},
             12: {"amb_alley_morning": 0, "amb_breakfast": -3}},
    "mt02": {1: {"amb_alley_morning": 0, "amb_breakfast": -4}, **{k: INT for k in range(2, 10)},
             10: {"amb_shop_interior": 0, "amb_breakfast": -8, "amb_main_road": -10}},
    "mt03": {1: {"amb_alley_morning": 0, "amb_breakfast": -3}, **{k: INT for k in range(2, 10)},
             10: {"amb_alley_morning": 0, "amb_breakfast": -9}},
    "mt04": {**{k: {"amb_night_shop": 0} for k in (1, 2, 3, 7, 8, 9)},
             **{k: {"amb_shop_interior": -3} for k in (4, 5, 6)},          # 回憶畫面：白天的店
             10: {"amb_night_shop": -2, "amb_main_road": -12}, 11: {"amb_main_road": -9}},
}
# 音效：(鏡, 鏡內秒數（負數＝從鏡尾往前算）, 檔名, dB, 淡入秒)
SFX = {
    "mt01": [(3, 0.0, "sfx_glass_door", -10, 0), (6, 0.6, "sfx_water_pour", -6, 0), (9, 0.4, "sfx_sewing", -14, 1.0)],
    "mt02": [(2, 0.0, "sfx_glass_door", -10, 0), (10, -2.6, "sfx_glass_door", -12, 0)],
    "mt03": [(2, 0.0, "sfx_glass_door", -12, 0)],
    "mt04": [(10, 0.0, "sfx_garbage_truck", -4, 4.0), (10, 2.2, "sfx_shutter_down", -5, 0)],
}
# 音效最長幾秒（玻璃門檔案 6 秒尾巴太長，蓋到台詞 → 剪到 3 秒）
MAXLEN = {"sfx_glass_door": 3.0}
# mt04：垃圾車音樂一出來，配樂讓位（鏡 10 開始 2 秒淡出）
BGM_OUT_AT = {"mt04": 10}


def run(*a):
    return subprocess.run([FF, "-hide_banner", "-nostdin", *a], check=True, capture_output=True, text=True)


def load(p):
    x, sr = sf.read(p, dtype="float32", always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    x = x[:, :2]
    if sr != SR:
        g = np.gcd(sr, SR)
        x = resample_poly(x, SR // g, sr // g, axis=0).astype(np.float32)
    return x


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


def active_rms_db(x):
    """只算有聲音的部分（50ms 窗、去掉最安靜的 40%），音樂／環境音的「平常音量」。"""
    m = x.mean(axis=1)
    n = int(SR * 0.05)
    fr = m[: len(m) // n * n].reshape(-1, n)
    r = np.sqrt((fr ** 2).mean(axis=1)) + 1e-9
    keep = r[r >= np.quantile(r, 0.4)]
    return 20 * np.log10(np.sqrt(np.mean(keep ** 2)))


def loop_to(x, n, xf=1.0):
    """循環到 n 個樣本，接縫 xf 秒交叉淡化。"""
    if len(x) >= n:
        return x[:n].copy()
    k = int(SR * xf)
    out = x.copy()
    ramp = np.linspace(0, 1, k, dtype=np.float32)[:, None]
    while len(out) < n:
        out = np.concatenate([out[:-k], out[-k:] * (1 - ramp) + x[:k] * ramp, x[k:]])
    return out[:n]


def env_from_segments(n, segs, ramp=0.6):
    """segs＝[(開始秒, 結束秒, 線性增益)] → 每樣本增益，邊界 ramp 秒淡入淡出。"""
    g = np.zeros(n, np.float32)
    for a, b, v in segs:
        i, j = int(a * SR), min(n, int(b * SR))
        g[i:j] = np.maximum(g[i:j], v)
    k = int(SR * ramp)
    return uniform_filter1d(g, k, mode="nearest") if k > 1 else g


def duck_env(vo, n):
    """有人講話時配樂壓低 12 dB：20ms RMS > -45 dBFS 算講話，起 0.08 秒、放 0.5 秒。"""
    m = np.abs(vo[:n].mean(axis=1)) if len(vo) >= n else np.abs(np.pad(vo.mean(axis=1), (0, n - len(vo))))
    hop = int(SR * 0.02)
    fr = m[: len(m) // hop * hop].reshape(-1, hop)
    act = (20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9) > -45).astype(np.float32)
    act = (uniform_filter1d(act, 3) > 0.5).astype(np.float32)                       # 去掉零星雜點
    hold = np.convolve(act, np.ones(15), "same") > 0                               # 句間 0.3 秒內不放開
    tgt = np.where(hold, 10 ** (-12 / 20), 1.0).astype(np.float32)
    g = np.empty_like(tgt)
    cur = 1.0
    for i, t in enumerate(tgt):                                                   # 起快放慢
        a = 0.6 if t < cur else 0.04
        cur += (t - cur) * a
        g[i] = cur
    g = np.repeat(g, hop)
    return np.pad(g, (0, max(0, n - len(g))), constant_values=g[-1])[:n]


def end_card_frames(last_png, ep, name):
    """最後一格 1 秒淡黑，接 3 秒片名卡（淡入）。"""
    last = Image.open(last_png).convert("RGB").resize((W, H))
    card = Image.new("RGB", (W, H), (12, 11, 12))
    d = ImageDraw.Draw(card)
    f1, f2 = ImageFont.truetype(FONT_SERIF, 76, index=3), ImageFont.truetype(FONT_B, 34, index=3)   # TC 字形
    t1, t2 = f"《{SERIES}》", f"第{NO[ep]}話　{name}"
    for t, f, y in ((t1, f1, H / 2 - 62), (t2, f2, H / 2 + 44)):
        w = d.textlength(t, font=f)
        d.text(((W - w) / 2, y), t, font=f, fill=(236, 232, 231))
    black = Image.new("RGB", (W, H), (12, 11, 12))
    frames = []
    nf = int(FADE_BLACK * FPS)
    for i in range(nf):
        frames.append(Image.blend(last, black, (i + 1) / nf))
    nc = int(CARD * FPS)
    for i in range(nc):
        a = min(1.0, i / (0.6 * FPS))
        frames.append(Image.blend(black, card, a) if a < 1 else card)
    return frames


def render_picture(m):
    """11-29 第二版：animatic_1129（新配音 lively_1129、句間收緊、多段動態、片頭不寫初稿）畫到 ED。"""
    import importlib
    AN = importlib.import_module(os.environ.get("DRAMA_ANIM", "animatic_1129"))   # 12-01 快剪版：animatic_1201
    AN.OUT = ED
    AN.build(m)


def build(m):
    render_picture(m)
    tl = json.load(open(f"{ED}/{m}_timeline.json", encoding="utf-8"))
    src = f"{ED}/{m}_畫面配音.mp4"
    total = float(tl["總長秒"])
    shots = {s["鏡"]: (s["開始"], s["開始"] + s["秒"]) for s in tl["鏡頭"]}
    full = total + FADE_BLACK + CARD
    n = int(full * SR)

    # ── 片尾畫面：抽最後一格 → 做 4 秒片尾 → 跟原片接起來（重編碼一次）
    last = f"{WK}/{m}_last.png"
    run("-y", "-loglevel", "error", "-sseof", "-0.2", "-i", src, "-frames:v", "1", "-update", "1", last)
    endmp4 = f"{WK}/{m}_end.mp4"
    p = subprocess.Popen([FF, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", endmp4],
                         stdin=subprocess.PIPE)
    for fr in end_card_frames(last, m, tl["片名"]):
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    p.wait()

    # ── 聲音
    vo = load(f"{ED}/{m}_vo.wav")
    vo = np.pad(vo, ((0, max(0, n - len(vo))), (0, 0)))[:n]
    vo_db = active_rms_db(vo[: int(total * SR)])
    mix = vo.copy()

    # 配樂：平常比對白低 9 dB，講話時再壓 12 dB；開頭 1.5 秒淡入、片尾卡最後 2.5 秒淡出
    bgm = load(f"{AU}/bgm/bgm_{m}.flac")
    bgm = loop_to(bgm, n, 2.0) * 10 ** ((vo_db - 9 - active_rms_db(bgm)) / 20)
    g = duck_env(vo, n)
    t = np.arange(n) / SR
    g *= np.clip(t / 1.5, 0, 1) * np.clip((full - t) / 2.5, 0, 1)
    if m in BGM_OUT_AT:
        t0 = shots[BGM_OUT_AT[m]][0]
        g *= np.clip((t0 + 2.0 - t) / 2.0, 0, 1)
    mix += bgm * g[:, None]

    # 環境音：基準比對白低 22 dB；片尾卡延續最後一鏡的環境音、跟著淡出
    last_shot = max(shots)
    segs = {}
    for k, (a, b) in shots.items():
        b2 = full if k == last_shot else b
        for key, db in AMB[m].get(k, {}).items():
            segs.setdefault(key, []).append((a, b2, 10 ** (db / 20)))
    for key, sg in segs.items():
        x = load(f"{AU}/amb/{key}.flac")
        x = loop_to(x, n, 1.0) * 10 ** ((vo_db - 22 - active_rms_db(x)) / 20)
        e = env_from_segments(n, sg) * np.clip((full - t) / 2.0, 0, 1)
        mix += x * e[:, None]

    # 音效
    for k, off, key, db, fin in SFX.get(m, []):
        a, b = shots[k]
        st = (b + off) if off < 0 else (a + off)
        x = load(f"{AU}/sfx/{key}.flac")
        x = x * 10 ** ((vo_db - 6 + db - active_rms_db(x)) / 20)
        i = int(st * SR)
        x = x[: max(0, n - i)]
        if key == "sfx_garbage_truck":                     # 由遠而近：鏡 10 起 4 秒淡入、一路響到片尾、最後 2 秒淡出
            x = loop_to(x, n - i, 1.5)
            tt = np.arange(len(x)) / SR
            x *= (np.clip(tt / fin, 0, 1) * np.clip((full - st - tt) / 2.0, 0, 1))[:, None]
        else:
            x = x[: int(MAXLEN.get(key, 99) * SR)]
            if fin:
                x[: int(fin * SR)] *= np.linspace(0, 1, int(fin * SR), dtype=np.float32)[:, None]
            x[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR), dtype=np.float32)[:, None]
        mix[i:i + len(x)] += x

    raw = f"{WK}/{m}_mix_raw.wav"
    sf.write(raw, np.clip(mix, -1, 1), SR, subtype="FLOAT")
    # loudnorm 兩段式（第二段 linear，不壓縮動態）
    r = run("-y", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-")
    meas = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S).group(0))
    af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
          f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:linear=true,"
          f"aresample={SR}")
    mixed = f"{WK}/{m}_mix.wav"
    run("-y", "-loglevel", "error", "-i", raw, "-af", af, "-c:a", "pcm_s16le", mixed)

    # ── 合成：原片畫面＋片尾 → 換上混好的聲音
    out = f"{OUT}/{m}_{tl['片名']}_完整版{TAG}.mp4"
    run("-y", "-loglevel", "error", "-i", src, "-i", endmp4, "-i", mixed,
        "-filter_complex", "[0:v]fps=24,format=yuv420p[a];[1:v]fps=24,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
        "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", out)
    chk = run("-i", mixed, "-af", "ebur128=peak=true", "-f", "null", "-").stderr
    li = re.findall(r"I:\s+(-?[\d.]+) LUFS", chk)[-1]
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", chk)[-1]
    print(f"{m} {tl['片名']} {full:.1f} 秒  響度 {li} LUFS、峰值 {tp} dBTP、對白平常 {vo_db:.1f} dBFS → {out}", flush=True)
    return out


def compile_all(outs):
    lst = f"{WK}/concat.txt"
    open(lst, "w").write("".join(f"file '{o}'\n" for o in outs))
    out = f"{OUT}/{SERIES}_小劇場1-4_完整版{TAG}.mp4"
    run("-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", out)
    print("合輯 →", out)


if __name__ == "__main__":
    eps = sys.argv[1:] or ["mt01", "mt02", "mt03", "mt04"]
    outs = [build(m) for m in eps]
    if len(outs) == 4:
        compile_all(outs)
