"""11-27 00:3x john「直接改用」：官網好評分享 145 張 SDXL 人物圖 → 全部改成 A2 無人水彩小物（FLUX.3 klein，夜班 5717）。
- 已定稿 3 張不再畫（manifest 裡 #204 的 zh／prompt 已手動改成 rv204_a 實際內容）：#99＝20261127/rv99_d、#178＝20261127/rv178_d、#204＝20261126/rv204_a。
- 其餘 142 則：依評論文字分主題（keyword，先後順序有意義）→ 主題內輪流用幾種小物畫面 → 再輪流 5 種桌面／牆色，免得 145 張都是同一面牆。
- 畫風參考＝rv204_a（乾淨的水彩，不用門市實景照：實景照會把牆上海報和人畫進來）。
- 每則 2 版：先排全部 a（963a_*），再排 b（963b_*），夜班照檔名排序 → 先每則都有一版，b 當備用。
- 清單寫到 /mnt/hdd/studio/output/review_batch_1127/manifest.json，之後挑圖、換官網用（review_swap_1127.py）。
用法：/home/john/studio/venv/bin/python queue_review_still_batch_1127.py [--dry]"""
import json
import os
import sys

Q = "/mnt/hdd/studio/queue"
SHARES = "/mnt/hdd/studio/output/review_batch_1127/shares.json"   # y1web.web_posts kind=share 唯讀匯出
OUTDIR = "/mnt/hdd/studio/output/review_batch_1127"
STYLE_REF = "/mnt/hdd/studio/output/20261126/rv204_a/f_00001_.png"
FIXED = {99: "/mnt/hdd/studio/output/20261127/rv99_d/f_00001_.png",
         178: "/mnt/hdd/studio/output/20261127/rv178_d/f_00001_.png",
         204: "/mnt/hdd/studio/output/20261126/rv204_a/f_00001_.png"}

STYLE = ("A soft hand-painted watercolor illustration with light pencil outlines on textured white paper, gentle warm daylight, "
         "pastel blue, cream and soft wood tones, calm, tidy and airy, plenty of white space. ")
BG = ("Picture 1 is a watercolor painting: paint a new picture using only its watercolor technique, paper texture, light pencil "
      "lines and soft palette; do not copy its wall, counter or objects. ")
RULES = ("Absolutely no people: no person, no hands, no arms, no faces, no silhouettes, no reflections of people. "
         "No text, no letters, no numbers, no logos, no signs, no brand names anywhere. "
         "The background is only soft plain watercolor washes: no posters, no framed pictures, no photos, no shelves of products, "
         "no bottles with labels, no clocks, no calendars, no screens, no windows with a view, no people outside. ")

SETS = ["on a plain white counter in front of a softly washed pale blue wall",
        "on a light wooden table in front of a soft cream wall, a sheer white curtain at one side glowing with daylight",
        "on a small round light wooden side table in front of a pale sage green wall",
        "on a white counter in front of a warm pale peach wall",
        "on a low light wooden cabinet top in front of a pale lavender grey wall"]

# 主題：(關鍵字, [(英文小物, 中文說明), ...])；{S} 換成桌面／牆色。順序＝判斷先後。
T = {
    "kid": ("小孩|兒子|小朋友", [
        ("Close-up of a cozy corner beside the white counter: a small light wooden child's stool, an open picture book lying on it "
         "showing only simple pastel pictures of a bird and a tree with no words, a small cream plush bear sitting next to it, "
         "and three crayons", "兒童板凳、繪本、小熊、蠟筆"),
        ("Close-up still life {S}: a small pastel yellow child's backpack, an open picture book showing only simple pastel pictures "
         "of a cat and flowers with no words, and a small plush bunny", "兒童背包、繪本、兔子玩偶")]),
    "gift": ("電池|贈品|活動", [
        ("Close-up still life {S}: a small kraft paper gift bag tied with a light blue ribbon with no writing, a cup of tea with a "
         "little steam, and a sprig of small white flowers", "小禮物袋、熱茶、小白花"),
        ("Close-up still life {S}: a small gift box wrapped in plain pastel paper with a ribbon, a small closed round matte white "
         "drying case, and a cup of tea", "小禮物盒、乾燥盒、熱茶")]),
    "place": ("交通|環境|設備|佈置|店面|機構", [
        ("A cozy calm waiting corner: a soft cream armchair, a small round light wooden side table with a cup of tea, a potted "
         "green plant, soft daylight through a sheer white curtain, pale washed walls", "等候區的扶手椅、茶几、盆栽"),
        ("A tidy quiet hearing test corner: a padded chair beside a small white desk with a pair of grey over-ear test headphones "
         "and a small potted plant, soft daylight, pale washed walls", "安靜的聽力檢查角落、檢查耳機"),
        ("A bright welcoming corner beside a white counter: a small wooden bench with a soft cushion, a vase of fresh flowers on "
         "the counter and a potted plant, pale washed walls", "門市角落的長椅、花瓶")]),
    "test": ("檢查|檢測|檢驗|測試聽力|聽力評估", [
        ("Close-up still life {S}: a pair of grey over-ear test headphones with a coiled cable, a clipboard with a blank light grid "
         "chart and a pen, and a small glass of water", "檢查耳機、空白記錄表、一杯水"),
        ("Close-up still life {S}: a pair of grey over-ear test headphones resting on a small wooden stand, a small potted fern, "
         "and a glass of water", "耳機架上的檢查耳機、蕨類盆栽"),
        ("Close-up still life {S}: a pair of grey over-ear test headphones lying on a folded light blue cloth, a blank notepad "
         "with a pencil, and a cup of tea", "檢查耳機、空白便條、熱茶")]),
    "wear": ("戴上去|每天戴|願意帶|上手|舒適|不會痛|滿意|聽得到", [
        ("Close-up still life {S}: a small glass wind chime hanging above, a cup of tea and a small potted flower below it, soft "
         "morning light", "風鈴、熱茶、小盆花"),
        ("Close-up still life {S}: a little songbird perched on the rim of a flower pot with blooming flowers, and a cup of tea "
         "beside it", "停在花盆上的小鳥、熱茶"),
        ("Close-up still life {S}: a pair of reading glasses on an open book with blank pages, a cup of tea and a small vase of "
         "flowers, warm morning light", "老花眼鏡、書、熱茶、小花瓶")]),
    "maint": ("保養|通知|提醒", [
        ("Close-up still life {S}: a small closed round drying case for hearing aids in matte white, a small brass service desk "
         "bell, a tiny soft cleaning brush, a neatly folded light blue cloth, and a small cup of tea with a little steam",
         "乾燥盒、服務鈴、小刷子、藍布、熱茶"),
        ("Close-up still life {S}: a small closed round matte white drying case, a tiny soft cleaning brush on a little wooden "
         "tray, a small potted green succulent, and a cup of tea with a little steam", "乾燥盒、小刷子、多肉盆栽、熱茶"),
        ("Close-up still life {S}: a small open wooden box holding a soft brush and a folded cleaning cloth, a small closed matte "
         "white drying case beside it, and a sprig of white flowers in a little glass", "保養木盒、乾燥盒、小白花"),
        ("Close-up still life {S}: a small brass service desk bell, a small closed round matte white drying case, and a small "
         "ceramic plate with two tangerines", "服務鈴、乾燥盒、兩顆橘子")]),
    "fix": ("解決|疑難雜症|問題|調整|調校|修正", [
        ("Close-up still life {S}: a tiny pair of tweezers, a small precision screwdriver and a soft brush laid neatly on a light "
         "blue cloth, a small desk lamp glowing softly, and a cup of tea", "鑷子、小螺絲起子、刷子、檯燈"),
        ("Close-up still life {S}: a small open wooden tool box with tiny tools, a small closed round matte white drying case, a "
         "folded cloth and a cup of tea", "小工具盒、乾燥盒、熱茶"),
        ("Close-up still life {S}: a small desk lamp glowing softly over a light blue cloth with a tiny soft brush, and a small "
         "potted succulent", "檯燈、藍布、小刷子、多肉盆栽")]),
    "explain": ("講解|解說|介紹|說明|衛教|知識|解答|解釋|詳細|教", [
        ("Close-up still life {S}: two cups of tea facing each other, an open booklet showing only simple pastel drawings of soft "
         "sound waves and circles with no words, and a pen", "兩杯茶、攤開的圖解小冊、筆"),
        ("Close-up still life {S}: an open notebook with a simple pastel doodle of gentle curved lines and no words or numbers, a "
         "pen, a pair of reading glasses and a cup of tea", "筆記本、筆、老花眼鏡、熱茶"),
        ("Close-up still life {S}: two cups of tea, a small closed white charging case, and a small vase with a single pink "
         "flower", "兩杯茶、充電盒、粉色小花")]),
    "family": ("長輩|爸爸|父親|母親|家人|老人家|爺爺|阿嬤|弟弟", [
        ("Close-up still life {S}: a wooden walking cane leaning against the table, a soft knitted cardigan folded on the table, "
         "and two cups of tea", "拐杖、針織外套、兩杯茶"),
        ("Close-up still life {S}: a straw sun hat and a pair of reading glasses next to two cups of tea and a small plate of "
         "sliced fruit", "草帽、老花眼鏡、兩杯茶、水果"),
        ("Close-up still life {S}: two cups of tea, one large and one small, a pair of reading glasses and a small bowl of "
         "tangerines", "一大一小兩杯茶、老花眼鏡、橘子")]),
    "friend": ("朋友|姐姐|姊姊|認識|多年|年的|次助聽器", [
        ("Close-up still life {S}: a teapot and two cups of tea, a small plate of homemade cookies, and a small vase of flowers",
         "茶壺、兩杯茶、餅乾、小花瓶"),
        ("Close-up still life {S}: two cups of tea side by side on knitted coasters and a small bowl of tangerines",
         "並排的兩杯茶、橘子"),
        ("Close-up still life {S}: a teapot with two cups, a small closed round matte white drying case, and a sprig of small "
         "white flowers", "茶壺、兩杯茶、乾燥盒、小白花")]),
    "patient": ("耐心|細心|用心", [
        ("Close-up still life {S}: a pair of reading glasses resting on an open booklet showing only simple pastel pictures with "
         "no words, a small closed white charging case, and a cup of warm tea", "老花眼鏡、圖解小冊、充電盒、熱茶"),
        ("Close-up still life {S}: a small wooden hourglass with soft sand, a cup of tea, and a small potted succulent",
         "沙漏、熱茶、多肉盆栽"),
        ("Close-up still life {S}: a cushioned wooden chair pulled close to the table, a cup of tea and a small plate of cookies "
         "on the table", "坐墊木椅、熱茶、餅乾")]),
    "warm": ("", [
        ("Close-up still life {S}: a vase of fresh pastel flowers, a cup of tea and a small plate of cookies", "鮮花、熱茶、餅乾"),
        ("Close-up still life {S}: a small potted green plant, a cup of tea with a little steam, and a small brass service desk "
         "bell", "盆栽、熱茶、服務鈴"),
        ("Close-up still life {S}: a teapot and a cup of tea, a small bowl of tangerines, and a sprig of flowers in a little glass",
         "茶壺、熱茶、橘子、小花"),
        ("Close-up still life {S}: a small bouquet of white and pink flowers lying on the table, a cup of tea, and a folded light "
         "blue cloth", "花束、熱茶、藍布"),
        ("Close-up still life {S}: a cup of warm tea, a small closed round matte white drying case, and a small potted succulent",
         "熱茶、乾燥盒、多肉盆栽"),
        ("Close-up still life {S}: a small woven basket of tangerines, a cup of tea, and a little potted flower",
         "一籃橘子、熱茶、小盆花")]),
}


def theme(text):
    import re
    for k, (kw, _) in T.items():
        if kw and re.search(kw, text):
            return k
    return "warm"


def main():
    dry = "--dry" in sys.argv
    rows = [r for r in json.load(open(SHARES)) if r["src"] == "ai"]
    used = {k: 0 for k in T}
    plan = []
    for i, r in enumerate(rows):
        k = theme(r["text"])
        en, zh = T[k][1][used[k] % len(T[k][1])]
        used[k] += 1
        s = SETS[i % len(SETS)]
        plan.append({"id": r["id"], "theme": k, "zh": zh, "set": i % len(SETS),
                     "prompt": BG + STYLE + en.replace("{S}", s) + ". " + RULES,
                     "fixed": FIXED.get(r["id"]), "old_cover": r["cover"]})
    from collections import Counter
    print(Counter(p["theme"] for p in plan))
    os.makedirs(OUTDIR, exist_ok=True)
    if not dry:
        json.dump(plan, open(f"{OUTDIR}/manifest.json", "w"), ensure_ascii=False, indent=1)
    n = 0
    for tag, base in (("a", 5000), ("b", 9000)):
        for p in plan:
            if p["fixed"]:
                continue
            j = {"id": f"rvb{p['id']}_{tag}", "kind": "edit_klein3", "card": "any", "seed": base + p["id"],
                 "image_paths": [STYLE_REF], "prompt": p["prompt"], "width": 1248, "height": 832,
                 "note": "11-27 好評分享插圖整批換 A2：無人水彩小物"}
            name = f"963{tag}_{p['id']:03d}.json"
            n += 1
            if dry:
                continue
            f = f"{Q}/{name}"
            json.dump(j, open(f + ".edit", "w"), ensure_ascii=False, indent=1)
            os.rename(f + ".edit", f)
    if dry:
        for p in plan[:12]:
            print(p["id"], p["theme"], p["set"], p["zh"])
    print(("（試跑）" if dry else "排好") + f" {n} 件")


if __name__ == "__main__":
    main()
