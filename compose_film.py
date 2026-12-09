"""把工作室做好的鏡頭合成可發佈的短片（2026-11-14 john：「產出完整能發佈的影片，包含配音和開頭文字，
影片開頭顯示標準的標題文字不要淡出」）。

用法：venv/bin/python compose_film.py spec.json
spec：
{
  "out": "/mnt/hdd/studio/output/film_x/film.mp4",
  "size": [1280, 720], "fps": 16,
  "shots": ["…/clip.mp4", …],                       # 依序接起來（直接切，不做轉場）
  "title": {"text": "標題", "start": 0, "end": 3.0},  # 開頭標題：直接出現、時間到直接消失（不淡入淡出）
  "lines": [{"text": "字幕", "wav": "…/a.wav", "at": 0.6}, …],   # 配音放在第幾秒；字幕跟配音同長度
  "end_card": {"dur": 2.5, "text": "睿聲助聽器中正店", "note": "影片為 AI 生成的情境示意"}   # 可省略
}
字型 Noto Sans CJK TC；聲音整體標準化到 -16 LUFS（社群平台常用）。
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
FONT = "Noto Sans CJK TC"


def wav_len(p):
    with wave.open(p) as w:
        return w.getnframes() / w.getframerate()


def probe_len(p):
    e = subprocess.run([FF, "-hide_banner", "-i", p], capture_output=True, text=True).stderr
    h, m, sec = e.split("Duration: ")[1].split(",")[0].split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def ts(t):
    h, r = divmod(max(t, 0), 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


# 字幕排版（2026-11-15 john 指出字幕超出畫面）：中文沒有空格，libass 不會自己換行 → 程式先斷好。
#   每行最多 sub_max 字（預設依字級算），每個畫面最多兩行，再長就拆成好幾個畫面、依字數分配時間；
#   台灣字幕習慣：句尾不留「，。、；：」，句中的換成全形空白（sub_punct="tw"，預設）。
PUNCT = "，、；：。！？…"


def tw_clean(line, mode="tw"):
    line = line.strip()
    if mode != "tw":
        return line
    while line and line[-1] in "，。、；：":
        line = line[:-1]
    return re.sub(r"[，、；：。]", "　", line).strip("　")


def sub_screens(text, maxc, mode="tw"):
    """一句字幕 → [[第一行, 第二行], …]：在標點處斷，每行 ≤ maxc 字，每個畫面最多兩行。"""
    clauses = re.findall(rf"[^{PUNCT}]+[{PUNCT}]*|[{PUNCT}]+", text.strip())
    lines, cur = [], ""
    for c in clauses:
        if len(tw_clean(cur + c, mode)) <= maxc:
            cur += c
            continue
        if cur:
            lines.append(cur)
        cur = c
        while len(tw_clean(cur, mode)) > maxc:          # 沒有標點可斷的長句：平均切
            k = math.ceil(len(cur) / math.ceil(len(tw_clean(cur, mode)) / maxc))
            lines.append(cur[:k])
            cur = cur[k:]
    if cur:
        lines.append(cur)
    lines = [tw_clean(x, mode) for x in lines if tw_clean(x, mode)]
    return [lines[k:k + 2] for k in range(0, len(lines), 2)]


def ass(spec, W, H, total):
    st = spec.get("style", {})
    title_size = st.get("title_size", round(H * 0.11))
    sub_size = st.get("sub_size", round(H * 0.068))
    sub_max = st.get("sub_max", int((W - 2 * 60) / sub_size * 0.9))
    sub_mv = st.get("sub_margin_v", round(H * 0.06))
    mode = st.get("sub_punct", "tw")
    out = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        # 標題：白字、黑邊、置中（Alignment 5＝畫面正中）
        f"Style: Title,{FONT},{title_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,2,0,1,"
        f"{max(2, round(H * 0.006))},{max(1, round(H * 0.004))},5,40,40,0,1",
        # 字幕：白字、黑邊、底部置中
        f"Style: Sub,{FONT},{sub_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,"
        f"{max(2, round(H * 0.005))},{max(1, round(H * 0.003))},2,60,60,{sub_mv},1",
        f"Style: End,{FONT},{round(H * 0.075)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,0,0,5,40,40,0,1",
        f"Style: Note,{FONT},{round(H * 0.035)},&H00C8C8C8,&H00C8C8C8,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,40,40,{round(H * 0.07)},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    t = spec.get("title")
    if t:   # 沒有 \fad：直接出現、直接消失
        out.append(f"Dialogue: 1,{ts(t.get('start', 0))},{ts(t['end'])},Title,,0,0,0,,{t['text']}")
    for ln in spec.get("lines", []):
        if ln.get("text") and ln.get("sub", True):
            screens = sub_screens(ln["text"], sub_max, mode)
            weight = [sum(len(x) for x in sc) for sc in screens]
            t0, span = ln["at"], ln["dur"] + 0.25
            for sc, wgt in zip(screens, weight):
                t1 = t0 + span * wgt / max(1, sum(weight))
                out.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},Sub,,0,0,0,," + r"\N".join(sc))
                t0 = t1
    ec = spec.get("end_card")
    if ec:
        s = total - ec["dur"]
        out.append(f"Dialogue: 0,{ts(s)},{ts(total)},End,,0,0,0,,{ec['text']}")
        if ec.get("note"):
            out.append(f"Dialogue: 0,{ts(s)},{ts(total)},Note,,0,0,0,,{ec['note']}")
    return "\n".join(out) + "\n"


def main(path):
    spec = json.load(open(path))
    W, H = spec.get("size", [1280, 720])
    fps = spec.get("fps", 16)
    shots = spec["shots"]
    ec = spec.get("end_card")
    os.makedirs(os.path.dirname(spec["out"]), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="compose_", dir=os.path.dirname(spec["out"]))

    # 0. 配音排時間：沒寫 "at" 的接在上一句後面（間隔 "gap"，預設 0.4 秒）；
    #    最後一句講完如果超過畫面長度，片尾卡自動拉長（講完後再留 0.8 秒）
    xf = float(spec.get("xfade", 0) or 0)            # 鏡頭之間淡入淡出秒數（0＝直接切）
    lens = [probe_len(s) for s in shots]
    shots_len = sum(lens) - xf * (len(shots) - 1)
    t_end = 0.0
    for ln in spec.get("lines", []):
        d = ln.get("dur") or (wav_len(ln["wav"]) if ln.get("wav") else 1.0)
        ln["dur"] = d
        if "at" not in ln:
            ln["at"] = round(t_end + ln.get("gap", 0.4), 2)
        t_end = ln["at"] + d
    if ec:
        ec["dur"] = round(max(ec["dur"], t_end + 0.8 - shots_len), 2)

    # 1. 畫面：各鏡頭縮放到同尺寸、同格率，接起來；片尾卡用黑底
    inputs, fl = [], []
    for i, s in enumerate(shots):
        inputs += ["-i", s]
        fl.append(f"[{i}:v]scale={W}:{H}:flags=lanczos,setsar=1,fps={fps},format=yuv420p[v{i}]")
    n = len(shots)
    if ec:
        inputs += ["-f", "lavfi", "-t", str(ec["dur"]), "-i", f"color=c=black:s={W}x{H}:r={fps}"]
        fl.append(f"[{n}:v]format=yuv420p,setsar=1[v{n}]")
        n += 1
    if xf > 0 and n > 1:
        all_lens = lens + ([ec["dur"]] if ec else [])
        prev, acc = "v0", all_lens[0]
        for i in range(1, n):
            off = acc - xf
            fl.append(f"[{prev}][v{i}]xfade=transition=fade:duration={xf}:offset={off:.3f}[x{i}]")
            prev, acc = f"x{i}", off + all_lens[i]
        fl.append(f"[{prev}]null[vcat]")
    else:
        fl.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[vcat]")
    probe = subprocess.run([FF, "-hide_banner"] + inputs + ["-filter_complex", ";".join(fl), "-map", "[vcat]",
                            "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-y", f"{tmp}/video.mp4"],
                           capture_output=True, text=True)
    if probe.returncode:
        sys.exit(probe.stderr[-2000:])
    dur = probe_len(f"{tmp}/video.mp4")

    # 2. 字幕檔（標題＋旁白字幕＋片尾）
    ass_path = f"{tmp}/subs.ass"
    open(ass_path, "w").write(ass(spec, W, H, dur))
    shutil.copyfile(ass_path, os.path.splitext(spec["out"])[0] + ".ass")     # 留一份給品質檢查

    # 3. 聲音：各段配音放到指定秒數、混在一起、標準化
    lines = [ln for ln in spec.get("lines", []) if ln.get("wav")]
    ain, af = [], []
    for i, ln in enumerate(lines):
        ain += ["-i", ln["wav"]]
        d = int(ln["at"] * 1000)
        af.append(f"[{i + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={d}|{d},"
                  f"volume={ln.get('gain', 1.0)}[a{i}]")
    cmd = [FF, "-hide_banner", "-y", "-i", f"{tmp}/video.mp4"] + ain
    vf = f"[0:v]subtitles={ass_path}[vout]"
    if lines:
        premix = "".join(f"[a{i}]" for i in range(len(lines))) + \
                  f"amix=inputs={len(lines)}:normalize=0,apad,atrim=0:{dur},alimiter=limit=0.6:attack=5:release=50:level=false"
        # （alimiter 先把少數尖峰壓到約 -4.4 dBFS，線性調到 -16 時才不會被 -1.5 dBTP 的峰值上限卡住）
        # 11-23：兩階段標準化。一次性的 loudnorm 遇到開頭沒聲音（衛教影片的真人開頭片段）會把前面的旁白壓小、
        # 整體只到 -17.7 LUFS → 先量整段，再用量到的數值線性調整到 -16（量失敗就退回一次性）。
        meas = subprocess.run([FF, "-hide_banner", "-i", f"{tmp}/video.mp4"] + ain + ["-filter_complex", ";".join(af + [premix + ",loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json[m]"]),
                               "-map", "[m]", "-f", "null", "-"], capture_output=True, text=True)
        ln_f = "loudnorm=I=-16:TP=-1.5:LRA=11"
        try:
            js = json.loads(meas.stderr[meas.stderr.rindex("{"):meas.stderr.rindex("}") + 1])
            ln_f += (f":measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}"
                     f":measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
        except Exception as e:  # noqa: BLE001
            print(f"音量量測失敗，改用一次性標準化：{e}｜{meas.stderr[-300:]}", flush=True)
        print(f"音量標準化：{ln_f}", flush=True)
        mix = premix + f",{ln_f}[aout]"
        cmd += ["-filter_complex", ";".join([vf] + af + [mix]), "-map", "[vout]", "-map", "[aout]",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    else:
        cmd += ["-filter_complex", vf, "-map", "[vout]"]
    cmd += ["-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-t", f"{dur}", spec["out"]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr[-2000:])
    print(f"完成：{spec['out']}（{dur:.1f} 秒）")


if __name__ == "__main__":
    main(sys.argv[1])
