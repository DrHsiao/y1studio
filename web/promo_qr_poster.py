"""櫃檯 QR 海報（A4 直式，列印用 2480×3508＝300dpi，另存網頁預覽用 1240×1754）。
11-20 john：門市聽檢改一鍵加點「並且同時產生 google 和 facebook 的打卡按讚，2 個 QR」「海報也排入製圖」。
QR＝y1crm/scripts/make_share_qr.py 產生的 SVG（連結取自官網管理「好評分享」）。點數只寫在 Facebook 那格（來店打卡；Facebook 允許用好處鼓勵打卡），Google 那格不提點數：Google 不准用好處換評論。
照片用官網現成的店長門口歡迎照（picks/w06.png）。用法：/home/john/workspace/venv/bin/python promo_qr_poster.py"""
import os

from playwright.sync_api import sync_playwright

OUT = "/mnt/hdd/studio/web/promo/poster"
QR = "/home/john/y1crm/webui/static/img"
ICON = "/home/john/y1web/static/img"
LOGO = "/mnt/hdd/studio/web/promo/logo.png"
PHOTO = "/mnt/hdd/studio/web/picks/w06.png"

HTML = """<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><style>
:root{--navy:#0853a5;--navy-d:#063f7e;--gold:#dcaa10;--gold-d:#a77f00;--cream:#fbf3d8;--ink:#1d2433;--muted:#5d6678;
--sans:"Noto Sans CJK TC",sans-serif}
*{box-sizing:border-box}body{margin:0;font-family:var(--sans);color:var(--ink)}
.p{width:1240px;height:1754px;position:relative;overflow:hidden;background:#fffdf6}
.ph{position:absolute;left:0;right:0;top:0;height:660px;background:url(file://%(photo)s) 72%% 28%%/cover}
.ph::after{content:"";position:absolute;inset:auto 0 0 0;height:140px;background:linear-gradient(transparent,#fffdf6)}
.tag{position:absolute;left:80px;top:600px;background:var(--gold);color:var(--navy-d);font-size:40px;font-weight:900;padding:12px 34px;border-radius:999px;
  box-shadow:0 8px 0 var(--gold-d)}
h1{position:absolute;left:80px;right:80px;top:700px;margin:0;font-size:92px;line-height:1.15;color:var(--navy-d);font-weight:900}
.cards{position:absolute;left:80px;right:80px;top:840px;display:grid;grid-template-columns:1fr 1fr;gap:48px}
.c{background:#fff;border:4px solid var(--navy);border-radius:36px;padding:28px 26px 26px;text-align:center}
.c .h{display:flex;align-items:center;justify-content:center;gap:16px;font-size:46px;font-weight:900;color:var(--navy-d)}
.c .h img{width:56px;height:56px}
.c .qr{width:340px;height:340px;margin:20px auto 14px;display:block;image-rendering:pixelated}
.c .w{font-size:36px;font-weight:700}
.c .pt{margin-top:14px;background:var(--cream);border-radius:18px;padding:10px 14px;font-size:27px;line-height:1.4;color:var(--navy-d)}
.c .pt b{color:var(--gold-d);font-size:32px}
.how{position:absolute;left:80px;right:80px;top:1526px;text-align:center;font-size:34px;color:var(--muted)}
.foot{position:absolute;left:80px;right:80px;bottom:40px;display:flex;justify-content:space-between;align-items:flex-end}
.brand{display:flex;align-items:center;gap:18px}.brand img{width:96px;height:96px}
.brand b{display:block;font-size:44px;color:var(--navy);line-height:1.15}.brand span{font-size:32px;color:var(--gold-d)}
.url{font-size:38px;font-weight:700;color:var(--navy-d)}
</style></head><body><section class="p" id="poster">
<div class="ph"></div><span class="tag">謝謝您今天來店</span>
<h1>掃一下，給我們鼓勵</h1>
<div class="cards">
  <div class="c"><div class="h"><img src="file://%(icon)s/google-g.svg" alt="">Google 地圖</div>
    <img class="qr" src="file://%(qr)s/share_qr_google.svg" alt="Google 地圖 QR Code"><div class="w">留下評價・收藏門市</div></div>
  <div class="c"><div class="h"><img src="file://%(icon)s/facebook.svg" alt="">Facebook 粉專</div>
    <img class="qr" src="file://%(qr)s/share_qr_facebook.svg" alt="Facebook 粉專 QR Code"><div class="w">按讚・追蹤・打卡</div>
    <div class="pt">會員來店打卡，給門市人員看<br>每月第一次 <b>+10 點</b></div></div>
</div>
<div class="how">打開手機相機，對準 QR Code 就能開啟</div>
<div class="foot"><div class="brand"><img src="file://%(logo)s" alt=""><div><b>韻譯助聽器</b><span>睿聲中正門市</span></div></div>
<span class="url">y1ear.com</span></div>
</section></body></html>"""


def main():
    os.makedirs(OUT, exist_ok=True)
    path = f"{OUT}/qr_poster.html"
    open(path, "w").write(HTML % {"photo": PHOTO, "icon": ICON, "qr": QR, "logo": LOGO})
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scale, name in ((2, "qr_poster_a4_300dpi.png"), (1, "qr_poster_preview.png")):
            pg = b.new_page(viewport={"width": 1240, "height": 1754}, device_scale_factor=scale)
            pg.goto(f"file://{path}")
            pg.wait_for_load_state("networkidle")
            pg.evaluate("document.fonts.ready")
            pg.locator("#poster").screenshot(path=f"{OUT}/{name}")
            pg.close()
            print("ok", f"{OUT}/{name}", flush=True)
        b.close()


if __name__ == "__main__":
    main()
