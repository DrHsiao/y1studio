"""11-19 11:xx 審 11-18 下午＋夜班 60 張後：
1) 重拍（e／f／k）：mt04 s03（木頭書桌，店裡沒有）、s07（怪 logo＋窗戶）、s09（照片沒翻到背面）→ 改成夜裡櫃檯的手部／物件特寫，
   拿 mt04 s01 e（夜裡擦檯面，店對了）當場景參考圖，背景虛化避開 logo、窗戶。
2) 只修一處（x1／x2，種子 55／66）：mt03 s04 x1 多出綠色名牌＋筆 → 拿掉；mt03 s02 t1 白袍黑色標誌＋植物後面有人探頭 → 都拿掉。
用法：python3 requeue_1119.py [--dry]"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import queue_mt01 as m1  # noqa: E402
import queue_mt02_04 as m2  # noqa: E402
from requeue_1118c import VARS, put  # noqa: E402
from requeue_1118f import KEEP  # noqa: E402


def out(job):
    return sorted(glob.glob(f"/mnt/hdd/studio/output/2026111[89]/{job}/f_*.png"))[-1]


NIGHT = out("mt04_s01_e")
P1 = f"Picture 1 shows {m1.MGR}. Picture 2 is the same small hearing aid shop at night: the white reception counter in front of the red wall, one lamp on, the metal shutter half down. "
NOBG = " The background is dark and softly out of focus. No windows, no screens, no logos, no signs, no cables, no wooden furniture."
REDO = [
    ("s03", [m1.MGR_PROFILE, NIGHT], P1 + "Medium shot: she sits on a tall stool behind the white reception counter, the day's stack of paper "
     "forms spread on the counter (lines and boxes only, no readable text). She turns them one by one and circles points with a pen, head "
     "tilted slightly to her left in side profile, lips moving softly as if reading to herself." + NOBG + m2.STORE_LOOK),
    ("s07", [m1.MGR_PROFILE, NIGHT], P1 + "Close-up: she crouches beside the white reception counter and slowly pulls open a small drawer under "
     "it. Inside: a few keys, hair clips, old paper receipts and one rubber band. Her hands move slowly and carefully, a small cloth in one "
     "hand. Only her hands, the open drawer and part of her white sleeve are sharp." + NOBG),
    ("s09", [m1.MGR_PROFILE, NIGHT], P1 + "Close-up on the white reception counter: a small old photograph lies face down, so only its plain, "
     "blank, yellowed paper back with slightly curled corners shows; nothing is written or printed on the back. Her fingertips tap the edge "
     "of the counter twice beside it; at the top of the frame her side profile is soft and out of focus, frowning slightly." + NOBG),
]
FIX = {
    "mt03_s04": ("mt03_s04_x1", "the white lab coat of the woman on the right becomes completely plain: remove the green-and-white name "
                 "badge and the pen from the chest; the pocket and the coat are plain white with nothing on them."),
    "mt03_s02": ("mt03_s02_t1", "remove the small black emblem from the white lab coat so the coat is plain white, and remove the small "
                 "person peeking out from behind the potted plant in the background so only the plain wall is there. Nobody else is "
                 "behind the counter."),
}


def main():
    dry = "--dry" in sys.argv
    n = 0
    for k, (sid, refs, prompt) in enumerate(REDO):
        assert all(os.path.exists(p) for p in refs), refs
        for v in "efk":
            seed, kind = VARS[v]
            j = {"id": f"mt04_{sid}_{v}", "kind": kind, "card": "any", "seed": seed, "image_paths": refs,
                 "prompt": prompt + m1.style_for(refs), "width": 1280, "height": 720, "retouch": m1.RETOUCH,
                 "note": "11-19 夜裡櫃檯特寫重拍（背景虛化避開 logo、窗戶）"}
            put(j, f"94{k}{v}_{j['id']}.json", dry)
            n += 1
    for k, (key, (job, what)) in enumerate(FIX.items()):
        for v, seed in (("y1", 55), ("y2", 66)):
            j = {"id": f"{key}_{v}", "kind": "edit", "card": "any", "seed": seed, "image_paths": [out(job)],
                 "prompt": KEEP + what + m1.NOTEXT, "width": 1280, "height": 720, "note": "11-19 只修一處，其他不動"}
            put(j, f"95{k}{v}_{j['id']}.json", dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
