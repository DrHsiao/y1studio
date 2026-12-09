"""11-20 john：「11/11開始好了，就用你推薦的那幾樣東西」「照片不適合的你再多去收集」
→ 兌換表（john-9b 提案、john 同意：30／80／150／300 點四級）每樣拍一張乾淨的商品照；門市櫃檯 p04、p05 重拍。
john 給的參考照（/home/john/studio/misc/pic20261119）是購物網站截圖、有 ReSound／Phonak／Signia 商標，不能直接用：
  只拿外型當參考（電池卡裁掉商標那段、防丟繩、電子乾燥盒，裁好的在 refs_gift/），提示詞一律「沒有商標、沒有字」。
商品照統一：米白背景、柔光、正方形 1024、置中留白；畫面裡放一顆米色助聽器當比例（店裡的商品照 ha_ric_beige.png）。
「深層清潔保養」是服務不是東西 → 用官網現成的店長保養照（x05），不另外拍。
p04、p05：昨晚的櫃檯貼紙糊掉變色塊、招牌被切 → 提示詞要櫃檯正面素面、紅牆上半和招牌不入鏡。
工作權重（5717 先挑重的）：商品 20 先做、門市 18 後做；15:50 前做不完的，21:00 夜班接著做。
用法：python3 queue_promo2_1120.py [--dry]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/home/john/studio/series/drama01/tools")
import queue_promo_1119 as p1  # noqa: E402
from requeue_1118c import put  # noqa: E402

G = "/home/john/studio/web/refs_gift"
# 13:5x 第一批濾網、耳塞：參考的助聽器（ha_ric_beige.png）機身印著 ReSound，模型照抄、而且助聽器搶走畫面
# → 改用抹掉商標的 refs_gift/ha_plain.png，助聽器退到後面當配角
HA = f"{G}/ha_plain.png"
NOTE = "11-20 john：「照片不適合的你再多去收集」→ 兌換品商品照、門市櫃檯重拍（每日聽練集點）"
PRODUCT = (" Clean e-commerce product photograph on a warm off-white background, soft diffused studio light from the upper left, "
           "a gentle soft shadow under the objects, crisp focus, true-to-life colors, square composition with the products "
           "centered and generous empty space around them. No logos, no brand names, no text, no numbers, no labels, no "
           "watermark, no hands, no people.")
HA1 = ("Picture 1 is a small beige hearing aid, shown only for scale. One such hearing aid lies in the background, smaller "
       "and slightly out of focus; its housing is completely plain with no printed text and no logo. The accessories "
       "described next are the main subject, large and sharp in the foreground. ")

# (代號, 參考圖, 提示詞)
GIFTS = [
    ("g_filter", [HA], HA1 + "Hearing aid wax guard filters: a small white plastic dispenser stick about 5 cm long with a few "
     "tiny round white wax filters on its tip, plus two spare dispenser sticks lying side by side, next to the small beige "
     "hearing aid like Picture 1." + PRODUCT),
    ("g_dome", [HA], HA1 + "Soft silicone ear domes for hearing aids: six small translucent silicone domes in two sizes (open "
     "domes with small vent holes and closed domes), neatly arranged in two rows next to the small beige hearing aid like "
     "Picture 1." + PRODUCT),
    ("g_tablet", [HA], HA1 + "Disposable drying tablets for hearing aids: three flat round white desiccant discs about 3 cm wide, "
     "slightly fanned out, beside a small clear round plastic drying jar with a white screw lid; the small beige hearing aid "
     "like Picture 1 sits next to them." + PRODUCT),
    ("g_lens", [HA], HA1 + "A handheld magnifying glass with a round glass lens and a simple white handle, lying at an angle; "
     "the small beige hearing aid like Picture 1 lies under the lens and looks magnified through it." + PRODUCT),
    ("g_battery", [f"{G}/battery_wheel.png"], "Picture 1 is a card of hearing aid button batteries. Show one similar battery "
     "card standing slightly tilted: a plain white card with a clear round plastic blister holding six small round button "
     "batteries on orange plastic tabs arranged like a flower. The card and the tabs are completely plain: no printing, no "
     "logo, no brand name, no numbers, no text at all." + PRODUCT),
    ("g_brush", [HA], HA1 + "A hearing aid cleaning pen: a slim white pen-shaped tool about 10 cm long with a small soft black "
     "brush on one end and a thin wire loop on the other end, lying diagonally next to the small beige hearing aid like "
     "Picture 1." + PRODUCT),
    ("g_cord", [f"{G}/cord.png"], "Picture 1 shows an anti-loss cord for hearing aids. Show a similar hearing aid anti-loss "
     "cord laid out in a loose curve: a thin silver-gray cord with a small clip at the top for clothing and two thin loops at "
     "the ends, each holding one small beige behind-the-ear hearing aid." + PRODUCT),
    ("g_case", [HA], HA1 + "A small hard-shell travel case for hearing aids: a navy blue zip-around oval case about 9 cm long, "
     "open, with a soft gray inner lining; two small beige hearing aids like Picture 1 rest inside it." + PRODUCT),
    ("g_dryer", [f"{G}/dryer.png"], "Picture 1 shows an electronic drying box for hearing aids. Show a similar electronic "
     "hearing aid dryer, closed, in three-quarter view: a compact rectangular box about 15 cm long with a white base and a "
     "translucent orange lid. All surfaces are completely clean: no printed text, no labels, no icons, no certification "
     "marks." + PRODUCT),
]

COUNTER = (" The front of the white reception counter is completely plain, smooth and clean: no stickers, no labels, no "
           "papers, no posters. Framed from chest height: the upper part of the red wall and the logo on it are out of frame.")
STORE = [(sid, refs, prompt + COUNTER) for sid, mgr, refs, prompt in p1.SHOTS if sid in ("p04", "p05")]


def main():
    """--only g_filter,g_dome：只排這幾樣；--tags c,d：版本代號（種子照順序 303、404）；--no-store：不排門市"""
    dry = "--dry" in sys.argv
    arg = lambda k: sys.argv[sys.argv.index(k) + 1].split(",") if k in sys.argv else None
    only, tags = arg("--only"), arg("--tags") or ["a", "b"]
    n = 0
    for k, (gid, refs, prompt) in enumerate(GIFTS):
        assert all(os.path.exists(p) for p in refs), refs
        if only and gid not in only:
            continue
        for seed, tag in zip((303, 404), tags):
            j = {"id": f"promo2_{gid}_{tag}", "kind": "edit", "card": "5717", "seed": seed, "image_paths": refs,
                 "prompt": prompt, "width": 1024, "height": 1024, "weight": 20, "note": NOTE}
            put(j, f"98{k:02d}{tag}_{j['id']}.json", dry)
            n += 1
    for k, (sid, refs, prompt) in enumerate([] if "--no-store" in sys.argv else STORE):
        for seed, tag in ((505, "s3"), (606, "s4")):
            j = {"id": f"promo2_{sid}_{tag}", "kind": "edit", "card": "5717", "seed": seed, "image_paths": refs,
                 "prompt": prompt, "width": 1280, "height": 720, "retouch": 0.35, "weight": 18, "note": NOTE}
            put(j, f"985{k}{tag[-1]}_{j['id']}.json", dry)
            n += 1
    print(f"{'（試算）' if dry else ''}排進佇列 {n} 件")


if __name__ == "__main__":
    main()
