"""11-29 長鏡頭延長段：新配音（lively_1129）後鏡頭超過 8.1 秒的 17 鏡（一段動態最多放慢 1.3 倍≈6.6 秒，再停最後一格 ≤1.5 秒）。
- 第一輪新做的（<鏡>_mo1129）：image_from＝上一段工作 id（studio_night 會拿上一段最後一格當起始圖）。
- 已經裝好的舊動態（mt03 s03 剪成 4 秒、mt03 s06 11-29 重做）：直接從 clips/ 裡那支抽最後一格當起始圖。
- 權重 101（比第一輪 107.5 輕）→ 第一輪 38 鏡都做完才輪到；第一輪審片不合格重拍的鏡頭，延長段要手動改 image_from 指到重拍那件（或刪掉 json 重排）。
工作 id：<鏡>_ext_b、<鏡>_ext_c；做好後裝成 clips/mtNN/sNN_b.mp4、sNN_c.mp4（animatic_1129 會接起來）。
用法：/home/john/studio/venv/bin/python queue_extend_1129.py [--with-c] [--dry]"""
import subprocess
import sys

sys.path.insert(0, "/home/john/studio/knowledge")
sys.path.insert(0, "/home/john/studio/series/drama01/tools")
from queue_flux3_assets_1128 import Q, exists, put  # noqa: E402
from queue_motion_1129 import END, ITE, P, PRE  # noqa: E402

D = "/mnt/hdd/studio/series/drama01"
INP = "/mnt/hdd/studio/input"
FF = "/home/john/studio/venv/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
# 鏡 → 總段數（含第一段）
SEGS = {"mt01_s05": 2, "mt01_s08": 3, "mt01_s10": 2, "mt02_s02": 2, "mt02_s04": 2, "mt02_s07": 2, "mt02_s08": 3, "mt02_s09": 2,
        "mt03_s03": 2, "mt03_s04": 2, "mt03_s06": 3, "mt03_s07": 2, "mt04_s04": 2, "mt04_s05": 2, "mt04_s06": 2, "mt04_s07": 2, "mt04_s09": 2}
# 舊動態（不是這次第一輪做的）：提示詞照原本那支，起始圖從已裝好的 clip 抽最後一格
OLD = {
    "mt03_s03": "Wide shot of a quiet hearing-aid shop with a red wall. The woman in the white lab coat stands alone behind the white counter, "
                "calmly tidying small items into a small white box and closing its lid, keeping her eyes down on her hands the whole time; she "
                "never looks up at the camera. Nobody else in the shop. Locked, steady camera.",
    "mt03_s06": "Close two-shot: the woman in the white lab coat tries the hand sign again with both hands and laughs shyly, while the young "
                "woman in the navy apron beside her laughs out loud and shows her again; both shoulders shake gently with laughter. Both stay "
                "in the same place the whole time, faces fully visible. Static camera." + ITE,
}
CONT = " This continues the same shot smoothly from the first frame: the same people keep doing the same calm action, no new action starts."


def last_frame(key):
    m, s = key.split("_")
    dst = f"{INP}/ext_start_{key}.png"
    subprocess.run([FF, "-loglevel", "error", "-y", "-sseof", "-0.1", "-i", f"{D}/clips/{m}/{s}.mp4", "-frames:v", "1", "-update", "1", dst],
                   check=True)
    return f"ext_start_{key}.png"


if __name__ == "__main__":
    dry = "--dry" in sys.argv
    WITH_C = "--with-c" in sys.argv          # 第三段（c）會讓 b 插隊到第一輪前面 → 等第一輪審完再加
    n = 0
    for i, (key, segs) in enumerate(SEGS.items()):
        base = OLD.get(key) or P[key]
        prev = f"{key}_mo1129"
        for x in ("bc" if WITH_C else "b")[: segs - 1]:
            jid = f"{key}_ext_{x}"
            job = {"id": jid, "kind": "i2v", "card": "5717", "seed": 5201 + i * 7 + ord(x), "prompt": PRE + base + CONT + END,
                   "width": 1280, "height": 720, "length": 81, "weight": 101,
                   "note": f"11-29 長鏡頭延長段 {x}（新配音後 > 8.1 秒）"}
            if key in OLD and x == "b":
                job["image"] = last_frame(key) if not dry else f"ext_start_{key}.png"
            else:
                job["image_from"] = prev
            prev = jid
            if exists(jid):
                continue
            put(f"{Q}/9993{i:02d}{x}v_{jid}.json", job, dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")
