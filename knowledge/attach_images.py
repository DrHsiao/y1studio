"""夜班畫好的背景圖接回投影片、重新合成，Telegram 通知 john。用法：attach_images.py <資料夾> <前綴，例 k34_bg> [種子 101]
⚠ 2026-11-15 起 render_slides.py v2 不再使用夜班 AI 背景圖（改用店長、門市、商品照，見 影片規範.md），
  這支只剩「重新合成＋通知」的作用；要用某張真實照片，在 slides.json 該頁加 "visual"。"""
import glob
import json
import subprocess
import sys

d, prefix = sys.argv[1], sys.argv[2]
seed = sys.argv[3] if len(sys.argv) > 3 else "101"
sp = json.load(open(f"{d}/slides.json"))
got = 0
import os
choice = json.load(open(f"{d}/choices.json")) if os.path.exists(f"{d}/choices.json") else {}
for i, s in enumerate(sp["slides"]):
    if str(i) in choice:                      # 有人挑過就照挑的（null＝這頁不放圖）
        pick = choice[str(i)]
        cand = sorted(glob.glob(f"/mnt/hdd/studio/output/*/{pick}/f_*.png")) if pick else []
    else:
        cand = sorted(glob.glob(f"/mnt/hdd/studio/output/*/{prefix}{i}_s{seed}/f_*.png"))
    s.pop("image", None)
    if cand:
        s["image"] = cand[-1]
        got += 1
json.dump(sp, open(f"{d}/slides.json", "w"), ensure_ascii=False, indent=1)
for f in glob.glob(f"{d}/compose_*"):
    subprocess.run(["rm", "-rf", f])
r = subprocess.run(["/home/john/studio/venv/bin/python", "/home/john/studio/knowledge/render_slides.py", d], capture_output=True, text=True)
msg = (f"🎬 聽力小知識影片已重新合成並通過品質檢查，成品：{d}/knowledge.mp4" if r.returncode == 0
       else f"⚠️ 聽力小知識影片沒有通過品質檢查或合成失敗：{(r.stderr or r.stdout)[-300:]}")
subprocess.run(["/usr/bin/python3", "/home/john/y1crm/scripts/ops/notify.py", msg])
print(msg)
