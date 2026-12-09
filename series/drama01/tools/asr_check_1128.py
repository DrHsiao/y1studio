"""11-28 配樂／環境音的人聲檢查：配樂要純音樂、環境音要沒人講話 → Whisper small（cosyvoice3:local 容器、CPU）聽每個檔，
列出辨識到的文字和 no_speech 機率。辨識出像樣的句子（平均 logprob 高、no_speech 低）＝可能有人聲，要人工聽。
容器內：/a＝輸出資料夾（唯讀）、/models＝hf_cache/whisper。
docker run --rm --network none -v /mnt/hdd/studio/output:/a:ro -v /mnt/hdd/models/tts/hf_cache/whisper:/models:ro -v <本資料夾>:/w:ro cosyvoice3:local /w/asr_check_1128.py"""
import glob
import json
import os
import re

import whisper

m = whisper.load_model("small", download_root="/models", device="cpu")
out = []
for f in sorted(glob.glob("/a/2026112[89]/*/f_*.flac")):
    jid = os.path.basename(os.path.dirname(f))
    if not re.match(r"^(bgm_|amb_|sfx_)", jid):
        continue
    if os.environ.get("ONLY") and jid not in os.environ["ONLY"].split(","):   # 只跑指定的（重開機中斷後補跑）
        continue
    r = m.transcribe(f, fp16=False, condition_on_previous_text=False)
    segs = [s for s in r["segments"] if s["no_speech_prob"] < 0.5 and s["avg_logprob"] > -0.8 and len(s["text"].strip()) >= 4]
    out.append({"id": jid, "lang": r.get("language"), "text": r["text"].strip()[:120],
                "speechy_segments": len(segs), "speechy_text": " / ".join(s["text"].strip() for s in segs)[:160]})
    print(json.dumps(out[-1], ensure_ascii=False), flush=True)
