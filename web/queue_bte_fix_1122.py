"""11-22 08:3x john：「i04 助聽器戴法錯誤，如果發現耳背式助聽器外露太多都是錯誤，真的不行就換耳內式」。
重新逐張看：i04、x13 爺爺（機身整顆在耳朵外側／翹在耳後上方）、x08 阿嬤（機身翹出耳朵上緣＋大耳塞）外露太多。
第一段（這支）：FLUX.2 只把助聽器修掉（i04 用 11-21 的 bte1b_i04，爺爺和小女孩都已修乾淨，不用重做）。
第二段：bte_composite_1121.py——i04、x13 耳朵朝前 → 耳後貼機身只露一小條；x08 從側後方看耳朵，露不出「一小條」→ 合成耳內式。
weight 30（H3 重拍 28 之前先做，第二段我可以邊合成邊等）。用法：python3 queue_bte_fix_1122.py [--2] [--dry]（--2＝第二次修 FIX2）"""
import glob
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
KEEP = ("Edit Picture 1 and keep everything else exactly the same: the same people, faces, expressions, hair, skin, clothing, "
        "hands, pose, objects, background, lighting, colors and framing. ")
TAIL = " Do not add anything new. No text anywhere."
FIX = {
    "x13": ("web6_x13_f2d_a", "Only remove the hearing aid, its hook and the small blue part from the elderly man's ear, and remove the small device "
                              "from the woman's ear, so both of their ears are completely bare and natural, with normal skin and hair around them."),
    "x08": ("web6_x08_f2d_a", "Only remove the hearing aid behind the elderly woman's ear, its thin wire and the gray earpiece in her ear, so her ear is "
                              "completely bare and natural, with normal skin and gray hair around it."),
}


# 09:2x 第二次修：bte1c_x08_a 還留著掛鉤細管和灰耳塞（b 版耳朵位置跑掉不能用）→ 拿 a 的成品再修一次（11-21 p01 同做法）
FIX2 = {
    "x08": ("bte1c_x08_a", "Only remove the thin clear tube that curves over the top of the elderly woman's ear and the small gray earpiece "
                           "in her ear opening, so her ear is completely bare and natural, with normal skin and gray hair around it."),
}


def src(jid):
    return sorted(glob.glob(f"/mnt/hdd/studio/output/2026112?/{jid}/meta.json"))[-1]


def main():
    dry = "--dry" in sys.argv
    n = 0
    fix = FIX2 if "--2" in sys.argv else FIX
    for i, (key, (jid, what)) in enumerate(fix.items()):
        m = json.load(open(src(jid)))
        png = os.path.join(os.path.dirname(src(jid)), "f_00001_.png")
        for ab, sd in (("a", int(m["seed"])), ("b", int(m["seed"]) + 1111)):
            j = {"id": f"bte1{'d' if fix is FIX2 else 'c'}_{key}_{ab}", "kind": "edit_flux2dev", "card": "5717", "seed": sd, "weight": 30,
                 "image_paths": [png], "prompt": KEEP + what + TAIL, "width": 1600, "height": 900,
                 "note": f"11-22 耳背型外露太多：{jid} 修掉助聽器（第一段）"}
            f = f"{Q}/9753{i + (5 if fix is FIX2 else 0)}{ab}f_{j['id']}.json"
            if glob.glob(f"{Q}/*_{j['id']}.json*") or glob.glob(f"{Q}/done/*_{j['id']}.json*") or glob.glob(f"/mnt/hdd/studio/output/2026112*/{j['id']}"):
                continue
            n += 1
            if dry:
                print(os.path.basename(f), sd, png)
                continue
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
