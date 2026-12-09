"""小劇場 mt01～mt04 分鏡收集（2026-11-16 john：「做完後把四支小劇場分鏡給我看，還有成品目錄」）。

1. 從 /mnt/hdd/studio/output/<日>/<id>/ 找每鏡 a/b 分鏡與動態（同 id 有重做時取最後一次 status=ok）
2. 原檔複製到 /mnt/hdd/studio/series/drama01/stills/mtNN/sNN_{a,b}.png、clips/mtNN/sNN.mp4（只複製不搬，output 原樣保留）
3. --web DIR：另外輸出網頁用的縮圖（JPEG 寬 960）、影片、boards.json，與每支一張總覽圖（自己 QA 用）
用法：venv/bin/python collect_mini_boards.py [--web DIR]
"""
import glob
import json
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

OUT = "/mnt/hdd/studio/output"
ASSET = "/mnt/hdd/studio/series/drama01"
EP = "/home/john/studio/series/drama01/episodes/mini"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def latest_ok(job_id):
    best = None
    for meta_path in glob.glob(f"{OUT}/*/{job_id}/meta.json"):
        try:
            m = json.load(open(meta_path))
        except (ValueError, OSError):                    # 11-16 停電：寫到一半的 meta 是 0 位元組
            continue
        if m.get("status") != "ok" or not glob.glob(f"{os.path.dirname(meta_path)}/f_*.png"):
            continue
        key = m.get("finished") or os.path.getmtime(meta_path)
        if best is None or str(key) > str(best[0]):
            best = (key, os.path.dirname(meta_path), m)
    return best


def main():
    web = sys.argv[sys.argv.index("--web") + 1] if "--web" in sys.argv else None
    boards, missing = [], []
    for n in range(1, 5):
        ep = f"mt0{n}"
        d = json.load(open(f"{EP}/{ep}.json"))
        shots = []
        for s in d["鏡頭"]:
            sid = f"s{s['鏡']:02d}"
            item = {"鏡": s["鏡"], "景別": s.get("景別", ""), "畫面": s.get("畫面", ""), "類型": s.get("類型", ""),
                    "秒": s.get("秒"), "stills": {}, "clip": None}
            for v in ("a", "b"):
                hit = latest_ok(f"{ep}_{sid}_{v}")
                if not hit:
                    missing.append(f"{ep}_{sid}_{v}")
                    continue
                png = sorted(glob.glob(f"{hit[1]}/f_*.png"))[-1]
                dst = f"{ASSET}/stills/{ep}/{sid}_{v}.png"
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(png, dst)
                item["stills"][v] = {"src": png, "asset": dst}
                if web:
                    os.makedirs(f"{web}/img", exist_ok=True)
                    im = Image.open(png).convert("RGB")
                    im.thumbnail((960, 960))
                    im.save(f"{web}/img/{ep}_{sid}_{v}.jpg", quality=82, optimize=True)
                    item["stills"][v]["web"] = f"img/{ep}_{sid}_{v}.jpg"
            hit = latest_ok(f"{ep}_{sid}_clip")
            if hit and hit[2].get("mp4") and os.path.exists(hit[2]["mp4"]):
                dst = f"{ASSET}/clips/{ep}/{sid}.mp4"
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(hit[2]["mp4"], dst)
                item["clip"] = {"src": hit[2]["mp4"], "asset": dst}
                if web:
                    os.makedirs(f"{web}/clips", exist_ok=True)
                    shutil.copy2(hit[2]["mp4"], f"{web}/clips/{ep}_{sid}.mp4")
                    item["clip"]["web"] = f"clips/{ep}_{sid}.mp4"
            shots.append(item)
        boards.append({"ep": ep, "片名": d["片名"], "一句話": d["一句話"], "長度秒": d["長度秒"], "出場": d["出場"],
                       "shots": shots})
        if web:
            contact_sheet(ep, d["片名"], shots, f"{web}/qa_{ep}.jpg")
    for sub in ("stills", "clips"):
        for root, dirs, files in os.walk(f"{ASSET}/{sub}"):
            for x in dirs + files:
                shutil.chown(os.path.join(root, x), "john", "john")
    if web:
        json.dump(boards, open(f"{web}/boards.json", "w"), ensure_ascii=False, indent=1)
    n_st = sum(len(s["stills"]) for b in boards for s in b["shots"])
    n_cl = sum(1 for b in boards for s in b["shots"] if s["clip"])
    print(f"分鏡 {n_st} 張、動態 {n_cl} 段；缺 {len(missing)}：{missing}")


def contact_sheet(ep, title, shots, path):
    font = ImageFont.truetype(FONT, 22, index=3) if os.path.exists(FONT) else ImageFont.load_default()
    tw, th, pad = 480, 270, 8
    rows = len(shots)
    sheet = Image.new("RGB", (pad + 2 * (tw + pad), 40 + rows * (th + pad)), (24, 24, 24))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 6), f"{ep} {title}", fill=(255, 255, 255), font=font)
    for r, s in enumerate(shots):
        for c, v in enumerate(("a", "b")):
            x, y = pad + c * (tw + pad), 40 + r * (th + pad)
            st = s["stills"].get(v)
            if st:
                im = Image.open(st["src"]).convert("RGB")
                im.thumbnail((tw, th))
                sheet.paste(im, (x, y))
            dr.rectangle((x, y, x + 120, y + 30), fill=(0, 0, 0))
            dr.text((x + 6, y + 2), f"鏡{s['鏡']} {v}{' 動' if s['clip'] and v == 'a' else ''}", fill=(255, 220, 0),
                    font=font)
    sheet.save(path, quality=85)


if __name__ == "__main__":
    main()
