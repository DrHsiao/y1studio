"""11-28 配樂／環境音候選的自動檢查（我聽不到，先用數據篩；聽感由 john 在試聽頁決定）：
- 長度、平均音量、峰值、削峰（連續頂到滿刻度的樣本數）、2 秒以上的靜音段
- 垃圾車：抽主旋律音高，比對《給愛麗絲》開頭的音程（-1 +1 -1 +1 -5 +3 -2 -3，可移調）
（人聲檢查另外用 Whisper 容器跑：asr_check_1128.py）
用法：/home/john/studio/venv_audio/bin/python audio_check_1128.py [日期資料夾 20261128] > 結果.json"""
import glob
import json
import os
import re
import subprocess
import sys

import librosa
import numpy as np

FF = "/home/john/studio/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
DAYS = sys.argv[1:] or ["20261128", "20261129"]
IDS = re.compile(r"^(bgm_|amb_|sfx_)")
ELISE = [-1, 1, -1, 1, -5, 3, -2, -3]


def ff_stats(f):
    out = subprocess.run([FF, "-hide_banner", "-i", f, "-af", "volumedetect,silencedetect=noise=-45dB:d=2", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    g = lambda k: float(re.search(rf"{k}: (-?[\d.]+) dB", out).group(1)) if re.search(rf"{k}: (-?[\d.]+) dB", out) else None  # noqa: E731
    return {"mean_db": g("mean_volume"), "max_db": g("max_volume"), "silences": out.count("silence_start")}


def clip_ratio(y):
    a = np.abs(y)
    return float((a >= 0.999).mean())


def elise_score(y, sr):
    """主旋律音高 → 音符序列 → 找《給愛麗絲》開頭的音程（最多錯一個也算）。"""
    f0, vflag, _ = librosa.pyin(y, fmin=300, fmax=1400, sr=sr, frame_length=2048, hop_length=512)
    midi = np.round(librosa.hz_to_midi(f0[vflag])) if vflag.any() else np.array([])
    notes = [int(m) for i, m in enumerate(midi) if i == 0 or m != midi[i - 1]]
    iv = [b - a for a, b in zip(notes, notes[1:])]
    best = 0
    for i in range(len(iv) - len(ELISE) + 1):
        best = max(best, sum(1 for a, b in zip(iv[i:i + len(ELISE)], ELISE) if a == b))
    return {"notes": len(notes), "elise_match": f"{best}/{len(ELISE)}"}


def main():
    rows = []
    for day in DAYS:
        for d in sorted(glob.glob(f"/mnt/hdd/studio/output/{day}/*/")):
            jid = os.path.basename(d.rstrip("/"))
            if not IDS.match(jid):
                continue
            fl = sorted(glob.glob(f"{d}/f_*.flac"))
            if not fl:
                rows.append({"id": jid, "error": "沒有輸出"})
                continue
            y, sr = librosa.load(fl[-1], sr=None, mono=True)
            r = {"id": jid, "file": fl[-1], "sec": round(len(y) / sr, 1), "clip": round(clip_ratio(y) * 100, 3), **ff_stats(fl[-1])}
            if jid.startswith("sfx_garbage_truck"):
                r.update(elise_score(y, sr))
            rows.append(r)
    print(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
