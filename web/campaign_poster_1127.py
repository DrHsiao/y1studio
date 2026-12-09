"""普發加碼活動的海報草稿（11-27 john：「好，做草稿」→「整個包裝成帶耶誕節」→ 春節版也做）。
文案定案見 /home/john/y1web/docs/助聽器促銷方案_建議.md B4、C8、D3：
  主標「先取貨，尾款 2 萬等普發入帳再付」；副標「購機最高加碼 2 萬」＋小兩號「＊依機型與方案而定」；
  最下方小字「付款方式依合約約定。普發發放時間以政府公告為準。」；文宣不寫「訂金」；檔期「即日起～普發日 ○年○月○日」。
  活動名稱還沒定（john 候選「聖誕聽見愛・普發加碼慶」「耶誕聽見幸福・雙重加碼計畫」）：先放「聖誕聽見愛・普發加碼慶」，
  春節版換前半「新春聽見愛」。
不寫效果（醫療器材廣告）。12/6 行政院表態後才出定稿。
照片：
  - 季節版：11-27 夜班 queue_xmas_1127.py／queue_cny_1127.py 的成品（/mnt/hdd/studio/output/20261127/），背景假字先糊掉（SOFTEN）。
  - 舊版：官網現成的 picks/p05、x16（--season plain）。
中文字一律由這支程式排（Noto Sans CJK TC），AI 不寫字。
輸出（草稿，不拿來發）：/mnt/hdd/studio/web/promo/campaign_draft/
  a4_{照片}_300dpi.png 2480×3508、a4_{照片}_preview.png 1240×1754、fb_{照片}.jpg 1080×1350、line_{照片}.jpg 1040×1040
用法：/home/john/workspace/venv/bin/python campaign_poster_1127.py [--season xmas|cny|plain] [--photo xm01_b …]"""
import argparse
import os
import subprocess
import sys
from string import Template

# 兩個環境各缺一樣：workspace venv 有 playwright 沒 cv2、studio venv 有 cv2 沒 playwright
# → 排版用 workspace venv；糊字（--prep）另外叫 studio venv 跑這支。
STUDIO_PY = "/home/john/studio/venv/bin/python"

OUT = "/mnt/hdd/studio/web/promo/campaign_draft"
PICKS = "/mnt/hdd/studio/web/picks"
NIGHT = "/mnt/hdd/studio/output/20261127"
LOGO = "/mnt/hdd/studio/web/promo/logo.png"

# 季節版照片 → (夜班工作 id, 要糊掉的框 [(x0, y0, x1, y1)，2048×1152 座標])：背景牆上 AI 畫的假字（看得出筆畫就要糊）
# 11-28 00:1x 挑圖：_a 版 xm01／cn01 櫃檯後面出現兩個店員、xm02／xm03 牆上有假的「睿聲」字樣、cn02 有紅布條字、cn03_a 牆上金字 → 都用 _b
SOFTEN = {
    "xm01_b": ("xmas_xm01_b", [(0, 70, 590, 200)]),                       # 左上紅牆的白色假字
    "xm02_b": ("xmas_xm02_b", []),
    "xm03_b": ("xmas_xm03_b", []),
    "cn01_b": ("cny_cn01_b", []),
    "cn02_b": ("cny_cn02_b", []),
    "cn03_b": ("cny_cn03_b", [(660, 100, 890, 510), (1580, 240, 1680, 550)]),   # 紅牆金色假字、右邊直條掛飾的字
}
# 照片 → 各尺寸的對焦位置（background-position），讓店長和客人都在畫面裡
FOCUS = {"p05": {"a4": "66% 40%", "fb": "66% 40%", "line": "70% 42%"},
         "x16": {"a4": "62% 35%", "fb": "62% 35%", "line": "66% 38%"}}
FOCUS_NIGHT = {"a4": "50% 30%", "fb": "50% 22%", "line": "50% 8%"}

SEASONS = {
    "plain": dict(name="", step2="先取貨帶回家", accent="#063f7e", photos=("p05", "x16")),
    "xmas": dict(name="聖誕聽見愛・普發加碼慶", step2="聖誕禮物先帶回家", accent="#1d6b3c", photos=("xm01_b", "xm02_b", "xm03_b")),
    "cny": dict(name="新春聽見愛・普發加碼慶", step2="新春好禮先帶回家", accent="#b0181f", photos=("cn01_b", "cn02_b", "cn03_b")),
}
TAG = "即日起～普發日 ○年○月○日"   # 11-27 john：檔期＝即日起到普發日
H1A, H1B = "先取貨，", "尾款 <em>2 萬</em>等普發入帳再付"
BOX, BOX_NOTE = "購機最高加碼 <em>2 萬</em>", "＊依機型與方案而定"
CTA = "歡迎預約到店諮詢"
PHONE, ADDR, URL = "02-2341-5968", "台北市中正區羅斯福路一段105號", "y1ear.com"
FINE = "付款方式依合約約定。普發發放時間以政府公告為準。"

# 各尺寸的版面數字（px）：寬、高、照片高、左右留白、名稱、主標兩行字級、加碼框字級、小字字級…
# A4、FB 中間多一排三個步驟，把「其餘先付、尾款 2 萬後付」說清楚（LINE 版太擠不放）
SIZES = {
    "a4":   dict(w=1240, h=1754, ph=700, pad=80, tag=36, name=52, h1a=128, h1b=86, box=62, boxem=90, note=39,
                 cta=46, tel=58, step=32, fine=30, brand=44, sub=30, logo=96, gap=30),
    "fb":   dict(w=1080, h=1350, ph=540, pad=64, tag=30, name=44, h1a=100, h1b=70, box=52, boxem=74, note=33,
                 cta=38, tel=48, step=29, fine=25, brand=38, sub=26, logo=80, gap=20),
    "line": dict(w=1040, h=1040, ph=400, pad=56, tag=26, name=38, h1a=82, h1b=58, box=44, boxem=60, note=29,
                 cta=0, tel=40, step=0, fine=22, brand=34, sub=23, logo=68, gap=14),
}

HTML = Template("""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><style>
:root{--navy:#0853a5;--navy-d:#063f7e;--gold:#dcaa10;--gold-d:#a77f00;--cream:#fbf3d8;--red:#c8102e;--ink:#1d2433;--muted:#5d6678;
--accent:${accent};--sans:"Noto Sans CJK TC",sans-serif}
*{box-sizing:border-box}body{margin:0;font-family:var(--sans);color:var(--ink)}
.p{width:${w}px;height:${h}px;position:relative;overflow:hidden;background:#fffdf6;display:flex;flex-direction:column}
.ph{flex:none;height:${ph}px;position:relative;background:url(file://${photo}) ${focus}/cover}
.ph::after{content:"";position:absolute;inset:auto 0 0 0;height:${fade}px;background:linear-gradient(transparent,#fffdf6)}
.body{flex:1;display:flex;flex-direction:column;padding:0 ${pad}px;margin-top:-${tagup}px;position:relative;z-index:1}
.tag{align-self:flex-start;background:var(--navy);color:#fff;font-size:${tag}px;font-weight:700;padding:.28em .9em;border-radius:999px;letter-spacing:.04em}
.name{margin-top:${gap}px;font-size:${name}px;font-weight:900;color:var(--accent);letter-spacing:.06em;line-height:1.2}
h1{margin:${gap}px 0 0;color:var(--navy-d);font-weight:900;line-height:1.12;letter-spacing:.01em}
.name + h1{margin-top:.12em}
h1 .a{display:block;font-size:${h1a}px}
h1 .b{display:block;font-size:${h1b}px;margin-top:.12em}
h1 em{font-style:normal;color:var(--red)}
.box{margin-top:${gap}px;align-self:flex-start;background:var(--gold);color:var(--navy-d);border-radius:28px;
  padding:.22em .7em .3em;box-shadow:0 8px 0 var(--gold-d);display:flex;align-items:baseline;gap:.5em;flex-wrap:wrap}
.box .t{font-size:${box}px;font-weight:900;line-height:1.15}
.box .t em{font-style:normal;font-size:${boxem}px;color:#fff;text-shadow:0 3px 0 var(--gold-d)}
.box .n{font-size:${note}px;font-weight:700;color:var(--navy-d)}
.steps{margin-top:auto;padding-top:.45em;display:flex;align-items:center;gap:.35em;color:var(--navy-d);font-size:${step}px;font-weight:700}
.steps i{font-style:normal;background:#fff;border:3px solid var(--navy);border-radius:16px;padding:.3em .55em;white-space:nowrap}
.steps i b{display:inline-block;width:1.4em;height:1.4em;line-height:1.4em;margin-right:.3em;border-radius:50%;background:var(--navy);color:#fff;text-align:center;font-size:.8em;vertical-align:.08em}
.steps s{text-decoration:none;color:var(--gold-d);font-weight:900}
.cta{margin-top:auto;display:flex;align-items:baseline;gap:.6em;flex-wrap:wrap;color:var(--navy-d)}
.cta .w{font-size:${cta}px;font-weight:700}
.cta .tel{font-size:${tel}px;font-weight:900;letter-spacing:.02em}
.fine{margin-top:.5em;font-size:${fine}px;color:var(--muted);line-height:1.45}
.foot{flex:none;display:flex;justify-content:space-between;align-items:center;margin:${gap}px ${pad}px ${footb}px;
  padding-top:${gap}px;border-top:3px solid #e8dfc2}
.brand{display:flex;align-items:center;gap:.4em}.brand img{width:${logo}px;height:${logo}px}
.brand b{display:block;font-size:${brand}px;color:var(--navy);line-height:1.15}.brand span{font-size:${sub}px;color:var(--gold-d);font-weight:700}
.addr{text-align:right;font-size:${sub}px;color:var(--muted);line-height:1.45}.addr b{font-size:${brand}px;color:var(--navy-d)}
</style></head><body><section class="p" id="poster">
<div class="ph" role="img" aria-label="店長在櫃檯接待長輩和家人"></div>
<div class="body">
  <span class="tag">${TAG}</span>
  ${name_html}
  <h1><span class="a">${H1A}</span><span class="b">${H1B}</span></h1>
  <div class="box"><span class="t">${BOX}</span><span class="n">${BOX_NOTE}</span></div>
  ${steps_html}
  <div class="cta">${cta_html}<span class="tel">☎ ${PHONE}</span></div>
  <div class="fine">${FINE}</div>
</div>
<div class="foot"><div class="brand"><img src="file://${LOGO}" alt=""><div><b>韻譯助聽器</b><span>睿聲中正門市</span></div></div>
<div class="addr"><b>${URL}</b><br>${ADDR}</div></div>
</section></body></html>""")


def photo_path(key):
    """季節版：夜班成品 → 糊掉背景假字（邊緣羽化）→ 存到 OUT/photo_{key}.png；舊版直接用官網 picks。"""
    if key not in SOFTEN:
        return f"{PICKS}/{key}.png"
    subprocess.run([STUDIO_PY, os.path.abspath(__file__), "--prep", key], check=True)
    return f"{OUT}/photo_{key}.png"


def prep(key):
    """（studio venv）糊掉背景假字，存 OUT/photo_{key}.png。"""
    import cv2
    import numpy as np
    job, boxes = SOFTEN[key]
    im = cv2.imread(f"{NIGHT}/{job}/f_00001_.png")
    for x0, y0, x1, y1 in boxes:
        m = np.zeros(im.shape[:2], np.float32)
        m[y0:y1, x0:x1] = 1
        m = cv2.GaussianBlur(m, (0, 0), 12)[..., None]
        im = (im * (1 - m) + cv2.GaussianBlur(im, (0, 0), 22) * m).round().astype(np.uint8)
    cv2.imwrite(f"{OUT}/photo_{key}.png", im)


def render(page, size, key, season):
    s, se = SIZES[size], SEASONS[season]
    steps = ("到店諮詢選機", se["step2"], "普發入帳再付尾款")
    html = HTML.substitute(
        **s, accent=se["accent"], photo=photo_path(key),
        focus=FOCUS.get(key, {}).get(size) or FOCUS_NIGHT[size],
        fade=int(s["ph"] * .22), tagup=int(s["tag"] * .9), footb=int(s["gap"] * 1.1),
        name_html=f'<div class="name">{se["name"]}</div>' if se["name"] else "",
        cta_html=f'<span class="w">{CTA}</span>' if s["cta"] else "",
        steps_html=('<div class="steps">' + '<s>›</s>'.join(f'<i><b>{n}</b>{t}</i>' for n, t in enumerate(steps, 1))
                    + '</div>') if s["step"] else "",
        TAG=TAG, H1A=H1A, H1B=H1B, BOX=BOX, BOX_NOTE=BOX_NOTE, PHONE=PHONE, ADDR=ADDR, URL=URL, FINE=FINE, LOGO=LOGO)
    path = f"{OUT}/{size}_{key}.html"
    with open(path, "w") as f:
        f.write(html)
    page.set_viewport_size({"width": s["w"], "height": s["h"]})
    page.goto(f"file://{path}")
    page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready")
    # 字有沒有擠出版面：內容高度超過頁面、或步驟條超出右邊留白就報出來
    over = page.evaluate("(()=>{const b=document.querySelector('.body');return b.scrollHeight-b.clientHeight})()")
    wide = page.evaluate("(()=>{const b=document.querySelector('.body'),s=document.querySelector('.steps');"
                         "return s?Math.round(s.scrollWidth-(b.clientWidth-parseFloat(getComputedStyle(b).paddingLeft)*2)):0})()")
    if over > 0 or wide > 0:
        print(f"!! {size}_{key} 內容超出 高 {over}px／寬 {wide}px", flush=True)
    return page.locator("#poster")


def main():
    if "--prep" in sys.argv:
        return prep(sys.argv[sys.argv.index("--prep") + 1])
    from playwright.sync_api import sync_playwright
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", default="xmas", choices=SEASONS)
    ap.add_argument("--photo", nargs="*")
    a = ap.parse_args()
    keys = a.photo or SEASONS[a.season]["photos"]
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scale, sizes in ((2, ("a4",)), (1, ("a4", "fb", "line"))):
            pg = b.new_page(device_scale_factor=scale)
            for key in keys:
                for size in sizes:
                    el = render(pg, size, key, a.season)
                    if size == "a4":
                        name = f"a4_{key}_{'300dpi' if scale == 2 else 'preview'}.png"
                        el.screenshot(path=f"{OUT}/{name}")
                    else:
                        name = f"{size}_{key}.jpg"
                        el.screenshot(path=f"{OUT}/{name}", type="jpeg", quality=90)
                    print("ok", f"{OUT}/{name}", flush=True)
            pg.close()
        b.close()


if __name__ == "__main__":
    main()
