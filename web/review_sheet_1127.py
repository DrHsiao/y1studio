"""11-27 好評插圖整批換 A2：把夜班畫好的 rvb<id>_<a|b> 拼成 3×3 檢查總覽（半尺寸 624×416，左上角標評論編號＋主題），
逐頁看有沒有人、手、字、數字、海報；可疑的再單張放大。
用法：/home/john/studio/venv/bin/python review_sheet_1127.py a|b [起始 id]"""
import glob
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

O = "/mnt/hdd/studio/output"
D = f"{O}/review_batch_1127"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
W, H, COLS, ROWS = 624, 416, 3, 3


def find(pid, tag):
    hits = sorted(glob.glob(f"{O}/2026112*/rvb{pid}_{tag}/f_00001_.png"))
    return hits[-1] if hits else None


def main():
    tag = sys.argv[1]
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    plan = [p for p in json.load(open(f"{D}/manifest.json")) if not p["fixed"] and p["id"] >= start]
    items = [(p, find(p["id"], tag)) for p in plan]
    ready = [(p, f) for p, f in items if f]
    os.makedirs(f"{D}/sheets", exist_ok=True)
    try:
        font = ImageFont.truetype(FONT, 26)
    except OSError:
        font = ImageFont.load_default()
    n = COLS * ROWS
    out = []
    for k in range(0, len(ready), n):
        sheet = Image.new("RGB", (W * COLS, H * ROWS), "white")
        dr = ImageDraw.Draw(sheet)
        for i, (p, f) in enumerate(ready[k:k + n]):
            x, y = (i % COLS) * W, (i // COLS) * H
            sheet.paste(Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS), (x, y))
            label = f"#{p['id']} {p['theme']}"
            dr.rectangle((x, y, x + 14 * len(label) + 24, y + 38), fill=(20, 20, 20))
            dr.text((x + 8, y + 3), label, fill="white", font=font)
        name = f"{D}/sheets/{tag}_{k // n + 1:02d}.jpg"
        sheet.save(name, quality=85)
        out.append(name)
    print(f"{tag}：{len(ready)}/{len(items)} 張做好 → {len(out)} 頁")
    for name in out:
        print(name)


if __name__ == "__main__":
    main()
