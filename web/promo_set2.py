"""每日聽練集點活動：第二套正方形宣傳圖（FB 正方形貼文／LINE 共用，1080×1080）。
11-20 john：「需要 FB 的正方型廣告 po 文」「活動其實已經開始了，點數就照你的提案。去找個國內外的好版型模仿一下出一套來看看」
參考版型（只學版面結構，不用別人的圖和字）：
  1 主視覺：日本藥妝店點數活動的大圓徽章　2 集點卡：紙本集點卡（スタンプカード）　3 兌換表：星巴克會員的級距兌換表
  4 規則總覽：國外會員方案的「幾行說完」置頂貼文　5 門市幫您：照片＋三步驟　6 陪爸媽：Duolingo 連續打卡週曆
做法：HTML/CSS 排版 → Playwright（/home/john/workspace/venv）截圖。中文字都是程式排的，照片用夜班拍的 p01／p02／p04。
用法：/home/john/workspace/venv/bin/python /home/john/studio/web/promo_set2.py"""
import html
import os

from playwright.sync_api import sync_playwright

OUT = "/mnt/hdd/studio/web/promo/set2"
PIC = "/mnt/hdd/studio/web/picks"
LOGO = "/mnt/hdd/studio/web/promo/logo.png"
GIFTS = "/mnt/hdd/studio/web/promo/gifts"
GIFT_PHOTO = {"sparkle": "service"}     # 圖示代號 → 照片檔名（其他同名）
URL = "y1ear.com/practice"
e = html.escape

# 兌換表（11-20 john：「點數就照你的提案」）
TIERS = [
    (30, [("filter", "防耳垢濾網"), ("dome", "耳塞"), ("tablet", "乾燥錠"), ("lens", "放大鏡")]),
    (80, [("battery", "電池一卡"), ("brush", "清潔筆"), ("sparkle", "深層清潔保養")]),
    (150, [("cord", "防丟繩"), ("case", "外出收納盒")]),
    (300, [("dryer", "電子乾燥盒")]),
]

# 線條圖示（同一種筆畫粗細，currentColor）
ICON = {
    "filter": '<circle cx="24" cy="24" r="15"/><path d="M14 19h20M12 24h24M14 29h20M19 13v22M24 10v28M29 13v22"/>',
    "dome": '<path d="M14 30c0-9 4-17 10-17s10 8 10 17z"/><path d="M11 30h26M24 30v8"/>',
    "tablet": '<rect x="9" y="17" width="30" height="14" rx="7"/><path d="M24 17v14"/>',
    "lens": '<circle cx="20" cy="20" r="11"/><path d="M28 28l10 10"/>',
    "battery": '<circle cx="24" cy="24" r="14"/><circle cx="24" cy="24" r="9"/><path d="M24 20v8M20 24h8"/>',
    "brush": '<path d="M12 36l16-16"/><path d="M26 14l8 8-6 6-8-8z"/><path d="M30 10l8 8"/>',
    "sparkle": '<path d="M24 8l3 11 11 3-11 3-3 11-3-11-11-3 11-3z"/><path d="M37 33l1 3 3 1-3 1-1 3-1-3-3-1 3-1z"/>',
    "cord": '<path d="M10 12c6 0 6 8 12 8s8 12 16 12"/><rect x="34" y="28" width="8" height="10" rx="2"/><circle cx="10" cy="12" r="3"/>',
    "case": '<rect x="8" y="16" width="32" height="20" rx="8"/><path d="M8 24h32M20 20h8"/>',
    "dryer": '<rect x="8" y="14" width="32" height="22" rx="5"/><path d="M14 20h8M14 24h8M14 28h8"/><circle cx="32" cy="25" r="4"/>',
    "check": '<path d="M12 25l8 8 16-17"/>',
    "phone": '<rect x="15" y="7" width="18" height="34" rx="4"/><path d="M21 36h6"/>',
    "user": '<circle cx="24" cy="17" r="7"/><path d="M11 40c2-8 7-12 13-12s11 4 13 12"/>',
    "home": '<path d="M9 23L24 10l15 13"/><path d="M13 20v18h22V20"/><rect x="20" y="28" width="8" height="10"/>',
    "headset": '<path d="M12 28v-4a12 12 0 0124 0v4"/><rect x="9" y="27" width="7" height="11" rx="3"/><rect x="32" y="27" width="7" height="11" rx="3"/>',
    "store": '<path d="M8 18l3-8h26l3 8"/><path d="M8 18c0 3 2 5 5 5s5-2 5-5c0 3 2 5 6 5s6-2 6-5c0 3 2 5 5 5s5-2 5-5"/><path d="M11 23v15h26V23"/>',
    "chat": '<path d="M9 12h30v18H22l-8 7v-7H9z"/>',
}


def icon(name, size=56, cls="ic"):
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 48 48" fill="none" stroke="currentColor" '
            f'stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON[name]}</svg>')


def brand(light=False):
    return (f'<div class="brand{" light" if light else ""}"><img src="file://{LOGO}" alt=""><div><b>韻譯助聽器</b>'
            f'<span>睿聲中正門市</span></div></div>')


CSS = """
:root{--navy:#0853a5;--navy-d:#063f7e;--navy-dd:#042c58;--gold:#dcaa10;--gold-d:#a77f00;--cream:#fbf3d8;--paper:#fffdf6;
--ink:#1d2433;--muted:#5d6678;--line:#e6dfc8;--sans:"Noto Sans CJK TC","Noto Sans TC",sans-serif}
*{box-sizing:border-box}body{margin:0;background:#888;font-family:var(--sans);color:var(--ink)}
.card{width:1080px;height:1080px;position:relative;overflow:hidden;margin:0 0 40px;background:var(--paper)}
.brand{display:flex;align-items:center;gap:14px}.brand img{width:64px;height:64px}
.brand b{display:block;font-size:30px;color:var(--navy);line-height:1.15}.brand span{font-size:22px;color:var(--gold-d)}
.brand.light img{background:#fff;border-radius:50%%;padding:3px}.brand.light b{color:#fff}.brand.light span{color:var(--gold)}
.fine{font-size:21px;color:var(--muted);line-height:1.5}
.url{font-size:30px;font-weight:700;color:var(--navy-d);letter-spacing:.01em}
.tag{display:inline-block;background:var(--navy);color:#fff;font-weight:700;font-size:28px;border-radius:999px;padding:6px 22px;letter-spacing:.06em}
/* 1 主視覺 */
.c1 .ph{position:absolute;inset:0 0 400px 0;background:url(file://%(p01)s) 70%% 30%%/cover}
.c1 .band{position:absolute;left:0;right:0;bottom:0;height:400px;background:var(--navy-d);padding:70px 64px 0 64px;color:#fff}
.c1 h1{font-size:76px;line-height:1.15;margin:0;font-weight:900;letter-spacing:.02em}
.c1 .sub{font-size:34px;color:var(--gold);font-weight:700;margin-top:18px}
.c1 .badge{position:absolute;left:52px;top:430px;width:290px;height:290px;border-radius:50%%;background:var(--gold);color:var(--navy-dd);
  display:flex;flex-direction:column;align-items:center;justify-content:center;box-shadow:0 10px 0 var(--gold-d),0 18px 40px rgba(0,0,0,.25);transform:rotate(-8deg)}
.c1 .badge small{font-size:36px;font-weight:700}.c1 .badge big{font-size:120px;font-weight:900;line-height:.95}.c1 .badge em{font-style:normal;font-size:46px;font-weight:900}
.c1 .tag{position:absolute;left:64px;top:56px;background:#fff;color:var(--navy-d)}
.c1 .foot{position:absolute;left:64px;right:64px;bottom:44px;display:flex;justify-content:space-between;align-items:flex-end}
.c1 .foot .url{color:#fff}
/* 2 集點卡 */
.c2{background:var(--cream)}
.c2 .head{position:absolute;left:72px;top:64px;right:72px}
.c2 h1{font-size:68px;margin:16px 0 0;color:var(--navy-d);font-weight:900;line-height:1.2}
.c2 .stampcard{position:absolute;left:72px;right:72px;top:330px;height:420px;background:#fff;border-radius:28px;
  border:4px dashed #d9c78e;transform:rotate(-1.5deg);box-shadow:0 14px 30px rgba(66,50,0,.15);padding:40px 44px}
.c2 .stampcard .t{display:flex;justify-content:space-between;font-size:30px;font-weight:700;color:var(--navy-d)}
.c2 .stampcard .t span{color:var(--muted);font-weight:400;font-size:26px}
.c2 .grid{display:flex;flex-wrap:wrap;justify-content:center;gap:22px 40px;margin:30px auto 0;max-width:720px}
.c2 .s{height:132px;border-radius:50%%;border:3px solid #e4d9b6;display:flex;flex-direction:column;align-items:center;justify-content:center;
  font-size:26px;color:#b9ab80;width:132px;justify-self:center}
.c2 .s.on{border:6px double var(--navy);color:var(--navy);font-weight:900;font-size:34px;transform:rotate(-10deg)}
.c2 .s.on small{font-size:22px;font-weight:700}
.c2 .s.big{border:none;background:var(--gold);color:var(--navy-dd);font-size:50px;font-weight:900;box-shadow:0 6px 0 var(--gold-d)}
.c2 .s.big small{font-size:22px}
.c2 .note{position:absolute;left:72px;right:72px;top:800px;font-size:32px;line-height:1.55}
.c2 .note b{color:var(--navy-d)}
.c2 .foot{position:absolute;left:72px;right:72px;bottom:48px;display:flex;justify-content:space-between;align-items:flex-end}
/* 3 兌換表 */
.c3{background:#fff}
.c3 .head{padding:52px 64px 0}
.c3 h1{font-size:62px;margin:12px 0 0;color:var(--navy-d);font-weight:900}
.c3 .rows{position:absolute;left:56px;right:56px;top:226px;display:grid;gap:14px}
.c3 .row{display:grid;grid-template-columns:150px 1fr;align-items:center;gap:18px;background:var(--cream);border-radius:22px;padding:12px 20px;min-height:150px}
.c3 .gi{margin:0;width:150px;text-align:center}.c3 .gi img{width:104px;height:104px;object-fit:cover;border-radius:16px;display:block;margin:0 auto;background:#fff}
.c3 .gi figcaption{font-size:23px;font-weight:700;margin-top:4px;line-height:1.2}.c3 .row:nth-child(4) .gi figcaption{color:#fff}
.c3 .items{gap:6px 10px!important}
.c3 .row:nth-child(4){background:var(--navy-d);color:#fff}
.c3 .pt{text-align:center;color:var(--navy-d)}.c3 .row:nth-child(4) .pt{color:var(--gold)}
.c3 .pt big{display:block;font-size:72px;font-weight:900;line-height:1}.c3 .pt small{font-size:26px;font-weight:700}
.c3 .items{display:flex;flex-wrap:wrap;gap:12px 30px}
.c3 .it{display:flex;align-items:center;gap:10px;font-size:31px;font-weight:700;color:var(--ink)}
.c3 .row:nth-child(4) .it{color:#fff}
.c3 .it .ic{color:var(--navy)}.c3 .row:nth-child(4) .it .ic{color:var(--gold)}
.c3 .or{position:absolute;right:64px;top:170px;font-size:26px;color:var(--muted)}
.c3 .foot{position:absolute;left:64px;right:64px;bottom:44px;display:flex;justify-content:space-between;align-items:flex-end;gap:30px}
/* 4 規則總覽 */
.c4{background:var(--navy-d);color:#fff}
.c4 .head{padding:64px 64px 0}.c4 .tag{background:var(--gold);color:var(--navy-dd)}
.c4 h1{font-size:70px;margin:16px 0 0;font-weight:900}
.c4 ul{list-style:none;margin:40px 64px 0;padding:0;display:grid;gap:14px}
.c4 li{display:grid;grid-template-columns:64px 1fr auto;align-items:center;gap:22px;background:rgba(255,255,255,.08);border-radius:18px;padding:18px 26px}
.c4 li .ic{color:var(--gold)}
.c4 li .w{font-size:34px;font-weight:700}.c4 li .w small{display:block;font-size:24px;font-weight:400;color:#c6d4ea}
.c4 li .p{font-size:46px;font-weight:900;color:var(--gold);white-space:nowrap}.c4 li .p small{font-size:26px}
.c4 .foot{position:absolute;left:64px;right:64px;bottom:44px;display:flex;justify-content:space-between;align-items:flex-end}
.c4 .foot .fine{color:#c6d4ea}
/* 5 門市幫您 */
.c5 .ph{position:absolute;left:0;right:0;top:0;height:520px;background:url(file://%(p04)s) 62%% 35%%/cover}
.c5 .q{position:absolute;left:64px;top:450px;background:var(--gold);color:var(--navy-dd);font-size:58px;font-weight:900;padding:14px 34px;border-radius:18px;box-shadow:0 8px 0 var(--gold-d)}
.c5 h1{position:absolute;left:64px;top:600px;margin:0;font-size:52px;color:var(--navy-d);font-weight:900}
.c5 .steps{position:absolute;left:64px;right:64px;top:690px;display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.c5 .st{background:var(--cream);border-radius:20px;padding:22px 20px;text-align:center}
.c5 .st .n{display:inline-flex;width:48px;height:48px;border-radius:50%%;background:var(--navy);color:#fff;font-weight:900;font-size:28px;align-items:center;justify-content:center}
.c5 .st .ic{color:var(--navy);display:block;margin:10px auto 6px}
.c5 .st div{font-size:29px;font-weight:700;line-height:1.35}
.c5 .foot{position:absolute;left:64px;right:64px;bottom:40px;display:flex;justify-content:space-between;align-items:flex-end}
/* 6 陪爸媽 */
.c6 .ph{position:absolute;left:0;right:0;top:0;height:560px;background:url(file://%(p02)s) 64%% 30%%/cover}
.c6 .body{position:absolute;left:64px;right:64px;top:600px}
.c6 h1{font-size:66px;margin:0;color:var(--navy-d);font-weight:900;line-height:1.15}
.c6 .sub{font-size:32px;margin-top:10px}
.c6 .week{display:grid;grid-template-columns:repeat(7,1fr);gap:12px;margin-top:28px}
.c6 .d{text-align:center;font-size:26px;color:var(--muted);font-weight:700}
.c6 .d i{display:flex;margin:8px auto 0;width:96px;height:96px;border-radius:50%%;align-items:center;justify-content:center;background:var(--navy);color:#fff}
.c6 .d:last-child i{background:var(--gold);color:var(--navy-dd);font-style:normal;font-size:36px;font-weight:900;box-shadow:0 6px 0 var(--gold-d)}
.c6 .foot{position:absolute;left:64px;right:64px;bottom:40px;display:flex;justify-content:space-between;align-items:flex-end}
"""


def cards():
    c = []
    # 1 主視覺
    c.append(f'''<section class="card c1" id="sq1"><div class="ph"></div><span class="tag">每日聽練 集點中</span>
<div class="band"><h1>每天 2 分鐘<br>聽覺小練習</h1><div class="sub">練完 1 回就 1 點・在家用手機就能練</div></div>
<div class="badge"><small>連續練</small><big>7天</big><em>+10 點</em></div>
<div class="foot"><span class="url">{URL}</span>{brand(True)}</div></section>''')
    # 2 集點卡
    stamps = "".join(f'<div class="s on">✓<small>第 {i} 天</small></div>' for i in range(1, 7))
    c.append(f'''<section class="card c2" id="sq2"><div class="head"><span class="tag">聽練集點卡</span>
<h1>連續練 7 天<br>第 7 天再送 10 點</h1></div>
<div class="stampcard"><div class="t">每日聽練 集點卡<span>每天練完 1 回蓋 1 格</span></div>
<div class="grid">{stamps}<div class="s big">+10<small>第 7 天</small></div></div></div>
<div class="note">每天練完 1 回就有 <b>1 點</b>；連續 7 天再加 <b>10 點</b>。<br>中斷就從頭算，隔天再開始就好。</div>
<div class="foot"><div><div class="url">{URL}</div><div class="fine">登入官網會員練習才會集點</div></div>{brand()}</div></section>''')
    # 3 兌換表
    # 11-20 john-33 會話拍好的兌換品實物照（米白背景、沒商標沒字）；深層清潔保養用店長保養助聽器的照片
    rows = "".join('<div class="row"><div class="pt"><big>{}</big><small>點</small></div><div class="items">{}</div></div>'.format(
        p, "".join(f'<figure class="gi"><img src="file://{GIFTS}/{GIFT_PHOTO.get(ic, ic)}.png" alt=""><figcaption>{e(n)}</figcaption></figure>'
                   for ic, n in items)) for p, items in TIERS)
    c.append(f'''<section class="card c3" id="sq3"><div class="head"><span class="tag">點數兌換</span><h1>點數可以換這些</h1></div>
<div class="or">每一級任選一樣</div><div class="rows">{rows}</div>
<div class="foot"><div class="fine">到門市兌換，依門市現貨為準。<br>電池請告訴我們型號；充電式助聽器可改換清潔筆。</div>{brand()}</div></section>''')
    # 4 規則總覽
    rules = [("headset", "每日聽練", "每天練完 1 回", "1", "點"), ("check", "連續練 7 天", "中斷就從頭算", "+10", "點"),
             ("chat", "線上聽力測驗", "每月第一次", "10", "點"),
             # 11-20 john：門市聽檢「門市的人還在叫」→ 不給點；改「來店打卡」（Facebook 粉專打卡給店員看，每月第一次 10 點）
             ("store", "來店打卡", "粉專打卡給門市人員看・每月第一次", "10", "點"),
             ("user", "粉專貼文", "按讚・留言・分享", "1", "點")]
    li = "".join(f'<li>{icon(ic, 60)}<div class="w">{e(a)}<small>{e(b)}</small></div><div class="p">{p}<small> {u}</small></div></li>'
                 for ic, a, b, p, u in rules)
    c.append(f'''<section class="card c4" id="sq4"><div class="head"><span class="tag">集點方式</span><h1>這樣做，都能集點</h1></div>
<ul>{li}</ul>
<div class="foot"><div class="fine">先登入官網會員，點數才會記到您的帳號；<br>每一筆加點、兌換，會員頁都查得到。</div>{brand(True)}</div></section>''')
    # 5 門市幫您
    steps = [("phone", "帶手機<br>來門市"), ("user", "幫您登入<br>官網會員"), ("home", "把每日聽練<br>放到手機桌面")]
    st = "".join(f'<div class="st"><span class="n">{i}</span>{icon(ic, 64)}<div>{t}</div></div>' for i, (ic, t) in enumerate(steps, 1))
    c.append(f'''<section class="card c5" id="sq5"><div class="ph"></div><div class="q">不會設定？</div>
<h1>到門市，我們幫您弄好</h1><div class="steps">{st}</div>
<div class="foot"><div class="fine">可以先線上預約，來店比較不用等。</div>{brand()}</div></section>''')
    # 6 陪爸媽
    days = "一二三四五六日"
    wk = "".join(f'<div class="d">{d}<i>{"+10" if k == 6 else icon("check", 56)}</i></div>' for k, d in enumerate(days))
    c.append(f'''<section class="card c6" id="sq6"><div class="ph"></div><div class="body"><h1>陪爸媽一起練</h1>
<div class="sub">每天幫長輩打開「每日聽練」，一起打卡</div><div class="week">{wk}</div></div>
<div class="foot"><span class="url">{URL}</span>{brand()}</div></section>''')
    return c


def main():
    os.makedirs(OUT, exist_ok=True)
    css = CSS % {"p01": f"{PIC}/p01.png", "p02": f"{PIC}/p02.png", "p04": f"{PIC}/p04.png"}
    doc = f'<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><style>{css}</style></head><body>{"".join(cards())}</body></html>'
    page_path = f"{OUT}/cards.html"
    open(page_path, "w").write(doc)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1080}, device_scale_factor=1)
        pg.goto(f"file://{page_path}")
        pg.wait_for_load_state("networkidle")
        pg.evaluate("document.fonts.ready")
        for i in range(1, 7):
            el = pg.locator(f"#sq{i}")
            el.screenshot(path=f"{OUT}/sq{i}.png")
            print("ok", f"{OUT}/sq{i}.png", flush=True)
        b.close()


if __name__ == "__main__":
    main()
